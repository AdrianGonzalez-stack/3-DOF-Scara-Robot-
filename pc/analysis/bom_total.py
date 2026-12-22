"""BOM total vs the 180 EUR budget, from docs/BOM.csv (hand-edited; separator ';').

    python -m analysis.bom_total            # summary + informe/tablas/bom_total.csv + docs/BOM_PRECIOS_PENDIENTES.md
    python -m analysis.bom_total --write    # also fills the total_eur column of BOM.csv where the price is known

Rules:
- A price is a number (comma or dot as decimal separator). "PENDING:price" means not given yet: the total is then
  a LOWER BOUND and the budget status is PENDING:price (never "within budget" while prices are missing).
- dentro_presupuesto = "si" counts towards the 180 EUR; "no" (lab-provided, 0 EUR: tell the professor) does not;
  "PENDING:status" is counted as "si" (conservative) and listed for confirmation.
"""

from __future__ import annotations

import argparse
import csv
import io
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BOM = ROOT / "docs" / "BOM.csv"
OUT_CSV = ROOT / "informe" / "tablas" / "bom_total.csv"
OUT_MD = ROOT / "docs" / "BOM_PRECIOS_PENDIENTES.md"
BUDGET = 180.0


def _num(s: str) -> float | None:
    m = re.match(r"^\s*([0-9]+(?:[.,][0-9]+)?)", str(s))
    return float(m.group(1).replace(",", ".")) if m else None


def read_bom(path: Path = BOM) -> tuple[list[str], list[dict]]:
    text = path.read_text(encoding="utf-8")
    r = csv.DictReader(io.StringIO(text), delimiter=";")
    return r.fieldnames, list(r)


def summarize(rows: list[dict]) -> dict:
    known, pending, lab, unsure = 0.0, [], [], []
    for r in rows:
        qty, price = _num(r["cantidad"]), _num(r["precio_unitario_eur"])
        inside = r["dentro_presupuesto"].strip().lower()
        if inside == "no":
            lab.append(r)
            continue
        if inside.startswith("pending"):
            unsure.append(r)
        if price is None or qty is None:
            pending.append(r)
        else:
            known += qty * price
    status = "PENDING:price" if pending else ("OVER" if known > BUDGET else "WITHIN")
    return {"total_known_eur": round(known, 2), "rows": len(rows), "rows_priced": len(rows) - len(pending) - len(lab),
            "rows_pending_price": len(pending), "rows_lab_zero": len(lab), "rows_status_unconfirmed": len(unsure),
            "budget_eur": BUDGET, "status": status, "_pending": pending, "_lab": lab, "_unsure": unsure}


def write_outputs(s: dict) -> None:
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_CSV, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("metric,value\n")
        for k, v in s.items():
            if not k.startswith("_"):
                fh.write(f"{k},{v}\n")
    lines = ["# BOM: precios y estados que faltan",
             "",
             "Generado por `pc/analysis/bom_total.py` a partir de `docs/BOM.csv`. **No se ha inventado ningún precio**:",
             "en la carpeta no hay importes ni enlaces de compra. Rellena `precio_unitario_eur`, `proveedor`, `enlace` y `estado`",
             "en `docs/BOM.csv` y vuelve a ejecutar `python -m analysis.bom_total --write`.",
             "",
             f"**Total conocido: {s['total_known_eur']:.2f} € de {BUDGET:.0f} €. Estado: {s['status']}**",
             f"({s['rows_pending_price']} filas sin precio de {s['rows']}).",
             "",
             "## 1. Precios que tienes que darme",
             "",
             "| Ref | Componente | Cantidad | Estado actual |",
             "|---|---|---|---|"]
    lines += [f"| {r['ref']} | {r['componente']} | {r['cantidad']} | {r['estado']} |" for r in s["_pending"]]
    lines += ["",
              "## 2. Posible material del laboratorio (a 0 €): confirmar y avisar al profesor",
              "",
              "Hoy no hay ninguno confirmado como aportado por el laboratorio. Estos son **candidatos** (por el contexto de la",
              "carpeta, no por un dato). Si lo son, pon `dentro_presupuesto` = `no` y `estado` = «aportado por el laboratorio», y",
              "**díselo al profesor**, porque cuentan como gratis en el presupuesto:",
              "",
              "| Ref | Componente | Por qué es candidato |",
              "|---|---|---|"]
    lines += [f"| {r['ref']} | {r['componente']} | {r['estado']} |" for r in s["_unsure"]]
    if s["_lab"]:
        lines += ["", "## 3. Ya marcados como del laboratorio (0 €)", ""]
        lines += [f"- {r['ref']} {r['componente']}" for r in s["_lab"]]
    lines += ["", "## Notas", "",
              "- Rodamientos 22 × 8 (608): **5**, no 3. El STEP original tiene 3 (husillo y eje de J3) y el tensor v2 de J3",
              "  (D20) añade 2 (`cad/Ensamblaje_Final/catalogo.json`). `BOM.md` decía 3 por estar desfasado.",
              "- La tornillería sale del ensamblaje final (`tornilleria.py` sobre los agujeros reales): son cantidades de",
              "  diseño; hay que contarlas en el montaje. Las marcadas «por comprar» son las que `PENDIENTES_HW.md` §3 da por",
              "  faltantes.",
              "- Las escuadras de los motores se suministran con el JGB37-520 (`BOM.md`): no tienen fila propia.",
              ""]
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")


def write_totals(fields: list[str], rows: list[dict], path: Path = BOM) -> None:
    for r in rows:
        qty, price = _num(r["cantidad"]), _num(r["precio_unitario_eur"])
        if qty is not None and price is not None:
            r["total_eur"] = f"{qty * price:.2f}".replace(".", ",")
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields, delimiter=";", lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    path.write_text(buf.getvalue(), encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write", action="store_true", help="fill total_eur in docs/BOM.csv where the price is known")
    a = ap.parse_args(argv)
    fields, rows = read_bom()
    s = summarize(rows)
    if a.write:
        write_totals(fields, rows)
    write_outputs(s)
    print(f"BOM: {s['rows']} rows · priced {s['rows_priced']} · pending price {s['rows_pending_price']} · "
          f"lab (0 EUR) {s['rows_lab_zero']} · status unconfirmed {s['rows_status_unconfirmed']}")
    print(f"Known total: {s['total_known_eur']:.2f} EUR of {BUDGET:.0f} EUR -> {s['status']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
