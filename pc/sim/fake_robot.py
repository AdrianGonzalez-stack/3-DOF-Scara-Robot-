"""Simulador del robot en Python con el MISMO protocolo (servidor TCP, socket://127.0.0.1:7777).

Es el respaldo del simulador SIL (firmware compilado para el PC, entorno sim_native): se usa
si no hay compilador o para pruebas rápidas. Modela cada eje con pc/sim/plant.py (motor DC,
reductora, rozamientos, holgura, gravedad en Z, finales) y un PID igual al del firmware.
Ambos simuladores cumplen las transcripciones "golden" de pc/tests/data/golden_transcript.txt.

Uso:  python -m sim.fake_robot [--port 7777] [--speed 1.0] [--allow-no-home] [--data firmware/data]
"""

from __future__ import annotations

import argparse
import math
import socket
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pc"))

from robotctl import kinematics as kn  # noqa: E402
from robotctl.points import Point, parse_csv, to_csv, valid_name  # noqa: E402
from robotctl.programs import check_syntax  # noqa: E402
from sim.plant import PlantAxis, load_plant  # noqa: E402

DT = 0.005
NAMES = ("j1", "j2", "j3")
DEFAULTS = {  # mismos valores por defecto que firmware/src/Params.cpp
    "j1": dict(kp=0.0612, ki=0.0419, kd=0.00379, imax=0.15, maxduty=0.4, minduty=0.06, db=0.2, vmax=20, amax=40, ff=0.0,
               homeduty=0.18, homeslow=0.10, homeoff=153.6, softmin=157.6, softmax=192.7, soft=1),
    "j2": dict(kp=0.371, ki=0.919, kd=0.0146, imax=0.15, maxduty=0.4, minduty=0.06, db=0.1, vmax=15, amax=30, ff=0.0,
               homeduty=0.18, homeslow=0.10, homeoff=0, softmin=12, softmax=241.6, soft=1),
    "j3": dict(kp=0.0378, ki=0.0486, kd=0.00116, imax=0.15, maxduty=0.4, minduty=0.06, db=0.2, vmax=25, amax=50, ff=0.0,
               homeduty=0.18, homeslow=0.10, homeoff=-117.5, softmin=-116.5, softmax=115, soft=1),
}
GEOM_DEFAULTS = dict(cartvmax=40.0, cartamax=80.0, homesafe=175.0, homesafe3=-30.0, zlift=20.0, speed=50.0, singular=3.0)
STATES = ["BOOT", "DISABLED", "ENABLED", "HOMING", "READY", "MANUAL", "MOVING", "AUTO", "PAUSED", "FAULT", "ESTOP"]


class Pid:
    def __init__(self):
        self.i = 0.0
        self.prev = None
        self.dfilt = 0.0

    def reset(self, y):
        self.i, self.prev, self.dfilt = 0.0, y, 0.0

    def update(self, c, sp, y, dt, ff=0.0):
        if self.prev is None:
            self.reset(y)
        e = sp - y
        raw = (y - self.prev) / dt
        self.prev = y
        self.dfilt += dt / (0.01 + dt) * (raw - self.dfilt)
        inside = abs(e) < c["db"]
        u = 0.0 if inside else c["kp"] * e - c["kd"] * self.dfilt + self.i
        if not inside and u != 0:
            u += math.copysign(c["minduty"], u)
        u += ff
        lim = c["maxduty"]
        if not inside and c["ki"]:
            if not ((u > lim and e > 0) or (u < -lim and e < 0)):
                self.i = max(-c["imax"], min(c["imax"], self.i + c["ki"] * e * dt))
        return max(-lim, min(lim, u))


class Axis:
    def __init__(self, name, plant: PlantAxis):
        self.name, self.plant = name, plant
        self.c = dict(DEFAULTS[name])
        self.cpu = plant.p.counts_per_unit()
        self.mode = "DISABLED"
        self.homed = False
        self.zero = plant.counts()
        self.ref = self.pos()
        self.refv = 0.0
        self.duty = 0.0
        self.pid = Pid()
        self.ol_until = 0.0
        self.home_step = None

    def pos(self):
        return (self.plant.counts() - self.zero) / self.cpu

    def soft(self):
        return (self.c["softmin"], self.c["softmax"]) if self.homed and self.c["soft"] else (-1e9, 1e9)

    def enable(self):
        if self.mode == "DISABLED":
            self.ref = self.pos()
            self.pid.reset(self.pos())
            self.mode = "IDLE"

    def zero_at(self, v):
        self.zero = self.plant.counts() - round(v * self.cpu)
        self.ref = self.pos()
        self.homed = True


