"""Readers of the real test data and the delivery gate. All inputs are small TEST FIXTURES written to tmp_path
(they are not robot data and never go to datos/raw/)."""

import json

import numpy as np

from analysis import check_final, real_data as rd

SEND_PREFIX = "17:20:01 <<< "


def _write(p, text):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def test_parse_step_takes_last_block_and_its_gains(tmp_path):
    lines = ["# j1 pid 0.03 0.02 0.004"]
    lines += [f"S,{t},0.0000,{min(t / 100, 1) * 10:.4f},0.1" for t in range(0, 200, 10)]
    lines += ["# j1 pid 0.0612 0.0419 0.00379"]
    lines += [f"S,{t},10.0000,{min(t / 50, 1) * 10:.4f},0.2" for t in range(0, 300, 10)]
    p = _write(tmp_path / "t08_j1_itae.log", "\n".join(SEND_PREFIX + ln for ln in lines) + "\n")
    s = rd.parse_step(p)
    assert s["gains"] == (0.0612, 0.0419, 0.00379)
    assert len(s["t"]) == 30 and s["t"][0] == 0.0
    assert rd.step_target(s) == (0.0, 10.0)


def test_parse_step_csv_from_tune(tmp_path):
    p = _write(tmp_path / "20261115_tune_j2.csv", "t_ms,ref,pos,duty\n0,5,0,0.3\n10,5,1,0.3\n20,5,2,0.2\n")
    s = rd.parse_step(p)
    assert np.allclose(s["pos"], [0, 1, 2]) and s["gains"] is None


def test_homing_legs_cal_and_cpr(tmp_path):
    h = _write(tmp_path / "t06_j3.log", "H,1,0.012\nH,2,-0.020\n# texto\nH,3,0.004\n")
    assert rd.parse_homing(h) == [0.012, -0.020, 0.004]
    legs = _write(tmp_path / "x.log", SEND_PREFIX + "TRAMO,2,sube,pwm=0.95,ms=65329,cuentas=383811,media=5875 c/s,"
                  "pico=6101 c/s,~383.8 mm,~5.88 mm/s\n")
    lg = rd.parse_legs(legs)
    assert lg[0]["dir"] == "up" and lg[0]["mean_cps"] == 5875 and lg[0]["counts"] == 383811
    cal = _write(tmp_path / "t07_j1.log", "# PASS cal_j1 cpu=11.234 R=29.87 encdir=-1\n")
    assert rd.parse_cal(cal)[0] == {"axis": "j1", "cpu": 11.234, "gear_equiv": 29.87, "encdir": -1, "file": str(cal)}
    cpr = _write(tmp_path / "t02_j2.log", "# j2: 1320.5 cuentas por vuelta del eje de salida del motor -> reducción ≈ 30.01\n")
    assert rd.parse_counts_per_rev(cpr)[0]["counts_per_output_rev"] == 1320.5


def test_discover_and_z_speed(tmp_path):
    _write(tmp_path / "2026-11-15_J1" / "t08_j1_itae.log", "S,0,1,0,0\nS,10,1,1,0\n")
    _write(tmp_path / "2026-11-15_J1" / "t06_j1.log", "H,1,0.1\n")
    _write(tmp_path / "2026-11-15_J2" / "medidas.yaml", "z_recorrido_mm: 241.5\ntarea:\n  cubos_apilados: 3\n")
    _write(tmp_path / "2026-11-15_J2" / "t12.log", "TRAMO,1,baja,pwm=0.35,ms=1000,cuentas=2000,media=2000 c/s,pico=2100 c/s\n"
           "TRAMO,2,sube,pwm=0.35,ms=1000,cuentas=1800,media=1800 c/s,pico=1900 c/s\n")
    f = rd.discover(tmp_path)
    assert "itae" in f["t08"]["j1"] and f["t06"]["j1"]
    assert f["medidas"]["z_recorrido_mm"] == 241.5 and f["medidas"]["tarea"]["cubos_apilados"] == 3
    z = {(s["duty"], s["dir"]): s for s in rd.z_speed_by_duty(f["legs"])}
    assert z[(0.35, "up")]["mean_cps"] == 1800 and z[(0.35, "down")]["full_stroke_s"] == 1.0


