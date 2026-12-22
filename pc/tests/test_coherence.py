"""Coherencia entre fuentes duplicadas: config.h ↔ PINOUT.md, geometry.h ↔ geometry.yaml ↔ medidas_cad.json,
Params.cpp ↔ simulador Python, kinematics_cases.json ↔ kinematics_cases.h."""

import json
import re

import pytest
import yaml

from tests.helpers import DATA, ROOT
from sim import fake_robot

FW = ROOT / "firmware"
FORBIDDEN = {0, 1, 3, 12}
INPUT_ONLY = {34, 35, 36, 39}
COLS = ("pwm", "in1", "in2", "encA", "encB", "limMin", "limMax", "ledc")


def read(p):
    return p.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def config_pins():
    text = read(FW / "include" / "config.h")
    block = text[text.index("AXIS_PINS[NUM_AXES]"):]
    rows = re.findall(r"\{\s*(\d+(?:\s*,\s*\d+){7})\s*\}", block)[:3]
    axes = [dict(zip(COLS, map(int, r.split(",")))) for r in rows]
    grip = int(re.search(r"GRIPPER_PIN\s*=\s*(\d+)", text).group(1))
    grip_ch = int(re.search(r"GRIPPER_LEDC_CH\s*=\s*(\d+)", text).group(1))
    return axes, grip, grip_ch


@pytest.fixture(scope="module")
def pinout_md():
    axes = {}
    grip = None
    for line in read(ROOT / "docs" / "PINOUT.md").splitlines():
        m = re.match(r"^\|\s*(J[123])\s*\|((?:\s*\d+\s*\|){8})", line)
        if m:
            axes[m.group(1)] = dict(zip(COLS, map(int, re.findall(r"\d+", m.group(2)))))
        m = re.match(r"^\|\s*GRIPPER\s*\|\s*(\d+)\s*\|\s*(\d+)\s*\|", line)
        if m:
            grip = (int(m.group(1)), int(m.group(2)))
    return [axes["J1"], axes["J2"], axes["J3"]], grip


def test_pins_match_pinout(config_pins, pinout_md):
    axes, grip, grip_ch = config_pins
    md_axes, md_grip = pinout_md
    assert axes == md_axes
    assert (grip, grip_ch) == md_grip


def test_pins_rules(config_pins):
    axes, grip, _ = config_pins
    gpios = [a[k] for a in axes for k in COLS if k != "ledc"] + [grip]
    assert len(gpios) == len(set(gpios)), "GPIO repetido"
    assert not FORBIDDEN & set(gpios)
    outputs = [a[k] for a in axes for k in ("pwm", "in1", "in2")] + [grip]
    assert not INPUT_ONLY & set(outputs), "salida en un pin solo de entrada"
    # Finales con pull-up interno: no pueden ir en pines solo de entrada
    assert not INPUT_ONLY & {a[k] for a in axes for k in ("limMin", "limMax")}


def test_j1_limit_switches_as_documented(config_pins):
    axes, _, _ = config_pins
    assert (axes[0]["limMin"], axes[0]["limMax"]) == (23, 22)   # J1 inicio = home, J1 fin


def test_j3_limit_switches_as_measured(config_pins):
    axes, _, _ = config_pins
    # Medido el 08/12/2026, tras recablear, llevando J3 con el motor al extremo horario: el límite horario
    # (J3 inicio = MIN = home) entra por el GPIO 18 y el antihorario (J3 fin = MAX, θ3 positivo) por el 13
    assert (axes[2]["limMin"], axes[2]["limMax"]) == (18, 13)


def _geometry_h():
    out = {}
    for m in re.finditer(r"constexpr double (\w+) = ([^;]+);\s*//[^\[\n]*\[(\w+)\]", read(FW / "include" / "geometry.h")):
        out[m.group(3)] = (m.group(1), eval(m.group(2), {"__builtins__": {}}))  # noqa: S307 - literales del .h
    return out


def _yaml_keys():
    out = {}
    text = read(ROOT / "pc" / "config" / "geometry.yaml")
    for m in re.finditer(r"^(\w+):\s*([-\d.]+)\s*#\s*\[(\w+)\]", text, re.M):
        out[m.group(3)] = (m.group(1), float(m.group(2)))
    return out