class FakeRobot:
    def __init__(self, data_dir: Path | None = None, allow_no_home=False):
        self.plantcfg = load_plant()
        self.axes = [Axis(n, PlantAxis(self.plantcfg["axes"][n], self.plantcfg["vs"])) for n in NAMES]
        self.geo = kn.Geometry.load()
        self.gcfg = dict(GEOM_DEFAULTS)
        self.grip = dict(us0=500, us180=2500, min=0, max=180, open=90, close=30, movems=500)
        self.grip_angle, self.grip_on, self.grip_t = 0.0, False, 0.0
        self.t = 1.0
        self.state = "DISABLED"
        self.estop_ = self.fault = False
        self.owner = None
        self.owner_t = 0.0
        self.allow_no_home = allow_no_home
        self.plan = None          # dict con el movimiento planificado o el jog
        self.jog_t = 0.0
        self.settle = False
        self.events: list[str] = []
        self.log: list[str] = []
        self.points: dict[str, Point] = {}
        self.programs: dict[str, str] = {}
        self.prog = None
        self.home_seq = 0
        self.saved = None
        self.lock = threading.RLock()
        if data_dir and Path(data_dir).exists():
            p = Path(data_dir) / "points.csv"
            if p.exists():
                self.points = {q.name: q for q in parse_csv(p.read_text(encoding="utf-8"))}
            for f in (Path(data_dir) / "programs").glob("*.rbt"):
                self.programs[f.stem] = f.read_text(encoding="utf-8")

    # -- utilidades ---------------------------------------------------------------
    def emit(self, line: str):
        self.events.append(line)
        self.log.append(f"{int(self.t * 1000)} {line}")
        self.log = self.log[-32:]

    def q(self):
        return [a.pos() for a in self.axes]

    def qref(self):
        return [a.ref if a.mode in ("IDLE", "TRACK") else a.pos() for a in self.axes]

    def limits(self):
        return [list(a.soft()) for a in self.axes]

    def all_homed(self):
        return all(a.homed for a in self.axes) or self.allow_no_home

    def busy(self):
        return (self.plan is not None or self.settle or self.home_seq != 0
                or any(a.mode in ("HOMING", "OPEN_LOOP", "POSITION") for a in self.axes))

    def speed_lims(self):
        k = self.gcfg["speed"] / 100.0
        return [a.c["vmax"] * k for a in self.axes], [a.c["amax"] * k for a in self.axes]

    # -- planificador (perfil trapezoidal normalizado, igual que Trajectory.cpp) ---------
    @staticmethod
    def profile(vlim, alim):
        if vlim * vlim / alim >= 1.0:
            ta = math.sqrt(1.0 / alim)
            return dict(T=2 * ta, ta=ta, V=alim * ta, A=alim)
        return dict(T=1.0 / vlim + vlim / alim, ta=vlim / alim, V=vlim, A=alim)

    @staticmethod
    def sample(pr, t):
        T, ta, V, A = pr["T"], pr["ta"], pr["V"], pr["A"]
        if t >= T:
            return 1.0, 0.0
        if t < ta:
            return 0.5 * A * t * t, A * t
        if t <= T - ta:
            return 0.5 * A * ta * ta + V * (t - ta), V
        r = T - t
        return 1.0 - 0.5 * A * r * r, A * r

    def check_motion(self, need_home=True):
        if self.estop_:
            return "ESTOP"
        if self.fault:
            return "FAULT"
        if any(a.mode == "DISABLED" for a in self.axes):
            return "DISABLED"
        if self.home_seq or any(a.mode == "HOMING" for a in self.axes):
            return "BUSY"
        if need_home and not self.all_homed():
            return "NOT_HOMED"
        return None

    def movej(self, qt):
        e = self.check_motion()
        if e:
            return e
        if self.plan or self.settle:
            return "BUSY"
        lim = self.limits()
        for v, (lo, hi) in zip(qt, lim):
            if v < lo - 1e-6 or v > hi + 1e-6:
                return "OUT_OF_RANGE"
        q0 = self.qref()
        for k in range(25):
            s = k / 24
            x, y, z, _ = kn.fk(self.geo, *[a + s * (b - a) for a, b in zip(q0, qt)])
            if kn.in_keepout(self.geo, x, y, z):
                return "KEEP_OUT"
        D = [b - a for a, b in zip(q0, qt)]
        vm, am = self.speed_lims()
        vl = min([vm[i] / abs(D[i]) for i in range(3) if abs(D[i]) > 1e-9] or [0])
        al = min([am[i] / abs(D[i]) for i in range(3) if abs(D[i]) > 1e-9] or [0])
        if vl == 0:
            return None
        self.plan = dict(kind="joint", q0=q0, D=D, pr=self.profile(vl, al), t=0.0)
        return None

    def movel(self, x, y, z):
        e = self.check_motion()
        if e:
            return e
        if self.plan or self.settle:
            return "BUSY"
        q0 = self.qref()
        if kn.is_singular(self.geo, q0[2]):
            return "SINGULAR"
        elbow = "+" if q0[2] >= 0 else "-"
        p0 = kn.fk(self.geo, *q0)[:3]
        L = math.dist(p0, (x, y, z))
        if L < 1e-6:
            return None
        lim = self.limits()
        prev, rates = q0, [0.0, 0.0, 0.0]
        for k in range(1, 65):
            s = k / 64
            p = [a + s * (b - a) for a, b in zip(p0, (x, y, z))]
            st, q = kn.ik(self.geo, *p, elbow=elbow, current=prev, limits=lim)
            if st != kn.OK:
                return st
            rates = [max(r, abs(a - b) * 64) for r, a, b in zip(rates, q, prev)]
            prev = q
        k = self.gcfg["speed"] / 100.0
        vm, am = self.speed_lims()
        vl, al = self.gcfg["cartvmax"] * k / L, self.gcfg["cartamax"] * k / L
        for i in range(3):
            if rates[i] > 1e-9:
                vl, al = min(vl, vm[i] / rates[i]), min(al, am[i] / rates[i])
        self.plan = dict(kind="linear", p0=p0, p1=(x, y, z), elbow=elbow, pr=self.profile(vl, al), t=0.0, q=q0)
        return None

    def jog(self, v, cart=False):
        e = self.check_motion(need_home=cart)
        if e:
            return e
        if self.plan and self.plan["kind"] in ("joint", "linear"):
            return "BUSY"
        self.settle = False
        vm, am = self.speed_lims()
        if self.plan is None or self.plan["kind"] != "jog":
            self.plan = dict(kind="jog", qd=[0.0, 0.0, 0.0], q=self.qref(), stop=False)
        self.plan.update(cart=cart, v=list(v), vm=vm, am=am, stop=False)
        self.jog_t = self.t
        return None

    def stop(self):
        if self.home_seq:
            self.home_seq = 0
            self.emit("evt robot homeall_fail 0 0")
        self.prog = None
        if self.plan:
            if self.plan["kind"] == "jog":
                self.plan["stop"] = True
            else:
                self.plan["stopping"] = True
        for a in self.axes:
            if a.mode in ("HOMING", "OPEN_LOOP", "POSITION"):
                a.mode, a.ref = "IDLE", a.pos()

    def step_plan(self):
        p = self.plan
        if p is None:
            return
        if p["kind"] == "jog":
            if not p["stop"] and self.t - self.jog_t > 0.3:
                p["stop"] = True
                self.emit("evt robot jog_timeout")
            q = p["q"]
            if p["cart"] and not p["stop"]:
                st, tv = kn.inverse_velocity(self.geo, q, p["v"])
                tv = list(tv) if st == kn.OK else [0, 0, 0]
            else:
                tv = [0, 0, 0] if p["stop"] else [vi * vm for vi, vm in zip(p["v"], p["vm"])]
            lim = self.limits()
            moving = False
            for i in range(3):
                dv = max(-p["am"][i] * DT, min(p["am"][i] * DT, tv[i] - p["qd"][i]))
                p["qd"][i] += dv
                qn = q[i] + p["qd"][i] * DT
                if qn < lim[i][0] or qn > lim[i][1]:
                    qn = max(lim[i][0], min(lim[i][1], qn))
                    p["qd"][i] = 0.0
                q[i] = qn
                moving = moving or abs(p["qd"][i]) > 1e-6
            for a, v in zip(self.axes, q):
                a.mode, a.ref = "TRACK", v
            if p["stop"] and not moving:
                self.plan = None
            return
        if p.get("stopping"):
            s0, sd = p.setdefault("s", 0.0), p.setdefault("sd", 0.0)
            A = p["pr"]["A"]
            nsd = sd - A * DT
            if nsd <= 0:
                p["s"], p["sd"] = s0 + 0.5 * sd * sd / A, 0.0
            else:
                p["s"], p["sd"] = s0 + 0.5 * (sd + nsd) * DT, nsd
        else:
            p["t"] += DT
            p["s"], p["sd"] = self.sample(p["pr"], p["t"])
        s = min(1.0, p["s"])
        if p["kind"] == "joint":
            q = [a + s * d for a, d in zip(p["q0"], p["D"])]
        else:
            pt = [a + s * (b - a) for a, b in zip(p["p0"], p["p1"])]
            st, q = kn.ik(self.geo, *pt, elbow=p["elbow"], current=p["q"], limits=self.limits())
            q = list(q) if q else p["q"]
            p["q"] = q
        for a, v in zip(self.axes, q):
            a.mode, a.ref = "TRACK", v
        done = (p.get("stopping") and p["sd"] <= 0) or (not p.get("stopping") and p["t"] >= p["pr"]["T"])
        if done:
            self.plan = None
            self.settle = True
            self.settle_t = self.t

    # -- homing -----------------------------------------------------------------------------
    def home_axis(self, a: Axis):
        a.mode = "HOMING"
        a.homed = False
        a.home_step = "fast"

    def step_homing(self, a: Axis):
        smin, _ = a.plant.switches()
        c = a.c
        if a.home_step == "fast":
            if smin:
                a.home_step = "release"
                return 0.0
            return -c["homeduty"]
        if a.home_step == "release":
            if not smin:
                a.zero = a.plant.counts() - round(c["homeoff"] * a.cpu)
                a.homed = True
                a.mode, a.ref = "IDLE", a.pos()
                a.pid.reset(a.pos())
                self.emit(f"evt {a.name} home_done off={c['homeoff']:.3f} shift=0.0000")
                lo, hi = a.soft()
                if not lo <= a.pos() <= hi:
                    a.mode, a.target = "POSITION", min(hi, max(lo, a.pos()))
                return 0.0
            return c["homeslow"]
        return 0.0

    def step_home_all(self):
        s = self.home_seq
        a1, a2, a3 = self.axes
        if s == 1:
            self.home_axis(a1)
            self.home_seq = 2
        elif s == 2 and a1.mode != "HOMING":
            self.home_axis(a3)
            self.home_seq = 3
        elif s == 3 and a3.mode != "HOMING" and a1.mode != "POSITION":
            a1.mode, a1.target = "POSITION", min(a1.c["softmax"], self.gcfg["homesafe"])
            a3.mode, a3.target = "POSITION", self.gcfg["homesafe3"]
            self.home_seq = 4
        elif s == 4 and a1.mode != "POSITION" and a3.mode != "POSITION":
            self.home_axis(a2)
            self.home_seq = 5
        elif s == 5 and a2.mode not in ("HOMING", "POSITION"):
            self.home_seq = 0
            self.emit("evt robot homeall_done")

    # -- bucle de simulación ----------------------------------------------------------------
    def tick(self):
        with self.lock:
            self.t += DT
            if self.plan:
                self.step_plan()
            if self.home_seq:
                self.step_home_all()
            for a in self.axes:
                drive, duty = "coast", 0.0
                if a.mode in ("IDLE", "TRACK"):
                    lo, hi = a.soft()
                    duty = a.pid.update(a.c, min(hi, max(lo, a.ref)), a.pos(), DT, a.c["ff"])
                    drive = "pwm" if duty else "brake"
                elif a.mode == "POSITION":
                    e = a.target - a.ref
                    v = math.copysign(min(a.c["vmax"], math.sqrt(2 * a.c["amax"] * abs(e))), e)
                    a.refv += max(-a.c["amax"] * DT, min(a.c["amax"] * DT, v - a.refv))
                    nref = a.ref + a.refv * DT
                    if (e > 0 and nref >= a.target) or (e < 0 and nref <= a.target) or e == 0:
                        nref, a.refv = a.target, 0.0
                    a.ref = nref
                    duty = a.pid.update(a.c, a.ref, a.pos(), DT, a.c["ff"])
                    drive = "pwm" if duty else "brake"
                    if a.ref == a.target and abs(a.pos() - a.target) < 0.5:
                        a.mode = "IDLE"
                        self.emit(f"evt {a.name} move_done pos={a.pos():.3f} err={a.pos() - a.target:.3f}")
                elif a.mode == "OPEN_LOOP":
                    if self.t >= a.ol_until:
                        a.mode, a.ref = "IDLE", a.pos()
                        a.pid.reset(a.pos())
                        self.emit(f"evt {a.name} pwm_done {a.pos():.4g} 0")
                    else:
                        duty, drive = a.ol_duty, "pwm"
                elif a.mode == "HOMING":
                    duty = self.step_homing(a)
                    drive = "pwm" if duty else "brake"
                smin, smax = a.plant.switches()
                if (smin and duty < 0) or (smax and duty > 0):
                    duty, drive = 0.0, "brake"
                a.duty = duty
                a.plant.step(duty, drive, DT)
            if self.settle:
                ok = all(abs(a.ref - a.pos()) < tol for a, tol in zip(self.axes, (0.5, 0.3, 0.5)))
                if ok or self.t - self.settle_t > 1.5:
                    self.settle = False
                    self.emit(f"evt robot move_done settled={1 if ok else 0}")
            if self.grip_on:
                target = (self.grip_us - 500) * 180 / 2000
                d = target - self.grip_angle
                step = self.plantcfg["servo_speed_deg_s"] * DT
                self.grip_angle += d if abs(d) < step else math.copysign(step, d)
            if self.owner and not self.busy() and self.prog is None and self.t - self.owner_t > 5.0:
                self.emit(f"evt ctrl released {self.owner}")
                self.owner = None
            self.update_state()
            self.step_program()

    def update_state(self):
        if self.estop_:
            s = "ESTOP"
        elif self.fault:
            s = "FAULT"
        elif all(a.mode == "DISABLED" for a in self.axes):
            s = "DISABLED"
        elif self.home_seq or any(a.mode == "HOMING" for a in self.axes):
            s = "HOMING"
        elif self.prog and self.prog.get("paused"):
            s = "PAUSED"
        elif self.prog:
            s = "AUTO"
        elif self.plan and self.plan["kind"] == "jog":
            s = "MANUAL"
        elif self.busy():
            s = "MOVING"
        elif all(a.homed for a in self.axes):
            s = "READY"
        else:
            s = "ENABLED"
        if s != self.state:
            self.state = s
            self.emit(f"evt robot state {s}")

    # -- programas ------------------------------------------------------------------------------
    def start_program(self, name, text):
        errs = check_syntax(text)
        if errs:
            return "SYNTAX", errs[0]
        self.prog = dict(name=name, stack=[[text.splitlines(), 0, []]], wait=0.0, paused=False, n=0)
        self.emit("evt prog start")
        return None, ""

    def step_program(self):
        p = self.prog
        if not p or p["paused"] or self.busy() or (self.grip_on and self.t - self.grip_t < self.grip["movems"] / 1000):
            return
        if self.t < p["wait"]:
            return
        while p["stack"]:
            lines, i, loops = p["stack"][-1]
            if i >= len(lines):
                p["stack"].pop()
                continue
            line = lines[i].strip()
            p["stack"][-1][1] = i + 1
            if not line or line.startswith(("//", ";", "# ")):
                continue
            parts = line.split()
            cmd = parts[0].lower()
            if cmd == "loop":
                loops.append([i + 1, int(parts[1])])
                continue
            if cmd == "endloop":
                loops[-1][1] -= 1
                if loops[-1][1] > 0:
                    p["stack"][-1][1] = loops[-1][0]
                else:
                    loops.pop()
                continue
            if cmd == "wait":
                p["wait"] = self.t + int(parts[1]) / 1000
                return
            if cmd == "end":
                p["stack"] = []
                break
            if cmd == "call":
                if parts[1] not in self.programs:
                    self.prog = None
                    self.emit(f"evt prog error line={i + 1} err=NOT_FOUND")
                    return
                p["stack"].append([self.programs[parts[1]].splitlines(), 0, []])
                return
            resp = self.execute(line, "prog")
            p["n"] += 1
            if resp.startswith("err"):
                self.prog = None
                self.emit(f"evt prog error line={i + 1} err={resp.split()[1]}")
                self.plan = None
                return
            self.emit(f"evt prog line {i + 2} 0")
            return
        self.prog = None
        self.emit(f"evt prog done {p['n']} 0")

    # -- intérprete -------------------------------------------------------------------------------
    CTRL = {"en", "dis", "clear", "pwm", "zero", "home", "cal", "movej", "movel", "move", "rel", "speed", "jog",
            "jogc", "hb", "stack", "grip", "gripus", "gripcfg", "gripcal", "gripoff", "set", "save", "load",
            "defaults", "reset"}
    MANUAL = {"en", "pwm", "zero", "cal", "jog", "jogc", "stack", "defaults", "home", "movej", "movel", "move",
              "rel", "grip", "gripus", "gripcfg", "gripcal", "gripoff", "set", "save", "load", "speed"}

    def execute(self, line: str, ch: str) -> str:
        """Ejecuta una línea; devuelve la salida (líneas '# ...' + 'ok/err')."""
        with self.lock:
            parts = line.split()
            if not parts:
                return ""
            cmd = parts[0].lower()
            info: list[str] = []
            if cmd in self.CTRL and ch != "prog":
                if self.prog and cmd in self.MANUAL:
                    return "err BUSY programa en curso"
                if self.owner not in (None, ch):
                    return f"err NOT_CONTROLLER controla {self.owner}"
                if self.owner is None:
                    self.owner = ch
                    self.emit(f"evt ctrl taken {ch}")
                self.owner_t = self.t
            try:
                r = self.dispatch(cmd, parts[1:], info, ch)
            except (ValueError, IndexError):
                r = "err BAD_ARG"
            return "".join(f"# {i}\n" for i in info) + r

    def dispatch(self, cmd, a, info, ch):  # noqa: C901 - tabla de comandos
        f = lambda i: float(a[i])  # noqa: E731
        ax = lambda i: NAMES.index(a[i].lower())  # noqa: E731
        if cmd == "ping":
            return "ok pong"
        if cmd == "ver":
            return "ok fw=1.0.0 app=fake"
        if cmd == "info":
            return f"ok fw=1.0.0 app=fake reset=sim heap=0 bt=sim uptime_s={int(self.t)} ctrl={self.owner or 'none'}"
        if cmd == "help":
            info.extend(["ping", "status", "movej <j1> <j2> <j3>", "movel <x> <y> <z>", "..."])
            return "ok n=50"
        if cmd == "mode":
            return f"ok {self.state}"
        if cmd == "status":
            for x in self.axes:
                info.append(f"{x.name} mode={x.mode} pos={x.pos():.3f} ref={x.ref:.3f} duty={x.duty:.3f} homed={int(x.homed)}")
            return (f"ok state={self.state} homed={','.join(str(int(x.homed)) for x in self.axes)} ctrl={self.owner or 'none'} "
                    f"speed={self.gcfg['speed']:.0f} prog={self.prog['name'] if self.prog else '-'}")
        if cmd == "pos":
            q = self.q()
            x, y, z, _ = kn.fk(self.geo, *q)
            return f"ok j1={q[0]:.3f} j2={q[1]:.3f} j3={q[2]:.3f} x={x:.2f} y={y:.2f} z={z:.2f}"
        if cmd == "enc":
            return "ok " + " ".join(f"{x.name}={x.plant.counts()}" for x in self.axes)
        if cmd == "lim":
            for x in self.axes:
                mn, mx = x.plant.switches()
                info.append(f"{x.name} min pulsado={int(mn)}")
                info.append(f"{x.name} max pulsado={int(mx)}")
            return "ok"
        if cmd == "selftest":
            info.append("PASS simulador")
            return "ok pass=1 fail=0"
        if cmd == "en":
            if self.estop_:
                return "err ESTOP"
            if self.fault:
                return "err FAULT"
            for x in self.axes:
                x.enable()
            return "ok"
        if cmd == "dis":
            self.plan, self.prog, self.home_seq = None, None, 0
            for x in self.axes:
                x.mode = "DISABLED"
            return "ok"
        if cmd == "stop":
            self.stop()
            return "ok"
        if cmd == "estop":
            self.estop_ = True
            self.plan, self.prog, self.home_seq, self.settle = None, None, 0, False
            for x in self.axes:
                x.mode = "DISABLED"
            self.emit("evt robot estop")
            return "ok"
        if cmd == "clear":
            self.estop_ = self.fault = False
            for x in self.axes:
                x.mode = "DISABLED"
            self.update_state()
            return "ok"
        if cmd == "release":
            if self.owner == ch:
                self.owner = None
                self.emit(f"evt ctrl released {ch}")
            return "ok"
        if cmd == "pwm":
            i, d = ax(0), f(1)
            if self.estop_:
                return "err ESTOP"
            x = self.axes[i]
            if x.mode == "DISABLED":
                return "err DISABLED"
            ms = min(float(a[2]) if len(a) > 2 else 500, 2000)
            x.mode, x.ol_duty, x.ol_until = "OPEN_LOOP", max(-x.c["maxduty"], min(x.c["maxduty"], d)), self.t + ms / 1000
            return f"ok duty={x.ol_duty:.3f} ms={ms:.0f}"
        if cmd == "zero":
            self.axes[ax(0)].zero_at(f(1) if len(a) > 1 else 0.0)
            return "ok"
        if cmd == "home":
            e = "ESTOP" if self.estop_ else ("FAULT" if self.fault else None)
            if e:
                return f"err {e}"
            if self.busy():
                return "err BUSY"
            if a[0].lower() == "all":
                if any(x.mode == "DISABLED" for x in self.axes):
                    return "err DISABLED"
                self.home_seq = 1
                return "ok"
            x = self.axes[ax(0)]
            if x.mode == "DISABLED":
                return "err DISABLED"
            self.home_axis(x)
            return "ok"
        if cmd == "cal":
            return "err BAD_ARG cal no disponible en el simulador Python (usa el SIL)"
        if cmd in ("movej", "move", "rel"):
            if cmd == "movej":
                qt = [f(0), f(1), f(2)]
            else:
                qt = self.qref()
                i = ax(0)
                qt[i] = f(1) if cmd == "move" else qt[i] + f(1)
            e = self.movej(qt)
            return f"err {e}" if e else f"ok t={self.plan['pr']['T'] if self.plan else 0:.2f}"
        if cmd == "movel":
            e = self.movel(f(0), f(1), f(2))
            return f"err {e}" if e else f"ok t={self.plan['pr']['T'] if self.plan else 0:.2f}"
        if cmd == "speed":
            if a:
                v = f(0)
                if not 1 <= v <= 100:
                    return "err BAD_ARG 1..100"
                self.gcfg["speed"] = v
            return f"ok speed={self.gcfg['speed']:.0f}"
        if cmd == "jog":
            v = [0.0, 0.0, 0.0]
            v[ax(0)] = max(-1.0, min(1.0, f(1)))
            e = self.jog(v)
            return f"err {e}" if e else "ok"
        if cmd == "jogc":
            e = self.jog([f(0), f(1), f(2)], cart=True)
            return f"err {e}" if e else "ok"
        if cmd == "hb":
            self.jog_t = self.t
            return "ok"
        if cmd == "fk":
            q = [f(0), f(1), f(2)] if len(a) >= 3 else self.q()
            x, y, z, phi = kn.fk(self.geo, *q)
            return f"ok x={x:.3f} y={y:.3f} z={z:.3f} phi={phi:.3f} det={kn.jacobian_det(self.geo, q[2]):.1f}"
        if cmd == "ik":
            elbow = a[3] if len(a) > 3 else "auto"
            st, q = kn.ik(self.geo, f(0), f(1), f(2), elbow=elbow, current=self.qref(), limits=self.limits())
            if st != kn.OK:
                return f"err {st}"
            return f"ok j1={q[0]:.3f} j2={q[1]:.3f} j3={q[2]:.3f} codo={'+' if q[2] >= 0 else '-'}"
        if cmd == "p":
            return self.cmd_point(a, info, ch)
        if cmd == "prog":
            return self.cmd_prog(a, info, ch)
        if cmd == "stack":
            n, h, appr = int(a[1]), f(3), f(4) if len(a) > 4 else 40.0
            dest = a[2]
            names = [f"{a[0]}{i}" for i in range(1, n + 1)]
            if dest not in self.points or any(nm not in self.points for nm in names):
                return "err NOT_FOUND"
            lines = []
            for i, nm in enumerate(names):
                lv = i * h
                lines += [f"p go {nm} {appr:.2f}", "grip open", f"p gol {nm} 0.00", "grip close", f"p gol {nm} {appr:.2f}",
                          f"p go {dest} {lv + appr:.2f}", f"p gol {dest} {lv:.2f}", "grip open", f"p gol {dest} {lv + appr:.2f}"]
            e, msg = self.start_program("_stack", "\n".join(lines))
            return f"err {e} {msg}" if e else "ok"
        if cmd in ("grip", "gripus"):
            if self.estop_:
                return "err ESTOP"
            g = self.grip
            if cmd == "grip":
                deg = g["open"] if a[0] == "open" else (g["close"] if a[0] == "close" else f(0))
                deg = max(g["min"], min(g["max"], deg))
                us = g["us0"] + (g["us180"] - g["us0"]) * deg / 180
            else:
                us = max(400, min(2600, f(0)))
                deg = (us - g["us0"]) * 180 / (g["us180"] - g["us0"])
            self.grip_us, self.grip_on, self.grip_t = us, True, self.t
            return f"ok deg={deg:.1f} us={us:.0f}"
        if cmd == "gripcfg":
            self.grip["min"], self.grip["max"] = f(0), f(1)
            return "ok"
        if cmd == "gripcal":
            self.grip["us0"], self.grip["us180"] = f(0), f(1)
            return "ok"
        if cmd == "gripoff":
            self.grip_on = False
            return "ok"
        if cmd == "pid":
            c = self.axes[ax(0)].c
            if len(a) >= 4:
                if self.owner not in (None, ch):
                    return f"err NOT_CONTROLLER controla {self.owner}"
                c["kp"], c["ki"], c["kd"] = f(1), f(2), f(3)
            return f"ok kp={c['kp']:.5g} ki={c['ki']:.5g} kd={c['kd']:.5g}"
        if cmd == "set":
            grp, key, v = a[0].lower(), a[1].lower(), f(2)
            tgt = self.grip if grp == "grip" else (self.gcfg if grp == "geom" else self.axes[NAMES.index(grp)].c)
            if key not in tgt:
                return f"err BAD_ARG {key}"
            if key in ("kp", "ki", "kd", "maxduty", "vmax", "amax") and v < 0:
                return f"err OUT_OF_RANGE {key}"
            tgt[key] = v
            return f"ok {key}={v:g}"
        if cmd == "get":
            grp = a[0].lower()
            tgt = self.grip if grp == "grip" else (self.gcfg if grp == "geom" else self.axes[NAMES.index(grp)].c)
            info.extend(f"{k}={v:g}" for k, v in tgt.items())
            return f"ok n={len(tgt)}"
        if cmd == "params":
            for x in self.axes:
                info.extend(f"set {x.name} {k} {v:.7g}" for k, v in x.c.items())
            info.extend(f"set grip {k} {v:.7g}" for k, v in self.grip.items())
            info.extend(f"set geom {k} {v:.7g}" for k, v in self.gcfg.items())
            return f"ok n={len(info)}"
        if cmd in ("save", "load", "defaults"):
            return "ok"
        if cmd == "geom":
            lo, hi = kn.reach(self.geo)
            return f"ok L1={self.geo.L1:.3f} L3={self.geo.L3:.3f} z0={self.geo.z0:.3f} rmin={lo:.1f} rmax={hi:.1f}"
        if cmd == "stream":
            return "ok" if a[0] == "off" else "ok cols=D,t_ms,q1,q2,q3,r1,r2,r3,u1,u2,u3,x,y,z,state"
        if cmd == "log":
            info.extend(self.log)
            return f"ok n={len(self.log)}"
        if cmd == "reset":
            self.estop_ = True
            return "ok"
        return f"err UNKNOWN_CMD {cmd}"

    def cmd_point(self, a, info, ch):
        sub = a[0].lower()
        if sub == "list":
            for p in self.points.values():
                g = f"{p.grip:.1f}" if p.grip is not None else ""
                info.append(f"{p.name},{p.j1:.3f},{p.j2:.3f},{p.j3:.3f},{g}")
            return f"ok n={len(self.points)}"
        if self.prog and ch != "prog":
            return "err BUSY programa en curso"
        if self.owner not in (None, ch) and ch != "prog":
            return f"err NOT_CONTROLLER controla {self.owner}"
        name = a[1]
        if sub == "save":
            if not valid_name(name):
                return "err BAD_ARG"
            if not self.all_homed():
                return "err NOT_HOMED"
            q = self.q()
            self.points[name] = Point(name, *q, self.grip_angle if self.grip_on else None)
            return "ok"
        if sub in ("go", "gol"):
            if name not in self.points:
                return f"err NOT_FOUND {name}"
            p = self.points[name]
            dz = float(a[2]) if len(a) > 2 else 0.0
            if sub == "gol":
                x, y, z, _ = kn.fk(self.geo, *p.q())
                e = self.movel(x, y, z + dz)
            else:
                e = self.movej([p.j1, p.j2 + dz, p.j3])
            return f"err {e} {name}" if e else "ok"
        if sub == "del":
            if self.points.pop(name, None) is None:
                return f"err NOT_FOUND {name}"
            return "ok"
        if sub == "ren":
            if name not in self.points or not valid_name(a[2]) or a[2] in self.points:
                return "err BAD_ARG"
            p = self.points.pop(name)
            p.name = a[2]
            self.points[p.name] = p
            return "ok"
        if sub == "put":
            if not valid_name(name):
                return "err BAD_ARG nombre: 1..15 [A-Za-z0-9_]"
            grip = float(a[5]) if len(a) > 5 else None
            self.points[name] = Point(name, float(a[2]), float(a[3]), float(a[4]), grip)
            return "ok"
        return "err BAD_ARG p save|go|gol|list|del|put|ren"

    def cmd_prog(self, a, info, ch):
        sub = a[0].lower()
        if sub == "list":
            for n, t in self.programs.items():
                info.append(f"{n}.rbt {len(t.encode())}")
            return f"ok n={len(self.programs)}"
        if sub == "status":
            st = "RUNNING" if self.prog and not self.prog["paused"] else ("PAUSED" if self.prog else "IDLE")
            return f"ok state={st} name={self.prog['name'] if self.prog else '-'}"
        if sub == "cat":
            if a[1] not in self.programs:
                return f"err NOT_FOUND {a[1]}"
            info.extend(f"{i}: {l}" for i, l in enumerate(self.programs[a[1]].splitlines(), 1))
            return f"ok lines={len(self.programs[a[1]].splitlines())}"
        if self.owner not in (None, ch) and ch != "prog":
            return f"err NOT_CONTROLLER controla {self.owner}"
        if sub == "pause":
            if self.prog:
                self.prog["paused"] = True
                self.stop_motion_only()
            return "ok"
        if sub == "resume":
            if self.prog:
                self.prog["paused"] = False
            return "ok"
        if sub == "stop":
            self.stop()
            return "ok"
        if sub == "run":
            if self.estop_:
                return "err ESTOP"
            if a[1] not in self.programs:
                return f"err NOT_FOUND {a[1]}"
            if self.busy() or self.prog:
                return "err BUSY"
            e, msg = self.start_program(a[1], self.programs[a[1]])
            return f"err {e} {msg}" if e else "ok"
        if sub == "del":
            if self.programs.pop(a[1], None) is None:
                return f"err NOT_FOUND {a[1]}"
            return "ok"
        if sub == "put":
            return "ok ready"
        return "err BAD_ARG"

    def stop_motion_only(self):
        if self.plan:
            self.plan["stopping"] = True

    def telemetry(self) -> str:
        q = self.q()
        x, y, z, _ = kn.fk(self.geo, *q)
        r = [ax.ref for ax in self.axes]
        u = [ax.duty for ax in self.axes]
        return (f"D,{int(self.t * 1000)},{q[0]:.3f},{q[1]:.3f},{q[2]:.3f},{r[0]:.3f},{r[1]:.3f},{r[2]:.3f},"
                f"{u[0]:.3f},{u[1]:.3f},{u[2]:.3f},{x:.2f},{y:.2f},{z:.2f},{self.state}")


