"""Modelo físico de un eje (mismo que firmware/src/SimPlant.cpp) y utilidades de plant.yaml.

PlantAxis.step(duty, drive, dt) integra: motor DC (R, L, Ke, Kt) a Vs·duty, límite de pico
del TB6612, reductora + transmisión (engranaje/correa/husillo), inercia reflejada, rozamiento
viscoso + Coulomb + estático, holgura, retardo de correa, gravedad en Z y topes mecánicos.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
PLANT_YAML = ROOT / "pc" / "config" / "plant.yaml"
G = 9.81


@dataclass
class AxisParams:
    R: float = 3.0
    L: float = 1.5e-3
    Ke: float = 0.0111
    Kt: float = 0.0111
    Jm: float = 2e-6
    bm: float = 1e-6
    Tcm: float = 1e-3
    static_factor: float = 1.3
    gear_ratio: float = 30.0
    gear_eff: float = 0.7
    linear: bool = False
    trans_ratio: float = 1.0
    lead_mm: float = 8.0
    screw_eff: float = 0.6
    Jload: float = 0.01
    Tcout: float = 0.05
    gravity_mass: float = 0.0
    backlash: float = 0.2
    belt_tau: float = 0.0
    ipeak: float = 3.2
    icont: float = 1.2
    cpr: float = 44.0
    enc_sign: int = 1
    mot_sign: int = 1
    sw_min: float = -90.0
    sw_max: float = 90.0
    hard_margin: float = 3.0
    sw_hyst: float = 0.2
    bounce_ms: float = 2.0
    active_low: int = 1   # como el robot (LIMIT_ACTIVE_LOW 1, medido el 08/11/2026)
    q0: float = 0.0

    def units_per_motor_rad(self) -> float:
        if self.linear:
            return self.lead_mm / (2 * math.pi * self.gear_ratio)
        return 180.0 / math.pi / (self.gear_ratio * self.trans_ratio)

    def counts_per_unit(self) -> float:
        return self.cpr / (2 * math.pi) / self.units_per_motor_rad()


def load_plant(path: str | Path = PLANT_YAML) -> dict:
    d = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    axes = {}
    for name in ("j1", "j2", "j3"):
        kw = dict(d.get("defaults", {}))
        kw.update(d["axes"][name])
        kw["linear"] = bool(kw.get("linear", 0))
        axes[name] = AxisParams(**{k: v for k, v in kw.items() if k in AxisParams.__dataclass_fields__})
    return {"vs": d.get("vs", 12.0), "substep_us": d.get("substep_us", 250), "seed": d.get("seed", 1),
            "servo_speed_deg_s": d.get("servo_speed_deg_s", 600), "axes": axes, "bluetooth": d.get("bluetooth", {})}


def export_ini(plant: dict, path: str | Path) -> Path:
    """Escribe el .ini que lee el SIL (firmware/src/SimPlant.cpp: loadPlantIni)."""
    lines = [f"vs = {plant['vs']}", f"substep_us = {plant['substep_us']}", f"seed = {plant['seed']}",
             f"servo_speed_deg_s = {plant['servo_speed_deg_s']}"]
    keymap = {"static_factor": "static_factor"}
    for i, name in enumerate(("j1", "j2", "j3"), 1):
        p: AxisParams = plant["axes"][name]
        for k, v in p.__dict__.items():
            if isinstance(v, bool):
                v = int(v)
            lines.append(f"j{i}.{keymap.get(k, k)} = {v}")
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")
    return Path(path)


@dataclass
class AxisState:
    theta: float = 0.0   # rad motor
    omega: float = 0.0
    i: float = 0.0
    q_out: float = 0.0
    q_load: float = 0.0
    stuck: bool = True
    over_ms: float = 0.0
    peak_i: float = 0.0
    hit_stop: bool = False


class PlantAxis:
    def __init__(self, p: AxisParams, vs: float = 12.0, substep: float = 250e-6):
        self.p, self.vs, self.h = p, vs, substep
        self.s = AxisState()
        self.set_position(p.q0)

    def set_position(self, q: float) -> None:
        self.s.theta = q / self.p.units_per_motor_rad()
        self.s.q_out = self.s.q_load = q
        self.s.omega = self.s.i = 0.0

    @property
    def q(self) -> float:
        return self.s.q_load

    def counts(self) -> int:
        return int(math.floor(self.s.theta / (2 * math.pi) * self.p.cpr)) * self.p.enc_sign

    def switches(self) -> tuple[bool, bool]:
        return self.s.q_load <= self.p.sw_min, self.s.q_load >= self.p.sw_max

    def step(self, duty: float, drive: str, dt: float) -> None:
        """drive: 'pwm' | 'brake' | 'coast'."""
        n = max(1, int(round(dt / self.h)))
        h = dt / n
        for _ in range(n):
            self._sub(duty, drive, h)

    def _sub(self, duty: float, drive: str, h: float) -> None:
        p, s = self.p, self.s
        k = p.units_per_motor_rad()
        kSI = p.lead_mm * 1e-3 / (2 * math.pi * p.gear_ratio) if p.linear else 1.0 / (p.gear_ratio * p.trans_ratio)
        eff = p.gear_eff * (p.screw_eff if p.linear else 1.0)
        J = p.Jm + p.Jload * kSI * kSI
        if drive == "coast":
            s.i = 0.0
        else:
            V = duty * p.mot_sign * self.vs if drive == "pwm" else 0.0
            s.i += (V - p.R * s.i - p.Ke * s.omega) / p.L * h
            s.i = max(-p.ipeak, min(p.ipeak, s.i))
        if abs(s.i) > p.icont:
            s.over_ms += h * 1000
        s.peak_i = max(s.peak_i, abs(s.i))
        Tm = p.Kt * s.i
        Tg = 0.0
        if p.gravity_mass > 0:
            F = p.gravity_mass * G
            back = 2.0 - 1.0 / max(p.screw_eff, 1e-3)
            Tg = F * kSI / eff if (Tm > 0 or s.omega > 0) else F * kSI * (back * p.gear_eff if back > 0 else 0.0)
        Tc = p.Tcm + p.Tcout * kSI / eff
        Ts = Tc * p.static_factor
        drive_t = Tm - Tg
        sg = lambda v: 1.0 if v > 0 else (-1.0 if v < 0 else 0.0)  # noqa: E731
        if s.stuck or abs(s.omega) < 1e-3:
            if abs(drive_t) <= Ts:
                s.omega, s.stuck = 0.0, True
            else:
                s.stuck = False
                s.omega += (drive_t - sg(drive_t) * Tc) / J * h
        else:
            nw = s.omega + (drive_t - p.bm * s.omega - sg(s.omega) * Tc) / J * h
            if sg(nw) != sg(s.omega) and abs(drive_t) <= Ts:
                s.omega, s.stuck = 0.0, True
            else:
                s.omega = nw
        s.theta += s.omega * h
        qm = s.theta * k
        half = p.backlash / 2
        if qm - s.q_out > half:
            s.q_out = qm - half
        if qm - s.q_out < -half:
            s.q_out = qm + half
        s.q_load = s.q_load + (s.q_out - s.q_load) * (h / (p.belt_tau + h)) if p.belt_tau > 0 else s.q_out
        lo, hi = p.sw_min - p.hard_margin, p.sw_max + p.hard_margin
        s.hit_stop = False
        if s.q_load < lo or s.q_load > hi:
            lim = lo if s.q_load < lo else hi
            dq = lim - s.q_load
            s.q_load = lim
            s.q_out += dq
            s.theta += dq / k
            s.omega, s.stuck, s.hit_stop = 0.0, True, True


def simulate_open_loop(p: AxisParams, duty: float, seconds: float, dt: float = 0.005, vs: float = 12.0):
    """Respuesta en lazo abierto (para identificación): devuelve (t, q, i)."""
    ax = PlantAxis(p, vs)
    ax.set_position((p.sw_min + p.sw_max) / 2)
    t, q, cur = [], [], []
    for k in range(int(seconds / dt)):
        ax.step(duty, "pwm", dt)
        t.append((k + 1) * dt)
        q.append(ax.q)
        cur.append(ax.s.i)
    return t, q, cur
