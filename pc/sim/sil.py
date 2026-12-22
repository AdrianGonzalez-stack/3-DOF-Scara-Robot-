"""Arranque de los simuladores como subproceso.

    with SimProcess("sil") as sim:          # firmware compilado para el PC (sim_native)
        link = RobotLink(sim.url).open()
    with SimProcess("fake") as sim:         # simulador Python (respaldo)

kind="auto" usa el SIL si está compilado (firmware/.pio/build/sim_native/program[.exe]) o lo
compila con PlatformIO; si no se puede, recurre al simulador Python.
"""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FW = ROOT / "firmware"
SIL_BIN = FW / ".pio" / "build" / "sim_native" / ("program.exe" if os.name == "nt" else "program")
PIO = ROOT / "pc" / ".venv" / ("Scripts" if os.name == "nt" else "bin") / ("pio.exe" if os.name == "nt" else "pio")


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def build_sil(quiet: bool = True) -> bool:
    exe = str(PIO) if PIO.exists() else (shutil.which("pio") or "pio")
    r = subprocess.run([exe, "run", "-e", "sim_native"], cwd=FW, capture_output=quiet, text=True)
    return r.returncode == 0 and SIL_BIN.exists()


def sil_available(build: bool = False) -> bool:
    if SIL_BIN.exists():
        return True
    return build and build_sil()


class SimProcess:
    def __init__(self, kind: str = "auto", port: int | None = None, realtime: bool = False,
                 allow_no_home: bool = False, data_dir: str | Path | None = None, plant_ini: str | Path | None = None,
                 trace: str | Path | None = None, speed: float = 20.0):
        self.kind = kind
        self.port = port or free_port()
        self.realtime = realtime
        self.allow_no_home = allow_no_home
        self.speed = speed
        self.trace = trace
        self.plant_ini = plant_ini
        self._tmp = None
        if data_dir is None:
            # Copia de firmware/data para no modificar los ficheros del repositorio
            self._tmp = tempfile.TemporaryDirectory(prefix="sim_data_")
            shutil.copytree(FW / "data", Path(self._tmp.name) / "data")
            data_dir = Path(self._tmp.name) / "data"
        self.data_dir = Path(data_dir)
        self.proc: subprocess.Popen | None = None

    @property
    def url(self) -> str:
        return f"socket://127.0.0.1:{self.port}"

    def start(self) -> "SimProcess":
        kind = self.kind
        if kind == "auto":
            kind = "sil" if sil_available(build=True) else "fake"
        self.kind = kind
        if kind == "sil":
            cmd = [str(SIL_BIN), "--port", str(self.port), "--data", str(self.data_dir)]
            if self.realtime:
                cmd.append("--realtime")
            if self.allow_no_home:
                cmd.append("--allow-no-home")
            if self.plant_ini:
                cmd += ["--plant", str(self.plant_ini)]
            if self.trace:
                cmd += ["--trace", str(self.trace)]
        else:
            cmd = [sys.executable, "-u", str(ROOT / "pc" / "sim" / "fake_robot.py"), "--port", str(self.port),
                   "--data", str(self.data_dir), "--speed", "1" if self.realtime else str(self.speed)]
            if self.allow_no_home:
                cmd.append("--allow-no-home")
        self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        end = time.time() + 20
        while time.time() < end:
            line = self.proc.stdout.readline()
            if "listo" in line:
                return self
            if self.proc.poll() is not None:
                raise RuntimeError(f"el simulador terminó: {line}")
        raise RuntimeError("el simulador no arrancó")

    def stop(self) -> None:
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        if self._tmp:
            self._tmp.cleanup()

    def __enter__(self) -> "SimProcess":
        return self.start()

    def __exit__(self, *a) -> None:
        self.stop()


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="Lanza el simulador (SIL o Python) y espera")
    ap.add_argument("--kind", default="auto", choices=["auto", "sil", "fake"])
    ap.add_argument("--port", type=int, default=7777)
    ap.add_argument("--realtime", action="store_true")
    ap.add_argument("--allow-no-home", action="store_true")
    ap.add_argument("--data", default=None, help="carpeta de datos (por defecto una copia de firmware/data)")
    a = ap.parse_args(argv)
    sim = SimProcess(a.kind, a.port, a.realtime, a.allow_no_home, a.data).start()
    print(f"Simulador {sim.kind} en {sim.url}. Ctrl+C para parar.", flush=True)
    try:
        while sim.proc.poll() is None:
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    sim.stop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
