import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { CSS2DRenderer, CSS2DObject } from 'three/addons/renderers/CSS2DRenderer.js';
import { RoomEnvironment } from 'three/addons/environments/RoomEnvironment.js';

{
const $ = id => document.getElementById(id);
const stage = $('stage'), statusEl = $('status');
// plan coords (x right, y back, z up) <-> three coords (x, y up, z toward the street)
const P2T = (x, y, z) => new THREE.Vector3(x, z, -y);
const T2P = v => ({ x: v.x, y: -v.z, z: v.y });

// ---------------------------------------------------------------- renderer and scene
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.05;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
stage.prepend(renderer.domElement);
const labels = new CSS2DRenderer({ element: $('labels') });

const scene = new THREE.Scene();
const pmrem = new THREE.PMREMGenerator(renderer);
scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
scene.add(new THREE.HemisphereLight(0xdfefff, 0x6b7a5a, 0.9));
const sun = new THREE.DirectionalLight(0xfff4e0, 2.4);
sun.position.set(-8, 16, 12);
sun.target.position.set(2, 0, -2);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left: -12, right: 12, top: 12, bottom: -12, near: 1, far: 50 });
sun.shadow.bias = -0.0004;
scene.add(sun, sun.target);

const camera = new THREE.PerspectiveCamera(45, 1, 0.05, 200);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.maxPolarAngle = Math.PI * 0.495;
controls.minDistance = 1.5; controls.maxDistance = 45;

function resize() {
  const w = stage.clientWidth, h = stage.clientHeight;
  renderer.setSize(w, h); labels.setSize(w, h);
  camera.aspect = w / h; camera.updateProjectionMatrix();
}
new ResizeObserver(resize).observe(stage);

// ---------------------------------------------------------------- unit
// web/units.json lists the houses the page can show: [{"slug": "...", "label": "..."}]
const UNITS = await fetch('units.json').then(r => r.json()).then(a => a.map(u => [u.slug, u.label])).catch(() => []);
const SLUGS = UNITS.map(u => u[0]);
const fromHash = decodeURIComponent(location.hash.slice(1));
let UNIT = SLUGS.includes(fromHash) ? fromHash : (() => { try { return localStorage.getItem('house-unit'); } catch { return null; } })();
if (!SLUGS.includes(UNIT)) UNIT = SLUGS[0];
// storage names per house: furniture layout and repair pins
const keysFor = u => ({ layout: u + '-layout', pins: u + '-pins', col: 'pins-' + u, doc: 'layout/' + u });
let K = keysFor(UNIT);
const unitSel = $('unit');
unitSel.innerHTML = UNITS.map(([v, l]) => `<option value="${v}">${l}</option>`).join('');
unitSel.value = UNIT;
unitSel.onchange = () => switchUnit(unitSel.value);
window.addEventListener('hashchange', () => { const h = decodeURIComponent(location.hash.slice(1)); if (SLUGS.includes(h) && h !== UNIT) switchUnit(h); });

// ---------------------------------------------------------------- state
let plan = null, model = null;
const furn = {};        // id -> {root, def}
let layout = {};        // id -> {x,y,rot}  (plan metres, degrees)
let pins = [];          // [{id,n,note,month,room,surface,level,x,y,z}]
let db = null, mode = 'look', selected = null;
const toggles = { roof: true, sf: true, nb: true, furn: true, dims: false };

const months = (() => {
  const out = [['', 'Not set']], d = new Date();
  for (let i = 1; i <= 12; i++) {
    const m = new Date(d.getFullYear(), d.getMonth() + i, 1);
    out.push([`${m.getFullYear()}-${String(m.getMonth() + 1).padStart(2, '0')}`, m.toLocaleDateString(undefined, { month: 'long', year: 'numeric' })]);
  }
  return out;
})();
$('pf-month').innerHTML = months.map(([v, l]) => `<option value="${v}">${l}</option>`).join('');

// ---------------------------------------------------------------- load
const loadLocal = k => { try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch { return null; } };
const saveLocal = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} };

