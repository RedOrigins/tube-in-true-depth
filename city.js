/* The city above ground: real buildings, bridges, parks, lakes and trees, streamed in as eight sections.
   Buildings are true to scale in every direction; only the ground under them follows the height stretch. */
const TubeCity = (() => {
  const { U, scene, ground, D } = TubeWorld, V2 = THREE.Vector2;
  const PALETTE = ['#b98d6b', '#e3d6bb', '#efe8da', '#9fc0d2', '#6d8ea6', '#c3bfb7', '#7d8289', '#9db3ab', '#a9b4bd', '#f7f5ef', '#b5674f', '#d8b04a', '#7fa9d0', '#8aa777', '#cfc3a9', '#9a7a62'].map(c => new THREE.Color(c));
  const S = { ...U, city: { value: 0 }, solid: { value: .8 }, tones: { value: PALETTE } }, tiles = [], opt = { on: true };
  const FOG = 'uniform vec3 fogc;uniform float fog;vec3 fogged(vec3 c,float d){return mix(c,fogc,1.-exp(-d*d/(fog*fog)));}const vec3 SUN=vec3(-.52,.62,.58);';
  const VERT = `uniform float vex;uniform vec3 tones[16];attribute vec2 gc;varying vec3 wp,rp,tone;varying float hh,glass,plain;
void main(){hh=position.y;tone=tones[int(gc.y+.5)];float k=floor(gc.y+.5);plain=(k>5.5&&k<9.5)||k==11.||k==13.||k==14.?1.:0.;glass=step(2.5,gc.y)*step(gc.y,4.5);wp=vec3(position.x,gc.x*vex+position.y,position.z);rp=vec3(position.x-cameraPosition.x,wp.y-cameraPosition.y,position.z-cameraPosition.z);gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);}`;
  const pre = new THREE.ShaderMaterial({ uniforms: S, side: THREE.DoubleSide, colorWrite: false, vertexShader: VERT, fragmentShader: 'uniform float city;void main(){if(city<.02)discard;gl_FragColor=vec4(0.);}' });
  const skin = new THREE.ShaderMaterial({
    uniforms: S, side: THREE.DoubleSide, transparent: true, depthWrite: false, depthFunc: THREE.LessEqualDepth, extensions: { derivatives: true }, vertexShader: VERT,
    fragmentShader: `uniform float city,solid;varying vec3 wp,rp,tone;varying float hh,glass,plain;${FOG}
void main(){float d=length(rp);vec3 V=-rp/d,N=normalize(cross(dFdx(rp),dFdy(rp)));if(dot(N,V)<0.)N=-N;
float up=smoothstep(.5,.9,N.y),l=max(dot(N,normalize(SUN)),0.),near=1.-smoothstep(250.,900.,d);
vec3 c=tone;vec2 t=normalize(vec2(-N.z,N.x)+1e-5);float a=dot(wp.xz,t);
vec2 w=vec2(a/3.2,hh/3.5),f=fwidth(w)+1e-4;vec2 q=smoothstep(vec2(.24)-f,vec2(.24)+f,abs(fract(w)-.5));float win=(1.-q.x)*(1.-q.y)*near*step(abs(N.y),.45)*(1.-step(.5,plain))*step(1.,hh);
c=mix(c,mix(vec3(.24,.28,.33),vec3(.75,.88,.96),glass*.6+.25*max(N.y,0.)),win*mix(.42,.6,glass));
c=mix(c,mix(c,vec3(.80,.78,.74),.45),up);
float sky=.5+.5*N.y;c*=.50+.20*sky+.52*l;c*=mix(1.,smoothstep(-6.,14.,hh)*.35+.65,1.-up);
if(glass>.5)c+=vec3(.75,.88,.95)*pow(1.-max(dot(N,V),0.),3.)*.35*(1.-up)+vec3(1.,.93,.8)*pow(max(dot(reflect(-V,N),normalize(SUN)),0.),40.)*.5;
gl_FragColor=vec4(fogged(c,d),city*mix(solid,1.,smoothstep(3500.,9000.,d))*smoothstep(4.,40.,d));}`
  });
  const leaf = new THREE.ShaderMaterial({
    uniforms: S,
    vertexShader: 'uniform float vex,px,city;attribute float r;varying float d,k;void main(){k=fract(r*7.31);vec3 w=vec3(position.x,position.y*vex+r*.95,position.z);d=distance(w,cameraPosition);gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);gl_PointSize=city<.3?0.:min(px*r*projectionMatrix[1][1]*760./d,260.);}',
    fragmentShader: `varying float d,k;${FOG}void main(){vec2 p=gl_PointCoord*2.-1.;p.y=-p.y;float a=atan(p.y,p.x),r=length(p)/(.90+.07*sin(a*5.+k*20.)+.04*sin(a*11.+k*50.));if(r>1.)discard;vec3 n=vec3(p,sqrt(max(0.,1.-r*r)));float l=.52+.50*max(dot(n,normalize(vec3(-.35,.75,.45))),0.);gl_FragColor=vec4(fogged(mix(vec3(.36,.50,.24),vec3(.56,.64,.31),k)*l*1.25,d),1.);}`
  });

  /* ---- parks, woods and lakes are painted into two maps the ground shader reads: one wide, one sharp for the centre ---- */
  const wide = { x: D.terrain.x0, z: -D.terrain.y1, w: D.terrain.w * 100, h: D.terrain.h * 100 }, mid = { x: -7000, z: -5500, w: 16000, h: 10000 };
  for (const [m, name] of [[wide, 'landA'], [mid, 'landB']]) {
    m.cv = document.createElement('canvas'); const max = Math.min(TubeWorld.maxTexture || 4096, matchMedia('(hover:none)').matches ? 2048 : 4096); m.cv.width = max; m.cv.height = Math.round(max * m.h / m.w); m.g = m.cv.getContext('2d'); m.g.fillStyle = '#000'; m.g.fillRect(0, 0, m.cv.width, m.cv.height);
    m.t = new THREE.CanvasTexture(m.cv); m.t.generateMipmaps = true; m.t.minFilter = THREE.LinearMipmapLinearFilter; m.t.anisotropy = 4; m.t.flipY = false; U[name].value = m.t; U[name + 'r'].value.set(m.x, m.z, m.w, m.h);
  }
  function paint(areas, n) {
    for (const m of [wide, mid]) {
      const g = m.g, s = m.cv.width / m.w; g.setTransform(s, 0, 0, s, -m.x * s, -m.z * s);
      for (const [k, col] of [['0', '#f00'], ['1', '#0f0'], ['2', '#00f']]) { g.fillStyle = col; for (const a of areas[k] || []) { g.beginPath(); for (const q of a) { for (let i = 0; i < q.length; i += 2) g[i ? 'lineTo' : 'moveTo'](q[i], -q[i + 1]); g.closePath(); } g.fill('evenodd'); } }
    }
    (n <= 4 ? mid : wide).t.needsUpdate = true;                        // the centre reads the sharp map, the rest the wide one
  }

  const bytes = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
  function builder() { return { p: [], g: [], ix: [], b: [1e9, -1e9, 1e9, -1e9, 0] }; }
  function flush(t, big, edge) {
    if (!t.ix.length) return; const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(t.p, 3)); geo.setAttribute('gc', new THREE.Float32BufferAttribute(t.g, 2)); geo.setIndex(t.ix);
    const [x0, x1, z0, z1, top] = t.b, cx = (x0 + x1) / 2, cz = (z0 + z1) / 2, R = Math.hypot(x1 - x0, z1 - z0) / 2; geo.boundingSphere = new THREE.Sphere(new THREE.Vector3(cx, 300, cz), Math.hypot(R, 700 + top));
    const a = new THREE.Mesh(geo, pre), b = new THREE.Mesh(geo, skin); a.renderOrder = 6; b.renderOrder = 7; scene.add(a, b); tiles.push({ m: [a, b], cx, cz, R, far: big ? 18000 : edge });
  }
  const pause = () => new Promise(r => setTimeout(r, 0));

  async function section(n) {
    const C = window.CITY[n]; paint(C.areas, n);
    const buf = bytes(C.solids), dv = new DataView(buf.buffer), size = n <= 4 ? 1250 : 3000, groups = new Map(); let o = 0, t0 = performance.now();
    for (let s = 0; s < C.count; s++) {
      const ox = dv.getInt32(o, true) / 10, oy = dv.getInt32(o + 4, true) / 10, gz = dv.getInt16(o + 8, true) / 10, lo = dv.getInt16(o + 10, true) / 10, h = dv.getInt16(o + 12, true) / 10, rh = dv.getUint16(o + 14, true) / 10, kind = buf[o + 16], col = buf[o + 17], nr = buf[o + 18]; o += 19;
      const rings = []; for (let r = 0; r < nr; r++) { const k = dv.getUint16(o, true); o += 2; const q = []; for (let i = 0; i < k; i++) { q.push(new V2(ox + dv.getInt16(o, true) / 5, oy + dv.getInt16(o + 2, true) / 5)); o += 4; } rings.push(q); }
      const roof = kind & 15, key = (kind & 32 || h > 32 ? 'b' : 's') + Math.floor(ox / size) + ',' + Math.floor(oy / size); let t = groups.get(key); if (!t) groups.set(key, t = builder());
      const V = (x, y, hh, g) => { t.p.push(x, hh, -y); t.g.push(g, col); t.b[0] = Math.min(t.b[0], x); t.b[1] = Math.max(t.b[1], x); t.b[2] = Math.min(t.b[2], -y); t.b[3] = Math.max(t.b[3], -y); return t.p.length / 3 - 1; };
      if (roof === 4) { /* a bar between two points: cables, arches, masts */
        const [a, b] = rings[0], A = new THREE.Vector3(a.x, lo, -a.y), B = new THREE.Vector3(b.x, h, -b.y), dir = B.clone().sub(A).normalize(), side = Math.abs(dir.y) > .99 ? new THREE.Vector3(1, 0, 0) : new THREE.Vector3(-dir.z, 0, dir.x).normalize(), up = side.clone().cross(dir), i = [];
        t.b[4] = Math.max(t.b[4], lo, h); for (const e of [A, B]) for (const [u, v] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { const q = e.clone().addScaledVector(side, u * rh / 2).addScaledVector(up, v * rh / 2); i.push(V(q.x, -q.z, q.y, gz)); }
        for (let k = 0; k < 4; k++) { const m = (k + 1) % 4; t.ix.push(i[k], i[m], i[k + 4], i[m], i[m + 4], i[k + 4]); } t.ix.push(i[0], i[1], i[2], i[0], i[2], i[3], i[4], i[5], i[6], i[4], i[6], i[7]); continue;
      }
      const eave = roof ? Math.max(lo + .3, h - rh) : h; t.b[4] = Math.max(t.b[4], h); let first = 0;
      rings.forEach((q, r) => {
        const base = t.p.length / 3; if (!r) first = base;
        for (const v of q) { V(v.x, v.y, lo, lo === 0 && gz > .5 ? Math.min(gz, ground(v.x, v.y)) : gz); V(v.x, v.y, eave, gz); }
        for (let i = 0; i < q.length; i++) { const a = base + i * 2, b = base + ((i + 1) % q.length) * 2; t.ix.push(a, b, a + 1, b, b + 1, a + 1); }
      });
      const q = rings[0], k = q.length, topOf = i => first + i * 2 + 1, cx = q.reduce((a, v) => a + v.x, 0) / k, cy = q.reduce((a, v) => a + v.y, 0) / k;
      if (roof === 1) { const c = V(cx, cy, h, gz); for (let i = 0; i < k; i++) t.ix.push(topOf(i), topOf((i + 1) % k), c); }
      else if (roof === 2) {
        let prev = q.map((_, i) => topOf(i)); for (let j = 1; j < 5; j++) { const a = j / 5 * Math.PI / 2, f = Math.cos(a), y = eave + Math.sin(a) * (h - eave), now = q.map(v => V(cx + (v.x - cx) * f, cy + (v.y - cy) * f, y, gz)); for (let i = 0; i < k; i++) { const m = (i + 1) % k; t.ix.push(prev[i], prev[m], now[i], prev[m], now[m], now[i]); } prev = now; }
        const c = V(cx, cy, h, gz); for (let i = 0; i < k; i++) t.ix.push(prev[i], prev[(i + 1) % k], c);
      } else if (roof === 3 && k === 4) {
        const s0 = q[0].distanceTo(q[1]) < q[1].distanceTo(q[2]) ? 0 : 1, m = i => { const a = q[i % 4], b = q[(i + 1) % 4]; return V((a.x + b.x) / 2, (a.y + b.y) / 2, h, gz); }, A = m(s0), B = m(s0 + 2), T = i => topOf((s0 + i) % 4);
        t.ix.push(T(0), T(1), A, T(2), T(3), B, T(1), T(2), B, T(1), B, A, T(3), T(0), A, T(3), A, B);
      } else {
        const flat = rings.flat(), map = []; rings.forEach((r, j) => { const start = rings.slice(0, j).reduce((a, x) => a + x.length, 0); r.forEach((_, i) => map.push(first + (start + i) * 2 + 1)); });
        const cap = f => { for (const [a, b, c] of f) t.ix.push(map[a], map[b], map[c]); };
        cap(k === 4 && nr === 1 ? [[0, 1, 2], [0, 2, 3]] : THREE.ShapeUtils.triangulateShape(q.slice(), rings.slice(1).map(r => r.slice()))); if (flat.length !== map.length) throw new Error('ring count');
      }
      if ((s & 63) === 0 && performance.now() - t0 > 9) { await pause(); t0 = performance.now(); }
    }
    for (const [k, t] of groups) { flush(t, k[0] === 'b', n <= 4 ? 5200 : 6500); if (performance.now() - t0 > 9) { await pause(); t0 = performance.now(); } }
    const tr = new Int32Array(bytes(C.trees).buffer), wood = new Map();
    for (let i = 0; i < tr.length; i += 2) { const x = tr[i], y = tr[i + 1], key = Math.floor(x / 3000) + ',' + Math.floor(y / 3000); if (!wood.has(key)) wood.set(key, { p: [], r: [] }); const w = wood.get(key); w.p.push(x, ground(x, y), -y); w.r.push(4.5 + (Math.abs(x * 13 + y * 7) % 40) / 11); }
    for (const w of wood.values()) { const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(w.p, 3)); geo.setAttribute('r', new THREE.Float32BufferAttribute(w.r, 1)); geo.computeBoundingSphere(); const c = geo.boundingSphere, m = new THREE.Points(geo, leaf); c.radius += 900; m.renderOrder = 8; scene.add(m); tiles.push({ m: [m], cx: c.center.x, cz: c.center.z, R: 1800, far: 7000 }); }
    if (C.river && C.river[0].length) { const p = C.river[0], o = []; for (let i = 0; i < p.length; i += 2) o.push(p[i], 1.5, -p[i + 1]); TubeWorld.addRiver(o, C.river[1]); }
    for (const l of C.labels || []) TubeWorld.addMark(l);
    delete window.CITY[n];
  }
  /* nearest sections first, one at a time, so flying stays smooth while the city fills in */
  let ready = 0; const done = [];
  async function load(x, z) {
    const mids = { 1: [-3500, -2500], 2: [4500, -2500], 3: [-3500, 2000], 4: [4500, 2000], 5: [-17000, -9000], 6: [12000, -10000], 7: [-13000, 5000], 8: [6000, 7000] };
    for (const n of Object.keys(mids).map(Number).sort((a, b) => Math.hypot(mids[a][0] - x, mids[a][1] - z) - Math.hypot(mids[b][0] - x, mids[b][1] - z))) {
      if (window.TUBE_SECTIONS && !window.TUBE_SECTIONS.includes(n)) continue;
      await new Promise(r => { const s = document.createElement('script'); s.src = `surface/s${n}.js`; s.onload = s.onerror = r; document.head.append(s); });
      if (window.CITY && window.CITY[n]) { await section(n); done.push(n); } ready++;
    }
    mid.t.needsUpdate = true; await pause(); wide.t.needsUpdate = true; TubeCity.loaded = true;
  }
  return {
    load, tiles, done, loaded: false, range: matchMedia('(hover:none)').matches ? .55 : 1, opt, S,
    update(cam, under, dt) {
      const want = opt.on ? 1 - under : 0; S.city.value += (want - S.city.value) * (1 - Math.exp(-dt * 5)); const show = S.city.value > .02, near = TubeCity.range;
      for (const t of tiles) { const v = show && Math.hypot(t.cx - cam.position.x, t.cz - cam.position.z) - t.R < t.far * near; for (const m of t.m) m.visible = v; }
    }
  };
})();
