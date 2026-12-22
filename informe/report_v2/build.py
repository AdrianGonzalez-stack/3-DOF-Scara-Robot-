"""Builds informe/report_v2/build/Report.pdf.

    pc\\.venv\\Scripts\\python.exe -B informe\\report_v2\\build.py            # tables + LaTeX + page count + page previews
    pc\\.venv\\Scripts\\python.exe -B informe\\report_v2\\build.py --figures  # also redraw the figures from the logs

Steps: (1) reads the students' priced BOM (docs/BOM/BOM.xlsx, read with zipfile: openpyxl is not needed) and the
older design BOM (docs/BOM.csv) and writes generated/*.tex; (2) runs LuaLaTeX twice; (3) counts the pages of the body
(label body-end) and of the annexes; (4) renders every page to build/pages/ with pdftoppm, to look at the layout.
Reads the project, writes only inside informe/report_v2/. Never talks to the robot.
"""
import csv
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
GEN = HERE / "generated"
BUILD = HERE / "build"
JOB = "Report"
NS = {"a": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
MIKTEX = Path.home() / "AppData" / "Local" / "Programs" / "MiKTeX" / "miktex" / "bin" / "x64"

# Grouping used only for the summary table of Section 1 (ours, not in the spreadsheet).
GROUPS = [
    ("Actuators", ["JGB37-520-12V-37RPM", "B0HC7F8FR3"]),
    ("Control electronics", ["YY1-0118", "TB6612FNG"]),
    ("Z axis: guides, screw and coupling", ["HS12-6-400", "LMF12UU", "LS-T8-400", "JC-AL-6-8"]),
    ("Bearings and J3 shaft", ["608ZZ", "AXK2542", "AXK80105", "S8-150"]),
]


def tex(s):
    s = str(s)
    for a, b in (("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"), ("_", r"\_"), ("#", r"\#"), ("·", r"$\cdot$"),
                 ("Ø", r"$\varnothing$"), ("°", r"$^\circ$"), ("–", "--"), ("×", r"$\times$")):
        s = s.replace(a, b)
    return s


def read_xlsx(path):
    z = zipfile.ZipFile(path)
    shared = []
    for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("a:si", NS):
        shared.append("".join(t.text or "" for t in si.iter("{%s}t" % NS["a"])))
    rows = []
    for row in ET.fromstring(z.read("xl/worksheets/sheet1.xml")).iter("{%s}row" % NS["a"]):
        cells = {}
        for c in row.findall("a:c", NS):
            v = c.find("a:v", NS)
            if v is None:
                continue
            col = re.match(r"[A-Z]+", c.get("r")).group(0)
            cells[col] = shared[int(v.text)] if c.get("t") == "s" else v.text
        rows.append(cells)
    return rows


def bom_tables():
    rows = read_xlsx(ROOT / "docs" / "BOM" / "BOM.xlsx")
    items, blank, stated_total, stated_parts = [], 0, None, None
    for r in rows[1:]:
        if r.get("A") == "TOTAL PARTS":
            stated_parts, stated_total = int(float(r["D"])), float(r["H"])
        elif r.get("A"):
            items.append({"pn": r["A"], "name": r.get("B", ""), "desc": " ".join(r.get("C", "").split()), "qty": int(float(r["D"])),
                          "brand": r.get("F", ""), "unit": float(r["G"]), "total": float(r["H"])})
        elif r.get("D"):
            blank += 1
    total = sum(i["total"] for i in items)
    nparts = sum(i["qty"] for i in items)
    assert abs(total - stated_total) < 0.005, (total, stated_total)

    out = [r"{\footnotesize\setlength{\tabcolsep}{4pt}",
           r"\begin{longtable}{@{}>{\raggedright\arraybackslash}p{0.19\linewidth}>{\raggedright\arraybackslash}p{0.43\linewidth}r>{\raggedright\arraybackslash}p{0.11\linewidth}rr@{}}",
           r"\caption{Bill of materials as recorded by the team (\file{docs/BOM/BOM.xlsx}). ``Brand'' is the manufacturer column of the sheet.}\label{tab:bom_full}\\",
           r"\toprule Part number & Part and description & Qty & Brand & Unit [\euro] & Total [\euro] \\ \midrule \endfirsthead",
           r"\toprule Part number & Part and description & Qty & Brand & Unit [\euro] & Total [\euro] \\ \midrule \endhead",
           r"\bottomrule \endlastfoot"]
    for i in items:
        out.append(f"{tex(i['pn'])} & \\textbf{{{tex(i['name'])}}}. {tex(i['desc'])} & {i['qty']} & {tex(i['brand'])} & {i['unit']:.2f} & {i['total']:.2f} \\\\")
    out.append(r"\midrule")
    out.append(f"\\textbf{{Total}} & {len(items)} lines & {nparts} & & & \\textbf{{{total:.2f}}} \\\\")
    out.append(r"\end{longtable}}")
    (GEN / "tab_bom_full.tex").write_text("\n".join(out) + "\n", encoding="utf-8")

    by = {i["pn"]: i for i in items}
    used = set()
    out = [r"\begin{tabular}{@{}l>{\raggedright\arraybackslash}p{0.50\linewidth}r@{}}\toprule",
           r"Group & Items & Cost [\euro] \\ \midrule"]
    for name, pns in GROUPS:
        its = [by[p] for p in pns]
        used.update(pns)
        txt = ", ".join(f"{i['qty']}\\,$\\times$\\,{tex(i['pn'])}" for i in its)
        out.append(f"{name} & {txt} & {sum(i['total'] for i in its):.2f} \\\\")
    assert used == set(by), set(by) - used
    out += [r"\midrule", f"\\textbf{{Total}} & {len(items)} lines, {nparts} parts & \\textbf{{{total:.2f}}} \\\\", r"\bottomrule\end{tabular}"]
    (GEN / "tab_bom_summary.tex").write_text("\n".join(out) + "\n", encoding="utf-8")

    # lines of the older design BOM (docs/BOM.csv) that have no line in the priced sheet
    en = {"Modulo final de carrera (tipo RAMPS 1.4)": "Limit-switch module (RAMPS 1.4 type)", "Fuente de alimentacion 12 V": "12 V power supply",
          "Protoboard": "Breadboard", "Cables Dupont (M-M y M-H)": "Dupont wires", "Cable USB de datos": "USB data cable",
          "Seta / interruptor de emergencia en serie con los 12 V": "Emergency-stop switch on the 12 V line (optional)",
          "Polea dentada GT2 motriz (J3)": "GT2 drive pulley, J3", "Polea dentada GT2 conducida (J3)": "GT2 driven pulley, J3",
          "Correa GT2 cerrada 6 mm x 300 mm": "Closed GT2 belt, 6 mm $\\times$ 300 mm",
          "Filamento PETG (todas las piezas impresas)": "PETG filament for the printed parts"}
    absent, screws = [], 0
    with open(ROOT / "docs" / "BOM.csv", encoding="utf-8", errors="replace", newline="") as fh:
        for r in csv.DictReader(fh, delimiter=";"):
            if r["grupo"].startswith("Torn"):
                screws += 1
            elif r["componente"] in en:
                absent.append((r["ref"], en[r["componente"]], r["cantidad"].replace(",", ".").replace("lote", "lot")))
    out = [r"\begin{tabular}{@{}llr@{}}\toprule", r"Ref. & Item of the design BOM & Qty \\ \midrule"]
    out += [f"{a} & {b} & {tex(c)} \\\\" for a, b, c in absent]
    out += [f"T1--T{screws} & Screws, nuts, washers and cable ties (ISO 4762, 10642, 4032, 7089) & {screws} lines \\\\",
            r"--- & MB102 breadboard supply for the logic (added on 08/12) & 1 \\", r"\bottomrule\end{tabular}"]
    (GEN / "tab_bom_absent.tex").write_text("\n".join(out) + "\n", encoding="utf-8")
    (GEN / "values.tex").write_text(
        f"\\newcommand{{\\bomtotal}}{{{total:.2f}}}\n\\newcommand{{\\bomlines}}{{{len(items)}}}\n\\newcommand{{\\bomparts}}{{{nparts}}}\n"
        f"\\newcommand{{\\bomstatedparts}}{{{stated_parts}}}\n\\newcommand{{\\bomblank}}{{{blank}}}\n", encoding="utf-8")
    print(f"BOM: {len(items)} lines, {nparts} parts identified ({stated_parts} stated, {blank} blank row), total {total:.2f} EUR")


def exe(name):
    p = shutil.which(name)
    if p:
        return p
    p = MIKTEX / f"{name}.exe"
    return str(p) if p.exists() else None


def latex():
    lua = exe("lualatex")
    if not lua:
        sys.exit("lualatex not found (MiKTeX)")
    BUILD.mkdir(exist_ok=True)
    for n in (1, 2, 3):
        r = subprocess.run([lua, "-interaction=nonstopmode", "-halt-on-error", "-file-line-error", f"-jobname={JOB}",
                            "-output-directory=build", "report.tex"], cwd=HERE, capture_output=True, text=True, errors="replace")
        if r.returncode != 0:
            print(r.stdout[-3500:])
            sys.exit(f"LaTeX failed on pass {n}")
    log = (BUILD / f"{JOB}.log").read_text(encoding="utf-8", errors="replace")
    over = re.findall(r"Overfull \\hbox \(([\d.]+)pt too wide\)[^\n]*", log)
    big = [float(x) for x in over if float(x) > 5]
    undef = re.findall(r"LaTeX Warning: (?:Reference|Citation)[^\n]*undefined[^\n]*", log)
    aux = (BUILD / f"{JOB}.aux").read_text(encoding="utf-8", errors="replace")
    m = re.search(r"\\newlabel\{body-end\}\{\{[^{}]*\}\{(\d+)\}", aux)
    body = int(m.group(1)) if m else -1
    total = int(re.search(r"Output written on .*?\((\d+) pages", log, re.S).group(1))
    verdict = "OK" if 8 <= body <= 10 else "OUT OF RANGE"
    (BUILD / "page_count.txt").write_text(f"body_pages={body}\nannex_pages={total - body}\ntotal_pages={total}\ntarget=8-10\nverdict={verdict}\n")
    print(f"pages: body {body}, annexes {total - body}, total {total} -> {verdict}; overfull boxes > 5 pt: {len(big)}; undefined refs: {len(undef)}")
    for u in undef:
        print("  ", u)


def previews():
    ppm = exe("pdftoppm")
    if not ppm:
        print("pdftoppm not found: no page previews")
        return
    pages = BUILD / "pages"
    if pages.exists():
        shutil.rmtree(pages)
    pages.mkdir()
    subprocess.run([ppm, "-r", "70", "-png", str(BUILD / f"{JOB}.pdf"), str(pages / "p")], check=True)
    print("previews:", len(list(pages.glob("*.png"))), "pages in", pages)


if __name__ == "__main__":
    GEN.mkdir(exist_ok=True)
    if "--figures" in sys.argv:
        subprocess.run([sys.executable, "-B", str(HERE / "make_figures.py")], check=True)
    bom_tables()
    latex()
    if "--no-previews" not in sys.argv:
        previews()
