"""Simulación de la tarea de apilado (planta nominal y perturbada)."""

import pytest

from sim.task_sim import run_task


@pytest.fixture(scope="module")
def nominal():
    return run_task()


def test_nominal_task_completes(nominal):
    assert nominal["ok"], nominal["error"]
    assert len(nominal["grips"]) == 7          # grip open + 3 × (close, open)
    assert nominal["keepout_samples"] == 0
    assert nominal["settle_timeouts"] == 0
    assert nominal["grip_err_max_mm"] < 3.0


def test_trajectory_recorded(nominal):
    assert len(nominal["t"]) == len(nominal["q"]) > 100
    assert nominal["cycle_s"] == pytest.approx(nominal["t"][-1], abs=0.1)
    # termina en 'park' (EJEMPLO en points.csv)
    assert nominal["q"][-1] == pytest.approx([175, 100, -30], abs=1.0)


def test_perturbed_plant_is_deterministic():
    a, b = run_task(seed=7), run_task(seed=7)
    assert a["ok"] and a["cycle_s"] == b["cycle_s"] and a["vs"] == b["vs"]


@pytest.mark.slow
def test_monte_carlo_small():
    from sim.task_sim import monte_carlo
    runs = monte_carlo(4)
    assert all(r["ok"] for r in runs)
