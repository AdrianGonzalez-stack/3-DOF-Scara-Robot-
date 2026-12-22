"""Construye v2/presentacion.html: UN solo archivo, sin red (motor, fuentes, three.js, modelo 3D e imágenes incrustados).

    C:\\...\\pc\\.venv\\Scripts\\python.exe -X utf8 docs\\presentacion\\v2\\construir.py [--strict] [--out otro.html] [--slides otra_carpeta] [--stations otro.js]

Entradas (todas dentro de v2/):
  slides/<g><nn>_<clave>.html   un fragmento por diapositiva. g = m (charla), x (extras), a (anexos); nn = orden;
                                clave = nombre de la estación en stations.js y ancla (#clave). a00_* es el índice de anexos;
                                a07b_<clave>.html es la segunda diapositiva del anexo a07 (A7b). Los anexos se numeran solos
                                (A1, A2…) y se agrupan en el índice por data-family.
  stations.js                   cámara, pose, resaltados y rótulos 3D por clave (opcional por diapositiva).
  assets/                       imágenes citadas en los fragmentos como src="assets/..."; robot_parts.json (exportar_modelo.py).
  motor/                        plantilla.html, motor.css, motor.js y vendor/ (three.js r128, Motion 11.11.13, fuentes).

No lee nada de informe/, pc/ ni de la presentación de noviembre: los números van escritos en los fragmentos.
--strict: falla si queda algún «PLACEHOLDER» o algún aviso. Solo usa la biblioteca estándar y Pillow (para las imágenes).
"""
import base64
import html
import io
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SLIDES, ASSETS, MOTOR = HERE / "slides", HERE / "assets", HERE / "motor"
MAX_PX = 1600                    # lado mayor de las imágenes incrustadas
ENGINE_IDS = {"stage", "gl", "leaders", "callouts", "keys", "notes", "hud", "hsheet", "htitle", "hview", "mini", "bnotes",
              "toidx", "totalk", "nnum", "ntext"}
NAME = re.compile(r"^([mxa])(\d\d)([b-z]?)_([a-z][a-z0-9_]*)\.html$")
errors, warnings = [], []


def err(f, msg):
    errors.append(f"ERROR  {f}: {msg}")


def warn(f, msg):
    warnings.append(f"aviso  {f}: {msg}")


def data_uri(path: Path, max_px: int = MAX_PX) -> str:
    """Imagen -> data URI. Ráster: se reduce a max_px, se quita EXIF/GPS (se recodifica) y se respeta la orientación."""
    ext = path.suffix.lower()
    if ext == ".svg":
        return "data:image/svg+xml;base64," + base64.b64encode(path.read_bytes()).decode()
    from PIL import Image, ImageOps
    im = ImageOps.exif_transpose(Image.open(path))
    if max(im.size) > max_px:
        im.thumbnail((max_px, max_px), Image.LANCZOS)
    alpha = im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info)
    buf = io.BytesIO()
    if ext in (".jpg", ".jpeg"):
        im.convert("RGB").save(buf, "JPEG", quality=86, optimize=True, progressive=True)
        mime = "jpeg"
    else:
        (im if alpha else im.convert("RGB")).save(buf, "PNG", optimize=True)
        mime = "png"
        if not alpha and buf.tell() > 700_000:          # PNG fotográfico: mejor JPEG
            buf = io.BytesIO()
            im.convert("RGB").save(buf, "JPEG", quality=90, optimize=True)
            mime = "jpeg"
    return f"data:image/{mime};base64," + base64.b64encode(buf.getvalue()).decode()


_cache = {}


