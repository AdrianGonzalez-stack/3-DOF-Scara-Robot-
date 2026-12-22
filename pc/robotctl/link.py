"""Cliente del robot por USB, Bluetooth (puerto COM del SPP) o TCP (simulador).

- Acepta cualquier URL de pyserial: "COM5", "/dev/ttyUSB0", "socket://127.0.0.1:7777".
- Abre el puerto sin pulsar DTR/RTS (no reinicia el ESP32) y, al conectar, espera el banner o una respuesta
  válida a 'ping' (con reintentos) antes de devolver el control.
- Hilo lector: asocia las respuestas por id (por orden de envío solo si llegan sin id); las líneas "# ",
  "evt" y "D," nunca cuentan como respuesta. Las líneas "# " se adjuntan a la petición en curso; el banner
  (también si el robot se reinicia a mitad de sesión) va aparte, a `banner`.
- request(): envía con id y espera la respuesta con timeout.
- Callbacks de eventos y telemetría; reconexión automática opcional.
"""

from __future__ import annotations

import itertools
import queue
import threading
import time
from typing import Callable

import serial

from . import protocol as P

# Una petición enviada más de BANNER_GAP s después de la última línea del banner ya no es parte del arranque:
# las líneas "# " que lleguen a partir de ahí son suyas aunque el banner no se haya cerrado
BANNER_GAP = 0.05
MAX_KEEP = 2000


