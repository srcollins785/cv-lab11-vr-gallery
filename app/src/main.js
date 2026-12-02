import * as THREE from '../vendor/three.module.js';
import { START_POSE, clampLateral, benchPose, focalPx, planeProjection, ndcToPlane } from './pose.js';

const Q = new URLSearchParams(location.search);
const W = 1280, H = 720, FOV = 60, NEAR = 0.1, FAR = 100;
const SHADOW = +(Q.get('shadow') || 2048), SCALE = +(Q.get('scale') || 1), SEG = +(Q.get('seg') || 128);
const BENCH = Q.has('bench');
const SYNC_PX = new Uint8Array(4);

const renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true });
renderer.setPixelRatio(1);
renderer.setSize(W * SCALE, H * SCALE, false); // backing store = render resolution
renderer.domElement.style.width = W + 'px'; renderer.domElement.style.height = H + 'px';
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
document.getElementById('stage').prepend(renderer.domElement);

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x9bb7d4);
scene.fog = new THREE.Fog(0x9bb7d4, 25, 60);
scene.add(new THREE.HemisphereLight(0xffffff, 0x445566, 0.8));
const sun = new THREE.DirectionalLight(0xffffff, 1.6);
sun.position.set(6, 12, 4); sun.castShadow = true;
sun.shadow.mapSize.set(SHADOW, SHADOW);
Object.assign(sun.shadow.camera, { left: -16, right: 16, top: 16, bottom: -24, near: 1, far: 40 });
scene.add(sun);

const std = (c, o = {}) => new THREE.MeshStandardMaterial({ color: c, roughness: 0.6, ...o });
const basic = (c) => new THREE.MeshBasicMaterial({ color: c });
function mesh(geo, mat, x, y, z, shadow = true) {
  const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.castShadow = shadow; m.receiveShadow = true; scene.add(m); return m;
}
function textTex(text, bg = '#fff', fg = '#111') {
  const c = document.createElement('canvas'); c.width = 256; c.height = 256;
  const g = c.getContext('2d'); g.fillStyle = bg; g.fillRect(0, 0, 256, 256);
  g.fillStyle = fg; g.font = 'bold 96px sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(text, 128, 128);
  return new THREE.CanvasTexture(c);
}
// checkerboard floor: 1 m squares give a metric scale cue too
const fc = document.createElement('canvas'); fc.width = fc.height = 64;
{ const g = fc.getContext('2d'); g.fillStyle = '#c9c2b4'; g.fillRect(0, 0, 64, 64); g.fillStyle = '#9d9684'; g.fillRect(0, 0, 32, 32); g.fillRect(32, 32, 32, 32); }
const ft = new THREE.CanvasTexture(fc); ft.wrapS = ft.wrapT = THREE.RepeatWrapping; ft.repeat.set(20, 40); ft.magFilter = THREE.NearestFilter;
const floor = mesh(new THREE.PlaneGeometry(20, 40), new THREE.MeshStandardMaterial({ map: ft }), 0, 0, -16, false);
floor.rotation.x = -Math.PI / 2; floor.castShadow = false;
mesh(new THREE.BoxGeometry(20, 6, 0.3), std(0xd8d0c0), 0, 3, -30);            // back wall

// --- three exhibits at different depths (world z = -3, -6, -10) ---
const exhibits = [];
function exhibit(name, info, x, z, geo, color) {
  mesh(new THREE.CylinderGeometry(0.45, 0.5, 0.9, 32), std(0x666a70), x, 0.45, z);   // pedestal
  const o = mesh(geo, std(color, { metalness: 0.2 }), x, 1.35, z);
  o.userData = { name, info, color, base: new THREE.Color(color) };
  exhibits.push(o); return o;
}
exhibit('Exhibit A: Sphere', 'Sphere, radius 0.35 m, at (1.2, 1.35, -3). Nearest exhibit: 3 m from the start pose.', 1.2, -3, new THREE.SphereGeometry(0.35, SEG, SEG / 2), 0xc0392b);
exhibit('Exhibit B: Torus knot', 'Torus knot, ~0.7 m wide, at (-0.4, 1.35, -6). 6 m from the start pose; mesh detail set by ?seg=.', -0.4, -6, new THREE.TorusKnotGeometry(0.3, 0.1, SEG * 2, SEG / 4), 0x2e86c1);
exhibit('Exhibit C: Box', 'Box 0.6 m on a side, at (1.0, 1.35, -10). Farthest exhibit: 10 m from the start pose.', 1.0, -10, new THREE.BoxGeometry(0.6, 0.6, 0.6), 0x27ae60);