class Server:
    """Servidor TCP: cada cliente es un canal (el 1º 'usb', el 2º 'bt', el 3º 'tcp')."""

    def __init__(self, robot: FakeRobot, port: int, speed: float = 1.0):
        self.robot, self.port, self.speed = robot, port, speed
        self.clients: dict[socket.socket, dict] = {}
        self.stop_flag = threading.Event()

    def run(self):
        ls = socket.socket()
        ls.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        ls.bind(("127.0.0.1", self.port))
        ls.listen(4)
        ls.setblocking(False)
        print(f"SIM (Python) listo en socket://127.0.0.1:{self.port}", flush=True)
        t_wall = time.perf_counter()
        sim_t0 = self.robot.t
        while not self.stop_flag.is_set():
            try:
                c, _ = ls.accept()
                c.setblocking(False)
                used = {v["ch"] for v in self.clients.values()}
                ch = next((x for x in ("usb", "bt", "tcp") if x not in used), None)
                if ch is None:
                    c.close()
                else:
                    self.clients[c] = {"ch": ch, "buf": b"", "stream": 0, "last": 0.0, "upload": None}
                    c.sendall(f"# Robot SCARA R-P-R fw 1.0.0 (fake) canal={ch}\n"
                              "# Ejes DESHABILITADOS. 'help' para ver los comandos.\n".encode())
            except BlockingIOError:
                pass
            for c, st in list(self.clients.items()):
                try:
                    data = c.recv(4096)
                    if not data:
                        raise ConnectionError
                    st["buf"] += data
                except BlockingIOError:
                    pass
                except (ConnectionError, OSError):
                    self.drop(c)
                    continue
                while b"\n" in st["buf"]:
                    raw, st["buf"] = st["buf"].split(b"\n", 1)
                    self.handle(c, st, raw.decode(errors="replace").strip())
            # tiempo simulado al ritmo de speed
            target = sim_t0 + (time.perf_counter() - t_wall) * self.speed
            n = 0
            while self.robot.t < target and n < 400:
                self.robot.tick()
                n += 1
            ev = self.robot.events
            self.robot.events = []
            out = "".join(e + "\n" for e in ev).encode()
            for c, st in list(self.clients.items()):
                try:
                    if out:
                        c.sendall(out)
                    if st["stream"] and self.robot.t - st["last"] >= st["stream"] / 1000:
                        st["last"] = self.robot.t
                        c.sendall((self.robot.telemetry() + "\n").encode())
                except OSError:
                    self.drop(c)
            time.sleep(0.001)

    def drop(self, c):
        st = self.clients.pop(c, None)
        if st and self.robot.owner == st["ch"]:
            if self.robot.busy():
                self.robot.stop()
                self.robot.emit(f"evt robot bt_lost {st['ch']}")
            self.robot.owner = None
        try:
            c.close()
        except OSError:
            pass

    def handle(self, c, st, line):
        rid = ""
        if st["upload"] is not None:
            body = line
            if line.startswith("#") and line[1:2].isdigit():
                rid, _, body = line[1:].partition(" ")
                rid = f"#{rid} "
            if body.strip() == ".":
                name, text = st["upload"]
                st["upload"] = None
                errs = check_syntax(text)
                resp = f"err SYNTAX {errs[0]}" if errs else f"ok bytes={len(text.encode())}"
                if not errs:
                    self.robot.programs[name] = text
                c.sendall((rid + resp + "\n").encode())
            else:
                st["upload"] = (st["upload"][0], st["upload"][1] + line + "\n")
            return
        if not line or line.startswith(("# ", "//", ";")):
            return
        if line.startswith("#") and line[1:2].isdigit():
            num, _, line = line[1:].partition(" ")
            rid = f"#{num} "
        parts = line.split()
        if len(line) > 120:
            c.sendall((rid + "err TOO_LONG max 120 caracteres\n").encode())
            return
        out = self.robot.execute(line, st["ch"])
        if parts and parts[0] == "stream" and len(parts) > 1:
            st["stream"] = 0 if parts[1] == "off" else int(parts[1])
        if parts[:2] == ["prog", "put"] and out.startswith("ok"):
            st["upload"] = (parts[2], "")
        lines = out.split("\n")
        body = "".join(l + "\n" for l in lines[:-1]) + rid + lines[-1] + "\n"
        c.sendall(body.encode())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=7777)
    ap.add_argument("--speed", type=float, default=1.0, help="factor de tiempo (1 = tiempo real)")
    ap.add_argument("--allow-no-home", action="store_true")
    ap.add_argument("--data", default=str(ROOT / "firmware" / "data"))
    a = ap.parse_args(argv)
    Server(FakeRobot(Path(a.data), a.allow_no_home), a.port, a.speed).run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
