"""Documentación del conexionado eléctrico del robot SCARA (genera HTML con SVG y lo imprime a PDF con Edge/Chrome).

    python pinout_docs.py              # genera los dos documentos (HTML + PDF)
    python pinout_docs.py --solo-html  # solo los HTML (docs/electronica/fuente/)

Salida:
    docs/electronica/Pinout_completo_robot.pdf      ESP-ELE-001 rev. B: especificación técnica de interconexión y pinout
    docs/electronica/Guia_montaje_electronica.pdf   guía didáctica paso a paso con dibujos de las placas
    docs/electronica/fuente/*.html                  fuentes (se imprimen a PDF con el navegador)

Los pines salen de firmware/include/config.h (AXIS_PINS, GRIPPER_PIN) y el reparto de drivers de la tabla de docs/PINOUT.md
(las dos cosas las comprueba pc/tests/test_coherence.py). Si cambia el cableado, se cambia allí y se regenera.
"""
from __future__ import annotations

import argparse
import html
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT_DIR = ROOT / "docs" / "electronica"
SRC_DIR = OUT_DIR / "fuente"

DOC_CODE = "ESP-ELE-001"
REV = "B"
FECHA = "08/11/2026"
AUTORES = "A. González · A. Fernández · M. Reyes Verde · S. Álvarez"
PROYECTO = "Robot SCARA · Arquitectura de Control de Robots"

# ============================================================================================
# Datos
# ============================================================================================

# ESP32-DevKitC (38 pines), vista superior: antena arriba, USB abajo. J2 = fila izquierda, J3 = fila derecha.
# (serigrafía, GPIO, tipo)  tipo: pwr, pwr5, gnd, en, in (solo entrada), io, strap (arranque), uart, flash
ESP_J2 = [("3V3", None, "pwr"), ("EN", None, "en"), ("VP", 36, "in"), ("VN", 39, "in"), ("34", 34, "in"), ("35", 35, "in"),
          ("32", 32, "io"), ("33", 33, "io"), ("25", 25, "io"), ("26", 26, "io"), ("27", 27, "io"), ("14", 14, "io"),
          ("12", 12, "strap"), ("GND", None, "gnd"), ("13", 13, "io"), ("SD2", 9, "flash"), ("SD3", 10, "flash"),
          ("CMD", 11, "flash"), ("5V", None, "pwr5")]
ESP_J3 = [("GND", None, "gnd"), ("23", 23, "io"), ("22", 22, "io"), ("TX", 1, "uart"), ("RX", 3, "uart"), ("21", 21, "io"),
          ("GND", None, "gnd"), ("19", 19, "io"), ("18", 18, "io"), ("5", 5, "strap"), ("17", 17, "io"), ("16", 16, "io"),
          ("4", 4, "io"), ("0", 0, "strap"), ("2", 2, "strap"), ("15", 15, "strap"), ("SD1", 8, "flash"), ("SD0", 7, "flash"),
          ("CLK", 6, "flash")]

TB_LEFT = ["VM", "VCC", "GND", "AO1", "AO2", "BO2", "BO1", "GND"]        # lado de potencia (serigrafía del módulo)
TB_RIGHT = ["PWMA", "AIN2", "AIN1", "STBY", "BIN1", "BIN2", "PWMB", "GND"]  # lado de señales
MOTOR_CONN = [("M1", "#d23434"), ("GND", "#222222"), ("C1", "#e3b922"), ("C2", "#2e9e4f"), ("3V3", "#2f6fd6"), ("M2", "#f4f4f4")]

COL = {"pwm": "#7b3fbf", "in1": "#1f77b4", "in2": "#17a2a2", "v12": "#d62728", "gnd": "#222222", "v33": "#e07a12",
       "v5": "#c2185b", "lim": "#8e44ad", "srv_s": "#ef7d1a", "srv_v": "#d23434", "srv_g": "#7a4a1c", "jump": "#d9a400"}


@dataclass
class Axis:
    name: str            # J1, J2, J3
    title: str           # base, eje Z, codo
    pwm: int
    in1: int
    in2: int
    enc_a: int
    enc_b: int
    lim_min: int
    lim_max: int
    ledc: int
    driver: str          # D1 / D2
    ch: str              # A, B, AB
    lim_names: tuple = ("", "")


@dataclass
class Data:
    axes: list
    grip_pin: int
    grip_ledc: int
    limit_active_low: int
    extra: dict = field(default_factory=dict)

    def ax(self, n):
        return next(a for a in self.axes if a.name == n)


def load_data() -> Data:
    cfg = (ROOT / "firmware" / "include" / "config.h").read_text(encoding="utf-8")
    block = cfg[cfg.index("AXIS_PINS"):]
    rows = re.findall(r"\{\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+),\s*(\d+)\s*\},\s*//\s*(J\d)", block)[:3]
    grip = int(re.search(r"GRIPPER_PIN\s*=\s*(\d+)", cfg).group(1))
    grip_ch = int(re.search(r"GRIPPER_LEDC_CH\s*=\s*(\d+)", cfg).group(1))
    lal = int(re.search(r"#define\s+LIMIT_ACTIVE_LOW\s+(\d)", cfg).group(1))
    pin_md = (ROOT / "docs" / "PINOUT.md").read_text(encoding="utf-8")
    drv = {}
    for m in re.finditer(r"^\|\s*(J\d)\s*\|(?:[^|]*\|){8}\s*([^|]+?)\s*\|\s*$", pin_md, re.M):
        d = m.group(2)
        num = re.search(r"#(\d)", d).group(1)
        ch = "AB" if ("A+B" in d or "paralelo" in d) else ("A" if "canal A" in d else "B")
        drv[m.group(1)] = (f"D{num}", ch)
    titles = {"J1": "base", "J2": "eje Z", "J3": "codo"}
    lim_names = {"J1": ("J1 inicio", "J1 fin"), "J2": ("J2 abajo", "J2 arriba"), "J3": ("J3 inicio", "J3 fin")}
    axes = []
    for r in rows:
        v = [int(x) for x in r[:8]]
        n = r[8]
        axes.append(Axis(n, titles[n], *v, drv[n][0], drv[n][1], lim_names[n]))
    return Data(axes, grip, grip_ch, lal)


def tb_pins(ch):
    """Pines del TB6612 de un canal: (PWM, IN1, IN2, OUT1, OUT2)."""
    return ("PWMB", "BIN1", "BIN2", "BO1", "BO2") if ch == "B" else ("PWMA", "AIN1", "AIN2", "AO1", "AO2")


def esp_pin_of(gpio):
    """(fila, número 1..19, serigrafía) de un GPIO en la DevKitC de 38 pines."""
    for hdr, rows in (("J2", ESP_J2), ("J3", ESP_J3)):
        for i, (silk, g, _) in enumerate(rows):
            if g == gpio:
                return hdr, i + 1, silk
    raise KeyError(gpio)


def esp_label(gpio):
    hdr, n, silk = esp_pin_of(gpio)
    return f"GPIO{gpio} ({hdr}-{n})"


def wiring(d: Data):
    """Lista de cableado completa: dicts con id, grupo, desde, hasta, red, color, tension, nota."""
    W = []

    def add(g, a, b, net, col, v, nota=""):
        W.append({"grupo": g, "desde": a, "hasta": b, "red": net, "color": col, "tension": v, "nota": nota})

    add("A", "Fuente 12 V (+)", "Driver 1 · VM", "+12V", "rojo", "12 V", "directo de la fuente, nunca por la protoboard")
    add("A", "Fuente 12 V (+)", "Driver 2 · VM", "+12V", "rojo", "12 V", "")
    add("A", "Fuente 12 V (−)", "Driver 1 · GND (lado potencia)", "GND", "negro", "0 V", "retorno de potencia")
    add("A", "Fuente 12 V (−)", "Driver 2 · GND (lado potencia)", "GND", "negro", "0 V", "")
    add("A", "ESP32 · 3V3 (J2-1)", "Regleta +3V3", "+3V3", "naranja", "3,3 V", "alimenta toda la lógica")
    add("A", "ESP32 · GND (J2-14)", "Regleta GND", "GND", "negro", "0 V", "masa común (une lógica y potencia por los drivers)")
    for dn in ("Driver 1", "Driver 2"):
        add("A", f"{dn} · VCC", "Regleta +3V3", "+3V3", "naranja", "3,3 V", "lógica del TB6612")
        add("A", f"{dn} · GND (lado señales)", "Regleta GND", "GND", "negro", "0 V", "")
        add("A", f"{dn} · STBY", f"{dn} · VCC (puente)", "+3V3", "puente", "3,3 V", "siempre habilitado: no hay corte por software")
    for a, b in (("AIN1", "BIN1"), ("AIN2", "BIN2"), ("PWMA", "PWMB"), ("AO1", "BO1"), ("AO2", "BO2")):
        ax = next(x for x in d.axes if x.driver == "D2")
        add("A", f"Driver 2 · {a}", f"Driver 2 · {b} (puente)", "", "puente", "", f"canales en paralelo para {ax.name}")
    for ax in d.axes:
        dn = "Driver 1" if ax.driver == "D1" else "Driver 2"
        pwm, in1, in2, o1, o2 = tb_pins("A" if ax.ch == "AB" else ax.ch)
        add("S", f"ESP32 · {esp_label(ax.pwm)}", f"{dn} · {pwm}", f"{ax.name}_PWM", "violeta", "3,3 V", f"LEDC {ax.ledc}, 20 kHz, 10 bit")
        add("S", f"ESP32 · {esp_label(ax.in1)}", f"{dn} · {in1}", f"{ax.name}_IN1", "azul", "3,3 V", "")
        add("S", f"ESP32 · {esp_label(ax.in2)}", f"{dn} · {in2}", f"{ax.name}_IN2", "turquesa", "3,3 V", "")
    for ax in d.axes:
        dn = "Driver 1" if ax.driver == "D1" else "Driver 2"
        pwm, in1, in2, o1, o2 = tb_pins("A" if ax.ch == "AB" else ax.ch)
        extra = " (+ " + ("BO1" if o1 == "AO1" else "") + ")" if ax.ch == "AB" else ""
        add("M", f"Motor {ax.name} · M1 (rojo)", f"{dn} · {o1}" + (" (= BO1)" if ax.ch == "AB" else ""), f"{ax.name}_M1", "rojo", "12 V PWM", "")
        add("M", f"Motor {ax.name} · M2 (blanco)", f"{dn} · {o2}" + (" (= BO2)" if ax.ch == "AB" else ""), f"{ax.name}_M2", "blanco", "12 V PWM",
            "si gira al revés: motdir en el firmware (t04)")
    for ax in d.axes:
        add("E", f"Motor {ax.name} · C1 (amarillo)", f"ESP32 · {esp_label(ax.enc_a)}", f"{ax.name}_ENC_A", "amarillo", "3,3 V",
            "solo entrada, sin pull-up" if ax.enc_a in (34, 35, 36, 39) else "")
        add("E", f"Motor {ax.name} · C2 (verde)", f"ESP32 · {esp_label(ax.enc_b)}", f"{ax.name}_ENC_B", "verde", "3,3 V",
            "pin de arranque (aceptado)" if ax.enc_b in (0, 2, 5, 12, 15) else ("solo entrada, sin pull-up" if ax.enc_b in (34, 35, 36, 39) else ""))
        add("E", f"Motor {ax.name} · 3V3 (azul)", "Regleta +3V3", "+3V3", "azul", "3,3 V", "nunca a 5 V")
        add("E", f"Motor {ax.name} · GND (negro)", "Regleta GND", "GND", "negro", "0 V", "")
    for ax in d.axes:
        for nm, pin, kind in ((ax.lim_names[0], ax.lim_min, "MIN = home"), (ax.lim_names[1], ax.lim_max, "MAX")):
            add("F", f"Final {nm} · S", f"ESP32 · {esp_label(pin)}", f"LIM_{ax.name}_{'MIN' if kind.startswith('MIN') else 'MAX'}", "violeta", "3,3 V",
                kind)
            add("F", f"Final {nm} · VCC", "Regleta +3V3", "+3V3", "naranja", "3,3 V", "nunca a 5 V")
            add("F", f"Final {nm} · GND", "Regleta GND", "GND", "negro", "0 V", "")
    add("P", "Servo SG90 · naranja (señal)", f"ESP32 · {esp_label(d.grip_pin)}", "GRIP_PWM", "naranja", "3,3 V", f"LEDC {d.grip_ledc}, 50 Hz, 16 bit")
    add("P", "Servo SG90 · rojo (+)", "ESP32 · 5V (J2-19)", "+5V_USB", "rojo", "5 V", "provisional (USB, sin carga): fuente de 5 V aparte en la versión final")
    add("P", "Servo SG90 · marrón (−)", "Regleta GND", "GND", "marrón", "0 V", "")
    add("A", "ESP32 · micro-USB", "Ordenador", "USB", "cable USB de datos", "5 V", "programación, consola y alimentación de la lógica")
    for i, w in enumerate(W, 1):
        w["id"] = f"W{i:02d}"
    return W


# ============================================================================================
# SVG
# ============================================================================================

def esc(s):
    return html.escape(str(s), quote=True)


class S:
    """Acumulador de elementos SVG (unidades: mm)."""

    def __init__(self):
        self.e = []

    def add(self, x):
        self.e.append(x)
        return self

    def rect(self, x, y, w, h, fill="none", stroke="none", sw=0.3, rx=0, op=1.0, extra=""):
        return self.add(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{rx:.2f}" fill="{fill}" '
                        f'stroke="{stroke}" stroke-width="{sw}" opacity="{op}" {extra}/>')

    def circle(self, x, y, r, fill="none", stroke="none", sw=0.3, op=1.0):
        return self.add(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" opacity="{op}"/>')

    def line(self, x1, y1, x2, y2, stroke="#000", sw=0.3, dash="", op=1.0, cap="round"):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        return self.add(f'<line x1="{x1:.2f}" y1="{y1:.2f}" x2="{x2:.2f}" y2="{y2:.2f}" stroke="{stroke}" stroke-width="{sw}" '
                        f'stroke-linecap="{cap}" opacity="{op}"{d}/>')

    def path(self, d, stroke="#000", sw=0.3, fill="none", op=1.0, dash="", join="round"):
        ds = f' stroke-dasharray="{dash}"' if dash else ""
        return self.add(f'<path d="{d}" stroke="{stroke}" stroke-width="{sw}" fill="{fill}" opacity="{op}" '
                        f'stroke-linejoin="{join}" stroke-linecap="round"{ds}/>')

    def poly(self, pts, stroke="#000", sw=0.3, fill="none", op=1.0, dash=""):
        d = "M" + " L".join(f"{x:.2f} {y:.2f}" for x, y in pts)
        return self.path(d, stroke, sw, fill, op, dash)

    def text(self, x, y, s, size=3.0, fill="#111", anchor="start", weight="normal", fam="sans", op=1.0, rot=0, italic=False):
        f = {"sans": "'Segoe UI', Arial, sans-serif", "mono": "Consolas, 'Courier New', monospace",
             "cond": "'Arial Narrow', 'Segoe UI', Arial, sans-serif"}[fam]
        tr = f' transform="rotate({rot} {x:.2f} {y:.2f})"' if rot else ""
        st = ' font-style="italic"' if italic else ""
        return self.add(f'<text x="{x:.2f}" y="{y:.2f}" font-size="{size}" font-family="{f}" fill="{fill}" text-anchor="{anchor}" '
                        f'font-weight="{weight}" opacity="{op}"{tr}{st}>{esc(s)}</text>')

    def svg(self, w=297, h=210, defs=""):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}mm" height="{h}mm">'
                f'<defs>{DEFS}{defs}</defs>' + "".join(self.e) + "</svg>")


DEFS = """
<linearGradient id="gShield" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#eef1f4"/><stop offset=".5" stop-color="#c3c9cf"/><stop offset="1" stop-color="#9aa2aa"/></linearGradient>
<linearGradient id="gCan" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f1f3f5"/><stop offset=".45" stop-color="#b9c0c6"/><stop offset="1" stop-color="#7f878e"/></linearGradient>
<linearGradient id="gGear" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f3d27a"/><stop offset=".5" stop-color="#d4a53a"/><stop offset="1" stop-color="#9c7420"/></linearGradient>
<linearGradient id="gPad" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffe9a8"/><stop offset="1" stop-color="#c99a2c"/></linearGradient>
<linearGradient id="gUsb" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e9ecef"/><stop offset="1" stop-color="#9aa1a8"/></linearGradient>
<linearGradient id="gServo" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#2a7fd4"/><stop offset="1" stop-color="#1557a0"/></linearGradient>
<linearGradient id="gPsu" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#4b5058"/><stop offset="1" stop-color="#2b2f35"/></linearGradient>
<pattern id="hatch" width="1.5" height="1.5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="1.5" stroke="#bbb" stroke-width=".4"/></pattern>
"""