def _medidas():
    d = json.loads(read(ROOT / "docs" / "cad" / "medidas_cad.json"))
    return {r["key"]: r["valor"] for r in d["rows"] if isinstance(r.get("valor"), (int, float))}


def test_geometry_h_matches_yaml():
    h, y = _geometry_h(), _yaml_keys()
    common = set(h) & set(y)
    assert {"L1", "L3", "tcp_z_at_d2_0", "keep_z", "theta3_geom_min"} <= common
    for k in common:
        assert h[k][1] == pytest.approx(y[k][1], abs=1e-3), k


def test_yaml_matches_medidas_cad():
    y, m = _yaml_keys(), _medidas()
    common = set(y) & set(m)
    assert len(common) >= 15
    for k in common:
        assert y[k][1] == pytest.approx(m[k], abs=1e-3), k


def test_hw_constants_match_yaml():
    h = read(FW / "include" / "geometry.h")
    y = yaml.safe_load(read(ROOT / "pc" / "config" / "geometry.yaml"))
    for c, k in (("HW_ENCODER_CPR", "encoder_cpr"), ("HW_GEARBOX_RATIO", "gearbox_ratio"), ("HW_SCREW_LEAD", "screw_lead")):
        assert float(re.search(rf"{c} = ([\d.]+)", h).group(1)) == pytest.approx(y[k])


def _params_cpp():
    text = read(FW / "src" / "Params.cpp")
    out = {}
    for name, nxt in (("J1", "case J2"), ("J2", "case J3"), ("J3", "break;\n  }")):
        start = text.index(f"case {name}:")
        blk = text[start:text.index(nxt, start)]
        d = {}
        for key, pat in (("kp", r"p\.kp = ([-\d.]+)f"), ("ki", r"p\.ki = ([-\d.]+)f"), ("kd", r"p\.kd = ([-\d.]+)f"),
                         ("db", r"p\.deadband = ([-\d.]+)f"), ("vmax", r"p\.vmax = ([-\d.]+)f"),
                         ("amax", r"p\.amax = ([-\d.]+)f"), ("homeoff", r"p\.homeOff = ([-\d.]+)f"),
                         ("softmin", r"p\.softMin = ([-\d.]+)f")):
            m = re.search(pat, blk)
            if m:
                d[key] = float(m.group(1))
        m = re.search(r"p\.softMax = ([-\d.]+)f", blk)
        if m:
            d["softmax"] = float(m.group(1))
        out[name.lower()] = d
    return out


def test_params_cpp_match_python_simulator():
    cpp = _params_cpp()
    for ax, d in cpp.items():
        assert len(d) >= (5 if ax == "j1" else 7), (ax, d)   # J1: homeoff y límites salen de geometry.h
        for k, v in d.items():
            assert fake_robot.DEFAULTS[ax][k] == pytest.approx(v, rel=1e-6), (ax, k)


def _geom_const(name):
    return float(re.search(rf"constexpr double {name} = ([-\d.]+);", read(FW / "include" / "geometry.h")).group(1))