def inline_assets(text: str, fname: str) -> str:
    def rep(m):
        pre, attr, q, ref = m.group(1), m.group(2), m.group(3), m.group(4)
        if ref.startswith("data:") or ref.startswith("#"):
            return m.group(0)
        if re.match(r"^(https?:)?//", ref):
            err(fname, f"referencia externa {ref!r}: el archivo final no puede depender de la red; copia el recurso a v2/assets/")
            return m.group(0)
        p = (HERE / ref).resolve()
        if ASSETS.resolve() not in p.parents:
            err(fname, f"{attr}={ref!r} debe apuntar dentro de v2/assets/ (escribe src=\"assets/archivo.png\")")
            return m.group(0)
        if not p.is_file():
            err(fname, f"no existe la imagen {ref!r} (se busca en {p})")
            return m.group(0)
        if p not in _cache:
            try:
                _cache[p] = data_uri(p)
            except Exception as e:  # noqa: BLE001
                err(fname, f"no se pudo leer la imagen {ref!r}: {e}")
                return m.group(0)
        return f"{pre}{attr}={q}{_cache[p]}{q}"
    # src= de <img>; href= de <image> (SVG). Los href="#clave" de navegación no se tocan.
    text = re.sub(r"()\b(src)=(['\"])(.*?)\3", rep, text)
    text = re.sub(r"(<image\b[^>]*?)\b(xlink:href|href)=(['\"])(.*?)\3", rep, text)
    return text


def load_slides():
    files = sorted(p for p in SLIDES.glob("*.html"))
    slides, ids, keys = [], {}, {}
    for p in files:
        f = p.name
        m = NAME.match(f)
        if not m:
            err(f, "nombre no válido. Formato: <m|x|a><dos cifras>[b]_<clave>.html, p. ej. m03_mechanics.html o a07b_params_b.html "
                   "(clave en minúsculas, cifras y _; empieza por letra)")
            continue
        g, nn, sub, key = m.group(1), m.group(2), m.group(3), m.group(4)
        if sub and g != "a":
            err(f, "la letra de continuación (a07b_…) solo vale para anexos")
            continue
        if key in keys:
            err(f, f"la clave '{key}' ya la usa {keys[key]}; cada diapositiva necesita una clave distinta")
            continue
        keys[key] = f
        t = p.read_text(encoding="utf-8")
        body = re.sub(r"<!--.*?-->", "", t, flags=re.S)
        if len(re.findall(r"<section\b", body)) != 1 or len(re.findall(r"</section>", body)) != 1:
            err(f, "el fragmento debe contener exactamente un <section class=\"st …\"> … </section>")
            continue
        om = re.search(r"<section\b([^>]*)>", t)
        attrs = om.group(1)
        cm = re.search(r'\bclass="([^"]*)"', attrs)
        classes = cm.group(1).split() if cm else []
        if "st" not in classes:
            err(f, 'a <section> le falta la clase "st" (class="st", "st wide", "st narrow" o "st full")')
        if "full" in classes and ("wide" in classes or "narrow" in classes):
            err(f, 'class="st full" no se combina con wide ni narrow')
        for forbidden in ("data-i", "data-k", "data-g", "hidden"):
            if re.search(rf"\b{forbidden}\b", attrs):
                err(f, f"quita el atributo {forbidden} de <section>: lo pone construir.py")
        tm = re.search(r'\bdata-title="([^"]*)"', attrs)
        if not tm or not tm.group(1).strip():
            err(f, 'a <section> le falta data-title="…" (título corto para el cajetín y el índice de anexos)')
        title = tm.group(1).strip() if tm else key
        if len(html.unescape(title)) > (60 if g == "a" else 34):
            warn(f, f"data-title tiene {len(html.unescape(title))} caracteres; con más de 34 se corta en el cajetín")
        dm = re.search(r'\bdata-desc="([^"]*)"', attrs)
        if "{{" in body:
            err(f, "queda un token {{…}}: en la v2 los números se escriben en el fragmento, con la fuente en un comentario")
        for i in re.findall(r'\bid="([^"]+)"', body):
            if i in ENGINE_IDS:
                err(f, f'id="{i}" está reservado por el motor')
            elif i in ids:
                err(f, f'id="{i}" repetido (ya está en {ids[i]})')
            ids[i] = f
        if not re.search(r"<aside\s+class=\"notes\"", body):
            warn(f, 'sin notas del orador (<aside class="notes">…</aside>)')
        if re.search(r"<script\b", body, re.I):
            err(f, "los fragmentos no llevan <script>; la lógica va en stations.js")
        nph = len(re.findall(r"PLACEHOLDER", body))
        if nph:
            warn(f, f"{nph} × PLACEHOLDER (contenido de relleno por sustituir)")
        new_open = f'<section data-i="@@I@@"{attrs} data-k="{key}" data-g="{g}" hidden>'
        t = t[:om.start()] + new_open + t[om.end():]
        t = inline_assets(t, f)
        fm = re.search(r'\bdata-family="([^"]*)"', attrs)
        am = re.search(r'\bdata-annex="([^"]*)"', attrs)
        om2 = re.search(r'\bdata-order="([0-9.]+)"', attrs)
        fl = re.search(r'\bdata-families="([^"]*)"', attrs)
        slides.append({"file": f, "g": g, "nn": nn, "sub": sub, "key": key, "title": title, "desc": dm.group(1) if dm else "",
                       "annex": am.group(1).strip() if am else "", "order": float(om2.group(1)) if om2 else float(nn),
                       "families": [x.strip() for x in fl.group(1).split("|")] if fl else [],
                       "family": fm.group(1).strip() if fm else "", "classes": classes, "html": t.strip(), "ph": nph, "label": ""})
    order = {"m": 0, "x": 1, "a": 2}
    slides.sort(key=lambda s: (order[s["g"]], s["nn"], s["sub"], s["file"]))
    return slides