async function loadModel() {
  // the model ships as base64 text so it reaches every viewer, public links included
  const r = await fetch(`model-${UNIT}.json`);
  if (!r.ok) throw new Error(`model-${UNIT}.json ` + r.status);
  const reader = r.body.getReader(), parts = [];
  let got = 0;
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    parts.push(value); got += value.length;
    statusEl.textContent = `Loading the model… ${(got / 1048576).toFixed(1)} MB`;
  }
  const txt = new TextDecoder().decode(await new Blob(parts).arrayBuffer());
  const bin = atob(JSON.parse(txt).data), buf = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) buf[i] = bin.charCodeAt(i);
  return new Promise((res, rej) => new GLTFLoader().parse(buf.buffer, '', res, rej));
}

let loadToken = 0;
function start() {
  const token = ++loadToken;
  statusEl.textContent = 'Loading the model…';
  Promise.all([
  fetch(`plan-${UNIT}.json`).then(r => r.json()),
  loadModel(),
]).then(([p, gltf]) => {
  if (token !== loadToken) return;          // another house was picked while this one loaded
  plan = p; model = gltf.scene; scene.add(model);
  $('h-title').textContent = plan.title; $('h-sub').textContent = plan.subtitle;
  document.title = plan.title.split(',')[0] + ' 3D model';
  buildViews();
  model.traverse(o => {
    if (!o.isMesh) return;
    const mats = Array.isArray(o.material) ? o.material : [o.material];
    let glass = false;
    for (const m of mats) {
      if (m.name === 'lattice') { m.alphaTest = 0.5; m.transparent = false; m.side = THREE.DoubleSide; }
      if (m.name.startsWith('glass')) { m.transparent = true; m.opacity = m.name === 'glass' ? 0.3 : 0.9; m.depthWrite = false; glass = true; }
    }
    o.castShadow = !glass && !o.name.startsWith('SITE_grass') && !o.name.startsWith('SITE_asphalt');
    o.receiveShadow = true;
  });
  for (const f of plan.furniture) {
    const root = model.getObjectByName(`FURN_${f.level}_${f.id}`);
    if (root) furn[f.id] = { root, def: f };
  }
  layout = loadLocal(K.layout) || {};
  applyLayout();
  buildRoomSelect();
  buildDims();
  pins = loadLocal(K.pins) || [];
  renderPins();
  setView('outside');
  statusEl.textContent = '';
  if (dbTried) subscribeUnit(); else if (!dbStarted) { dbStarted = true; connectDb(); }
}).catch(e => { if (token !== loadToken) return; statusEl.textContent = 'The model could not load (' + String(e && e.message || e).slice(0, 80) + '). Reload the page to try again.'; console.error(e); });
}
function switchUnit(u) {
  if (!SLUGS.includes(u) || u === UNIT) return;
  UNIT = u; K = keysFor(u); unitSel.value = u;
  try { localStorage.setItem('house-unit', u); } catch {}
  try { history.replaceState(null, '', '#' + u); } catch {}
  for (const f of unsubs.splice(0)) { try { f(); } catch {} }
  select(null);
  $('pinform').hidden = true; editing = null;
  if (model) { model.removeFromParent(); model = null; }
  for (const k of Object.keys(furn)) delete furn[k];
  for (const d of dimObjs.splice(0)) d.obj.removeFromParent();
  pins = []; layout = {}; renderPins();
  start();
}
start();

