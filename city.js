/* The city above ground: real buildings, bridges, parks, lakes and trees, streamed in as eight sections.
   Buildings are true to scale in every direction; only the ground under them follows the height stretch.
   Nothing pops into view: ordinary buildings beyond `edge` metres are drawn as plain blocks (one cheap pass), dissolving into the
   detailed ones as you approach, and each part of the city rises out of the ground when it finishes loading. */
const TubeCity = (() => {
  const { U, scene, ground, D, cut, twin, cells, eighth, keep } = TubeWorld, V2 = THREE.Vector2;
  const PALETTE = ['#b98d6b', '#e3d6bb', '#efe8da', '#9fc0d2', '#6d8ea6', '#c3bfb7', '#7d8289', '#9db3ab', '#a9b4bd', '#f7f5ef', '#b5674f', '#d8b04a', '#7fa9d0', '#8aa777', '#cfc3a9', '#9a7a62'].map(c => new THREE.Color(c));
  const S = { ...U, city: { value: 0 }, bg: { value: null }, bgs: { value: new V2() }, solid: { value: .8 }, tones: { value: PALETTE }, edge: { value: 4600 }, treeEdge: { value: 7000 }, grow: { value: 1 } }, tiles = [], opt = { on: true, far: true };
  const FOG = 'uniform vec3 fogc;uniform float fog;vec3 fogged(vec3 c,float d){return mix(c,fogc,1.-exp(-d*d/(fog*fog)));}const vec3 SUN=vec3(-.52,.62,.58);',
    MIX = 'uniform float edge;float step1(float d){return smoothstep(edge*.78,edge,d);}float speck(){return fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))*.998+.001;}';
  const VERT = `uniform float vex,grow;uniform vec3 tones[16];attribute vec2 gc;varying vec3 wp,rp,tone;varying float hh,glass,plain;
void main(){hh=position.y;tone=tones[int(gc.y+.5)];float k=floor(gc.y+.5);plain=(k>5.5&&k<9.5)||k==11.||k==13.||k==14.?1.:0.;glass=step(2.5,gc.y)*step(gc.y,4.5);wp=vec3(position.x,gc.x*vex+position.y*grow,position.z);rp=vec3(position.x-cameraPosition.x,wp.y-cameraPosition.y,position.z-cameraPosition.z);gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);}`;
  /* kind 0: seen from any distance (landmarks, towers), or a cell of ordinary buildings that is wholly near; 1: detailed, dissolving out at the edge;
     2: the distant blocks that take over; 3: the same where nothing dissolves any more. Leaving `discard` out wherever it can never act lets hidden pixels be skipped early. */
  const surface = (kind, plain, blend) => new THREE.ShaderMaterial({       // plain: always further off than windows can be seen, so skip working them out
    defines: { KIND: kind, ...(plain && { PLAIN: 1 }), ...(blend && { BLEND: 1 }) }, uniforms: S, side: THREE.DoubleSide, transparent: !!blend, depthWrite: !blend, stencilWrite: true, stencilRef: blend ? 1 : kind > 1 ? 15 : 7, stencilFunc: THREE.AlwaysStencilFunc, stencilZPass: THREE.ReplaceStencilOp, extensions: { derivatives: true }, vertexShader: VERT,
    fragmentShader: `uniform float city,solid;uniform sampler2D bg;uniform vec2 bgs;varying vec3 wp,rp,tone;varying float hh,glass,plain;${FOG}${MIX}
void main(){float d=length(rp);
#if KIND==1
if(speck()<step1(d))discard;
#elif KIND==2
if(speck()>=step1(d)||speck()>city)discard;
#endif
vec3 V=-rp/d,N=normalize(cross(dFdx(rp),dFdy(rp)));if(dot(N,V)<0.)N=-N;
float up=smoothstep(.5,.9,N.y),l=max(dot(N,normalize(SUN)),0.),near=1.-smoothstep(250.,900.,d);
vec3 c=tone;
#ifndef PLAIN
vec2 t=normalize(vec2(-N.z,N.x)+1e-5);float a=dot(wp.xz,t);
vec2 w=vec2(a/3.2,hh/3.5),f=fwidth(w)+1e-4;vec2 q=smoothstep(vec2(.24)-f,vec2(.24)+f,abs(fract(w)-.5));float win=(1.-q.x)*(1.-q.y)*near*step(abs(N.y),.45)*(1.-step(.5,plain))*step(1.,hh);
c=mix(c,mix(vec3(.24,.28,.33),vec3(.75,.88,.96),glass*.6+.25*max(N.y,0.)),win*mix(.42,.6,glass));
#endif
c=mix(c,mix(c,vec3(.80,.78,.74),.45),up);
float sky=.5+.5*N.y;c*=.50+.20*sky+.52*l;c*=mix(1.,smoothstep(-6.,14.,hh)*.35+.65,1.-up);
if(glass>.5)c+=vec3(.75,.88,.95)*pow(1.-max(dot(N,V),0.),3.)*.35*(1.-up)+vec3(1.,.93,.8)*pow(max(dot(reflect(-V,N),normalize(SUN)),0.),40.)*.5;

#if KIND>=2||defined(PLAIN)
gl_FragColor=vec4(fogged(c,d),1.);
#elif defined(BLEND)
gl_FragColor=vec4(fogged(c,d),city*mix(solid,1.,smoothstep(edge*.4,edge*.8,d))*smoothstep(4.,40.,d));
#else
gl_FragColor=vec4(mix(texture2D(bg,gl_FragCoord.xy*bgs).rgb,fogged(c,d),city*mix(solid,1.,smoothstep(edge*.4,edge*.8,d))*smoothstep(4.,40.,d)),1.);
#endif
}`
  });
  /* See-through buildings in one pass: what lies behind them (sky and tunnels) is copied first, and each building mixes itself with the copy.
     Only the nearest wall may show, and writing depth alone gives that. They come before the ground, which therefore stays hidden behind them. */
  const LOOK = { near: surface(0), edge: surface(1), solid: surface(0, true), fade: surface(1, true), block: surface(2, true), far: surface(3, true) };
  /* blended over everything instead, depth first and then colour: landmarks, whose piers stand in the water that must show through them, and all buildings while the city fades in or out */
  const depthOnly = kind => new THREE.ShaderMaterial({ defines: { KIND: kind }, uniforms: S, side: THREE.DoubleSide, colorWrite: false, stencilWrite: true, stencilRef: 1, stencilFunc: THREE.AlwaysStencilFunc, stencilZPass: THREE.ReplaceStencilOp, vertexShader: VERT, fragmentShader: `uniform float city;varying vec3 rp;${MIX}void main(){if(city<.02)discard;\n#if KIND==1\nif(speck()<step1(length(rp)))discard;\n#endif\ngl_FragColor=vec4(0.);}` });
  const FADE = { b: [depthOnly(0), surface(0, false, true)], s: [depthOnly(1), surface(1, false, true)] };
  const back = new THREE.DataTexture(null, 1, 1, THREE.RGBFormat); back.minFilter = back.magFilter = THREE.NearestFilter; S.bg.value = back;
  const snap = new THREE.Mesh(new THREE.BufferGeometry().setAttribute('position', new THREE.Float32BufferAttribute([], 3)), LOOK.near), O = new V2(), B2 = new V2(); snap.frustumCulled = false; snap.renderOrder = 5.5; scene.add(snap);
  snap.onBeforeRender = r => { r.getDrawingBufferSize(B2); if (back.image.width !== B2.x || back.image.height !== B2.y) { back.image = { data: null, width: B2.x, height: B2.y }; back.needsUpdate = true; S.bgs.value.set(1 / B2.x, 1 / B2.y); } r.copyFramebufferToTexture(O, back); };
  const leaf = new THREE.ShaderMaterial({
    uniforms: S,
    vertexShader: 'uniform float vex,px,city,treeEdge,grow;attribute float r;varying float d,k;void main(){k=fract(r*7.31);vec3 w=vec3(position.x,position.y*vex+r*.95*grow,position.z);d=distance(w,cameraPosition);gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);gl_PointSize=city<.3?0.:min(px*r*grow*(1.-smoothstep(treeEdge*.6,treeEdge,d))*projectionMatrix[1][1]*760./d,260.);}',
    fragmentShader: `varying float d,k;${FOG}void main(){vec2 p=gl_PointCoord*2.-1.;p.y=-p.y;float r=dot(p,p);if(r>1.03)discard;r=sqrt(r);float a=atan(p.y,p.x);r/=.90+.07*sin(a*5.+k*20.)+.04*sin(a*11.+k*50.);if(r>1.)discard;vec3 n=vec3(p,sqrt(max(0.,1.-r*r)));float l=.52+.50*max(dot(n,normalize(vec3(-.35,.75,.45))),0.);gl_FragColor=vec4(fogged(mix(vec3(.36,.50,.24),vec3(.56,.64,.31),k)*l*1.25,d),1.);}`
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
  function builder() { return { p: [], g: [], ix: [], wx: [], wf: [], b: [1e9, -1e9, 1e9, -1e9, 0] }; }
  /* a mesh that rises out of the ground over the second or so after it first appears */
  const rise = (m, life = { born: 0 }) => { m.onBeforeRender = (r, s, c, g, mat) => { const now = performance.now(); life.born = life.born || now; const k = Math.min(1, (now - life.born) / 1400), v = 1 - (1 - k) ** 3; mat.uniforms.grow.value = v; if (mat.at !== v) { mat.at = v; mat.uniformsNeedUpdate = true; } }; return m; };
  /* which cells each look is for: see-through ends at `clear`, the dissolve runs from `melt` to `edge` */
  const clear = () => S.city.value > .995 ? S.edge.value * .8 : 1e9, edge = () => S.edge.value, melt = () => S.edge.value * .78, gone = () => S.city.value > .995 ? S.edge.value : 1e9, REACH = { r: { far: () => 16000 }, t: {} };
  const PARTS = { b: [['solid', { past: clear }]], s: [['near', { far: edge, within: melt }], ['edge', { far: () => Math.min(clear(), edge()), beyond: melt }], ['fade', { past: clear, far: edge, beyond: melt }]], f: [['block', { near: melt, far: gone }], ['far', { past: gone }]] };
  function letGo() { this.array = null; }                              // once the graphics card has it; out here, so it does not keep a whole tile's arrays alive
  function flush(t, kind) {
    if (!t.p.length) return; const roofs = t.ix.length / 3, face = new Uint8Array(roofs + t.wf.length); face.set(t.wf, roofs); const ix = new Uint32Array(t.ix.length + t.wx.length); ix.set(t.ix); ix.set(t.wx, t.ix.length); const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(t.p, 3)); geo.setAttribute('gc', new THREE.Float32BufferAttribute(t.g, 2)); geo.setIndex(new THREE.BufferAttribute(ix, 1));
    const [x0, x1, z0, z1, top] = t.b, cx = (x0 + x1) / 2, cz = (z0 + z1) / 2, R = Math.hypot(x1 - x0, z1 - z0) / 2; geo.boundingSphere = new THREE.Sphere(new THREE.Vector3(cx, 300, cz), Math.hypot(R, 700 + top));
    /* the shaders leave out detailed buildings beyond `edge` and blocks nearer than where the dissolve begins, so those cells can go unseen */
    cut(geo, kind === 's' ? 200 : kind === 'f' ? 500 : 400, { face, front: true, g: i => t.g[i * 2], h: i => t.p[i * 3 + 1] });
    const life = { born: 0 }, m = PARTS[kind].map(([look, limits], i) => { const o = cells(rise(new THREE.Mesh(twin(geo, limits), LOOK[look]), life)); o.renderOrder = 6 + i * .01; scene.add(o); return o; }), slow = (FADE[kind] || []).map((look, i) => { const o = cells(rise(new THREE.Mesh(twin(geo, kind === 's' ? { far: edge } : { far: clear }), look), life)); o.renderOrder = i ? 7 : 5.8; o.visible = false; scene.add(o); return o; });
    for (const a of [geo.attributes.position, geo.attributes.gc, geo.index]) a.onUpload(letGo);
    tiles.push({ m, slow, cx, cz, R, kind });
  }
  /* stand-in for a distant building: a box of the same area on the rectangle that fits its outline best */
  function block(q, gz, h, col, t) {
    let area = 0, best = 1e18, B = null; const k = q.length; for (let i = 0; i < k; i++) { const a = q[i], b = q[(i + 1) % k]; area += a.x * b.y - b.x * a.y; } area = Math.abs(area) / 2; if (area < 90) return;
    const sides = q.map((a, i) => { const b = q[(i + 1) % k]; return [b.x - a.x, b.y - a.y, Math.hypot(b.x - a.x, b.y - a.y)]; }).sort((a, b) => b[2] - a[2]).slice(0, 5);
    for (const [dx, dy, l] of sides) { if (l < .1) continue; const u = dx / l, v = dy / l; let a0 = 1e9, a1 = -1e9, b0 = 1e9, b1 = -1e9; for (const p of q) { const a = p.x * u + p.y * v, b = p.y * u - p.x * v; a0 = Math.min(a0, a); a1 = Math.max(a1, a); b0 = Math.min(b0, b); b1 = Math.max(b1, b); } const s = (a1 - a0) * (b1 - b0); if (s < best) { best = s; B = [u, v, a0, a1, b0, b1]; } }
    if (!B) return; const [u, v, a0, a1, b0, b1] = B, f = Math.sqrt(Math.min(1, area / best)) / 2, ca = (a0 + a1) / 2, cb = (b0 + b1) / 2, la = (a1 - a0) * f, lb = (b1 - b0) * f, base = t.p.length / 3;
    for (const [s, r] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { const a = ca + s * la, b = cb + r * lb, x = a * u - b * v, y = a * v + b * u; t.b[0] = Math.min(t.b[0], x); t.b[1] = Math.max(t.b[1], x); t.b[2] = Math.min(t.b[2], -y); t.b[3] = Math.max(t.b[3], -y); for (const z of [0, h]) { t.p.push(x, z, -y); t.g.push(gz, col); } }
    t.b[4] = Math.max(t.b[4], h); for (const [i, x, y] of [[0, v, -u], [1, u, v], [2, -v, u], [3, -u, -v]]) { const a = base + i * 2, b = base + (i + 1) % 4 * 2, f = eighth(x, y); t.wx.push(a, b, a + 1, b, b + 1, a + 1); t.wf.push(f, f); } t.ix.push(base + 1, base + 3, base + 5, base + 1, base + 5, base + 7);
  }
  /* ---- main-line railway tracks: a strip along every mapped line, resting on the ground or, beside the big stations, on a viaduct ----
     Same widths, colours and see-through as the tracks inside the station models, so one runs on into the other. */
  const TRACK = `uniform float vex,px;attribute vec4 at;attribute vec3 lv;varying vec3 rp;varying float s,u,side,thin;
void main(){vec3 w=vec3(position.x,lv.x*vex+lv.y,position.z);float d=distance(w,cameraPosition),half0=abs(at.z),m=max(half0,.75*d/(px*projectionMatrix[1][1]*380.));thin=half0<1.4?min(1.,1.35/m):1.;if(half0>1.4)m=half0;w.xz+=at.xy*sign(at.z)*m;s=at.z;side=lv.z;u=at.w;rp=w-cameraPosition;gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);}`;
  const track = new THREE.ShaderMaterial({
    uniforms: S, side: THREE.DoubleSide, transparent: true, ...keep, extensions: { derivatives: true }, vertexShader: TRACK,
    fragmentShader: `uniform float city,solid,edge;uniform sampler2D bg;uniform vec2 bgs;uniform vec3 tones[16];varying vec3 rp;varying float s,u,side,thin;${FOG}
void main(){float d=length(rp);vec3 V=-rp/d,N=normalize(cross(dFdx(rp),dFdy(rp)));if(dot(N,V)<0.)N=-N;vec3 c=mix(tones[6],tones[15],step(1.36,abs(s))),pale=vec3(.80,.78,.74);
if(side<.5){float f=fwidth(s)+1e-4,g=fwidth(u/.65)+1e-4,tie=(1.-smoothstep(.2,.2+g,abs(fract(u/.65)-.5)))*(1.-smoothstep(1.2,1.2+f,abs(s)))*(1.-smoothstep(.3,.8,g));c=mix(c,c*.8,tie);
float r=(1.-smoothstep(.13-f*.5,.13+f*.5,abs(abs(s)-.75)))*min(1.,.26/f);c=mix(c,tones[8]*1.08,r);c=mix(c,pale,.45)*1.02;}
else{c=tones[15];c*=.60+.52*max(dot(N,normalize(SUN)),0.);                                 // brick, with a blind arch every 11 m wherever the wall is tall enough
float t=side-1.,tall=fwidth(rp.y)/(fwidth(t)+1e-6),b=u/11.,w=fwidth(b)+1e-4,x=abs(fract(b)-.5)*2.,top=(2.2+4.2*(1.-sqrt(max(0.,1.-x*x/.56))))/max(tall,1.);
c=mix(c,c*.62,(1.-smoothstep(.75-w,.75+w,x))*smoothstep(top,top+.03,t)*smoothstep(7.,11.,tall)*(1.-smoothstep(.25,.7,w)));}
float a=city*mix(solid,1.,smoothstep(edge*.4,edge*.8,d))*thin*(1.-smoothstep(9000.,16000.,d));
#ifdef OVER
gl_FragColor=vec4(mix(texture2D(bg,gl_FragCoord.xy*bgs).rgb,fogged(c,d),a),1.);
#else
gl_FragColor=vec4(fogged(c,d),a);
#endif
}`
  });
  const bed = track.clone(); bed.uniforms = S; Object.assign(bed, { polygonOffset: true, polygonOffsetFactor: 1, polygonOffsetUnits: 6 });       // shoulders give way to the tracks lying on them
  /* the same in front of a building, which is painted already: mixed with what lies behind both */
  const over = (m, far) => { const o = m.clone(); o.uniforms = S; o.defines = { OVER: 1 }; o.stencilFunc = THREE.EqualStencilFunc; o.stencilFuncMask = 12; if (far) Object.assign(o, { stencilRef: 12, stencilZPass: THREE.ReplaceStencilOp, stencilWriteMask: 1 }); return o; }, looks = { r: [over(track, true), over(track), track], e: [over(bed, true), over(bed), bed] };       // in front of a distant block they take its mark away, as station dots do
  async function rails() {
    const R = window.RAILS, v = new Int32Array(bytes(R.b).buffer), parts = new Map(); let o = 0, t0 = performance.now();
    const part = (kind, x, y) => { const w = kind === 'r' ? 12000 : 4000, k = kind + Math.floor(x / w) + ',' + Math.floor(y / w); let t = parts.get(k); if (!t) parts.set(k, t = { kind, p: [], a: [], l: [], ix: [], b: [1e9, -1e9, 1e9, -1e9] }); return t; };
    const put = (t, q, half, z, h, side) => { t.p.push(q.x, 0, -q.y); t.a.push(q.nx, -q.ny, half, q.u); t.l.push(z, h, side); const b = t.b; b[0] = Math.min(b[0], q.x); b[1] = Math.max(b[1], q.x); b[2] = Math.min(b[2], -q.y); b[3] = Math.max(b[3], -q.y); return t.p.length / 3 - 1; };
    const low = .4, quad = (t, a, b, c, d) => t.ix.push(a, b, c, b, d, c);
    for (let i = 0; i < R.count + (R.tube || 0); i++) {
      const n = v[o++], q = []; for (let k = 0; k < n; k++, o += 5) q.push({ x: v[o] / 10, y: v[o + 1] / 10, z: v[o + 2] / 10, h: v[o + 3] / 10, g: v[o + 4] / 10, u: k && q[k - 1].u + Math.hypot(v[o] / 10 - q[k - 1].x, v[o + 1] / 10 - q[k - 1].y) });
      q.forEach((p, k) => { const a = q[Math.max(0, k - 1)], b = q[Math.min(n - 1, k + 1)], l = Math.hypot(b.x - a.x, b.y - a.y) || 1; p.nx = -(b.y - a.y) / l; p.ny = (b.x - a.x) / l; });
      if (i >= R.count) {                                               // under the Tube lines: only the brickwork, and its top
        for (let k = 1; k < n; k++) { const a = q[k - 1], b = q[k], e = part('e', a.x, a.y); quad(e, put(e, a, -2.7, a.z, a.h, 0), put(e, a, 2.7, a.z, a.h, 0), put(e, b, -2.7, b.z, b.h, 0), put(e, b, 2.7, b.z, b.h, 0)); for (const s of [-2.7, 2.7]) quad(e, put(e, a, s, a.z, a.h, 1), put(e, a, s, a.g, 0, 2), put(e, b, s, b.z, b.h, 1), put(e, b, s, b.g, 0, 2)); }
        if ((i & 31) === 0 && performance.now() - t0 > 9) { await pause(); t0 = performance.now(); }
        continue;
      }
      for (let k = 1; k < n; k++) {
        const a = q[k - 1], b = q[k], t = part('r', a.x, a.y), e = part('e', a.x, a.y); quad(t, put(t, a, -1.35, a.z, a.h, 0), put(t, a, 1.35, a.z, a.h, 0), put(t, b, -1.35, b.z, b.h, 0), put(t, b, 1.35, b.z, b.h, 0));
        const foot = p => (p.z - p.g) * 4 + p.h > low ? [p.g, 0] : [p.z, p.h - low], high = Math.max((a.z - a.g) * 4 + a.h, (b.z - b.g) * 4 + b.h) > 1.6;
        const wide = high ? 3.4 : 2.05;
        for (const s of [-1, 1]) { quad(e, put(e, a, s * 1.36, a.z, a.h - .02, 0), put(e, a, s * wide, a.z, a.h - low, 0), put(e, b, s * 1.36, b.z, b.h - .02, 0), put(e, b, s * wide, b.z, b.h - low, 0)); if (high) quad(e, put(e, a, s * wide, a.z, a.h - low, 1), put(e, a, s * wide, ...foot(a), 2), put(e, b, s * wide, b.z, b.h - low, 1), put(e, b, s * wide, ...foot(b), 2)); }
      }
      if ((i & 31) === 0 && performance.now() - t0 > 9) { await pause(); t0 = performance.now(); }
    }
    for (const t of parts.values()) {
      const geo = new THREE.BufferGeometry(), [x0, x1, z0, z1] = t.b, cx = (x0 + x1) / 2, cz = (z0 + z1) / 2, r = Math.hypot(x1 - x0, z1 - z0) / 2; geo.setAttribute('position', new THREE.Float32BufferAttribute(t.p, 3)); geo.setAttribute('at', new THREE.Float32BufferAttribute(t.a, 4)); geo.setAttribute('lv', new THREE.Float32BufferAttribute(t.l, 3)); geo.setIndex(t.ix);
      geo.boundingSphere = new THREE.Sphere(new THREE.Vector3(cx, 300, cz), Math.hypot(r, 900)); cut(geo, 500, { g: i => t.l[i * 3], h: i => t.l[i * 3 + 1], pad: 6, wide: .003, ...REACH.r }); const m = looks[t.kind].map(look => { const o = cells(new THREE.Mesh(geo, look)); o.renderOrder = 5; scene.add(o); return o; }); tiles.push({ m, cx, cz, R: r, kind: t.kind }); if (performance.now() - t0 > 9) { await pause(); t0 = performance.now(); }
    }
    delete window.RAILS;
  }
  const fetchPart = name => new Promise(r => { const s = document.createElement('script'); s.src = `surface/${name}.js`; s.onload = s.onerror = r; document.head.append(s); });
  const pause = () => new Promise(r => setTimeout(r, 0));

  async function section(n) {
    const C = window.CITY[n]; paint(C.areas, n);
    const buf = bytes(C.solids), dv = new DataView(buf.buffer), size = n <= 4 ? 2500 : 3000, groups = new Map(); let o = 0, t0 = performance.now();
    for (let s = 0; s < C.count; s++) {
      const ox = dv.getInt32(o, true) / 10, oy = dv.getInt32(o + 4, true) / 10, gz = dv.getInt16(o + 8, true) / 10, lo = dv.getInt16(o + 10, true) / 10, h = dv.getInt16(o + 12, true) / 10, rh = dv.getUint16(o + 14, true) / 10, kind = buf[o + 16], col = buf[o + 17], nr = buf[o + 18]; o += 19;
      const rings = []; for (let r = 0; r < nr; r++) { const k = dv.getUint16(o, true); o += 2; const q = []; for (let i = 0; i < k; i++) { q.push(new V2(ox + dv.getInt16(o, true) / 5, oy + dv.getInt16(o + 2, true) / 5)); o += 4; } rings.push(q); }
      const roof = kind & 15, tall = kind & 32 || h > 32, key = tall ? 'b' : 's' + Math.floor(ox / size) + ',' + Math.floor(oy / size); let t = groups.get(key); if (!t) groups.set(key, t = builder());
      if (key[0] === 's') { const fk = 'f' + Math.floor(ox / 8000) + ',' + Math.floor(oy / 8000); let f = groups.get(fk); if (!f) groups.set(fk, f = builder()); block(rings[0], gz, h, col, f); }
      const V = (x, y, hh, g) => { t.p.push(x, hh, -y); t.g.push(g, col); t.b[0] = Math.min(t.b[0], x); t.b[1] = Math.max(t.b[1], x); t.b[2] = Math.min(t.b[2], -y); t.b[3] = Math.max(t.b[3], -y); return t.p.length / 3 - 1; };
      if (roof === 4) { /* a bar between two points: cables, arches, masts */
        const [a, b] = rings[0], A = new THREE.Vector3(a.x, lo, -a.y), B = new THREE.Vector3(b.x, h, -b.y), dir = B.clone().sub(A).normalize(), side = Math.abs(dir.y) > .99 ? new THREE.Vector3(1, 0, 0) : new THREE.Vector3(-dir.z, 0, dir.x).normalize(), up = side.clone().cross(dir), i = [];
        t.b[4] = Math.max(t.b[4], lo, h); for (const e of [A, B]) for (const [u, v] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { const q = e.clone().addScaledVector(side, u * rh / 2).addScaledVector(up, v * rh / 2); i.push(V(q.x, -q.z, q.y, gz)); }
        for (let k = 0; k < 4; k++) { const m = (k + 1) % 4; t.ix.push(i[k], i[m], i[k + 4], i[m], i[m + 4], i[k + 4]); } t.ix.push(i[0], i[1], i[2], i[0], i[2], i[3], i[4], i[5], i[6], i[4], i[6], i[7]); continue;
      }
      const eave = roof ? Math.max(lo + .3, h - rh) : h; t.b[4] = Math.max(t.b[4], h); let first = 0;
      rings.forEach((q, r) => {
        const base = t.p.length / 3, out = (q.reduce((a, v, i) => { const w = q[(i + 1) % q.length]; return a + v.x * w.y - w.x * v.y; }, 0) > 0) === !r ? 1 : -1; if (!r) first = base;       // out: which side of the outline is open air
        for (const v of q) { V(v.x, v.y, lo, lo === 0 && gz > .5 ? Math.min(gz, ground(v.x, v.y)) : gz); V(v.x, v.y, eave, gz); }
        for (let i = 0; i < q.length; i++) { const a = base + i * 2, j = (i + 1) % q.length, b = base + j * 2; if (lo > 0) t.ix.push(a, b, a + 1, b, b + 1, a + 1); else { const f = eighth((q[j].y - q[i].y) * out, (q[i].x - q[j].x) * out); t.wx.push(a, b, a + 1, b, b + 1, a + 1); t.wf.push(f, f); } }       // raised parts can be seen into from below: keep all their walls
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
    for (const [k, t] of groups) { flush(t, k[0]); if (performance.now() - t0 > 9) { await pause(); t0 = performance.now(); } }
    const tr = new Int32Array(bytes(C.trees).buffer), wood = new Map();
    for (let i = 0; i < tr.length; i += 2) { const x = tr[i], y = tr[i + 1], key = Math.floor(x / 3000) + ',' + Math.floor(y / 3000); if (!wood.has(key)) wood.set(key, { p: [], r: [] }); const w = wood.get(key); w.p.push(x, ground(x, y), -y); w.r.push(4.5 + (Math.abs(x * 13 + y * 7) % 40) / 11); }
    for (const w of wood.values()) { const geo = new THREE.BufferGeometry(); geo.setAttribute('position', new THREE.Float32BufferAttribute(w.p, 3)); geo.setAttribute('r', new THREE.Float32BufferAttribute(w.r, 1)); geo.computeBoundingSphere(); cut(geo, 400, { g: i => w.p[i * 3 + 1], pad: 30, step: 1, ...REACH.t }); const c = geo.boundingSphere, m = cells(rise(new THREE.Points(geo, leaf))); m.renderOrder = 8; scene.add(m); tiles.push({ m: [m], cx: c.center.x, cz: c.center.z, R: 2200, kind: 't' }); }
    if (C.river && C.river[0].length) { const p = C.river[0], o = []; for (let i = 0; i < p.length; i += 2) o.push(p[i], 1.5, -p[i + 1]); TubeWorld.addRiver(o, C.river[1]); }
    if (C.canals && C.canals.length) TubeWorld.addCanals(C.canals);
    for (const l of C.labels || []) TubeWorld.addMark(l);
    delete window.CITY[n];
  }
  /* nearest sections first, one at a time, so flying stays smooth while the city fills in */
  let ready = 0; const done = [];
  async function load(x, z) {
    const mids = { 1: [-3500, -2500], 2: [4500, -2500], 3: [-3500, 2000], 4: [4500, 2000], 5: [-17000, -9000], 6: [12000, -10000], 7: [-13000, 5000], 8: [6000, 7000] };
    for (const n of Object.keys(mids).map(Number).sort((a, b) => Math.hypot(mids[a][0] - x, mids[a][1] - z) - Math.hypot(mids[b][0] - x, mids[b][1] - z))) {
      if (window.TUBE_SECTIONS && !window.TUBE_SECTIONS.includes(n)) continue;
      await fetchPart('s' + n);
      if (window.CITY && window.CITY[n]) { await section(n); done.push(n); } ready++;
      if (ready === 1) { await fetchPart('rails'); if (window.RAILS) { await rails(); TubeCity.rails = true; } }
    }
    mid.t.needsUpdate = true; await pause(); wide.t.needsUpdate = true; TubeCity.loaded = true;
  }
  return {
    load, tiles, done, loaded: false, rails: false, range: matchMedia('(hover:none)').matches ? .55 : 1, opt, S,
    update(cam, under, dt) {
      const want = opt.on ? 1 - under : 0; S.city.value += (want - S.city.value) * (1 - Math.exp(-dt * 5)); const show = S.city.value > .02, fading = S.city.value < .995; snap.visible = show && !fading; const edge = S.edge.value = (opt.far ? 4600 : 5600) * TubeCity.range, trees = S.treeEdge.value = 7000 * TubeCity.range;
      for (const t of tiles) {
        const flat = Math.hypot(t.cx - cam.position.x, t.cz - cam.position.z), v = show && (t.kind === 's' ? flat - t.R < edge : t.kind === 't' ? flat - t.R < trees : t.kind === 'r' ? flat - t.R < 16000 : t.kind === 'e' ? flat - t.R < 2500 : t.kind === 'f' ? opt.far && flat - t.R < 38000 && Math.hypot(flat, cam.position.y) + t.R > edge * .78 : flat - t.R < 38000);
        if (t.slow && t.slow.length) { for (const m of t.m) m.visible = v && !fading; for (const m of t.slow) m.visible = v && (fading || t.kind === 'b'); } else for (const m of t.m) m.visible = v;
      }
    }
  };
})();
