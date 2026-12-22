"""Un dibujo PNG por grupo de reconexión (docs/electronica/reconexion/grupo_NN.png).

Los pines salen de config.h y PINOUT.md a través de pinout_docs.py. Uso:  python reconexion_imagenes.py
"""
import subprocess
import tempfile
from pathlib import Path

import pinout_docs as P

OUT = P.OUT_DIR / "reconexion"
W, H = 1600, 1240
D = P.load_data()

RED, BLK, YEL, GRN, BLU, WHT, ORG, PUR, CYA, BRN, JMP = (
    "#d23434", "#222222", "#d9ad00", "#22903f", "#2f6fd6", "#f4f4f4", "#e8801a", "#8e44ad", "#119a9a", "#7a4a1c", "#c99700")
RAIL_V, RAIL_G = 1000, 1045


class Img:
    def __init__(self, n, title, sub):
        self.n, self.back, self.wires, self.legend = n, [], [], []
        self.text(30, 48, f"Grupo {n} · {title}", 34, weight="bold")
        self.text(30, 82, sub, 21, fill="#444")

    def text(self, x, y, s, size=20, fill="#111", anchor="start", weight="normal", layer=None):
        (self.back if layer is None else layer).append(
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{P.esc(s)}</text>')

    def rect(self, x, y, w, h, fill, stroke="none", rx=6, sw=2):
        self.back.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

    # --- placas -------------------------------------------------------------------------------
    def pin(self, x, y, label, num, side, on, col="#ffd54a"):
        """Patilla en el borde (x, y) de una placa; side = borde en el que está ('L' o 'R')."""
        s = 1 if side == "L" else -1
        if on:
            self.rect(x + 14 if s > 0 else x - 134, y - 15, 120, 30, col, rx=4)
        fill = "#111" if on else "#d8dde3"
        a = "start" if s > 0 else "end"
        self.text(x + s * 20, y + 7, label, 20, fill=fill, anchor=a, weight="bold" if on else "normal")
        self.text(x + s * 142, y + 6, str(num), 16, fill="#9fb0c0", anchor=a)
        self.back.append(f'<circle cx="{x}" cy="{y}" r="8" fill="{"#ffd54a" if on else "#b9a46a"}" stroke="#222"/>')
        return (x, y)

    def esp(self, used, x=630, y=170):
        """ESP32 de 38 pines. used = {(2|3, número)}. Devuelve {(fila, número): punto}."""
        w, p = 340, 40
        self.rect(x, y - 60, w, 19 * p + 50, "#1f2933", rx=12)
        self.rect(x + 95, y - 54, 150, 34, "#8a6d1d", rx=3)
        self.text(x + 170, y - 30, "ANTENA", 18, fill="#fff", anchor="middle", weight="bold")
        self.rect(x + 120, y + 19 * p - 14, 100, 34, "#b8bec4", rx=3)
        self.text(x + 170, y + 19 * p + 10, "USB", 19, anchor="middle", weight="bold")
        out = {}
        for hdr, rows, px, side in ((2, P.ESP_J2, x, "L"), (3, P.ESP_J3, x + w, "R")):
            for i, (silk, gpio, kind) in enumerate(rows):
                name = f"GPIO{gpio}" if gpio is not None and kind != "flash" else silk
                if silk in ("VP", "VN"):
                    name = f"{silk} ({gpio})"
                out[(hdr, i + 1)] = self.pin(px, y + i * p, name, i + 1, side, (hdr, i + 1) in used)
        return out

    def driver(self, x, y, title, used, rot=False, p=62):
        """TB6612. used = conjunto de claves 'VCC', 'L:GND3'... Devuelve {clave: (punto, lado)}."""
        left, right = (P.TB_RIGHT[::-1], P.TB_LEFT[::-1]) if rot else (P.TB_LEFT, P.TB_RIGHT)
        w = 340
        self.rect(x, y - 55, w, 8 * p + 30, "#8f1f28", rx=10)
        self.text(x + w / 2, y - 24, title, 20, fill="#fff", anchor="middle", weight="bold")
        out = {}
        for names, px, side, col in ((left, x, "L", "L"), (right, x + w, "R", "R")):
            for i, nm in enumerate(names):
                key = nm if nm != "GND" else f"{col}:GND{i + 1}"
                out[key] = self.pin(px, y + i * p, nm, i + 1, side, key in used)
        return out

    def part(self, x, y, title, names, side, p=50, w=250, color="#3d4b59"):
        """Conector de un componente; las patillas están en el borde `side`."""
        self.rect(x, y - 55, w, len(names) * p + 35, color, rx=10)
        self.text(x + w / 2, y - 24, title, 20, fill="#fff", anchor="middle", weight="bold")
        px = x + w if side == "R" else x
        return {nm: self.pin(px, y + i * p, nm, i + 1, side, True) for i, nm in enumerate(names)}

    def rails(self):
        for y, col, name in ((RAIL_V, ORG, "Regleta +3V3"), (RAIL_G, BLK, "Regleta GND")):
            self.back.append(f'<line x1="200" y1="{y}" x2="1570" y2="{y}" stroke="{col}" stroke-width="12"/>')
            self.text(30, y + 7, name, 20, weight="bold")

    # --- cables -------------------------------------------------------------------------------
    def wire(self, pts, col, text):
        k = len(self.legend) + 1
        self.legend.append((k, col, text))
        d = "M" + " L".join(f"{x} {y}" for x, y in pts)
        halo = "#555" if col == WHT else "#fff"
        self.wires.append(f'<path d="{d}" fill="none" stroke="{halo}" stroke-width="11" stroke-linejoin="round"/>'
                          f'<path d="{d}" fill="none" stroke="{col}" stroke-width="6" stroke-linejoin="round"/>')
        for (ax, ay), (bx, by) in ((pts[0], pts[1]), (pts[-1], pts[-2])):
            dist = max(abs(bx - ax) + abs(by - ay), 1)
            t = min(34, dist / 2) / dist
            cx, cy = ax + (bx - ax) * t, ay + (by - ay) * t
            self.wires.append(f'<circle cx="{cx}" cy="{cy}" r="13" fill="#fff" stroke="{col if col != WHT else "#555"}" stroke-width="4"/>'
                              f'<text x="{cx}" y="{cy + 6}" font-size="16" font-weight="bold" text-anchor="middle">{k}</text>')

    def hv(self, a, b, lane, col, text):
        """Cable en forma de Z: horizontal, vertical por x = lane, horizontal."""
        self.wire([a, (lane, a[1]), (lane, b[1]), b], col, text)

    def to_rail(self, a, lane, rail, col, text):
        self.wire([a, (lane, a[1]), (lane, rail)], col, text)

    def bridge(self, a, b, out, text):
        self.wire([a, (a[0] + out, a[1]), (a[0] + out, b[1]), b], JMP, text)

    def save(self, notes, name=None):
        leg = []
        half = (len(self.legend) + 1) // 2
        for i, (k, col, t) in enumerate(self.legend):
            x, y = (30 if i < half else 820), 1092 + (i % max(half, 1)) * 27
            leg.append(f'<rect x="{x}" y="{y - 13}" width="34" height="13" fill="{col}" stroke="#555"/>')
            self.text(x + 44, y, f"{k}. {t}", 19, layer=leg)
        height = max(H, 1092 + half * 27 + 30 + 28 * len(notes))
        yn = 1092 + half * 27 + 14
        for i, t in enumerate(notes):
            self.text(30, yn + i * 28, t, 20, fill="#8a3b00", weight="bold", layer=leg)
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" font-family="Segoe UI, Arial">'
               f'<rect width="{W}" height="{height}" fill="#fff"/>' + "".join(self.back + self.wires + leg) + "</svg>")
        OUT.mkdir(parents=True, exist_ok=True)
        png = OUT / f"{name or f'grupo_{self.n:02d}'}.png"
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "g.html"
            src.write_text(f'<meta charset="utf-8"><body style="margin:0">{svg}', encoding="utf-8")
            subprocess.run([str(P.browser()), "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={tmp}/p",
                            "--force-device-scale-factor=1", f"--window-size={W},{height}", f"--screenshot={png}",
                            src.as_uri()], check=True, capture_output=True, timeout=90)
        print(png)


