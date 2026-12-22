r"""Ajuste de la pinza con la goma EVA: busca el ángulo de contacto con el cubo y guarda «open» y «close» en la flash.

    pc\.venv\Scripts\python.exe -X utf8 scripts\consola\ajustar_pinza.py COM12

No mueve los ejes: solo el servo de la pinza (`grip <grados>`). Cerrar antes la consola (ocupa el puerto).
En el servo, MENOS grados = MÁS cerrada (flash del 13/12: open 92, close 59; 0,472 mm de hueco por grado).

Órdenes (escribir y pulsar Intro):
  <número>   lleva la pinza a ese ángulo            + / -     un grado más abierta / más cerrada
  ++ / --    cinco grados                           o / c     abrir / cerrar con los valores de la flash
  contacto   el ángulo actual es el de contacto con el cubo (los dedos con goma justo lo tocan)
  abierta    el ángulo actual pasa a ser «open» (abierta del todo sin forzar el tope)
  probar     cierra con el «close» propuesto y vuelve a abrir, 3 veces
  guardar    set grip open/close + save (flash)     salir     termina sin guardar lo pendiente
Antes de 'guardar' se puede repetir todo las veces que haga falta: nada se escribe en la flash hasta entonces.
"""
import re
import sys
import time

import serial

APRIETE = 6.0   # grados más allá del contacto para apretar (sin goma eran unos 4; la EVA se comprime)

s = serial.Serial()
s.port, s.baudrate, s.timeout, s.dtr, s.rts = sys.argv[1], 115200, 0.05, False, False
s.open()
time.sleep(0.3)
s.reset_input_buffer()


def cmd(c, wait=1.5):
    s.write((c + "\n").encode("utf-8"))
    end = time.time() + wait
    buf = b""
    got = []
    while time.time() < end:
        buf += s.read(4096)
        while b"\n" in buf:
            raw, buf = buf.split(b"\n", 1)
            line = raw.decode("utf-8", "replace").strip()
            if line and not line.startswith("D,"):
                got.append(line)
        if any(g.startswith("ok") or g.startswith("err") for g in got):
            break
    print("   >>>", c, "|", " · ".join(got))
    return got


def leer():
    v = {}
    for g in cmd("get grip"):
        m = re.match(r"#\s*(\w+)=([-\d.]+)", g)
        if m:
            v[m.group(1)] = float(m.group(2))
    return v


def mover(a):
    global ang
    a = max(lim[0], min(lim[1], a))
    r = cmd(f"grip {a:g}", 1.0)
    if any(g.startswith("err") for g in r):
        print("   ! el robot no deja mover la pinza en este estado: prueba a escribir 'en' (habilitar) y repite")
        return
    ang = a


cmd("stream off")
cfg = leer()
if not cfg:
    sys.exit("No responde a 'get grip'. ¿Puerto correcto y consola cerrada?")
lim = (cfg.get("min", 0.0), cfg.get("max", 180.0))
nuevo_open, nuevo_close, contacto = cfg["open"], cfg["close"], None
print(f"\nEn la flash: open {cfg['open']:g}, close {cfg['close']:g} · límites mecánicos {lim[0]:g}…{lim[1]:g}")
print("1) Abre la pinza ('o'), pon el cubo entre los dedos y ciérrala poco a poco ('-' / '--') hasta que la goma lo toque.")
print("2) Escribe 'contacto'. Propongo close = contacto − %g°. 3) 'probar'. 4) 'guardar'.\n" % APRIETE)
ang = cfg["open"]
mover(ang)

while True:
    t = input(f"[pinza {ang:g}° · propuesta open {nuevo_open:g} / close {nuevo_close:g}] > ").strip().lower()
    if t in ("salir", "q", "exit"):
        break
    elif t in ("+", "-", "++", "--"):
        mover(ang + {"+": 1, "-": -1, "++": 5, "--": -5}[t])
    elif re.fullmatch(r"-?\d+(\.\d+)?", t):
        mover(float(t))
    elif t == "o":
        mover(nuevo_open)
    elif t == "c":
        mover(nuevo_close)
    elif t == "en":
        cmd("en")
    elif t == "contacto":
        contacto = ang
        nuevo_close = max(lim[0], contacto - APRIETE)
        print(f"   contacto {contacto:g}° → close propuesto {nuevo_close:g}° (hueco con el cubo: unos {APRIETE * 0.472:.1f} mm de apriete)")
    elif t == "abierta":
        nuevo_open = ang
        print(f"   open propuesto {nuevo_open:g}°")
    elif t == "probar":
        for _ in range(3):
            mover(nuevo_close)
            time.sleep(0.8)
            mover(nuevo_open)
            time.sleep(0.8)
    elif t == "guardar":
        if nuevo_close >= nuevo_open:
            print("   ! close tiene que ser menor que open")
            continue
        ok = all(any(g.startswith("ok") for g in cmd(c)) for c in
                 (f"set grip open {nuevo_open:g}", f"set grip close {nuevo_close:g}", "save"))
        v = leer()
        print(f"   {'GUARDADO' if ok else 'ERROR al guardar'}: open {v.get('open')}, close {v.get('close')}")
        print("   apilar_v2.py lo lee solo del robot. En apilar.py (v1) y subir_programas.py la apertura lenta usa 59 → 70 → 80:")
        print(f"   con close {nuevo_close:g} sigue sirviendo; si close queda por encima de 70, avisa para cambiar esos números.")
    elif t:
        print("   órdenes: número, + - ++ --, o, c, en, contacto, abierta, probar, guardar, salir")

s.close()