# --------------------------------------------------------------------------------------------
# Dibujos realistas
# --------------------------------------------------------------------------------------------

def draw_esp32(g: S, x, y, s, used=None, dim=False, labels="inside", ext=None):
    """ESP32-DevKitC de 38 pines, vista superior (antena arriba, USB abajo). Devuelve {clave: (x, y)}.
    Claves: 'J2-n', 'J3-n', 'GPIOn', '3V3', '5V', 'GND_J2_14'..."""
    used = used or {}
    op = 0.35 if dim else 1.0
    W, H = 28.0 * s, 55.0 * s
    g.rect(x, y, W, H, fill="#1f2024", stroke="#09090a", sw=0.35, rx=1.0 * s, op=op)
    # módulo ESP32-WROOM-32 (PCB con antena impresa + blindaje)
    mx, my = x + 5.0 * s, y + 0.6 * s
    g.rect(mx, my, 18 * s, 25.5 * s, fill="#2c3036", stroke="#14161a", sw=0.2, rx=0.4 * s, op=op)
    ant = " ".join(f"{'M' if i == 0 else 'L'}{mx + (2 + i * 1.75) * s:.2f} {my + (1.2 if i % 2 == 0 else 4.6) * s:.2f}" for i in range(9))
    g.path(ant, stroke="#c9a44a", sw=0.45 * s / 1.55, op=op)
    g.rect(mx + 0.7 * s, my + 6.6 * s, 16.6 * s, 17.8 * s, fill="url(#gShield)", stroke="#7d858d", sw=0.2, rx=0.4 * s, op=op)
    g.text(mx + 9 * s, my + 11.5 * s, "ESPRESSIF", size=1.25 * s, fill="#5d646b", anchor="middle", weight="bold", op=op)
    g.text(mx + 9 * s, my + 14.3 * s, "ESP32-WROOM-32", size=1.15 * s, fill="#5d646b", anchor="middle", op=op)
    g.text(mx + 9 * s, my + 16.6 * s, "Wi-Fi · BT", size=0.95 * s, fill="#737a81", anchor="middle", op=op)
    # componentes inferiores: regulador, CP2102, LED, pulsadores, micro-USB
    g.rect(x + 4.6 * s, y + 34.5 * s, 6.5 * s, 3.5 * s, fill="#2a2a2a", stroke="#555", sw=0.15, op=op)
    g.rect(x + 13.0 * s, y + 35.0 * s, 5.0 * s, 5.0 * s, fill="#151515", stroke="#555", sw=0.15, op=op)
    g.text(x + 15.5 * s, y + 38.0 * s, "CP2102", size=0.75 * s, fill="#9aa", anchor="middle", op=op)
    g.circle(x + 21.0 * s, y + 41.0 * s, 0.55 * s, fill="#e53935", op=op)
    for bx, nm in ((x + 6.2 * s, "EN"), (x + 18.8 * s, "BOOT")):
        g.rect(bx, y + 50.8 * s, 3.0 * s, 3.0 * s, fill="#d7dbdf", stroke="#8a9096", sw=0.15, rx=0.3 * s, op=op)
        g.circle(bx + 1.5 * s, y + 52.3 * s, 0.85 * s, fill="#2b2b2b", op=op)
        g.text(bx + 1.5 * s, y + 54.75 * s, nm, size=0.8 * s, fill="#e8e8e8", anchor="middle", weight="bold", op=op)
    g.rect(x + 10.5 * s, y + 51.0 * s, 7.0 * s, 5.0 * s, fill="url(#gUsb)", stroke="#6c737a", sw=0.2, rx=0.5 * s, op=op)
    g.rect(x + 11.6 * s, y + 52.6 * s, 4.8 * s, 1.4 * s, fill="#3a3f45", rx=0.3 * s, op=op)
    # tiras de pines
    pins = {}
    for hdr, rows, px in (("J2", ESP_J2, x + 1.3 * s), ("J3", ESP_J3, x + 26.7 * s)):
        g.rect(px - 1.25 * s, y + 2.9 * s, 2.5 * s, 48.3 * s, fill="#0d0d0d", rx=0.3 * s, op=op)
        for i, (silk, gp, kind) in enumerate(rows):
            py = y + (4.2 + 2.54 * i) * s
            key = f"{hdr}-{i + 1}"
            pins[key] = (px, py)
            if gp is not None:
                pins[f"GPIO{gp}"] = (px, py)
            if silk in ("3V3", "5V"):
                pins[silk] = (px, py)
            if silk == "GND":
                pins[f"GND_{hdr}_{i + 1}"] = (px, py)
            col = used.get(key)
            g.rect(px - 0.75 * s, py - 0.75 * s, 1.5 * s, 1.5 * s, fill="url(#gPad)", stroke="#7a5a10", sw=0.12, op=op)
            g.circle(px, py, 0.33 * s, fill="#3b2b05", op=op)
            if col:
                g.circle(px, py, 1.25 * s, stroke=col, sw=0.5, op=1.0)
            if labels == "inside":
                left = hdr == "J2"
                tx = px + (1.6 * s if left else -1.6 * s)
                lab = {"VP": "VP 36", "VN": "VN 39"}.get(silk, silk)
                bw = (len(lab) * 0.62 + 0.9) * 1.45 * s / 1.55 * 1.55 * 0.68
                g.rect(tx - (0 if left else bw), py - 1.05 * s, bw, 2.1 * s, fill="#1f2024", rx=0.3 * s, op=0.92 * op)
                bad = kind in ("flash", "uart", "en") or silk == "12" or silk == "0"
                fc = "#ffd54a" if col else ("#e57373" if bad else "#f2f2f2")
                g.text(tx + (0.25 * s if left else -0.25 * s), py + 0.55 * s, lab, size=1.45 * s * 0.95, fill=fc,
                       anchor="start" if left else "end", weight="bold" if col else "normal", fam="mono",
                       op=(1.0 if col else (0.85 if not dim else 0.4)))
    if ext:
        ext(g, pins)
    return pins


def draw_tb6612(g: S, x, y, s, rot180=False, title="", used=None, dim=False):
    """Módulo TB6612FNG (rojo, 20,3 × 20,3 mm, 2 × 8 pines). rot180: girado 180° (la columna de señales queda a la
    izquierda). Las etiquetas se dejan derechas para poder leerlas."""
    used = used or {}
    op = 0.35 if dim else 1.0
    W = 20.3 * s
    g.rect(x, y, W, W, fill="#b3262d", stroke="#5c1014", sw=0.3, rx=0.8 * s, op=op)
    # chip SSOP24 y condensadores
    cx, cy = x + W / 2, y + W / 2
    g.rect(cx - 2.6 * s, cy - 4.0 * s, 5.2 * s, 8.0 * s, fill="#151515", stroke="#444", sw=0.15, op=op)
    for k in range(12):
        for sx in (-1, 1):
            g.rect(cx + sx * 2.6 * s - (0.6 * s if sx < 0 else 0), cy - 3.6 * s + k * 0.65 * s, 0.6 * s, 0.32 * s, fill="#c0c4c8", op=op)
    g.text(cx, cy - 0.3 * s, "TB6612", size=0.95 * s, fill="#d0d0d0", anchor="middle", rot=180 if rot180 else 0, op=op)
    g.text(cx, cy + 1.1 * s, "FNG", size=0.95 * s, fill="#d0d0d0", anchor="middle", rot=180 if rot180 else 0, op=op)
    for k in range(2):
        yy = (y + 1.2 * s) if not rot180 else (y + W - 3.2 * s)
        g.rect(cx - 3.0 * s + k * 4.0 * s, yy, 2.0 * s, 2.0 * s, fill="#c9a36b", stroke="#8a6a3a", sw=0.1, op=op)
    pins = {}
    p0 = (W - 7 * 2.54 * s) / 2
    cols = ((TB_LEFT, x + 2.5 * s), (TB_RIGHT, x + W - 2.5 * s))
    for names, px in cols:
        for k, nm in enumerate(names):
            py = y + p0 + 2.54 * k * s
            X, Y = px, py
            if rot180:
                X, Y = x + W - (px - x), y + W - (py - y)
            key = nm if nm != "GND" else f"GND_{'P' if names is TB_LEFT else 'S'}{k}"
            pins[key] = (X, Y)
            g.circle(X, Y, 0.85 * s, fill="url(#gPad)", stroke="#7a5a10", sw=0.12, op=op)
            g.circle(X, Y, 0.38 * s, fill="#2b1b00", op=op)
            col = used.get(key)
            if col:
                g.circle(X, Y, 1.35 * s, stroke=col, sw=0.5)
            left_col = (X - x) < W / 2
            tx = X + (1.4 * s if left_col else -1.4 * s)
            g.text(tx, Y + 0.45 * s, nm, size=1.2 * s, fill="#ffd54a" if col else "#fbe9e9", anchor="start" if left_col else "end",
                   weight="bold", fam="mono", op=1.0 if col else (0.9 * op))
    pins["GND_P"] = pins["GND_P2"]
    pins["GND_S"] = pins["GND_S7"]
    if title:
        g.text(x + W / 2, y + W + 4.0, title, size=3.0, anchor="middle", weight="bold", op=1.0 if not dim else 0.5)
    return pins


def draw_motor(g: S, x, y, s, title, conn_x, conn_y, pitch, conn_right=True, dim=False, used=None, title_left=False):
    """Motorreductor JGB37-520 con encoder (vista lateral, eje a la izquierda) y su conector de 6 hilos dibujado como
    regleta vertical (M1, GND, C1, C2, 3V3, M2) en (conn_x, conn_y), paso `pitch`."""
    used = used or {}
    op = 0.35 if dim else 1.0
    h = 37 * s
    cy = y + h / 2
    g.rect(x, cy - 3 * s, 12 * s, 6 * s, fill="url(#gCan)", stroke="#666", sw=0.15, op=op)            # eje
    g.line(x, cy - 1.8 * s, x + 12 * s, cy - 1.8 * s, stroke="#777", sw=0.15, op=op)
    g.rect(x + 12 * s, y, 22 * s, h, fill="url(#gGear)", stroke="#8a6a1e", sw=0.2, rx=1.5 * s, op=op)     # reductora
    for k in range(1, 4):
        g.line(x + (12 + 5.5 * k) * s, y + 0.8 * s, x + (12 + 5.5 * k) * s, y + h - 0.8 * s, stroke="#a8842c", sw=0.15, op=op)
    g.rect(x + 34 * s, y + 2 * s, 30 * s, h - 4 * s, fill="url(#gCan)", stroke="#6c737a", sw=0.2, rx=1.5 * s, op=op)  # motor
    g.rect(x + 64 * s, y + 2.5 * s, 2.2 * s, h - 5 * s, fill="#1e6b3f", stroke="#0f3f24", sw=0.15, op=op)  # PCB del encoder
    g.rect(x + 66.2 * s, cy - 4.5 * s, 3.5 * s, 9 * s, fill="#f2efe6", stroke="#aaa", sw=0.15, op=op)    # conector XH
    g.text(x + 38 * s, cy + 1.2 * s, "JGB37-520", size=2.2 * s / 0.55 * 0.55, fill="#4a5056", op=op)
    if title_left:
        g.text(x - 2.0, cy + 1.0, title, size=3.0, anchor="end", weight="bold", op=1.0 if not dim else 0.5)
    else:
        g.text(x + 33 * s, y - 2.0, title, size=3.0, anchor="middle", weight="bold", op=1.0 if not dim else 0.5)
    # cable de 6 hilos hasta la regleta
    pins = {}
    sx = x + 69.7 * s
    for k, (nm, col) in enumerate(MOTOR_CONN):
        py = conn_y + k * pitch
        yy = cy - 3.2 * s + k * 1.28 * s
        mid = (sx + conn_x) / 2
        d = f"M{sx:.2f} {yy:.2f} C{mid:.2f} {yy:.2f} {mid:.2f} {py:.2f} {conn_x - 2.2:.2f} {py:.2f}"
        if col == "#f4f4f4":
            g.path(d, stroke="#888", sw=0.75, op=op)
        g.path(d, stroke=col, sw=0.5, op=op)
    g.rect(conn_x - 2.2, conn_y - pitch / 2, 4.4, 6 * pitch, fill="#f6f4ee", stroke="#9a968a", sw=0.2, rx=0.4, op=op)
    for k, (nm, col) in enumerate(MOTOR_CONN):
        py = conn_y + k * pitch
        px = conn_x + (2.2 if conn_right else -2.2)
        pins[nm] = (px, py)
        g.circle(px, py, 0.6, fill="#d9b44a", stroke="#7a5a10", sw=0.12, op=op)
        c = used.get(nm)
        if c:
            g.circle(px, py, 1.1, stroke=c, sw=0.45)
        g.text(conn_x, py + 0.75, nm, size=2.0, anchor="middle", weight="bold", fam="mono", fill="#333", op=op)
    return pins


def draw_endstop(g: S, x, y, s, title, pin_txt, dim=False, used=None, header_right=False):
    """Módulo de final de carrera (tipo RAMPS / Makerbot: PCB roja, microinterruptor con palanca y conector S/GND/VCC)."""
    used = used or {}
    op = 0.35 if dim else 1.0
    W, H = 40 * s, 16 * s
    g.rect(x, y, W, H, fill="#b3262d", stroke="#5c1014", sw=0.25, rx=0.8 * s, op=op)
    sx = x + (6 if not header_right else 14) * s
    g.rect(sx, y + 3 * s, 20 * s, 10 * s, fill="#1b1b1b", stroke="#444", sw=0.15, rx=0.4 * s, op=op)   # microinterruptor
    g.path(f"M{sx + 2 * s:.2f} {y + 3 * s:.2f} L{sx + 22 * s:.2f} {y - 1.2 * s:.2f}", stroke="#c9ced3", sw=0.9 * s / 0.7 * 0.7, op=op)
    g.circle(sx + 22 * s, y - 1.2 * s, 1.1 * s, fill="#c9ced3", stroke="#777", sw=0.1, op=op)
    g.circle(x + (34 if not header_right else 4) * s, y + 4 * s, 0.9 * s, fill="#ff5252", op=op)      # LED
    hw = 7.5                                      # conector blanco de 3 vías (dibujado ampliado)
    hx = x - hw if not header_right else x + W
    pins = {}
    g.rect(hx, y + H / 2 - 5.0, hw, 10.0, fill="#f6f4ee", stroke="#9a968a", sw=0.2, rx=0.4, op=op)
    for k, nm in enumerate(("S", "GND", "VCC")):
        py = y + H / 2 - 3.3 + k * 3.3
        px = hx if not header_right else hx + hw
        pins[nm] = (px, py)
        g.circle(px, py, 0.6, fill="#d9b44a", stroke="#7a5a10", sw=0.12, op=op)
        c = used.get(nm)
        if c:
            g.circle(px, py, 1.1, stroke=c, sw=0.45)
        g.text(hx + hw / 2 + (0.6 if not header_right else -0.6), py + 0.7, nm, size=1.9, anchor="middle", weight="bold",
               fam="mono", fill="#333", op=op)
    g.text(x + W / 2, y + H + 3.4, title, size=2.7, anchor="middle", weight="bold", op=1.0 if not dim else 0.5)
    if pin_txt:
        g.text(x + W / 2, y + H + 6.6, pin_txt, size=2.5, anchor="middle", fill="#6a1b9a", weight="bold", op=1.0 if not dim else 0.5)
    return pins