// --- scale references: 1 m ruler on the floor and a labeled 1 m cube ---
const ruler = new THREE.Group(); ruler.position.set(-0.5, 0.01, -3.0);
for (let i = 0; i < 10; i++) { const s = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.02, 0.06), basic(i % 2 ? 0xffffff : 0x111111)); s.position.x = i * 0.1 + 0.05; ruler.add(s); }
scene.add(ruler);
const cube1 = mesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshStandardMaterial({ map: textTex('1 m', '#f4d03f') }), -2.6, 0.5, -3.4);

// --- depth-cue props (left side) ---
const cubeA = mesh(new THREE.BoxGeometry(0.5, 0.5, 0.5), std(0xe67e22), -0.8, 0.25, -4);   // near equal cube
const cubeB = mesh(new THREE.BoxGeometry(0.5, 0.5, 0.5), std(0xe67e22), -3.6, 0.25, -8);   // far equal cube
// tall column in front of cubeB's line of sight: occlusion
const column = mesh(new THREE.CylinderGeometry(0.25, 0.25, 2.4, 32), std(0x8e44ad), -2.2, 1.2, -5.5);
// parallax markers (unlit, saturated colors so they can be found in screenshots)
const markNear = mesh(new THREE.SphereGeometry(0.06, 16, 8), basic(0xff0000), -0.8, 0.55, -3.75, false);
const markFar = mesh(new THREE.SphereGeometry(0.12, 16, 8), basic(0x0000ff), 4.5, 3.5, -20, false);

const markFar2 = mesh(new THREE.SphereGeometry(0.12, 16, 8), basic(0x00ff00), 3.2, 1.0, -20, false); // far feature visible in the ortho frame

// ---------------- camera rig ----------------
const persp = new THREE.PerspectiveCamera(FOV, W / H, NEAR, FAR);
const ORTHO_REF = 4;  // metres: the ortho frame is sized so an object at z=-4 has the same on-screen size as in perspective
const halfH = Math.tan(FOV * Math.PI / 360) * ORTHO_REF;
const ortho = new THREE.OrthographicCamera(-halfH * W / H, halfH * W / H, halfH, -halfH, NEAR, FAR);
let camera = persp;
const pose = { ...START_POSE };
function applyPose() {
  for (const c of [persp, ortho]) {
    c.position.set(pose.x, pose.y, pose.z);
    c.rotation.set(pose.pitch, pose.yaw, 0, 'YXZ'); // yaw about world Y, then pitch about local X
    c.updateMatrixWorld(true);
  }
}
function resetPose() { Object.assign(pose, START_POSE); applyPose(); }
resetPose();

// ---------------- input ----------------
let dragging = false, moved = 0, lastX = 0, lastY = 0;
const el = renderer.domElement;
el.addEventListener('pointerdown', (e) => { dragging = true; moved = 0; lastX = e.clientX; lastY = e.clientY; });
addEventListener('pointerup', (e) => { if (dragging && moved < 4) pick(e); dragging = false; });
addEventListener('pointermove', (e) => {
  if (!dragging) return;
  const dx = e.clientX - lastX, dy = e.clientY - lastY; lastX = e.clientX; lastY = e.clientY; moved += Math.abs(dx) + Math.abs(dy);
  pose.yaw -= dx * 0.004; pose.pitch = Math.max(-1.2, Math.min(1.2, pose.pitch - dy * 0.004)); applyPose();
});
const keys = new Set();
addEventListener('keydown', (e) => {
  const k = e.key.toLowerCase(); keys.add(k);
  if (k === 'r') resetPose(); else if (k === 'o') toggleOrtho(); else if (k === 'escape') deselect(); else if (k === 'h') ann.hidden = !ann.hidden;
});
addEventListener('keyup', (e) => keys.delete(e.key.toLowerCase()));
let lastT = performance.now();
function step() {
  const now = performance.now(), dt = Math.min(0.1, (now - lastT) / 1000); lastT = now;
  if (BENCH) return;
  if (keys.has('a')) pose.x = clampLateral(pose.x - 1.0 * dt);   // 1 m/s, clamped to start x ± 1 m
  if (keys.has('d')) pose.x = clampLateral(pose.x + 1.0 * dt);
  if (keys.has('arrowleft')) pose.yaw += 1.0 * dt; if (keys.has('arrowright')) pose.yaw -= 1.0 * dt;
  if (keys.has('arrowup')) pose.pitch = Math.min(1.2, pose.pitch + dt); if (keys.has('arrowdown')) pose.pitch = Math.max(-1.2, pose.pitch - dt);
  applyPose();
}
function toggleOrtho() { camera = camera === persp ? ortho : persp; }