def annex_labels(slides):
    """Numera los anexos (A1, A2… por orden de archivo; las continuaciones a07b_… son A7b) y hereda la familia."""
    ann = [s for s in slides if s["g"] == "a"]
    if not ann:
        return [], 0
    if ann[0]["nn"] != "00" or ann[0]["sub"]:
        err(ann[0]["file"], "la primera diapositiva de anexos debe ser el índice y llamarse a00_<clave>.html")
    ann[0]["label"] = "INDEX"
    heads, n = [], 0
    for s in ann[1:]:
        if not s["sub"]:
            n += 1
            if any(h["nn"] == s["nn"] for h in heads):
                err(s["file"], f"ya hay otro anexo a{s['nn']}_…; las demás vistas llevan letra (a{s['nn']}b_…)")
            s["label"], s["subs"] = f"A{int(s['nn'])}", []
            if not s["family"]:
                s["family"] = heads[-1]["family"] if heads else ""
            heads.append(s)
        else:
            par = next((h for h in heads if h["nn"] == s["nn"]), None)
            if par is None:
                err(s["file"], f"es una continuación pero no existe a{s['nn']}_….html")
                continue
            s["label"], s["family"] = par["label"] + s["sub"], par["family"]
            par["subs"].append(s)
    for s in ann:
        s["html"] = s["html"].replace('data-i="@@I@@"', f'data-i="@@I@@" data-label="{s["label"]}"', 1)
    return heads, n


def resolve_links(slides):
    """Comprueba cada data-go="clave" y escribe el número del anexo: «@A» -> «A7»; <a class="more" data-go="k"></a> vacío -> «Detail · annex A7»."""
    by_key = {s["key"]: s for s in slides}
    alias = {}                                   # data-go="a13" / "a13c" -> clave real del archivo a13_… / a13c_…
    for s in slides:
        if s["g"] == "a" and s["nn"] != "00":
            for a in {f"a{s['nn']}{s['sub']}", f"a{int(s['nn'])}{s['sub']}"}:
                if a not in by_key:
                    alias[a] = s["key"]

    def rep(m, f):
        attrs, key, inner = m.group(1), m.group(2), m.group(3)
        if key not in by_key and key in alias:
            attrs = attrs.replace(f'data-go="{key}"', f'data-go="{alias[key]}"')
            key = alias[key]
        if key.startswith("@"):
            if key not in ("@index", "@back"):
                err(f, f'data-go="{key}" no existe (solo @index y @back)')
            return m.group(0)
        if key not in by_key:
            if "--lax" in sys.argv and re.fullmatch(r"a\d+[b-z]?", key):      # anexo aún no escrito: el botón va al índice
                warn(f, f'data-go="{key}": ese anexo todavía no existe (--lax: el botón lleva al índice)')
                lab = "A" + key[1:].lstrip("0")
                inner = inner.replace("@A", lab).strip() or f"Detail · annex {lab}"
                return f'<a{attrs.replace(chr(34) + key + chr(34), chr(34) + "@index" + chr(34))}>{inner}</a>'
            err(f, f'data-go="{key}": no hay ninguna diapositiva con esa clave (slides/*_{key}.html)')
            return m.group(0)
        tgt = by_key[key]
        lab = tgt["label"] or tgt["title"]
        if "@A" in inner and not tgt["label"]:
            err(f, f'data-go="{key}" usa @A pero «{key}» no es un anexo')
        inner = inner.replace("@A", lab)
        if not inner.strip():
            inner = f"Detail · annex {lab}" if tgt["label"] else tgt["title"]
        if "href=" not in attrs:
            attrs += f' href="#{key}"'
        return f"<a{attrs}>{inner}</a>"
    for s in slides:
        s["html"] = re.sub(r'<a\b([^>]*\bdata-go="([^"]*)"[^>]*)>(.*?)</a>', lambda m, f=s["file"]: rep(m, f), s["html"], flags=re.S)
        for k in re.findall(r'<(?!a\b)\w+[^>]*\bdata-go="([^"@][^"]*)"', s["html"]):
            if k not in by_key and k in alias:
                s["html"] = s["html"].replace(f'data-go="{k}"', f'data-go="{alias[k]}"')
            elif k not in by_key:
                err(s["file"], f'data-go="{k}": no hay ninguna diapositiva con esa clave')