// ---------------------------------------------------------------- layers and views
const top = o => { while (o.parent && o.parent !== model) o = o.parent; return o; };
function applyToggles() {
  if (!model) return;
  for (const o of model.children) {
    const n = o.name;
    let vis = true;
    if (n.startsWith('ROOF_')) vis = toggles.roof && toggles.sf;
    else if (n.startsWith('SF_') || n.startsWith('FIX_SF')) vis = toggles.sf;
    else if (n.startsWith('NB_')) vis = toggles.nb;
    if (n.startsWith('FURN_')) vis = toggles.furn && (n.startsWith('FURN_GF') || toggles.sf);
    o.visible = vis;
  }
  for (const d of dimObjs) d.obj.visible = toggles.dims && (d.level !== 'SF' || toggles.sf);
  for (const p of pinObjs) p.obj.visible = p.level === 'GF' || p.level === 'SITE' || (p.level === 'SF' && toggles.sf) || (p.level === 'ROOF' && toggles.roof && toggles.sf);
  for (const k of Object.keys(toggles)) { const el = $('t-' + k); if (el) el.checked = toggles[k]; }
}
for (const k of Object.keys(toggles)) {
  $('t-' + k).addEventListener('change', e => { toggles[k] = e.target.checked; applyToggles(); });
}
const VIEWS = {};
function buildViews() {
  // camera spots scale with the house: the numbers were tuned on a 4.00 x 6.70 m townhouse
  const pts = plan.rooms.filter(r => r.level === 'GF').flatMap(r => r.poly);
  const x0 = Math.min(...pts.map(p => p[0])), x1 = Math.max(...pts.map(p => p[0]));
  const y0 = Math.min(...pts.map(p => p[1])), y1 = Math.max(...pts.map(p => p[1]));
  const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2, s = Math.max(1, (x1 - x0) / 4, (y1 - y0) / 6.7);
  const side = plan.lot[0] < x0 - 0.5 ? -1 : 1;        // look from the open side of the lot
  const SFF = plan.heights.SFF;
  VIEWS.outside = { pos: [cx + side * 7.5 * s, 4.2 * s, -y0 + 15.5 * s], tgt: [cx, 2.4, -y0], t: { roof: true, sf: true, nb: true } };
  VIEWS.ground = { pos: [cx + 4.5 * s, 9.5 * s, -cy + 8.85 * s], tgt: [cx, 0, -(cy - 0.55)], t: { roof: false, sf: false, nb: false } };
  VIEWS.second = { pos: [cx + 4.8 * s, 12.5 * s, -cy + 7.85 * s], tgt: [cx, SFF, -(cy - 1.25)], t: { roof: false, sf: true, nb: false } };
  VIEWS.top = { pos: [cx, 22 * s, -(cy - 2.35)], tgt: [cx, 0, -(cy - 2.1)], t: { roof: false, sf: true, nb: false } };
  sun.target.position.set(cx, 0, -cy); sun.position.set(cx - 10, 16, -cy + 14);
  const e = 8 + 4 * s;
  Object.assign(sun.shadow.camera, { left: -e, right: e, top: e, bottom: -e }); sun.shadow.camera.updateProjectionMatrix();
  controls.maxDistance = 45 * s;
}
let tween = null;
function setView(v) {
  const s = VIEWS[v];
  Object.assign(toggles, s.t); applyToggles();
  document.querySelectorAll('#views button').forEach(b => b.classList.toggle('on', b.dataset.v === v));
  const from = { p: camera.position.clone(), t: controls.target.clone() }, to = { p: new THREE.Vector3(...s.pos), t: new THREE.Vector3(...s.tgt) };
  if (!model || matchMedia('(prefers-reduced-motion: reduce)').matches || camera.position.lengthSq() === 0) {
    camera.position.copy(to.p); controls.target.copy(to.t); tween = null; return;
  }
  tween = { from, to, t0: performance.now(), dur: 700 };
}
$('views').addEventListener('click', e => { const b = e.target.closest('button'); if (b) setView(b.dataset.v); });

// ---------------------------------------------------------------- dimensions
const dimObjs = [];
function buildDims() {
  const col = { DRAWING: 0x1b2126, BROCHURE: 0xd08a20, ASSUMED: 0x888888 };
  for (const d of plan.dims) {
    const a = P2T(...d.p0), b = P2T(...d.p1);
    a.y += 0.03; b.y += 0.03;
    const g = new THREE.Group();
    const geo = new THREE.BufferGeometry().setFromPoints([a, b]);
    const mat = d.src === 'ASSUMED' ? new THREE.LineDashedMaterial({ color: col.ASSUMED, dashSize: 0.12, gapSize: 0.08 }) : new THREE.LineBasicMaterial({ color: col[d.src] });
    const line = new THREE.Line(geo, mat); line.computeLineDistances(); g.add(line);
    const dir = b.clone().sub(a).normalize(), perp = Math.abs(dir.y) > 0.9 ? new THREE.Vector3(0.12, 0, 0) : new THREE.Vector3(-dir.z, 0, dir.x).multiplyScalar(0.12);
    for (const p of [a, b]) g.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints([p.clone().add(perp), p.clone().sub(perp)]), mat));
    const el = document.createElement('div');
    el.className = 'dimlbl' + (d.src === 'BROCHURE' ? ' s' : d.src === 'ASSUMED' ? ' a' : '');
    el.textContent = /^~?[\d.]+$/.test(d.label) ? d.label + ' m' : d.label;
    const lbl = new CSS2DObject(el); lbl.position.copy(a.clone().add(b).multiplyScalar(0.5)); g.add(lbl);
    g.visible = false; scene.add(g);
    dimObjs.push({ obj: g, level: d.p0[2] > 2 ? 'SF' : 'GF' });
  }
}