def pin_of(gpio):
    hdr, n, _ = P.esp_pin_of(gpio)
    return int(hdr[1]), n


def where(key):
    return f"{'izq.' if key[0] == 2 else 'der.'} {key[1]}"


def g0():
    g = Img(0, "ESP32 solo", "Quitad todos los cables. Solo el USB. Antena arriba, USB abajo.")
    e = g.esp({(2, 1), (2, 14), (2, 19)})
    for key, txt in (((2, 1), "Medir 3V3: izq. 1 (3,20 a 3,40 V)"), ((2, 14), "Punta NEGRA: izq. 14 (GND)"),
                     ((2, 19), "Medir 5V: izq. 19 (4,4 V o más)")):
        x, y = e[key]
        g.back.append(f'<line x1="{x - 12}" y1="{y}" x2="{x - 90}" y2="{y}" stroke="#135e96" stroke-width="4"/>')
        g.text(x - 100, y + 8, txt, 24, fill="#135e96", anchor="end", weight="bold")
    g.save([])


def g1():
    g = Img(1, "Convertidor MB102 y regletas", "El convertidor alimenta las regletas. El ESP32 solo comparte la masa (GND).")
    e = g.esp({(2, 14)})
    m = g.part(1230, 300, "Convertidor MB102", ("3,3 V", "GND", "5 V"), "L", p=90, w=300)
    g.text(1380, 610, "Jack: 9 V, + en el centro", 20, anchor="middle", weight="bold")
    g.rails()
    g.rect(1050, 800, 520, 14, RED)
    g.text(1400, 845, "Regleta +5 V (solo para el servo)", 20, anchor="middle", weight="bold")
    g.to_rail(m["3,3 V"], 1090, RAIL_V, ORG, "Convertidor 3,3 V → regleta +3V3")
    g.to_rail(m["GND"], 1140, RAIL_G, BLK, "Convertidor GND → regleta GND")
    g.to_rail(m["5 V"], 1190, 800, RED, "Convertidor 5 V → regleta +5 V")
    g.to_rail(e[(2, 14)], 540, RAIL_G, BLK, "ESP32 izq. 14 (GND) → regleta GND")
    g.save(["El 3V3 del ESP32 (izq. 1) NO se conecta a nada.",
            "El módulo se pincha en las regletas: poned un jumper en 3,3 V y el otro en 5 V.",
            "Medid las dos salidas antes de conectar nada más."])