def annex_index(slides, heads):
    ann = [s for s in slides if s["g"] == "a"]
    if not ann:
        return
    idx = ann[0]
    if not re.search(r"<div[^>]*\bdata-annex-list\b[^>]*>\s*</div>", idx["html"]):
        err(idx["file"], 'el índice de anexos debe contener <div class="anx-list" data-annex-list></div> (vacío: lo rellena construir.py)')
        return
    declared = idx["families"]                   # orden de las familias: data-families="A|B|…" en el índice
    names = list(declared)
    for s in heads:
        if not s["family"]:
            warn(s["file"], 'anexo sin familia: añade data-family="…" al <section>')
        elif declared and s["family"] not in declared:
            warn(s["file"], f'data-family="{s["family"]}" no está en la lista del índice ({" | ".join(declared)})')
        if s["family"] not in names:
            names.append(s["family"])
    fams = [(f, sorted((s for s in heads if s["family"] == f), key=lambda s: (s["order"], s["nn"]))) for f in names]
    rows = []
    for fam, items in fams:
        if not items:
            continue
        rows.append(f'      <div class="anx-fam rv"><h3>{fam or "Other"}</h3>')
        for s in items:
            d = f'<span class="d">{s["desc"]}</span>' if s["desc"] and not s["subs"] else ""
            views = ""
            if s["subs"]:
                views = '<div class="anx-views">' + "".join(
                    f'<a class="anx-sub" href="#{b["key"]}" data-go="{b["key"]}"><i>{b["sub"] or "a"}</i>{b["title"]}</a>' for b in [s] + s["subs"]) + "</div>"
            rows.append(f'        <div class="anx-row"><a class="anx" href="#{s["key"]}" data-go="{s["key"]}"><span class="n">{s["label"]}</span>'
                        f'<span><b>{s["annex"] or s["title"]}</b>{d}</span></a>{views}</div>')
        rows.append("      </div>")
    idx["html"] = re.sub(r"(<div[^>]*\bdata-annex-list\b[^>]*>)\s*(</div>)", lambda m: m.group(1) + "\n" + "\n".join(rows) + "\n    " + m.group(2),
                         idx["html"], count=1)


def fonts_css() -> str:
    """@font-face de vendor/fonts.css con los .woff2 locales incrustados (solo los subconjuntos descargados: latin y latin-ext)."""
    src = (MOTOR / "vendor" / "fonts.css").read_text(encoding="utf-8")
    out = []
    for block in re.findall(r"@font-face\s*\{.*?\}", src, flags=re.S):
        url = re.search(r"url\((https://fonts\.gstatic\.com/s/([^)]+))\)", block)
        local = MOTOR / "vendor" / url.group(2).replace("/", "_")
        if local.is_file():
            out.append(block.replace(url.group(1), "data:font/woff2;base64," + base64.b64encode(local.read_bytes()).decode()))
    assert out, "no hay fuentes en motor/vendor"
    return "\n".join(out)


def js_inline(s: str) -> str:
    return s.replace("</script", "<\\/script")