def draw_servo(g: S, x, y, s, dim=False, conn=(0, 0), used=None):
    """Servo SG90 (vista lateral) con su cable marrón/rojo/naranja hasta un conector hembra en `conn`."""
    used = used or {}
    op = 0.35 if dim else 1.0
    g.rect(x, y + 4 * s, 23 * s, 22.5 * s, fill="url(#gServo)", stroke="#0e3d73", sw=0.2, rx=0.8 * s, op=op)
    g.rect(x - 4.7 * s, y + 9 * s, 32.4 * s, 2.5 * s, fill="#2a7fd4", stroke="#0e3d73", sw=0.15, op=op)
    g.rect(x + 2 * s, y + 0.5 * s, 11 * s, 3.5 * s, fill="#2f86db", stroke="#0e3d73", sw=0.15, op=op)
    g.rect(x + 5.5 * s, y - 1.6 * s, 4 * s, 2.2 * s, fill="#f4f4f4", stroke="#999", sw=0.15, op=op)
    g.path(f"M{x - 6 * s:.2f} {y - 2.4 * s:.2f} L{x + 22 * s:.2f} {y - 2.4 * s:.2f}", stroke="#f7f7f7", sw=2.2 * s, op=op)
    g.path(f"M{x - 6 * s:.2f} {y - 2.4 * s:.2f} L{x + 22 * s:.2f} {y - 2.4 * s:.2f}", stroke="#bbb", sw=0.15, op=op)
    g.text(x + 11.5 * s, y + 17 * s, "SG90", size=3.0 * s / 0.9 * 0.9, fill="#e3f0ff", anchor="middle", weight="bold", op=op)
    pins = {}
    cx, cy = conn
    for k, (nm, col) in enumerate((("señal", COL["srv_s"]), ("+5V", COL["srv_v"]), ("GND", COL["srv_g"]))):
        sy = y + 20 * s + k * 1.0 * s
        py = cy + k * 3.0
        g.path(f"M{x + 23 * s:.2f} {sy:.2f} C{cx - 8:.2f} {sy:.2f} {cx - 8:.2f} {py:.2f} {cx - 2:.2f} {py:.2f}", stroke=col, sw=0.55, op=op)
    g.rect(cx - 2, cy - 1.6, 4.0, 9.2, fill="#1b1b1b", stroke="#444", sw=0.15, rx=0.3, op=op)
    for k, nm in enumerate(("señal", "+5V", "GND")):
        py = cy + k * 3.0
        pins[nm] = (cx + 2, py)
        g.circle(cx + 2, py, 0.55, fill="#d9b44a", op=op)
        c = used.get(nm)
        if c:
            g.circle(cx + 2, py, 1.05, stroke=c, sw=0.45)
        g.text(cx - 0.4, py + 0.65, {"señal": "S", "+5V": "+", "GND": "−"}[nm], size=1.9, fill="#ffffff", fam="mono", weight="bold",
               anchor="middle", op=op)
    return pins


def draw_psu(g: S, x, y, dim=False):
    op = 0.35 if dim else 1.0
    g.rect(x, y, 38, 17, fill="url(#gPsu)", stroke="#15171a", sw=0.3, rx=1.5, op=op)
    g.rect(x + 3, y + 3, 17, 7, fill="#10301c", stroke="#0a0a0a", sw=0.2, rx=0.6, op=op)
    g.text(x + 11.5, y + 8.6, "12.0 V", size=4.2, fill="#4cff7a", anchor="middle", fam="mono", weight="bold", op=op)
    g.text(x + 3, y + 14.6, "Fuente 12 V DC", size=2.4, fill="#e8e8e8", op=op)
    g.circle(x + 31, y + 5.5, 2.2, fill="#d62728", stroke="#7a1010", sw=0.2, op=op)
    g.text(x + 31, y + 6.6, "+", size=3.2, fill="#fff", anchor="middle", weight="bold", op=op)
    g.circle(x + 31, y + 12, 2.2, fill="#222", stroke="#000", sw=0.2, op=op)
    g.text(x + 31, y + 13.0, "−", size=3.2, fill="#fff", anchor="middle", weight="bold", op=op)
    return {"+": (x + 33.2, y + 5.5), "-": (x + 33.2, y + 12)}


def psu_wires(g, ps, p1, p2, sw):
    """12 V: de los bornes de la fuente (arriba, x 50–88) a VM y GND de potencia de los dos drivers, por debajo de la fuente."""
    (xp, yp), (xn, yn) = ps["+"], ps["-"]
    wire(g, [(xp, yp), (92, yp), (92, 37.0), (57, 37.0), (57, p1["VM"][1]), p1["VM"]], COL["v12"], sw=sw)
    wire(g, [(92, yp), (92, 20.5), (201, 20.5), (201, p2["VM"][1]), p2["VM"]], COL["v12"], sw=sw)
    wire(g, [(xn, yn), (95, yn), (95, 39.5), (59.5, 39.5), (59.5, p1["GND_P"][1]), p1["GND_P"]], COL["gnd"], sw=sw)
    wire(g, [(95, yn), (95, 23.0), (199, 23.0), (199, p2["GND_P"][1]), p2["GND_P"]], COL["gnd"], sw=sw)


def wire(g: S, pts, col, sw=0.7, dim=False, dash=""):
    """Cable con contorno (se ve sobre cualquier fondo)."""
    op = 0.22 if dim else 1.0
    outline = "#555" if col.lower() in ("#f4f4f4", "#ffffff") else "#ffffff"
    g.poly(pts, stroke=outline, sw=sw + 0.55, op=op, dash=dash)
    g.poly(pts, stroke=col if not dim else "#9a9a9a", sw=sw, op=op, dash=dash)
    if not dim:
        for p in (pts[0], pts[-1]):
            g.circle(p[0], p[1], sw * 0.75, fill=col, stroke="#222", sw=0.12)


def tag(g: S, x, y, txt, col, left=False, dim=False):
    """Etiqueta de red (lleva el cable a la regleta indicada)."""
    op = 0.3 if dim else 1.0
    w = len(txt) * 1.55 + 3.0
    x0 = x - w if left else x
    g.rect(x0, y - 2.1, w, 4.2, fill="#ffffff", stroke=col, sw=0.45, rx=2.1, op=op)
    g.text(x0 + w / 2, y + 0.95, txt, size=2.5, anchor="middle", weight="bold", fill=col if col != "#222222" else "#222", op=op)


def jumper(g: S, a, b, col=COL["jump"], bulge=4.0, dim=False):
    """Puente sobre la placa (arco entre dos pines)."""
    op = 0.25 if dim else 1.0
    (x1, y1), (x2, y2) = a, b
    mx, my = (x1 + x2) / 2 + bulge, (y1 + y2) / 2
    d = f"M{x1:.2f} {y1:.2f} Q{mx:.2f} {my:.2f} {x2:.2f} {y2:.2f}"
    g.path(d, stroke="#ffffff", sw=1.0, op=op)
    g.path(d, stroke=col if not dim else "#9a9a9a", sw=0.55, op=op)
    if not dim:
        g.circle(x1, y1, 0.45, fill=col)
        g.circle(x2, y2, 0.45, fill=col)


def rails(g: S, x0, x1, y_plus, y_gnd, dim=False):
    op = 0.4 if dim else 1.0
    g.rect(x0, y_plus - 3.0, x1 - x0, y_gnd - y_plus + 6.0, fill="#f3f1ec", stroke="#c9c4b8", sw=0.25, rx=1.0, op=op)
    g.line(x0 + 2, y_plus - 2.0, x1 - 2, y_plus - 2.0, stroke="#d62728", sw=0.35, op=op)
    g.line(x0 + 2, y_gnd + 2.0, x1 - 2, y_gnd + 2.0, stroke="#1f5fbf", sw=0.35, op=op)
    for yy in (y_plus, y_gnd):
        xx = x0 + 4
        while xx < x1 - 3:
            g.rect(xx - 0.45, yy - 0.45, 0.9, 0.9, fill="#8b877c", op=op)
            xx += 2.54
    g.text(x1 + 1.5, y_plus + 1.0, "+3V3", size=2.6, fill="#d62728", weight="bold", op=op)
    g.text(x1 + 1.5, y_gnd + 1.0, "GND", size=2.6, fill="#1f5fbf", weight="bold", op=op)


# --------------------------------------------------------------------------------------------
# Marco de página
# --------------------------------------------------------------------------------------------

def frame_guide(g: S, n, total, title, subtitle):
    g.rect(0, 0, 297, 210, fill="#fbfaf7")
    g.rect(0, 0, 297, 15.5, fill="#16324f")
    g.text(8, 10.2, title, size=6.0, fill="#ffffff", weight="bold")
    g.text(289, 10.2, subtitle, size=3.0, fill="#cfe0f2", anchor="end")
    g.line(8, 202, 289, 202, stroke="#c9c4b8", sw=0.3)
    g.text(8, 206.5, "Guía de montaje del sistema electrónico · Robot SCARA · rev. B · " + FECHA, size=2.4, fill="#666")
    g.text(289, 206.5, f"{n} / {total}", size=2.6, fill="#444", anchor="end", weight="bold")


def panel(g: S, x, y, w, title, items, color="#16324f"):
    """Recuadro de instrucciones (lista numerada con ajuste de línea simple)."""
    g.rect(x, y, w, 4.0 + 6.2, fill=color, rx=1.0)
    g.text(x + 3, y + 6.8, title, size=3.4, fill="#fff", weight="bold")
    yy = y + 15.0
    chars = int((w - 10) / 1.55)
    for i, it in enumerate(items, 1):
        lines = wrap(it, chars)
        g.circle(x + 4.2, yy - 1.0, 2.2, fill=color)
        g.text(x + 4.2, yy, str(i), size=2.6, fill="#fff", anchor="middle", weight="bold")
        for k, ln in enumerate(lines):
            g.text(x + 8.5, yy + k * 4.0, ln, size=2.75, fill="#1b1b1b")
        yy += 4.0 * len(lines) + 2.6
    g.rect(x, y, w, yy - y, stroke=color, sw=0.4, rx=1.0)
    return yy


def note(g: S, x, y, w, title, lines, col="#b26a00", bg="#fff6e0"):
    ls = []
    chars = int((w - 6) / 1.5)
    for ln in lines:
        ls += wrap(ln, chars)
    h = 8.5 + 3.8 * len(ls)
    g.rect(x, y, w, h, fill=bg, stroke=col, sw=0.4, rx=1.0)
    g.text(x + 3, y + 5.3, title, size=2.9, fill=col, weight="bold")
    for k, ln in enumerate(ls):
        g.text(x + 3, y + 9.6 + 3.8 * k, ln, size=2.6, fill="#2b2b2b")
    return y + h


def wrap(s, n):
    out, cur = [], ""
    for wd in s.split():
        if len(cur) + len(wd) + 1 > n and cur:
            out.append(cur)
            cur = wd
        else:
            cur = (cur + " " + wd).strip()
    if cur:
        out.append(cur)
    return out


# ============================================================================================
# Guía didáctica
# ============================================================================================
# Colocación común (mm): ESP32 en el centro, driver 1 a la izquierda, driver 2 a la derecha (girado 180°).
SE = 1.55
ESP_XY = (104.0, 30.0)
D1_XY = (88.0 - 17.8 * SE, 58.15)      # columna de señales del driver 1 alineada con GPIO32/33/25
D2_XY = (153.1, 50.27)                 # driver 2 girado: AIN1/AIN2/PWMA alineados con GPIO5/17/16
PITCH = 2.54 * SE


