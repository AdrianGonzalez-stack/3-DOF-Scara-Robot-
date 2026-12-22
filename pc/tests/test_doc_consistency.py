"""Documentation vs code consistency (phase 1 of the delivery, 08/11/2026).

Sources of truth (code): firmware/include/config.h, firmware/include/geometry.h (generated from the CAD),
firmware/src/Params.cpp and docs/PINOUT.md. The documents, the simulator plant and the deck must agree with them:
limit-switch polarity, pins, driver assignment, θ3 range, J3 ratio wording, PID gains and the numbers on the slides
(which must come from the generated tables, never typed by hand).
Historical session logs (docs/SESION_*.md, docs/pruebas/) are records of what happened and are not checked.
"""

import csv
import json
import re

import pytest
import yaml

from tests.helpers import ROOT

FW = ROOT / "firmware"
DOCS = ROOT / "docs"
DECK = DOCS / "presentacion"
TAB = ROOT / "informe" / "tablas"

# Current (non-historical) documents that describe the hardware
CURRENT_DOCS = ["README.md", "docs/RESUMEN_PARA_CHAT.md", "docs/INFORME_TECNICO.md", "docs/PINOUT.md",
                "docs/SEGURIDAD.md", "docs/CALIBRACION.md", "docs/PENDIENTES_HW.md", "docs/SIMULACION.md",
                "docs/presentacion/deck_sections.html", "docs/presentacion/deck_stations.js", "firmware/README.md",
                "docs/presentacion/presentacion.html", "informe/report/sections/05_sensors.tex"]
J3_RATIO_ES = "Relación de J3: 2,75 provisional (pestañas 44/16); 3,00 esperada (GT2 20/60). PENDING:t07"
J3_RATIO_EN = "J3 ratio: 2.75 provisional (flanges 44/16); 3.00 expected (GT2 20/60). PENDING:t07"


def read(rel):
    # Not every document is published in the repository (November deck, first report, working notes):
    # the checks on a missing file are skipped, not failed.
    if not (ROOT / rel).exists():
        pytest.skip(f"{rel} is not in this repository")
    return (ROOT / rel).read_text(encoding="utf-8")


def flat(text):
    """Collapses whitespace so that wrapped Markdown lines still match."""
    return re.sub(r"\s+", " ", text)


def _params_block(axis):
    text = read("firmware/src/Params.cpp")
    nxt = {"J1": "case J2:", "J2": "case J3:", "J3": "break;\n  }"}[axis]
    start = text.index(f"case {axis}:")
    return text[start:text.index(nxt, start)]


def params_gains():
    out = {}
    for ax in ("J1", "J2", "J3"):
        blk = _params_block(ax)
        out[ax.lower()] = tuple(float(re.search(rf"p\.{k} = ([-\d.]+)f", blk).group(1)) for k in ("kp", "ki", "kd"))
    return out


