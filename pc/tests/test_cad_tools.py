"""Herramientas CAD: parser STEP con un ensamblaje sintético (cadquery) y mapa de eslabones.
Las pruebas con el STEP real del robot llevan la marca 'cad'."""

import numpy as np
import pytest

from tests.helpers import ROOT
from cad_tools import link_map
from cad_tools.step_parser import StepFile

cq = pytest.importorskip("cadquery")


@pytest.fixture(scope="module")
def synthetic_step(tmp_path_factory):
    path = tmp_path_factory.mktemp("step") / "sintetico.step"
    asm = cq.Assembly(name="Raiz")
    asm.add(cq.Workplane().box(10, 20, 30), name="Caja#1", loc=cq.Location(cq.Vector(100, 0, 0)))
    asm.add(cq.Workplane().cylinder(40, 5), name="Eje#1",
            loc=cq.Location(cq.Vector(0, 50, 10), cq.Vector(0, 0, 1), 90))
    asm.export(str(path))
    return path


def test_parse_units_and_tree(synthetic_step):
    s = StepFile(synthetic_step)
    assert s.length_unit_mm == pytest.approx(1.0)
    leaves = s.leaf_instances()
    assert len(leaves) == 2
    by = {l.path.split("/")[-1]: l for l in leaves}
    caja = next(v for k, v in by.items() if "Caja" in k)
    eje = next(v for k, v in by.items() if "Eje" in k)
    assert caja.transform[:3, 3] == pytest.approx([100, 0, 0], abs=1e-6)
    assert eje.transform[:3, 3] == pytest.approx([0, 50, 10], abs=1e-6)
    # rotación de 90° en Z: el eje x local pasa a y
    assert eje.transform[:3, 0] == pytest.approx([0, 1, 0], abs=1e-6)
    assert np.allclose(eje.transform[:3, :3] @ eje.transform[:3, :3].T, np.eye(3), atol=1e-9)


def test_find_assembly_prefers_most_parts(tmp_path, synthetic_step):
    """El ensamblaje con más piezas va primero aunque haya subconjuntos más recientes (p. ej. cad/Tapa_Base)."""
    import os
    import shutil

    from cad_tools.step_parser import find_assembly_step
    big = tmp_path / "robot.step"
    shutil.copy(synthetic_step, big)
    small = tmp_path / "sub" / "pieza.step"
    small.parent.mkdir()
    asm = cq.Assembly(name="Sub")
    asm.add(cq.Workplane().box(1, 1, 1), name="A#1")
    asm.export(str(small))
    os.utime(big, (1, 1))   # el grande es el más antiguo
    assert find_assembly_step(tmp_path)[0] == big.resolve()


def test_reference_assembly_is_explicit(tmp_path, synthetic_step, monkeypatch):
    """Referencia = ensamblaje final y fuente de diseño = As_Base_STEP.stp, aunque haya otro STEP con más piezas;
    SCARA_STEP / SCARA_SOURCE_STEP las cambian (D18)."""
    import shutil

    from cad_tools.step_parser import DESIGN_STEP, REFERENCE_STEP, design_source, reference_assembly

    def small(p):
        p.parent.mkdir(parents=True, exist_ok=True)
        asm = cq.Assembly(name="X")
        asm.add(cq.Workplane().box(1, 1, 1), name="A#1")
        asm.export(str(p), exportType="STEP")
        return p.resolve()

    src = small(tmp_path / DESIGN_STEP)
    other = tmp_path / "otro" / "grande.stp"
    other.parent.mkdir()
    shutil.copy(synthetic_step, other)
    monkeypatch.delenv("SCARA_STEP", raising=False)
    monkeypatch.delenv("SCARA_SOURCE_STEP", raising=False)
    assert reference_assembly(tmp_path) == src            # sin ensamblaje final, la referencia es el CAD original
    ref = small(tmp_path / REFERENCE_STEP)
    assert reference_assembly(tmp_path) == ref
    assert design_source(tmp_path) == src
    monkeypatch.setenv("SCARA_STEP", str(other))
    assert reference_assembly(tmp_path) == other.resolve()


def test_link_map_rules():
    assert link_map.classify("As/Base#1")["group"] == "base"
    assert link_map.classify("As/Codo#1")["group"] == "j2"
    assert link_map.classify("As/antebrazo #1")["group"] == "j3"
    assert link_map.classify("As/pinza_assembly/Servomotor#1")["group"] == "gripper"
    r = link_map.classify("As/PiezaDesconocida#1")
    assert r["group"] == "base" and r["confidence"] == "baja"
    m = link_map.build_link_map(["As/Base#1", "As/PiezaDesconocida#1"])
    assert m["ambiguous"] == ["As/PiezaDesconocida#1"]


@pytest.mark.cad
def test_real_assembly_all_parts_mapped():
    step = ROOT / "cad" / "As_Base_STEP.stp"
    if not step.exists():
        pytest.skip("sin STEP del ensamblaje")
    s = StepFile(step)
    leaves = s.leaf_instances()
    assert len(leaves) > 30
    m = link_map.build_link_map([l.path for l in leaves])
    groups = {v["group"] for v in m["parts"].values()}
    assert set(link_map.GROUPS) <= groups
