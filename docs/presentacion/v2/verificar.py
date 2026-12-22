"""Verifica v2/presentacion.html en un Chrome real (sin ventana) y guarda una captura de cada diapositiva.

Necesita Playwright (NO está en pc/.venv y no se instala ahí). Entorno propio, una sola vez:
    C:\\...\\pc\\.venv\\Scripts\\python.exe -m venv %TEMP%\\deck_venv
    %TEMP%\\deck_venv\\Scripts\\python.exe -m pip install playwright
Usa el Chrome instalado (channel="chrome"); no descarga ningún navegador.

    %TEMP%\\deck_venv\\Scripts\\python.exe -X utf8 docs\\presentacion\\v2\\verificar.py [--out carpeta] [--html archivo] [--solo clave]

Comprueba, a 1920×1080 y a 1366×768, SIN red (cualquier petición http se bloquea y se cuenta como fallo):
  1. que la página carga sin errores ni avisos en la consola y que el modelo 3D se ha cargado y se dibuja;
  2. en cada diapositiva: que el texto no se sale de la pantalla, no queda cortado ni lo tapa el cajetín; que las
     imágenes cargan; que la postura del robot está dentro del recorrido medido;
  3. la navegación: → ←, que las flechas no cruzan de la charla a los anexos, E, B, índice de anexos (clic y tecla),
     vuelta al índice (I y botón) y vuelta a la charla (B).
Capturas: <out>/<ancho>x<alto>/<nn>_<clave>.png (con movimiento reducido: estado final de cada diapositiva) y
<out>/nav_*.png. Código de salida 0 si todo pasa, 1 si hay fallos.
"""
import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
args = sys.argv[1:]


def opt(name, default):
    return args[args.index(name) + 1] if name in args else default


HTML = Path(opt("--html", HERE / "presentacion.html")).resolve()
OUT = Path(opt("--out", Path(tempfile.gettempdir()) / "deck_verificacion")).resolve()
SOLO = opt("--solo", None)
SIZES = [(1920, 1080), (1366, 768)]
URL = HTML.as_uri()
fails, notes = [], []

# Medidas dentro de la página: desbordes, recortes, solape con el cajetín, imágenes rotas.
CHECK_JS = r"""
() => {
  const W = innerWidth, H = innerHeight, out = [];
  const sec = document.querySelector('#stage > section.st:not([hidden])');
  if (!sec) return ['no hay ninguna diapositiva visible'];
  const hud = document.getElementById('hud').getBoundingClientRect();
  const vis = (e) => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== 'hidden'; };
  const name = (e) => e.tagName.toLowerCase() + (e.className && typeof e.className === 'string' ? '.' + e.className.trim().split(/\s+/).join('.') : '') +
    ' «' + (e.textContent || e.alt || '').trim().slice(0, 40) + '»';
  const sr = sec.getBoundingClientRect();
  if (sr.bottom > H + 1) out.push('la diapositiva se sale por abajo ' + Math.round(sr.bottom - H) + ' px (sobra texto)');
  if (sr.right > W + 1) out.push('la diapositiva se sale por la derecha ' + Math.round(sr.right - W) + ' px');
  let lowest = 0;
  for (const e of sec.querySelectorAll('*')) {
    if (!vis(e) || e.closest('aside.notes')) continue;
    const leaf = e.tagName === 'IMG' || e.tagName === 'svg' || Array.from(e.childNodes).some(n => n.nodeType === 3 && n.textContent.trim());
    if (!leaf) continue;
    const r = e.getBoundingClientRect();
    // el texto se mide por sus líneas reales (no por la caja, que puede ser más ancha que el texto)
    let rs = [r];
    if (e.tagName !== 'IMG' && e.tagName !== 'svg') { rs = []; for (const n of e.childNodes) if (n.nodeType === 3 && n.textContent.trim()) { const g = document.createRange(); g.selectNodeContents(n); rs.push(...g.getClientRects()); } }
    for (const q of rs) {
      lowest = Math.max(lowest, q.bottom);
      if (q.bottom > H + 1 || q.right > W + 1 || q.left < -1 || q.top < -1) out.push('fuera de pantalla: ' + name(e));
      else if (q.left < hud.right && q.right > hud.left && q.top < hud.bottom && q.bottom > hud.top) out.push('lo tapa el cajetín: ' + name(e));
    }
    if (e.tagName !== 'IMG' && e.scrollWidth > e.clientWidth + 2 && getComputedStyle(e).overflow !== 'visible') out.push('texto cortado (no cabe en una línea): ' + name(e));
    if (e.tagName === 'IMG' && (!e.complete || !e.naturalWidth)) out.push('imagen que no carga: ' + name(e));
    if (e.tagName === 'IMG' && (r.width < 40 || r.height < 40)) out.push('imagen sin sitio (' + Math.round(r.width) + '×' + Math.round(r.height) + ' px): ' + name(e));
  }
  for (const e of sec.querySelectorAll('table, .tiles, .kpis, .facts, .anx-list, .row, .cols')) {
    if (vis(e) && e.scrollWidth > e.clientWidth + 2) out.push('contenido más ancho que su caja: ' + name(e));
  }
  return { problems: [...new Set(out)], free: Math.round(H - lowest), H };
}
"""


