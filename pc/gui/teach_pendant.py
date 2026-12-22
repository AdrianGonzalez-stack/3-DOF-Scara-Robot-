"""Consola de enseñanza (teach pendant) en Tkinter.

    python -m gui.teach_pendant [--port COM5 | --port socket://127.0.0.1:7777]

Pestañas: Mover (panel de articulaciones, jog con hombre muerto, movej/movel, velocidad), Puntos,
Programas y Consola. A la derecha, siempre visible, el gemelo digital (gui/gemelo.py). PARADA (o la
tecla Esc) envía 'estop' desde cualquier pestaña.

Panel de articulaciones (una fila por eje y otra para la pinza):
- deslizador acotado a los límites blandos ('get <eje>': softmin/softmax; si no, config/geometry.yaml):
  la barra azul es la posición real y el tirador naranja el destino; al soltar envía 'move <eje> <pos>';
- botones de paso: 'rel <eje> <delta>' (recortado a los límites); casilla + Ir: 'move <eje> <pos>';
- pinza: 'grip <grados|open|close>';
- una fila se bloquea sin conexión, con fallo/parada o si el eje no está referenciado ('status' cada 1 s).

Seguridad:
- El jog solo dura mientras se mantiene pulsado el botón: se reenvía cada 100 ms (el firmware
  para solo si deja de recibirlo 300 ms) y al soltar, perder el foco o cerrar se envía 'stop'.
- Las órdenes van a un hilo de trabajo; la interfaz nunca se bloquea esperando al robot.
  La PARADA no espera a la cola (hilo propio). Excepción: durante la subida de un programa
  (unos ms) el firmware toma cada línea como cuerpo del programa; no se sube con el robot en marcha.
"""

from __future__ import annotations

import argparse
import os
import queue
import sys
import re
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from robotctl import kinematics as kn  # noqa: E402
from robotctl import points as pts  # noqa: E402
from robotctl import programs as progs  # noqa: E402
from robotctl import protocol as P  # noqa: E402
from robotctl.link import RobotLink  # noqa: E402

DEFAULT_PORT = os.environ.get("ROBOT_PORT", "socket://127.0.0.1:7777")
JOG_PERIOD_MS = 100
STATUS_PERIOD_MS = 1000
PAD = 6
AXES = (("j1", "J1 base", "°"), ("j2", "J2 Z", "mm"), ("j3", "J3 codo", "°"))
JOINTS = ("j1", "j2", "j3")
VERDE, AMBAR, ROJO, GRIS, AZUL, NARANJA = "#2e7d32", "#b26a00", "#c62828", "#757575", "#1565c0", "#ef6c00"
_PARAM = re.compile(r"^\s*(\w+)=([-+0-9.eE]+)")

try:  # el gemelo es opcional: la consola arranca aunque falte o esté a medio escribir
    from gui.gemelo import GemeloDigital  # noqa: E402
    _GEMELO_ERROR = ""
except Exception as _e:  # noqa: BLE001
    GemeloDigital = None
    _GEMELO_ERROR = f"{type(_e).__name__}: {_e}"


def default_limits() -> dict:
    """Límites blandos por defecto (config/geometry.yaml) si el robot no los da."""
    try:
        lims = kn.Geometry.load().lims()
    except Exception:  # noqa: BLE001
        lims = kn.Geometry().lims()
    out = {k: (float(lo), float(hi)) for k, (lo, hi) in zip(JOINTS, lims)}
    out["grip"] = (0.0, 180.0)
    return out


class DeslizadorEje(tk.Canvas):
    """Deslizador de un eje: pista entre los límites, barra azul = posición real, tirador naranja = destino.

    on_drag(v) se llama mientras se arrastra y on_release(v) una sola vez al soltar.
    """

    M = 12  # margen lateral [px]

    def __init__(self, master, lo: float, hi: float, on_drag, on_release, bg: str = "#f0f0f0"):
        super().__init__(master, width=160, height=36, highlightthickness=0, bd=0, bg=bg)
        self.lo, self.hi = lo, hi
        self.real: float | None = None
        self.target: float | None = None
        self.drag: float | None = None
        self.enabled = False
        self.on_drag, self.on_release = on_drag, on_release
        self.bind("<Configure>", lambda e: self.redraw())
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<B1-Motion>", self._press)
        self.bind("<ButtonRelease-1>", self._release)

    def _ancho(self) -> int:
        return max(self.winfo_width(), 2 * self.M + 10)

    def _x(self, v: float) -> float:
        f = (min(self.hi, max(self.lo, v)) - self.lo) / ((self.hi - self.lo) or 1.0)
        return self.M + f * (self._ancho() - 2 * self.M)

    def _v(self, x: float) -> float:
        f = min(1.0, max(0.0, (x - self.M) / (self._ancho() - 2 * self.M)))
        return min(self.hi, max(self.lo, round(self.lo + f * (self.hi - self.lo), 1)))

    def _press(self, e) -> None:
        if self.enabled:
            self.drag = self._v(e.x)
            self.redraw()
            self.on_drag(self.drag)

    def _release(self, e) -> None:
        if self.drag is not None:
            v, self.drag = self.drag, None
            self.on_release(v)
            self.redraw()

    def redraw(self) -> None:
        self.delete("all")
        w, y = self._ancho(), 13
        self.create_rectangle(self.M, y - 2, w - self.M, y + 2, fill="#cfd8dc", outline="")
        col = AZUL if self.enabled else GRIS
        if self.real is not None:
            xr = self._x(self.real)
            self.create_rectangle(self.M, y - 2, xr, y + 2, fill=col, outline="")
            self.create_rectangle(xr - 2, y - 9, xr + 2, y + 9, fill=col, outline="")
        h = self.drag if self.drag is not None else (self.target if self.target is not None else self.real)
        if h is not None:
            xh = self._x(h)
            self.create_oval(xh - 7, y - 7, xh + 7, y + 7, fill=NARANJA if self.enabled else "#bdbdbd",
                             outline="white", width=2)
        self.create_text(self.M, y + 16, text=f"{self.lo:g}", anchor="w", fill=GRIS, font=("TkDefaultFont", 7))
        self.create_text(w - self.M, y + 16, text=f"{self.hi:g}", anchor="e", fill=GRIS, font=("TkDefaultFont", 7))