// ---------------------------------------------------------------- furniture
function applyLayout() {
  for (const [id, f] of Object.entries(furn)) {
    const s = layout[id] || f.def;
    f.root.position.copy(P2T(s.x, s.y, f.def.level === 'GF' ? 0 : plan.heights.SFF));
    f.root.rotation.set(0, THREE.MathUtils.degToRad(s.rot), 0);
  }
}
function curState(id) { const f = furn[id]; return layout[id] || { x: f.def.x, y: f.def.y, rot: f.def.rot }; }
let layoutTimer = null;
function saveLayout() {
  saveLocal(K.layout, layout);
  clearTimeout(layoutTimer);
  layoutTimer = setTimeout(async () => {
    if (!db) return;
    try { await db.doc(K.doc).set({ items: layout, at: Date.now() }); } catch (e) { console.warn(e); }
  }, 600);
}
function select(id) {
  if (selected) setGlow(selected, false);
  selected = id;
  $('sel').hidden = !id;
  if (id) { setGlow(id, true); $('sel-name').textContent = furn[id].def.label; }
}
function setGlow(id, on) {
  furn[id].root.traverse(o => {
    if (!o.isMesh) return;
    if (on) { o.userData.mat = o.material; o.material = (Array.isArray(o.material) ? o.material : [o.material]).map(m => { const c = m.clone(); c.emissive = new THREE.Color(0x2f7fb8); c.emissiveIntensity = 0.45; return c; }); if (o.material.length === 1) o.material = o.material[0]; }
    else if (o.userData.mat) { o.material = o.userData.mat; delete o.userData.mat; }
  });
}
function turn(deg) {
  if (!selected) return;
  const s = { ...curState(selected) }; s.rot = ((s.rot + deg) % 360 + 360) % 360;
  layout[selected] = s; applyLayout(); saveLayout();
}
$('rot90').onclick = () => turn(90); $('rot15').onclick = () => turn(15); $('seldone').onclick = () => select(null);
$('reset').onclick = () => { layout = {}; applyLayout(); saveLayout(); select(null); if (db) db.doc(K.doc).set({ items: {}, at: Date.now() }).catch(() => {}); };

