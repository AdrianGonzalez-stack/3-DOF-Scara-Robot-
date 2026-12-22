(() => {
"use strict";
/* Motor de la presentación v2 (derivado de deck2/base_v1.html, noviembre). Sin contenido: las diapositivas llegan
   como <section class="st"> (v2/slides/*.html) y las estaciones 3D como STN (v2/stations.js, insertado más abajo).
   construir.py monta todo en un único HTML. Ver GUIA_INTEGRADOR.md. */
const QS = new URLSearchParams(location.search);
const FREEZE = QS.has("freeze") ? +QS.get("freeze") || 0 : null;      // ?freeze=12.5 -> animaciones paradas en t = 12,5 s
const RM = FREEZE !== null || !!(window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches);
const M = window.Motion || null;
const EASE = [0.65, 0, 0.35, 1], OUT = [0.22, 1, 0.36, 1];
const DEG = Math.PI / 180;
const C = { ink: "#16212b", ink2: "#4a5866", ink3: "#8a96a0", rule: "#b9c3bf", grid: "#d6ddd9", sheet: "#f5f7f4",
  orange: "#e0531c", orangeInk: "#b4410f", orangeWash: "#f7dccf", cobalt: "#2147bf", cobalt2: "#7d98e6" };
const fmt = (v, d = 1) => Number(v).toLocaleString("en-GB", { minimumFractionDigits: d, maximumFractionDigits: d });
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const sm = (u) => { u = clamp(u, 0, 1); return u * u * (3 - 2 * u); };
const lerp = (a, b, u) => a + (b - a) * u;
const warn = (...a) => console.warn("[deck]", ...a);

/* ---------- Motion (with a tiny fallback) ---------- */
function tween(from, to, o) {
  o = o || {};
  if (M) return M.animate(from, to, o);
  let stop = false; const t0 = performance.now() + (o.delay || 0) * 1000, dur = (o.duration || 0.5) * 1000;
  const step = (now) => { if (stop) return; const u = clamp((now - t0) / dur, 0, 1); if (now >= t0) o.onUpdate && o.onUpdate(from + (to - from) * u);
    if (u < 1) requestAnimationFrame(step); else o.onComplete && o.onComplete(); };
  requestAnimationFrame(step); return { stop() { stop = true; } };
}
function anim(els, kf, o) {
  if (M) return M.animate(els, kf, o);
  (els.length !== undefined ? Array.from(els) : [els]).forEach(el => { el.style.opacity = ""; el.style.transform = ""; });
  return { stop() {} };
}
const stag = (s, o) => (M ? M.stagger(s, o) : 0);
const stopA = (a) => { try { a && (a.stop ? a.stop() : a.cancel && a.cancel()); } catch (e) {} };

const NS = "http://www.w3.org/2000/svg";
function S(p, tag, at, txt) { const e = document.createElementNS(NS, tag); if (at) for (const k in at) e.setAttribute(k, at[k]); if (txt != null) e.textContent = txt; if (p) p.appendChild(e); return e; }

/* ---------- slides (the DOM is the source: order, group, title, notes) ---------- */
const sections = Array.from(document.querySelectorAll("#stage > section.st"));
const NST = sections.length;
const KEYS = sections.map(s => s.dataset.k), GROUP = sections.map(s => s.dataset.g);      // g: m main · x extras · a annex
const IDX = {}; KEYS.forEach((k, i) => { IDX[k] = i; });
const TITLES = sections.map(s => s.dataset.title || s.dataset.k);
const NOTES = sections.map(s => { const n = s.querySelector("aside.notes"); return n ? n.innerHTML.trim() : ""; });
const IS_FULL = sections.map(s => s.classList.contains("full"));
const groupIdx = (g) => KEYS.map((k, i) => i).filter(i => GROUP[i] === g);
const G = { m: groupIdx("m"), x: groupIdx("x"), a: groupIdx("a") };
const ANNEX_INDEX = G.a.length ? G.a[0] : -1;            // the first annex slide is the index
const pad2 = (n) => String(n).padStart(2, "0");
function LABEL(i) {
  const g = GROUP[i], k = G[g].indexOf(i);
  if (g === "m") return pad2(k + 1) + " / " + pad2(G.m.length);
  if (g === "x") return "E" + (k + 1) + " / E" + G.x.length;
  return i === ANNEX_INDEX ? "A · INDEX" : (sections[i].dataset.label || "A" + k) + " / A" + ANNEX_HEADS.length;
}
// annexes are numbered by construir.py (data-label: A1, A2, A7b…); a "head" is the first slide of each annex
const ANNEX_HEADS = G.a.filter(i => /^A\d+$/.test(sections[i].dataset.label || ""));
const PART_OF = (i) => GROUP[i] === "x" ? "Extras · " : "";

/* =====================================================================
   3D: the real robot
   ===================================================================== */
const META3D = (window.ROBOT_PARTS || {}).meta || {};
const TASK = META3D.task || null;
const R = { ready: false, parts: [], byName: {}, piv: {}, q: [175, 100, -30], meta: null, ghost: 0 };
const canvas = document.getElementById("gl");
let renderer = null, scene, camera, sun;
try {
  if (window.THREE) {
    renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  }
} catch (e) { renderer = null; }
const hv = document.getElementById("hview");
const Z_TABLE = TASK ? TASK.z_mesa : -68;

if (renderer) {
  scene = new THREE.Scene();
  camera = new THREE.PerspectiveCamera(30, 1, 10, 20000); camera.up.set(0, 0, 1);
  scene.add(new THREE.HemisphereLight(0xffffff, 0xb9c3bf, 0.82));
  sun = new THREE.DirectionalLight(0xffffff, 0.62); sun.position.set(520, -420, 980); sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0006; Object.assign(sun.shadow.camera, { left: -700, right: 700, top: 700, bottom: -700, near: 100, far: 3000 });
  scene.add(sun); scene.add(sun.target);
  const grid = new THREE.GridHelper(1600, 32, 0xb9c3bf, 0xd2d9d5); grid.rotation.x = Math.PI / 2; grid.position.z = Z_TABLE - 0.2; scene.add(grid);
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(3000, 3000), new THREE.ShadowMaterial({ opacity: 0.13 }));
  ground.position.z = Z_TABLE; ground.receiveShadow = true; scene.add(ground);
}

// colours by kind of part
const KIND = (n) => /^(Columna|Barra|Tornillo|acoplador|Rod)/.test(n) ? "metal" : /^(motor_dc|Servomotor|FinalCarrera|FinalJ1|Correa)/.test(n) ? "dark" : "printed";
const BASECOL = { printed: 0xf6f7f4, metal: 0xa7afb4, dark: 0x3a434b };
const ORANGE = window.THREE ? new THREE.Color(0xe0531c) : null;

function rotZ(deg, cx = 0, cy = 0) {
  const a = deg * DEG, c = Math.cos(a), s = Math.sin(a);
  return new THREE.Matrix4().set(c, -s, 0, cx - c * cx + s * cy, s, c, 0, cy - s * cx - c * cy, 0, 0, 1, 0, 0, 0, 0, 1);
}
function setPose(q1, d2, q3) {
  R.q = [q1, d2, q3];
  if (!R.ready) return;
  const QC = R.meta.q_cad, J3 = R.meta.j3_cad;
  const R1 = rotZ(q1 - QC[0]), Tz = new THREE.Matrix4().makeTranslation(0, 0, d2 - QC[1]), R3 = rotZ(q3 - QC[2], J3[0], J3[1]);
  const arm = R1.clone().multiply(Tz).multiply(R3);
  const set = (k, m) => { const p = R.piv[k]; if (p) { p.matrix.copy(m); p.matrixWorldNeedsUpdate = true; } };
  set("j1", R1); set("j2", R1.clone().multiply(Tz)); set("j3", arm); set("gripper", arm);
}
const L1 = META3D.L1 || 200, L3 = META3D.L3 || 184.98, Z0 = META3D.z0 || -40.6;
const QC = META3D.q_cad || [163.801, 186.967, 51.008];           // pose in which the CAD was exported
const HERO = [172, 140, 48];
// measured travel of the real robot (HECHOS.md): poses outside are reported in the console
const LIMITS = [[150.6, 200.7], [12, 246.6], [-110.4, 76.9]];
const inLimits = (q) => q.every((v, j) => v >= LIMITS[j][0] - 1e-6 && v <= LIMITS[j][1] + 1e-6);
const fk = (q1, d2, q3) => [L1 * Math.cos(q1 * DEG) + L3 * Math.cos((q1 + q3) * DEG), L1 * Math.sin(q1 * DEG) + L3 * Math.sin((q1 + q3) * DEG), Z0 + d2];
function ik(x, y) {
  const c3 = (x * x + y * y - L1 * L1 - L3 * L3) / (2 * L1 * L3), q3 = Math.acos(clamp(c3, -1, 1));
  let q1 = (Math.atan2(y, x) - Math.atan2(L3 * Math.sin(q3), L1 + L3 * Math.cos(q3))) / DEG;
  if (q1 < 0) q1 += 360;
  return [q1, q3 / DEG];
}

function b64(s, Type) { const bin = atob(s), n = bin.length, u8 = new Uint8Array(n); for (let i = 0; i < n; i++) u8[i] = bin.charCodeAt(i); return new Type(u8.buffer); }
function loadRobot() {
  if (!renderer) { hv.textContent = "3D unavailable"; return; }
  try {
    const J = window.ROBOT_PARTS;
    if (!J) throw new Error("ROBOT_PARTS missing");
    R.meta = J.meta;
    for (const g of ["base", "j1", "j2", "j3", "gripper", "task"]) { const p = new THREE.Group(); p.matrixAutoUpdate = false; scene.add(p); R.piv[g] = p; }
    for (const P of J.parts) {
      const iv = b64(P.v, Int16Array), pos = new Float32Array(iv.length); for (let i = 0; i < iv.length; i++) pos[i] = iv[i] * 0.1;
      const idx = b64(P.i, P.u32 ? Uint32Array : Uint16Array);
      const geo = new THREE.BufferGeometry(); geo.setAttribute("position", new THREE.BufferAttribute(pos, 3)); geo.setIndex(new THREE.BufferAttribute(idx, 1));
      geo.computeVertexNormals(); geo.computeBoundingBox();
      const kind = KIND(P.name), base = new THREE.Color(BASECOL[kind]);
      const mat = new THREE.MeshStandardMaterial({ color: base.clone(), roughness: kind === "metal" ? 0.45 : 0.9, metalness: kind === "metal" ? 0.35 : 0.0,
        polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 1, emissive: new THREE.Color(0x000000) });
      const mesh = new THREE.Mesh(geo, mat); mesh.castShadow = true; mesh.receiveShadow = true;
      const edges = new THREE.LineSegments(new THREE.EdgesGeometry(geo, 28), new THREE.LineBasicMaterial({ color: 0x16212b, transparent: true, opacity: 0.42 }));
      mesh.add(edges);
      R.piv[P.group].add(mesh);
      const c = new THREE.Vector3(); geo.boundingBox.getCenter(c);
      const part = { name: P.name, group: P.group, mesh, mat, edges, base, hl: 0, hlFrom: 0, hlTo: 0, flash: 0, center: c, lift: 0, ex: [0, 0, 0] };
      R.parts.push(part); R.byName[P.name] = part;
    }
    R.nRobot = R.parts.filter(p => p.group !== "task").length;
    R.ready = true; setPose(...R.q); applyLook();
    canvas.style.opacity = 0; setCanvas(STATIONS[cur].canvas !== 0, false);
    hud(cur); enterRobot(cur, true);
    STATIONS.forEach((st, i) => (st.callouts || []).forEach(c => { if (c.part && !R.byName[c.part]) warn("slide '" + KEYS[i] + "': callout part not in the model:", c.part); }));
    STATIONS.forEach((st, i) => (st._names || []).forEach(s => { if (!R.parts.some(p => p.name.startsWith(s))) warn("slide '" + KEYS[i] + "': hl/hide/fly name matches no part:", s); }));
  } catch (e) { hv.textContent = "3D model not loaded: " + (e && e.message ? e.message : e); console.error("[deck] 3D model not loaded", e); }
}

/* ---------- task props: three cubes (the pedestals are parts of group "task") ---------- */
const props = { cubes: [] };
if (renderer) {
  for (let k = 0; k < 3; k++) {
    const m = new THREE.Mesh(new THREE.BoxGeometry(25, 25, 25), new THREE.MeshStandardMaterial({ color: 0x2147bf, roughness: 0.7 }));
    m.castShadow = true; m.add(new THREE.LineSegments(new THREE.EdgesGeometry(m.geometry), new THREE.LineBasicMaterial({ color: 0x16212b, transparent: true, opacity: 0.6 })));
    m.visible = false; scene.add(m); props.cubes.push(m);
  }
}
const PHI0 = 94.85;                                    // jaw closing direction relative to the forearm (deg)
// states: one per cube, "pick" (on its pick pedestal) · "pile" (stacked, in order) · "held" (in the gripper) · "none"
function setCubes(states, q) {
  if (!renderer || !TASK) return; let lvl = 0;
  props.cubes.forEach((m, k) => {
    const s = states ? states[k] : "none"; m.visible = !!s && s !== "none"; if (!m.visible) return;
    if (s === "pick") { const p = TASK.picks[k]; m.position.set(p.x, p.y, TASK.z_mesa + TASK.h_rec + 12.5); m.rotation.z = p.psi * DEG; }
    else if (s === "pile") { const p = TASK.pile; m.position.set(p.x, p.y, TASK.z_mesa + TASK.h_pil + 12.5 + 25 * lvl++); m.rotation.z = p.psi * DEG; }
    else if (s === "held") { const qq = q || R.q, p = fk(...qq); m.position.set(p[0], p[1], p[2] - 5 + 12.5); m.rotation.z = (qq[0] + qq[2] + PHI0) * DEG; }
  });
}
const CUBE_SETS = { start: ["pick", "pick", "pick"], stacked: ["pile", "pile", "pile"] };
let showNow = {};
function show(which) {
  showNow = which || {};
  if (R.ready) for (const p of R.parts) if (p.group === "task") p.mesh.visible = !!showNow.task;
  const c = showNow.cubes; setCubes(typeof c === "string" ? CUBE_SETS[c] : c || null);
}

// look: highlight (orange), ghost (edges only), flash, lift (fly-in offset), ex (exploded / jaw offset)
function applyLook() {
  if (!R.ready) return;
  for (const p of R.parts) {
    p.mat.color.copy(p.base).lerp(ORANGE, p.hl);
    p.mat.emissive.setRGB(0.9 * p.flash, 0.33 * p.flash, 0.1 * p.flash);
    const op = 1 - 0.93 * R.ghost; p.mat.opacity = op; p.mat.transparent = op < 0.999; p.mat.depthWrite = op > 0.5;
    p.edges.material.opacity = 0.42 + 0.4 * R.ghost;
    p.mesh.castShadow = op > 0.5;
    p.mesh.position.set(p.ex[0], p.ex[1], p.ex[2] + p.lift);
  }
}
let hlAnim = null;
function setHL(pred, dur = 0.6) {
  if (!R.ready) return; stopA(hlAnim);
  for (const p of R.parts) { p.hlFrom = p.hl; p.hlTo = pred && pred(p.name) ? 1 : 0; }
  if (RM) { for (const p of R.parts) p.hl = p.hlTo; applyLook(); return; }
  hlAnim = tween(0, 1, { duration: dur, ease: OUT, onUpdate: (u) => { for (const p of R.parts) p.hl = lerp(p.hlFrom, p.hlTo, u); applyLook(); } });
}
let ghostAnim = null;
function setGhost(g, dur = 0.8) { stopA(ghostAnim); if (RM || !R.ready) { R.ghost = g; applyLook(); return; } const g0 = R.ghost;
  ghostAnim = tween(0, 1, { duration: dur, ease: OUT, onUpdate: (u) => { R.ghost = lerp(g0, g, u); applyLook(); } }); }
const isAny = (...pre) => (n) => pre.some(p => n.startsWith(p));
const asPred = (h) => !h ? null : typeof h === "function" ? h : h instanceof RegExp ? (n) => h.test(n) : isAny(...[].concat(h));

/* ---------- jaws: s = travel of each jaw from closed, mm (12.5 holds a 25 mm cube, 18 is fully open) ---------- */
const JAW_DIR = [Math.cos((QC[0] + QC[2] + PHI0) * DEG), Math.sin((QC[0] + QC[2] + PHI0) * DEG)];
function setJaw(s) {
  if (!R.ready) return;
  [["Mordaza_v2#1", 1], ["Cremallera_v2#1", 1], ["Mordaza_v2#2", -1], ["Cremallera_v2#2", -1]].forEach(([n, k]) => { const p = R.byName[n]; if (p) { p.ex[0] = JAW_DIR[0] * s * k; p.ex[1] = JAW_DIR[1] * s * k; } });
  applyLook();
}

/* ---------- camera ---------- */
const cam = { az: 100, el: 22, dist: 2000, tx: -100, ty: 0, tz: 120, shift: 0.2, orbit: 0 };
const ROBOT_BOX = [[-430, -270, -68], [190, 150, 470]];
function camFor(st) {
  const W = innerWidth, H = innerHeight, a = st.a || 0.55, fov = 30;
  const b = st.box || ROBOT_BOX, cx = (b[0][0] + b[1][0]) / 2, cy = (b[0][1] + b[1][1]) / 2, cz = (b[0][2] + b[1][2]) / 2;
  const R0 = 0.5 * Math.hypot(b[1][0] - b[0][0], b[1][1] - b[0][1], b[1][2] - b[0][2]);
  const narrow = W < 760;
  const area = narrow ? 1 : a, vf = fov * DEG, hf = 2 * Math.atan(Math.tan(vf / 2) * (area * W) / (narrow ? H * 0.55 : H));
  const dist = R0 / Math.sin(Math.min(vf, hf) / 2) * (st.zoom || 0.84);
  return { az: st.az, el: st.el, dist, tx: cx, ty: cy, tz: cz, shift: narrow ? 0 : 0.5 - area / 2, vshift: narrow ? -0.2 : (st.up || 0), orbit: st.orbit || 0 };
}
let camAnim = null;
function flyTo(st, instant) {
  const to = camFor(st); stopA(camAnim);
  if (instant || RM) { Object.assign(cam, to); return; }
  const from = Object.assign({}, cam); let daz = to.az - from.az; daz = ((daz + 540) % 360) - 180;
  const dist = Math.hypot(to.tx - from.tx, to.ty - from.ty, to.tz - from.tz) + Math.abs(daz) * 4 + Math.abs(to.el - from.el) * 4;
  camAnim = tween(0, 1, { duration: 1.25 + Math.min(0.6, dist / 1600), ease: EASE, onUpdate: (u) => {
    cam.az = from.az + daz * u; cam.el = lerp(from.el, to.el, u); cam.dist = lerp(from.dist, to.dist, u) * (1 + 0.12 * Math.sin(Math.PI * u));
    cam.tx = lerp(from.tx, to.tx, u); cam.ty = lerp(from.ty, to.ty, u); cam.tz = lerp(from.tz, to.tz, u);
    cam.shift = lerp(from.shift, to.shift, u); cam.vshift = lerp(from.vshift || 0, to.vshift || 0, u); cam.orbit = lerp(from.orbit, to.orbit, u); } });
}
function placeCamera(t) {
  const W = innerWidth, H = innerHeight;
  const az = (cam.az + (RM ? 0 : cam.orbit * Math.sin(t * 0.12))) * DEG, el = cam.el * DEG;
  camera.position.set(cam.tx + cam.dist * Math.cos(el) * Math.cos(az), cam.ty + cam.dist * Math.cos(el) * Math.sin(az), cam.tz + cam.dist * Math.sin(el));
  camera.lookAt(cam.tx, cam.ty, cam.tz);
  camera.aspect = W / H; camera.setViewOffset(W, H, -cam.shift * W, (cam.vshift || 0) * H, W, H); camera.updateProjectionMatrix();
  camera.updateMatrixWorld();
}

/* ---------- callouts anchored to parts ---------- */
const coBox = document.getElementById("callouts"), leaders = document.getElementById("leaders");
let callouts = [];
function setCallouts(list) {
  callouts.forEach(c => { c.el.remove(); c.line.remove(); c.dot.remove(); }); callouts = [];
  (list || []).forEach((c, k) => {
    const el = document.createElement("div"); el.className = "co" + (c.hot ? " hot" : ""); el.innerHTML = `<b>${c.t}</b>${c.s ? `<span>${c.s}</span>` : ""}`;
    coBox.appendChild(el);
    const line = S(leaders, "line", { stroke: c.hot ? C.orange : C.ink, "stroke-width": 1.5 });
    const dot = S(leaders, "circle", { r: 4, fill: c.hot ? C.orange : C.ink });
    const o = Object.assign({ el, line, dot, k }, c); callouts.push(o);
    if (!RM) { el.style.opacity = 0; run(tween(0, 1, { duration: 0.5, delay: 0.9 + k * 0.12, ease: OUT, onUpdate: v => { el.style.opacity = v; } })); }
  });
}
const v3 = window.THREE ? new THREE.Vector3() : null;
function updateCallouts() {
  const W = innerWidth, H = innerHeight, u = Math.min(W / 100, H / 56.25);
  for (const c of callouts) {
    let p = null;
    if (c.part && R.byName[c.part]) { const P = R.byName[c.part]; v3.copy(P.center); P.mesh.updateWorldMatrix(true, false); v3.applyMatrix4(P.mesh.matrixWorld); p = v3; }
    else if (c.at) { v3.set(...c.at); p = v3; }
    if (!p || !R.ready && c.part) { c.el.style.visibility = "hidden"; c.line.setAttribute("opacity", 0); c.dot.setAttribute("opacity", 0); continue; }
    p.project(camera);
    const x = (p.x + 1) / 2 * W, y = (1 - p.y) / 2 * H, lx = clamp(x + c.dx * u, 8, W - 260), ly = clamp(y + c.dy * u, 8, H - 60);
    c.el.style.visibility = "visible"; c.el.style.transform = `translate(${lx.toFixed(1)}px, ${ly.toFixed(1)}px)`;
    const bw = c.el.offsetWidth, bh = c.el.offsetHeight, ax = lx + (x < lx ? 0 : bw), ay = ly + bh / 2;
    c.line.setAttribute("x1", x); c.line.setAttribute("y1", y); c.line.setAttribute("x2", ax); c.line.setAttribute("y2", ay); c.line.setAttribute("opacity", c.el.style.opacity || 1);
    c.dot.setAttribute("cx", x); c.dot.setAttribute("cy", y); c.dot.setAttribute("opacity", c.el.style.opacity || 1);
  }
}

/* ---------- pose control ---------- */
let poseAnim = null, live = null, liveT0 = 0;
function poseTo(q, dur, done) {
  stopA(poseAnim); const q0 = R.q.slice();
  let d = q[0] - q0[0]; d = ((d + 540) % 360) - 180;
  if (RM || !dur) { setPose(q0[0] + d, q[1], q[2]); done && done(); return; }
  poseAnim = tween(0, 1, { duration: dur, ease: EASE, onUpdate: (u) => setPose(q0[0] + d * u, lerp(q0[1], q[1], u), lerp(q0[2], q[2], u)), onComplete: () => done && done() });
}
function keyed(keys, t, loop) {
  const Tn = keys[keys.length - 1][0]; t = loop ? ((t % Tn) + Tn) % Tn : Math.min(t, Tn);
  for (let k = 0; k < keys.length - 1; k++) { const [ta, qa] = keys[k], [tb, qb] = keys[k + 1];
    if (t <= tb) { const u = sm((t - ta) / ((tb - ta) || 1)); return qa.map((v, j) => v + (qb[j] - v) * u); } }
  return keys[keys.length - 1][1].slice();
}

/* ---------- ready-made station: the stacking task as a CAD animation (nominal poses of the squares, compressed time) ----------
   taskDemo({ zsafe: 100, zpick: 20, speed: 1, readout: "id-of-a-.readout-element" })  ->  fields to spread into a station */
function taskDemo(o) {
  o = Object.assign({ zsafe: 100, zpick: 20, speed: 1, readout: null }, o || {});
  if (!TASK) return {};
  const OPEN = 17, GRIP = 12.5, pile = TASK.pile, keys = [], ev = [], st = ["pick", "pick", "pick"];
  let t = 0;
  const add = (dt, q, jaw, label) => { t += dt; keys.push([t, q]); ev.push([t, jaw, st.slice(), label]); };
  add(0, [pile.q1, o.zsafe, pile.q3], OPEN, "Start");
  TASK.picks.forEach((p, i) => {
    const n = "Cube " + (i + 1) + " · ", zp = o.zpick + (TASK.h_pil - TASK.h_rec) + 25 * i;
    add(1.8, [p.q1, o.zsafe, p.q3], OPEN, n + "move over " + p.sq);
    add(1.4, [p.q1, o.zpick, p.q3], OPEN, n + "Z down");
    st[i] = "held"; add(0.5, [p.q1, o.zpick, p.q3], GRIP, n + "grip");
    add(1.4, [p.q1, o.zsafe, p.q3], GRIP, n + "Z up");
    add(2.2, [pile.q1, o.zsafe, pile.q3], GRIP, n + "move over the stack (" + pile.sq + ")");
    add(1.2, [pile.q1, zp, pile.q3], GRIP, n + "Z down");
    st[i] = "pile"; add(0.5, [pile.q1, zp, pile.q3], OPEN, n + "release");
    add(1.2, [pile.q1, o.zsafe, pile.q3], OPEN, n + "Z up");
  });
  add(2.5, [pile.q1, o.zsafe, pile.q3], OPEN, "Done");
  const T = t;
  return { q0: keys[0][1], show: { task: 1, cubes: "start" },
    tick(tt) { tt = (tt * o.speed) % T; const q = keyed(keys, tt, false);
      let k = 0; while (k < ev.length - 1 && ev[k + 1][0] <= tt) k++;
      const a = ev[k], b = ev[Math.min(k + 1, ev.length - 1)], u = b[0] > a[0] ? (tt - a[0]) / (b[0] - a[0]) : 0;
      setJaw(lerp(a[1], b[1], u)); setCubes(a[2], q);
      const ro = o.readout && document.getElementById(o.readout); if (ro && ro.textContent !== b[3]) ro.textContent = b[3];
      return q; },
    leave() { setJaw(0); } };
}

const SELK = (k, sel) => document.querySelectorAll(`.st[data-k="${k}"] ${sel}`);

/* =====================================================================
   Stations (v2/stations.js is inserted here by construir.py; it must define STN)
   ===================================================================== */
/*__STATIONS__*/

const DEFAULTS = {
  full: { az: 104, el: 20, q0: HERO, canvas: 0, view: "Figure" },
  wide: { az: 100, el: 20, orbit: 12, a: 0.42, q0: HERO, ghost: 0.86, view: "Iso" },
  std: { az: 104, el: 20, orbit: 10, q0: HERO, view: "Iso" } };
for (const k in STN) if (!(k in IDX)) warn("stations.js: station '" + k + "' has no slide (slides/*_" + k + ".html)");
const STATIONS = KEYS.map((k, i) => {
  const sec = sections[i], d = DEFAULTS[IS_FULL[i] ? "full" : sec.classList.contains("wide") ? "wide" : "std"];
  const st = Object.assign({}, d, STN[k] || {});
  if (IS_FULL[i] && st.canvas === undefined) st.canvas = 0;
  st._names = [].concat(st.hl || [], st.hide || [], st.fly || [], ...(st.phases || []).map(p => p.hl || [])).filter(s => typeof s === "string");
  st.hl = asPred(st.hl);
  if (st.hide && !(st.hide instanceof RegExp)) st.hide = new RegExp("^(" + [].concat(st.hide).map(s => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|") + ")");
  if (st.poses) { if (!st.q0) st.q0 = st.poses[0][1]; st.poses.forEach(p => { if (!inLimits(p[1])) warn("slide '" + k + "': pose outside the measured travel:", p[1]); }); }
  if (st.q0 && !inLimits(st.q0)) warn("slide '" + k + "': q0 outside the measured travel:", st.q0);
  if (st.phases) { let t = 0; st.phases.forEach(p => { p.t0 = t; t += p.t || 4; p.pred = asPred(p.hl); }); st.phT = t; }
  return st;
});
const VIEWS = STATIONS.map((st, i) => sections[i].dataset.view || st.view || "Iso");

/* ---------- station switching ---------- */
let cur = 0, running = [];
const run = (a) => { if (a) running.push(a); return a; };

function revealIn(i) {
  const sec = sections[i]; stopA(sec._out); sec._out = null; sec.hidden = false; sec.style.opacity = 1; sec.style.transform = "";
  if (RM) { finalizeSec(sec); return; }
  const rv = sec.querySelectorAll(".rv"); rv.forEach(e => { e.style.opacity = 0; });
  sec.querySelectorAll(".dr").forEach(e => { e.style.strokeDasharray = "1"; e.style.strokeDashoffset = "1"; });
  sec.querySelectorAll(".fd").forEach(e => { e.style.opacity = 0; });
  sec.querySelectorAll(".stamp").forEach(e => { e.style.opacity = 0; });
  sec.querySelectorAll("[data-count]").forEach(e => { e.textContent = fmt(0, +(e.dataset.dec || 0)); });
  if (rv.length) run(anim(rv, { opacity: [0, 1], y: [28, 0] }, { duration: 0.7, delay: stag(0.07, { startDelay: 0.35 }), ease: OUT }));
  sec.querySelectorAll(".dr").forEach(e => run(tween(1, 0, { duration: 0.9, delay: 0.7 + +(e.dataset.d || 0), ease: [0.45, 0, 0.2, 1], onUpdate: v => { e.style.strokeDashoffset = v; }, onComplete: () => { e.style.strokeDasharray = ""; e.style.strokeDashoffset = ""; } })));
  sec.querySelectorAll(".fd").forEach(e => run(tween(0, 1, { duration: 0.6, delay: 0.7 + +(e.dataset.d || 0), ease: "easeOut", onUpdate: v => { e.style.opacity = v; } })));
  sec.querySelectorAll(".stamp").forEach((e, k) => run(anim(e, { opacity: [0, 1], scale: [1.9, 1], rotate: [-20, -4] }, { delay: 1.0 + k * 0.16, type: "spring", stiffness: 420, damping: 16 })));
  sec.querySelectorAll("[data-count]").forEach((e, k) => { const to = +e.dataset.count, d = +(e.dataset.dec || 0);
    run(tween(0, to, { duration: 1.3, delay: 0.8 + k * 0.08, ease: OUT, onUpdate: v => { e.textContent = fmt(v, d); }, onComplete: () => { e.textContent = fmt(to, d); } })); });
}
function finalizeSec(sec) {
  sec.querySelectorAll(".rv,.fd,.stamp").forEach(e => { e.style.opacity = ""; e.style.transform = ""; });
  sec.querySelectorAll(".dr").forEach(e => { e.style.strokeDasharray = ""; e.style.strokeDashoffset = ""; });
  sec.querySelectorAll("[data-count]").forEach(e => { e.textContent = fmt(+e.dataset.count, +(e.dataset.dec || 0)); });
}
function revealOut(i) {
  const sec = sections[i]; if (sec.hidden) return;
  if (RM) { sec.hidden = true; return; }
  sec._out = anim(sec, { opacity: [1, 0], y: [0, -14] }, { duration: 0.32, ease: "easeIn" });
  setTimeout(() => { if (cur !== i) { sec.hidden = true; sec.style.transform = ""; finalizeSec(sec); } }, 400);
}

let canvasAnim = null;
function setCanvas(on, instant) {
  stopA(canvasAnim); const from = +(canvas.style.opacity === "" ? 1 : canvas.style.opacity), to = on ? 1 : 0;
  coBox.style.display = leaders.style.display = on ? "" : "none";
  if (instant || RM || from === to) { canvas.style.opacity = to; return; }
  canvasAnim = tween(from, to, { duration: 0.5, ease: "easeOut", onUpdate: v => { canvas.style.opacity = v; } });
}
function phaseTick(st, i, t) {
  const tt = t % st.phT; let ph = 0; st.phases.forEach((p, k) => { if (tt >= p.t0) ph = k; });
  if (ph === st._ph) return; st._ph = ph;
  setHL(st.phases[ph].pred);
  sections[i].querySelectorAll("[data-ph]").forEach(f => f.classList.toggle("on", +f.dataset.ph === ph));
  callouts.forEach((c) => { const on = c.ph === ph; if (c.ph === undefined) return; c.el.classList.toggle("hot", on); c.line.setAttribute("stroke", on ? C.orange : C.ink); c.dot.setAttribute("fill", on ? C.orange : C.ink); });
}
function stationTick(st, i, t) {
  if (st.phases) phaseTick(st, i, t);
  if (st.tick) return st.tick(t);
  if (st.poses) return keyed(st.poses, t, true);
  return null;
}
function enterRobot(i, fromLoad) {
  const st = STATIONS[i];
  if (renderer) { show(st.show || {}); setHL(st.hl || null); setGhost(st.ghost || 0); setCallouts(st.callouts); setCanvas(st.canvas !== 0, fromLoad && !R.ready); }
  if (R.ready) { for (const p of R.parts) if (p.group !== "task") p.mesh.visible = !(st.hide && st.hide.test(p.name)); setJaw(st.jaw || 0);
    if (st.fly) { const pred = asPred(st.fly), fly = R.parts.filter(p => pred(p.name));
      if (!RM) fly.forEach((p, k) => { p.lift = 320; run(tween(320, 0, { delay: 0.5 + k * 0.18, type: "spring", stiffness: 140, damping: 16, onUpdate: v => { p.lift = v; applyLook(); } })); }); applyLook(); } }
  st._ph = -1;
  st.enter && st.enter();
  const q0 = st.q0 || (st.q0f ? st.q0f() : R.q);
  live = null;
  const hasTick = st.tick || st.poses || st.phases;
  poseTo(q0, fromLoad ? 0 : 1.3, () => { if (cur === i && hasTick) { liveT0 = performance.now(); live = st; } });
}
function leaveRobot(i) {
  const st = STATIONS[i]; st.leave && st.leave(); live = null;
  if (st.phases) sections[i].querySelectorAll("[data-ph]").forEach(f => f.classList.remove("on"));
  if (R.ready && st.fly) { R.parts.forEach(p => { p.lift = 0; }); applyLook(); }
}
function go(i) {
  i = clamp(i, 0, NST - 1); if (i === cur) return;
  const prev = cur; cur = i;
  running.forEach(stopA); running = [];
  leaveRobot(prev);
  revealOut(prev); revealIn(i); hud(i);
  if (renderer) flyTo(STATIONS[i]);
  enterRobot(i, false);
  try { history.replaceState(null, "", "#" + KEYS[i]); } catch (e) {}
}
/* Navigation. Two sequences: the talk (main, then extras) and the annexes. Arrows never cross from one to the other.
   B: talk <-> annexes (enters at the index, returns to the slide you left) · A or I: annex index · E: extras <-> main */
const SEQ = (i) => GROUP[i] === "a" ? "a" : "t";
let lastTalk = 0, lastMain = 0;
const next = () => { if (cur + 1 < NST && SEQ(cur + 1) === SEQ(cur)) go(cur + 1); };
const prev = () => { if (cur > 0 && SEQ(cur - 1) === SEQ(cur)) go(cur - 1); };
function jump(i) { if (i < 0 || i >= NST) return; if (SEQ(cur) === "t" && SEQ(i) === "a") lastTalk = cur; go(i); }
const toIndex = () => { if (ANNEX_INDEX >= 0) jump(ANNEX_INDEX); };
const toggleAnnex = () => { if (SEQ(cur) === "t") toIndex(); else go(lastTalk); };
const toggleExtras = () => { if (!G.x.length) return; if (GROUP[cur] === "x") go(lastMain); else { if (GROUP[cur] === "m") lastMain = cur; jump(G.x[0]); } };
function goKey(k) {
  if (k === "@index") return toIndex();
  if (k === "@back") return go(lastTalk);
  if (k in IDX) return jump(IDX[k]);
  warn("data-go: unknown slide key '" + k + "'");
}

const hudEl = document.getElementById("hud");
function hud(i) {
  document.getElementById("hsheet").textContent = LABEL(i);
  document.getElementById("htitle").textContent = PART_OF(i) + TITLES[i];
  hv.textContent = VIEWS[i] + " · " + (R.ready ? R.nRobot + " parts" : renderer ? "loading…" : "no 3D");
  document.querySelectorAll("#mini button").forEach((b) => { const k = +b.dataset.i; b.classList.toggle("on", k === i); if (k === i) b.classList.add("seen"); });
  document.getElementById("nnum").textContent = LABEL(i);
  document.getElementById("ntext").innerHTML = NOTES[i] || "<i>(sin notas)</i>";
  document.body.classList.toggle("fullmode", IS_FULL[i]);
  document.body.dataset.group = GROUP[i];
  document.getElementById("toidx").hidden = !(GROUP[i] === "a" && i !== ANNEX_INDEX);
  document.getElementById("totalk").hidden = GROUP[i] !== "a";
  if (GROUP[i] === "a" && i !== ANNEX_INDEX && ANNEX_INDEX >= 0) sections[ANNEX_INDEX].querySelectorAll('[data-go="' + KEYS[i] + '"]').forEach(a => a.classList.add("seen"));
  document.documentElement.style.setProperty("--s", Math.max(1, Math.min(innerWidth / 1366, innerHeight / 768)).toFixed(3));
  const r = hudEl.getBoundingClientRect();
  document.documentElement.style.setProperty("--hud-w", Math.ceil(r.width) + "px");
  document.documentElement.style.setProperty("--hud-h", Math.ceil(r.height) + "px");
}

/* ---------- render loop ---------- */
function frame(now) {
  const t = now / 1000;
  if (live) { const q = stationTick(live, cur, FREEZE !== null ? FREEZE : RM ? 0 : (now - liveT0) / 1000); if (q && R.ready) setPose(q[0], q[1], q[2]); }
  if (renderer && canvas.style.opacity !== "0") {
    const W = innerWidth, H = innerHeight;
    if (canvas.width !== Math.round(W * renderer.getPixelRatio()) || canvas.height !== Math.round(H * renderer.getPixelRatio())) renderer.setSize(W, H, false);
    placeCamera(t); renderer.render(scene, camera); updateCallouts();
  }
  requestAnimationFrame(frame);
}

/* ---------- controls ---------- */
const mini = document.getElementById("mini");
for (const g of ["m", "x", "a"]) { if (!G[g].length) continue; const row = document.createElement("div"); row.className = "minirow g-" + g;
  // with many annexes the minimap keeps only the square of the annex index (the index itself is the navigation)
  for (const k of (g === "a" && G.a.length > 16 ? G.a.slice(0, 1) : G[g])) { const b = document.createElement("button"); b.type = "button"; b.dataset.i = k; b.title = LABEL(k) + " · " + TITLES[k]; b.setAttribute("aria-label", "Sheet " + LABEL(k) + ": " + TITLES[k]);
    b.addEventListener("click", (e) => { e.stopPropagation(); jump(k); }); row.appendChild(b); }
  mini.appendChild(row); }
const notes = document.getElementById("notes");
document.getElementById("bnotes").addEventListener("click", (e) => { e.stopPropagation(); notes.hidden = !notes.hidden; });
document.getElementById("toidx").addEventListener("click", (e) => { e.stopPropagation(); toIndex(); });
document.getElementById("totalk").addEventListener("click", (e) => { e.stopPropagation(); go(lastTalk); });
// on the annex index, typing a number opens that annex (two digits within 0.7 s for A10 and above)
let numBuf = "", numTimer = null;
function typeNumber(d) {
  clearTimeout(numTimer); numBuf += d;
  const byNum = (k) => ANNEX_HEADS.find(i => sections[i].dataset.label === "A" + k), maxN = Math.max(0, ...ANNEX_HEADS.map(i => +sections[i].dataset.label.slice(1)));
  const n = +numBuf, fire = () => { const k = +numBuf; numBuf = ""; const i = byNum(k); if (i !== undefined) go(i); };
  if (n * 10 > maxN || numBuf.length >= 2) fire(); else numTimer = setTimeout(fire, 700);
}
["hud", "notes", "keys"].forEach(id => document.getElementById(id).addEventListener("click", e => e.stopPropagation()));
const keysEl = document.getElementById("keys"); let hinted = false;
const fadeHint = () => { if (!hinted) { hinted = true; keysEl.style.opacity = "0.35"; } };
let downX = null, swiped = false;
const stage = document.getElementById("stage");
stage.addEventListener("pointerdown", (e) => { downX = e.clientX; swiped = false; });
stage.addEventListener("pointerup", (e) => { if (downX !== null && Math.abs(e.clientX - downX) > 60) { swiped = true; (e.clientX < downX ? next : prev)(); fadeHint(); } downX = null; });
stage.addEventListener("click", (e) => {
  if (swiped) { swiped = false; return; }
  const g = e.target.closest && e.target.closest("[data-go]");
  if (g) { e.preventDefault(); goKey(g.dataset.go); return; }
  fadeHint(); next(); });
document.addEventListener("keydown", (e) => {
  if (e.altKey || e.ctrlKey || e.metaKey) return;
  const onGo = e.target.closest && e.target.closest("[data-go]");
  if ((e.key === "Enter" || e.key === " ") && onGo) { e.preventDefault(); goKey(onGo.dataset.go); return; }
  if ((e.key === "Enter" || e.key === " ") && e.target.closest && e.target.closest("button")) return;
  const k = e.key, seq = G.a.length && SEQ(cur) === "a" ? G.a : G.m.concat(G.x);
  if (k === "ArrowRight" || k === " " || k === "PageDown" || k === "Enter") { e.preventDefault(); next(); }
  else if (k === "ArrowLeft" || k === "PageUp" || k === "Backspace") { e.preventDefault(); prev(); }
  else if (k === "Home") go(seq[0]); else if (k === "End") go(seq[seq.length - 1]);
  else if (k === "b" || k === "B") toggleAnnex();
  else if (k === "a" || k === "A" || k === "i" || k === "I" || (k === "ArrowUp" && GROUP[cur] === "a")) toIndex();
  else if (k === "e" || k === "E") toggleExtras();
  else if (cur === ANNEX_INDEX && /^[0-9]$/.test(k)) typeNumber(k);
  else if (k === "n" || k === "N") notes.hidden = !notes.hidden;
  else if (k === "f" || k === "F") { try { if (document.fullscreenElement) document.exitFullscreen(); else document.documentElement.requestFullscreen().catch(() => {}); } catch (err) {} }
  else return;
  fadeHint();
});
addEventListener("resize", () => { if (renderer) { stopA(camAnim); Object.assign(cam, camFor(STATIONS[cur])); } hud(cur); });
const fromHash = () => { const h = decodeURIComponent((location.hash || "").slice(1)); const m = /^sheet-(\d{1,2})$/.exec(h); return m ? clamp(+m[1], 0, NST - 1) : h in IDX ? IDX[h] : -1; };
addEventListener("hashchange", () => { const i = fromHash(); if (i >= 0 && i !== cur) jump(i); });

/* ---------- start ---------- */
cur = Math.max(0, fromHash());
if (SEQ(cur) === "a") lastTalk = 0;
sections.forEach((s, k) => { s.hidden = k !== cur; });
hud(cur); revealIn(cur);
if (renderer) { Object.assign(cam, camFor(STATIONS[cur])); if (STATIONS[cur].canvas === 0) setCanvas(false, true); }
setPose(...(STATIONS[cur].q0 || HERO));
// for the verifier (verificar.py) and for debugging from the console
window.DECK = { go, jump, goKey, keys: KEYS, groups: GROUP, cur: () => cur, key: () => KEYS[cur], ready: () => R.ready, parts: () => R.parts.map(p => p.name),
  label: LABEL, pose: () => R.q.slice(), limits: LIMITS, R,
  // fraction of the canvas covered by the 3D drawing (0 = nothing drawn); used by verificar.py
  probe() { if (!renderer) return -1; placeCamera(0); renderer.render(scene, camera); const gl = renderer.getContext(), w = gl.drawingBufferWidth, h = gl.drawingBufferHeight, px = new Uint8Array(w * h * 4);
    gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px); let n = 0, tot = 0; for (let i = 3; i < px.length; i += 4 * 13) { tot++; if (px[i] > 8) n++; } return n / tot; } };
requestAnimationFrame(frame);
loadRobot();
})();