def g23(n):
    rot = n == 3
    name = f"Driver {n - 1}"
    g = Img(n, f"{name}: alimentación lógica" + (" y puentes" if rot else " y STBY"),
            "Vista desde arriba." + (" Este driver va GIRADO 180°." if rot else " Lado VM a la izquierda, lado PWMA a la derecha."))
    used = {"VCC", "STBY", "R:GND3" if rot else "R:GND8"}
    if rot:
        used = {"VCC", "STBY", "L:GND1", "AIN1", "BIN1", "AIN2", "BIN2", "PWMA", "PWMB", "AO1", "BO1", "AO2", "BO2"}
    t = g.driver(630, 200, name, used, rot=rot, p=88)
    g.rails()
    if not rot:
        g.to_rail(t["VCC"], 470, RAIL_V, ORG, "VCC (izq. 2) → regleta +3V3")
        g.to_rail(t["R:GND8"], 1130, RAIL_G, BLK, "GND (der. 8) → regleta GND")
        v, s = t["VCC"], t["STBY"]
        g.wire([s, (1060, s[1]), (1060, 140), (560, 140), (560, v[1]), v], JMP, "Puente STBY (der. 4) → VCC (izq. 2)")
    else:
        # VCC está a la derecha (7) y las señales a la izquierda
        g.to_rail(t["VCC"], 1240, RAIL_V, ORG, "VCC (der. 7) → regleta +3V3")
        g.to_rail(t["L:GND1"], 360, RAIL_G, BLK, "GND (izq. 1) → regleta GND")
        v, s = t["VCC"], t["STBY"]
        g.wire([s, (420, s[1]), (420, 925), (1190, 925), (1190, v[1]), v], JMP, "Puente STBY (izq. 5) → VCC (der. 7)")
        for a, b, out in (("AIN1", "BIN1", -70), ("AIN2", "BIN2", -115), ("PWMA", "PWMB", -160)):
            g.bridge(t[a], t[b], out, f"Puente {a} → {b} (lado izquierdo)")
        for a, b, out in (("AO1", "BO1", 130), ("AO2", "BO2", 75)):
            g.bridge(t[a], t[b], out, f"Puente {a} → {b} (lado derecho)")
    g.save(["Ojo: VM (12 V) está pegado a VCC. VM NO se conecta todavía."])