// ---------------- selection (the interaction) ----------------
const ray = new THREE.Raycaster(); let selected = null;
const labelEl = document.getElementById('label');
function select(o) {
  deselect(); selected = o;
  o.material.color.set(0xf1c40f); o.material.emissive = new THREE.Color(0x553300);
  labelEl.style.display = 'block';
  labelEl.innerHTML = `<b>${o.userData.name}</b><br>${o.userData.info}<br><small>distance from camera: ${o.position.distanceTo(camera.position).toFixed(2)} m</small>`;
}
function deselect() { if (!selected) return; selected.material.color.copy(selected.userData.base); selected.material.emissive = new THREE.Color(0); selected = null; labelEl.style.display = 'none'; }
function pick(e) {
  const r = el.getBoundingClientRect();
  const ndc = new THREE.Vector2(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
  ray.setFromCamera(ndc, camera);
  const hit = ray.intersectObjects(exhibits, false)[0];
  if (hit) select(hit.object); else deselect();
}

// ---------------- HUD & annotations ----------------
const hud = document.getElementById('hud'), ann = document.getElementById('ann');
const v3 = new THREE.Vector3();
function toPx(p, cam = camera) { v3.set(...p).project(cam); return [(v3.x * 0.5 + 0.5) * W, (-v3.y * 0.5 + 0.5) * H]; }
let fpsAcc = [], fpsShown = 0;
function drawAnnotations() {
  const items = [
    ['near cube A (z=-4)', [-0.8, 0.5, -4], '#ff0'], ['far cube B (z=-8)', [-3.6, 0.5, -8], '#0ff'],
    ['column occludes', [-2.2, 2.4, -5.5], '#f6f'], ['1 m ruler', [0.0, 0.05, -3.0], '#fff'], ['1 m cube', [-2.6, 1.1, -3.4], '#fff'],
    ['near marker', [-0.8, 0.55, -3.75], '#f55'], ['far marker', [4.5, 3.5, -20], '#88f'],
  ];
  ann.innerHTML = items.map(([t, p, c]) => { const [x, y] = toPx(p); return `<div style="position:absolute;left:${x + 6}px;top:${y - 8}px;color:${c};font:bold 12px sans-serif;text-shadow:0 0 3px #000,0 0 3px #000">◂ ${t}</div>`; }).join('');
}
function updateHud(dtMs) {
  fpsAcc.push(dtMs); if (fpsAcc.length >= 30) { fpsShown = 1000 / (fpsAcc.reduce((a, b) => a + b) / fpsAcc.length); fpsAcc = []; }
  hud.textContent = `camera pos (${pose.x.toFixed(2)}, ${pose.y.toFixed(2)}, ${pose.z.toFixed(2)}) m  yaw ${(pose.yaw * 57.2958).toFixed(1)}°  pitch ${(pose.pitch * 57.2958).toFixed(1)}°\n` +
    `projection: ${camera === persp ? 'perspective fov ' + FOV + '°' : 'ORTHOGRAPHIC (fixed framing)'}   render ${W * SCALE}x${H * SCALE}  shadow ${SHADOW}  seg ${SEG}\n` +
    `${fpsShown.toFixed(0)} fps (HUD only; benchmark uses logged CSV)   head motion: SIMULATED (mouse/keys)`;
}

// ---------------- render loop (+ benchmark hook) ----------------
let prev = performance.now();
const log = { frames: [], running: false, t0: 0, warm: 0, dur: 0 };
function frame(ts) {
  const now = performance.now();
  if (log.running) {
    const t = (now - log.t0) / 1000;
    Object.assign(pose, benchPose(t)); applyPose();
  } else step();
  const c0 = performance.now();
  renderer.render(scene, camera);
  if (BENCH) { const gl = renderer.getContext(); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, SYNC_PX); } // 1-px readback forces the GPU to finish, so the interval includes GPU work
  const c1 = performance.now();
  if (log.running) {
    const t = (now - log.t0) / 1000;
    if (t >= log.warm && t < log.warm + log.dur) log.frames.push([t, now - prev, c1 - c0]);
    else if (t >= log.warm + log.dur) log.running = false;
  }
  updateHud(now - prev); prev = now;
  if (!ann.hidden) drawAnnotations();
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);

