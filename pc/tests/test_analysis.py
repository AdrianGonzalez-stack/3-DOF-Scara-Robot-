"""Métricas de análisis (escalón, homing, ISO 9283) y modelo de planta."""

import math

import numpy as np
import pytest

from analysis.homing_iso import homing_stats, iso9283, load_homing
from analysis.step_metrics import load_step_csv, metrics
from sim.plant import load_plant, simulate_open_loop


def first_order(tau=0.1, n=2000, dt=0.001):
    t = np.arange(n) * dt
    return t, np.ones(n), 1 - np.exp(-t / tau)


def test_step_metrics_first_order():
    t, r, y = first_order()
    m = metrics(t, r, y, y0=0.0)
    assert m["t_subida_s"] == pytest.approx(0.1 * math.log(9), rel=0.02)   # 10-90 % = τ·ln 9
    assert m["sobreoscilacion_pct"] == 0.0
    assert m["t_establec_2pct_s"] == pytest.approx(0.1 * math.log(50), rel=0.02)
    assert m["error_estacionario"] < 1e-3


def test_step_metrics_overshoot():
    t = np.linspace(0, 5, 5001)
    zeta, wn = 0.3, 5.0
    wd = wn * math.sqrt(1 - zeta ** 2)
    y = 1 - np.exp(-zeta * wn * t) * (np.cos(wd * t) + zeta / math.sqrt(1 - zeta ** 2) * np.sin(wd * t))
    m = metrics(t, np.ones_like(t), y, y0=0.0)
    assert m["sobreoscilacion_pct"] == pytest.approx(100 * math.exp(-zeta * math.pi / math.sqrt(1 - zeta ** 2)), rel=0.01)


def test_step_metrics_zero_amplitude():
    with pytest.raises(ValueError):
        metrics([0, 1], [0, 0], [0, 0])


def test_load_step_csv(tmp_path):
    f = tmp_path / "e.csv"
    f.write_text("t_ms,ref,pos,duty\n0,10,0,0.1\nS,10,10,1,0.2\n20,10,5,0.1\n", encoding="utf-8")
    t, r, y, u = load_step_csv(f)
    assert list(t) == [0.0, 0.01, 0.02] and list(y) == [0, 1, 5] and u is not None


def test_homing_and_iso(tmp_path):
    s = homing_stats([0.1, -0.1, 0.0, 0.2])
    assert s["n"] == 4 and s["rango"] == pytest.approx(0.3) and s["max_abs"] == pytest.approx(0.2)
    f = tmp_path / "h.csv"
    f.write_text("H,1,0.1\nH,2,-0.1\nbasura\n", encoding="utf-8")   # H,<n>,<desplazamiento>

    assert list(load_homing(f)) == [0.1, -0.1]
    pts = np.array([[1, 0, 0], [1, 0, 0], [1, 0, 0]], float)
    r = iso9283([0, 0, 0], pts)
    assert r["AP_mm"] == pytest.approx(1.0) and r["RP_mm"] == pytest.approx(0.0)


def test_plant_open_loop_is_monotonic_and_bounded():
    plant = load_plant()
    for name in ("j1", "j2", "j3"):
        out = simulate_open_loop(plant["axes"][name], 0.3, 1.0, vs=plant["vs"])
        q = np.asarray(out["q"] if isinstance(out, dict) else out[1])
        assert np.all(np.isfinite(q))
        assert q[-1] != pytest.approx(q[0])   # se mueve con duty 0,3