def g4():
    g = Img(4, "Señales ESP32 → drivers", "9 cables. Driver 1 a la izquierda del ESP32; driver 2 (girado) a la derecha.")
    axes = []
    for ax in D.axes:
        pwm, in1, in2, _, _ = P.tb_pins("A" if ax.ch == "AB" else ax.ch)
        for gpio, tp, col in ((ax.pwm, pwm, PUR), (ax.in1, in1, BLU), (ax.in2, in2, CYA)):
            axes.append((ax, gpio, tp, col))
    e = g.esp({pin_of(gp) for _, gp, _, _ in axes})
    d1 = g.driver(40, 250, "Driver 1", {tp for a, _, tp, _ in axes if a.driver == "D1"}, p=78)
    d2 = g.driver(1220, 250, "Driver 2 (girado)", {tp for a, _, tp, _ in axes if a.driver == "D2"}, rot=True, p=78)
    l1 = iter((590, 562, 534, 450, 478, 506))
    l2 = iter((1010, 1060, 1110))
    for ax, gp, tp, col in axes:
        k = pin_of(gp)
        drv = d1 if ax.driver == "D1" else d2
        g.hv(e[k], drv[tp], next(l1 if ax.driver == "D1" else l2), col,
             f"{ax.name}: ESP32 {where(k)} (GPIO{gp}) → driver {ax.driver[1]} {tp}")
    g.save(["No pongáis nada en izq. 13 (GPIO12): la placa no arrancaría."])


def g_enc(n, ax):
    g = Img(n, f"Encoder de {ax.name} ({ax.title})", "4 de los 6 hilos del motor. M1 y M2 se quedan sueltos y aislados.")
    a, b = pin_of(ax.enc_a), pin_of(ax.enc_b)
    e = g.esp({a, b})
    left = a[0] == 2
    x, side = (80, "R") if left else (1270, "L")
    g.rect(x, 205, 250, 380, "#3d4b59", rx=10)
    g.text(x + 125, 236, f"Motor {ax.name}", 22, fill="#fff", anchor="middle", weight="bold")
    px = x + 250 if left else x
    names = ("M1 rojo", "GND negro", "C1 amarillo", "C2 verde", "3V3 azul", "M2 blanco")
    m = {nm.split()[0]: g.pin(px, 280 + i * 55, nm, i + 1, side, nm[0] != "M") for i, nm in enumerate(names)}
    g.rails()
    lanes = (545, 495, 450, 405) if left else (1055, 1100, 1145, 1190)
    g.hv(m["C1"], e[a], lanes[0], YEL, f"C1 amarillo → ESP32 {where(a)} (GPIO{ax.enc_a})")
    g.hv(m["C2"], e[b], lanes[1], GRN, f"C2 verde → ESP32 {where(b)} (GPIO{ax.enc_b})")
    g.to_rail(m["3V3"], lanes[2], RAIL_V, BLU, "3V3 azul → regleta +3V3 (nunca a 5 V)")
    g.to_rail(m["GND"], lanes[3], RAIL_G, BLK, "GND negro → regleta GND")
    notes = ["No confundáis VP (izq. 3) con EN (izq. 2)."] if ax.name == "J1" else []
    g.save(notes)


