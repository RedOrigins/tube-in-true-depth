/* Flying, aiming, labels, map and settings. */
{
const { D, U, scene, ground, chains, stations, markList, RAIL, clamp, mix } = TubeWorld;
const $ = i => document.getElementById(i), V3 = THREE.Vector3, stage = $('stage'), canvas = $('view');
const el = (tag, text, cls) => { const e = document.createElement(tag); if (text) e.textContent = text; if (cls) e.className = cls; return e; };
const calm = matchMedia('(prefers-reduced-motion:reduce)').matches, touch = matchMedia('(hover:none)').matches;
const CRUISE = 180, SPRINT = 4, TOP = 1.7;                                     // metres a second: central London in about a minute

let gl;
try { gl = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' }); }
catch (e) { $('load').textContent = 'This needs WebGL, which this browser has turned off or does not support.'; throw e; }
TubeWorld.hook(gl.getContext());
canvas.addEventListener('webglcontextlost', e => { e.preventDefault(); $('load').textContent = 'The graphics card reset. Reload the page to carry on.'; $('load').classList.remove('gone'); });
const cam = new THREE.PerspectiveCamera(62, 1, .4, 90000);

/* ---------- settings, remembered in this browser ---------- */
const opt = { vex: 4, speed: 0, look: 1, names: true, streets: true, marks: true, detail: true, far: true, glow: .7, solid: .75, invert: false };
try { const s = JSON.parse(localStorage.getItem('tube-depth') || '{}'); for (const k in opt) if (typeof s[k] === typeof opt[k]) opt[k] = s[k]; } catch (e) { /* defaults */ }
opt.vex = clamp(opt.vex, 1, 8); opt.speed = clamp(opt.speed, -1, TOP); opt.look = clamp(opt.look, .3, 3); opt.solid = clamp(opt.solid, .1, 1); opt.glow = clamp(opt.glow, 0, 1);
function apply(save) {
  for (const k in opt) { const i = $('s-' + k); if (i.type === 'checkbox') i.checked = opt[k]; else i.value = opt[k]; }
  $('o-vex').textContent = '×' + opt.vex; $('o-speed').textContent = Math.round(CRUISE * 10 ** opt.speed) + ' m/s'; $('o-look').textContent = '×' + opt.look.toFixed(1);
  TubeWorld.show('streets', opt.streets); TubeCity.opt.on = opt.marks; TubeCity.opt.far = opt.far; TubeDetail.opt.on = opt.detail; TubeCity.S.solid.value = opt.solid; TubeWorld.U.show.value = opt.glow; $('o-glow').textContent = Math.round(opt.glow * 100) + '%'; $('o-solid').textContent = Math.round(opt.solid * 100) + '%';
  if (save) try { localStorage.setItem('tube-depth', JSON.stringify(opt)); } catch (e) { /* private window */ }
}
for (const k in opt) $('s-' + k).addEventListener('input', e => { opt[k] = e.target.type === 'checkbox' ? e.target.checked : +e.target.value; apply(true); });

/* ---------- the flyer ---------- */
const fly = { x: -2500, y: 190, z: 2300, yaw: 2.52, pitch: -.27, v: new V3(), sprint: false, fov: 62 };   // y is true height, before the stretch
const keys = new Set(), stick = { x: 0, y: 0 };
let W = 1, HH = 1, flown = false, glide = null, noLock = false, lockedAt = 0, under = 0, aim = null, selected = null, inside = null;
const locked = () => document.pointerLockElement === canvas;
const start = () => { if (!flown) { flown = true; stage.classList.add('flying'); hint(); } };
const turn = (dx, dy, k) => { if (glide) return; fly.yaw -= clamp(dx, -250, 250) * k * opt.look; fly.pitch = clamp(fly.pitch - clamp(dy, -250, 250) * k * opt.look * (opt.invert ? -1 : 1), -1.55, 1.55); };
const lock = () => { if (touch || noLock || !canvas.requestPointerLock) return; try { const r = canvas.requestPointerLock(); if (r && r.catch) r.catch(() => { if (performance.now() - lockedAt > 2500) noLock = true; hint(); }); } catch (e) { noLock = true; } };

function goTo(x, y, z, look) {                                      // glide to a point, turning to face `look`
  const dx = look[0] - x, dy = (look[1] - y) * opt.vex, dz = look[2] - z, far = Math.hypot(x - fly.x, z - fly.z);
  let yaw = Math.atan2(dx, dz); yaw = fly.yaw + Math.atan2(Math.sin(yaw - fly.yaw), Math.cos(yaw - fly.yaw));
  const to = { x, y, z, yaw, pitch: clamp(Math.atan2(dy, Math.hypot(dx, dz)), -1.4, 1.4) }; start(); fly.v.set(0, 0, 0);
  if (calm) return Object.assign(fly, to);
  glide = { a: { x: fly.x, y: fly.y, z: fly.z, yaw: fly.yaw, pitch: fly.pitch }, b: to, t: 0, T: clamp(far / 2600, 1.3, 3.6), hop: far * .05 / opt.vex };
}
function goToStation(o) {
  let dx = fly.x - o.x, dz = fly.z + o.y, l = Math.hypot(dx, dz); if (l < 60) { dx = -Math.sin(fly.yaw); dz = -Math.cos(fly.yaw); l = 1; }
  const deep = o.g - o.low > 9, y = deep ? mix(o.low, o.g, .35) : o.g + 110 / opt.vex;
  const p = o.pl.find(q => q[3] === o.low);                         // finish with the reticle on the deepest platform
  goTo(o.x + dx / l * 330, y, -o.y + dz / l * 330, [p[1], p[3] + RAIL, -p[2]]);
}

/* ---------- keyboard, mouse, touch ---------- */
const MOVE = /^(Key[WASD]|Space|Shift(Left|Right)|Arrow(Up|Down|Left|Right))$/, SAME = { ArrowUp: 'KeyW', ArrowDown: 'KeyS', ArrowLeft: 'KeyA', ArrowRight: 'KeyD', ShiftRight: 'ShiftLeft' };
let tapW = 0;
addEventListener('keydown', e => {
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  if ($('map').open) { if (e.code === 'KeyM') $('map').close(); return; }
  if ($('about').open) return;
  if (e.code === 'KeyM' && !e.repeat) return openMap();
  if (e.code === 'KeyH' && !e.repeat) return stage.classList.toggle('clean');
  if (e.code === 'Escape') return openSettings(false);
  if (!MOVE.test(e.code) || (/INPUT|BUTTON/.test(e.target.tagName) && !/^Key/.test(e.code))) return;
  e.preventDefault(); const c = SAME[e.code] || e.code;
  if (c === 'KeyW' && !e.repeat) { const t = performance.now(); fly.sprint = t - tapW < 300; tapW = t; }
  keys.add(c); glide = null; start();
});
addEventListener('keyup', e => keys.delete(SAME[e.code] || e.code)); addEventListener('blur', () => keys.clear());
document.addEventListener('visibilitychange', () => keys.clear());

const ptr = new Map(); let moved = 0;
canvas.addEventListener('contextmenu', e => e.preventDefault());
canvas.addEventListener('pointerdown', e => { if (locked()) return; try { canvas.setPointerCapture(e.pointerId); } catch (x) { /* already gone */ } ptr.set(e.pointerId, [e.clientX, e.clientY]); moved = 0; openSettings(false); });
for (const n of ['pointerup', 'pointercancel']) canvas.addEventListener(n, e => ptr.delete(e.pointerId));
canvas.addEventListener('pointermove', e => {
  const o = ptr.get(e.pointerId); if (!o || locked()) return; const dx = e.clientX - o[0], dy = e.clientY - o[1]; ptr.set(e.pointerId, [e.clientX, e.clientY]);
  moved += Math.abs(dx) + Math.abs(dy); if (moved > 5) { turn(dx, dy, touch ? .005 : .0035); start(); }
});
document.addEventListener('mousemove', e => { if (locked() && performance.now() - lockedAt > 150 && Math.hypot(e.movementX, e.movementY) < 500) turn(e.movementX, e.movementY, .0021); });
canvas.addEventListener('click', e => {
  canvas.focus({ preventScroll: true });
  if (locked()) { if (performance.now() - lockedAt > 150) act(aim); return; }
  if (moved > 5) return;
  if (touch || noLock) { const b = canvas.getBoundingClientRect(); act(look(e.clientX - b.left, e.clientY - b.top, touch ? 26 : 14)); } else { start(); lock(); }
});
document.addEventListener('pointerlockchange', () => { lockedAt = performance.now(); ptr.clear(); if (!locked()) keys.clear(); stage.classList.toggle('locked', locked()); hint(); });
canvas.addEventListener('wheel', e => { e.preventDefault(); opt.speed = clamp(opt.speed - clamp(e.deltaY, -120, 120) / 120 * .08, -1, TOP); apply(true); hint([['', `Flying speed ${Math.round(CRUISE * 10 ** opt.speed)} m/s`]], 1400); }, { passive: false });
for (const b of $('lift').children) { b.onpointerdown = e => { b.setPointerCapture(e.pointerId); keys.add(b.dataset.k); glide = null; start(); }; b.onpointerup = b.onpointercancel = () => keys.delete(b.dataset.k); }
{ const s = $('stick'), k = s.firstElementChild, set = e => { const b = s.getBoundingClientRect(), r = b.width / 2; let x = (e.clientX - b.left - r) / r, y = (e.clientY - b.top - r) / r; const l = Math.max(1, Math.hypot(x, y)); stick.x = x / l; stick.y = y / l; k.style.transform = `translate(${stick.x * 37}px,${stick.y * 37}px)`; };
  s.onpointerdown = e => { s.setPointerCapture(e.pointerId); set(e); glide = null; start(); }; s.onpointermove = e => { if (s.hasPointerCapture(e.pointerId)) set(e); }; s.onpointerup = s.onpointercancel = () => { stick.x = stick.y = 0; k.style.transform = ''; }; }

function act(a) {
  if (a && a.station) return goToStation(a.station);
  if (a && a.ls && !(selected && selected.join() === a.ls.join())) { selected = a.ls; hint([['', a.ls.map(i => D.lines[i][0]).join(' and ') + ' highlighted. Click open space to clear.']], 3200); }
  else selected = null;
}

/* ---------- hints ---------- */
let hintT = 0;
function hint(list, ms) {
  clearTimeout(hintT); const k = $('keys');
  if (!list) {
    if (touch) { list = [['', 'Use the pad to fly and drag to look. Tap a station to go there, or a tunnel to highlight its line.']]; ms = flown ? 6000 : 0; }
    else if (locked()) { list = [['Space', 'up'], ['Shift', 'down'], ['Scroll', 'speed'], ['Click', 'go to a station or highlight a line'], ['M', 'map'], ['Esc', 'free the mouse']]; ms = 9000; }
    else if (!flown) list = [['W A S D', 'fly'], ['Space', 'up'], ['Shift', 'down'], ['Click', 'look around with the mouse']];
    else list = noLock ? [['Drag', 'look around'], ['Click', 'go to a station or highlight a line'], ['M', 'map']] : [['Click', 'look around with the mouse'], ['M', 'map']];
  } else hintT = setTimeout(() => locked() || touch ? k.classList.add('off') : hint(), ms);
  k.replaceChildren(...list.map(([keysText, what]) => { const s = el('span'); for (const t of keysText.split(' ').filter(Boolean)) s.append(el('kbd', t)); s.append(what); return s; })); k.classList.remove('off');
  if (ms) { clearTimeout(hintT); hintT = setTimeout(() => locked() || touch ? k.classList.add('off') : hint(), ms); }
}

/* ---------- what is under the reticle ---------- */
const P = new V3();
function look(x, y, reach = 13) {
  const vx = U.vex.value, far = U.fog.value * 1.25; let best = null, bd = reach + 5;
  if (opt.names || reach) for (const o of stations) for (const [, px, py, z] of o.pl) {
    P.set(px, (z + RAIL) * vx, -py); const d = P.distanceTo(cam.position); if (d < 110 || d > far) continue; P.project(cam); if (P.z > 1) continue;
    const e = Math.hypot((P.x + 1) / 2 * W - x, (1 - P.y) / 2 * HH - y) + d / far * 14; if (e < bd) { bd = e; best = o; }
  }
  const line = lineAt(x, y, far); inside = line.inside;
  if (best) return { station: best };
  return line.ls ? line : null;
}
function lineAt(x, y, far) {                                         // nearest tunnel to the ray through a screen point
  const m = cam.matrixWorldInverse.elements, vx = U.vex.value, tan = Math.tan(cam.fov * Math.PI / 360), slack = 14 * tan / HH;
  let rx = (x / W * 2 - 1) * tan * cam.aspect, ry = (1 - y / HH * 2) * tan, rz = -1; const l = Math.hypot(rx, ry, rz); rx /= l; ry /= l; rz /= l;
  let hit = null, hitT = far, close = null, closeG = slack, inn = null;
  const sub = selected && U.selA.value > .5;
  for (const c of chains) {
    if (Math.hypot(c.x - cam.position.x, c.z - cam.position.z) - c.R > far) continue;
    const p = c.p, thick = mix(.0032, .0021, under) * (sub && !c.ls.some(i => selected.includes(i)) ? .55 : 1); let ax, ay, az;
    for (let i = 0; i < p.length; i += 4) {
      const X = p[i], Y = p[i + 1] * vx, Z = p[i + 2], bx = m[0] * X + m[4] * Y + m[8] * Z + m[12], by = m[1] * X + m[5] * Y + m[9] * Z + m[13], bz = m[2] * X + m[6] * Y + m[10] * Z + m[14];
      if (i) {
        const ex = bx - ax, ey = by - ay, ez = bz - az, ee = ex * ex + ey * ey + ez * ez || 1, ae = ax * ex + ay * ey + az * ez, ar = ax * rx + ay * ry + az * rz, er = ex * rx + ey * ry + ez * rz, R0 = c.r + p[i + 3] * 1.3, n = clamp(-ae / ee, 0, 1);
        if (Math.hypot(ax + n * ex, ay + n * ey, az + n * ez) < R0) inn = c.ls;
        const u = clamp((er * ar - ae) / (ee - er * er || 1), 0, 1), t = ar + u * er;
        if (t > 0 && t < far) {
          const gap = Math.sqrt(Math.max(0, (ax + u * ex) ** 2 + (ay + u * ey) ** 2 + (az + u * ez) ** 2 - t * t)) - Math.max(R0, t * thick), at = () => ({ ls: c.ls, x: mix(p[i - 4], X, u), y: mix(p[i - 3], p[i + 1], u) - RAIL, z: mix(p[i - 2], Z, u) });
          if (gap <= 0) { if (t < hitT) { hitT = t; hit = at(); } } else if (!hit && gap / t < closeG) { closeG = gap / t; close = at(); }
        }
      }
      ax = bx; ay = by; az = bz;
    }
  }
  if (inn) return { ls: inn, inside: inn, x: fly.x, y: fly.y, z: fly.z };
  return hit || close || {};
}
const metres = v => Math.round(Math.abs(v)) + ' m', guess = (l, text) => (D.lines[l][0] === 'Elizabeth' && /down/.test(text) ? 'about ' : '') + text, down = v => v < 1.5 ? 'at street level' : metres(v) + ' down';
let tipKey = '';
function showTip() {
  const t = $('tip'), a = aim; $('reticle').className = !a ? '' : a.station ? 'stn' : 'aim'; t.classList.toggle('on', !!a); if (!a) return;
  if (t.dataset.w !== W + '|' + tipKey) { t.dataset.w = W + '|' + tipKey; const w = t.offsetWidth, x = W / 2 + 24 + w > W - 10 ? Math.max(10, W - 10 - w) : W / 2 + 24; t.style.left = x + 'px'; t.style.top = `calc(50% + ${x < W / 2 + 24 ? 30 : 18}px)`; }
  const key = a.station ? 's' + a.station.name + a.station.x : a.ls.join() + '|' + down(ground(a.x, -a.z) - a.y); if (key === tipKey) return; tipKey = key;
  const row = (l, text) => { const d = el('div'), i = el('i'); i.style.background = D.lines[l][1]; d.append(i, D.lines[l][0] + (a.station ? '' : ' line')); if (text) d.append(el('span', text)); return d; };
  if (a.station) { const o = a.station, seen = new Set(); t.replaceChildren(el('b', o.name), ...o.rows.map(([l, z]) => row(l, guess(l, down(o.g - z)))).filter(d => !seen.has(d.textContent) && seen.add(d.textContent))); if (!touch) t.append(el('small', 'Click to fly there')); }
  else { t.replaceChildren(...a.ls.map(l => row(l))); t.append(el('small', a.inside ? 'You are inside this tunnel' : guess(a.ls[0], key.split('|')[1]))); }
}

/* ---------- names in the scene ---------- */
const names = [], addName = o => { const s = el('span', o.name, o.mark ? 'mark' : ''); $('labels').append(s); names.push({ o, s, w: o.name.length * .54, on: false }); };
stations.forEach(addName); markList.forEach(addName); TubeWorld.onMark(addName);
function placeNames() {
  const vx = U.vex.value, far = mix(9000, 3400, under), list = [];
  for (const n of names) {
    const o = n.o; n.ok = false; if (o.mark ? !opt.marks || under > .5 : !opt.names) continue;
    P.set(o.x, o.mark ? o.g * vx + o.h + 5 : ((selected ? (o.pl.find(p => selected.includes(p[0])) || [0, 0, 0, o.low])[3] : o.low) + RAIL) * vx, -o.y); const d = P.distanceTo(cam.position); if (d > (o.mark ? 1800 + o.h * 26 : far) || d < 40) continue;
    if (selected && !o.mark && !o.pl.some(p => selected.includes(p[0]))) continue;
    P.project(cam); if (P.z > 1 || Math.abs(P.x) > 1 || Math.abs(P.y) > 1) continue;
    n.x = (P.x + 1) / 2 * W; n.y = (1 - P.y) / 2 * HH; n.d = d; n.ok = true; n.rank = d / (o.mark ? .8 : 1 + (o.lines - 1) * .35) * (n.on ? .85 : 1); list.push(n);
  }
  list.sort((a, b) => a.rank - b.rank); const small = W < 700, used = [[0, 0, small ? W * .5 : flown ? 260 : 420, small ? 60 : flown ? 60 : 140], [W - (small ? 170 : 260), 0, W, 160], [W - 200, HH - 200, W, HH], [W / 2 - 20, HH / 2 - 20, W / 2 + (aim ? 240 : 20), HH / 2 + (aim ? 110 : 20)]]; let k = 0;
  for (const n of list) {
    const f = clamp(1 - n.d / (n.o.mark ? 1800 + n.o.h * 26 : far), 0, 1), px = mix(12.5, 17, f * f), w = n.w * px, x = n.o.mark ? n.x - w / 2 : n.x + 12, y = n.o.mark ? n.y - px - 6 : n.y - px / 2, b = [x - 3, y - 3, x + w + 3, y + px + 3];
    if (k >= (small ? 16 : 40) || used.some(p => b[0] < p[2] && b[2] > p[0] && b[1] < p[3] && b[3] > p[1])) { n.ok = false; continue; }
    used.push(b); k++; n.s.style.cssText = `display:block;font-size:${px.toFixed(1)}px;opacity:${clamp(f * 4, 0, 1).toFixed(2)};transform:translate(${x.toFixed(1)}px,${y.toFixed(1)}px)`;
  }
  for (const n of names) { if (!n.ok && n.on) n.s.style.display = 'none'; n.on = n.ok; }
}
function readout() {
  const g = ground(fly.x, -fly.z), d = g - fly.y; let near = null, nd = 450; for (const o of stations) { const e = Math.hypot(o.x - fly.x, o.y + fly.z); if (e < nd) { nd = e; near = o; } }
  const sea = Math.abs(fly.y) < 1 ? 'at sea level' : metres(fly.y) + (fly.y < 0 ? ' below sea level' : ' above sea level');
  const text = [inside ? 'Inside the ' + D.lines[inside[0]][0] + ' line' : near ? 'Near ' + near.name : '', metres(d), (d > 0 ? 'below street, ' : 'above street, ') + sea], r = $('read');
  if (r.dataset.k !== text.join()) { r.dataset.k = text.join(); r.replaceChildren(el('b', text[0]), el('div', text[1], 'big'), el('span', text[2])); }
}

/* ---------- maps ---------- */
const all = [1e9, -1e9, 1e9, -1e9];
for (const c of chains) for (let i = 0; i < c.p.length; i += 4) { all[0] = Math.min(all[0], c.p[i]); all[1] = Math.max(all[1], c.p[i]); all[2] = Math.min(all[2], c.p[i + 2]); all[3] = Math.max(all[3], c.p[i + 2]); }
const M = { x: all[0] - 2000, z: all[2] - 2000, w: all[1] - all[0] + 4000, h: all[3] - all[2] + 4000 };
function drawMap(cv, s, line) {
  cv.width = Math.round(M.w * s); cv.height = Math.round(M.h * s); const g = cv.getContext('2d'); g.fillStyle = '#f3ead6'; g.fillRect(0, 0, cv.width, cv.height); g.setTransform(s, 0, 0, s, -M.x * s, -M.z * s);
  g.fillStyle = '#8fcdea'; g.beginPath(); const v = D.river[0], ix = D.river[1]; for (let i = 0; i < ix.length; i += 3) for (let k = 0; k < 3; k++) g[k ? 'lineTo' : 'moveTo'](v[ix[i + k] * 3], -v[ix[i + k] * 3 + 1]); g.fill();
  g.lineWidth = line / s; g.lineJoin = 'round';
  for (const c of chains) c.ls.forEach((l, n) => { g.strokeStyle = D.lines[l][1]; const seg = 5 * line / s; g.setLineDash(n ? [seg, seg * (c.ls.length - 1)] : []); g.lineDashOffset = -seg * n; g.beginPath(); for (let i = 0; i < c.p.length; i += 4) g[i ? 'lineTo' : 'moveTo'](c.p[i], c.p[i + 2]); g.stroke(); });
  g.setLineDash([]); g.fillStyle = '#fff'; g.strokeStyle = '#14171c'; g.lineWidth = line * .45 / s; for (const o of stations) { g.beginPath(); g.arc(o.x, -o.y, line * (o.lines > 1 ? 1 : .75) / s, 0, 7); g.fill(); g.stroke(); } g.setTransform(1, 0, 0, 1, 0, 0); return g;
}
const base = document.createElement('canvas'), MS = .042, mini = $('mini'), mg = mini.getContext('2d'); drawMap(base, MS, 5);
const arrow = (g, x, y, r) => { g.save(); g.translate(x, y); g.rotate(Math.PI - fly.yaw); g.beginPath(); g.moveTo(0, -r); g.lineTo(r * .72, r * .8); g.lineTo(0, r * .4); g.lineTo(-r * .72, r * .8); g.closePath(); g.fillStyle = '#dc241f'; g.strokeStyle = '#fff'; g.lineWidth = r * .22; g.stroke(); g.fill(); g.restore(); };
function drawMini() {
  const r = Math.min(devicePixelRatio, 2), n = Math.round(mini.clientWidth * r); if (!n) return; if (mini.width !== n) mini.width = mini.height = n;
  const span = 7600 * MS; mg.fillStyle = '#e4d9c2'; mg.fillRect(0, 0, n, n); mg.drawImage(base, (fly.x - M.x) * MS - span / 2, (fly.z - M.z) * MS - span / 2, span, span, 0, 0, n, n); arrow(mg, n / 2, n / 2, 9 * r);
}
let bigS = 1;
function openMap() {
  if (locked()) document.exitPointerLock(); openSettings(false); keys.clear(); $('map').showModal(); const wrap = $('mapwrap'), w = Math.max(wrap.clientWidth, 860), r = Math.min(devicePixelRatio, 2), tall = (innerHeight * .88 - 110) / (M.h / M.w), css = Math.max(860, Math.min(w, tall)); bigS = css / M.w;
  const b = $('big'), g = drawMap(b, bigS * r, 2.6 * r); b.style.width = css + 'px'; arrow(g, (fly.x - M.x) * bigS * r, (fly.z - M.z) * bigS * r, 11 * r); wrap.scrollLeft = (fly.x - M.x) * bigS - wrap.clientWidth / 2;
}
const mapPoint = e => { const b = $('big').getBoundingClientRect(), x = e.clientX - b.left, y = e.clientY - b.top; let s = null, sd = touch ? 20 : 11; for (const o of stations) { const d = Math.hypot((o.x - M.x) * bigS - x, (-o.y - M.z) * bigS - y); if (d < sd) { sd = d; s = o; } } return { x: x / bigS + M.x, z: y / bigS + M.z, px: x, py: y, s }; };
$('big').onpointermove = e => { const p = mapPoint(e), n = $('mapname'); n.style.display = p.s ? 'block' : 'none'; if (p.s) { n.textContent = p.s.name; const left = p.px + n.offsetWidth + 20 > $('big').clientWidth; n.style.transform = `translate(${left ? p.px - n.offsetWidth - 10 : p.px + 14}px,${Math.max(0, p.py - 28)}px)`; } };
$('big').onclick = e => { const p = mapPoint(e); $('map').close(); if (p.s) goToStation(p.s); else { const y = ground(p.x, -p.z) + 260 / opt.vex; goTo(p.x, y, p.z, [p.x + Math.sin(fly.yaw) * 900, y - 260 / opt.vex, p.z + Math.cos(fly.yaw) * 900]); } canvas.focus({ preventScroll: true }); lock(); };
mini.onclick = $('mapb').onclick = openMap; $('mapx').onclick = () => $('map').close(); $('map').addEventListener('close', () => $('mapname').style.display = 'none');
function openSettings(on) { $('settings').hidden = !on; $('setb').setAttribute('aria-expanded', on); }
$('setb').onclick = () => openSettings($('settings').hidden); $('aboutb').onclick = () => $('about').showModal(); $('aboutx').onclick = () => $('about').close();
if (!document.fullscreenEnabled) $('fullb').hidden = true;
$('fullb').onclick = () => { const r = document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen(); if (r && r.catch) r.catch(() => $('fullb').hidden = true); };

/* ---------- frame ---------- */
let ratio = Math.min(devicePixelRatio, 2), slow = 0, last = 0, frame = 0;
function size() { W = stage.clientWidth; HH = stage.clientHeight; if (!W || !HH) return; gl.setPixelRatio(ratio); gl.setSize(W, HH, false); cam.aspect = W / HH; U.px.value = ratio; }
const ro = new ResizeObserver(size); ro.observe(stage);
const fwd = new V3(), want = new V3(), ease = (rate, dt) => 1 - Math.exp(-dt * rate);
function step(dt) {
  U.vex.value += (opt.vex - U.vex.value) * (calm ? 1 : ease(5, dt)); const vx = U.vex.value, on = c => keys.has(c) ? 1 : 0;
  if (glide) {
    glide.t += dt / glide.T; const k = clamp(glide.t, 0, 1), e = k * k * k * (k * (6 * k - 15) + 10); for (const n of ['x', 'y', 'z', 'yaw', 'pitch']) fly[n] = mix(glide.a[n], glide.b[n], e);
    fly.y += Math.sin(Math.PI * e) * glide.hop; if (k >= 1) glide = null;
  } else {
    if (!keys.has('KeyW')) fly.sprint = false;
    const a = on('KeyW') - on('KeyS') - stick.y, b = on('KeyD') - on('KeyA') + stick.x, u = on('Space') - on('ShiftLeft'), n = Math.max(1, Math.hypot(a, b)), sp = CRUISE * 10 ** opt.speed * (fly.sprint ? SPRINT : 1), s = Math.sin(fly.yaw), c = Math.cos(fly.yaw);
    want.set((s * a - c * b) / n * sp, u * sp * .6, (c * a + s * b) / n * sp); if (!flown && !calm) want.set(s * 22, 0, c * 22);
    fly.v.lerp(want, ease(want.lengthSq() > fly.v.lengthSq() ? 5 : 6.5, dt)); fly.x += fly.v.x * dt; fly.z += fly.v.z * dt; fly.y += fly.v.y * dt / vx;
  }
  fly.x = clamp(fly.x, M.x - 3000, M.x + M.w + 3000); fly.z = clamp(fly.z, M.z - 3000, M.z + M.h + 3000); fly.y = clamp(fly.y, -150, 2500);
  cam.position.set(fly.x, fly.y * vx, fly.z); fwd.set(Math.sin(fly.yaw) * Math.cos(fly.pitch), Math.sin(fly.pitch), Math.cos(fly.yaw) * Math.cos(fly.pitch)); cam.lookAt(P.copy(cam.position).add(fwd));
  fly.fov += ((W < HH ? 76 : 62) + (fly.sprint && !calm ? 13 : 0) - fly.fov) * ease(5, dt); cam.fov = fly.fov;
  const h = cam.position.y - ground(fly.x, -fly.z) * vx; cam.near = clamp(h * .06, .4, 12); cam.updateProjectionMatrix(); cam.updateMatrixWorld();
  under += ((h < 0 ? 1 : 0) - under) * ease(7, dt); U.under.value = under; stage.classList.toggle('under', under > .5); TubeWorld.update(under); TubeCity.update(cam, under, dt); TubeDetail.update(cam, under);
  // highlight fades between lines instead of snapping
  const target = aim && aim.ls ? aim.ls : null, same = (v, l) => l && v.x === l[0] && v.y === l[1 % l.length] && v.z === l[2 % l.length], fade = (v, amt, l, r) => { if (l && !same(v.value, l) && amt.value < .08) v.value.set(l[0], l[1 % l.length], l[2 % l.length]); amt.value += ((same(v.value, l) ? 1 : 0) - amt.value) * ease(r, dt); };
  fade(U.hov, U.hovA, target, 14); fade(U.sel, U.selA, selected, 9);
}
function tick(now) {
  requestAnimationFrame(tick); const raw = (now - last) / 1000 || 0, dt = Math.min(.25, raw); last = now; if (!calm) U.time.value += dt; if ($('map').open) return;
  step(dt); gl.render(scene, cam); frame++;
  if (frame % 3 === 0) { aim = look(W / 2, HH / 2); showTip(); } if (frame % 2 === 0) placeNames(); if (frame % 5 === 0) readout(); if (frame % 3 === 1) drawMini();
  if (!window.TUBE_NOAUTO && frame > 60 && raw < .5) { slow = mix(slow, raw, .04); if (slow > .029 && (TubeCity.range > .3 || ratio > .7)) { if (TubeCity.range > .3) TubeCity.range *= .75; if (slow > .045 || TubeCity.range <= .5) ratio = Math.max(.7, ratio * .8); slow = .016; size(); } }   // draw fewer distant buildings and soften the picture before dropping frames
}
apply(false); hint(); size(); requestAnimationFrame(t => { last = t; tick(t); $('load').classList.add('gone'); setTimeout(() => TubeCity.load(fly.x, fly.z), 300); });
window.TUBE_DEBUG = { fly, U, stations, look, act, goToStation, opt, cam, D, chains, gl, get aim() { return aim; }, get selected() { return selected; }, get glide() { return glide; } };
}
