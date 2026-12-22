"""BOM total script and BOM content (docs/BOM.csv)."""

import pytest

from analysis import bom_total as bt


def test_summary_pending_until_all_prices(tmp_path):
    p = tmp_path / "bom.csv"
    head = "componente;cantidad;precio_unitario_eur;total_eur;proveedor;enlace;estado;dentro_presupuesto;ref\n"
    p.write_text(head + "A;2;10,5;;x;y;comprado;si;E1\nB;1 lote;PENDING:price;;;;;si;E2\nC;1;0;;lab;;lab;no;E3\n",
                 encoding="utf-8")
    fields, rows = bt.read_bom(p)
    s = bt.summarize(rows)
    assert s["total_known_eur"] == pytest.approx(21.0)
    assert s["status"] == "PENDING:price" and s["rows_pending_price"] == 1 and s["rows_lab_zero"] == 1
    rows[1]["precio_unitario_eur"] = "200"
    assert bt.summarize(rows)["status"] == "OVER"
    bt.write_totals(fields, rows, p)
    assert "21,00" in p.read_text(encoding="utf-8")


def test_project_bom_has_no_invented_prices_and_five_608_bearings():
    _, rows = bt.read_bom()
    for r in rows:
        assert r["precio_unitario_eur"] == "PENDING:price" or bt._num(r["precio_unitario_eur"]) is not None, r["ref"]
    rod = next(r for r in rows if r["componente"].startswith("Rodamiento 608"))
    assert rod["cantidad"] == "5"