// ---------------- hooks used by scripts/ (Playwright) ----------------
window.lab = {
  W, H, FOV, NEAR, FAR, SHADOW, SCALE, SEG,
  pose, applyPose, resetPose, setPose(p) { Object.assign(pose, p); applyPose(); },
  setOrtho(on) { camera = on ? ortho : persp; },
  select(i) { select(exhibits[i]); }, deselect,
  selectedName: () => (selected ? selected.userData.name : null),
  hideAnn(v) { ann.hidden = v; if (v) ann.innerHTML = ''; },
  focalPx: () => focalPx(FOV, H),
  camDepth(p) { const c = persp; const v = new THREE.Vector3(...p).applyMatrix4(c.matrixWorldInverse); return -v.z; },
  px: (p) => toPx(p),
  async runBench(warm, dur) { log.frames = []; log.warm = warm; log.dur = dur; log.t0 = performance.now(); log.running = true;
    while (log.running) await new Promise((r) => setTimeout(r, 200)); return log.frames; },
  info() { const i = renderer.info; return { renderer: renderer.getContext().getParameter(renderer.getContext().VERSION), triangles: i.render.triangles, calls: i.render.calls }; },
  gpu() { const gl = renderer.getContext(); const e = gl.getExtension('WEBGL_debug_renderer_info'); return e ? gl.getParameter(e.UNMASKED_RENDERER_WEBGL) : 'unknown'; },
  matrices() { // dumped for the report: model (exhibit B), camera pose (matrixWorld), view (inverse), projection
    const o = exhibits[1]; o.updateMatrixWorld(true); persp.updateMatrixWorld(true);
    return { exhibitB_position: o.position.toArray(), exhibitB_euler: [o.rotation.x, o.rotation.y, o.rotation.z],
      model: o.matrixWorld.elements.slice(), cameraPose: persp.matrixWorld.elements.slice(), view: persp.matrixWorldInverse.elements.slice(),
      projection: persp.projectionMatrix.elements.slice(), camera_pos: persp.position.toArray(), yaw: pose.yaw, pitch: pose.pitch }; },
  numericCheck(points) { // identity camera at origin looking -z, then restore
    const saved = { ...pose }; const cam = new THREE.PerspectiveCamera(FOV, W / H, NEAR, FAR); cam.updateMatrixWorld(true); cam.updateProjectionMatrix();
    cam.matrixWorldInverse.copy(cam.matrixWorld).invert();
    const out = points.map((p) => { const ndc = new THREE.Vector3(...p).project(cam); return { p, plane_hand: planeProjection(p), ndc: ndc.toArray(), plane_engine: ndcToPlane([ndc.x, ndc.y], FOV, W / H),
      pixel: [(ndc.x * 0.5 + 0.5) * W, (-ndc.y * 0.5 + 0.5) * H] }; });
    Object.assign(pose, saved); applyPose(); return out; },
  cubeCornersPx(cx, cy, cz, s) { const ys = [cy - s / 2, cy + s / 2]; let ymin = 1e9, ymax = -1e9, xmin = 1e9, xmax = -1e9;
    for (const dx of [-s / 2, s / 2]) for (const y of ys) for (const dz of [-s / 2, s / 2]) { const [x, yy] = toPx([cx + dx, y, cz + dz]); xmin = Math.min(xmin, x); xmax = Math.max(xmax, x); ymin = Math.min(ymin, yy); ymax = Math.max(ymax, yy); }
    return { xmin, xmax, ymin, ymax, w: xmax - xmin, h: ymax - ymin }; },
};