def guide_pages(d: Data):
    W = wiring(d)
    pages = []
    total = 13
    a1, a2, a3 = d.ax("J1"), d.ax("J2"), d.ax("J3")

    # ---------------- 1. Portada ----------------
    g = S()
    frame_guide(g, 1, total, "Guía de montaje del sistema electrónico", "Robot SCARA · ESP32 + 2 × TB6612FNG")
    g.text(8, 27, "Qué vamos a montar", size=4.4, weight="bold", fill="#16324f")
    blocks = [
        (8, 34, "Fuente 12 V", "potencia de los motores", "#d62728"),
        (8, 58, "Ordenador (USB)", "programa y alimenta la lógica a 5 V", "#555"),
        (74, 46, "ESP32 DevKitC", "38 pines · el «cerebro» · lógica a 3,3 V", "#16324f"),
        (140, 30, "Driver 1 · TB6612FNG", f"canal A → {a1.name} ({a1.title}) · canal B → {a2.name} ({a2.title})", "#b3262d"),
        (140, 52, "Driver 2 · TB6612FNG", f"canales A+B en paralelo → {a3.name} ({a3.title})", "#b3262d"),
        (140, 74, "3 motores JGB37-520", "con encoder magnético (2 canales)", "#9c7420"),
        (74, 74, "6 finales de carrera", "2 por eje · inicio/fin (home)", "#8e44ad"),
        (74, 96, "Servo SG90", "abre y cierra la pinza", "#1557a0"),
    ]
    for bx, by, t1, t2, c in blocks:
        g.rect(bx, by, 58, 16, fill="#ffffff", stroke=c, sw=0.6, rx=1.5)
        g.rect(bx, by, 2.2, 16, fill=c, rx=1.0)
        g.text(bx + 5, by + 6.5, t1, size=3.4, weight="bold", fill=c)
        for k, ln in enumerate(wrap(t2, 34)):
            g.text(bx + 5, by + 11.3 + 3.4 * k, ln, size=2.5, fill="#333")
    for pts, c in (([(66, 40), (70, 40), (70, 28), (136, 28), (136, 37), (140, 37)], "#d62728"),
                   ([(136, 28), (136, 59), (140, 59)], "#d62728"),
                   ([(66, 66), (70, 66), (70, 54), (74, 54)], "#555"),
                   ([(132, 52), (138, 52), (138, 41), (140, 41)], "#16324f"), ([(138, 52), (138, 63), (140, 63)], "#16324f"),
                   ([(198, 46), (198, 52)], "#b3262d"), ([(198, 68), (198, 74)], "#b3262d"),
                   ([(140, 82), (134, 82), (134, 58), (132, 58)], "#9c7420"),
                   ([(103, 74), (103, 62)], "#8e44ad"), ([(103, 96), (103, 90)], "#1557a0")):
        g.poly(pts, stroke=c, sw=0.5, dash="1.2 1.0")
    g.text(8, 168, "Código de colores de los cables", size=3.6, weight="bold", fill="#16324f")
    legend = [(COL["v12"], "12 V y motor M1"), ("#f4f4f4", "motor M2 (blanco)"), (COL["gnd"], "GND (masa común)"),
              (COL["v33"], "+3,3 V (lógica)"), (COL["pwm"], "PWM (velocidad)"), (COL["in1"], "IN1 (sentido)"),
              (COL["in2"], "IN2 (sentido)"), (MOTOR_CONN[2][1], "encoder C1"), (MOTOR_CONN[3][1], "encoder C2"),
              (MOTOR_CONN[4][1], "encoder 3V3 (azul)"), (COL["lim"], "final de carrera S"), (COL["srv_s"], "servo: señal"),
              (COL["jump"], "puente en el driver"), (COL["v5"], "+5 V del USB (servo)")]
    for k, (c, t) in enumerate(legend):
        lx, ly = 8 + (k % 5) * 39, 174 + (k // 5) * 7.0
        g.line(lx, ly, lx + 9, ly, stroke="#888" if c == "#f4f4f4" else "#fff", sw=1.6)
        g.line(lx, ly, lx + 9, ly, stroke=c, sw=1.0)
        g.text(lx + 11, ly + 1.0, t, size=2.6)
    g.text(8, 120, "Cómo usar esta guía", size=4.0, weight="bold", fill="#16324f")
    tips = ["Cada página es un paso. Haz los pasos en orden y marca cada cable en la tabla de la página 13 cuando lo pongas.",
            "En los dibujos, los cables del paso actual van en color y los de pasos anteriores en gris.",
            "Los números junto a cada pin del ESP32 son los del GPIO, que es lo que usa el firmware (config.h). La placa está "
            "dibujada vista desde arriba, con la antena arriba y el USB abajo.",
            "Las etiquetas redondas +3V3 y GND significan: «lleva este cable a la regleta +3V3 o a la regleta GND de la protoboard».",
            "Monta siempre sin alimentación: fuente de 12 V apagada y USB desconectado."]
    yy = 126
    for t in tips:
        for k, ln in enumerate(wrap(t, 108)):
            g.text(12 if k else 8, yy, ("• " if k == 0 else "") + ln, size=2.9, fill="#222")
            yy += 4.1
        yy += 1.2
    note(g, 205, 24, 84, "Antes de empezar: seguridad", [
        "Los 12 V van directos de la fuente a VM de los drivers. Nunca metas 12 V en la protoboard ni en un pin del ESP32.",
        "Encoders y finales de carrera van a 3,3 V. A 5 V pueden dañar el ESP32.",
        "Los drivers no tienen corte por software (STBY puenteado). La parada real es apagar la fuente: tenla a mano.",
        "Masa común: la GND de la fuente, la de los drivers y la del ESP32 tienen que estar unidas.",
    ], col="#b71c1c", bg="#fdecea")
    note(g, 205, 92, 84, "Material", [
        "ESP32-DevKitC (38 pines) y cable micro-USB de datos.",
        "2 módulos TB6612FNG, 3 motores JGB37-520 con encoder y su cable de 6 hilos.",
        "6 módulos de final de carrera (S/GND/VCC) y 1 servo SG90.",
        "Fuente de 12 V (≥ 3 A), protoboard, cables dupont macho-hembra y hembra-hembra.",
        "Polímetro, bridas y etiquetas para marcar cada cable.",
    ], col="#16324f", bg="#eef4fa")
    note(g, 205, 156, 84, "Si algo no cuadra", [
        "Fuente de verdad: firmware/include/config.h y docs/PINOUT.md. Esta guía se genera a partir de ellos "
        "(pc/cad_tools/electronica/pinout_docs.py).",
        "Especificación técnica: Pinout_completo_robot.pdf (ESP-ELE-001).",
    ], col="#2e7d32", bg="#edf7ee")
    pages.append(g.svg())

    # ---------------- 2. Conoce el ESP32 ----------------
    g = S()
    frame_guide(g, 2, total, "1 · Conoce la placa ESP32-DevKitC (38 pines)", "vista superior · antena arriba · USB abajo")
    funcs = {}
    for w in W:
        for side in ("desde", "hasta"):
            m = re.search(r"GPIO(\d+) \((J\d)-(\d+)\)", w[side])
            if m:
                other = w["hasta" if side == "desde" else "desde"]
                funcs[f"{m.group(2)}-{m.group(3)}"] = other.replace("Regleta ", "")
    funcs["J2-1"] = "regleta +3V3 (alimenta la lógica)"
    funcs["J2-14"] = "regleta GND"
    funcs["J2-19"] = "servo · rojo (+5 V del USB)"
    used = {k: "#ffd54a" for k in funcs}
    s2 = 2.45
    ex, ey = 116.0, 24.0

    def ext(gg, pins):
        for hdr, rows in (("J2", ESP_J2), ("J3", ESP_J3)):
            for i, (silk, gp, kind) in enumerate(rows):
                key = f"{hdr}-{i + 1}"
                px, py = pins[key]
                left = hdr == "J2"
                f = funcs.get(key)
                if f is None:
                    f = {"flash": "flash interna: NO usar", "uart": "USB-serie: NO usar", "en": "reset: NO usar",
                         "strap": "arranque: libre", "gnd": "GND (libre)", "pwr5": "", "in": "libre (solo entrada)",
                         "io": "libre", "pwr": ""}[kind]
                    if silk == "12":
                        f = "arranque: NO usar (no arranca en alto)"
                    if silk == "0":
                        f = "botón BOOT: NO usar"
                    colf = "#9e9e9e" if "libre" in f else "#c62828"
                else:
                    colf = "#1b1b1b"
                xx = px - 4.0 if left else px + 4.0
                num = f"{hdr}-{i + 1:<2}"
                gn = f"GPIO{gp}" if gp is not None else silk
                gg.line(px - (1.0 if left else -1.0), py, xx, py, stroke="#999", sw=0.2)
                gg.text(xx - (0.6 if left else -0.6), py + 0.95, gn, size=2.55, anchor="end" if left else "start", weight="bold",
                        fam="mono", fill="#16324f" if key in funcs else "#555")
                gg.text(xx - (15.0 if left else -15.0), py + 0.95, f[:44], size=2.3, anchor="end" if left else "start", fill=colf)
                gg.text(px + (-2.6 if left else 2.6) * 0 + (2.3 * s2 if left else -2.3 * s2) * 0, py, "", size=1)
    draw_esp32(g, ex, ey, s2, used=used, ext=ext)
    g.text(ex - 70, 22.5, "Fila izquierda = J2 (pin 1 arriba)", size=2.7, weight="bold", fill="#16324f")
    g.text(ex + 28 * s2 + 70, 22.5, "Fila derecha = J3 (pin 1 arriba)", size=2.7, weight="bold", fill="#16324f", anchor="end")
    lg = 168
    for k, (c, t) in enumerate((("#ffd54a", "pin usado en el robot"), ("#e57373", "no tocar (flash, USB, reset o arranque)"),
                                ("#f2f2f2", "libre"))):
        g.rect(8 + k * 62, 194, 4, 3, fill="#1f2024")
        g.text(8 + k * 62 + 1.0, 196.4, "Aa", size=2.0, fill=c, fam="mono", weight="bold")
        g.text(14 + k * 62, 196.6, t, size=2.6)
    pages.append(g.svg())

    # ---------------- 3. Orientación + otras placas ----------------
    g = S()
    frame_guide(g, 3, total, "2 · Orientación de las placas y conectores", "cómo identificar cada pin antes de cablear")
    # ESP32 pequeña con flechas de orientación
    s3 = 1.25
    ox, oy = 18, 30
    draw_esp32(g, ox, oy, s3, used={})
    W3, H3 = 28 * s3, 55 * s3
    g.path(f"M{ox + W3 / 2:.2f} {oy - 6:.2f} L{ox + W3 / 2:.2f} {oy - 1:.2f}", stroke="#16324f", sw=0.6)
    g.text(ox + W3 / 2, oy - 7.5, "ANTENA (arriba)", size=2.6, anchor="middle", weight="bold", fill="#16324f")
    g.text(ox + W3 / 2, oy + H3 + 6.0, "USB (abajo, hacia ti)", size=2.6, anchor="middle", weight="bold", fill="#16324f")
    g.text(ox - 2, oy + 6, "J2-1 = 3V3", size=2.4, anchor="end", fill="#16324f", weight="bold")
    g.text(ox + W3 + 2, oy + 6, "J3-1 = GND", size=2.4, fill="#16324f", weight="bold")
    g.text(ox - 2, oy + H3 - 6, "J2-19 = 5V", size=2.4, anchor="end", fill="#16324f", weight="bold")
    g.text(ox + W3 + 2, oy + H3 - 6, "J3-19 = CLK", size=2.4, fill="#16324f", weight="bold")
    note(g, 8, 112, 60, "Cómo saber que está bien orientada", [
        "Mira la placa por la cara de los componentes: antena (zigzag dorado) arriba y USB abajo.",
        "El botón EN queda abajo a la izquierda y BOOT abajo a la derecha.",
        "Así, la fila izquierda empieza por 3V3 y la derecha por GND. En algunos clones la serigrafía de los pines está "
        "por debajo: guíate por la antena y el USB.",
    ], col="#16324f", bg="#eef4fa")
    # TB6612
    t1 = draw_tb6612(g, 86, 30, 2.1, title="TB6612FNG (posición normal: driver 1)")
    t2 = draw_tb6612(g, 86, 108, 2.1, rot180=True, title="TB6612FNG girado 180° (así va el driver 2)")
    g.text(86 + 21.3 + 4, 26.5, "potencia ←  → señales", size=2.4, anchor="middle", fill="#555")
    note(g, 140, 30, 52, "Driver TB6612FNG", [
        "Lado VM: 12 V de la fuente y salidas a los motores (AO1/AO2 = canal A, BO1/BO2 = canal B).",
        "Lado PWMA: señales del ESP32 a 3,3 V.",
        "STBY tiene que estar a VCC; si no, el driver no hace nada.",
        "El driver 2 está girado 180°: su columna de señales queda frente al ESP32.",
    ], col="#b3262d", bg="#fdecea")
    # motor + final + servo
    draw_motor(g, 200, 32, 0.55, "Motor JGB37-520 + encoder", 268, 31, 3.6)
    g.text(268, 26.0, "conector", size=2.3, fill="#555", anchor="middle")
    for k, t in enumerate(("M1 rojo · motor (+)", "GND negro · encoder", "C1 amarillo · canal A", "C2 verde · canal B",
                           "3V3 azul · encoder (3,3 V)", "M2 blanco · motor (−)")):
        g.text(273, 32 + k * 3.6, t, size=2.15, fill="#333")
    draw_endstop(g, 218, 78, 0.85, "Final de carrera (S / GND / VCC)", "")
    g.text(206, 99, "Medido: en reposo S = 1 (ALTO); pulsado S = 0 (BAJO)", size=2.4, fill="#6a1b9a", weight="bold")
    g.text(206, 102.8, "→ el firmware usa LIMIT_ACTIVE_LOW = 1.", size=2.4, fill="#6a1b9a")
    g.text(206, 106.6, "Comprueba el orden S/GND/VCC serigrafiado en tu módulo.", size=2.4, fill="#333")
    draw_servo(g, 214, 122, 0.9, conn=(262, 139))
    g.text(206, 158, "Servo SG90: marrón = GND · rojo = +5 V · naranja = señal.", size=2.4, fill="#333")
    draw_psu(g, 206, 166)
    g.text(248, 172, "Fuente 12 V: + rojo, − negro.", size=2.4, fill="#333")
    g.text(248, 176, "Solo a VM/GND de los drivers.", size=2.4, fill="#333")
    pages.append(g.svg())

    # ---------------- Escena común de los pasos ----------------
    def scene(step):
        """Dibuja la escena del paso `step` (3: señales, 4: potencia y motores, 5: encoders, 6: finales, 7: servo)."""
        g = S()
        return g

    esp_used = {}

    # ---------------- 4. Paso 1: ESP32 y regletas ----------------
    g = S()
    frame_guide(g, 4, total, "Paso 1 · ESP32 y regletas de 3,3 V y GND", "la lógica se alimenta del ESP32 (USB)")
    pe = draw_esp32(g, *ESP_XY, SE, used={"J2-1": COL["v33"], "J2-14": COL["gnd"]})
    rails(g, 10, 196, 176, 186)
    wire(g, [pe["J2-1"], (96, pe["J2-1"][1]), (96, 176)], COL["v33"])
    wire(g, [pe["GND_J2_14"], (99, pe["GND_J2_14"][1]), (99, 186)], COL["gnd"])
    g.text(125.7, 124, "cable USB al ordenador", size=2.6, anchor="middle", fill="#555")
    g.line(125.7, 118, 125.7, 121, stroke="#555", sw=0.5)
    panel(g, 205, 22, 84, "Qué hacer", [
        "Coloca el ESP32 con la antena arriba y el USB hacia ti (página 3).",
        "Cable naranja: pin 3V3 (fila izquierda, el primero) → regleta +3V3 de la protoboard.",
        "Cable negro: pin GND (fila izquierda, el 14) → regleta GND.",
        "No conectes nada más a 3V3 directamente: todo lo de 3,3 V cuelga de la regleta.",
        "Comprueba con el polímetro (sin alimentar) que entre +3V3 y GND no hay cortocircuito (más de 1 kΩ).",
    ])
    note(g, 205, 120, 84, "Por qué", [
        "El ESP32 se alimenta por USB y su regulador da 3,3 V. Esa tensión alimenta drivers (lógica), encoders y finales.",
        "La regleta GND será la masa común de todo el robot.",
    ], col="#16324f", bg="#eef4fa")
    pages.append(g.svg())

    # ---------------- 5. Paso 2: drivers (lógica y puentes) ----------------
    g = S()
    frame_guide(g, 5, total, "Paso 2 · Drivers: alimentación lógica, STBY y puentes", "sin cables al ESP32 todavía")
    s5 = 2.6
    p1 = draw_tb6612(g, 22, 34, s5, title="Driver 1 (J1 + J2)",
                     used={"VCC": COL["v33"], "GND_S": COL["gnd"], "STBY": COL["jump"]})
    p2 = draw_tb6612(g, 120, 34, s5, rot180=True, title="Driver 2 (J3) · girado 180°",
                     used={"VCC": COL["v33"], "GND_S": COL["gnd"], "STBY": COL["jump"], "AIN1": COL["jump"], "BIN1": COL["jump"],
                           "AIN2": COL["jump"], "BIN2": COL["jump"], "PWMA": COL["jump"], "PWMB": COL["jump"], "AO1": COL["jump"],
                           "BO1": COL["jump"], "AO2": COL["jump"], "BO2": COL["jump"]})
    rails(g, 10, 196, 176, 186)
    jumper(g, p1["STBY"], p1["VCC"], bulge=-14)
    jumper(g, p2["STBY"], p2["VCC"], bulge=14)
    # puentes del driver 2 por fuera de la placa: los de la columna de señales (izquierda) hacia la izquierda y los de
    # salida (derecha) hacia la derecha
    for a, b, bl in (("AIN1", "BIN1", -7.0), ("AIN2", "BIN2", -11.0), ("PWMA", "PWMB", -15.0), ("AO1", "BO1", 7.0), ("AO2", "BO2", 4.5)):
        jumper(g, p2[a], p2[b], bulge=bl)
    wire(g, [p1["VCC"], (14, p1["VCC"][1]), (14, 176)], COL["v33"])
    wire(g, [p1["GND_S"], (p1["GND_S"][0] + 8, p1["GND_S"][1]), (p1["GND_S"][0] + 8, 186)], COL["gnd"])
    wire(g, [p2["VCC"], (p2["VCC"][0] + 12, p2["VCC"][1]), (p2["VCC"][0] + 12, 176)], COL["v33"])
    wire(g, [p2["GND_S"], (p2["GND_S"][0] - 16, p2["GND_S"][1]), (p2["GND_S"][0] - 16, 186)], COL["gnd"])
    panel(g, 205, 22, 84, "Qué hacer", [
        "En cada driver: VCC → regleta +3V3 y GND (el del lado de señales) → regleta GND.",
        "Puente amarillo en cada driver: STBY → VCC (si STBY queda al aire, el driver no da salida).",
        "Solo en el driver 2, 5 puentes: AIN1–BIN1, AIN2–BIN2, PWMA–PWMB, AO1–BO1 y AO2–BO2. Así sus dos canales "
        "trabajan juntos (2,4 A).",
        "En el driver 1 NO hay puentes: el canal A es de J1 y el B de J2.",
    ])
    note(g, 205, 112, 84, "Ojo", [
        "Los dos GND del módulo están unidos por dentro: el del lado de potencia lleva el retorno de la fuente de 12 V (paso 4).",
        "Driver 1, canal B (J2) trabaja solo: 1,2 A continuos. Vigila que no se caliente.",
    ])
    pages.append(g.svg())

    # ---------------- 6. Paso 3: señales ----------------
    g = S()
    frame_guide(g, 6, total, "Paso 3 · Señales de control ESP32 → drivers", "9 cables a 3,3 V")
    sig = []
    for ax in d.axes:
        pwm, in1, in2, _, _ = tb_pins("A" if ax.ch == "AB" else ax.ch)
        sig += [(ax, ax.pwm, pwm, COL["pwm"]), (ax, ax.in1, in1, COL["in1"]), (ax, ax.in2, in2, COL["in2"])]
    used_e = {f"{esp_pin_of(gp)[0]}-{esp_pin_of(gp)[1]}": c for _, gp, _, c in sig}
    pe = draw_esp32(g, *ESP_XY, SE, used=used_e)
    u1 = {tp: c for ax, _, tp, c in sig if ax.driver == "D1"}
    u2 = {tp: c for ax, _, tp, c in sig if ax.driver == "D2"}
    p1 = draw_tb6612(g, *D1_XY, SE, title="Driver 1", used=u1)
    p2 = draw_tb6612(g, *D2_XY, SE, rot180=True, title="Driver 2", used=u2)
    jumper(g, p1["STBY"], p1["VCC"], bulge=-9, dim=True)
    jumper(g, p2["STBY"], p2["VCC"], bulge=-9, dim=True)
    lanes1 = iter([101.5, 99.5, 97.5, 95.5, 93.5, 91.5])
    for ax, gp, tp, c in sig:
        a = pe[f"GPIO{gp}"]
        b = (p1 if ax.driver == "D1" else p2)[tp]
        if abs(a[1] - b[1]) < 0.05:
            wire(g, [a, b], c)
        else:
            lx = next(lanes1)
            wire(g, [a, (lx, a[1]), (lx, b[1]), b], c)
    for ax in d.axes:
        pass
    tbl_y = 130
    g.text(10, tbl_y, "Cable", size=2.6, weight="bold")
    g.text(30, tbl_y, "ESP32", size=2.6, weight="bold")
    g.text(70, tbl_y, "Driver", size=2.6, weight="bold")
    g.text(110, tbl_y, "Para", size=2.6, weight="bold")
    for k, (ax, gp, tp, c) in enumerate(sig):
        yy = tbl_y + 5 + k * 4.4
        g.rect(10, yy - 2.6, 14, 3.2, fill=c, rx=0.8)
        hdr, n, silk = esp_pin_of(gp)
        g.text(30, yy, f"GPIO{gp} ({hdr}-{n})", size=2.6, fam="mono")
        g.text(70, yy, f"{'Driver 1' if ax.driver == 'D1' else 'Driver 2'} · {tp}", size=2.6, fam="mono")
        g.text(110, yy, f"{ax.name} ({ax.title}) · {'velocidad (PWM)' if tp.startswith('PWM') else 'sentido'}", size=2.6)
    panel(g, 205, 22, 84, "Qué hacer", [
        "Pon los 9 cables de la tabla. Gracias a la colocación, las señales de J3 y las tres primeras de J1 van en línea recta.",
        "Violeta = PWM (velocidad); azul = IN1 y turquesa = IN2 (sentido).",
        "En el driver 2 conecta AIN1, AIN2 y PWMA: los puentes del paso 2 los llevan también a BIN1, BIN2 y PWMB.",
        "Revisa dos veces 32/33/25 frente a 26/27/14: son vecinos en la fila izquierda.",
    ])
    note(g, 205, 116, 84, "Pines de arranque", [
        "GPIO5 (IN1 de J3) es pin de arranque: si la subida del firmware falla, reintenta o mantén BOOT pulsado durante "
        "«Connecting…».",
        "No uses GPIO12 ni GPIO0: impiden arrancar.",
    ])
    pages.append(g.svg())

    # ---------------- Disposición con motores (pasos 4 y 5) ----------------
    M1_CONN = (46.0, 40.4)
    M2_CONN = (46.0, 89.6)
    M3_CONN = (176.0, 100.0)

    def motors(g, used=None, dim=False):
        used = used or {}
        m1 = draw_motor(g, 4, M1_CONN[1] - 3, 0.5, f"Motor J1 ({a1.title})", *M1_CONN, PITCH, dim=dim, used=used.get("J1"))
        m2 = draw_motor(g, 4, M2_CONN[1] - 3, 0.5, f"Motor J2 ({a2.title})", *M2_CONN, PITCH, dim=dim, used=used.get("J2"))
        m3 = draw_motor(g, 136, M3_CONN[1] + 23.5, 0.5, f"Motor J3 ({a3.title})", *M3_CONN, PITCH, dim=dim, used=used.get("J3"), title_left=True)
        return {"J1": m1, "J2": m2, "J3": m3}

    # ---------------- 7. Paso 4: 12 V y motores ----------------
    g = S()
    frame_guide(g, 7, total, "Paso 4 · Potencia: fuente de 12 V y salidas a los motores", "fuente APAGADA mientras cableas")
    pe = draw_esp32(g, *ESP_XY, SE, dim=True)
    out_used = {}
    for ax in d.axes:
        _, _, _, o1, o2 = tb_pins("A" if ax.ch == "AB" else ax.ch)
        out_used.setdefault(ax.driver, {}).update({o1: COL["v12"], o2: "#9e9e9e"})
    p1 = draw_tb6612(g, *D1_XY, SE, title="Driver 1", used={**out_used.get("D1", {}), "VM": COL["v12"], "GND_P": COL["gnd"]})
    p2 = draw_tb6612(g, *D2_XY, SE, rot180=True, title="Driver 2", used={**out_used.get("D2", {}), "VM": COL["v12"], "GND_P": COL["gnd"]})
    ms = motors(g, used={a.name: {"M1": COL["v12"], "M2": "#9e9e9e"} for a in d.axes})
    ps = draw_psu(g, 50, 17.5)
    psu_wires(g, ps, p1, p2, 0.9)
    for ax in d.axes:
        _, _, _, o1, o2 = tb_pins("A" if ax.ch == "AB" else ax.ch)
        pp = p1 if ax.driver == "D1" else p2
        m = ms[ax.name]
        if ax.name == "J1":
            wire(g, [m["M1"], (50, m["M1"][1]), (50, pp[o1][1]), pp[o1]], COL["v12"])
            wire(g, [m["M2"], (52.5, m["M2"][1]), (52.5, pp[o2][1]), pp[o2]], "#f4f4f4")
        elif ax.name == "J2":
            wire(g, [m["M1"], (52.5, m["M1"][1]), (52.5, pp[o1][1]), pp[o1]], COL["v12"])
            wire(g, [m["M2"], (50, m["M2"][1]), (50, pp[o2][1]), pp[o2]], "#f4f4f4")
        else:
            wire(g, [pp[o1], (194.5, pp[o1][1]), (194.5, m["M1"][1]), m["M1"]], COL["v12"])
            wire(g, [pp[o2], (196.5, pp[o2][1]), (196.5, m["M2"][1]), m["M2"]], "#f4f4f4")
    panel(g, 205, 22, 84, "Qué hacer", [
        "Fuente + (rojo, grueso) → VM del driver 1 y VM del driver 2.",
        "Fuente − (negro, grueso) → GND del lado de potencia de cada driver.",
        f"J1: M1 → Driver 1 AO1 · M2 → AO2.  J2: M1 → Driver 1 BO1 · M2 → BO2.",
        f"J3: M1 → Driver 2 AO1 · M2 → AO2 (BO1/BO2 ya están puenteados).",
        "Usa cable de al menos 0,5 mm² para los 12 V y los motores.",
    ])
    note(g, 205, 118, 84, "Comprobación", [
        "Con la fuente apagada, mide resistencia entre M1 y M2 de cada motor: unos 6 Ω.",
        "Entre +12 V y GND no puede haber cortocircuito.",
        "Si un motor gira al revés no hace falta cambiar cables: se corrige con motdir (prueba t04).",
    ], col="#2e7d32", bg="#edf7ee")
    pages.append(g.svg())

    # ---------------- 8. Paso 5: encoders ----------------
    g = S()
    frame_guide(g, 8, total, "Paso 5 · Encoders de los motores → ESP32", "a 3,3 V (nunca a 5 V)")
    enc = {}
    for ax in d.axes:
        enc[f"{esp_pin_of(ax.enc_a)[0]}-{esp_pin_of(ax.enc_a)[1]}"] = MOTOR_CONN[2][1]
        enc[f"{esp_pin_of(ax.enc_b)[0]}-{esp_pin_of(ax.enc_b)[1]}"] = MOTOR_CONN[3][1]
    pe = draw_esp32(g, *ESP_XY, SE, used=enc)
    draw_tb6612(g, *D1_XY, SE, title="Driver 1", dim=True)
    draw_tb6612(g, *D2_XY, SE, rot180=True, title="Driver 2", dim=True)
    ms = motors(g, used={a.name: {"C1": MOTOR_CONN[2][1], "C2": MOTOR_CONN[3][1], "3V3": MOTOR_CONN[4][1], "GND": "#222"} for a in d.axes})
    cy, cg = MOTOR_CONN[2][1], MOTOR_CONN[3][1]
    m = ms["J1"]
    wire(g, [m["C1"], (96, m["C1"][1]), (96, pe[f"GPIO{a1.enc_a}"][1]), pe[f"GPIO{a1.enc_a}"]], cy)
    wire(g, [m["C2"], (100, m["C2"][1]), (100, pe[f"GPIO{a1.enc_b}"][1]), pe[f"GPIO{a1.enc_b}"]], cg)
    m = ms["J2"]
    wire(g, [m["C1"], (62, m["C1"][1]), (62, 121), (153, 121), (153, pe[f"GPIO{a2.enc_a}"][1]), pe[f"GPIO{a2.enc_a}"]], cy)
    wire(g, [m["C2"], (64.5, m["C2"][1]), (64.5, 118), (150.5, 118), (150.5, pe[f"GPIO{a2.enc_b}"][1]), pe[f"GPIO{a2.enc_b}"]], cg)
    m = ms["J3"]
    wire(g, [m["C1"], (202.5, m["C1"][1]), (202.5, 147.5), (102, 147.5), (102, pe[f"GPIO{a3.enc_a}"][1]), pe[f"GPIO{a3.enc_a}"]], cy)
    wire(g, [m["C2"], (200, m["C2"][1]), (200, 145), (103.6, 145), (103.6, pe[f"GPIO{a3.enc_b}"][1]), pe[f"GPIO{a3.enc_b}"]], cg)
    for nm, mm in ms.items():
        for pin, txt, col in (("3V3", "+3V3", MOTOR_CONN[4][1]), ("GND", "GND", "#222222")):
            x0, y0 = mm[pin]
            if nm == "J3":
                tag(g, x0 + 2.5, y0, txt, col)
                g.line(x0, y0, x0 + 2.5, y0, stroke=col, sw=0.6)
            else:
                g.line(x0, y0, x0 + 2.0, y0, stroke=col, sw=0.6)
                tag(g, x0 + 2.0, y0, txt, col)
    rows = [(f"Motor {ax.name}", f"C1 → GPIO{ax.enc_a} ({'/'.join(map(str, esp_pin_of(ax.enc_a)[:2]))})",
             f"C2 → GPIO{ax.enc_b} ({'/'.join(map(str, esp_pin_of(ax.enc_b)[:2]))})") for ax in d.axes]
    for k, (a, b, c) in enumerate(rows):
        yy = 156 + k * 5
        g.text(10, yy, a, size=2.8, weight="bold")
        g.text(34, yy, b.replace("/", "-"), size=2.8, fam="mono", fill="#7a5c00")
        g.text(84, yy, c.replace("/", "-"), size=2.8, fam="mono", fill="#1b5e20")
    panel(g, 205, 22, 84, "Qué hacer", [
        "En cada motor: 3V3 (azul) → regleta +3V3 y GND (negro) → regleta GND.",
        "C1 (amarillo) y C2 (verde) → los GPIO de la tabla.",
        "J1 usa VP (36) y VN (39): VP está pegado a EN. Si C1 cae en EN, la placa se reinicia con cada pulso del encoder.",
        "No cruces los encoders de J2 y J3: el 08/11/2026 estaban intercambiados y los motores parecían no moverse (cuentas = 0).",
    ])
    note(g, 205, 126, 84, "Prueba", [
        "Con USB: sube t02_encoders, gira cada motor a mano y comprueba que cuenta SOLO su columna (j1, j2 o j3).",
    ], col="#2e7d32", bg="#edf7ee")
    pages.append(g.svg())

    # ---------------- 9. Paso 6: finales ----------------
    g = S()
    frame_guide(g, 9, total, "Paso 6 · Finales de carrera → ESP32", "6 módulos a 3,3 V · pulsado = 0 (BAJO)")
    lims = []
    for ax in d.axes:
        lims += [(ax, ax.lim_names[0], ax.lim_min, "home"), (ax, ax.lim_names[1], ax.lim_max, "")]
    used_l = {f"{esp_pin_of(p)[0]}-{esp_pin_of(p)[1]}": COL["lim"] for _, _, p, _ in lims}
    pe = draw_esp32(g, *ESP_XY, SE, used=used_l)
    right = [(ax, nm, p, h) for ax, nm, p, h in lims if esp_pin_of(p)[0] == "J3"]
    left = [(ax, nm, p, h) for ax, nm, p, h in lims if esp_pin_of(p)[0] == "J2"]
    right.sort(key=lambda t: pe[f"GPIO{t[2]}"][1])
    sx = 0.62
    lane = 148.5
    for k, (ax, nm, p, h) in enumerate(right):
        y0 = 24 + k * 27.0
        ep = draw_endstop(g, 178, y0, sx, nm + (" (home)" if h else ""), f"S → GPIO{p}",
                          dim=False, used={"S": COL["lim"], "GND": "#222", "VCC": COL["v33"]})
        tp = pe[f"GPIO{p}"]
        lx = lane + k * 1.9
        wire(g, [ep["S"], (lx, ep["S"][1]), (lx, tp[1]), tp], COL["lim"], dim=False)
        for pin, txt, col in (("GND", "GND", "#222222"), ("VCC", "+3V3", COL["v33"])):
            x0, y0b = ep[pin]
            g.line(x0, y0b, x0 - 1.5, y0b, stroke=col, sw=0.6)
            tag(g, x0 - 1.5, y0b + (0 if pin == "GND" else 0), txt, col, left=True, dim=False)
    for k, (ax, nm, p, h) in enumerate(left):
        ep = draw_endstop(g, 40, 128 + k * 26, sx, nm + (" (home)" if h else ""), f"S → GPIO{p}", header_right=True,
                          dim=False, used={"S": COL["lim"], "GND": "#222", "VCC": COL["v33"]})
        tp = pe[f"GPIO{p}"]
        wire(g, [ep["S"], (99.5, ep["S"][1]), (99.5, tp[1]), tp], COL["lim"], dim=False)
        for pin, txt, col in (("GND", "GND", "#222222"), ("VCC", "+3V3", COL["v33"])):
            x0, y0b = ep[pin]
            g.line(x0, y0b, x0 + 1.5, y0b, stroke=col, sw=0.6)
            tag(g, x0 + 1.5, y0b, txt, col, dim=False)
    panel(g, 205, 22, 84, "Qué hacer", [
        "Cada módulo: S → su GPIO, VCC → regleta +3V3 y GND → regleta GND.",
        "Inicio/abajo es el final de home (MIN); fin/arriba es el MAX.",
        "Comprueba el orden S/GND/VCC serigrafiado en tu módulo antes de enchufar.",
        "Los de J3 se cablearon y comprobaron el 01/12/2026. Ojo: el límite antihorario (J3 fin) entra por GPIO18 y el horario (J3 inicio) por GPIO13.",
    ])
    note(g, 205, 104, 84, "Polaridad medida (08/11/2026)", [
        "En reposo S = 1 (ALTO) y pulsado S = 0 (BAJO): LIMIT_ACTIVE_LOW = 1 en config.h.",
        "Ojo: con esta polaridad un cable S suelto se lee como «no pulsado». Al arrancar, el firmware avisa de los pines sueltos.",
    ])
    note(g, 205, 150, 84, "Prueba", [
        "Sube t03b_identificar: acciona cada final a mano y comprueba que salta su GPIO. Luego t03_limits con los 6.",
    ], col="#2e7d32", bg="#edf7ee")
    pages.append(g.svg())

    # ---------------- 10. Paso 7: servo ----------------
    g = S()
    frame_guide(g, 10, total, "Paso 7 · Servo de la pinza → ESP32", "provisional: 5 V del USB, sin carga")
    pe = draw_esp32(g, *ESP_XY, SE, used={f"{esp_pin_of(d.grip_pin)[0]}-{esp_pin_of(d.grip_pin)[1]}": COL["srv_s"],
                                         "J2-19": COL["srv_v"]})
    sp = draw_servo(g, 140, 134, 1.2, conn=(186, 160), used={"señal": COL["srv_s"], "+5V": COL["srv_v"], "GND": COL["srv_g"]})
    gp = pe[f"GPIO{d.grip_pin}"]
    wire(g, [sp["señal"], (196, sp["señal"][1]), (196, gp[1]), gp], COL["srv_s"])
    wire(g, [sp["+5V"], (198.5, sp["+5V"][1]), (198.5, 126), (98, 126), (98, pe["5V"][1]), pe["5V"]], COL["srv_v"])
    g.line(sp["GND"][0], sp["GND"][1], sp["GND"][0] + 3, sp["GND"][1], stroke=COL["srv_g"], sw=0.6)
    tag(g, sp["GND"][0] + 3, sp["GND"][1], "GND", "#222222")
    panel(g, 205, 22, 84, "Qué hacer", [
        f"Naranja (señal) → GPIO{d.grip_pin} ({'-'.join(map(str, esp_pin_of(d.grip_pin)[:2]))}).",
        "Rojo (+) → pin 5V del ESP32 (J2-19, el último de la fila izquierda).",
        "Marrón (−) → regleta GND.",
    ])
    note(g, 205, 70, 84, "Importante", [
        "El SG90 puede pedir hasta unos 0,7 A al bloquearse: el USB no da tanto. Para pruebas sin carga vale; en la versión "
        "final usa una fuente de 5 V aparte, con su GND unido a la regleta GND.",
        "GPIO2 es pin de arranque y además lleva el LED azul de algunas placas: es normal que parpadee.",
    ])
    note(g, 205, 128, 84, "Prueba", ["t05_gripper: barrido suave y búsqueda de los topes."], col="#2e7d32", bg="#edf7ee")
    pages.append(g.svg())

    # ---------------- 11. Conjunto ----------------
    g = S()
    frame_guide(g, 11, total, "Vista de conjunto", "todos los cables (los de las regletas se indican con etiquetas)")
    allu = {}
    pe = draw_esp32(g, *ESP_XY, SE, used={**used_e, **enc, **used_l, "J2-1": COL["v33"], "J2-14": COL["gnd"], "J2-19": COL["srv_v"],
                                         f"{esp_pin_of(d.grip_pin)[0]}-{esp_pin_of(d.grip_pin)[1]}": COL["srv_s"]})
    p1 = draw_tb6612(g, *D1_XY, SE, title="Driver 1")
    p2 = draw_tb6612(g, *D2_XY, SE, rot180=True, title="Driver 2")
    ms = motors(g)
    ps = draw_psu(g, 50, 17.5)
    jumper(g, p1["STBY"], p1["VCC"], bulge=-9)
    jumper(g, p2["STBY"], p2["VCC"], bulge=-9)
    for a, b, bl in (("AIN1", "BIN1", 4.0), ("AIN2", "BIN2", 5.5), ("PWMA", "PWMB", 7.0), ("AO1", "BO1", -4.0), ("AO2", "BO2", -5.5)):
        jumper(g, p2[a], p2[b], bulge=bl, dim=True)          # puentes del paso 2 (atenuados en esta vista)
    psu_wires(g, ps, p1, p2, 0.8)
    lanes1 = iter([101.5, 99.5, 97.5, 95.5, 93.5, 91.5])
    for ax, gp, tp, c in sig:
        a = pe[f"GPIO{gp}"]
        b = (p1 if ax.driver == "D1" else p2)[tp]
        if abs(a[1] - b[1]) < 0.05:
            wire(g, [a, b], c, sw=0.55)
        else:
            lx = next(lanes1)
            wire(g, [a, (lx, a[1]), (lx, b[1]), b], c, sw=0.55)
    for ax in d.axes:
        _, _, _, o1, o2 = tb_pins("A" if ax.ch == "AB" else ax.ch)
        pp = p1 if ax.driver == "D1" else p2
        m = ms[ax.name]
        if ax.name == "J1":
            wire(g, [m["M1"], (50, m["M1"][1]), (50, pp[o1][1]), pp[o1]], COL["v12"], sw=0.55)
            wire(g, [m["M2"], (52.5, m["M2"][1]), (52.5, pp[o2][1]), pp[o2]], "#f4f4f4", sw=0.55)
        elif ax.name == "J2":
            wire(g, [m["M1"], (52.5, m["M1"][1]), (52.5, pp[o1][1]), pp[o1]], COL["v12"], sw=0.55)
            wire(g, [m["M2"], (50, m["M2"][1]), (50, pp[o2][1]), pp[o2]], "#f4f4f4", sw=0.55)
        else:
            wire(g, [pp[o1], (194.5, pp[o1][1]), (194.5, m["M1"][1]), m["M1"]], COL["v12"], sw=0.55)
            wire(g, [pp[o2], (196.5, pp[o2][1]), (196.5, m["M2"][1]), m["M2"]], "#f4f4f4", sw=0.55)
    m = ms["J1"]
    wire(g, [m["C1"], (96, m["C1"][1]), (96, pe[f"GPIO{a1.enc_a}"][1]), pe[f"GPIO{a1.enc_a}"]], cy, sw=0.55)
    wire(g, [m["C2"], (100, m["C2"][1]), (100, pe[f"GPIO{a1.enc_b}"][1]), pe[f"GPIO{a1.enc_b}"]], cg, sw=0.55)
    m = ms["J2"]
    wire(g, [m["C1"], (62, m["C1"][1]), (62, 121), (153, 121), (153, pe[f"GPIO{a2.enc_a}"][1]), pe[f"GPIO{a2.enc_a}"]], cy, sw=0.55)
    wire(g, [m["C2"], (64.5, m["C2"][1]), (64.5, 118), (150.5, 118), (150.5, pe[f"GPIO{a2.enc_b}"][1]), pe[f"GPIO{a2.enc_b}"]], cg, sw=0.55)
    m = ms["J3"]
    wire(g, [m["C1"], (202.5, m["C1"][1]), (202.5, 147.5), (102, 147.5), (102, pe[f"GPIO{a3.enc_a}"][1]), pe[f"GPIO{a3.enc_a}"]], cy, sw=0.55)
    wire(g, [m["C2"], (200, m["C2"][1]), (200, 145), (103.6, 145), (103.6, pe[f"GPIO{a3.enc_b}"][1]), pe[f"GPIO{a3.enc_b}"]], cg, sw=0.55)
    # finales y servo como etiquetas (en esta vista no caben los módulos)
    for ax, nm, p, h in lims:
        x0, y0 = pe[f"GPIO{p}"]
        dx = 3.0 if esp_pin_of(p)[0] == "J3" else -3.0
        g.line(x0, y0, x0 + dx, y0, stroke=COL["lim"], sw=0.7)
        g.circle(x0 + dx, y0, 0.7, fill=COL["lim"])
    leg = " · ".join(f"GPIO{p} {nm}" for ax, nm, p, h in lims)
    g.text(10, 156, "Finales de carrera (cable violeta, paso 6): " + leg + ".", size=2.5, fill=COL["lim"], weight="bold")
    g.text(10, 161, f"Servo (paso 7): GPIO{d.grip_pin} señal (naranja) · 5V rojo · GND marrón. Encoders, drivers y motores: como en los pasos 3 a 5.",
           size=2.5, fill="#444")
    x0, y0 = pe[f"GPIO{d.grip_pin}"]
    g.line(x0, y0, x0 + 3.5, y0, stroke=COL["srv_s"], sw=0.55)
    g.text(x0 + 4.0, y0 + 0.8, "→ servo (naranja)", size=2.1, fill=COL["srv_s"], weight="bold")
    x0, y0 = pe["5V"]
    g.line(x0, y0, x0 - 3.0, y0, stroke=COL["srv_v"], sw=0.55)
    g.text(x0 - 3.5, y0 + 0.8, "servo (rojo) ←", size=2.1, fill=COL["srv_v"], weight="bold", anchor="end")
    rails(g, 10, 196, 176, 186)
    g.text(10, 168, "Regletas: +3V3 → VCC de drivers, encoders y finales · GND → todo lo demás (masa común).", size=2.6, fill="#444")
    panel(g, 205, 22, 84, "Repaso", [
        "12 V solo en VM y en las salidas de los drivers.",
        "Todas las señales del ESP32 son de 3,3 V.",
        "Un único punto de masa común: la regleta GND.",
        "Antes de dar 12 V: sube el firmware y comprueba con USB solo (página 12).",
    ])
    pages.append(g.svg())

    # ---------------- 12. Comprobaciones y primer encendido ----------------
    g = S()
    frame_guide(g, 12, total, "Paso 8 · Comprobaciones y primer encendido", "de menos a más energía")
    steps_txt = [
        ("Sin alimentar (polímetro)", [
            "+3V3 ↔ GND: más de 1 kΩ (sin cortocircuito).",
            "+12 V ↔ GND en los bornes de la fuente: sin cortocircuito.",
            "Continuidad de cada cable de la tabla de la página 13 (pitido).",
            "Motores: M1 ↔ M2 ≈ 6 Ω en cada uno.",
        ]),
        ("Solo USB (fuente de 12 V apagada)", [
            "Sube t00_hello: arranca sin reinicios en bucle (motivo de reset distinto de BROWNOUT).",
            "Si la subida falla, reintenta (suele salir al 2.º o 3.er intento) o mantén BOOT pulsado durante «Connecting…».",
            "t02_encoders: cada motor girado a mano cuenta en SU columna.",
            "t03b_identificar / t03_limits: cada final salta en su GPIO; pulsado = 0.",
        ]),
        ("Con 12 V (mano en el interruptor)", [
            "t01_motors: pulsos cortos, cada motor en los dos sentidos.",
            "t04_motor_encoder_dir: sentido del motor frente al encoder (motdir/encdir) y guardar.",
            "Después: calibración (t07) y homing (t06). Ver docs/GUIA_PRUEBAS.md.",
        ]),
    ]
    yy = 26
    for k, (t, items) in enumerate(steps_txt):
        x = 8 + k * 94
        g.rect(x, yy, 90, 8, fill=["#455a64", "#1565c0", "#c62828"][k], rx=1)
        g.text(x + 3, yy + 5.6, f"{k + 1}. {t}", size=3.3, fill="#fff", weight="bold")
        y2 = yy + 14
        for it in items:
            g.rect(x + 2, y2 - 3.0, 3.4, 3.4, stroke="#333", sw=0.3, fill="#fff")
            for j, ln in enumerate(wrap(it, 52)):
                g.text(x + 8, y2 + j * 4.0, ln, size=2.8)
            y2 += 4.0 * len(wrap(it, 52)) + 3.0
    note(g, 8, 120, 136, "Síntomas típicos y su causa (vistos en este robot)", [
        "La placa se reinicia con cada pulso del encoder: el C1 de J1 está en EN, que va al lado de VP (36).",
        "El motor gira pero las cuentas no cambian o se da «stall»: encoders de dos ejes intercambiados.",
        "No hay puerto COM: falta el driver CP210x de Silicon Labs.",
        "«Failed to communicate with the flash chip»: algún cable en SD0–SD3, CMD, CLK o en GPIO12.",
        "Un motor no arranca con PWM bajo (J2 con 0,25): es normal, por rozamiento. Prueba con 0,35.",
    ])
    note(g, 150, 120, 139, "Datos del robot (08/11/2026)", [
        f"Driver 1: canal A → {a1.name}, canal B → {a2.name}. Driver 2: A+B en paralelo → {a3.name}.",
        "Sentido medido (t04): J1 y J2 con motdir = encdir = −1 (guardado en la NVS).",
        "Finales: LIMIT_ACTIVE_LOW = 1. Z (J2): unas 383 000 cuentas de final a final.",
        "Placa: ESP32-DevKitC 38 pines; en este PC aparece en COM12.",
    ], col="#16324f", bg="#eef4fa")
    pages.append(g.svg())

    # ---------------- 13. Lista de comprobación ----------------
    g = S()
    frame_guide(g, 13, total, "Lista de cables para marcar", "márcalo cuando el cable esté puesto y comprobado")
    cols = [8, 151]
    per = 33
    for k, w in enumerate(W):
        c = k // per
        r = k % per
        if c > 1:
            break
        x = cols[c]
        y = 26 + r * 5.25
        if r == 0:
            g.text(x + 7, 22.5, "Id", size=2.4, weight="bold")
            g.text(x + 17, 22.5, "Desde", size=2.4, weight="bold")
            g.text(x + 78, 22.5, "Hasta", size=2.4, weight="bold")
        g.rect(x, y - 3.1, 3.6, 3.6, stroke="#333", sw=0.3, fill="#fff")
        g.text(x + 5.5, y, w["id"], size=2.35, fam="mono", fill="#555")
        g.text(x + 13.5, y, w["desde"][:40], size=2.35)
        g.text(x + 76, y, w["hasta"][:36], size=2.35)
        if r % 2 == 0:
            g.rect(x - 1, y - 3.6, 140, 5.25, fill="#16324f", op=0.05)
    if len(W) > 2 * per:
        g.text(8, 199, f"(+ {len(W) - 2 * per} cables más en la lista completa del documento técnico ESP-ELE-001)", size=2.4, fill="#666")
    pages.append(g.svg())
    return pages


# ============================================================================================
# Documento técnico
# ============================================================================================

def frame_tech(g: S, n, total, title):
    g.rect(0, 0, 297, 210, fill="#ffffff")
    g.rect(5, 5, 287, 200, stroke="#000", sw=0.5)
    # zonas
    for k in range(1, 8):
        x = 5 + k * 287 / 8
        g.line(x, 5, x, 7.5, stroke="#000", sw=0.25)
        g.line(x, 202.5, x, 205, stroke="#000", sw=0.25)
    for k in range(8):
        g.text(5 + (k + 0.5) * 287 / 8, 7.0, str(k + 1), size=1.8, anchor="middle")
    for k, ch in enumerate("ABCDEF"):
        y = 5 + (k + 0.5) * 200 / 6
        g.text(6.3, y, ch, size=1.8, anchor="middle")
    g.text(10, 15, title, size=4.6, weight="bold")
    g.line(10, 17.5, 287, 17.5, stroke="#000", sw=0.3)
    # cajetín
    x0, y0, w, h = 172, 181, 120, 24
    g.rect(x0, y0, w, h, fill="#ffffff", stroke="#000", sw=0.45)
    g.line(x0, y0 + 8, x0 + w, y0 + 8, stroke="#000", sw=0.25)
    g.line(x0, y0 + 16, x0 + w, y0 + 16, stroke="#000", sw=0.25)
    g.line(x0 + 78, y0 + 8, x0 + 78, y0 + 24, stroke="#000", sw=0.25)
    g.line(x0 + 98, y0 + 8, x0 + 98, y0 + 24, stroke="#000", sw=0.25)
    g.text(x0 + 2, y0 + 3.2, "PROYECTO", size=1.7, fill="#555")
    g.text(x0 + 2, y0 + 6.9, PROYECTO, size=2.7, weight="bold")
    g.text(x0 + 2, y0 + 11.0, "DOCUMENTO", size=1.7, fill="#555")
    g.text(x0 + 2, y0 + 14.8, f"{DOC_CODE} · Interconexión eléctrica y pinout", size=2.6, weight="bold")
    g.text(x0 + 2, y0 + 19.0, "AUTORES", size=1.7, fill="#555")
    g.text(x0 + 2, y0 + 22.6, AUTORES, size=2.0)
    g.text(x0 + 80, y0 + 11.0, "REV.", size=1.7, fill="#555")
    g.text(x0 + 88, y0 + 15.0, REV, size=3.6, weight="bold", anchor="middle")
    g.text(x0 + 80, y0 + 19.0, "FECHA", size=1.7, fill="#555")
    g.text(x0 + 80, y0 + 22.6, FECHA, size=2.2)
    g.text(x0 + 100, y0 + 11.0, "HOJA", size=1.7, fill="#555")
    g.text(x0 + 109, y0 + 15.4, f"{n} / {total}", size=3.2, weight="bold", anchor="middle")
    g.text(x0 + 100, y0 + 19.0, "FORMATO", size=1.7, fill="#555")
    g.text(x0 + 100, y0 + 22.6, "A4 apaisado", size=2.0)


def table(g: S, x, y, cols, rows, size=2.35, rowh=4.3, head_fill="#e6e6e6", zebra=True, mono_cols=()):
    """cols: [(título, ancho)], rows: [[celdas]]."""
    tw = sum(c[1] for c in cols)
    g.rect(x, y, tw, rowh + 0.6, fill=head_fill, stroke="#000", sw=0.3)
    cx = x
    for t, wdt in cols:
        g.text(cx + 1.0, y + rowh - 0.7, t, size=size, weight="bold")
        cx += wdt
    yy = y + rowh + 0.6
    for i, r in enumerate(rows):
        if zebra and i % 2:
            g.rect(x, yy, tw, rowh, fill="#f5f5f5")
        cx = x
        for j, (cell, (t, wdt)) in enumerate(zip(r, cols)):
            maxc = int(wdt / (size * 0.52))
            s_ = str(cell)
            if len(s_) > maxc:
                s_ = s_[:maxc - 1] + "…"
            g.text(cx + 1.0, yy + rowh - 1.1, s_, size=size, fam="mono" if j in mono_cols else "cond")
            cx += wdt
        g.line(x, yy + rowh, x + tw, yy + rowh, stroke="#bbb", sw=0.15)
        yy += rowh
    g.rect(x, y, tw, yy - y, stroke="#000", sw=0.3)
    cx = x
    for t, wdt in cols[:-1]:
        cx += wdt
        g.line(cx, y, cx, yy, stroke="#999", sw=0.15)
    return yy


def sym_box(g: S, x, y, w, h, ref, name, left=(), right=(), top=None, pitch=4.0, fill="#fffbe6"):
    """Símbolo esquemático: caja con pines a izquierda/derecha. left/right: [(nº, nombre, red)]. Devuelve {nombre: (x, y)}."""
    g.rect(x, y, w, h, fill=fill, stroke="#000", sw=0.4)
    g.text(x + w / 2, y - 1.5, ref, size=2.6, anchor="middle", weight="bold")
    g.text(x + w / 2, y + h + 3.4, name, size=2.3, anchor="middle", fill="#333")
    pts = {}
    for side, pins in (("L", left), ("R", right)):
        for k, (num, nm, net) in enumerate(pins):
            py = y + 3.5 + k * pitch
            if side == "L":
                g.line(x - 6, py, x, py, stroke="#000", sw=0.3)
                g.text(x + 1.2, py + 0.8, nm, size=2.1, fam="mono")
                g.text(x - 1.0, py - 0.6, str(num), size=1.7, anchor="end", fill="#444")
                pts[nm] = (x - 6, py)
                if net:
                    netlabel(g, x - 6, py, net, left=True)
            else:
                g.line(x + w, py, x + w + 6, py, stroke="#000", sw=0.3)
                g.text(x + w - 1.2, py + 0.8, nm, size=2.1, fam="mono", anchor="end")
                g.text(x + w + 1.0, py - 0.6, str(num), size=1.7, fill="#444")
                pts[nm] = (x + w + 6, py)
                if net:
                    netlabel(g, x + w + 6, py, net)
    return pts


NET_COL = {"+12V": "#c62828", "GND": "#000000", "+3V3": "#e65100", "+5V_USB": "#ad1457"}


def netlabel(g: S, x, y, net, left=False):
    col = NET_COL.get(net, "#0d47a1")
    w = len(net) * 1.25 + 3.2
    if left:
        pts = [(x, y), (x - 1.6, y - 1.6), (x - w, y - 1.6), (x - w, y + 1.6), (x - 1.6, y + 1.6), (x, y)]
        tx = x - w / 2 - 0.8
    else:
        pts = [(x, y), (x + 1.6, y - 1.6), (x + w, y - 1.6), (x + w, y + 1.6), (x + 1.6, y + 1.6), (x, y)]
        tx = x + w / 2 + 0.8
    g.poly(pts, stroke=col, sw=0.3, fill="#ffffff")
    g.text(tx, y + 0.75, net, size=2.0, anchor="middle", fam="mono", fill=col, weight="bold")


def tech_pages(d: Data):
    W = wiring(d)
    pages = []
    total = 8
    a1, a2, a3 = d.ax("J1"), d.ax("J2"), d.ax("J3")
    net_of = {}
    for ax in d.axes:
        net_of[ax.pwm] = f"{ax.name}_PWM"
        net_of[ax.in1] = f"{ax.name}_IN1"
        net_of[ax.in2] = f"{ax.name}_IN2"
        net_of[ax.enc_a] = f"{ax.name}_ENC_A"
        net_of[ax.enc_b] = f"{ax.name}_ENC_B"
        net_of[ax.lim_min] = f"LIM_{ax.name}_MIN"
        net_of[ax.lim_max] = f"LIM_{ax.name}_MAX"
    net_of[d.grip_pin] = "GRIP_PWM"

    # ---------------- Hoja 1: control del documento ----------------
    g = S()
    frame_tech(g, 1, total, "Especificación de interconexión eléctrica y asignación de pines")
    g.text(10, 26, "1. Objeto y alcance", size=3.2, weight="bold")
    for k, ln in enumerate(wrap(
            "Este documento define la interconexión eléctrica del robot SCARA: la alimentación, la asignación de pines del "
            "microcontrolador ESP32-DevKitC (38 pines), el conexionado de los dos drivers TB6612FNG, los tres motorreductores "
            "JGB37-520 con encoder, los seis finales de carrera y el servo SG90 de la pinza. Sustituye a la revisión A "
            "(placa de 30 pines y reparto de drivers anterior).", 150)):
        g.text(10, 31 + k * 3.8, ln, size=2.6)
    g.text(10, 52, "2. Control de revisiones", size=3.2, weight="bold")
    table(g, 10, 55, [("Rev.", 10), ("Fecha", 22), ("Descripción", 236)], [
        ["A", "≤ 02/11/2026", "Primera edición: ESP32 DevKit de 30 pines; driver 1 = J1 + J3, driver 2 = J2 (A+B en paralelo)."],
        ["B", FECHA, "DevKitC de 38 pines (posición física real de los pines). J2 → driver 1 canal B; J3 → driver 2 A+B en paralelo."],
        ["", "", "Polaridad de los finales medida (pulsado = BAJO, LIMIT_ACTIVE_LOW = 1). Lista de cableado numerada y estado de verificación."],
    ], mono_cols=(0,))
    g.text(10, 80, "3. Documentos de referencia", size=3.2, weight="bold")
    table(g, 10, 83, [("Ref.", 12), ("Documento", 88), ("Contenido", 168)], [
        ["[1]", "firmware/include/config.h", "AXIS_PINS, GRIPPER_PIN, canales LEDC, LIMIT_ACTIVE_LOW (fuente de verdad del firmware)"],
        ["[2]", "docs/PINOUT.md", "transcripción en texto; pc/tests/test_coherence.py la contrasta con [1]"],
        ["[3]", "Guia_montaje_electronica.pdf", "guía didáctica paso a paso (mismo generador que este documento)"],
        ["[4]", "docs/SESION_2026-11-08.md", "cambios y pruebas que originan la revisión B"],
        ["[5]", "Espressif ESP32-DevKitC V4 · Toshiba TB6612FNG", "hojas de datos de los fabricantes"],
    ], mono_cols=(0,))
    g.text(10, 115, "4. Convenciones", size=3.2, weight="bold")
    conv = [
        "GPIOn: número de GPIO del ESP32 (el que usa el firmware). J2-n / J3-n: fila y posición física en la DevKitC (pin 1 en el extremo de la antena).",
        "Redes de alimentación: +12V, +5V_USB, +3V3, GND (masa única). Redes de señal: <eje>_<función>, p. ej. J2_PWM, J3_ENC_A, LIM_J1_MIN.",
        "Ejes: J1 = base (rotación), J2 = eje Z (husillo), J3 = codo. MIN = final de home.",
        "Niveles lógicos: 3,3 V CMOS. Ninguna entrada del ESP32 tolera 5 V.",
        "Colores de cable de los motores (cable de fábrica de 6 hilos): M1 rojo, M2 blanco, GND negro, 3V3 azul, C1 amarillo, C2 verde.",
    ]
    yy = 120
    for c in conv:
        for k, ln in enumerate(wrap(c, 150)):
            g.text(12 if k == 0 else 15, yy, ("• " if k == 0 else "") + ln, size=2.5)
            yy += 3.6
    g.text(10, 146, "5. Lista de materiales eléctricos", size=3.2, weight="bold")
    table(g, 10, 149, [("Ref.", 12), ("Cant.", 10), ("Componente", 60), ("Función", 80)], [
        ["U1", "1", "ESP32-DevKitC V4 (38 pines)", "control, USB, Bluetooth"],
        ["U2, U3", "2", "Módulo TB6612FNG", "puentes H de los motores"],
        ["M1–M3", "3", "JGB37-520 12 V con encoder Hall", "J1, J2, J3"],
        ["S1–S6", "6", "Módulo final de carrera (S/GND/VCC)", "home y fin de carrera"],
        ["M4", "1", "Servo SG90", "pinza"],
        ["PS1", "1", "Fuente 12 V DC", "potencia de los motores"],
    ], mono_cols=(0,))
    pages.append(g.svg())

    # ---------------- Hoja 2: diagrama de bloques ----------------
    g = S()
    frame_tech(g, 2, total, "Diagrama de bloques: alimentación y señales")

    def blk(x, y, w, h, t1, t2="", fill="#f5f5f5"):
        g.rect(x, y, w, h, fill=fill, stroke="#000", sw=0.45)
        g.text(x + w / 2, y + h / 2 - (1.6 if t2 else -1.0), t1, size=2.9, anchor="middle", weight="bold")
        if t2:
            for k, ln in enumerate(wrap(t2, int(w / 1.3))):
                g.text(x + w / 2, y + h / 2 + 2.6 + k * 3.0, ln, size=2.1, anchor="middle", fill="#333")

    def arrow(pts, col="#000", sw=0.45, label="", lx=None, ly=None, dash=""):
        g.poly(pts, stroke=col, sw=sw, dash=dash)
        (x1, y1), (x2, y2) = pts[-2], pts[-1]
        import math
        a = math.atan2(y2 - y1, x2 - x1)
        p1 = (x2 - 2.2 * math.cos(a) + 1.0 * math.sin(a), y2 - 2.2 * math.sin(a) - 1.0 * math.cos(a))
        p2 = (x2 - 2.2 * math.cos(a) - 1.0 * math.sin(a), y2 - 2.2 * math.sin(a) + 1.0 * math.cos(a))
        g.poly([p1, (x2, y2), p2], stroke=col, sw=sw, fill=col)
        if label:
            g.text(lx if lx is not None else (x1 + x2) / 2, ly if ly is not None else (y1 + y2) / 2 - 1.2, label, size=2.1, fill=col, anchor="middle")

    blk(14, 30, 34, 18, "PS1 Fuente", "12 V DC", "#ffebee")
    blk(14, 120, 34, 18, "PC", "USB 5 V · consola · programación", "#eceff1")
    blk(78, 95, 46, 40, "U1 ESP32-DevKitC", "regulador 3,3 V · LEDC (PWM) · PCNT (encoders) · BT SPP", "#e3f2fd")
    blk(150, 28, 40, 26, "U2 TB6612FNG", f"canal A: {a1.name} · canal B: {a2.name}", "#fff3e0")
    blk(150, 68, 40, 26, "U3 TB6612FNG", f"A+B en paralelo: {a3.name}", "#fff3e0")
    blk(222, 22, 46, 13, f"M1 {a1.name} ({a1.title})", "JGB37-520 + encoder", "#fffde7")
    blk(222, 40, 46, 13, f"M2 {a2.name} ({a2.title})", "JGB37-520 + encoder", "#fffde7")
    blk(222, 74, 46, 13, f"M3 {a3.name} ({a3.title})", "JGB37-520 + encoder", "#fffde7")
    blk(150, 112, 40, 22, "S1–S6 Finales", "2 por eje · activos a nivel BAJO", "#f3e5f5")
    blk(150, 146, 40, 16, "M4 Servo SG90", "pinza", "#e8eaf6")
    arrow([(48, 36), (136, 36), (136, 41), (150, 41)], "#c62828", 0.8, "+12V", 92, 34.5)
    arrow([(136, 36), (136, 81), (150, 81)], "#c62828", 0.8)
    arrow([(31, 120), (31, 105), (78, 105)], "#ad1457", 0.6, "USB 5 V", 52, 103.5)
    arrow([(78, 128), (60, 128), (60, 154), (150, 154)], "#ad1457", 0.6, "+5V_USB (J2-19)", 104, 152.5)
    arrow([(124, 100), (142, 100), (142, 47), (150, 47)], "#0d47a1", 0.5, f"{a1.name}/{a2.name}: PWM, IN1, IN2", 160, 61, )
    arrow([(124, 104), (144, 104), (144, 87), (150, 87)], "#0d47a1", 0.5)
    g.text(146, 99, f"{a3.name}: PWM, IN1, IN2", size=2.1, fill="#0d47a1")
    arrow([(190, 34), (206, 34), (206, 28.5), (222, 28.5)], "#c62828", 0.6, "AO1/AO2", 208, 27)
    arrow([(190, 48), (206, 48), (206, 46.5), (222, 46.5)], "#c62828", 0.6, "BO1/BO2", 208, 45)
    arrow([(190, 80), (222, 80)], "#c62828", 0.6, "AO1+BO1 / AO2+BO2", 206, 78.6)
    arrow([(268, 32), (276, 32), (276, 168), (100, 168), (100, 135)], "#2e7d32", 0.5, "encoders A/B (6 señales) + 3,3 V", 190, 166.4)
    arrow([(150, 123), (124, 123)], "#6a1b9a", 0.5, "LIM_* (6)", 137, 121.6)
    arrow([(124, 131), (138, 131), (138, 150), (150, 150)], "#ad1457", 0.5, "GRIP_PWM", 132, 140)
    note_y = 172
    g.text(14, note_y + 4, "Dominios: 12 V (potencia, solo U2/U3 y motores) · 5 V USB (U1 y servo, provisional) · 3,3 V (regulador de U1: lógica y sensores).",
           size=2.4)
    g.text(14, note_y + 8, "+3V3 alimenta la lógica de U2/U3, los encoders y los finales. La masa es única: PS1(−), U2/U3, U1, sensores y servo;", size=2.4)
    g.text(14, note_y + 12, "los TB6612 unen internamente la GND de potencia y la de lógica.", size=2.4)
    pages.append(g.svg())

    # ---------------- Hoja 3: asignación de pines del ESP32 ----------------
    g = S()
    frame_tech(g, 3, total, "Asignación de pines · U1 ESP32-DevKitC (38 pines, vista superior)")
    tipo = {"pwr": "alim.", "pwr5": "alim.", "gnd": "masa", "en": "reset", "in": "entrada", "io": "E/S", "strap": "arranque",
            "uart": "UART0", "flash": "flash"}
    dest = {}
    for w in W:
        for side in ("desde", "hasta"):
            m = re.search(r"GPIO(\d+) \((J\d)-(\d+)\)", w[side])
            if m:
                dest[int(m.group(1))] = (w["hasta" if side == "desde" else "desde"], w["id"])

    def rowsfor(hdr, rows):
        out = []
        for i, (silk, gp, kind) in enumerate(rows):
            net = net_of.get(gp, "") if gp is not None else {"3V3": "+3V3", "GND": "GND", "5V": "+5V_USB"}.get(silk, "")
            ds, wid = dest.get(gp, ("", "")) if gp is not None else ("", "")
            if silk == "3V3":
                ds, wid = "regleta +3V3", "W05"
            if silk == "GND" and hdr == "J2":
                ds, wid = "regleta GND", "W06"
            if silk == "5V":
                ds = "servo SG90 (+)"
            restr = {"flash": "NO USAR (flash SPI)", "uart": "NO USAR (USB-serie)", "en": "NO USAR"}.get(kind, "")
            if gp == 12:
                restr = "NO USAR (MTDI: VDD_SDIO)"
            if gp == 0:
                restr = "NO USAR (BOOT)"
            if gp in (2, 5, 15) and not restr:
                restr = "arranque · aceptado"
            if kind == "in":
                restr = (restr + " " if restr else "") + "solo entrada, sin pull"
            out.append([f"{hdr}-{i + 1}", silk, f"GPIO{gp}" if gp is not None else "—", tipo[kind], net, ds.replace("Driver ", "U").replace("Motor ", "M·")[:34], restr])
        return out

    cols = [("Pin", 10), ("Serig.", 9), ("GPIO", 13), ("Tipo", 12), ("Red", 21), ("Destino", 40), ("Restricción", 30)]
    yend = table(g, 10, 22, cols, rowsfor("J2", ESP_J2), size=2.15, rowh=3.95, mono_cols=(0, 2, 4))
    table(g, 152, 22, cols, rowsfor("J3", ESP_J3), size=2.15, rowh=3.95, mono_cols=(0, 2, 4))
    draw_esp32(g, 14, yend + 6, 1.0, used={})
    g.text(14 + 14, yend + 4.0, "Vista superior (antena arriba)", size=2.0, anchor="middle", fill="#333")
    yy = yend + 8
    g.text(52, yy, "Notas", size=2.9, weight="bold")
    notes3 = [
        "Pines de arranque en uso: GPIO5 (J3_IN1), GPIO15 (J2_ENC_B) y GPIO2 (GRIP_PWM). Su nivel al arrancar lo fijan los "
        "periféricos; desde que se cablearon, la subida falla a veces y sale al reintentar. GPIO12 y GPIO0 libres a propósito.",
        "GPIO34, 35, 36 y 39 son solo de entrada y no tienen pull-up: los encoders de J1 y J3 tienen salida activa (push-pull).",
        "Periféricos: LEDC canales 0/2/4 → PWM de J1/J2/J3 (20 kHz, 10 bit); canal 6 → servo (50 Hz, 16 bit). PCNT ×4 para los "
        "encoders (librería ESP32Encoder). Finales con INPUT_PULLUP y filtro de 3 muestras a 200 Hz.",
        "No quedan pines libres útiles: los libres de la tabla son de arranque, de flash o de UART0.",
    ]
    yy += 4.5
    for n_ in notes3:
        for k, ln in enumerate(wrap(n_, 125)):
            g.text(54 if k == 0 else 56.5, yy, ("• " if k == 0 else "") + ln, size=2.35)
            yy += 3.5
    pages.append(g.svg())

    # ---------------- Hoja 4: esquema de potencia y accionamiento ----------------
    g = S()
    frame_tech(g, 4, total, "Esquema 1/2 · Accionamiento: U1 → U2, U3 → M1, M2, M3")
    pins_u1 = []
    for ax in d.axes:
        for gp, fn in ((ax.pwm, "PWM"), (ax.in1, "IN1"), (ax.in2, "IN2")):
            hdr, n, silk = esp_pin_of(gp)
            pins_u1.append((f"{hdr}-{n}", f"GPIO{gp}", f"{ax.name}_{fn}"))
    sym_box(g, 30, 30, 26, 4.0 * len(pins_u1) + 3, "U1", "ESP32-DevKitC (parcial)", right=pins_u1)

    def tb_sym(x, y, ref, title, ax_a, ax_b, parallel=False):
        left = [(1, "PWMA", f"{ax_a.name}_PWM"), (2, "AIN2", f"{ax_a.name}_IN2"), (3, "AIN1", f"{ax_a.name}_IN1"),
                (4, "STBY", "+3V3"), (5, "BIN1", f"{(ax_b or ax_a).name}_IN1"), (6, "BIN2", f"{(ax_b or ax_a).name}_IN2"),
                (7, "PWMB", f"{(ax_b or ax_a).name}_PWM"), (8, "GND", "GND")]
        right = [(16, "VM", "+12V"), (15, "VCC", "+3V3"), (14, "GND", "GND"), (13, "AO1", f"{ax_a.name}_M1"), (12, "AO2", f"{ax_a.name}_M2"),
                 (11, "BO2", f"{(ax_b or ax_a).name}_M2"), (10, "BO1", f"{(ax_b or ax_a).name}_M1"), (9, "GND", "GND")]
        return sym_box(g, x, y, 22, 35, ref, title, left=left, right=right, pitch=4.0)

    tb_sym(118, 28, "U2", "TB6612FNG (driver 1)", a1, a2)
    tb_sym(118, 100, "U3", "TB6612FNG (driver 2) · A∥B", a3, None, parallel=True)
    g.text(118, 147, "U3: puentes AIN1–BIN1, AIN2–BIN2, PWMA–PWMB, AO1–BO1, AO2–BO2", size=2.2, fill="#333")
    g.text(118, 150.6, "(canales en paralelo: 2,4 A continuos, 6,4 A de pico).", size=2.2, fill="#333")

    def motor_sym(x, y, ref, ax):
        g.circle(x, y, 6, fill="#fffbe6", stroke="#000", sw=0.4)
        g.text(x, y + 1.2, "M", size=3.6, anchor="middle", weight="bold")
        g.text(x, y - 8, f"{ref} · {ax.name}", size=2.4, anchor="middle", weight="bold")
        for k, (nm, net) in enumerate((("M1", f"{ax.name}_M1"), ("M2", f"{ax.name}_M2"))):
            yy = y - 3 + k * 6
            g.line(x - 6, yy, x - 14, yy, stroke="#000", sw=0.3)
            g.text(x - 7, yy - 0.7, nm, size=1.8, anchor="end")
            netlabel(g, x - 14, yy, net, left=True)

    motor_sym(240, 40, "M1", a1)
    motor_sym(240, 75, "M2", a2)
    motor_sym(240, 115, "M3", a3)
    g.text(222, 140, "Bornes M1/M2 del cable de 6 hilos.", size=2.2)
    g.text(222, 143.5, "Si gira al revés: motdir en firmware (t04).", size=2.2)
    g.text(30, 120, "PS1 · 12 V DC", size=2.6, weight="bold")
    g.line(36, 125, 36, 131, stroke="#000", sw=0.3)
    g.line(32, 131, 40, 131, stroke="#000", sw=0.5)
    g.line(33.5, 133, 38.5, 133, stroke="#000", sw=0.3)
    netlabel(g, 36, 125, "+12V")
    g.line(36, 133, 36, 138, stroke="#000", sw=0.3)
    netlabel(g, 36, 138, "GND")
    g.text(30, 150, "Corrientes (TB6612FNG): 1,2 A continuos / 3,2 A de pico por canal; VM ≤ 15 V.", size=2.3)
    g.text(30, 154, f"Motor: R ≈ 6 Ω → calado ≈ 2 A a 12 V (supera 1,2 A continuos de U2-B: {a2.name}).", size=2.3)
    g.text(30, 158, "Protección: el firmware detecta calado (PWM ≥ 0,20 sin movimiento) y corta en 0,4 s.", size=2.3)
    g.text(30, 162, f"Medido el 08/11/2026: {a2.name} subiendo a PWM 0,6 ≈ 0,23 A; bajando a 0,35 ≈ 0,1 A.", size=2.3)
    g.text(30, 166, "STBY a +3V3 fijo: no hay desconexión por software. Parada de emergencia física: pendiente (seta en +12V).", size=2.3, fill="#b71c1c")
    pages.append(g.svg())

    # ---------------- Hoja 5: esquema de sensores ----------------
    g = S()
    frame_tech(g, 5, total, "Esquema 2/2 · Sensores y pinza: encoders, finales, servo, alimentación lógica")
    pins_s = []
    for ax in d.axes:
        for gp, fn in ((ax.enc_a, "ENC_A"), (ax.enc_b, "ENC_B")):
            hdr, n, silk = esp_pin_of(gp)
            pins_s.append((f"{hdr}-{n}", f"GPIO{gp}", f"{ax.name}_{fn}"))
    for ax in d.axes:
        for gp, fn in ((ax.lim_min, "MIN"), (ax.lim_max, "MAX")):
            hdr, n, silk = esp_pin_of(gp)
            pins_s.append((f"{hdr}-{n}", f"GPIO{gp}", f"LIM_{ax.name}_{fn}"))
    hdr, n, silk = esp_pin_of(d.grip_pin)
    pins_s.append((f"{hdr}-{n}", f"GPIO{d.grip_pin}", "GRIP_PWM"))
    pins_s += [("J2-1", "3V3", "+3V3"), ("J2-14", "GND", "GND"), ("J2-19", "5V", "+5V_USB")]
    sym_box(g, 34, 26, 26, 4.0 * len(pins_s) + 3, "U1", "ESP32-DevKitC (parcial)", right=pins_s)
    # encoders
    for k, ax in enumerate(d.axes):
        y = 30 + k * 30
        sym_box(g, 138, y, 22, 20, f"M{k + 1}·ENC", f"encoder {ax.name}",
                left=[(5, "VCC", "+3V3"), (2, "GND", "GND")], right=[(3, "C1", f"{ax.name}_ENC_A"), (4, "C2", f"{ax.name}_ENC_B")], pitch=5.0)
    # finales
    for k, ax in enumerate(d.axes):
        for j, (nm, fn) in enumerate(((ax.lim_names[0], "MIN"), (ax.lim_names[1], "MAX"))):
            x = 212 + j * 46
            y = 30 + k * 30
            sym_box(g, x, y, 16, 16, f"S{2 * k + j + 1}", nm, left=[(1, "S", f"LIM_{ax.name}_{fn}")], right=[], pitch=5.0, fill="#f3e5f5")
            g.text(x + 8, y + 9.5, "VCC/GND", size=1.6, anchor="middle", fill="#555")
    g.text(196, 122, "S1–S6: VCC → +3V3, GND → GND. Salida activa a nivel BAJO (medido).", size=2.2)
    g.text(196, 125.5, "Firmware: INPUT_PULLUP, LIMIT_ACTIVE_LOW = 1.", size=2.2)
    sym_box(g, 138, 125, 22, 16, "M4", "servo SG90", left=[("or", "SIG", "GRIP_PWM"), ("rj", "+", "+5V_USB"), ("mr", "−", "GND")], right=[], pitch=4.5,
            fill="#e8eaf6")
    g.text(34, 165, "Encoders: Hall, 2 canales en cuadratura, alimentados a 3,3 V (salida 0/3,3 V). Nunca a 5 V: GPIO no tolera 5 V.", size=2.3)
    g.text(34, 169, "Servo alimentado provisionalmente desde 5 V del USB (≤ 0,5 A): consumo de calado del SG90 ≈ 0,7 A → fuente de 5 V aparte en la versión final.",
           size=2.3)
    g.text(34, 173, f"Estado: finales de {a3.name} conectados y comprobados (01/12/2026); servo cableado, t05 pendiente.", size=2.3, fill="#b71c1c")
    pages.append(g.svg())

    # ---------------- Hojas 6–7: lista de cableado ----------------
    rows = [[w["id"], w["desde"], w["hasta"], w["red"], w["color"], w["tension"], w["nota"]] for w in W]
    cols = [("Id", 10), ("Desde", 62), ("Hasta", 56), ("Red", 25), ("Color", 17), ("Tensión", 15), ("Notas", 92)]
    per = 36
    chunks = [rows[i:i + per] for i in range(0, len(rows), per)]
    for ci, ch in enumerate(chunks[:2]):
        g = S()
        frame_tech(g, 6 + ci, total, f"Lista de cableado ({ci + 1}/{min(2, len(chunks))}) · W{ch[0][0][1:]}–W{ch[-1][0][1:]}")
        g.text(10, 22.5, "Grupos: A alimentación y puentes · S señales de control · M motores · E encoders · F finales · P pinza.",
               size=2.3, fill="#444")
        table(g, 10, 25, cols, ch, size=2.15, rowh=4.15, mono_cols=(0, 3))
        pages.append(g.svg())

    # ---------------- Hoja 8: conectores, características y verificación ----------------
    g = S()
    frame_tech(g, 8, total, "Conectores de periféricos, características eléctricas y estado de verificación")
    g.text(10, 24, "Conectores de los periféricos", size=3.0, weight="bold")
    yy = table(g, 10, 26, [("Periférico", 34), ("Conector", 28), ("Pin · nombre · color", 215)], [
        ["JGB37-520 (×3)", "XH 2,54 · 6 vías", "1 M1 rojo · 2 GND negro · 3 C1 amarillo · 4 C2 verde · 5 3V3 azul · 6 M2 blanco"],
        ["Final de carrera (×6)", "3 vías · 2,54", "S (señal) · GND · VCC; el orden puede variar: seguir la serigrafía del módulo"],
        ["Servo SG90", "hembra 3 vías", "marrón GND · rojo +5 V · naranja señal"],
        ["TB6612FNG (×2)", "2 × 8 · 2,54", "potencia: VM VCC GND AO1 AO2 BO2 BO1 GND · señal: PWMA AIN2 AIN1 STBY BIN1 BIN2 PWMB GND"],
        ["ESP32-DevKitC", "2 × 19 · 2,54", "J2 (izq.) y J3 (der.), pin 1 junto a la antena · micro-USB con CP2102 (driver CP210x; COM12 en el PC del laboratorio)"],
    ])
    y2 = yy + 7
    g.text(10, y2, "Características eléctricas", size=3.0, weight="bold")
    ya = table(g, 10, y2 + 2, [("Magnitud", 50), ("Valor", 34), ("Comentario", 50)], [
        ["VM drivers", "12 V (≤ 15 V)", "fuente PS1"],
        ["I continua / pico por canal", "1,2 A / 3,2 A", "U3 en paralelo: ×2"],
        ["Motor: R terminal", "≈ 6 Ω", "calado ≈ 2 A a 12 V"],
        ["Lógica", "3,3 V", "regulador de U1 (1 A)"],
        ["Consumo estimado +3V3", "< 0,4 A", "U1 + encoders + finales"],
        ["PWM motores", "20 kHz · 10 bit", "LEDC 0 / 2 / 4"],
        ["PWM servo", "50 Hz · 16 bit", "LEDC 6 · 500–2500 µs"],
    ])
    g.text(10, ya + 7, "Correspondencia con el firmware (config.h)", size=3.0, weight="bold")
    yb = table(g, 10, ya + 9, [("Eje", 12), ("PWM", 11), ("IN1", 11), ("IN2", 11), ("ENC A", 13), ("ENC B", 13), ("MIN", 11), ("MAX", 11),
                               ("LEDC", 11), ("Driver", 30)],
               [[ax.name, ax.pwm, ax.in1, ax.in2, ax.enc_a, ax.enc_b, ax.lim_min, ax.lim_max, ax.ledc,
                 f"{ax.driver} " + ("A+B paralelo" if ax.ch == "AB" else f"canal {ax.ch}")] for ax in d.axes] +
               [["Pinza", d.grip_pin, "—", "—", "—", "—", "—", "—", d.grip_ledc, "servo SG90"]], mono_cols=(1, 2, 3, 4, 5, 6, 7, 8))
    g.text(10, yb + 4.5, f"LIMIT_ACTIVE_LOW = {d.limit_active_low}. Generado por pc/cad_tools/electronica/pinout_docs.py desde config.h y PINOUT.md.",
           size=2.2, fill="#444")
    g.text(152, y2, "Estado de verificación (08/11/2026)", size=3.0, weight="bold")
    yc = table(g, 152, y2 + 2, [("Elemento", 42), ("Prueba", 16), ("Resultado", 77)], [
        [f"Motores {a1.name}/{a2.name}/{a3.name}", "t01", "PASS (J3 con el eje libre)"],
        ["Encoders (3)", "t02", "PASS · J2/J3 estaban cruzados y se corrigieron"],
        [f"Sentido {a1.name}, {a2.name}", "t04", "motdir = encdir = −1 (NVS)"],
        [f"Sentido {a3.name}", "t04", "pendiente (codo sin montar)"],
        [f"Finales {a1.name}, {a2.name}", "t03b", "PASS · pulsado = BAJO"],
        [f"Finales {a3.name}", "t03b", "PASS (01/12/2026) · inicio GPIO13, fin GPIO18 (cruzados respecto al montaje original)"],
        [f"Ciclo de {a2.name} (Z)", "t12", "PASS · ≈ 383 000 cuentas entre finales"],
        ["Servo", "t05", "pendiente"],
        ["Coherencia config.h ↔ PINOUT.md", "pytest", "14/14 PASS"],
    ])
    g.text(152, yc + 7, "Notas de diseño y riesgos", size=3.0, weight="bold")
    risks = [
        "R1 · Sin parada de emergencia física: STBY fijo a +3V3. Recomendado: seta en serie con +12V.",
        f"R2 · {a2.name} en un solo canal de U2 (1,2 A): vigilar temperatura en t07/t08; alternativa, pasar {a2.name} a un driver en paralelo.",
        "R3 · Finales activos a nivel BAJO con pull-up: un cable S suelto se lee como «no pulsado». Se mitiga con el sondeo "
        "de conexión al arrancar y sujetando bien los cables.",
        "R4 · Pines de arranque cargados (2, 5, 15): subidas intermitentes. Reintentar o pulsar BOOT.",
        "R5 · Servo alimentado del USB: solo para pruebas sin carga.",
    ]
    yy = yc + 12
    for r in risks:
        for k, ln in enumerate(wrap(r, 88)):
            g.text(154 if k == 0 else 157, yy, ln, size=2.3)
            yy += 3.4
        yy += 0.8
    pages.append(g.svg())
    return pages


# ============================================================================================
# HTML y PDF
# ============================================================================================

def html_doc(title, pages):
    body = "".join(f'<div class="page">{p}</div>' for p in pages)
    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><title>{esc(title)}</title>
<style>@page {{ size: 297mm 210mm; margin: 0 }} html,body {{ margin:0; padding:0; background:#fff }}
.page {{ width:297mm; height:210mm; overflow:hidden; page-break-after:always; break-after:page }}
.page:last-child {{ page-break-after:auto; break-after:auto }} svg {{ display:block }}</style></head><body>{body}</body></html>"""


def browser():
    for p in (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
              r"C:\Program Files\Google\Chrome\Application\chrome.exe"):
        if Path(p).exists():
            return p
    return shutil.which("msedge") or shutil.which("chrome") or shutil.which("chromium")


def to_pdf(src: Path, dst: Path):
    exe = browser()
    if not exe:
        raise SystemExit("no se encuentra Edge ni Chrome para imprimir a PDF")
    tmp = dst.with_suffix(".tmp.pdf")
    subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--print-to-pdf-no-header",
                    f"--print-to-pdf={tmp}", src.resolve().as_uri()], check=True, capture_output=True, timeout=180)
    tmp.replace(dst)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--solo-html", action="store_true")
    a = ap.parse_args(argv)
    d = load_data()
    SRC_DIR.mkdir(parents=True, exist_ok=True)
    docs = [("Pinout_completo_robot", f"{DOC_CODE} rev. {REV} · Interconexión eléctrica y pinout", tech_pages(d)),
            ("Guia_montaje_electronica", "Guía de montaje del sistema electrónico", guide_pages(d))]
    for name, title, pages in docs:
        src = SRC_DIR / f"{name}.html"
        src.write_text(html_doc(title, pages), encoding="utf-8")
        print("html", src)
        if not a.solo_html:
            dst = OUT_DIR / f"{name}.pdf"
            to_pdf(src, dst)
            print("pdf ", dst, f"({len(pages)} páginas)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
