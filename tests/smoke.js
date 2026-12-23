// Loads the page in Chromium and checks flying, aiming and gliding. Usage: node tests/smoke.js [path to three.min.js for offline runs]
const { chromium } = require('playwright'), path = require('path'), three = process.argv[2];
(async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] }), p = await b.newPage({ viewport: { width: 420, height: 320 } }), errors = [];
  p.on('pageerror', e => errors.push(e.message)); p.on('console', m => /shader|program not valid/i.test(m.text()) && errors.push(m.text().slice(0, 300)));
  if (three) { await p.route('**/three.min.js', r => r.fulfill({ path: three, contentType: 'text/javascript' })); await p.route('**/fonts.googleapis.com/**', r => r.abort()); }
  await p.goto('file://' + path.resolve(__dirname, '..', 'index.html')); await p.waitForFunction(() => window.TUBE_DEBUG, null, { timeout: 30000 });
  let bad = 0; const check = (name, ok, got) => { console.log((ok ? 'ok    ' : 'FAIL  ') + name + (got === undefined ? '' : ': ' + got)); if (!ok) bad++; };
  const get = f => p.evaluate(f);
  check('299 stations', await get(() => TUBE_DEBUG.stations.length) === 299);
  check('Elizabeth line has 41 stations', await get(() => { const T = TUBE_DEBUG, e = T.D.lines.findIndex(l => l[0] === 'Elizabeth'); return T.stations.filter(s => s.pl.some(p => p[0] === e)).length; }) === 41);
  check('Hampstead is deepest', await get(() => TUBE_DEBUG.stations.reduce((a, s) => s.g - s.low > a.g - a.low ? s : a).name) === 'Hampstead');
  await get(() => Object.assign(TUBE_DEBUG.fly, { x: 0, y: 90, z: 0, yaw: Math.PI / 2, pitch: 0 }));
  await p.keyboard.down('d'); await p.keyboard.up('d'); await p.waitForTimeout(900); await get(() => { TUBE_DEBUG.fly.pitch = -.8; });
  await p.keyboard.down('w'); await p.waitForTimeout(1500);
  const a = await get(() => [performance.now(), TUBE_DEBUG.fly.x, TUBE_DEBUG.fly.y]); await p.waitForTimeout(3000); const c = await get(() => [performance.now(), TUBE_DEBUG.fly.x, TUBE_DEBUG.fly.y]); await p.keyboard.up('w');
  const v = (c[1] - a[1]) / (c[0] - a[0]) * 1000; check('about 180 m/s', Math.abs(v - 180) < 12, v.toFixed(0) + ' m/s'); check('W stays level while looking down', Math.abs(c[2] - a[2]) < .1);
  const hits = await get(() => { const T = TUBE_DEBUG, W = document.getElementById('view'), miss = []; let n = 0; for (const c of T.chains) if (c.p.length > 120) for (const f of [.3, .7]) { const i = Math.floor(c.p.length / 4 * f) * 4, x = c.p[i], y = c.p[i + 1] * T.U.vex.value, z = c.p[i + 2]; T.cam.position.set(x + 45, y + 25, z + 40); T.cam.lookAt(x, y, z); T.cam.updateMatrixWorld(); const h = T.look(W.clientWidth / 2, W.clientHeight / 2, -99); n++; if (!h || !h.ls || !h.ls.some(l => c.ls.includes(l))) miss.push(T.D.lines[c.ls[0]][0]); } return [n, miss.length]; });
  check('aiming names the right line', hits[1] / hits[0] < .05, `${hits[0] - hits[1]} of ${hits[0]}`);
  for (const name of ['Bank', 'Hampstead', 'Amersham']) { await p.evaluate(n => { TUBE_DEBUG.goToStation(TUBE_DEBUG.stations.find(s => s.name === n)); document.dispatchEvent(new MouseEvent('mousemove', { movementX: 3 })); }, name); await p.waitForFunction(() => !TUBE_DEBUG.glide, null, { timeout: 15000 }); await p.waitForTimeout(700); const got = await get(() => TUBE_DEBUG.aim && TUBE_DEBUG.aim.station && TUBE_DEBUG.aim.station.name); check('glide ends aimed at ' + name, got === name, got); }
  await p.waitForFunction(() => TubeCity.loaded, null, { timeout: 60000 }); check('all 8 city sections load', await get(() => TubeCity.done.length) === 8);
  check('main-line tracks load', await get(() => TubeCity.rails && TubeCity.tiles.filter(t => t.kind === 'r').length > 20));
  await get(() => { for (let i = 0; i < 60; i++) document.getElementById('view').dispatchEvent(new WheelEvent('wheel', { deltaY: -120, cancelable: true })); });
  const top = await get(() => document.getElementById('o-speed').textContent); check('scroll wheel reaches 9 km/s', parseInt(top.replace(/\D/g, '')) > 8900, top);
  check('no page or shader errors', !errors.length, errors[0]); await b.close(); process.exit(bad ? 1 : 0);
})();