class RobotLink:
    def __init__(self, url: str, baud: int = 115200, timeout: float = 3.0, reconnect: bool = False,
                 handshake: bool = True, ping_timeout: float = 0.5, ping_retries: int = 6):
        self.url = url
        self.baud = baud
        self.timeout = timeout
        self.reconnect = reconnect
        self.handshake = handshake
        self.ping_timeout = ping_timeout
        self.ping_retries = ping_retries
        self._ser: serial.SerialBase | None = None
        self._ids = itertools.count(1)
        self._pending: dict[int, dict] = {}       # en orden de envío
        self._lock = threading.Lock()
        self._wlock = threading.Lock()
        self._reader: threading.Thread | None = None
        self._stop = threading.Event()
        self._info_buf: list[str] = []            # líneas "# " de la petición en curso
        self._in_banner = False
        self._banner_t = 0.0
        self._banner_seen = threading.Event()
        self.on_event: list[Callable[[P.Event], None]] = []
        self.on_telemetry: list[Callable[[dict], None]] = []
        self.on_line: list[Callable[[str], None]] = []
        self.events: "queue.Queue[P.Event]" = queue.Queue(maxsize=10000)
        self.connected = False
        self.banner: list[str] = []               # líneas del banner (con "# ")
        self.unsolicited: list[str] = []          # líneas "# " sin ninguna petición en curso

    # -- conexión -----------------------------------------------------------------
    def open(self) -> "RobotLink":
        self._ser = serial.serial_for_url(self.url, baudrate=self.baud, timeout=0.05, do_not_open=True)
        self._no_reset()
        self._ser.open()
        self.connected = True
        self._stop.clear()
        self._reader = threading.Thread(target=self._read_loop, name="robot-reader", daemon=True)
        self._reader.start()
        if self.handshake:
            try:
                self._sync()
            except Exception:
                self.close()
                raise
        return self

    def _no_reset(self) -> None:
        # DTR/RTS del DevKit van a EN/IO0: fijados a reposo antes de open(), pyserial abre el puerto sin
        # pulsarlos y el ESP32 no se reinicia. En socket:// no hacen nada; si el puerto no lo admite, se abre igual.
        for name in ("dtr", "rts"):
            try:
                setattr(self._ser, name, False)
            except Exception:  # noqa: BLE001
                pass

    def _sync(self) -> None:
        """Espera el banner o una respuesta válida a 'ping' (con reintentos).

        El banner sale antes que cualquier respuesta, así que cuando llega la respuesta al ping ya no queda
        nada del arranque por leer y no se mezcla con la primera petición del usuario. El banner puede no
        llegar nunca: pyserial vacía la entrada al abrir y, sin reinicio, el robot no lo repite.
        """
        for _ in range(self.ping_retries):
            try:
                r = self.request("ping", timeout=self.ping_timeout, check=False)
            except TimeoutError:
                continue   # arrancando: el robot pierde lo que recibe antes del banner
            with self._lock:
                self.banner.extend("# " + i for i in r.info)
            return
        if not self._banner_seen.is_set():
            raise ConnectionError(f"{self.url}: el robot no responde (ni banner ni 'ping')")

    def close(self) -> None:
        self._stop.set()
        self.connected = False
        if self._ser is not None:
            try:
                self._ser.close()
            except Exception:  # noqa: BLE001
                pass
        if self._reader is not None:
            self._reader.join(timeout=1.0)

    def __enter__(self) -> "RobotLink":
        return self.open()

    def __exit__(self, *a) -> None:
        self.close()

    # -- envío --------------------------------------------------------------------------
    def send_raw(self, line: str) -> None:
        if len(line) > P.MAX_LINE:
            raise ValueError(f"línea de más de {P.MAX_LINE} caracteres")
        with self._wlock:
            self._ser.write((line.rstrip("\r\n") + "\n").encode("ascii", "replace"))
            self._ser.flush()

    def request(self, command: str, timeout: float | None = None, check: bool = True) -> P.Response:
        rid = next(self._ids)
        slot = {"event": threading.Event(), "resp": None, "info": [], "t": time.monotonic()}
        with self._lock:
            if not self._pending:
                self._info_buf = []
            self._pending[rid] = slot
        try:
            self.send_raw(f"#{rid} {command}")
            if not slot["event"].wait(timeout if timeout is not None else self.timeout):
                raise TimeoutError(f"sin respuesta a '{command}'")
            resp: P.Response = slot["resp"]
            resp.info = slot["info"]
            if check:
                resp.raise_for_error(command)
            return resp
        finally:
            with self._lock:
                self._pending.pop(rid, None)
                if not self._pending:
                    self._info_buf = []

    __call__ = request

    def wait_event(self, name: str, source: str | None = None, timeout: float = 30.0,
                   fail_names: tuple = ("home_fail", "fault", "estop", "error", "homeall_fail", "stall")) -> P.Event:
        """Espera un evento concreto (p. ej. 'move_done'); lanza RobotError si llega uno de fallo."""
        end = time.time() + timeout
        while time.time() < end:
            try:
                ev = self.events.get(timeout=0.05)
            except queue.Empty:
                continue
            if ev.name == name and (source is None or ev.source == source):
                return ev
            if ev.name in fail_names:
                raise P.RobotError(ev.name.upper(), ev.raw)
        raise TimeoutError(f"no llegó el evento {name}")

    def wait_idle(self, timeout: float = 60.0, poll: float = 0.1) -> dict:
        """Espera a que el robot no esté MOVING/HOMING/AUTO/MANUAL."""
        end = time.time() + timeout
        while time.time() < end:
            st = self.request("status").data
            if st.get("state") not in ("MOVING", "HOMING", "AUTO", "MANUAL"):
                return st
            time.sleep(poll)
        raise TimeoutError("el robot sigue ocupado")

    def drain_events(self) -> list[P.Event]:
        out = []
        while True:
            try:
                out.append(self.events.get_nowait())
            except queue.Empty:
                return out

    # -- lectura ------------------------------------------------------------------------
    def _read_loop(self) -> None:
        buf = b""
        while not self._stop.is_set():
            try:
                chunk = self._ser.read(4096)
            except Exception:  # noqa: BLE001
                self.connected = False
                if self.reconnect and not self._stop.is_set():
                    self._try_reconnect()
                    buf = b""
                    continue
                return
            if not chunk:
                continue
            buf += chunk
            while b"\n" in buf:
                raw, buf = buf.split(b"\n", 1)
                self._handle(raw.decode("utf-8", "replace").rstrip("\r"))

    def _try_reconnect(self) -> None:
        time.sleep(1.0)
        try:
            self._ser.close()
            self._no_reset()
            self._ser.open()
            self.connected = True
            with self._lock:
                self._info_buf = []
        except Exception:  # noqa: BLE001
            pass

    def _handle(self, line: str) -> None:
        for cb in self.on_line:
            cb(line)
        kind = P.classify(line)
        if kind in ("telemetry", "event", "response"):
            self._in_banner = False
        if kind == "telemetry":
            t = P.parse_telemetry(line)
            if t:
                for cb in self.on_telemetry:
                    cb(t)
            return
        if kind == "event":
            ev = P.parse_event(line)
            if ev:
                try:
                    self.events.put_nowait(ev)
                except queue.Full:
                    pass
                for cb in self.on_event:
                    cb(ev)
            return
        if kind == "info":
            self._handle_info(line)
            return
        if kind == "response":
            resp = P.parse_response(line)
            with self._lock:
                if resp.id is not None:
                    slot = self._pending.get(resp.id)
                else:   # sin id: la petición más antigua sin respuesta
                    slot = next((s for s in self._pending.values() if s["resp"] is None), None)
                info, self._info_buf = self._info_buf, []
                if slot is not None:   # si no, era de una petición abandonada (timeout): se descarta con su info
                    slot["info"] = info
                    slot["resp"] = resp
                    slot["event"].set()

    def _handle_info(self, line: str) -> None:
        now = time.monotonic()
        with self._lock:
            if P.is_banner(line):
                # Arranque del robot (o reinicio a mitad de sesión): lo recibido para las peticiones en curso
                # ya no vale; el robot no las va a contestar
                self._in_banner = True
                self._info_buf = []
            elif self._in_banner and any(s["t"] > self._banner_t + BANNER_GAP for s in self._pending.values()):
                self._in_banner = False
            if self._in_banner:
                self._banner_t = now
                self._keep(self.banner, line)
                if P.is_banner_end(line):
                    self._in_banner = False
                self._banner_seen.set()
            elif self._pending:
                self._keep(self._info_buf, line[2:])
            else:
                self._keep(self.unsolicited, line)

    @staticmethod
    def _keep(buf: list, item: str) -> None:
        buf.append(item)
        if len(buf) > MAX_KEEP:
            del buf[:-MAX_KEEP]