def main():
    args = sys.argv[1:]
    strict = "--strict" in args
    out = Path(args[args.index("--out") + 1]) if "--out" in args else HERE / "presentacion.html"
    global SLIDES
    if "--slides" in args:                      # otra carpeta de fragmentos (pruebas); las imágenes siguen en v2/assets
        SLIDES = Path(args[args.index("--slides") + 1]).resolve()
    slides = load_slides()
    if not any(s["g"] == "m" for s in slides):
        err("slides/", "no hay ninguna diapositiva principal (m01_….html)")
    heads, n_annex = annex_labels(slides)
    resolve_links(slides)
    annex_index(slides, heads)
    st_path = Path(args[args.index("--stations") + 1]).resolve() if "--stations" in args else HERE / "stations.js"
    stations = st_path.read_text(encoding="utf-8") if st_path.is_file() else ""
    if not re.search(r"\bconst\s+STN\s*=", stations):
        err("stations.js", "debe definir `const STN = { clave: {…}, … };`")
    if "{{" in stations:
        err("stations.js", "queda un token {{…}}")
    keys = {s["key"] for s in slides}
    for k in re.findall(r"^\s{2}([a-z][a-z0-9_]*)\s*:\s*(?:\{|taskDemo|Object)", stations, flags=re.M):
        if k not in keys:
            warn("stations.js", f"la estación '{k}' no tiene diapositiva (no hay slides/*_{k}.html)")
    parts_path = ASSETS / "robot_parts.json"
    if not parts_path.is_file():
        err("assets/robot_parts.json", "falta el modelo 3D; se genera con exportar_modelo.py")
    if errors:
        print("\n".join(errors + warnings))
        print(f"\nNO se ha construido: {len(errors)} error(es).")
        sys.exit(1)

    for i, s in enumerate(slides):
        s["html"] = s["html"].replace('data-i="@@I@@"', f'data-i="{i}"', 1)
    sec = "\n\n".join(f'  <!-- {s["file"]} -->\n  {s["html"]}' for s in slides)
    t = (MOTOR / "plantilla.html").read_text(encoding="utf-8")
    head = t.replace("/*__FONTS__*/", fonts_css()).replace("/*__CSS__*/", (MOTOR / "motor.css").read_text(encoding="utf-8"))
    head = head.replace("<!--__SLIDES__-->", sec)
    # autonomía: nada de lo que se carga puede venir de la red (se comprueba antes de incrustar las bibliotecas)
    ext = re.findall(r"""(?:src|href)\s*=\s*["'](?:https?:)?//[^"']+|url\(\s*["']?(?:https?:)?//[^)]+|@import[^;]+""", head)
    if ext:
        print("ERROR  el HTML final cargaría recursos externos:", ext[:5])
        sys.exit(1)
    engine = (MOTOR / "motor.js").read_text(encoding="utf-8")
    assert engine.count("/*__STATIONS__*/") == 1
    engine = engine.replace("/*__STATIONS__*/", stations)
    final = (head.replace("/*__THREE__*/", js_inline((MOTOR / "vendor" / "three.min.js").read_text(encoding="utf-8")))
             .replace("/*__MOTION__*/", js_inline((MOTOR / "vendor" / "motion.js").read_text(encoding="utf-8")))
             .replace("/*__PARTS__*/", parts_path.read_text(encoding="utf-8"))
             .replace("/*__ENGINE__*/", js_inline(engine)))
    left = re.findall(r"/\*__[A-Z]+__\*/|<!--__[A-Z]+__-->", final)
    assert not left, left
    out.write_text(final, encoding="utf-8")

    n = {g: sum(1 for s in slides if s["g"] == g) for g in "mxa"}
    print(f"{out}  {out.stat().st_size / 1e6:.2f} MB")
    print(f"  {n['m']} principales · {n['x']} extras · {n_annex} anexos en {max(0, n['a'] - 1)} diapositivas (+ índice) · {len(_cache)} imágenes incrustadas")
    for s in slides:
        print(f"    {s['g']}{s['nn']}{s['sub'] or ' '} {s['label']:<6} #{s['key']:<20} {s['title']}" + (f"   · {s['family']}" if s["family"] else "")
              + ("   [PLACEHOLDER]" if s["ph"] else ""))
    if warnings:
        print("\n".join(warnings))
    if strict and warnings:
        print(f"\n--strict: {len(warnings)} aviso(s) pendientes.")
        sys.exit(2)


if __name__ == "__main__":
    main()