def g_lim(n, ax):
    g = Img(n, f"Finales de carrera de {ax.name}", "Mirad en cada módulo el orden serigrafiado S / GND / VCC antes de enchufar.")
    keys = [pin_of(ax.lim_min), pin_of(ax.lim_max)]
    e = g.esp(set(keys))
    g.rails()
    used_side = {2: 0, 3: 0}
    for name, gpio, k in zip(ax.lim_names, (ax.lim_min, ax.lim_max), keys):
        left = k[0] == 2
        idx = used_side[k[0]]
        used_side[k[0]] += 1
        y = 290 + idx * 330
        x, side = (80, "R") if left else (1270, "L")
        m = g.part(x, y, f"Final {name}", ("S", "GND", "VCC"), side, p=60)
        # carriles (S, GND, VCC); el segundo módulo del mismo lado usa los más cercanos a él
        if left:
            base = (435, 405, 385) if idx else (550, 510, 470)
        else:
            base = (1165, 1195, 1215) if idx else (1050, 1090, 1130)
        g.hv(m["S"], e[k], base[0], PUR, f"{name} · S → ESP32 {where(k)} (GPIO{gpio})")
        g.to_rail(m["GND"], base[1], RAIL_G, BLK, f"{name} · GND → regleta GND")
        g.to_rail(m["VCC"], base[2], RAIL_V, ORG, f"{name} · VCC → regleta +3V3")
    g.save(["Con el polímetro en 3V3, pulsad cada final: la tensión NO debe moverse."])


def g11():
    g = Img(11, "Servo de la pinza", "El servo se alimenta de los 5 V del convertidor.")
    k = pin_of(D.grip_pin)
    e = g.esp({k})
    sv = g.part(1270, 280, "Servo SG90", ("naranja", "rojo", "marrón"), "L", p=70)
    f = g.part(1270, 700, "Convertidor MB102", ("5 V",), "L", p=70)
    g.rails()
    g.hv(sv["naranja"], e[k], 1090, ORG, f"Servo naranja (señal) → ESP32 {where(k)} (GPIO{D.grip_pin})")
    g.hv(sv["rojo"], f["5 V"], 1190, RED, "Servo rojo → regleta +5 V del convertidor")
    g.to_rail(sv["marrón"], 1140, RAIL_G, BRN, "Servo marrón → regleta GND")
    g.save(["Los 5 V del convertidor NUNCA van al ESP32 ni a la regleta +3V3."])


def g12():
    g = Img(12, "12 V y motores", "Solo si los grupos 0 a 11 han salido bien. Fuente APAGADA y USB desenchufado al cablear.")
    d1 = g.driver(420, 250, "Driver 1", {"VM", "L:GND8", "AO1", "AO2", "BO1", "BO2"}, p=72)
    d2 = g.driver(880, 250, "Driver 2 (girado)", {"VM", "R:GND1", "AO1", "AO2"}, rot=True, p=72)
    m1 = g.part(40, 250, "Motor J1", ("M1 rojo", "M2 blanco"), "R", p=60, w=220)
    m2 = g.part(40, 560, "Motor J2", ("M1 rojo", "M2 blanco"), "R", p=60, w=220)
    m3 = g.part(1340, 380, "Motor J3", ("M1 rojo", "M2 blanco"), "L", p=60, w=220)
    g.rect(640, 910, 320, 90, "#5a5a5a")
    g.text(800, 945, "Fuente 12 V", 22, fill="#fff", anchor="middle", weight="bold")
    g.text(690, 985, "+", 34, fill="#ff8a80", anchor="middle", weight="bold")
    g.text(910, 985, "−", 34, fill="#fff", anchor="middle", weight="bold")
    plus, minus = (640, 975), (960, 975)
    g.wire([plus, (385, 975), (385, d1["VM"][1]), d1["VM"]], RED, "Fuente + → driver 1 VM (izq. 1)")
    g.wire([(690, 910), (690, 870), (1255, 870), (1255, d2["VM"][1]), d2["VM"]], RED, "Fuente + → driver 2 VM (der. 8)")
    g.wire([(910, 1000), (910, 1040), (405, 1040), (405, d1["L:GND8"][1]), d1["L:GND8"]], BLK, "Fuente − → driver 1 GND (izq. 8)")
    g.wire([minus, (1300, 975), (1300, d2["R:GND1"][1]), d2["R:GND1"]], BLK, "Fuente − → driver 2 GND (der. 1)")
    g.hv(m1["M1 rojo"], d1["AO1"], 330, RED, "J1 M1 rojo → driver 1 AO1")
    g.hv(m1["M2 blanco"], d1["AO2"], 300, WHT, "J1 M2 blanco → driver 1 AO2")
    g.hv(m2["M1 rojo"], d1["BO1"], 345, RED, "J2 M1 rojo → driver 1 BO1")
    g.hv(m2["M2 blanco"], d1["BO2"], 315, WHT, "J2 M2 blanco → driver 1 BO2")
    g.hv(m3["M1 rojo"], d2["AO1"], 1275, RED, "J3 M1 rojo → driver 2 AO1")
    g.hv(m3["M2 blanco"], d2["AO2"], 1325, WHT, "J3 M2 blanco → driver 2 AO2")
    g.save(["Los 12 V van directos a los drivers, nunca por la protoboard.", "Encender: USB, convertidor y 12 V. Apagar al revés."])


