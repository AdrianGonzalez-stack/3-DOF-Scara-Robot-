"""PDF para imprimir o enviar con las instrucciones y los dibujos de reconexión por grupos.

Uso: python reconexion_imagenes.py && python reconexion_pdf.py
"""
import pinout_docs as P

CARPETA = P.OUT_DIR / "reconexion"
DESTINO = P.OUT_DIR / "Cableado_por_grupos.pdf"

NOMBRES = ["ESP32 solo", "Convertidor y regletas", "Driver 1: alimentación y STBY", "Driver 2: alimentación y puentes",
           "Señales ESP32 → drivers", "Encoder J1", "Encoder J2", "Encoder J3", "Finales J1", "Finales J2", "Finales J3",
           "Servo", "12 V y motores"]

PORTADA = f"""<section>
<h1>Cableado del SCARA por grupos</h1>
<h2>Cómo se hace cada grupo</h2>
<ol>
<li>USB desenchufado, convertidor y fuente de 12 V apagados.</li>
<li>Conectar solo los cables de ese grupo.</li>
<li>Con el polímetro en ohmios, comprobar que no hay corto entre la regleta +3V3 y la regleta GND (más de 1 kΩ).</li>
<li>Encender: primero USB y después el convertidor. Si algo se calienta o huele, apagar.</li>
<li>Medir las regletas y apuntar: 3,3 V entre 3,20 y 3,40 · 5 V entre 4,75 y 5,25.</li>
<li>Si sale mal, parar ahí: el fallo está en ese grupo.</li>
</ol>
<h2>Alimentación</h2>
<ul>
<li>Convertidor MB102: jack a 9 V con el positivo en el centro. Alimenta encoders, finales, lógica de drivers y servo.</li>
<li>ESP32: solo por USB. Su 3V3 no se conecta a nada; su GND va a la regleta GND.</li>
<li>Motores: fuente de 12 V directa a los drivers, solo en el grupo 12.</li>
</ul>
<h2>Cómo contar las patillas</h2>
<ul>
<li>ESP32: antena arriba y USB abajo. «Izq. 7» es la séptima de la izquierda empezando por la antena.</li>
<li>Driver 1: VM arriba a la izquierda. Driver 2: girado 180°, VM abajo a la derecha.</li>
</ul>
<h2>Medidas hechas el 08/12</h2>
<ul>
<li>ESP32 solo (grupo 0): 3V3 = 3,30 V · 5V = 4,77 V. Bien.</li>
<li>Convertidor a 9 V sin carga: 3,27 V y 4,97 V. Bien.</li>
</ul>
<h2>Registro</h2>
<table><tr><th>Grupo</th><th>Qué es</th><th>3,3 V</th><th>5 V</th><th>Bien</th></tr>
{"".join(f"<tr><td>{i}</td><td>{n}</td><td>{'3,30' if i == 0 else ''}</td><td>{'4,77' if i == 0 else ''}</td><td>{'✓' if i == 0 else ''}</td></tr>" for i, n in enumerate(NOMBRES))}
</table>
</section>"""

CSS = """<meta charset="utf-8"><style>
@page{size:A4 landscape;margin:6mm}
body{margin:0;font:10.5pt/1.3 "Segoe UI",Arial,sans-serif;color:#111}
section{break-after:page;height:196mm;overflow:hidden}
section:last-child{break-after:auto}
section:first-child{columns:2;column-gap:12mm;column-fill:auto}
h1{font-size:19pt;margin:0 0 3mm} h2{font-size:12pt;margin:4mm 0 1mm;color:#135e96;break-after:avoid}
ol,ul{margin:0;padding-left:6mm}
table{border-collapse:collapse;width:100%;break-inside:avoid}
td,th{border:0.3mm solid #999;padding:0.8mm 2mm;text-align:left}
img{display:block;margin:0 auto;max-width:100%;max-height:196mm}
</style>"""


def main():
    paginas = "".join(f'<section><img src="{(CARPETA / f"grupo_{i:02d}.png").as_uri()}"></section>' for i in range(len(NOMBRES)))
    fuente = CARPETA / "pdf_fuente.html"
    fuente.write_text(CSS + PORTADA + paginas, encoding="utf-8")
    P.to_pdf(fuente, DESTINO)
    fuente.unlink()
    print(DESTINO)


if __name__ == "__main__":
    main()