class FilaEje:
    """Fila del panel de articulaciones: indicador, valor real, deslizador, pasos y destino exacto."""

    def __init__(self, app: "TeachPendant", parent, r: int, key: str, name: str, unit: str, lims: tuple, bg: str):
        self.app, self.key, self.name, self.unit = app, key, name, unit
        self.lo, self.hi = lims
        self.real: float | None = None
        self.target: float | None = None
        self.t_sent = 0.0
        self.enabled = True
        self.v_real = tk.StringVar(value="—")
        self.v_ind = tk.StringVar()
        self.v_dest = tk.StringVar()
        ttk.Label(parent, text=f"{name} [{unit}]").grid(row=r, column=0, sticky="w", pady=2)
        self.l_ind = ttk.Label(parent, textvariable=self.v_ind, width=17)
        self.l_ind.grid(row=r, column=1, sticky="w", padx=PAD)
        ttk.Label(parent, textvariable=self.v_real, width=8, anchor="e", style="Valor.TLabel").grid(row=r, column=2)
        self.slider = DeslizadorEje(parent, self.lo, self.hi, self._drag, lambda v: app.axis_goto(key, v), bg=bg)
        self.slider.grid(row=r, column=3, sticky="ew", padx=PAD)
        self.b_step = []
        for c, mult in enumerate((-10, -1, 1, 10)):
            b = ttk.Button(parent, width=5, command=lambda m=mult: app.axis_step(key, m * app.step_size()))
            b.grid(row=r, column=4 + c, padx=1)
            self.b_step.append((b, mult))
        self.entry = ttk.Entry(parent, textvariable=self.v_dest, width=8, justify="right")
        self.entry.grid(row=r, column=8, padx=(PAD, 2))
        self.entry.bind("<Return>", lambda e: self.goto_entry())
        b_go = ttk.Button(parent, text="Ir", width=4, command=self.goto_entry)
        b_go.grid(row=r, column=9)
        self.widgets = [b for b, _ in self.b_step] + [self.entry, b_go]
        self.set_state(False, "sin conexión", GRIS)

    def _drag(self, v: float) -> None:
        self.v_dest.set(f"{v:.1f}")
        self.app.update_ghost()

    def shown_target(self) -> float | None:
        """Destino que se está enseñando: el del arrastre en curso o el último enviado."""
        return self.slider.drag if self.slider.drag is not None else self.target

    def set_limits(self, lo: float, hi: float) -> None:
        self.lo, self.hi = lo, hi
        self.slider.lo, self.slider.hi = lo, hi
        self.slider.redraw()

    def set_real(self, v: float | None) -> None:
        self.real = self.slider.real = v
        self.v_real.set("—" if v is None else f"{v:.2f}")
        self.slider.redraw()

    def set_target(self, v: float | None) -> None:
        self.target = self.slider.target = v
        if v is not None:
            self.t_sent = time.monotonic()
            self.v_dest.set(f"{v:.2f}")
        self.slider.redraw()

    def set_state(self, on: bool, text: str, color: str) -> None:
        """Habilita o bloquea la fila y actualiza su indicador."""
        self.v_ind.set(("● " if on else "○ ") + text)
        self.l_ind.configure(foreground=color)
        if on != self.enabled:
            self.enabled = self.slider.enabled = on
            if not on:
                self.slider.drag = None
            for w in self.widgets:
                w.configure(state="normal" if on else "disabled")
            self.slider.redraw()

    def goto_entry(self) -> None:
        try:
            v = float(self.v_dest.get().replace(",", "."))
        except ValueError:
            self.app.notice(f"{self.name}: escribe un número")
            return
        self.app.axis_goto(self.key, v)