def g_j2():
    """Todo J2 en un solo dibujo (docs/electronica/reconexion/J2_completo.png)."""
    ax = D.axes[1]
    pwm, in1, in2, o1, o2 = P.tb_pins(ax.ch)
    g = Img(6, "", "")
    g.back.clear()
    g.text(30, 48, "J2 (eje Z) completo", 34, weight="bold")
    g.text(30, 82, "Motor, encoder, driver 1 y finales. Antena arriba, USB abajo.", 21, fill="#444")
    signals = ((ax.pwm, pwm, PUR), (ax.in1, in1, BLU), (ax.in2, in2, CYA))
    keys = [pin_of(p) for p in (ax.pwm, ax.in1, ax.in2, ax.enc_a, ax.enc_b, ax.lim_min, ax.lim_max)]
    e = g.esp(set(keys), y=210)
    d = g.driver(60, 400, "Driver 1", {pwm, in1, in2, o1, o2}, p=62)
    names = ("M1 rojo", "GND negro", "C1 amarillo", "C2 verde", "3V3 azul", "M2 blanco")
    m = g.part(1320, 230, "Motor J2", names, "L", p=45, w=250)
    g.rails()
    g.wire([m["M1 rojo"], (1290, 230), (1290, 112), (22, 112), (22, d[o1][1]), d[o1]], RED, f"Motor M1 rojo → driver 1 {o1}")
    g.wire([m["M2 blanco"], (1272, 455), (1272, 136), (42, 136), (42, d[o2][1]), d[o2]], WHT, f"Motor M2 blanco → driver 1 {o2}")
    for (gpio, tp, col), lane in zip(signals, (580, 540, 500)):
        k = pin_of(gpio)
        g.hv(e[k], d[tp], lane, col, f"ESP32 {where(k)} (GPIO{gpio}) → driver 1 {tp}")
    a, b = pin_of(ax.enc_a), pin_of(ax.enc_b)
    g.hv(m["C1 amarillo"], e[a], 1060, YEL, f"Motor C1 amarillo → ESP32 {where(a)} (GPIO{ax.enc_a})")
    g.hv(m["C2 verde"], e[b], 1025, GRN, f"Motor C2 verde → ESP32 {where(b)} (GPIO{ax.enc_b})")
    g.to_rail(m["3V3 azul"], 1230, RAIL_V, BLU, "Motor 3V3 azul → regleta +3V3 (nunca a 5 V)")
    g.to_rail(m["GND negro"], 1250, RAIL_G, BLK, "Motor GND negro → regleta GND")
    for i, (name, gpio) in enumerate(zip(ax.lim_names, (ax.lim_min, ax.lim_max))):
        k = pin_of(gpio)
        f = g.part(1320, 590 + 205 * i, f"Final {name}", ("S", "GND", "VCC"), "L", p=45, w=250)
        g.hv(f["S"], e[k], 1105 - 25 * i, PUR, f"{name} · S → ESP32 {where(k)} (GPIO{gpio})")
        g.to_rail(f["GND"], 1200 - 55 * i, RAIL_G, BLK, f"{name} · GND → regleta GND")
        g.to_rail(f["VCC"], 1172 - 55 * i, RAIL_V, ORG, f"{name} · VCC → regleta +3V3")
    g.save(["Driver 1: VCC y STBY a +3V3, GND a la regleta, VM a los 12 V (directo de la fuente)."], "J2_completo")


def main():
    g_j2()
    g0()
    g1()
    g23(2)
    g23(3)
    g4()
    for n, ax in zip((5, 6, 7), D.axes):
        g_enc(n, ax)
    for n, ax in zip((8, 9, 10), D.axes):
        g_lim(n, ax)
    g11()
    g12()


if __name__ == "__main__":
    main()
