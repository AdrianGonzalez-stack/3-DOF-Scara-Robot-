"""Gate before delivery: exit code != 0 while the report or the deck are not ready to hand in.

    python -m analysis.check_final                              # strict
    python -m analysis.check_final --allow-sim tarea_montecarlo # accept named simulation figures on purpose
    python -m analysis.check_final --allow-placeholders         # ignore the author/date/link placeholders

It fails if, in the report (informe/report: LaTeX sources, generated tables, build) or in the deck
(docs/presentacion/presentacion.html):
  1. there is any `PENDING:<test>` marker (in LaTeX, `\\PENDING{<test>}`);
  2. a figure used by the report is labelled SIMULATION or SYNTHETIC in informe/figuras/manifest.json;
  3. the deck still shows simulation data (a "Simulation" tag, or PID/task data whose source is not REAL);
  4. there are unfilled placeholders ([Presentation date], [€ ___], {{…}}, [Authors], [GitHub link], ____);
  5. the report PDF has not been built.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "informe" / "report"
DECK_HTML = ROOT / "docs" / "presentacion" / "presentacion.html"
DECK_JS = ROOT / "docs" / "presentacion" / "deck" / "deck_data.js"
MANIFEST = ROOT / "informe" / "figuras" / "manifest.json"
PLACEHOLDERS = (r"\[Presentation date\]", r"\[€ ?_+\]", r"\{\{[A-Z_0-9]+\}\}", r"\[Authors?\]", r"\[GitHub link\]",
                r"_{4,}", r"\[Date\]")
PENDING = re.compile(r"PENDING:[A-Za-z0-9_\-]+")
TEX_PENDING = re.compile(r"\\PENDING\{([A-Za-z0-9_\-\\]+)\}")      # LaTeX report: \PENDING{t07} prints PENDING:t07


def _strip_tex_comments(tex: str) -> str:
    return "\n".join(re.sub(r"(?<!\\)%.*$", "", ln) for ln in tex.splitlines())


def _visible_text(html: str) -> str:
    """Drops <script>/<style> blocks (embedded data and code) so only what is shown on the slides is checked."""
    html = re.sub(r"<script\b.*?</script>", " ", html, flags=re.S | re.I)
    return re.sub(r"<style\b.*?</style>", " ", html, flags=re.S | re.I)


def _rel(p: Path) -> str:
    try:
        return p.relative_to(ROOT).as_posix()
    except ValueError:
        return p.as_posix()


def check(report_dir: Path = REPORT, deck_html: Path = DECK_HTML, deck_js: Path = DECK_JS, manifest: Path = MANIFEST,
          allow_sim: set[str] | None = None, allow_placeholders: bool = False) -> list[str]:
    allow_sim = allow_sim or set()
    issues: list[str] = []
    man = json.loads(manifest.read_text(encoding="utf-8")) if manifest.exists() else {}

    # ---- report
    # LaTeX sources (report.tex, sections/, annexes/) and the generated tables/values they print; *.md sources are
    # still accepted. The project documents converted for the annexes (generated/docs) are counted on one line.
    texts = {}
    if report_dir.exists():
        cands = (list(report_dir.glob("*.md")) + list(report_dir.glob("*.tex")) + sorted((report_dir / "sections").glob("*.tex"))
                 + sorted((report_dir / "annexes").glob("*.tex")) + sorted((report_dir / "generated").glob("tab_*.tex"))
                 + [report_dir / "generated" / "values.tex"])
        for p in sorted(set(cands)):
            if p.is_file():
                t = p.read_text(encoding="utf-8", errors="replace")
                texts[p] = _strip_tex_comments(t) if p.suffix == ".tex" else t
    srcs = {p: t for p, t in texts.items() if p.parent == report_dir and p.suffix in (".md", ".tex")}
    if not srcs:
        issues.append("report: no source found in informe/report/")
    if not (report_dir / "build" / "Report.pdf").exists():
        issues.append("report: build/Report.pdf not built (run informe/report/build_report.py)")
    for p, t in texts.items():
        for m in sorted(set(PENDING.findall(t)) | {f"PENDING:{x}" for x in TEX_PENDING.findall(t)}):
            issues.append(f"report: {m} in {_rel(p)}")
        if not allow_placeholders:
            for pat in PLACEHOLDERS:
                for m in sorted(set(re.findall(pat, t))):
                    issues.append(f"report: placeholder {m!r} in {_rel(p)}")
    docs = sorted((report_dir / "generated" / "docs").glob("*.tex")) if report_dir.exists() else []
    n_doc = sum(len(TEX_PENDING.findall(p.read_text(encoding="utf-8", errors="replace"))) for p in docs)
    if n_doc:
        issues.append(f"report annexes: the {len(docs)} project documents included still carry {n_doc} PENDING marker(s)")
    used = {m for t in srcs.values() for m in re.findall(r"figuras/([\w\-]+)\.png", t)}
    fu = report_dir / "build" / "figures_used.json"
    if fu.exists():                               # written by build_report.py: {figure: source}
        for n, s in json.loads(fu.read_text(encoding="utf-8")).items():
            if s != "CAD" or n in man:
                used.add(n)
    for t in srcs.values():                       # {{FIG:name|..}} / {{FIGS:a,b@40|..}} tokens of build_report.py
        for names in re.findall(r"\{\{FIGS?:([^|}]+)\|", t):
            for n in names.split(","):
                n = n.strip().split("@")[0]
                if n and "/" not in n and not n.startswith("build:"):   # paths and build: crops are CAD drawings
                    used.add(n)
    used = sorted(used)
    for name in used:
        src = man.get(name, {}).get("source", "UNKNOWN")
        if src in ("SIMULATION", "SYNTHETIC", "UNKNOWN") and name not in allow_sim:
            issues.append(f"report: figure {name}.png is {src}")

    # ---- deck
    if deck_html.exists():
        vis = _visible_text(deck_html.read_text(encoding="utf-8", errors="replace"))
        for m in sorted(set(PENDING.findall(vis))):
            issues.append(f"deck: {m}")
        n_tag = len(re.findall(r'class="tag sim"', vis))
        if n_tag:
            issues.append(f"deck: {n_tag} visible 'Simulation' tag(s)")
        if re.search(r"\bSYNTHETIC\b", vis):
            issues.append("deck: SYNTHETIC data shown")
        if not allow_placeholders:
            for pat in PLACEHOLDERS:
                for m in sorted(set(re.findall(pat, vis))):
                    issues.append(f"deck: placeholder {m!r}")
    else:
        issues.append("deck: presentacion.html not found")
    if deck_js.exists():
        js = deck_js.read_text(encoding="utf-8")
        try:
            data = json.loads(js[js.index("=") + 1:].strip().rstrip(";"))
        except (ValueError, json.JSONDecodeError):
            data = {}
        for ax, src in (data.get("pid_source") or {"j1": "SIMULATION"}).items():
            if src != "REAL" and "pid" not in allow_sim:
                issues.append(f"deck: PID curves of {ax} are {src}")
        if data.get("task_source", "SIMULATION") != "REAL" and "task" not in allow_sim:
            issues.append("deck: stacking-task data are SIMULATION")
    return issues


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--allow-sim", default="", help="comma-separated figures/items accepted as simulation on purpose")
    ap.add_argument("--allow-placeholders", action="store_true")
    a = ap.parse_args(argv)
    allow = {s.strip() for s in a.allow_sim.split(",") if s.strip()}
    issues = check(allow_sim=allow, allow_placeholders=a.allow_placeholders)
    if issues:
        print(f"check_final: NOT READY ({len(issues)} issue(s))")
        for i in issues:
            print("  -", i)
        return 1
    print("check_final: READY (no PENDING, no simulation/synthetic figures, no placeholders)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