def table(name):
    if not (TAB / f"{name}.csv").exists():
        pytest.skip(f"informe/tablas/{name}.csv is not in this repository (python -m analysis.run_all)")
    with open(TAB / f"{name}.csv", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


# ---------------------------------------------------------------------------------------------------------------
# 1. Limit-switch polarity: active-low, a broken wire reads "not pressed"
# ---------------------------------------------------------------------------------------------------------------
def test_limit_polarity_code_and_plant():
    assert re.search(r"#define LIMIT_ACTIVE_LOW 1", read("firmware/include/config.h"))
    plant = yaml.safe_load(read("pc/config/plant.yaml"))
    assert plant["defaults"]["active_low"] == 1
    assert "bool activeLow = true;" in read("firmware/include/SimPlant.h")
    assert re.search(r"active_low: int = 1", read("pc/sim/plant.py"))


@pytest.mark.parametrize("rel", CURRENT_DOCS)
def test_no_doc_says_switches_are_normally_closed(rel):
    t = flat(read(rel)).lower()
    for bad in ("normally-closed", "normally closed", "finales de carrera nc", "loose wire reads as pressed",
                "suelto se lee como pulsado", "two per axis · nc"):
        assert bad not in t, f"{rel}: '{bad}'"


def test_safety_doc_says_broken_wire_not_detected():
    t = flat(read("docs/SEGURIDAD.md"))
    assert "un cable roto NO se detecta" in t and "no pulsado" in t
    assert "30 s" in t   # behaviour of J3 without switches (homing timeout)


# ---------------------------------------------------------------------------------------------------------------
# 2. Pins (config.h is the source; PINOUT.md is checked by test_coherence) and driver assignment
# ---------------------------------------------------------------------------------------------------------------
def _config_pins():
    text = read("firmware/include/config.h")
    block = text[text.index("AXIS_PINS[NUM_AXES]"):]
    return [list(map(int, r.split(","))) for r in re.findall(r"\{\s*(\d+(?:\s*,\s*\d+){7})\s*\}", block)[:3]]


@pytest.mark.parametrize("rel", ["firmware/README.md", "README.md"])
def test_firmware_readme_pin_table_matches_config(rel):
    rows = {}
    for line in read(rel).splitlines():
        m = re.match(r"^\|\s*(J[123])\s*\|(.*)$", line)
        if m:
            nums = [int(x) for x in re.findall(r"(?<![\w.])(\d+)(?![\w.])", m.group(2))][:8]
            rows[m.group(1)] = nums
    for i, ax in enumerate(("J1", "J2", "J3")):
        assert rows[ax][:7] == _config_pins()[i][:7], ax


def test_driver_assignment_everywhere():
    pin = read("docs/PINOUT.md")
    assert re.search(r"\|\s*J1\s*\|.*#1 canal A", pin)
    assert re.search(r"\|\s*J2\s*\|.*#1 canal B", pin)
    assert re.search(r"\|\s*J3\s*\|.*#2 canales A\+B", pin)
    plant = yaml.safe_load(read("pc/config/plant.yaml"))
    assert plant["axes"]["j3"]["ipeak"] == pytest.approx(6.4)        # two channels in parallel
    assert "ipeak" not in plant["axes"]["j2"]                         # one channel: inherits 3.2 A
    assert plant["defaults"]["ipeak"] == pytest.approx(3.2)
    sim = read("firmware/src/SimPlant.cpp")
    assert "c.ipeak = 6.4;" in sim and "z.ipeak" not in sim
    assert "J3 on driver 2, channels A+B in parallel" in read("docs/presentacion/deck_sections.html")


@pytest.mark.parametrize("rel", CURRENT_DOCS + ["pc/config/plant.yaml"])
def test_no_doc_puts_j2_on_two_channels(rel):
    t = flat(read(rel)).lower()
    for bad in ("j2 uses both channels", "j2 con dos canales", "j2: dos canales", "dos canales del tb6612 en paralelo # j2"):
        assert bad not in t, f"{rel}: '{bad}'"


# ---------------------------------------------------------------------------------------------------------------
# 3. θ3 range: geometry.h (exact CAD sweep) is the reference
# ---------------------------------------------------------------------------------------------------------------
def test_theta3_range_in_docs_matches_geometry_h():
    h = read("firmware/include/geometry.h")
    lo = float(re.search(r"GEOM_THETA3_MIN = ([-\d.]+);", h).group(1))
    hi = float(re.search(r"GEOM_THETA3_MAX = ([-\d.]+);", h).group(1))
    es = f"[{lo:.2f}°; +{hi:.2f}°]".replace(".", ",").replace("-", "−")
    for rel in ("docs/SEGURIDAD.md", "docs/PENDIENTES_HW.md", "docs/RESUMEN_PARA_CHAT.md", "docs/CALIBRACION.md"):
        assert es in read(rel), f"{rel}: falta {es}"


@pytest.mark.parametrize("rel", CURRENT_DOCS)
def test_no_stale_theta3_range(rel):
    t = read(rel)
    assert "[−121°, +119°]" not in t and "[-121, +119]" not in t, rel


def test_j3_example_homeoff_flagged_in_proposals():
    """homeoff j3 (EXAMPLE) is outside the CAD range: it must be listed in PROPUESTAS_FIRMWARE (P1)."""
    homeoff = float(re.search(r"p\.homeOff = ([-\d.]+)f", _params_block("J3")).group(1))
    lo = float(re.search(r"GEOM_THETA3_MIN = ([-\d.]+);", read("firmware/include/geometry.h")).group(1))
    if homeoff < lo:
        assert "## P1" in read("docs/PROPUESTAS_FIRMWARE.md")


# ---------------------------------------------------------------------------------------------------------------
# 4. J3 ratio and other nominal values: identical wording, tagged PENDING:t07
# ---------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("rel", ["docs/CALIBRACION.md", "docs/PENDIENTES_HW.md", "docs/RESUMEN_PARA_CHAT.md",
                                 "docs/SIMULACION.md", "docs/INFORME_TECNICO.md", "pc/config/plant.yaml"])