// ---------------------------------------------------------------- modes and picking
const TIPS = {
  look: 'Drag to orbit, pinch or scroll to zoom, two fingers or right-drag to pan.',
  move: 'Tap a piece of furniture, then drag it along the floor. Use Turn to rotate it.',
  pin: 'Tap a wall, floor, ceiling or fixture to place a repair pin there.',
};
$('modes').addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return;
  mode = b.dataset.m;
  document.querySelectorAll('#modes button').forEach(x => x.classList.toggle('on', x === b));
  $('tip').textContent = TIPS[mode];
  if (mode !== 'move') select(null);
});
const ray = new THREE.Raycaster(), ndc = new THREE.Vector2();
const shown = o => { for (; o; o = o.parent) if (!o.visible) return false; return true; };
function pick(ev, objs) {
  const r = renderer.domElement.getBoundingClientRect();
  ndc.set(((ev.clientX - r.left) / r.width) * 2 - 1, -((ev.clientY - r.top) / r.height) * 2 + 1);
  ray.setFromCamera(ndc, camera);
  return ray.intersectObjects(objs, true).filter(h => h.object.isMesh && shown(h.object) && !h.object.userData.helper);
}
let drag = null, down = null;
renderer.domElement.addEventListener('pointerdown', ev => {
  down = { x: ev.clientX, y: ev.clientY };
  if (mode !== 'move' || !model) return;
  const hit = pick(ev, Object.values(furn).map(f => f.root))[0];
  if (!hit) return;
  const id = Object.keys(furn).find(k => { let o = hit.object; for (; o; o = o.parent) if (o === furn[k].root) return true; return false; });
  if (!id) return;
  select(id);
  const plane = new THREE.Plane(new THREE.Vector3(0, 1, 0), -furn[id].root.position.y);
  const p = new THREE.Vector3(); ray.ray.intersectPlane(plane, p);
  drag = { id, plane, off: furn[id].root.position.clone().sub(p) };
  controls.enabled = false;
  renderer.domElement.setPointerCapture(ev.pointerId);
});
renderer.domElement.addEventListener('pointermove', ev => {
  if (!drag) return;
  pick(ev, []);
  const p = new THREE.Vector3();
  if (!ray.ray.intersectPlane(drag.plane, p)) return;
  p.add(drag.off);
  const s = { ...curState(drag.id) }, q = T2P(p);
  s.x = Math.round(q.x * 100) / 100; s.y = Math.round(q.y * 100) / 100;
  layout[drag.id] = s; applyLayout();
});
renderer.domElement.addEventListener('pointerup', ev => {
  const moved = down && Math.hypot(ev.clientX - down.x, ev.clientY - down.y) > 6;
  if (drag) { drag = null; controls.enabled = true; saveLayout(); return; }
  if (moved || !model) return;
  if (mode === 'move') { if (!pick(ev, Object.values(furn).map(f => f.root)).length) select(null); return; }
  if (mode === 'pin') {
    const hit = pick(ev, [model])[0];
    if (hit) openPinForm(describeHit(hit));
  }
});

// ---------------------------------------------------------------- rooms and surfaces
function inPoly(x, y, poly) {
  let ins = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i], [xj, yj] = poly[j];
    if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) ins = !ins;
  }
  return ins;
}
function buildRoomSelect() {
  const opts = plan.rooms.map(r => [r.id, r.name]).concat([['exterior', 'Exterior / facade'], ['roof', 'Roof']]);
  $('pf-room').innerHTML = opts.map(([v, l]) => `<option value="${v}">${l}</option>`).join('');
}
const roomName = id => (plan.rooms.find(r => r.id === id) || {}).name || (id === 'exterior' ? 'Exterior / facade' : id === 'roof' ? 'Roof' : id);
function describeHit(hit) {
  const n = hit.face.normal.clone().transformDirection(hit.object.matrixWorld);
  const pt = hit.point.clone(), probe = pt.clone().addScaledVector(n, 0.06);
  const q = T2P(probe), p = T2P(pt);
  const lvl = p.z > 5.2 ? 'ROOF' : p.z > 2.7 ? 'SF' : 'GF';
  let room = plan.rooms.find(r => (r.level === lvl || (lvl === 'GF' && r.level === 'SITE')) && inPoly(q.x, q.y, r.poly));
  if (!room && lvl === 'SF') room = plan.rooms.find(r => r.id.endsWith('roof_deck') && inPoly(q.x, q.y, r.poly));
  let rootName = top(hit.object).name, surface;
  const node = (() => { let o = hit.object; for (; o; o = o.parent) if (o.userData && o.userData.label) return o; return null; })();
  if (rootName.startsWith('FURN_') || rootName.startsWith('FIX_') || rootName === 'GF_stair') surface = node ? node.userData.label : rootName.replace(/^(FURN|FIX)_(GF|SF)_/, '');
  else if (n.y > 0.7) surface = lvl === 'ROOF' ? 'Roof sheet' : room && room.level === 'SITE' ? 'Paving / ground' : 'Floor';
  else if (n.y < -0.7) surface = 'Ceiling';
  else if (/glass|alu/.test(hit.object.material.name || '')) surface = 'Window';
  else if (/door/.test(hit.object.material.name || '')) surface = 'Door';
  else surface = 'Wall';
  const roomId = room ? room.id : lvl === 'ROOF' ? 'roof' : 'exterior';
  return { room: roomId, surface, level: room ? room.level : lvl, x: +p.x.toFixed(2), y: +p.y.toFixed(2), z: +p.z.toFixed(2) };
}

