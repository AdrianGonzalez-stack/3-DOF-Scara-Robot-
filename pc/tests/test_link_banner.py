"""RobotLink frente al banner de arranque: retraso aleatorio, reinicio a mitad de sesión, respuestas sin id.

Robot mínimo por TCP local (sin simulador ni puertos serie). Antes de enviar el banner, lo que recibe lo pierde
(«drop», como el ESP32 arrancando) o lo retiene y lo contesta después («queue», como el SIL al aceptar la conexión).
Entre las líneas "# " de cada respuesta intercala eventos y telemetría, que no deben contar como respuesta.
"""

from __future__ import annotations

import os
import random
import socket
import threading
import time

import pytest

from robotctl import points as pts
from robotctl.link import RobotLink

BANNER = ["# Robot SCARA R-P-R fw 1.0.0 (stub) canal=usb", "# reset=POWERON bt=off heap=200000",
          "# Ejes DESHABILITADOS. 'help' para ver los comandos."]
POINTS = [("q1", 1.0, 20.0, 3.0, 0.0), ("q2", 4.0, 25.0, 6.0, 45.0), ("pila", 170.19, 20.0, 44.048, 90.0)]


class StubRobot:
    def __init__(self, delay: float, mode: str, rng: random.Random, with_id: bool = True):
        self.delay, self.mode, self.rng, self.with_id = delay, mode, rng, with_id
        self.ls = socket.socket()
        self.ls.bind(("127.0.0.1", 0))
        self.ls.listen(1)
        self.url = f"socket://127.0.0.1:{self.ls.getsockname()[1]}"
        self.stop = threading.Event()
        self.conn: socket.socket | None = None
        self.th = threading.Thread(target=self.run, daemon=True)
        self.th.start()

    def run(self) -> None:
        self.ls.settimeout(5.0)
        try:
            c, _ = self.ls.accept()
        except OSError:
            return
        self.conn = c
        c.settimeout(0.002)
        t0, sent, held, buf = time.monotonic(), False, [], b""
        while not self.stop.is_set():
            if not sent and time.monotonic() - t0 >= self.delay:
                self.send_banner()
                sent = True
                for line in held:
                    self.reply(line)
            try:
                data = c.recv(4096)
                if not data:
                    return
                buf += data
            except socket.timeout:
                continue
            except OSError:
                return
            while b"\n" in buf:
                raw, buf = buf.split(b"\n", 1)
                line = raw.decode().strip()
                if sent:
                    self.reply(line)
                elif self.mode == "queue":
                    held.append(line)

    def send(self, line: str) -> None:
        self.conn.sendall((line + "\n").encode())
        if self.rng.random() < 0.3:
            time.sleep(self.rng.uniform(0, 0.003))   # trocea el flujo en el lado del cliente

    def send_banner(self) -> None:
        for line in BANNER:
            self.send(line)

    def noise(self) -> None:
        r = self.rng.random()
        if r < 0.25:
            self.send("evt robot state READY")
        elif r < 0.5:
            self.send("D,1000,0,0,0,0,0,0,0,0,0,385,0,0,READY")

    def reply(self, line: str) -> None:
        rid, _, cmd = line[1:].partition(" ") if line.startswith("#") else ("", "", line)
        tag = f"#{rid} " if rid and self.with_id else ""
        if cmd == "ping":
            self.noise()
            self.send(tag + "ok pong")
        elif cmd == "p list":
            for p in POINTS:
                self.noise()
                self.send("# " + ",".join(str(v) for v in p))
            self.noise()
            self.send(tag + f"ok n={len(POINTS)}")
        elif cmd == "status":
            self.send("# j1 q=175.000 homed=0")
            self.noise()
            self.send(tag + "ok state=DISABLED")
        elif cmd == "reset":   # reinicio: no contesta y vuelve a imprimir el banner
            self.send_banner()
        else:
            self.send(tag + "err UNKNOWN_CMD")

    def close(self) -> None:
        self.stop.set()
        for s in (self.conn, self.ls):
            if s is not None:
                try:
                    s.close()
                except OSError:
                    pass
        self.th.join(timeout=1.0)


def check_session(link: RobotLink) -> None:
    for _ in range(3):
        got = pts.pull(link)   # falla con «línea incompleta» si se le pega una línea del banner
        assert [(p.name, p.j1, p.j2, p.j3) for p in got] == [p[:4] for p in POINTS]
        r = link.request("status")
        assert r.info == ["j1 q=175.000 homed=0"] and r.data["state"] == "DISABLED"
    assert link.request("ping").text == "pong"


def assert_banner_apart(link: RobotLink, exact: bool) -> None:
    """El banner (o lo que quede de él: pyserial vacía la entrada al abrir) nunca acaba en una respuesta."""
    assert all(line in BANNER for line in link.banner + link.unsolicited)
    if exact:   # enviado cuando el puerto ya estaba abierto: llega entero y se reconoce como banner
        assert link.banner == BANNER and not link.unsolicited


def test_banner_random_delay():
    """Banner con retraso aleatorio (0–400 ms) respecto a la conexión; repetir en bucle (ver docs/PRUEBAS.md)."""
    seed = int.from_bytes(os.urandom(4), "little")
    rng = random.Random(seed)
    delay, mode = rng.uniform(0.0, 0.4), rng.choice(["drop", "queue"])
    stub = StubRobot(delay, mode, rng)
    try:
        with RobotLink(stub.url, timeout=2.0, ping_timeout=0.2, ping_retries=10) as link:
            check_session(link)
            assert_banner_apart(link, exact=delay > 0.1)
    except AssertionError as e:
        raise AssertionError(f"seed={seed} delay={delay:.3f} mode={mode}: {e}") from e
    finally:
        stub.close()


@pytest.mark.parametrize("delay", [0.0, 0.05, 0.2])
def test_banner_without_handshake_queue(delay):
    """Sin la espera al conectar: el banner llega con la primera petición ya enviada y no se mezcla con ella."""
    stub = StubRobot(delay, "queue", random.Random(1))
    try:
        with RobotLink(stub.url, timeout=2.0, handshake=False) as link:
            check_session(link)
            assert_banner_apart(link, exact=delay > 0.1)
    finally:
        stub.close()


def test_reset_mid_session():
    stub = StubRobot(0.0, "queue", random.Random(2))
    try:
        with RobotLink(stub.url, timeout=2.0) as link:
            with pytest.raises(TimeoutError):
                link.request("reset", timeout=0.3)   # el banner llega con la petición en curso
            assert link.banner[-3:] == BANNER
            check_session(link)
    finally:
        stub.close()


def test_responses_without_id_in_order():
    stub = StubRobot(0.0, "queue", random.Random(3), with_id=False)
    try:
        with RobotLink(stub.url, timeout=2.0) as link:
            check_session(link)
    finally:
        stub.close()


def test_no_robot_raises():
    ls = socket.socket()
    ls.bind(("127.0.0.1", 0))
    ls.listen(1)   # acepta la conexión pero nunca contesta
    try:
        with pytest.raises(ConnectionError):
            RobotLink(f"socket://127.0.0.1:{ls.getsockname()[1]}", ping_timeout=0.05, ping_retries=2).open()
    finally:
        ls.close()