def test_j3_ratio_canonical_text_es(rel):
    assert J3_RATIO_ES in flat(read(rel)), rel


def test_j3_ratio_canonical_text_en():
    """English report (LaTeX: the marker is written \\PENDING{t07}) and deck use the canonical English wording."""
    tex_form = J3_RATIO_EN.replace("PENDING:t07", r"\PENDING{t07}")
    rep = ROOT / "informe" / "report"
    assert tex_form in read("informe/report/build_report.py")
    for p in sorted(rep.glob("*.md")) + sorted(rep.glob("sections/*.tex")) + sorted(rep.glob("annexes/*.tex")):
        t = flat(p.read_text(encoding="utf-8"))
        if "J3 ratio" in t:
            assert J3_RATIO_EN in t or tex_form in t, p.name
    t = flat(read("docs/presentacion/deck_sections.html"))
    if "J3 ratio" in t:
        assert J3_RATIO_EN in t


def test_nominal_hw_values_tagged_pending():
    plant = read("pc/config/plant.yaml")
    for key in ("gear_ratio:", "cpr:", "lead_mm:"):
        line = next(l for l in plant.splitlines() if l.strip().startswith(key))
        assert "PENDING:t07" in line, line


# ---------------------------------------------------------------------------------------------------------------
# 5. PID gains: documents quote the firmware defaults; the table and the deck come from the same run
# ---------------------------------------------------------------------------------------------------------------
def test_firmware_gains_quoted_correctly():
    g = params_gains()
    es = " · ".join(f"{ax.upper()} " + " / ".join(f"{v:g}".replace(".", ",") for v in g[ax]) for ax in ("j1", "j2", "j3"))
    for rel in ("docs/CALIBRACION.md", "docs/INFORME_TECNICO.md"):
        assert es in flat(read(rel)), f"{rel}: falta '{es}'"


def test_pid_table_firmware_row_is_params_cpp():
    g = params_gains()
    rows = {(r["axis"], r["method"]): r for r in table("pid_comparacion")}
    for ax, (kp, ki, kd) in g.items():
        r = rows[(ax, "firmware")]
        assert (float(r["kp"]), float(r["ki"]), float(r["kd"])) == pytest.approx((kp, ki, kd), rel=1e-3)
    assert {r["method"] for r in rows.values()} >= {"manual", "simc", "zn", "itae", "firmware"}


def test_deck_pid_curves_from_table():
    js = read("docs/presentacion/deck/deck_data.js")
    data = json.loads(js[js.index("=") + 1:].rstrip().rstrip(";"))
    rows = {(r["axis"], r["method"]): r for r in table("pid_comparacion")}
    for cv in data["pid"]["j1"]:
        r = rows[("j1", cv["metodo"])]
        assert (cv["kp"], cv["ki"], cv["kd"]) == pytest.approx((float(r["kp"]), float(r["ki"]), float(r["kd"])))
        assert cv["itae"] == pytest.approx(float(r["ITAE"]))