def test_j1_window_from_lid():
    """Ventana de J1 entre los finales de la tapa (D17): tapa ↔ geometry.h ↔ yaml ↔ Params.cpp ↔ simuladores."""
    home, end, margin = (_geom_const(c) for c in ("GEOM_J1_SW_HOME", "GEOM_J1_SW_END", "GEOM_J1_SW_MARGIN"))
    y = yaml.safe_load(read(ROOT / "pc" / "config" / "geometry.yaml"))
    assert (y["j1_sw_home"], y["j1_sw_end"], y["j1_sw_margin"]) == pytest.approx((home, end, margin))
    assert y["joint_limits"]["j1"] == pytest.approx([home + margin, end - margin])
    # Conmutación con los finales centrados (ajuste 0°) en el diseño de la tapa
    fin = json.loads(read(ROOT / "docs" / "cad" / "tapa_base" / "resultados.json"))["accionamiento"]["finales"]
    centred = [f for f in fin if f["ajuste_deg"] == 0.0]
    assert len(centred) == 2
    assert centred[0]["theta1_conmuta_deg"][1] == pytest.approx(home, abs=0.06)          # HOME, bajando θ1
    assert centred[1]["theta1_conmuta_deg"][0] % 360.0 == pytest.approx(end, abs=0.06)   # FIN, subiendo θ1
    # El firmware toma homeoff, recorrido y límites de esas constantes
    blk = read(FW / "src" / "Params.cpp")
    blk = blk[blk.index("case J1:"):blk.index("case J2:")]
    for pat in (r"p\.homeOff = static_cast<float>\(GEOM_J1_SW_HOME\)",
                r"p\.softMin = static_cast<float>\(GEOM_J1_SW_HOME \+ GEOM_J1_SW_MARGIN\)",
                r"p\.softMax = static_cast<float>\(GEOM_J1_SW_END - GEOM_J1_SW_MARGIN\)"):
        assert re.search(pat, blk), pat
    d = fake_robot.DEFAULTS["j1"]
    assert (d["homeoff"], d["softmin"], d["softmax"]) == pytest.approx((home, home + margin, end - margin))
    # Plantas simuladas: los finales están donde los pone la tapa
    plant = yaml.safe_load(read(ROOT / "pc" / "config" / "plant.yaml"))["axes"]["j1"]
    assert (plant["sw_min"], plant["sw_max"]) == pytest.approx((home, end))
    assert home + margin < plant["q0"] < end - margin
    sim = read(FW / "src" / "SimPlant.cpp")
    assert "a.swMin = GEOM_J1_SW_HOME;" in sim and "a.swMax = GEOM_J1_SW_END;" in sim


def test_home_safe_pose_inside_window(geo):
    text = read(FW / "src" / "Params.cpp")
    q1 = float(re.search(r"g\.homeSafeQ1 = ([-\d.]+)f", text).group(1))
    q3 = float(re.search(r"g\.homeSafeQ3 = ([-\d.]+)f", text).group(1))
    assert (fake_robot.GEOM_DEFAULTS["homesafe"], fake_robot.GEOM_DEFAULTS["homesafe3"]) == pytest.approx((q1, q3))
    lo, hi = geo.lims()[0]
    assert lo <= q1 <= hi
    from robotctl import kinematics as kn
    for d2 in (0.0, geo.lims()[1][0]):   # Z baja en esta postura durante home all
        assert not kn.in_keepout(geo, *kn.fk(geo, q1, d2, q3)[:3])


def test_example_points_inside_limits(geo):
    from robotctl.points import parse_csv
    for p in parse_csv(read(FW / "data" / "points.csv")):
        for v, (lo, hi) in zip((p.j1, p.j2, p.j3), geo.lims()):
            assert lo <= v <= hi, p


def test_python_limits_match_yaml(geo):
    for i, ax in enumerate(("j1", "j2", "j3")):
        lo, hi = geo.lims()[i]
        assert (fake_robot.DEFAULTS[ax]["softmin"], fake_robot.DEFAULTS[ax]["softmax"]) == pytest.approx((lo, hi))


def test_j3_limits_inside_cad(geo):
    y = yaml.safe_load(read(ROOT / "pc" / "config" / "geometry.yaml"))
    lo, hi = y["joint_limits"]["j3"]
    assert y["theta3_min"] <= lo < hi <= y["theta3_max"]
    assert y["joint_limits"]["j2"][0] >= y["d2_min_safe"]


def test_kinematics_cases_header_in_sync():
    cases = json.loads(read(DATA / "kinematics_cases.json"))
    h = read(FW / "test" / "test_kinematics" / "kinematics_cases.h")
    for key, name in (("L1", "CASES_L1"), ("L3", "CASES_L3"), ("z0", "CASES_Z0")):
        assert float(re.search(rf"{name} = ([-\d.e]+);", h).group(1)) == pytest.approx(cases["geometry"][key])
    fk_block = h[h.index("FK_CASES[]"):]
    fk_block = fk_block[:fk_block.index("};")]
    assert fk_block.count("{{") == len(cases["fk"])
    for c in cases["fk"][:5]:
        assert repr(float(c["p"][0])).rstrip("0").rstrip(".") in fk_block or str(c["p"][0]) in fk_block