def main():
    if not HTML.is_file():
        print("No existe", HTML, "— construye antes con construir.py")
        sys.exit(1)
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True,
                                     args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist",
                                           "--enable-webgl", "--hide-scrollbars"])

        def new_page(w, h, reduced):
            ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                      reduced_motion="reduce" if reduced else "no-preference")
            page = ctx.new_page()
            log = []
            page.on("console", lambda m: log.append((m.type, m.text)) if m.type in ("error", "warning") else None)
            page.on("pageerror", lambda e: log.append(("pageerror", str(e))))

            def route(r):
                if r.request.url.startswith(("file:", "data:", "blob:", "about:")):
                    r.continue_()
                else:
                    log.append(("red", "petición externa bloqueada: " + r.request.url[:120]))
                    r.abort()
            page.route("**/*", route)
            return ctx, page, log

        def wait_ready(page, log):
            try:
                page.wait_for_function("window.DECK && (window.DECK.ready() || /not loaded|unavailable/.test(document.getElementById('hview').textContent))", timeout=60000)
            except Exception:
                print("FALLO: el motor no ha arrancado (window.DECK no existe o el modelo no termina de cargar).")
                print("Causa habitual: un error de JavaScript en stations.js. Mensajes del navegador:")
                for typ, txt in log or [("-", "(ninguno)")]:
                    print(f"  [{typ}] {txt[:400]}")
                browser.close()
                sys.exit(1)

        # ---------- 1 y 2: cada diapositiva a los dos tamaños (movimiento reducido = estado final, capturas repetibles)
        keys = None
        for (w, h) in SIZES:
            ctx, page, log = new_page(w, h, True)
            page.goto(URL)
            wait_ready(page, log)
            hview = page.text_content("#hview")
            if not page.evaluate("DECK.ready()"):
                fails.append(f"[{w}x{h}] el modelo 3D no se ha cargado: {hview!r}")
            keys = page.evaluate("DECK.keys")
            groups = page.evaluate("DECK.groups")
            d = OUT / f"{w}x{h}"
            d.mkdir(exist_ok=True)
            for i, k in enumerate(keys):
                if SOLO and k != SOLO:
                    continue
                page.evaluate(f"DECK.jump({i})")
                page.wait_for_timeout(350)
                res = page.evaluate(CHECK_JS)
                if isinstance(res, list):
                    fails.append(f"[{w}x{h}] {k}: {res[0]}")
                    continue
                for p in res["problems"]:
                    fails.append(f"[{w}x{h}] {k}: {p}")
                is_full = page.evaluate("document.querySelector('#stage > section.st:not([hidden])').classList.contains('full')")
                cov = page.evaluate("DECK.probe()")
                if not is_full and cov < 0.01:
                    fails.append(f"[{w}x{h}] {k}: el 3D no dibuja nada (cobertura {cov:.3f})")
                q = page.evaluate("DECK.pose()")
                lim = page.evaluate("DECK.limits")
                if any(not (lim[j][0] - 1e-6 <= q[j] <= lim[j][1] + 1e-6) for j in range(3)):
                    fails.append(f"[{w}x{h}] {k}: postura fuera del recorrido medido: {q}")
                page.screenshot(path=str(d / f"{i + 1:02d}_{groups[i]}_{k}.png"))
                notes.append(f"[{w}x{h}] {i + 1:02d} {groups[i]} {k:<20} libre abajo {res['free']:>4} px · 3D {cov * 100:4.1f} %" + ("  (figura)" if is_full else ""))
            for typ, txt in log:
                if "GL Driver Message" not in txt:          # aviso de rendimiento del WebGL por software al medir (DECK.probe)
                    fails.append(f"[{w}x{h}] consola/{typ}: {txt[:200]}")
            ctx.close()

        # ---------- 3: navegación con teclado y ratón (movimiento normal)
        if not SOLO:
            ctx, page, log = new_page(1366, 768, False)
            page.goto(URL)
            wait_ready(page, log)
            groups = page.evaluate("DECK.groups")
            n = {g: groups.count(g) for g in "mxa"}
            sheet = lambda: page.text_content("#hsheet").strip()   # noqa: E731
            cur = lambda: page.evaluate("DECK.cur()")              # noqa: E731

            def expect(what, cond):
                (notes if cond else fails).append(("ok   " if cond else "FALLO ") + "nav: " + what + f" (hoja {sheet()!r}, #{page.evaluate('DECK.key()')})")

            def key(k, ms=250):
                page.keyboard.press(k)
                page.wait_for_timeout(ms)

            expect("arranca en la primera diapositiva", cur() == 0 and sheet().startswith("01 /"))
            key("ArrowRight")
            expect("→ avanza", cur() == 1)
            key("ArrowLeft")
            expect("← retrocede", cur() == 0)
            key("ArrowLeft")
            expect("← en la primera no hace nada", cur() == 0)
            page.mouse.click(300, 600)
            page.wait_for_timeout(250)
            expect("clic en el fondo avanza", cur() == 1)
            for _ in range(n["m"] + n["x"] + 3):
                key("ArrowRight", 60)
            last_talk = n["m"] + n["x"] - 1
            expect("→ recorre charla y extras y se detiene antes de los anexos", cur() == last_talk)
            if n["x"]:
                expect("el bloque de extras se rotula E", sheet().startswith("E"))
                page.evaluate("DECK.go(1)")
                page.wait_for_timeout(200)
                key("e")
                expect("E salta a los extras", cur() == n["m"])
                key("e")
                expect("E vuelve a la diapositiva principal", cur() == 1)
            if n["a"]:
                idx = n["m"] + n["x"]
                page.evaluate("DECK.go(1)")
                page.wait_for_timeout(200)
                key("b")
                expect("B abre el índice de anexos", cur() == idx and "INDEX" in sheet())
                page.wait_for_timeout(1500)
                page.screenshot(path=str(OUT / "nav_1_indice.png"))
                key("ArrowLeft")
                expect("← en el índice no vuelve a la charla", cur() == idx)
                links = page.locator("section.st:not([hidden]) a.anx")
                heads = page.evaluate("Array.from(document.querySelectorAll('#stage > section[data-label]')).filter(s => /^A\\d+$/.test(s.dataset.label)).map(s => s.dataset.k)")
                expect(f"el índice lista los {len(heads)} anexos", links.count() == len(heads) and len(heads) > 0)
                if heads:
                    # cada entrada del índice abre SU anexo y desde cada anexo se vuelve al índice (I y botón, alternando)
                    bad = []
                    for j in range(len(heads)):
                        hk = links.nth(j).get_attribute("data-go")
                        links.nth(j).click()
                        page.wait_for_timeout(120)
                        if page.evaluate("DECK.key()") != hk or not page.is_visible("#toidx"):
                            bad.append(f"entrada {j + 1} -> {page.evaluate('DECK.key()')} (esperado {hk})")
                        if j % 2:
                            page.keyboard.press("i")
                        else:
                            page.click("#toidx")
                        page.wait_for_timeout(120)
                        if cur() != idx:
                            bad.append(f"desde {hk} no se vuelve al índice")
                    expect(f"las {len(heads)} entradas del índice abren su anexo y de todas se vuelve al índice" + (": " + "; ".join(bad) if bad else ""), not bad)
                    subs = page.locator("section.st:not([hidden]) a.anx-sub")
                    if subs.count():
                        badv = []
                        for j in range(subs.count()):
                            want = subs.nth(j).get_attribute("data-go")
                            subs.nth(j).click()
                            page.wait_for_timeout(120)
                            if page.evaluate("DECK.key()") != want:
                                badv.append(want)
                            page.keyboard.press("i")
                            page.wait_for_timeout(120)
                        expect(f"las {subs.count()} vistas (a, b, c…) del índice abren su diapositiva" + (": fallan " + ", ".join(badv) if badv else ""), not badv)
                    links.nth(len(heads) - 1).click()
                    page.wait_for_timeout(1800)
                    page.screenshot(path=str(OUT / "nav_2_anexo_desde_indice.png"))
                    key("ArrowUp")
                    expect("↑ vuelve al índice", cur() == idx)
                    seen = page.locator("section.st:not([hidden]) a.anx.seen").count()
                    expect("los anexos visitados quedan marcados en el índice", seen == len(heads))
                    key("1", 900)
                    expect("teclear 1 en el índice abre el anexo A1", page.evaluate("DECK.label(DECK.cur())").startswith("A1 "))
                    if len(heads) >= 10:
                        key("i")
                        key("1", 100)
                        key("0", 300)
                        expect("teclear 10 en el índice abre el anexo A10", page.evaluate("DECK.label(DECK.cur())").startswith("A10 "))
                    key("i")
                    key("ArrowRight")
                    expect("→ desde el índice entra en el primer anexo", cur() == idx + 1)
                    for _ in range(n["a"] + 2):
                        key("ArrowRight", 40)
                    expect("→ se detiene en el último anexo", cur() == idx + n["a"] - 1)
                key("b")
                expect("B vuelve a la diapositiva de la charla de la que se salió", cur() == 1)
                expect("los botones «ANNEX INDEX» y «TALK» no se ven en la charla", not page.is_visible("#toidx") and not page.is_visible("#totalk"))
                # botones «detalle -> anexo» de las diapositivas de la charla: saltan al anexo y «TALK» devuelve a la misma
                bad, nmore = [], 0
                for i in range(idx):
                    page.evaluate(f"DECK.go({i})")
                    page.wait_for_timeout(150)
                    btns = page.locator(f'section.st[data-k="{keys[i]}"] a[data-go]')
                    for j in range(btns.count()):
                        want = btns.nth(j).get_attribute("data-go")
                        if page.evaluate(f"DECK.groups[DECK.keys.indexOf('{want}')]") != "a":
                            continue
                        nmore += 1
                        try:
                            btns.nth(j).click(timeout=5000)
                        except Exception:  # noqa: BLE001
                            bad.append(f"{keys[i]}: el botón a {want} no se puede pulsar: " + str(page.evaluate(
                                "[DECK.key(), Array.from(document.querySelectorAll('#stage > section')).filter(s => !s.hidden).map(s => [s.dataset.k, s.style.cssText])]")))
                            continue
                        page.wait_for_timeout(150)
                        if page.evaluate("DECK.key()") != want:
                            bad.append(f"{keys[i]}: el botón a {want} lleva a {page.evaluate('DECK.key()')}")
                        page.click("#totalk")
                        page.wait_for_timeout(450)
                        if cur() != i:
                            bad.append(f"{keys[i]}: «TALK» no devuelve a la diapositiva de origen")
                expect(f"los {nmore} botones de detalle de la charla abren su anexo y «TALK» devuelve al origen" + (": " + "; ".join(bad) if bad else ""), not bad)
                page.evaluate("DECK.go(1)")
                page.wait_for_timeout(200)
            key("n")
            expect("N muestra las notas", page.is_visible("#notes") and len(page.text_content("#ntext").strip()) > 0)
            page.screenshot(path=str(OUT / "nav_3_notas.png"))
            key("n")
            expect("N oculta las notas", not page.is_visible("#notes"))
            go = page.locator("section.st [data-go]:not(.anx)")
            page.goto(URL + "#" + keys[-1])
            page.reload()
            wait_ready(page, log)
            expect("abrir con #clave lleva a esa diapositiva", cur() == len(keys) - 1)
            page.wait_for_timeout(2500)
            page.screenshot(path=str(OUT / "nav_4_movimiento_normal.png"))
            for typ, txt in log:
                if "GL Driver Message" not in txt:
                    fails.append(f"[nav] consola/{typ}: {txt[:200]}")
            ctx.close()
        browser.close()

    print("\n".join(notes))
    print(f"\nCapturas en {OUT}")
    if fails:
        print(f"\n{len(fails)} FALLO(S):")
        print("\n".join("  " + f for f in dict.fromkeys(fails)))
        sys.exit(1)
    print("\nTODO CORRECTO: carga sin red, consola limpia, 3D dibujado, sin desbordes a 1920×1080 ni a 1366×768, navegación completa.")


if __name__ == "__main__":
    main()