# ---------------------------------------------------------------------------------------------------------------
# 6. Numbers on the slides come from the generated tables; synthetic data and "MET" homing are gone
# ---------------------------------------------------------------------------------------------------------------
def test_deck_numbers_from_tables():
    html = read("docs/presentacion/presentacion.html")
    assert not re.search(r"\{\{[A-Z_0-9]+\}\}", html), "unfilled {{PLACEHOLDER}} in the built deck"
    ident = {r["axis"]: r for r in table("identificacion_motores")}
    traj = {r["move"]: r for r in table("trayectorias")}
    assert f"K = {float(ident['j1']['K_units_s_per_duty']):.0f} °/s" in html
    assert f"{float(traj['movej']['duration_s']):.1f} s · strays {float(traj['movej']['line_dev_ref_max_mm']):.1f} mm" in html
    assert f"{float(traj['movel']['duration_s']):.1f} s · {float(traj['movel']['line_dev_sim_max_mm']):.1f} mm" in html
    src = read("docs/presentacion/deck_sections.html")
    for typed in ("525 °/s", "28.8 mm", "13.2 s", "200.00", "184.98", "246.6", "383,000", "554"):
        assert typed not in src, typed
    geom = yaml.safe_load(read("pc/config/geometry.yaml"))
    assert f"L1 = {geom['L1']:.2f} mm · L3 = {geom['L3']:.2f} mm" in html
    z = {(r["duty"], r["dir"]): r for r in table("z_ciclo")}
    assert f"{float(z[('0.95', 'down')]['full_stroke_s']):.0f}–{float(z[('0.35', 'up')]['full_stroke_s']):.0f} s" in html
    mc = {r["metric"]: r["value"] for r in table("montecarlo_tarea")}
    assert f'data-count="{round(float(mc["cycle_mean_s"]))}"' in html


def test_deck_has_nine_main_slides_and_a_backup():
    js = read("docs/presentacion/deck_stations.js")
    main = re.findall(r'"(\w+)"', re.search(r"const MAIN = \[([^\]]*)\]", js).group(1))
    backup = re.findall(r'"(\w+)"', re.search(r"const BACKUP = \[([^\]]*)\]", js).group(1))
    assert main == ["title", "task", "design", "hardware", "architecture", "homing", "pid", "demo", "close"]
    assert backup and not set(main) & set(backup)
    keys = re.findall(r'data-k="(\w+)"', read("docs/presentacion/deck_sections.html"))
    assert keys == main + backup
    html = read("docs/presentacion/presentacion.html")
    assert 'k === "b" || k === "B"' in html, "backup appendix must be reachable with the B key"
    assert html.count("<section class=\"st") == len(keys)


def test_synthetic_tables_not_used():
    for rel in ("docs/presentacion/deck_sections.html", "docs/INFORME_TECNICO.md"):
        t = read(rel)
        assert "0,063" not in t and "0.063" not in t and "homing_repetibilidad.png" not in t and "iso9283.png" not in t
    assert "PENDING:t06" in read("docs/INFORME_TECNICO.md") and "PENDING:t10" in read("docs/INFORME_TECNICO.md")


def test_plant_z_speed_matches_real_t12_table():
    """plant.yaml keeps the REAL Z speed (counts/s) exactly as measured by t12 (informe/tablas/z_ciclo.csv)."""
    if not (TAB / "z_ciclo.csv").exists():
        pytest.skip("z_ciclo.csv not generated (run build_results)")
    z = yaml.safe_load(read("pc/config/plant.yaml"))["z_medida_t12"]["cps_por_duty"]
    for r in table("z_ciclo"):
        d, key = float(r["duty"]), {"up": "sube", "down": "baja"}[r["dir"]]
        assert z[d][key] == pytest.approx(float(r["mean_cps"]), abs=1), (d, key)
        assert r["source"] == "REAL"


def test_homing_not_marked_met():
    row = next(l for l in read("docs/presentacion/deck_sections.html").splitlines() if "Homing with relative sensors" in l)
    assert "PENDING:t06" in row and ">MET<" not in row          # marked with the test that validates it
