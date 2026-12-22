"""English report (informe/report, LaTeX): values and tables come from the data, figures carry a known source, the
annex documents convert, and no generated number is typed in the sources. LaTeX itself is not run here."""

import importlib.util
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "informe" / "report"

if not (REPORT / "build_report.py").exists():
    pytest.skip("the first report (informe/report) is not in this repository", allow_module_level=True)


def _load(name):
    sys.path.insert(0, str(REPORT))
    spec = importlib.util.spec_from_file_location(name, REPORT / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def br():
    return _load("build_report")


@pytest.fixture(scope="module")
def ctx(br):
    return br.load_context()


@pytest.fixture(scope="module")
def texts(br):
    return {p: br.strip_comments(p.read_text(encoding="utf-8")) for p in br.tex_sources()}


@pytest.fixture(scope="module")
def generated(br, ctx, texts, tmp_path_factory):
    out = tmp_path_factory.mktemp("gen")
    br.GEN = out                                   # write into a temporary folder, not into informe/report
    (out / "docs").mkdir()
    missing = br.write_values(ctx, texts)
    br.write_tables(ctx)
    used = br.write_figsrc(ctx, texts)
    miss_docs = br.write_docs(texts)
    return {"dir": out, "missing": missing, "used": used, "miss_docs": miss_docs}


def test_every_value_resolves(generated):
    assert generated["missing"] == []


def test_every_table_used_is_generated(generated, texts):
    used = {t for txt in texts.values() for t in re.findall(r"\\T\{([^}]+)\}", txt)}
    assert used, "the report uses no generated table"
    for name in used:
        assert (generated["dir"] / f"tab_{name}.tex").exists(), name


def test_figures_have_a_known_source(generated):
    assert generated["used"], "the report uses no figure"
    assert all(s in ("REAL", "SIMULATION", "CAD", "DIAGRAM") for s in generated["used"].values()), generated["used"]


def test_annex_documents_convert(generated, texts):
    assert generated["miss_docs"] == []
    docs = list((generated["dir"] / "docs").glob("*.tex"))
    assert len(docs) == len({d for t in texts.values() for d in re.findall(r"\\mddoc\{([^}]+)\}", t)})
    for d in docs:
        tex = d.read_text(encoding="utf-8")
        assert tex.startswith(r"\subsection{") and tex.count(r"\begin{Verbatim}") == tex.count(r"\end{Verbatim}")
        assert tex.count(r"\begin{longtable}") == tex.count(r"\end{longtable}")


def test_best_pid_follows_the_stated_criterion(ctx):
    for b in ctx["best"].values():
        if b["method"] == "none":
            continue
        ok, itae, *_ = b["table"][b["method"]]
        assert ok
        assert all(itae <= c[1] for c in b["table"].values() if c[0])


def test_no_generated_number_is_typed(texts):
    body = "\n".join(t for p, t in texts.items() if p.parent.name == "sections")
    for literal in ("553.8", "555.2", "201.9", "0.0612", "518.7", "246.6", "184.98", "214.1", "383000", "383,000"):
        assert literal not in body, literal


def test_md2tex_basics():
    md2tex = _load("md2tex")
    out = "".join(md2tex.Converter(ROOT).blocks([
        "## Título", "", "Texto con `pc/x_y.py`, **negrita** y 50 % de PENDING:t07.", "",
        "| a | b \\| c |", "|---|---|", "| 1 | `x` |", "", "1. uno", "   ```", "   code {x}", "   ```", "2. dos", "",
        "> nota"]))
    assert r"\subsubsection*{Título}" in out and r"\PENDING{t07}" in out and r"50 \%" in out
    assert r"\begin{longtable}" in out and r"\begin{enumerate}" in out and "code {x}" in out and r"\begin{quote}" in out
