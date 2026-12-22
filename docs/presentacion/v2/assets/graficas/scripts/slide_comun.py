"""Slide style (16:9, large type) with ENGLISH labels, built on docs/imagenes_2026-12-13/graficas/scripts/comun.py.

The existing module ties language and format to one global (LANG: "en" = report format, "es" = slide format).
Here it is loaded unchanged and patched IN MEMORY only: format of "es", texts of "en".  No existing file is
modified and nothing is written outside docs/presentacion/v2/assets/graficas/.

Run every script with:  pc\\.venv\\Scripts\\python.exe -X utf8 -B <script>
"""
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
OUT = HERE.parent                                          # docs/presentacion/v2/assets/graficas
ROOT = HERE.parents[5]                                     # project root
SRC = ROOT / "docs" / "imagenes_2026-12-13" / "graficas" / "scripts"
sys.path.insert(0, str(SRC))

import comun as c  # noqa: E402
from comun import plt  # noqa: E402

c.T = lambda en, es: en                                    # English labels
c.num = lambda x, nd=1: f"{x:.{nd}f}"                      # decimal point
c.OUT = Path(tempfile.mkdtemp(prefix="graficas_slide_"))   # safety: any side output of comun goes to a temp folder


def limpia(t):
    """Pies de figura sin fechas ni horas (15/12/2026): quita «(dd/mm/aaaa)» y los nombres de registro con hora."""
    import re as _re
    t = _re.sub(r"\s*\(\d{2}/\d{2}/\d{4}\)", "", t)
    for a, b in (("apilar_2206.log", "stacking log, 100 %"), ("apilar_2145.log", "stacking log, 60 %"),
                 ("movel_demo_2215.log", "straight-line demo log"), ("movel_demo_2213.log", "triangle demo log"),
                 ("params_finales_2217.log", "final parameter log")):
        t = t.replace(a, b)
    return t


def save(fig, name, source):
    """PNG in OUT, with a small footer: source log(s) and the MEASURED tag."""
    source = source.replace(" y ", ", ")
    fig.text(0.995, 0.004, limpia(f"Source: {source}  ·  MEASURED"), ha="right", va="bottom", fontsize=8,
             color=c.MUTED)
    fig.savefig(OUT / f"{name}.png", bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)
    print("fig", name)


c.save = save
c.set_lang("es")                                           # slide sizes: 10 x 5.625 in canvas, 200 dpi, large type


def run_existing(script):
    """Runs one of the existing g_*.py with the patched comun, WITHOUT its last block (the loop over the two
    languages and the writing of numeros_*.json / tables).  Returns its namespace, with the fig_* functions."""
    src = (SRC / script).read_text(encoding="utf-8")
    cut = src.index('\nfor lang in ("en", "es"):')
    ns = {"__name__": "slide_" + script[:-3], "__file__": str(SRC / script)}
    exec(compile(src[:cut], str(SRC / script), "exec"), ns)
    return ns