// ---------------------------------------------------------------- pins
const pinObjs = [];
let editing = null;
function openPinForm(where, pin) {
  editing = pin ? { ...pin } : { ...where, id: 'p' + Date.now().toString(36) + Math.random().toString(36).slice(2, 6), note: '', month: '' };
  $('pf-title').textContent = pin ? `Repair pin ${pin.n}` : 'New repair pin';
  $('pf-where').textContent = `${editing.surface} · ${roomName(editing.room)}`;
  $('pf-room').value = editing.room;
  $('pf-note').value = editing.note || '';
  $('pf-month').value = editing.month || '';
  $('pf-del').hidden = !pin;
  $('pinform').hidden = false;
  $('pf-note').focus({ preventScroll: true });
}
$('pf-cancel').onclick = () => { $('pinform').hidden = true; editing = null; };
$('pinform').addEventListener('submit', async e => {
  e.preventDefault();
  if (!editing) return;
  const p = { ...editing, room: $('pf-room').value, note: $('pf-note').value.trim().slice(0, 500), month: $('pf-month').value };
  if (!p.n) p.n = pins.reduce((m, x) => Math.max(m, x.n || 0), 0) + 1;
  if (!p.created) p.created = new Date().toISOString();
  const i = pins.findIndex(x => x.id === p.id);
  if (i >= 0) pins[i] = p; else pins.push(p);
  $('pinform').hidden = true; editing = null;
  renderPins(); saveLocal(K.pins, pins);
  if (db) { try { await db.doc(K.col + '/' + p.id).set(p); } catch (err) { pinMsg(err); } }
});
$('pf-del').onclick = async () => {
  if (!editing) return;
  const id = editing.id;
  pins = pins.filter(x => x.id !== id);
  $('pinform').hidden = true; editing = null;
  renderPins(); saveLocal(K.pins, pins);
  if (db) { try { await db.doc(K.col + '/' + id).delete(); } catch (err) { pinMsg(err); } }
};
function pinMsg(err) { $('sync').textContent = err && err.code === 'invalid_argument' ? 'You can view these pins but not change them. Ask the page owner for edit access.' : 'A pin could not be saved to the shared list. It is kept on this device.'; }
const monthLabel = v => (months.find(m => m[0] === v) || [, v || 'Month not set'])[1];
function renderPins() {
  for (const p of pinObjs) { p.obj.removeFromParent(); }
  pinObjs.length = 0;
  pins.sort((a, b) => a.n - b.n);
  const ol = $('pins'); ol.textContent = '';
  for (const p of pins) {
    const li = document.createElement('li');
    const num = document.createElement('span'); num.className = 'num'; num.textContent = p.n;
    const body = document.createElement('div');
    const t = document.createElement('div'); t.textContent = p.note || '(no note yet)';
    const m = document.createElement('div'); m.className = 'meta'; m.textContent = `${roomName(p.room)} · ${p.surface} · ${monthLabel(p.month)}`;
    body.append(t, m); li.append(num, body);
    li.onclick = () => { focusPin(p); openPinForm(null, p); };
    ol.append(li);
    const el = document.createElement('div'); el.className = 'num pinlbl'; el.textContent = p.n; el.title = p.note || '';
    el.addEventListener('pointerdown', e => e.stopPropagation());
    el.onclick = () => openPinForm(null, p);
    const o = new CSS2DObject(el); o.position.copy(P2T(p.x, p.y, p.z));
    const dot = new THREE.Mesh(new THREE.SphereGeometry(0.05, 12, 8), new THREE.MeshBasicMaterial({ color: 0xe0533d }));
    dot.userData.helper = true; dot.position.copy(o.position);
    const g = new THREE.Group(); g.add(o, dot); scene.add(g);
    pinObjs.push({ obj: g, level: p.level });
  }
  $('nopins').hidden = pins.length > 0;
  applyToggles();
}
function focusPin(p) {
  if (p.level === 'SF' || p.level === 'ROOF') { toggles.sf = true; if (p.level === 'SF') toggles.roof = false; }
  else if (p.level === 'GF') { toggles.sf = false; }
  applyToggles();
  const t = P2T(p.x, p.y, p.z);
  tween = { from: { p: camera.position.clone(), t: controls.target.clone() }, to: { p: t.clone().add(new THREE.Vector3(2.2, 3.2, 3.2)), t }, t0: performance.now(), dur: 600 };
}
const csvCell = v => { const s = String(v ?? ''); return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
function csv() {
  const head = ['pin', 'note', 'planned_month', 'room', 'surface', 'level', 'x_m', 'y_m', 'z_m', 'created'];
  return [head.join(',')].concat(pins.map(p => [p.n, p.note, p.month, roomName(p.room), p.surface, p.level, p.x, p.y, p.z, p.created].map(csvCell).join(','))).join('\n');
}
$('csv-copy').onclick = async () => {
  try { await navigator.clipboard.writeText(csv()); $('csv-msg').textContent = 'Copied. Paste it into a spreadsheet.'; }
  catch { $('csv-msg').textContent = 'Copying was blocked here. Try Download CSV.'; }
};
let downloads = null;
$('csv-dl').onclick = async () => {
  if (!downloads) { $('csv-msg').textContent = 'Downloads are not available in this view. Use Copy CSV.'; return; }
  try { await downloads.save({ filename: UNIT + '-repair-pins.csv', data: csv() }); $('csv-msg').textContent = ''; }
  catch { $('csv-msg').textContent = 'The download did not go through. Use Copy CSV instead.'; }
};

// ---------------------------------------------------------------- shared storage
let dbTried = false, dbStarted = false;
const unsubs = [];
async function connectDb(tries = 0) {
  if (!(window.claude && window.claude.use) && tries < 3) { setTimeout(() => connectDb(tries + 1), 1200); return; }
  dbTried = true;
  const use = window.claude && typeof window.claude.use === 'function' ? window.claude.use.bind(window.claude) : null;
  if (!use) { $('sync').textContent = 'Pins and furniture moves are saved on this device only.'; return; }
  use('downloads').then(d => { downloads = d; }).catch(() => {});
  let d = null;
  try { d = await use('db'); } catch {}
  if (!d) { $('sync').textContent = 'Pins and furniture moves are saved on this device only.'; return; }
  db = d;
  subscribeUnit();
}
function subscribeUnit() {
  if (!db) return;
  const timer = setTimeout(() => { $('sync').textContent = 'The shared pin list cannot be reached yet. Showing pins saved on this device.'; }, 10000);
  const u1 = db.collection(K.col).onSnapshot(snap => {
    if (!snap.metadata.fromCache) { clearTimeout(timer); $('sync').textContent = 'Pins are shared with everyone who can edit this page.'; }
    pins = snap.docs.map(s => ({ ...s.data(), id: s.id }));
    saveLocal(K.pins, pins);
    renderPins();
  }, () => { clearTimeout(timer); $('sync').textContent = 'The shared pin list is unavailable. Pins are saved on this device only.'; db = null; });
  const u2 = db.doc(K.doc).onSnapshot(s => {
    if (drag) return;
    if (s.exists) { layout = { ...(s.data().items || {}) }; saveLocal(K.layout, layout); applyLayout(); }
  }, () => {});
  for (const u of [u1, u2, () => clearTimeout(timer)]) if (typeof u === 'function') unsubs.push(u);
}

// ---------------------------------------------------------------- loop
const ease = t => t < 0.5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2;
renderer.setAnimationLoop(now => {
  if (tween) {
    const k = Math.min(1, (now - tween.t0) / tween.dur), e = ease(k);
    camera.position.lerpVectors(tween.from.p, tween.to.p, e);
    controls.target.lerpVectors(tween.from.t, tween.to.t, e);
    if (k >= 1) tween = null;
  }
  controls.update();
  renderer.render(scene, camera);
  labels.render(scene, camera);
});
}