def _gate_files(tmp_path, report_md, deck_html, pid_source="SIMULATION", manifest=None, built=True):
    rep = tmp_path / "report"
    _write(rep / "report.md", report_md)
    if built:
        _write(rep / "build" / "Report.pdf", "%PDF-1.4\n%%EOF\n")
    deck = _write(tmp_path / "presentacion.html", deck_html)
    js = _write(tmp_path / "deck_data.js", "window.DECK_DATA = " + json.dumps(
        {"pid_source": {"j1": pid_source}, "task_source": pid_source}) + ";\n")
    man = _write(tmp_path / "manifest.json", json.dumps(manifest or {}))
    return dict(report_dir=rep, deck_html=deck, deck_js=js, manifest=man)


def test_check_final_flags_pending_simulation_and_placeholders(tmp_path):
    files = _gate_files(tmp_path, "Gear ratio PENDING:t07\n![x](../figuras/pid_comparacion_j1.png)\nAuthors: [Authors]\n",
                        '<section><span class="tag sim">Simulation</span> [Presentation date]</section>'
                        "<script>var s='PENDING:t99';</script>",
                        manifest={"pid_comparacion_j1": {"source": "SIMULATION"}})
    issues = check_final.check(**files)
    text = "\n".join(issues)
    assert "PENDING:t07" in text and "PENDING:t99" not in text        # code inside <script> is not visible
    assert "pid_comparacion_j1.png is SIMULATION" in text
    assert "visible 'Simulation' tag" in text and "[Presentation date]" in text and "[Authors]" in text
    assert "PID curves of j1 are SIMULATION" in text


def test_check_final_reads_report_figure_tokens(tmp_path):
    files = _gate_files(tmp_path, "{{FIGS:pid_comparacion_j1,build:robot_iso@50,../../docs/cad/x.png|caption}}\n"
                                  "{{FIG:z_ciclo@60|caption}}\n", "<section>ok</section>", pid_source="REAL",
                        manifest={"pid_comparacion_j1": {"source": "SIMULATION"}, "z_ciclo": {"source": "REAL"}})
    issues = check_final.check(**files)
    assert issues == ["report: figure pid_comparacion_j1.png is SIMULATION"]


def test_check_final_passes_when_everything_is_real(tmp_path):
    files = _gate_files(tmp_path, "All measured.\n![x](../figuras/pid_comparacion_j1.png)\n", "<section>Ready</section>",
                        pid_source="REAL", manifest={"pid_comparacion_j1": {"source": "REAL"}})
    assert check_final.check(**files) == []
    files = _gate_files(tmp_path, "x\n![x](../figuras/tarea_montecarlo.png)\n", "<section>ok</section>", pid_source="REAL",
                        manifest={"tarea_montecarlo": {"source": "SIMULATION"}})
    assert check_final.check(**files, allow_sim={"tarea_montecarlo"}) == []
    files = _gate_files(tmp_path, "x\n", "<section>ok</section>", pid_source="REAL", built=False)
    (tmp_path / "report" / "build" / "Report.pdf").unlink(missing_ok=True)
    assert any("not built" in i for i in check_final.check(**files))


def test_parse_z_up_ramp_and_timeout(tmp_path):
    ramp = _write(tmp_path / "t13_a.log",
                  "# sube hasta el final J2 arriba: PWM hasta 0.95 durante 80000 cuentas y luego 0.35\n"
                  + "".join(f"21:00:0{i} <<< P,{2000 * i},cuentas={-1000 * i}\n" for i in range(1, 6))
                  + "# final J2 arriba detectado: -5500 cuentas desde el inicio\n")
    r = rd.parse_z_up(ramp)
    assert r["mode"] == "ramp" and r["fast_counts"] == 80000 and r["end"] == "top"
    assert r["counts"][-1] == 5500 and r["t"][-1] == 11.0           # same rate as the last two samples
    fixed = _write(tmp_path / "t13_b.log", "# sube a PWM 0.35 hasta el final J2 arriba\n"
                   + "".join(f"P,{2000 * i},cuentas={-700 * i}\n" for i in range(1, 6))
                   + "# ABORTADO: tiempo máximo de subida\n")
    r = rd.parse_z_up(fixed)
    assert r["mode"] == "fixed" and r["end"] == "timeout" and r["counts"][-1] == 3500
    assert rd.parse_z_up(_write(tmp_path / "t13_c.log", "# sube a PWM 0.35 hasta el final\nevt j2 stall 1 0.35\n")) is None
