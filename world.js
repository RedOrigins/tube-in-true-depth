/* Builds the scene: sky, ground, river, streets, tunnels, stations and landmarks.
   World axes: x = east, y = height above sea level (times the height stretch), z = south, all in metres. */
const TubeWorld = (() => {
  const D = window.TUBE, V3 = THREE.Vector3, RAIL = 1.5;           // RAIL: platform level -> tunnel centre
  const SUB = ['Circle', 'District', 'Hammersmith & City', 'Metropolitan'];   // shallow lines with bigger tunnels
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t;

  /* ---- ground heights ---- */
  const T = D.terrain, H = new Int16Array(Uint8Array.from(atob(T.b), c => c.charCodeAt(0)).buffer), NONE = -32768;
  const cell = (i, j) => { const v = H[j * T.w + i]; return v === NONE ? NaN : v / 10; };
  function ground(x, y) {
    const c = clamp((x - T.x0) / 100, 0, T.w - 1.001), r = clamp((T.y1 - y) / 100, 0, T.h - 1.001), i = c | 0, j = r | 0, u = c - i, v = r - j;
    const h = mix(mix(cell(i, j), cell(i + 1, j), u), mix(cell(i, j + 1), cell(i + 1, j + 1), u), v);
    return h === h ? h : 20;                                        // off the edge of the model
  }

  /* ---- shared uniforms ---- */
  const pal = D.lines.map(l => new THREE.Color(l[1]));
  const U = {
    vex: { value: 4 }, under: { value: 0 }, fog: { value: 15000 }, fogc: { value: new THREE.Color() }, time: { value: 0 }, px: { value: 1 }, pal: { value: pal },
    hov: { value: new V3(-1, -1, -1) }, hovA: { value: 0 }, sel: { value: new V3(-1, -1, -1) }, selA: { value: 0 }, streets: { value: 1 }, show: { value: .7 },
    landA: { value: null }, landB: { value: null }, landAr: { value: new THREE.Vector4(0, 0, 1, 1) }, landBr: { value: new THREE.Vector4(0, 0, 1, 1) }
  };
  const FOG = 'uniform vec3 fogc;uniform float fog;vec3 fogged(vec3 c,float d){return mix(c,fogc,1.-exp(-d*d/(fog*fog)));}';
  const SUN = 'const vec3 SUN=vec3(-.52,.62,.58);';
  const scene = new THREE.Scene(); scene.autoUpdate = false;                 // things are placed once: no matrices to work out again every frame
  /* line colours seen from above: tunnels mark their pixels with 2, and ground and water are drawn in two goes, thinner over those pixels */
  /* what covers a pixel, in the stencil. 2: a tunnel; 7: a building in its final colour, so whatever comes later leaves it alone; 15: the same, but a distant block; 1: a building while the city fades, to be blended in later */
  const above = [], keep = { stencilWrite: true, stencilRef: 4, stencilFuncMask: 4, stencilFunc: THREE.NotEqualStencilFunc }, marks = { stencilWrite: true, stencilRef: 2, stencilFunc: THREE.AlwaysStencilFunc, stencilZPass: THREE.ReplaceStencilOp };
  const covers = [], cover = (geo, mat, order) => {
    Object.assign(mat, { stencilWrite: true, stencilRef: 2, stencilFuncMask: 2, stencilFunc: THREE.NotEqualStencilFunc }); const m = add(geo, mat, order), thin = mat.clone(); thin.uniforms = mat.uniforms; thin.defines = { THIN: 1 }; thin.stencilFunc = THREE.EqualStencilFunc; thin.stencilFuncMask = 7; const o = add(geo, thin, order); if (geo.cells) { cells(m); cells(o); } covers.push(m, o); return m;
  };
  const add = (geo, mat, order, Kind = THREE.Mesh) => { const m = new Kind(geo, mat); m.frustumCulled = false; m.renderOrder = order; scene.add(m); return m; };
  const buffer = (parts, index) => { const g = new THREE.BufferGeometry(); for (const [n, a, s] of parts) g.setAttribute(n, new THREE.Float32BufferAttribute(a, s)); if (index) g.setIndex(index); return g; };

  /* ---- drawing only what is in view ----
     cut() sorts a geometry's triangles into square cells, each with a tight box that follows the height stretch. Every frame the cells outside the view,
     or outside the distances where the shader shows anything at all, are left out; what remains goes to the graphics card as one multi-draw call. */
  let stamp = 0, eye = null, north = false, next = null; scene.onBeforeRender = (r, s, cam) => { stamp++; eye = cam.position; north = cam.matrixWorld.elements[10] > 0; next = null; };
  const LOD = [2500, 7000];
  const none = () => 0, always = () => 1e9, faded = () => 18000, split = () => LOD[0], last = () => LOD[1], NEAR = { far: split }, MID = { past: split, far: last }, FAR = { past: last };
  function cut(geo, size, { g = none, h = none, pad = 1, wide = 0, near = none, far = always, past = null, step = 3, front = false, key: keyOf = null, face = null, inOrder = false }) {
    const p = geo.attributes.position.array, ix = geo.index ? geo.index.array : Uint32Array.from({ length: p.length / 3 }, (_, i) => i), n = ix.length / step; let x0 = 1e9, z0 = 1e9, x1 = -1e9, z1 = -1e9; for (let i = 0; i < p.length; i += 3) { x0 = Math.min(x0, p[i]); x1 = Math.max(x1, p[i]); z0 = Math.min(z0, p[i + 2]); z1 = Math.max(z1, p[i + 2]); }
    let most = 0; if (keyOf) for (const k of keyOf) most = Math.max(most, k);
    const nx = keyOf ? 0 : Math.floor((x1 - x0) / size) + 1, ids = new Int32Array(keyOf ? most + 1 : nx * (Math.floor((z1 - z0) / size) + 1)).fill(-1), keys = [], of = new Uint32Array(n), len = [], box = [], seen = new Int32Array(p.length / 3).fill(-1);
    for (let t = 0; t < n; t++) {
      const v = ix[t * step] * 3, key = keyOf ? keyOf[t] : Math.floor((p[v + 2] - z0) / size) * nx + Math.floor((p[v] - x0) / size); let c = ids[key]; if (c < 0) { ids[key] = c = len.length; keys.push(key); len.push(0); box.push([1e9, -1e9, 1e9, -1e9, 1e9, -1e9, 1e9, -1e9]); } of[t] = c; len[c]++;
      for (let k = 0, b = box[c]; k < step; k++) { const i = ix[t * step + k]; if (seen[i] === c) continue; seen[i] = c; const x = p[i * 3], z = p[i * 3 + 2], G = g(i), Y = h(i); if (x < b[0]) b[0] = x; if (x > b[1]) b[1] = x; if (z < b[2]) b[2] = z; if (z > b[3]) b[3] = z; if (G < b[4]) b[4] = G; if (G > b[5]) b[5] = G; if (Y < b[6]) b[6] = Y; if (Y > b[7]) b[7] = Y; }
    }
    const order = len.map((_, i) => i).sort((a, b) => keys[a] - keys[b]), at = [], start = [], F = face ? 9 : 1, sub = new Uint32Array(order.length * F + 1), many = new Uint32Array(order.length * F); let o = 0;
    if (face) for (let t = 0; t < n; t++) many[of[t] * 9 + face[t]] += step; else for (const c of order) many[c] = len[c] * step;
    order.forEach((c, i) => { start.push(o); for (let f = 0; f < F; f++) { sub[i * F + f] = o; at[c * F + f] = o; o += many[c * F + f]; } }); sub[order.length * F] = o;
    const out = new (p.length / 3 > 65535 ? Uint32Array : Uint16Array)(ix.length); for (let t = 0; t < n; t++) { const c = face ? of[t] * 9 + face[t] : of[t]; for (let k = 0; k < step; k++) out[at[c]++] = ix[t * step + k]; }
    geo.setIndex(new THREE.BufferAttribute(out, 1)); geo.boundingSphere = geo.boundingSphere || new THREE.Sphere(new V3(), 1e9);
    geo.cells = { n: order.length, box: new Float32Array(order.flatMap(c => box[c])), start, len: order.map(c => len[c] * step), pad, wide, near, far, past, within: null, beyond: null, sub: face && sub, front, inOrder, size: out.BYTES_PER_ELEMENT, counts: new Int32Array(order.length * (face ? 5 : 1)), offs: new Int32Array(order.length * (face ? 5 : 1)), spans: 0, at: -1 }; return geo;
  }
  const EIGHTH = Array.from({ length: 9 }, (_, i) => [Math.cos(i * Math.PI / 4), -Math.sin(i * Math.PI / 4)]), turned = [];       // directions as x, z
  /* which eighth of a turn a wall faces, 1 to 8, from the outward direction x east, y north */
  const eighth = (x, y) => (Math.floor(Math.atan2(y, x) / Math.PI * 4) + 8) % 8 + 1;
  function cull(geo, planes) {
    const c = geo.cells; if (c.at === stamp) return c.spans > 0; c.at = stamp; const b = c.box, vx = U.vex.value, near = c.near(), far = c.far(), past = c.past ? c.past() : -1, within = c.within ? c.within() : 1e9, beyond = c.beyond ? c.beyond() : -1, { x: X, y: Y, z: Z } = eye; let s = 0, end = -1, sum = 0;
    const back = c.front && north;                                   // rows run north to south, so solid things are drawn nearest first whichever way you look
    cell: for (let j = 0; j < c.n; j++) {
      const i = back ? c.n - 1 - j : j, q = i * 8;
      let x0 = b[q], x1 = b[q + 1], z0 = b[q + 2], z1 = b[q + 3], y0 = b[q + 4] * vx + b[q + 6], y1 = b[q + 5] * vx + b[q + 7]; const fx = Math.max(X - x0, x1 - X), fy = Math.max(Y - y0, y1 - Y), fz = Math.max(Z - z0, z1 - Z), most = Math.sqrt(fx * fx + fy * fy + fz * fz); if (most < near || most > within || most <= beyond) continue;
      const pad = c.pad + c.wide * most, dx = Math.max(0, x0 - X, X - x1), dy = Math.max(0, y0 - Y, Y - y1), dz = Math.max(0, z0 - Z, Z - z1); away = Math.sqrt(dx * dx + dy * dy + dz * dz); if (away > far || away <= past) continue;
      for (const { normal: m, constant: k } of planes) if (m.x * (m.x > 0 ? x1 : x0) + m.y * (m.y > 0 ? y1 : y0) + m.z * (m.z > 0 ? z1 : z0) + k < -pad) continue cell;
      if (c.sub) {                                                    // roofs and such, then the walls that can face the camera, filed by eighths of a turn
        const S = c.sub, k = i * 9, all = Y < y0 + 3; for (let f = 0; f < 9; f++) { const e = EIGHTH[f], nx = e[0], nz = e[1]; turned[f] = all || nx * (X - (nx > 0 ? x0 : x1)) + nz * (Z - (nz > 0 ? z0 : z1)) > 0; }
        for (let f = 0; f < 9; f++) { const a = S[k + f], e = S[k + f + 1]; if (e === a || f && !turned[f - 1] && !turned[f]) continue; if (a === end) c.counts[s - 1] += e - a; else { c.offs[s] = a * c.size; c.counts[s++] = e - a; } end = e; sum += e - a; }
        continue;
      }
      if ((back ? c.start[i] + c.len[i] : c.start[i]) === end) { c.counts[s - 1] += c.len[i]; if (back) c.offs[s - 1] = c.start[i] * c.size; } else { c.offs[s] = c.start[i] * c.size; c.counts[s++] = c.len[i]; } end = back ? c.start[i] : c.start[i] + c.len[i]; sum += c.len[i];
    }
    c.spans = s; geo.setDrawRange(0, sum); return s > 0;
  }
  /* the same triangles with other limits */
  function twin(geo, limits) { const o = new THREE.BufferGeometry(), c = geo.cells; for (const k in geo.attributes) o.setAttribute(k, geo.attributes[k]); o.setIndex(geo.index); o.boundingSphere = geo.boundingSphere; o.cells = { ...c, near: none, far: always, past: null, within: null, beyond: null, ...limits, counts: new Int32Array(c.counts.length), offs: new Int32Array(c.offs.length), at: -1 }; return o; }
  const whole = THREE.Frustum.prototype.intersectsObject; THREE.Frustum.prototype.intersectsObject = function (o) { return o.geometry.cells ? cull(o.geometry, this.planes) : whole.call(this, o); };
  const cells = m => { const f = m.onBeforeRender; m.frustumCulled = true; m.onBeforeRender = (...a) => { next = m.geometry.cells; f.apply(m, a); }; return m; };
  /* three.js asks for one run of triangles from the start of the buffer; hand over the visible runs instead (their lengths add up to the same number) */
  function hook(ctx) {
    const one = ctx.drawElements.bind(ctx), ext = ctx.getExtension('WEBGL_multi_draw');
    ctx.drawElements = (mode, count, type, off) => { const c = next; next = null; if (!c) one(mode, count, type, off); else if (ext && c.spans > 1) ext.multiDrawElementsWEBGL(mode, c.counts, 0, type, c.offs, 0, c.spans); else if (c.inOrder) one(mode, c.start[c.n - 1] + c.len[c.n - 1], type, 0); else for (let i = 0; i < c.spans; i++) one(mode, c.counts[i], type, c.offs[i]); };
  }

  /* ---- sky above, clay below ---- */
  const sky = add(new THREE.SphereGeometry(1, 32, 24), new THREE.ShaderMaterial({
    uniforms: U, side: THREE.BackSide, depthWrite: false, depthTest: false,
    vertexShader: 'varying vec3 dir;void main(){dir=position;gl_Position=projectionMatrix*viewMatrix*vec4(position*1000.+cameraPosition,1.);}',
    fragmentShader: `uniform vec3 fogc;uniform float under;varying vec3 dir;${SUN}
float h(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
void main(){vec3 d=normalize(dir);float u=max(d.y,0.),s=max(dot(d,normalize(SUN)),0.);
vec3 a=mix(fogc,vec3(.25,.52,.80),pow(u,.62));a+=vec3(1.,.86,.6)*(pow(s,600.)*1.2+pow(s,18.)*.22);a=mix(a,vec3(.84,.75,.57),smoothstep(.01,.16,-d.y));
vec3 b=mix(fogc,vec3(.40,.27,.18),smoothstep(0.,.8,d.y));b=mix(b,vec3(.055,.034,.026),smoothstep(0.,.8,-d.y));
gl_FragColor=vec4(mix(a,b,under)+(h(gl_FragCoord.xy)-.5)/200.,1.);}` }), -10);

  /* ---- terrain ---- */
  let surface, streets, edges;
  {
    const p = [], sl = [], ix = [], id = new Int32Array(T.w * T.h).fill(-1), e = [], has = (i, j) => i >= 0 && j >= 0 && i < T.w && j < T.h && H[j * T.w + i] !== NONE;
    for (let j = 0; j < T.h; j++) for (let i = 0; i < T.w; i++) if (has(i, j)) {
      const h = cell(i, j), g = (a, b) => has(a, b) ? cell(a, b) : h; id[j * T.w + i] = p.length / 3; p.push(T.x0 + i * 100, h, -(T.y1 - j * 100));
      sl.push((g(i + 1, j) - g(i - 1, j)) / 200, (g(i, j + 1) - g(i, j - 1)) / 200);
    }
    const quad = (i, j) => has(i, j) && has(i + 1, j) && has(i, j + 1) && has(i + 1, j + 1), pt = (i, j) => e.push(T.x0 + i * 100, cell(i, j) + .5, -(T.y1 - j * 100));
    const rows = [];                                               // cells one row deep: seen from below, sheets of ground overlap, and must be blended in the order they always were
    for (let j = 0; j < T.h - 1; j++) for (let i = 0; i < T.w - 1; i++) if (quad(i, j)) {
      const a = id[j * T.w + i], b = id[j * T.w + i + 1], c = id[(j + 1) * T.w + i], d = id[(j + 1) * T.w + i + 1]; ix.push(a, c, b, b, c, d); const key = j * 64 + (i >> 5); rows.push(key, key);
      if (!quad(i, j - 1)) { pt(i, j); pt(i + 1, j); } if (!quad(i, j + 1)) { pt(i, j + 1); pt(i + 1, j + 1); }
      if (!quad(i - 1, j)) { pt(i, j); pt(i, j + 1); } if (!quad(i + 1, j)) { pt(i + 1, j); pt(i + 1, j + 1); }
    }
    surface = cover(cut(buffer([['position', p, 3], ['slope', sl, 2]], ix), 0, { g: i => p[i * 3 + 1], key: rows, inOrder: true }), new THREE.ShaderMaterial({
      uniforms: U, transparent: true, depthWrite: false, side: THREE.DoubleSide, extensions: { derivatives: true },
      vertexShader: 'uniform float vex;attribute vec2 slope;varying vec3 wp,n;void main(){n=vec3(-slope.x*vex,1.,-slope.y*vex);wp=vec3(position.x,position.y*vex,position.z);gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);}',
      fragmentShader: `uniform float under,streets,show;uniform sampler2D landA,landB;uniform vec4 landAr,landBr;varying vec3 wp,n;${FOG}${SUN}
float grid(vec2 p,float w){vec2 f=fwidth(p)+1e-5,g=abs(fract(p-.5)-.5)/f;return (1.-smoothstep(w,w+1.,min(g.x,g.y)))*(1.-smoothstep(.1,.35,max(f.x,f.y)));}
void main(){float d=distance(wp,cameraPosition);vec3 N=normalize(n);bool above=dot(N,cameraPosition-wp)>0.;
float g=max(grid(wp.xz/100.,.1)*.3,grid(wp.xz/500.,.5)*.6)*streets,l=dot(N,normalize(SUN));
vec3 c;float a;
if(above||under<.5){c=mix(vec3(.55,.46,.33),vec3(1.,.90,.66),clamp(l*1.15,0.,1.));c=mix(c,vec3(.98,.95,.84),smoothstep(60.,150.,wp.y*.25)*.4);vec2 q=(wp.xz-landBr.xy)/landBr.zw;vec3 land=(q.x>0.&&q.y>0.&&q.x<1.&&q.y<1.)?texture2D(landB,q).rgb:texture2D(landA,(wp.xz-landAr.xy)/landAr.zw).rgb;float lit=.62+.45*clamp(l*1.15,0.,1.);
 c=mix(c,vec3(.64,.72,.40)*lit,land.r*.9);c=mix(c,vec3(.44,.56,.29)*lit,land.g*.95);c=mix(c,vec3(.30,.60,.76),land.b);
 c=mix(c,vec3(.42,.33,.2),g*(1.-land.b));a=mix(.30,.62,g);a=mix(a,.62,max(land.r*.5,max(land.g,land.b)));
 float s=pow(1.-abs(dot(N,normalize(cameraPosition-wp))),3.);a=mix(a,.75,s*.55);}
else{float lamp=exp(-d/420.);c=vec3(.36,.245,.165)*(.75+.5*l)+vec3(.30,.19,.11)*lamp;c=mix(c,vec3(.16,.095,.055),g);a=.86;}

#ifdef THIN
a*=1.-.85*show*(1.-under);
#endif
gl_FragColor=vec4(fogged(c,d),a*smoothstep(1.,25.,d));}` }), 1);
    const line = (col, dark, alpha, key) => new THREE.ShaderMaterial({
      uniforms: { ...U, col: { value: new THREE.Color(col) }, dark: { value: new THREE.Color(dark) }, alpha: { value: alpha } }, transparent: true, depthWrite: false, ...keep,
      vertexShader: 'uniform float vex;varying vec3 wp;void main(){wp=vec3(position.x,position.y*vex,position.z);gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);}',
      fragmentShader: `uniform vec3 col,dark;uniform float alpha,under;varying vec3 wp;${FOG}void main(){float d=distance(wp,cameraPosition);gl_FragColor=vec4(fogged(mix(col,dark,under),d),alpha*smoothstep(2.,60.,d)${key ? `*(1.-smoothstep(${key}.,${key * 2}.,d))` : ''});}` });
    edges = add(buffer([['position', e, 3]]), line('#5b4630', '#8a6444', .9), 3, THREE.LineSegments);
    const q = [], v = (x, y) => q.push(x, ground(x, y) + .6, -y);
    for (const s of D.streets) for (let i = 2; i < s.length; i += 2) { v(s[i - 2], s[i - 1]); v(s[i], s[i + 1]); }
    streets = cells(add(cut(buffer([['position', q, 3]]), 0, { g: i => q[i * 3 + 1], step: 2, pad: 20, far: faded, key: Uint32Array.from({ length: q.length / 6 }, (_, i) => i >> 5), inOrder: true }), line('#fffdf6', '#a07a58', .8, 9000), 3, THREE.LineSegments));       // the shader fades them out by 18 km
  }

  /* ---- the Thames ---- */
  let addRiver, addCanals;
  {
    const p = D.river[0].map((v, i) => i % 3 === 2 ? 0 : v), out = []; for (let i = 0; i < p.length; i += 3) out.push(p[i], D.river[0][i + 2] + 1.5, -p[i + 1]);
    const water = new THREE.ShaderMaterial({
      uniforms: U, transparent: true, depthWrite: false, side: THREE.DoubleSide,
      vertexShader: 'uniform float vex;varying vec3 wp;void main(){wp=vec3(position.x,position.y*vex,position.z);gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);}',
      fragmentShader: `uniform float time,under,show;varying vec3 wp;${FOG}${SUN}
void main(){vec3 v=cameraPosition-wp;float d=length(v);v/=d;vec2 p=wp.xz;float f=1.-smoothstep(300.,3500.,d);
vec2 w=vec2(sin(p.x*.11+p.y*.05+time*1.3)+sin(p.x*.031-p.y*.083-time*.8)+.6*sin(p.x*.27+p.y*.21+time*2.1),cos(p.y*.12-p.x*.04+time*1.1)+cos(p.y*.037+p.x*.071+time*.7)+.6*cos(p.y*.25-p.x*.23-time*1.9))*.05*f;
vec3 n=normalize(vec3(w.x,1.,w.y));vec3 c;float a;
if(v.y>0.){float fr=pow(1.-max(dot(n,v),0.),4.);c=mix(vec3(.09,.42,.62),vec3(.72,.87,.95),fr*.85);c+=vec3(1.,.93,.75)*pow(max(dot(reflect(-v,n),normalize(SUN)),0.),90.)*.8;a=mix(.74,.95,fr);}
else{c=vec3(.10,.36,.50)+(w.x+w.y)*.7;a=.88;}

#ifdef THIN
a*=1.-.85*show*(1.-under);
#endif
gl_FragColor=vec4(fogged(c,d),a*smoothstep(2.,30.,d));}` });
    addRiver = (o, ix) => cover(buffer([['position', o, 3]], ix), water, 2); addRiver(out, D.river[1]);
  }

  /* ---- canals and small rivers: ribbons [half width, x, y, x, y ...] laid on the ground ---- */
  {
    const blue = new THREE.ShaderMaterial({
      uniforms: U, transparent: true, depthWrite: false, ...keep, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2,
      vertexShader: 'uniform float vex;varying vec3 wp;void main(){wp=vec3(position.x,position.y*vex,position.z);gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);}',
      fragmentShader: `uniform float under;varying vec3 wp;${FOG}void main(){float d=distance(wp,cameraPosition);gl_FragColor=vec4(fogged(mix(vec3(.30,.60,.76),vec3(.10,.17,.22),under),d),.9*smoothstep(2.,40.,d)*(1.-smoothstep(9000.,16000.,d)));}` });
    addCanals = list => {
      const p = [], ix = [];
      for (const [w, ...c] of list) {
        const q = []; for (let i = 0; i + 3 < c.length; i += 2) { const L = Math.hypot(c[i + 2] - c[i], c[i + 3] - c[i + 1]), n = Math.max(1, Math.ceil(L / 25)); for (let k = i ? 1 : 0; k <= n; k++) q.push([mix(c[i], c[i + 2], k / n), mix(c[i + 1], c[i + 3], k / n)]); }
        q.forEach(([x, y], i) => { const a = q[Math.max(0, i - 1)], b = q[Math.min(q.length - 1, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1, u = (b[1] - a[1]) / l * w, v = -(b[0] - a[0]) / l * w, k = p.length / 3, h = Math.max(ground(x + u, y + v), ground(x, y), ground(x - u, y - v)) + .35; p.push(x + u, h, -y - v, x - u, h, -y + v); if (i) ix.push(k - 2, k - 1, k, k, k - 1, k + 1); });
      }
      if (ix.length) above.push(cells(add(cut(buffer([['position', p, 3]], ix), 1500, { g: i => p[i * 3 + 1], far: () => 16000 }), blue, 2.5)));
    };
  }

  /* ---- tunnels ---- */
  const chains = [];                                              // centre lines kept for aiming
  {
    const stations = {}; for (const s of D.stations) for (const [l, x, y, z] of s[3]) (stations[l] = stations[l] || []).push([x, y, z]);
    const SIDES = 16, tiles = new Map();
    for (const c of D.chains) {
      const w0 = D.ways[Math.abs(c[0]) - 1], cls = w0[0], ls = w0[1], P = [];
      for (const k of c) {
        const f = D.ways[Math.abs(k) - 1][2], n = f.length / 3;
        for (let i = 0; i < n; i++) { const j = (k > 0 ? i : n - 1 - i) * 3, q = P[P.length - 1]; if (!q || Math.hypot(f[j] - q[0], f[j + 1] - q[1]) > 1) P.push([f[j], f[j + 1], f[j + 2] + RAIL]); }
      }
      if (P.length < 2) continue;
      // smooth curve through the mapped points; short steps only where it bends or nears a platform
      const tan = P.map((p, i) => { const a = P[Math.max(0, i - 1)], b = P[Math.min(P.length - 1, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; return [(b[0] - a[0]) / l, (b[1] - a[1]) / l]; }), Q = [];
      const max = cls === 'U' ? 30 : 70;
      for (let i = 0; i < P.length - 1; i++) {
        const a = P[i], b = P[i + 1], A = tan[i], B = tan[i + 1], L = Math.hypot(b[0] - a[0], b[1] - a[1]), bend = Math.acos(clamp(A[0] * B[0] + A[1] * B[1], -1, 1)), n = Math.max(1, Math.ceil(L / max), Math.min(Math.ceil(L / 4), Math.ceil(bend / .07)));
        for (let k = 0; k < n; k++) { const t = k / n, t2 = t * t, t3 = t2 * t, h1 = 2 * t3 - 3 * t2 + 1, h2 = t3 - 2 * t2 + t, h4 = t3 - t2; Q.push([h1 * a[0] + h2 * L * A[0] + (1 - h1) * b[0] + h4 * L * B[0], h1 * a[1] + h2 * L * A[1] + (1 - h1) * b[1] + h4 * L * B[1], mix(a[2], b[2], t)]); }
      }
      Q.push(P[P.length - 1]);
      const near = ls.flatMap(l => stations[l] || []), r = ls.some(l => D.lines[l][0] === 'Elizabeth') ? 3.1 : ls.some(l => SUB.includes(D.lines[l][0])) ? 2.5 : 1.9, C = new Float32Array(Q.length * 4), box = [1e9, -1e9, 1e9, -1e9]; let along = 0;
      const ring = Q.map((p, i) => {
        const a = Q[Math.max(0, i - 1)], b = Q[Math.min(Q.length - 1, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; if (i) along += Math.hypot(p[0] - Q[i - 1][0], p[1] - Q[i - 1][1]);
        const st = cls === 'U' && near.some(q => Math.abs(q[0] - p[0]) < 75 && Math.hypot(q[0] - p[0], q[1] - p[1]) < 75 && Math.abs(q[2] + RAIL - p[2]) < 6) ? 1 : 0;
        C.set([p[0], p[2], -p[1], st], i * 4); box[0] = Math.min(box[0], p[0]); box[1] = Math.max(box[1], p[0]); box[2] = Math.min(box[2], -p[1]); box[3] = Math.max(box[3], -p[1]);
        return [p[0], p[2], -p[1], (b[0] - a[0]) / l, -(b[1] - a[1]) / l, along, st];
      });
      chains.push({ ls, r, p: C, x: (box[0] + box[1]) / 2, z: (box[2] + box[3]) / 2, R: Math.hypot(box[1] - box[0], box[3] - box[2]) / 2 });
      for (let s = 0; s < ring.length - 1; s += 60) {                // pieces go into big tiles; cut() finds the visible parts of each
        const part = ring.slice(s, s + 61), m = part[part.length >> 1], key = Math.floor(m[0] / 40000) + ',' + Math.floor(m[2] / 40000);
        if (!tiles.has(key)) tiles.set(key, { pos: [], dir: [], tube: [], ids: [], kind: [], parts: [], b: [1e9, -1e9, 1e9, -1e9] });
        const t = tiles.get(key); t.parts.push([t.pos.length / 3, part]);
        part.forEach(q => {
          for (let k = 0; k <= SIDES; k++) { t.pos.push(q[0], q[1], q[2]); t.dir.push(q[3], q[4]); t.tube.push(k / SIDES, q[5]); t.ids.push(ls[0], ls[1 % ls.length], ls[2 % ls.length]); t.kind.push(cls === 'U' ? 1 : 0, r, q[6]); }
          t.b = [Math.min(t.b[0], q[0]), Math.max(t.b[1], q[0]), Math.min(t.b[2], q[2]), Math.max(t.b[3], q[2])];
        });
      }
    }
    /* PASS 0: the tunnels themselves, marked in the stencil so the ground and water can thin out over them. PASS 1: their colours once more over
       buildings, fainter, and only when looking down so the streets stay readable; just the upper half of each tunnel, in fewer pieces. */
    const paint = (pass, extra) => new THREE.ShaderMaterial({
      ...extra, defines: { PASS: pass }, uniforms: U, side: THREE.DoubleSide, extensions: { derivatives: true },
      vertexShader: `uniform float vex,hovA,selA,under;uniform vec3 hov,sel,pal[${D.lines.length}];attribute vec2 dir,tube;attribute vec3 ids,kind;
varying vec3 a0,a1,a2,wp,nn;varying float an,al,ug,st,glow,dim;
float one(float a,vec3 v){return step(min(abs(a-v.x),min(abs(a-v.y),abs(a-v.z))),.5);}
float among(vec3 v){return max(one(ids.x,v),max(one(ids.y,v),one(ids.z,v)));}
void main(){a0=pal[int(ids.x+.5)];a1=pal[int(ids.y+.5)];a2=pal[int(ids.z+.5)];an=tube.x;al=tube.y;ug=kind.x;st=kind.z;
glow=among(hov)*hovA;dim=(1.-among(sel))*selA;
vec3 c=vec3(position.x,position.y*vex,position.z);float d=distance(c,cameraPosition),t=tube.x*6.2831853;
float r=max(kind.y+kind.z*1.3,d*mix(.0032,.0021,under)*(1.+glow*.45)*(1.-dim*.45));
nn=vec3(-dir.y,0.,dir.x)*cos(t)+vec3(0.,sin(t),0.);vec3 o=nn*r;if(kind.x<.5)o.y=o.y*.2-kind.y*.7;
wp=c+o;gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);}`,
      fragmentShader: `uniform float under,show;varying vec3 a0,a1,a2,wp,nn;varying float an,al,ug,st,glow,dim;${FOG}${SUN}
float line(float x,float w){float f=fwidth(x)+1e-5;return (1.-smoothstep(w,w+f,abs(x)))*clamp(w*2./f,0.,1.);}
void main(){vec3 V=cameraPosition-wp;float d=length(V);V/=d;vec3 N=normalize(nn);bool inside=dot(N,V)<0.;
float k=fract(an*2.)*3.;vec3 c=k<1.?a0:k<2.?a1:a2;float lum=dot(c,vec3(.3,.59,.11)),black=step(lum,.12);
c=mix(c,mix(vec3(.10,.105,.12),vec3(.33,.325,.34),under),black);
c=mix(c,mix(vec3(.70,.68,.63),vec3(.24,.19,.16),under),dim*.88);
#if PASS>0
if(inside)discard;float face=max(dot(N,V),0.),a=show*(1.-under)*(1.-dim*.75);
a*=.62*smoothstep(.05,.40,V.y);
c*=mix(.50,1.,smoothstep(.12,.50,face))*(.90+.16*max(N.y,0.));c=mix(c,mix(c,vec3(1.),.35),glow*.6);
gl_FragColor=vec4(fogged(c,d*.75),a);
#else
float flange=line(fract(al/3.)-.5,.045),seam=line(fract(al/.6)-.5,.03),bolt=0.;
vec3 o;
if(inside&&ug>.5){
 float fl=abs(an-.75);vec3 w=vec3(.36,.375,.40)*(1.-.4*seam)*(1.+.35*flange);
 if(st>.5){w=vec3(.90,.87,.79);float b=abs(abs(an-.25)-.2);if(b<.018)w=c;w*=1.-.10*line(fract(al/1.2)-.5,.01)-.08*line(fract(an*32.)-.5,.03);}
 else{float cable=line(fl-.165,.0035)+line(fl-.18,.0025);w=mix(w,c*1.1,clamp(cable,0.,1.));}
 if(fl<.11){w=vec3(.15,.135,.125)*(1.-.35*step(.5,fract(al/.75)));w+=vec3(.55)*(line(fl-.058,.004)+.7*line(an-.75,.003));}
 float la=(fract(al/24.)-.5)*24.,lamp=exp(-la*la*.03);vec3 light=mix(vec3(.24,.23,.23),vec3(1.05,.96,.80),max(lamp*(.45+.55*max(N.y,0.)),st*.85));
 o=w*(light+.38*exp(-d/40.));if(st<.5&&abs(la)<.9&&abs(an-.36)<.012)o=vec3(1.6,1.45,1.1);
}else{
 vec3 L=normalize(mix(SUN,vec3(V.x*.6,.75,V.z*.6),under));float df=max(dot(N,L),0.),rim=pow(1.-max(dot(N,V),0.),3.);
 float detail=1.-smoothstep(150.,600.,d);
 o=c*mix(.68+.5*df,.50+.62*df,under);o+=vec3(1.)*pow(max(dot(N,normalize(L+V)),0.),36.)*mix(.22,.30,under);
 o+=mix(c,vec3(1.),.35)*rim*mix(.10,.30,under);
 o*=1.-.22*seam*detail;o*=1.+.28*flange*detail;
 if(ug<.5){float tk=1.-smoothstep(80.,260.,d);o=mix(o,o*.62,step(.5,fract(al/2.))*tk*step(0.,N.y));}
}
if(!inside||ug<.5)o=mix(o,mix(c,vec3(1.),.28+.3*black)*1.12,glow*.55);
gl_FragColor=vec4(fogged(o,d*(1.-glow*.35)),1.);
#endif
}` });
    /* a tunnel's triangles, without the rings that a straight piece can stand in for to within `tol` metres. Every version breaks at the same places, 12 rings apart, and files each run under the same 700 m square */
    const straight = (part, from, to, tol) => {
      const out = [from]; let a = from; for (let j = from + 2; j <= to; j++) {
        const p = part[a], q = part[j], L = q[5] - p[5] || 1; let ok = part[j - 1][6] === p[6] && q[6] === p[6];
        for (let i = a + 1; ok && i < j; i++) { const m = part[i], t = (m[5] - p[5]) / L; ok = Math.hypot(m[0] - mix(p[0], q[0], t), m[2] - mix(p[2], q[2], t), (m[1] - mix(p[1], q[1], t)) * 4) < tol; }
        if (!ok) out.push(a = j - 1);
      }
      out.push(to); return out;
    };
    const tube = (t, tol, skip, end) => {
      const ix = [], key = [], n = SIDES + 1, nx = Math.floor((t.b[1] - t.b[0]) / 700) + 1;
      for (const [base, part] of t.parts) for (let s = 0; s < part.length - 1; s += 12) {
        const cell = Math.floor((part[s][2] - t.b[2]) / 700) * nx + Math.floor((part[s][0] - t.b[0]) / 700), rings = straight(part, s, Math.min(s + 12, part.length - 1), tol);
        for (let i = 1; i < rings.length; i++) for (let k = 0; k < end; k += skip) { const a = base + rings[i - 1] * n + k, b = base + rings[i] * n + k; ix.push(a, b, a + skip, b, b + skip, a + skip); key.push(cell, cell); }
      }
      return [ix, key];
    };
    const mat = paint(0, marks), walls = paint(1, { transparent: true, depthWrite: false, depthFunc: THREE.GreaterDepth, stencilWrite: true, stencilRef: 1, stencilFuncMask: 1, stencilFunc: THREE.EqualStencilFunc });       // city.js marks the pixels that buildings cover with 1
    for (const t of tiles.values()) {
      const g = buffer([['position', t.pos, 3], ['dir', t.dir, 2], ['tube', t.tube, 2], ['ids', t.ids, 3], ['kind', t.kind, 3]]), hx = (t.b[1] - t.b[0]) / 2, hz = (t.b[3] - t.b[2]) / 2;
      g.boundingSphere = new THREE.Sphere(new V3(t.b[0] + hx, 450, t.b[2] + hz), Math.hypot(hx, hz, 900) + 150); const put = ([ix, key], material, order, limits, like) => {        // like: the close-up version, whose cells and boxes the far one shares so that exactly one of them is drawn
        const o = new THREE.BufferGeometry(); for (const k in g.attributes) o.setAttribute(k, g.attributes[k]); o.setIndex(ix); o.boundingSphere = g.boundingSphere; cut(o, 700, { g: i => t.pos[i * 3 + 1], pad: 8, wide: .0047, key, front: true, ...limits }); if (like) o.cells.box = like.cells.box; return cells(add(o, material, order));
      };
      const a = put(tube(t, .03, 1, SIDES), mat, 0, NEAR), b = put(tube(t, .03, 2, SIDES / 2), walls, 7.5, NEAR); put(tube(t, .1, 1, SIDES), mat, 0, MID, a.geometry); put(tube(t, .3, 1, SIDES), mat, 0, FAR, a.geometry); above.push(b, put(tube(t, .1, 2, SIDES / 2), walls, 7.5, MID, b.geometry), put(tube(t, .3, 2, SIDES / 2), walls, 7.5, FAR, b.geometry));
      for (const k in t) t[k] = null;                                  // plain arrays, no longer needed
    }
  }

  /* ---- stations: a ring at every platform, joined to the street ---- */
  const stations = D.stations.map(([name, x, y, pl]) => {
    const by = new Map(); for (const [l, px, py, z] of pl) by.set(l + '|' + Math.round(z), [l, z]);
    return { name, x, y, g: ground(x, y), pl, rows: [...by.values()].sort((a, b) => b[1] - a[1]), low: Math.min(...pl.map(p => p[3])), lines: new Set(pl.map(p => p[0])).size };
  });
  {
    const p = [], own = [], s = [];
    stations.forEach(o => {
      for (const [i, x, y, z] of o.pl) { p.push(x, z + RAIL, -y); own.push(i); s.push(x, z + RAIL, -y, o.x, z + RAIL, -o.y); }
      s.push(o.x, o.g, -o.y, o.x, o.low + RAIL, -o.y);
    });
    const spots = buffer([['position', p, 3], ['li', own, 1]]), dot = new THREE.ShaderMaterial({
      uniforms: U, transparent: true,
      vertexShader: 'uniform float vex,px,selA;uniform vec3 sel;attribute float li;varying float d,off;void main(){vec3 w=vec3(position.x,position.y*vex,position.z);d=distance(w,cameraPosition);off=step(.5,min(abs(li-sel.x),min(abs(li-sel.y),abs(li-sel.z))))*selA;gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);gl_Position.z-=.0007*gl_Position.w;gl_PointSize=px*smoothstep(70.,190.,d)*clamp(56000./d,4.,17.)*(1.-off*.5);}',
      fragmentShader: `varying float d,off;${FOG}void main(){float r=length(gl_PointCoord-.5)*2.;if(r>1.)discard;gl_FragColor=vec4(fogged(mix(vec3(1.),mix(vec3(.05),vec3(.45),off),smoothstep(.55,.66,r)),d*.6),1.-smoothstep(.9,1.,r));}` });
    /* a dot in front of a distant block also takes the block's mark away, or the line colours would be painted over it */
    const dot2 = dot.clone(); dot2.uniforms = U; Object.assign(dot2, { stencilWrite: true, stencilRef: 8, stencilFuncMask: 8, stencilFunc: THREE.EqualStencilFunc, stencilZPass: THREE.ReplaceStencilOp, stencilWriteMask: 1 }); Object.assign(dot, { stencilWrite: true, stencilRef: 8, stencilFuncMask: 8, stencilFunc: THREE.NotEqualStencilFunc });
    add(spots, dot2, 5, THREE.Points); add(spots, dot, 5, THREE.Points);
    add(buffer([['position', s, 3]]), new THREE.ShaderMaterial({
      uniforms: U, transparent: true, depthWrite: false, ...keep,
      vertexShader: 'uniform float vex;varying float d;void main(){vec3 w=vec3(position.x,position.y*vex,position.z);d=distance(w,cameraPosition);gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);}',
      fragmentShader: `uniform float under;varying float d;${FOG}void main(){gl_FragColor=vec4(fogged(mix(vec3(.08),vec3(.95,.85,.72),under),d),.65);}` }), 4, THREE.LineSegments);
  }

  /* ---- names of landmarks; the buildings themselves come from city.js ---- */
  const markList = [], heard = [];
  function addMark([name, x, y, h]) { const o = { name, x, y, h, g: ground(x, y), mark: true }; markList.push(o); for (const f of heard) f(o); }

  /* ---- drifting specks around the camera, for a sense of speed ---- */
  {
    const p = []; for (let i = 0; i < 1100; i++) p.push(Math.random(), Math.random(), Math.random());
    add(buffer([['position', p, 3]]), new THREE.ShaderMaterial({
      uniforms: U, transparent: true, depthWrite: false,
      vertexShader: 'uniform float px,time;varying float a;const float B=340.;void main(){vec3 s=position*B+vec3(time*1.5,sin(time*.3+position.x*20.)*2.,time);vec3 w=cameraPosition+mod(s-cameraPosition,B)-B*.5;float d=distance(w,cameraPosition);a=(1.-smoothstep(B*.3,B*.5,d))*smoothstep(3.,18.,d);gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);gl_PointSize=px*clamp(190./d,1.2,5.);}',
      fragmentShader: 'uniform float under;varying float a;void main(){float r=length(gl_PointCoord-.5)*2.;gl_FragColor=vec4(mix(vec3(1.),vec3(.86,.66,.46),under),a*(1.-smoothstep(.3,1.,r))*mix(.35,.6,under));}' }), 6, THREE.Points);
  }

  const DAY = new THREE.Color('#d3e6f0'), CLAY = new THREE.Color('#2b1c14');
  return {
    D, T, U, scene, ground, chains, stations, addRiver, addCanals, markList, addMark, cut, twin, cells, eighth, keep, hook, onMark: f => heard.push(f), RAIL, clamp, mix,
    show(k, on) { if (k === 'streets') { streets.visible = on; U.streets.value = on ? 1 : 0; } },
    update(under) {
      const two = under < .999 && U.show.value > 0; for (const o of covers) if (o.material.defines && o.material.defines.THIN) o.visible = two; else o.material.stencilRef = o.material.stencilFuncMask = two ? 2 : 4;       // underground both goes look the same, so one does
      const on = under < .98 && U.show.value > .01; for (const o of above) o.visible = on; U.fogc.value.copy(DAY).lerp(CLAY, under); U.fog.value = mix(15000, 5200, under); }
  };
})();