class TeachPendant(ttk.Frame):
    def __init__(self, master: tk.Tk, port: str = DEFAULT_PORT):
        super().__init__(master, padding=6)
        self.master = master
        self.link: RobotLink | None = None
        self.jobs: "queue.Queue" = queue.Queue()
        self.ui: "queue.Queue" = queue.Queue()
        self.jog_axis: str | None = None
        self.jog_after = None
        self.port = tk.StringVar(value=port)
        self.state = tk.StringVar(value="desconectado")
        self.pos = {k: tk.StringVar(value="—") for k in ("j1", "j2", "j3", "x", "y", "z")}
        self.jog_v = tk.DoubleVar(value=0.3)
        self.speed = tk.IntVar(value=50)
        self.paso = tk.StringVar(value="1")
        self.aviso = tk.StringVar()
        self.sb = {k: tk.StringVar(value="—") for k in ("puerto", "con", "ref", "ctrl")}
        self.sb["con"].set("desconectado")
        self.limits = default_limits()
        self.homed: list | None = None          # None hasta el primer 'status'
        self.axis_fault = {k: None for k in JOINTS}
        self.grip_deg: float | None = None
        self.grip_cfg = {"open": 92.0, "close": 59.0}   # flash del 13/12; se sustituye con lo que dé `get grip`
        self.rows: dict[str, FilaEje] = {}
        self.gemelo = None
        self._gem_roto = False
        self._mute = False                      # True mientras se espera la respuesta de un sondeo
        self._status_off = False                # el robot no contesta a 'status': se deja de sondear
        self._params_ok = False                 # límites ya pedidos con 'get'
        self._status_t = 0.0                    # instante del último 'status' pendiente (0 = ninguno)
        self._build()
        threading.Thread(target=self._worker, name="gui-worker", daemon=True).start()
        self.after(50, self._pump)
        self.after(STATUS_PERIOD_MS, self._status_tick)
        master.bind("<Escape>", lambda e: self.estop())
        master.bind("<FocusOut>", lambda e: self.jog_end())
        master.protocol("WM_DELETE_WINDOW", self.on_close)

    # -- construcción ------------------------------------------------------------------
    def _build(self) -> None:
        st = ttk.Style(self.master)
        st.configure("TLabelframe.Label", font=("TkDefaultFont", 9, "bold"))
        st.configure("Valor.TLabel", font=("Consolas", 11, "bold"))
        st.configure("Modo.TLabel", font=("TkDefaultFont", 10, "bold"))
        self._bg = st.lookup("TFrame", "background") or "#f0f0f0"
        self.pack(fill="both", expand=True)

        # Barra superior: conexión y PARADA (siempre visible, fuera de las pestañas)
        top = ttk.Frame(self)
        top.pack(fill="x")
        tk.Button(top, text="PARADA (Esc)", bg=ROJO, fg="white", activebackground="#8e0000", activeforeground="white",
                  font=("TkDefaultFont", 12, "bold"), padx=14, pady=3, command=self.estop).pack(side="right")
        ttk.Label(top, text="Puerto").pack(side="left")
        ttk.Entry(top, textvariable=self.port, width=28).pack(side="left", padx=PAD)
        ttk.Button(top, text="Conectar", command=self.connect).pack(side="left")
        ttk.Button(top, text="Desconectar", command=self.disconnect).pack(side="left", padx=PAD)
        ttk.Label(top, text="Modo:").pack(side="left", padx=(2 * PAD, 2))
        ttk.Label(top, textvariable=self.state, style="Modo.TLabel").pack(side="left")

        # Barra de estado (abajo)
        bar = ttk.Frame(self, relief="sunken", padding=(PAD, 2))
        bar.pack(side="bottom", fill="x")
        for txt, var in (("Puerto:", self.sb["puerto"]), ("Enlace:", self.sb["con"]), ("Modo:", self.state),
                         ("Referenciado:", self.sb["ref"]), ("Control:", self.sb["ctrl"])):
            ttk.Label(bar, text=txt, foreground=GRIS).pack(side="left")
            lab = ttk.Label(bar, textvariable=var)
            lab.pack(side="left", padx=(2, 3 * PAD))
            if var is self.sb["con"]:
                self.l_con = lab

        # Cuerpo: pestañas a la izquierda y gemelo digital a la derecha
        body = ttk.PanedWindow(self, orient="horizontal")
        body.pack(fill="both", expand=True, pady=PAD)
        nb = ttk.Notebook(body)
        nb.add(self._tab_move(nb), text="Mover")
        nb.add(self._tab_points(nb), text="Puntos")
        nb.add(self._tab_programs(nb), text="Programas")
        nb.add(self._tab_console(nb), text="Consola")
        body.add(nb, weight=3)
        body.add(self._build_gemelo(body), weight=2)
        # Reparto inicial: el gemelo pide mucho ancho y dejaría sin sitio a los deslizadores
        def reparto():
            w = body.winfo_width()
            body.sashpos(0, min(max(nb.winfo_reqwidth(), int(w * 0.6)), w - 320))
        self.after(150, reparto)
        self._refresh_locks()

    def _build_gemelo(self, parent) -> ttk.Frame:
        box = ttk.LabelFrame(parent, text="Gemelo digital", padding=PAD)
        err = _GEMELO_ERROR
        if GemeloDigital is not None:
            try:
                self.gemelo = GemeloDigital(box)
                self.gemelo.pack(fill="both", expand=True)
                self._gem("set_limits", *(self.limits[k] for k in JOINTS))
                self._gem("set_status", False)
                return box
            except Exception as e:  # noqa: BLE001 - el gemelo nunca debe impedir que arranque la consola
                self.gemelo, err = None, f"{type(e).__name__}: {e}"
        ttk.Label(box, text=f"Gemelo digital no disponible\n(pc/gui/gemelo.py)\n\n{err}", foreground=GRIS,
                  justify="center", wraplength=260).pack(expand=True, padx=4 * PAD, pady=4 * PAD)
        return box

    def _gem(self, method: str, *a, **kw) -> None:
        """Llama al gemelo sin dejar que un fallo suyo afecte a la consola (se avisa una sola vez)."""
        if self.gemelo is None or self._gem_roto:
            return
        try:
            getattr(self.gemelo, method)(*a, **kw)
        except Exception as e:  # noqa: BLE001
            self._gem_roto = True
            self.ui.put(("log", f"(gemelo desactivado) {method}: {type(e).__name__}: {e}"))

    def _tab_move(self, nb) -> ttk.Frame:
        f = ttk.Frame(nb, padding=PAD)
        row = ttk.Frame(f)
        row.pack(fill="x")
        for txt, cmd in (("Habilitar", "en"), ("Deshabilitar", "dis"), ("Home all", "home all"), ("Home J2", "home j2"), ("Home J3", "home j3"),
                         ("Parar", "stop"), ("Borrar fallo", "clear"), ("Liberar control", "release")):
            ttk.Button(row, text=txt, command=lambda c=cmd: self.cmd(c)).pack(side="left", padx=(0, PAD))

        art = ttk.LabelFrame(f, text="Articulaciones (azul: posición real · naranja: destino)", padding=PAD)
        art.pack(fill="x", pady=PAD)
        art.columnconfigure(3, weight=1)
        for r, (ax, name, unit) in enumerate(AXES):
            self.rows[ax] = FilaEje(self, art, r, ax, name, unit, self.limits[ax], self._bg)
        self.rows["grip"] = g = FilaEje(self, art, 3, "grip", "Pinza", "°", self.limits["grip"], self._bg)
        gb = ttk.Frame(art)
        gb.grid(row=3, column=10, padx=(PAD, 0))
        for txt, sub in (("Abrir", "open"), ("Cerrar", "close")):
            b = ttk.Button(gb, text=txt, width=7, command=lambda s=sub: self.grip_cmd(s))
            b.pack(side="left", padx=1)
            g.widgets.append(b)
            b.configure(state="disabled")
        foot = ttk.Frame(art)
        foot.grid(row=4, column=0, columnspan=11, sticky="ew", pady=(PAD, 0))
        ttk.Label(foot, text="Paso").pack(side="left")
        cb = ttk.Combobox(foot, textvariable=self.paso, values=("0.1", "0.5", "1", "2", "5"), width=5)
        cb.pack(side="left", padx=PAD)
        ttk.Label(foot, text="° o mm (botones: ±paso y ±10·paso)", foreground=GRIS).pack(side="left")
        ttk.Label(foot, textvariable=self.aviso, foreground=ROJO).pack(side="right")
        self.paso.trace_add("write", lambda *a: self._step_labels())
        self._step_labels()

        pos = ttk.LabelFrame(f, text="Posición cartesiana del extremo [mm]", padding=PAD)
        pos.pack(fill="x")
        for i, k in enumerate(("x", "y", "z")):
            ttk.Label(pos, text=k).pack(side="left", padx=(0 if i == 0 else 3 * PAD, 2))
            ttk.Label(pos, textvariable=self.pos[k], width=9, style="Valor.TLabel").pack(side="left")

        jog = ttk.LabelFrame(f, text="Jog articular (mantener pulsado)", padding=PAD)
        jog.pack(fill="x", pady=PAD)
        for r, (ax, name, unit) in enumerate(AXES):
            ttk.Label(jog, text=f"{name} [{unit}]", width=14).grid(row=r, column=0, sticky="w")
            for c, sign in ((1, -1), (2, +1)):
                b = ttk.Button(jog, text="−" if sign < 0 else "+", width=5)
                b.grid(row=r, column=c, padx=2, pady=1)
                b.bind("<ButtonPress-1>", lambda e, a=ax, s=sign: self.jog_start(a, s))
                b.bind("<ButtonRelease-1>", lambda e: self.jog_end())
        ttk.Label(jog, text="fracción de vmax").grid(row=0, column=3, padx=(16, 2))
        ttk.Scale(jog, from_=0.05, to=1.0, variable=self.jog_v, length=160).grid(row=0, column=4)

        mv = ttk.LabelFrame(f, text="Mover a", padding=6)
        mv.pack(fill="x")
        self.e_movej = [ttk.Entry(mv, width=8) for _ in range(3)]
        self.e_movel = [ttk.Entry(mv, width=8) for _ in range(3)]
        ttk.Label(mv, text="movej j1 j2 j3").grid(row=0, column=0, sticky="w")
        ttk.Label(mv, text="movel x y z").grid(row=1, column=0, sticky="w")
        for i, e in enumerate(self.e_movej):
            e.grid(row=0, column=1 + i, padx=2)
        for i, e in enumerate(self.e_movel):
            e.grid(row=1, column=1 + i, padx=2)
        ttk.Button(mv, text="Ir", command=lambda: self._move("movej", self.e_movej)).grid(row=0, column=4)
        ttk.Button(mv, text="Ir", command=lambda: self._move("movel", self.e_movel)).grid(row=1, column=4)
        ttk.Button(mv, text="Copiar actual", command=self._copy_current).grid(row=0, column=5, rowspan=2, padx=6)

        misc = ttk.Frame(f)
        misc.pack(fill="x", pady=PAD)
        ttk.Label(misc, text="Velocidad %").pack(side="left")
        sp = ttk.Spinbox(misc, from_=1, to=100, textvariable=self.speed, width=5,
                         command=lambda: self.cmd(f"speed {self.speed.get()}"))
        sp.pack(side="left", padx=PAD)
        sp.bind("<Return>", lambda e: self.cmd(f"speed {self.speed.get()}"))
        return f

    def _tab_points(self, nb) -> ttk.Frame:
        f = ttk.Frame(nb, padding=6)
        self.tv = ttk.Treeview(f, columns=("j1", "j2", "j3", "grip"), height=12)
        self.tv.heading("#0", text="nombre")
        for c, t in zip(("j1", "j2", "j3", "grip"), ("j1 [°]", "j2 [mm]", "j3 [°]", "pinza [°]")):
            self.tv.heading(c, text=t)
            self.tv.column(c, width=80, anchor="e")
        self.tv.pack(fill="both", expand=True)
        row = ttk.Frame(f)
        row.pack(fill="x", pady=4)
        self.e_pname = ttk.Entry(row, width=16)
        ttk.Label(row, text="Nombre").pack(side="left")
        self.e_pname.pack(side="left", padx=4)
        ttk.Button(row, text="Guardar aquí", command=self._p_save).pack(side="left")
        for txt, sub in (("Ir (articular)", "go"), ("Ir (lineal)", "gol"), ("Borrar", "del")):
            ttk.Button(row, text=txt, command=lambda s=sub: self._p_sel(s)).pack(side="left", padx=2)
        ttk.Button(row, text="Actualizar", command=self.refresh_points).pack(side="right")
        ttk.Button(row, text="Exportar CSV", command=self._p_export).pack(side="right", padx=2)
        ttk.Button(row, text="Importar CSV", command=self._p_import).pack(side="right")
        return f

    def _tab_programs(self, nb) -> ttk.Frame:
        f = ttk.Frame(nb, padding=6)
        left = ttk.Frame(f)
        left.pack(side="left", fill="y")
        self.lb = tk.Listbox(left, width=24, height=14)
        self.lb.pack(fill="y", expand=True)
        for txt, fn in (("Actualizar", self.refresh_programs), ("Subir .rbt", self._prog_upload),
                        ("Ver", self._prog_cat), ("Ejecutar", lambda: self._prog("run")),
                        ("Pausa", lambda: self._prog("pause")), ("Reanudar", lambda: self._prog("resume")),
                        ("Parar", lambda: self.cmd("prog stop")), ("Borrar", lambda: self._prog("del"))):
            ttk.Button(left, text=txt, command=fn).pack(fill="x", pady=1)
        self.prog_text = tk.Text(f, width=60, height=20, font=("Consolas", 9))
        self.prog_text.pack(side="left", fill="both", expand=True, padx=6)
        return f

    def _tab_console(self, nb) -> ttk.Frame:
        f = ttk.Frame(nb, padding=6)
        self.out = tk.Text(f, height=20, font=("Consolas", 9), state="disabled")
        self.out.pack(fill="both", expand=True)
        self.e_cmd = ttk.Entry(f)
        self.e_cmd.pack(fill="x", pady=4)
        self.e_cmd.bind("<Return>", lambda e: (self.cmd(self.e_cmd.get()), self.e_cmd.delete(0, "end")))
        return f

    # -- conexión e hilos ---------------------------------------------------------------
    def connect(self) -> None:
        self.disconnect()
        try:
            self.link = RobotLink(self.port.get(), timeout=3.0).open()
        except Exception as e:  # noqa: BLE001
            self.link = None
            messagebox.showerror("Conexión", f"No se pudo abrir {self.port.get()}:\n{e}")
            return
        # A la consola va todo menos la telemetría y las respuestas del sondeo periódico ('status', 'get')
        self.link.on_line.append(lambda l: None if l.startswith("D,") or (self._mute and l.startswith("#"))
                                 else self.ui.put(("log", l)))
        self.link.on_telemetry.append(lambda t: self.ui.put(("tel", t)))
        self.state.set("conectado")
        self.sb["puerto"].set(self.port.get())
        self.sb["con"].set("conectado")
        self.l_con.configure(foreground=VERDE)
        self.cmd("stream 100", quiet=True)
        self._status_t, self._status_off, self._params_ok = 0.0, False, False
        self._ask_status()   # si contesta, a continuación se piden los límites ('get')
        self.refresh_points()
        self.refresh_programs()
        self._refresh_locks()

    def disconnect(self) -> None:
        if self.link is not None:
            try:
                self.jog_end()
                self.link.request("stream off", timeout=1, check=False)
                self.link.request("release", timeout=1, check=False)
            except Exception:  # noqa: BLE001
                pass
            self.link.close()
            self.link = None
            self.state.set("desconectado")
            self.sb["con"].set("desconectado")
            self.sb["ref"].set("—")
            self.sb["ctrl"].set("—")
            self.l_con.configure(foreground=GRIS)
            self.homed = None
            for row in self.rows.values():
                row.set_target(None)
            self._refresh_locks()
            self.update_ghost()

    def on_close(self) -> None:
        self.disconnect()
        self.master.destroy()

    def cmd(self, text: str, quiet: bool = False, then=None) -> None:
        """Encola una orden; 'then(resp)' se ejecuta en el hilo de la interfaz."""
        if text.strip():
            self.jobs.put((text.strip(), quiet, then))

    def _worker(self) -> None:
        while True:
            text, quiet, then = self.jobs.get()
            lk = self.link
            if callable(text):
                text(lk)
                continue
            if lk is None:
                self.ui.put(("log", f"(sin conexión) {text}"))
                continue
            try:
                self._mute = quiet and text.startswith(("status", "get "))
                r = lk.request(text, check=False)
                self._mute = False
                if not quiet or not r.ok:
                    self.ui.put(("log", f"> {text}  ->  {r.raw}"))
                if then is not None:
                    self.ui.put(("call", lambda r=r, fn=then: fn(r)))
            except Exception as e:  # noqa: BLE001
                self._mute = False
                self.ui.put(("log", f"> {text}  ->  {e}"))
                if text == "status":
                    self.ui.put(("call", self._status_failed))

    def _pump(self) -> None:
        try:
            while True:
                try:
                    self._handle_ui(*self.ui.get_nowait())
                except queue.Empty:
                    raise
                except Exception as e:  # noqa: BLE001 - un fallo de la interfaz no debe parar el bucle
                    self._log(f"(error de la interfaz) {type(e).__name__}: {e}")
        except queue.Empty:
            pass
        self.after(50, self._pump)

    def _log(self, line: str) -> None:
        self.out.configure(state="normal")
        self.out.insert("end", line + "\n")
        self.out.see("end")
        self.out.configure(state="disabled")

    def _handle_ui(self, kind, val) -> None:
        if kind == "tel":
            changed = val["state"] != self.state.get()
            self.state.set(val["state"])
            for k, src in (("j1", "q1"), ("j2", "q2"), ("j3", "q3"), ("x", "x"), ("y", "y"), ("z", "z")):
                self.pos[k].set(f"{val[src]:.2f}")
            now = time.monotonic()
            for k, src in zip(JOINTS, ("q1", "q2", "q3")):
                row = self.rows[k]
                row.set_real(val[src])
                # El destino se deja de enseñar cuando el robot ya no se mueve (llegó, o lo pararon)
                if row.target is not None and val["state"] != "MOVING" and now - row.t_sent > 1.0:
                    row.set_target(None)
            self._gem("set_pose", val["q1"], val["q2"], val["q3"], grip=self.grip_deg)
            self.update_ghost()
            if changed:   # p. ej. fin del homing o un fallo: refrescar bloqueos sin esperar al sondeo
                self._refresh_locks()
                self._ask_status(force=True)
        elif kind == "log":
            self._log(val)
        elif kind == "call":
            val()

    # -- acciones ---------------------------------------------------------------------------
    def estop(self) -> None:
        # Directo, sin pasar por la cola: no debe esperar a otras órdenes
        self.jog_end(send=False)
        if self.link is not None:
            threading.Thread(target=lambda: self.link and self.link.request("estop", check=False), daemon=True).start()

    def jog_start(self, axis: str, sign: int) -> None:
        self.jog_axis = axis
        self._jog_tick(sign)

    def _jog_tick(self, sign: int) -> None:
        if self.jog_axis is None:
            return
        self.cmd(f"jog {self.jog_axis} {sign * self.jog_v.get():.2f}", quiet=True)
        self.jog_after = self.after(JOG_PERIOD_MS, lambda: self._jog_tick(sign))

    def jog_end(self, send: bool = True) -> None:
        if self.jog_after is not None:
            self.after_cancel(self.jog_after)
            self.jog_after = None
        if self.jog_axis is not None:
            self.jog_axis = None
            if send:
                self.cmd("stop", quiet=True)

    # panel de articulaciones
    def notice(self, text: str) -> None:
        self.aviso.set(text)

    def step_size(self) -> float:
        try:
            return abs(float(self.paso.get().replace(",", "."))) or 1.0
        except ValueError:
            return 1.0

    def _step_labels(self) -> None:
        p = self.step_size()
        for row in self.rows.values():
            for b, mult in row.b_step:
                b.configure(text=f"{'−' if mult < 0 else '+'}{abs(mult) * p:g}")

    def axis_goto(self, key: str, v: float) -> None:
        """Destino absoluto de un solo eje: 'move <eje> <pos>' (pinza: 'grip <grados>')."""
        row = self.rows[key]
        if not row.enabled:
            return
        if not row.lo <= v <= row.hi:
            self.notice(f"{row.name}: {v:g} fuera de límites [{row.lo:g}, {row.hi:g}]")
            return
        self._axis_send(key, v, f"grip {v:.1f}" if key == "grip" else f"move {key} {v:.2f}")

    def axis_step(self, key: str, delta: float) -> None:
        """Paso relativo de un solo eje, recortado a los límites: 'rel <eje> <delta>'."""
        row = self.rows[key]
        if not row.enabled:
            return
        base = row.real if row.real is not None else (self.grip_cfg["open"] if key == "grip" else None)
        if base is None:
            return
        v = min(row.hi, max(row.lo, base + delta))
        if abs(v - base) < 0.005:
            self.notice(f"{row.name}: en el límite ({v:g} {row.unit})")
            return
        self._axis_send(key, v, f"grip {v:.1f}" if key == "grip" else f"rel {key} {v - base:.2f}")

    def grip_cmd(self, sub: str) -> None:
        if self.rows["grip"].enabled:
            self._axis_send("grip", self.grip_cfg[sub], f"grip {sub}")

    def _axis_send(self, key: str, v: float, text: str) -> None:
        row = self.rows[key]
        prev = row.target
        row.set_target(v)
        self.update_ghost()
        self.notice("")
        self.cmd(text, then=lambda r: self._axis_reply(key, prev, r))

    def _axis_reply(self, key: str, prev, r) -> None:
        row = self.rows[key]
        if not r.ok:
            row.set_target(prev)   # BUSY: sigue en curso el movimiento anterior
            self.notice(f"{row.name}: {r.code} · {P.ERROR_CODES.get(r.code, r.text)}")
        elif key == "grip":
            self.grip_deg = float(r.data.get("deg", row.target if row.target is not None else 0.0))
            row.set_real(self.grip_deg)
            row.set_target(None)
        self.update_ghost()

    def update_ghost(self) -> None:
        """Fantasma del gemelo: destino (arrastre o movimiento en curso) con el resto de ejes en su sitio."""
        tg = [self.rows[k].shown_target() for k in JOINTS]
        real = [self.rows[k].real for k in JOINTS]
        if all(t is None for t in tg) or any(q is None for q in real):
            self._gem("set_target", None, None, None)
        else:
            self._gem("set_target", *(q if t is None else t for t, q in zip(tg, real)))

    def _on_params(self, key: str, r) -> None:
        """Respuesta de 'get <grupo>': límites blandos del eje o ángulos de la pinza."""
        d = {m.group(1): float(m.group(2)) for m in map(_PARAM.match, r.info if r.ok else []) if m}
        if key == "grip":
            self.grip_cfg.update({k: d[k] for k in ("open", "close") if k in d})
            self._gem("set_grip_cfg", self.grip_cfg["open"], self.grip_cfg["close"])
            lo, hi = d.get("min", 0.0), d.get("max", 180.0)
        else:
            lo, hi = d.get("softmin"), d.get("softmax")
            if lo is None or hi is None or not d.get("soft", 1) or lo >= hi:
                lo, hi = default_limits()[key]
        if lo < hi:
            self.limits[key] = (lo, hi)
            self.rows[key].set_limits(lo, hi)
            self._gem("set_limits", *(self.limits[k] for k in JOINTS))

    def _status_tick(self) -> None:
        self._ask_status()
        self.after(STATUS_PERIOD_MS, self._status_tick)

    def _ask_status(self, force: bool = False) -> None:
        """Pide 'status' (referenciado, fallos, pinza, control) si no hay ya una petición en cola."""
        now = time.monotonic()
        if self._status_off and not force:
            return
        if self.link is not None and (not self._status_t or now - self._status_t > 5.0):
            self._status_t = now
            self.cmd("status", quiet=True, then=self._on_status)

    def _status_failed(self) -> None:
        """Sin respuesta válida a 'status' (p. ej. una app de pruebas en la placa): no se insiste.

        Cada sondeo sin respuesta ocuparía la cola 3 s y metería texto en la consola de la app de pruebas.
        Se vuelve a sondear al reconectar o si llega telemetría del firmware completo.
        """
        self._status_t = 0.0
        if not self._status_off:
            self._status_off = True
            self.homed = None
            self._log("(panel de articulaciones bloqueado: el robot no contesta a 'status'; ¿app de pruebas?)")
            self.notice("El robot no contesta a 'status': panel bloqueado")
            self._refresh_locks()

    def _on_status(self, r) -> None:
        self._status_t = 0.0
        if self.link is None:
            return
        if not r.ok:
            self._status_failed()
            return
        if self._status_off:
            self.notice("")
        self._status_off = False
        if not self._params_ok:   # límites blandos y ángulos de la pinza, una vez por conexión
            self._params_ok = True
            for k in (*JOINTS, "grip"):
                self.cmd(f"get {k}", quiet=True, then=lambda rr, k=k: self._on_params(k, rr))
        h = str(r.data.get("homed", "")).split(",")
        self.homed = [c.strip() in ("1", "1.0") for c in h] if len(h) == 3 else None
        for line in r.info:   # "j1 mode=... homed=1 ... fault=none"
            name = line.split(" ", 1)[0].lower()
            if name in self.axis_fault:
                fl = str(P.parse_kv(line).get("fault", "none"))
                self.axis_fault[name] = None if fl in ("none", "0", "0.0", "-") else fl
        g = r.data.get("grip")   # grados, o "off/0.0" con el servo sin señal (el simulador Python no lo da)
        if g is not None:
            self.grip_deg = g if isinstance(g, float) else None
            self.rows["grip"].set_real(self.grip_deg)
        self.sb["ctrl"].set(str(r.data.get("ctrl", "—")))
        self._refresh_locks()

    def _refresh_locks(self) -> None:
        """Bloquea cada fila si no hay conexión, hay fallo/parada o el eje no está referenciado."""
        con, st = self.link is not None, self.state.get()
        for i, k in enumerate(JOINTS):
            row, fl = self.rows[k], self.axis_fault[k]
            if not con:
                row.set_state(False, "sin conexión", GRIS)
            elif st == "ESTOP":
                row.set_state(False, "PARADA", ROJO)
            elif fl or st == "FAULT":
                row.set_state(False, f"FALLO {fl or ''}".strip(), ROJO)
            elif self.homed is None:
                row.set_state(False, "sin estado", GRIS)
            elif not self.homed[i]:
                row.set_state(False, "sin referenciar", AMBAR)
            elif st == "DISABLED":
                row.set_state(True, "deshabilitado", AMBAR)
            else:
                row.set_state(True, "referenciado", VERDE)
        g = self.rows["grip"]
        if not con:
            g.set_state(False, "sin conexión", GRIS)
        elif st == "ESTOP":
            g.set_state(False, "PARADA", ROJO)
        else:
            g.set_state(True, "lista", VERDE)
        self.sb["ref"].set("—" if not con or self.homed is None else
                           " ".join(f"{k.upper()} {'sí' if h else 'no'}" for k, h in zip(JOINTS, self.homed)))
        fault = None
        if con and st in ("FAULT", "ESTOP"):
            fault = ", ".join(f"{k}: {v}" for k, v in self.axis_fault.items() if v) or st
        self._gem("set_status", con, homed=None if self.homed is None else tuple(self.homed), fault=fault)

    def _move(self, kind: str, entries) -> None:
        try:
            vals = [float(e.get().replace(",", ".")) for e in entries]
        except ValueError:
            messagebox.showwarning("Mover", "Introduce tres números")
            return
        self.cmd(f"{kind} {vals[0]:.3f} {vals[1]:.3f} {vals[2]:.3f}")

    def _copy_current(self) -> None:
        for es, keys in ((self.e_movej, ("j1", "j2", "j3")), (self.e_movel, ("x", "y", "z"))):
            for e, k in zip(es, keys):
                e.delete(0, "end")
                e.insert(0, self.pos[k].get())

    # puntos
    def refresh_points(self) -> None:
        def fill(r):
            self.tv.delete(*self.tv.get_children())
            for p in pts.parse_csv("\n".join(r.info)) if r.ok else []:
                self.tv.insert("", "end", iid=p.name, text=p.name,
                               values=(f"{p.j1:.2f}", f"{p.j2:.2f}", f"{p.j3:.2f}", "" if p.grip is None else f"{p.grip:.0f}"))
        self.cmd("p list", quiet=True, then=fill)

    def _selected_point(self) -> str | None:
        sel = self.tv.selection()
        return sel[0] if sel else None

    def _p_save(self) -> None:
        name = self.e_pname.get().strip() or (self._selected_point() or "")
        if not pts.valid_name(name):
            messagebox.showwarning("Puntos", "Nombre: 1..15 caracteres [A-Za-z0-9_]")
            return
        self.cmd(f"p save {name}", then=lambda r: self.refresh_points())

    def _p_sel(self, sub: str) -> None:
        name = self._selected_point()
        if not name:
            return
        if sub == "del" and not messagebox.askyesno("Puntos", f"¿Borrar el punto {name}?"):
            return
        self.cmd(f"p {sub} {name}", then=(lambda r: self.refresh_points()) if sub == "del" else None)

    def _p_import(self) -> None:
        f = filedialog.askopenfilename(filetypes=[("CSV", "*.csv")])
        if f:
            for p in pts.load(f):
                self.cmd(p.put_command())
            self.refresh_points()

    def _p_export(self) -> None:
        f = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV", "*.csv")])
        if f:
            self.cmd("p list", quiet=True, then=lambda r: pts.save(pts.parse_csv("\n".join(r.info)), f))

    # programas
    def refresh_programs(self) -> None:
        def fill(r):
            self.lb.delete(0, "end")
            for line in r.info if r.ok else []:
                self.lb.insert("end", line.split()[0].removesuffix(".rbt"))
        self.cmd("prog list", quiet=True, then=fill)

    def _selected_prog(self) -> str | None:
        sel = self.lb.curselection()
        return self.lb.get(sel[0]) if sel else None

    def _prog(self, sub: str) -> None:
        if sub in ("pause", "resume"):
            self.cmd(f"prog {sub}")
            return
        name = self._selected_prog()
        if not name:
            return
        if sub == "del" and not messagebox.askyesno("Programas", f"¿Borrar el programa {name}?"):
            return
        self.cmd(f"prog {sub} {name}", then=(lambda r: self.refresh_programs()) if sub == "del" else None)

    def _prog_cat(self) -> None:
        name = self._selected_prog()
        if not name:
            return

        def show(r):
            self.prog_text.delete("1.0", "end")
            self.prog_text.insert("end", "\n".join(l.split(": ", 1)[-1] for l in r.info))
        self.cmd(f"prog cat {name}", quiet=True, then=show)

    def _prog_upload(self) -> None:
        f = filedialog.askopenfilename(filetypes=[("Programas", "*.rbt")])
        if not f or self.link is None:
            return
        errs = progs.check_syntax(Path(f).read_text(encoding="utf-8"))
        if errs:
            messagebox.showerror("Programa", "\n".join(errs))
            return
        def job(lk):
            # En el hilo de órdenes: nada se intercala entre 'prog put' y el '.' final
            try:
                self.ui.put(("log", f"subido {Path(f).stem}: {progs.put_file(lk, f)}"))
            except (P.RobotError, ValueError, TimeoutError, AttributeError) as e:
                self.ui.put(("log", f"error al subir: {e}"))
            self.ui.put(("call", self.refresh_programs))
        self.jobs.put((job, True, None))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Consola de enseñanza del robot SCARA")
    ap.add_argument("--port", default=DEFAULT_PORT)
    ap.add_argument("--no-connect", action="store_true", help="abrir sin conectar")
    a = ap.parse_args(argv)
    root = tk.Tk()
    root.title("Robot SCARA · consola de enseñanza")
    w, h = min(1360, root.winfo_screenwidth() - 40), min(760, root.winfo_screenheight() - 80)
    root.geometry(f"{w}x{h}")
    root.minsize(min(1120, w), min(690, h))
    app = TeachPendant(root, a.port)
    if not a.no_connect:
        root.after(100, app.connect)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
