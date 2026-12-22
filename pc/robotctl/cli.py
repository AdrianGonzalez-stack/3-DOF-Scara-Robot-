"""Línea de comandos: python -m robotctl <orden> [--port URL] ...

Órdenes:
  ports                      lista los puertos serie (USB y Bluetooth SPP)
  monitor                    consola interactiva (escribe órdenes; Ctrl+C sale)
  send "<cmd>" [...]         envía órdenes y muestra la respuesta
  log --seconds S [--cmd ..] guarda la telemetría (stream) en datos/raw/<fecha>_<nombre>.csv
  calibrate --axis j1 --travel 180   cal + espera del evento + parámetros resultantes
  points pull|push [--file f.csv]    sincroniza puntos con el robot
  prog put <f.rbt> | run <nombre>    sube o ejecuta programas
  tune --axis j2 --amp 10    escalón (move relativo) con registro y métricas
  params pull|push [--file f.txt]    exporta/importa todos los parámetros (órdenes set)
  latency [--n 50]           latencia de ida y vuelta (ping)

Puerto: --port COM5 | --port socket://127.0.0.1:7777 (simulador). Por defecto ROBOT_PORT o el simulador.
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import statistics
import sys
import threading
import time
from pathlib import Path

from . import points as pts
from . import programs as progs
from . import protocol as P
from .link import RobotLink

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "datos" / "raw"
DEFAULT_PORT = os.environ.get("ROBOT_PORT", "socket://127.0.0.1:7777")


def _link(a) -> RobotLink:
    return RobotLink(a.port, timeout=a.timeout).open()


def cmd_ports(a) -> int:
    from serial.tools import list_ports
    for p in list_ports.comports():
        kind = "Bluetooth" if "bluetooth" in (p.description or "").lower() or "BTHENUM" in (p.hwid or "") else "USB/serie"
        print(f"{p.device:10s} {kind:10s} {p.description}")
    return 0


def cmd_monitor(a) -> int:
    with _link(a) as link:
        link.on_line.append(lambda l: print(l))
        print(f"# conectado a {a.port}. Escribe órdenes (Ctrl+C para salir)")
        try:
            for line in sys.stdin:
                if line.strip():
                    link.send_raw(line.strip())
        except KeyboardInterrupt:
            pass
    return 0


def cmd_send(a) -> int:
    rc = 0
    with _link(a) as link:
        for c in a.commands:
            try:
                r = link.request(c, timeout=a.timeout, check=False)
                for i in r.info:
                    print("# " + i)
                print(r.raw)
                rc = rc or (0 if r.ok else 1)
            except TimeoutError as e:
                print(f"timeout: {e}")
                rc = 2
    return rc


def stamp(name: str) -> Path:
    RAW.mkdir(parents=True, exist_ok=True)
    return RAW / f"{dt.datetime.now():%Y%m%d_%H%M%S}_{name}.csv"


def cmd_log(a) -> int:
    out = Path(a.out) if a.out else stamp(a.name)
    rows = []
    with _link(a) as link:
        lock = threading.Lock()
        link.on_line.append(lambda l: (lock.acquire(), rows.append(l), lock.release()) if l[:2] in ("D,", "S,", "T,", "H,", "K,") else None)
        link.request(f"stream {a.period}")
        for c in a.cmd or []:
            print(link.request(c, check=False).raw)
        time.sleep(a.seconds)
        link.request("stream off", check=False)
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("tipo," + ",".join(P.TELEMETRY_COLS) + "\n")
        for r in rows:
            fh.write(r + "\n")
    print(f"{len(rows)} líneas -> {out}")
    return 0


def cmd_calibrate(a) -> int:
    with _link(a) as link:
        link.request("en")
        link.drain_events()
        link.request(f"cal {a.axis} {a.travel}")
        ev = link.wait_event("cal_done", source=a.axis, timeout=a.wait,
                             fail_names=("cal_fail", "fault", "estop", "stall"))
        print(ev.raw)
        for line in link.request(f"get {a.axis}").info:
            print("# " + line)
        if a.save:
            link.request("save")
            print("guardado en flash")
    return 0


def cmd_points(a) -> int:
    with _link(a) as link:
        if a.action == "pull":
            p = pts.pull(link)
            out = a.file or str(ROOT / "datos" / "puntos" / f"{dt.datetime.now():%Y%m%d_%H%M%S}_puntos.csv")
            pts.save(p, out)
            print(f"{len(p)} puntos -> {out}")
        else:
            n = pts.push(link, pts.load(a.file))
            print(f"{n} puntos enviados")
    return 0


def cmd_prog(a) -> int:
    with _link(a) as link:
        if a.action == "put":
            print(progs.put_file(link, a.target))
        else:
            ev = progs.run(link, a.target, wait=True, timeout=a.wait)
            print(ev.raw)
    return 0


def cmd_tune(a) -> int:
    out = stamp(f"escalon_{a.axis}")
    rows = []
    with _link(a) as link:
        if a.pid:
            link.request(f"pid {a.axis} {a.pid}")
        link.on_telemetry.append(rows.append)
        link.request("stream 10")
        time.sleep(0.3)
        link.request(f"rel {a.axis} {a.amp}")
        time.sleep(a.seconds)
        link.request("stream off", check=False)
    idx = {"j1": ("q1", "r1", "u1"), "j2": ("q2", "r2", "u2"), "j3": ("q3", "r3", "u3")}[a.axis]
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("t_ms,ref,pos,duty\n")
        for r in rows:
            fh.write(f"{r['t_ms']:.0f},{r[idx[1]]},{r[idx[0]]},{r[idx[2]]}\n")
    try:
        sys.path.insert(0, str(ROOT / "pc"))
        from analysis.step_metrics import metrics_from_csv
        print(metrics_from_csv(out))
    except Exception as e:  # noqa: BLE001
        print(f"(sin métricas: {e})")
    print(f"-> {out}")
    return 0


def cmd_params(a) -> int:
    with _link(a) as link:
        if a.action == "pull":
            lines = [l for l in link.request("params").info if l.startswith("set ")]
            out = Path(a.file or stamp("params").with_suffix(".txt"))
            out.write_text("\n".join(lines) + "\n", encoding="utf-8")
            print(f"{len(lines)} parámetros -> {out}")
        else:
            n = 0
            for line in Path(a.file).read_text(encoding="utf-8").splitlines():
                if line.startswith("set "):
                    r = link.request(line, check=False)
                    if not r.ok:
                        print(f"{line} -> {r.raw}")
                    n += 1
            print(f"{n} parámetros enviados (usa 'save' para guardarlos en flash)")
    return 0


def cmd_latency(a) -> int:
    with _link(a) as link:
        t = []
        for _ in range(a.n):
            t0 = time.perf_counter()
            link.request("ping")
            t.append((time.perf_counter() - t0) * 1000)
        t.sort()
        p95 = t[int(0.95 * (len(t) - 1))]
        print(f"ida y vuelta ping (n={a.n}): media {statistics.mean(t):.1f} ms · p95 {p95:.1f} ms · máx {max(t):.1f} ms")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="robotctl", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", default=DEFAULT_PORT)
    ap.add_argument("--timeout", type=float, default=5.0)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("ports").set_defaults(fn=cmd_ports)
    sub.add_parser("monitor").set_defaults(fn=cmd_monitor)
    s = sub.add_parser("send"); s.add_argument("commands", nargs="+"); s.set_defaults(fn=cmd_send)
    s = sub.add_parser("log"); s.add_argument("--seconds", type=float, default=5); s.add_argument("--period", type=int, default=10)
    s.add_argument("--cmd", action="append"); s.add_argument("--name", default="log"); s.add_argument("--out"); s.set_defaults(fn=cmd_log)
    s = sub.add_parser("calibrate"); s.add_argument("--axis", required=True); s.add_argument("--travel", type=float, required=True)
    s.add_argument("--wait", type=float, default=120); s.add_argument("--save", action="store_true"); s.set_defaults(fn=cmd_calibrate)
    s = sub.add_parser("points"); s.add_argument("action", choices=["pull", "push"]); s.add_argument("--file"); s.set_defaults(fn=cmd_points)
    s = sub.add_parser("prog"); s.add_argument("action", choices=["put", "run"]); s.add_argument("target")
    s.add_argument("--wait", type=float, default=600); s.set_defaults(fn=cmd_prog)
    s = sub.add_parser("tune"); s.add_argument("--axis", required=True); s.add_argument("--amp", type=float, default=10)
    s.add_argument("--seconds", type=float, default=3); s.add_argument("--pid", help="'kp ki kd'"); s.set_defaults(fn=cmd_tune)
    s = sub.add_parser("params"); s.add_argument("action", choices=["pull", "push"]); s.add_argument("--file"); s.set_defaults(fn=cmd_params)
    s = sub.add_parser("latency"); s.add_argument("--n", type=int, default=50); s.set_defaults(fn=cmd_latency)
    a = ap.parse_args(argv)
    try:
        return a.fn(a)
    except P.RobotError as e:
        print(f"err {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
