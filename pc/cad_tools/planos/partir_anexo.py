"""Parte el Anexo_Planos_SCARA.pdf actual en una página por hoja (_hojas_pdf/NNN.pdf + NNN.json) para que
`anexo.py --reanudar` solo regenere las hojas que faltan. Uso: python partir_anexo.py <dir_anexo> <hoja> <hoja> ...  (hojas a rehacer)"""
import json
import sys
from pathlib import Path

from pypdf import PdfReader, PdfWriter

out = Path(sys.argv[1])
rehacer = set(sys.argv[2:])
idx = json.loads((out / "indice.json").read_text(encoding="utf-8"))
planos = [p[0] for p in idx["planos"]]
esc = idx["escalas_piezas"]
r = PdfReader(str(out / "Anexo_Planos_SCARA.pdf"))
assert len(r.pages) == len(planos), (len(r.pages), len(planos))
hdir = out / "_hojas_pdf"
hdir.mkdir(exist_ok=True)
for page, num in zip(r.pages, planos):
    if num in rehacer:
        continue
    w = PdfWriter()
    w.add_page(page)
    with open(hdir / f"{num}.pdf", "wb") as fh:
        w.write(fh)
    (hdir / f"{num}.json").write_text(json.dumps({"escala": esc[num]}), encoding="utf-8")
print(f"{len(planos) - len(rehacer)} hojas conservadas; a rehacer: {' '.join(sorted(rehacer))}")
