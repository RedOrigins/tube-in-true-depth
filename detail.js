/* Street-level detail near the camera: real house roofs, roads with markings and pavements, trees, walls, hedges, lamps, benches,
   bus stops and so on, from detail/*.js (see tools/detail.py), plus parked cars, traffic and extra lamps placed along the real roads.
   The world holds millions of these things, but only the cells around you exist at any moment, so the cost depends on what is near and not on
   how much there is. Each cell is one mesh, ordered large things first: the further away it is, the less of it is drawn. Everything rises out
   of the ground as you come closer, so nothing pops into view. */
const TubeDetail = (() => {
  const { U, scene, T } = TubeWorld, CELL = 250, TILE = 16, V3 = THREE.Vector3, opt = { on: true };
  const H = new Int16Array(Uint8Array.from(atob(T.b), c => c.charCodeAt(0)).buffer);
  /* height of the drawn ground: the same two triangles per 100 m square as the terrain mesh, so things rest exactly on it */
  function land(x, y) {
    const c = Math.min(T.w - 1.001, Math.max(0, (x - T.x0) / 100)), r = Math.min(T.h - 1.001, Math.max(0, (T.y1 - y) / 100)), i = c | 0, j = r | 0, u = c - i, v = r - j, k = j * T.w + i, a = H[k], b = H[k + 1], e = H[k + T.w], d = H[k + T.w + 1];
    if (Math.min(a, b, e, d) === -32768) return 20; return (u + v < 1 ? a + u * (b - a) + v * (e - a) : d + (1 - u) * (e - d) + (1 - v) * (b - d)) / 10;
  }
  /* how far each class of thing is drawn, in metres: 0 street clutter, 1 cars and lamps, 2 trees, walls and hedges, 3 roofs */
  const REACH = [320, 700, 1150, 1900], ROAD = 1700;
  const S = { ...U, city: TubeCity.S.city, solid: TubeCity.S.solid, reach: { value: new THREE.Vector4() }, road: { value: ROAD } };
  const FOG = 'uniform vec3 fogc;uniform float fog;vec3 fogged(vec3 c,float d){return mix(c,fogc,1.-exp(-d*d/(fog*fog)));}const vec3 SUN=vec3(-.52,.62,.58);';

  /* a: x, rise, z in fiftieths of a metre from the middle of the cell, and the fixed height the rise starts from; b: ground level, class of thing + 8 x decimetres along a railing; c: colour, material */
  const solid = new THREE.ShaderMaterial({
    uniforms: S, side: THREE.DoubleSide, transparent: true, extensions: { derivatives: true },
    vertexShader: `uniform float vex;uniform vec4 reach;attribute vec4 a;attribute vec2 b;attribute vec4 c;varying vec3 rp,col;varying vec2 at;varying float mat;
void main(){vec4 q=a*.02;vec3 w=(modelMatrix*vec4(q.x,0.,q.z,1.)).xyz;w.y=b.x*.02*vex+q.w;float along=floor(b.y/8.+.01),g=b.y-along*8.,R=g<.5?reach.x:g<1.5?reach.y:g<2.5?reach.z:reach.w,k=1.-smoothstep(R*.72,R*.98,distance(w,cameraPosition));w.y+=q.y*k-(1.-k)*.3;
rp=w-cameraPosition;col=c.rgb;mat=floor(c.a*255.+.5);at=vec2(q.x+q.z,q.y+q.w);if(along>0.)at.x=along*.1;gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);}`,
    fragmentShader: `uniform float city,solid;varying vec3 rp,col;varying vec2 at;varying float mat;${FOG}
float h1(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}float noise(vec2 p){vec2 i=floor(p),f=fract(p);f*=f*(3.-2.*f);return mix(mix(h1(i),h1(i+vec2(1.,0.)),f.x),mix(h1(i+vec2(0.,1.)),h1(i+1.),f.x),f.y);}
void main(){float d=length(rp);vec3 V=-rp/d,N=normalize(cross(dFdx(rp),dFdy(rp)));if(dot(N,V)<0.)N=-N;vec3 c=col;float l=max(dot(N,normalize(SUN)),0.),near=1.-smoothstep(50.,140.,d);
if(mat>.5&&mat<1.5){float y=at.y/.34,f=fwidth(y);c*=1.-.22*near*(1.-smoothstep(.12,.12+f+.05,fract(y)))*(1.-smoothstep(.4,.9,f));}
if(mat>1.5&&mat<2.5){N=normalize(N+vec3(0.,.35,0.));l=.25+.75*max(dot(N,normalize(SUN)),0.);c*=1.+near*.24*(noise(at*2.4)-.5);}
float veil=1.;if(mat>3.5){float y=at.x/.18,f=fwidth(y);veil=max(step(1.22,at.y)*.6,mix(1.-smoothstep(.13,.13+f+.02,abs(fract(y)-.5)),.26,smoothstep(.2,.45,f)));}
c*=.52+.22*(.5+.5*N.y)+.5*l;if(mat>2.5&&mat<3.5)c=mix(c,vec3(.70,.84,.92),.25+.45*pow(1.-max(dot(N,V),0.),3.));
gl_FragColor=vec4(fogged(c,d),city*veil*min(1.,solid*1.25)*smoothstep(1.5,9.,d));}`
  });
  /* roads: a: x, z, metres across, metres along; b: ground level, half width, class, lift. Pavements first, then the carriageways over them, then crossings */
  const ROADV = `uniform float vex,road;attribute vec4 a,b;varying vec3 rp;varying vec2 at;varying float hw,kind,fade,len;
void main(){vec4 q=a*.02;len=b.w>1000.?(b.w-1000.)*.05:0.;vec3 w=(modelMatrix*vec4(q.x,0.,q.y,1.)).xyz;w.y=b.x*.02*vex+(b.w>1000.?.08:b.w*.02);rp=w-cameraPosition;at=q.zw;hw=b.y*.02;kind=b.z;fade=1.-smoothstep(road*.7,road,length(rp));gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);}`;
  const ROADF = `uniform float city,show,streets;varying vec3 rp;varying vec2 at;varying float hw,kind,fade,len;${FOG}
float line(float x,float w){float f=fwidth(x)+1e-4;return (1.-smoothstep(w-f*.5,w+f*.5,abs(x)))*min(1.,w*2./f);}
void main(){float d=length(rp),k=floor(kind+.5),x=abs(at.x),near=1.-smoothstep(60.,160.,d);vec3 c;
if(k>59.5){c=k>60.5?vec3(.36,.55,.62):vec3(.50,.64,.34)*(1.+.05*sign(sin(at.y*.63)));      // a pitch: outline, halfway line, circle, boxes
 float w=k>60.5?.05:.08;vec2 m=vec2(hw,len)-abs(at)-vec2(k>60.5?1.:2.);float r=length(at),q=line(m.x,w)*step(0.,m.y)+line(m.y,w)*step(0.,m.x)+line(at.y,w)*step(0.,m.x);
 if(k<60.5){q+=line(r-9.15,w)+line(m.y-16.5,w)*step(x,20.)*step(0.,m.x)+line(x-20.,w)*step(0.,m.y)*step(m.y,16.5)*step(20.,hw-2.);}else q+=line(m.y-len*.45,w)*step(0.,m.x);c=mix(c,vec3(.96),clamp(q,0.,1.)*.9);}
else if(k>49.5){float f=fwidth(at.y);c=mix(vec3(.55,.67,.36),vec3(.47,.60,.31),step(.5,fract(at.x*.37+at.y*.21))*near);}
else if(k>39.5)c=vec3(.95);
else if(k>19.5){c=vec3(.74,.72,.68);vec2 s=at/vec2(.9,.6),f=fwidth(s)+1e-4,g=smoothstep(vec2(.03),vec2(.03)+f,abs(fract(s)-.5)*-1.+.5);c*=1.-.13*near*(1.-g.x*g.y);c=mix(c,vec3(.60,.59,.57),line(x-hw+2.1,.09));}
else if(k<7.5){c=k>6.5?vec3(.80,.76,.70):k>5.5?vec3(.50,.50,.51):vec3(.39,.40,.42);
 if(k<4.5){float mid=k<1.5?line(x-hw*.5,.07)+line(x,.1):line(x,.07);c=mix(c,vec3(.95),clamp(mid,0.,1.)*step(.45,fract(at.y/6.))*(1.-smoothstep(300.,700.,d)));}
 else if(k<5.5)c=mix(c,vec3(.93),line(x,.05)*step(.7,fract(at.y/7.))*near);
 if(k<4.5&&k>1.5)c=mix(c,vec3(.93,.77,.22),(line(x-hw+.32,.05)+line(x-hw+.55,.05))*(1.-smoothstep(150.,350.,d)));}
else if(k<8.5)c=vec3(.70,.67,.62);else if(k<9.5)c=vec3(.70,.60,.45);
else{float y=at.y/.38;c=vec3(.72,.70,.66)*(1.-.3*step(.6,fract(y))*(1.-smoothstep(.3,.8,fwidth(y))));}
float a=.93;
#ifdef THIN
a*=1.-.8*show;
#endif
gl_FragColor=vec4(fogged(c,d),a*fade*city*streets*smoothstep(1.,12.,d));}`;
  const paving = (thin) => new THREE.ShaderMaterial({ uniforms: S, side: THREE.DoubleSide, transparent: true, depthWrite: false, extensions: { derivatives: true }, defines: thin ? { THIN: 1 } : {}, vertexShader: ROADV, fragmentShader: ROADF, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -8,
    stencilWrite: true, stencilRef: 2, stencilFunc: thin ? THREE.EqualStencilFunc : THREE.NotEqualStencilFunc });       // thinner over the line colours, like the ground
  const PAVE = [paving(false), paving(true)];

  /* ---- growing typed buffers, reused from cell to cell ---- */
  class Buf { constructor(K, n) { this.K = K; this.a = new K(n); this.n = 0; } room(k) { if (this.n + k > this.a.length) { const b = new this.K(Math.max(this.a.length * 2, this.n + k)); b.set(this.a); this.a = b; } } take() { return this.a.slice(0, this.n); } }
  const A = new Buf(Int16Array, 400000), B = new Buf(Int16Array, 200000), C = new Buf(Uint8Array, 400000), IX = [0, 1, 2, 3].map(() => new Buf(Uint32Array, 200000)), RA = new Buf(Int16Array, 200000), RB = new Buf(Int16Array, 200000), RI = [0, 1, 2].map(() => new Buf(Uint32Array, 60000));
  let ox = 0, oy = 0, gz = 0, lift = 0, cls = 0, run = 0, col = [128, 128, 128], mat = 0;                  // the brush: where and what is being built
  const hex = (...a) => a.map(h => [h >> 16, h >> 8 & 255, h & 255]);
  function vert(x, y, z) { A.room(4); B.room(2); C.room(4); let i = A.n; const a = A.a; a[i] = x * 50; a[i + 1] = z * 50; a[i + 2] = -y * 50; a[i + 3] = lift * 50; A.n += 4; i = B.n; B.a[i] = gz * 50; B.a[i + 1] = cls + 8 * run; B.n += 2; i = C.n; C.a[i] = col[0]; C.a[i + 1] = col[1]; C.a[i + 2] = col[2]; C.a[i + 3] = mat; C.n += 4; return A.n / 4 - 1; }
  function face(...v) { const t = IX[cls]; t.room(6); for (let i = 2; i < v.length; i++) { t.a[t.n++] = v[0]; t.a[t.n++] = v[i - 1]; t.a[t.n++] = v[i]; } }
  let tx = 0, ty = 0, co = 1, si = 0;
  const place = (x, y, turn) => { tx = x; ty = y; co = Math.cos(turn); si = Math.sin(turn); }, at = (u, v, z) => vert(tx + u * co - v * si, ty + u * si + v * co, z);
  /* a box on the current spot: centre u, v, size w by d, from z0 to z1, its top narrowed by tw and td */
  function box(u, v, w, d, z0, z1, tw = 1, td = tw) {
    w /= 2; d /= 2; const p = [at(u - w, v - d, z0), at(u + w, v - d, z0), at(u + w, v + d, z0), at(u - w, v + d, z0)]; w *= tw; d *= td; const q = [at(u - w, v - d, z1), at(u + w, v - d, z1), at(u + w, v + d, z1), at(u - w, v + d, z1)];
    for (let i = 0; i < 4; i++) face(p[i], p[(i + 1) & 3], q[(i + 1) & 3], q[i]); face(...q);
  }
  const quad = (...p) => face(...p.map(q => at(...q)));
  const paint = (c, m = 0) => { col = c; mat = m; };
  const hash = (a, b) => { let h = Math.imul(a | 0, 374761393) + Math.imul(b | 0, 668265263); h = Math.imul(h ^ h >>> 13, 1274126177); return (h ^ h >>> 16) >>> 0; };

  /* ---- things ---- */
  const [DARK, STEEL, WHITE, RED, BLACK, WOOD, GLASS, BRICK, STONE, CONCRETE, GREEN, HEDGE, YELLOW, POT] = hex(0x2b3036, 0x9aa3aa, 0xf2f1ec, 0xc8202b, 0x1c1d20, 0x8a6239, 0x5d7887, 0xa36a4c, 0xcfc4b0, 0xb5b1a8, 0x2f5d43, 0x5c7a3a, 0xe0b12c, 0xb9653f);
  const CARS = hex(0xf0f0ee, 0x24262a, 0xa9adb2, 0x6f757c, 0x2f4d7a, 0x9c2b2b, 0xd9d9d6, 0x3a3d42, 0x1c1d20, 0x5a6b57), ROOFS = hex(0x6a6f78, 0x8c5a45, 0x74625a, 0x5b6068, 0x9a6550, 0x7c756e, 0x666b73, 0x84543f);
  const WALL = hex(0xb98d6b, 0xe3d6bb, 0xefe8da, 0x9fc0d2, 0x6d8ea6, 0xc3bfb7, 0x7d8289, 0x9db3ab, 0xa9b4bd, 0xf7f5ef, 0xb5674f, 0xd8b04a, 0x7fa9d0, 0x8aa777, 0xcfc3a9, 0x9a7a62), LEAF = hex(0x6f8f45, 0x7f9a4d, 0x5f8240, 0x8a9f55, 0x6c8a3f);
  function car(h) {
    cls = 1; const s = 1 + (h >> 8 & 7) * .012, van = h % 13 === 0; paint(van ? WHITE : CARS[h % CARS.length]); if (van) { box(0, 0, 5.2, 1.95, .3, 1.2); box(-.4, 0, 4.3, 1.9, 1.2, 2.3, .97); cls = 0; paint(GLASS, 3); box(2, 0, .5, 1.75, 1.2, 1.95, .5, .9); }
    else { box(0, 0, 4.25 * s, 1.76, .28, .86, .97); paint(GLASS, 3); box(-.15, 0, 2.7 * s, 1.6, .86, 1.42, .66, .86); cls = 0; paint(CARS[h % CARS.length]); box(-.15, 0, 1.72 * s, 1.36, 1.42, 1.46); }
    cls = 0; paint(BLACK); for (const u of [-1.3, 1.3]) box(u, 0, .62, 1.8, 0, .6); paint(RED); box(-2.1 * s, 0, .08, 1.5, .6, .74); paint(WHITE); box(2.1 * s, 0, .08, 1.5, .55, .7);
  }
  const SKIN = hex(0xe0b898, 0xc68e68, 0x8a5a3c, 0xf0cfb4), COAT = hex(0x2c3e5c, 0x7c2f36, 0x3b3b3f, 0xc9b28a, 0x4f6b52, 0xd8d5cd, 0x1f2126, 0xb8652f);
  function person(h) { cls = 0; const t = 1.58 + (h & 7) * .04; paint(COAT[h >>> 3 & 7]); box(0, 0, .3, .24, 0, .82, 1); paint(COAT[h >>> 6 & 7]); box(0, 0, .46, .27, .8, t - .26, .8); paint(SKIN[h >>> 9 & 3]); box(0, 0, .2, .2, t - .25, t); }
  function bus() { cls = 1; paint(RED); box(0, 0, 11, 2.5, .3, 4.35, .985); paint(DARK, 3); box(0, 0, 10.4, 2.54, 1.15, 1.95); box(0, 0, 10.9, 2.54, 2.85, 3.6); cls = 0; paint(BLACK); box(3.4, 0, 1, 2.56, 0, 1); box(-3, 0, 1, 2.56, 0, 1); paint(WHITE); box(5.5, 0, .1, 1.6, 2.1, 2.5); }
  function lamp(h) { cls = 1; paint(DARK); const t = 6 + (h & 3) * .6; box(0, 0, .2, .2, 0, 1.2); box(0, 0, .13, .13, 1.2, t, .7); box(0, -.75, .1, 1.6, t - .1, t); cls = 0; paint(WHITE); box(0, -1.45, .26, .6, t - .16, t - .06); }
  const THING = {
    0: h => lamp(h),
    1() { cls = 0; paint(WOOD); box(0, 0, 1.7, .45, .4, .47); box(0, .24, 1.7, .07, .55, .9); paint(DARK); box(-.7, 0, .08, .42, 0, .4); box(.7, 0, .08, .42, 0, .4); },
    2(h) { cls = 1; paint(RED); box(2.6, 0, .1, .1, 0, 2.9); box(2.6, 0, .5, .08, 2.35, 2.9); if (h % 5 < 3) { paint(GLASS, 3); box(0, .6, 3.8, .06, .25, 2.2); box(-1.9, .1, .06, 1.1, .25, 2.2); paint(DARK); box(0, .05, 4, 1.4, 2.2, 2.34); cls = 0; paint(RED); box(0, .35, 2.4, .28, .5, .6); } },
    3() { cls = 0; paint(BLACK); box(0, 0, .5, .5, 0, 1.05, .92); },
    4() { cls = 0; paint(BLACK); box(0, 0, .48, .48, 0, .22); paint(RED); box(0, 0, .44, .44, .22, 1.45); box(0, 0, .54, .54, 1.45, 1.62, .55); },
    5() { cls = 1; paint(BLACK); box(0, 0, .12, .12, 0, 3.2); box(0, 0, .34, .3, 2.3, 3.3); cls = 0; paint(RED); box(.18, 0, .04, .18, 3, 3.18); paint(YELLOW); box(.18, 0, .04, .18, 2.72, 2.9); paint(GREEN); box(.18, 0, .04, .18, 2.44, 2.62); },
    6() { cls = 0; paint(BLACK); box(0, 0, .18, .18, 0, .95, .8); paint(WHITE); box(0, 0, .19, .19, .72, .8); },
    8(h, s) { cls = 0; paint(STEEL); const n = Math.min(8, Math.max(3, s / 10 | 0 || 4)); for (let i = 0; i < n; i++) { const u = (i - (n - 1) / 2) * .9; box(u, -.4, .06, .06, 0, .8); box(u, .4, .06, .06, 0, .8); box(u, 0, .06, .86, .76, .82); } if (h & 1) { paint(CARS[h % 6]); box(.25, 0, .08, 1.5, .35, .75); } },
    9() { cls = 0; paint(DARK); box(-1.2, 0, .14, .14, 0, 1.25); box(1.2, 0, .14, .14, 0, 1.25); box(0, 0, 2.4, .06, .3, .38); box(0, 0, 2.4, .06, 1, 1.08); for (let u = -.8; u < 1; u += .4) box(u, 0, .05, .05, .3, 1.05); },
    10() { cls = 1; paint(WOOD); box(0, 0, .3, .3, 0, 9, .7); box(0, 0, .12, 1.8, 8.2, 8.35); },
    11(h, s) { cls = 3; paint(STEEL); const t = s > 100 ? s / 10 : 38; for (const [u, v] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { const b = t * .11, w = .28; quad([u * b - w, v * b, 0], [u * b + w, v * b, 0], [u * .7 + w, v * .7, t], [u * .7 - w, v * .7, t]); quad([u * b, v * b - w, 0], [u * b, v * b + w, 0], [u * .7, v * .7 + w, t], [u * .7, v * .7 - w, t]); } for (const f of [.2, .4, .58, .74]) { const b = t * .11 * (1 - f) + .7 * f; box(0, 0, b * 2, b * 2, t * f, t * f + .35); } for (const f of [.66, .8, .93]) box(0, 0, 1, t * (f === .8 ? .42 : .32), t * f, t * f + .5, 1, .9); },
    12() { cls = 0; paint(DARK); box(0, 0, .7, .1, 0, 1.9); paint(YELLOW); box(0, 0, .72, .12, 1.7, 1.85); },
    13(h, s) { if (h % 10 < 7) car(h); },
    14(h) { for (let i = 0; i < 3; i++) { cls = 1; paint([GREEN, CARS[4], DARK][i]); box((i - 1) * 1.7, 0, 1.4, 1.2, 0, 1.6, .85); } },
    15() { cls = 0; paint(DARK); box(0, 0, .5, .35, 0, 1.6); paint(GREEN); box(0, 0, .52, .37, 1.2, 1.4); },
    16(h) { cls = 1; paint(DARK); box(-6, 0, .5, .4, 0, 2.2); cls = 0; for (let i = 0; i < 10; i++) { const u = i * 1.05 - 4.8; paint(BLACK); box(u, .55, .2, .3, 0, .8); if (h >> i & 1) { paint(RED); box(u, -.3, .16, 1.4, .3, .8); } } },
    17() { cls = 2; paint(STONE); box(0, 0, 5, 5, 0, .6); box(0, 0, .9, .9, .6, 1.8, .8); box(0, 0, 2.2, 2.2, 1.8, 2, 1.1); paint(GLASS, 3); box(0, 0, 4.5, 4.5, .6, .64); paint(WHITE, 3); box(0, 0, .5, .5, 2, 3.6, .3); },
    18(h, s) { cls = 3; const t = s > 30 ? s / 10 : 16; paint(STEEL); box(0, 0, .6, .6, 0, t, .5); paint(WHITE); for (const [u, v] of [[.5, 0], [-.3, .4], [-.3, -.4]]) box(u, v, .25, .3, t - 2.4, t); },
    19() { cls = 0; paint(DARK); box(-2, 0, .35, .35, 0, 1.1); paint(RED); box(.4, 0, 4.6, .1, .9, 1.02); paint(WHITE); box(.4, 0, 1, .12, .89, 1.03); },
    20(h) { cls = 1; paint(STONE); box(0, 0, 1.3, 1.3, 0, 1.4, .9); paint(h & 1 ? GREEN : DARK); box(0, 0, .7, .5, 1.4, 2.9, .6); box(0, 0, .3, .3, 2.9, 3.25); },
    21() { cls = 1; paint(CONCRETE); box(0, 0, 4, 2.6, 0, 2.8); paint(DARK); box(0, 0, 4.3, 2.9, 2.8, 3); },
    22(h, s) { cls = 2; paint(WHITE); const w = Math.max(3, s / 12); box(0, 0, w, w, 0, Math.min(10, w * .7), .97); },
    24(h, s) { cls = 1; const w = Math.min(7, Math.max(2.4, s / 14)); paint(BRICK); box(0, 0, w, w * .8, 0, 2.6); paint(DARK); box(0, 0, w * 1.06, w * .86, 2.6, 2.8); },
    25() { cls = 1; paint(WHITE); box(0, 0, .14, .14, 0, 10, .5); paint(RED); box(.8, 0, 1.5, .04, 8.8, 9.8); },
    26() { cls = 1; paint(RED); box(0, 0, .92, .92, 0, 2.3); box(0, 0, 1, 1, 2.3, 2.55, .8); paint(GLASS, 3); box(0, 0, .95, .66, .5, 2); box(0, 0, .66, .95, .5, 2); }
  };
  const P = (1 + Math.sqrt(5)) / 2, ICO = [[-1, P, 0], [1, P, 0], [-1, -P, 0], [1, -P, 0], [0, -1, P], [0, 1, P], [0, -1, -P], [0, 1, -P], [P, 0, -1], [P, 0, 1], [-P, 0, -1], [-P, 0, 1]].map(v => v.map(c => c / Math.hypot(1, P))),
    ICOF = [0, 11, 5, 0, 5, 1, 0, 1, 7, 0, 7, 10, 0, 10, 11, 1, 5, 9, 5, 11, 4, 11, 10, 2, 10, 7, 6, 7, 1, 8, 3, 9, 4, 3, 4, 2, 3, 2, 6, 3, 6, 8, 3, 8, 9, 4, 9, 5, 2, 4, 11, 6, 2, 10, 8, 6, 7, 9, 8, 1];
  function blob(u, v, z, r, h) { const t = IX[cls], b = ICO.map(([x, y, w], i) => { const k = r * (.86 + (hash(h, i) % 100) / 330); return at(u + x * k, v + y * k, z + w * k * .92); }); t.room(60); for (const i of ICOF) t.a[t.n++] = b[i]; }
  function tree(x, y) {
    const h = hash(x * 3, y * 3), r = 4.5 + (Math.abs(Math.round(x + ox) * 13 + Math.round(y + oy) * 7) % 40) / 11, thin = h % 9 === 0; gz = land(x + ox, y + oy); lift = 0; cls = 2; place(x, y, h % 628 / 100);
    paint(WOOD); box(0, 0, r * .11, r * .11, 0, r * .85, .6); const c = LEAF[h % LEAF.length]; paint(c, 2); if (thin) { blob(0, 0, r * 1.05, r * .55, h); blob(0, 0, r * 1.6, r * .4, h + 1); return; }
    blob(0, 0, r * 1.12, r * .74, h); cls = 1; paint(LEAF[(h >>> 4) % LEAF.length], 2); blob(r * .42, r * .1, r * .95, r * .46, h + 1); blob(-r * .3, r * .36, r * 1.2, r * .44, h + 2); blob(-r * .15, -r * .42, r * .98, r * .45, h + 3);
  }
  function roof(q, i) {
    const k = q[i], kind = k & 15, x = q[i + 1] / 50, y = q[i + 2] / 50, a = q[i + 3] / 50, b = q[i + 4] / 50, s = k >> 4 & 7, wall = WALL[k >> 7 & 15], h = hash(q[i + 1], q[i + 2]); place(x, y, q[i + 5] / 1e4); gz = q[i + 6] / 10; lift = q[i + 7] / 50; cls = 3;
    if (kind === 15) { paint(wall); cls = 2; box(0, 0, a, b, -.1, .95); return; }
    const type = kind & 3, joined = kind >> 2;
    if (type === 3) { cls = 2; paint([CONCRETE, STEEL, WHITE, STONE][s & 3]); const t = 1.2 + (h & 7) * .25; box(0, 0, a, b, -.1, t); cls = 1; paint(DARK); box(a * .2, 0, a * .34, b * .5, t, t + .25); if (s & 4) { paint(STEEL); box(-a * .3, 0, .7, .7, t, t + .9); } if (s === 5) { paint(STEEL); box(a * .7, b, .08, .08, 0, 5); } return; }
    const chimney = (u, v, top) => { paint(joined ? BRICK : wall); cls = 2; box(u, v, .62, Math.min(1.7, b * .2), 0, top); cls = 0; paint(POT); for (const e of [-.45, 0, .45]) box(u, v + e, .26, .26, top, top + .5, .8); };
    if (type === 1) {                                 // flat, behind a parapet
      paint(wall); const w = a / 2, d = b / 2, t = .3, o = [[-w, -d], [w, -d], [w, d], [-w, d]], n = [[t - w, t - d], [w - t, t - d], [w - t, d - t], [t - w, d - t]], z = .9, O = o.map(p => at(...p, -.1)), P1 = o.map(p => at(...p, z)), Q = n.map(p => at(...p, z)), F = n.map(p => at(...p, .05));
      for (let j = 0; j < 4; j++) { const m = (j + 1) & 3; face(O[j], O[m], P1[m], P1[j]); face(P1[j], P1[m], Q[m], Q[j]); face(Q[j], Q[m], F[m], F[j]); } if (s < 5) chimney(w - .4, s & 1 ? d * .5 : -d * .5, 2.2); if (s > 3) { cls = 1; paint(CONCRETE); box(-w * .3, d * .2, 1.8, 1.6, 0, 2); } return;
    }
    const w = a / 2 + (joined ? 0 : .2), d = b / 2 + .2, up = Math.min(4.6, Math.max(1.3, b * .37)), in1 = type === 2 ? Math.min(w * .92, d) : 0; paint(ROOFS[(s + (q[i + 6] >> 4)) & 7], 1);
    const e = [at(-w, -d, -.15), at(w, -d, -.15), at(w, d, -.15), at(-w, d, -.15)], r0 = at(in1 - w, 0, up), r1 = at(w - in1, 0, up); face(e[0], e[1], r1, r0); face(e[2], e[3], r0, r1);
    if (type === 2) { face(e[1], e[2], r1); face(e[3], e[0], r0); } else if (joined < 2) { paint(wall); quad([w, -d, -.15], [w, d, -.15], [w, 0, up]); quad([-w, d, -.15], [-w, -d, -.15], [-w, 0, up]); }
    chimney(w - .35, s & 1 ? d * .32 : -d * .3, up + .75); if (s & 2) chimney(.35 - w, s & 1 ? -d * .3 : d * .32, up + .75);
    if (s > 4 && a > 4 && b > 6) { cls = 1; const v = (s & 1 ? 1 : -1) * d * .52; paint(ROOFS[s & 3]); box(0, v, Math.min(2.4, a * .5), d * .62, up * .2, up * .86); cls = 0; paint(GLASS, 3); box(0, v + Math.sign(v) * d * .315, Math.min(1.8, a * .36), .06, up * .34, up * .76); }
    else if (s & 1) { cls = 0; paint(GLASS, 3); const v = d * .5, z = up * .5 + .08, g = up / d * .5; quad([-.45, v - .5, z + g], [.45, v - .5, z + g], [.45, v + .5, z - g], [-.45, v + .5, z - g]); }
  }
  /* walls, fences and hedges: upright strips that follow the ground, broken every 25 m */
  function barrier(kind, p) {
    const [top, thick, c, m] = { 20: [1.5, .25, BRICK, 1], 21: [1.35, .05, WOOD, 0], 22: [1.7, .9, HEDGE, 2], 23: [.8, .1, STEEL, 0] }[kind]; cls = kind === 22 || kind === 20 ? 2 : 1; lift = 0; if (kind === 21 && (p[0] * 7 | 0) & 3) paint(DARK, 4); else paint(c, m);           // most fences are railings
    let dist = 0; for (let i = 2; i < p.length; i += 2) {
      const dx = p[i] - p[i - 2], dy = p[i + 1] - p[i - 1], l = Math.hypot(dx, dy); if (l < .2) continue; const n = Math.ceil(l / 25), nx = -dy / l * thick / 2, ny = dx / l * thick / 2; let old = null; const s0 = dist; dist += l;
      for (let k = 0; k <= n; k++) { const x = p[i - 2] + dx * k / n, y = p[i - 1] + dy * k / n; gz = land(x + ox, y + oy); run = kind === 21 ? 1 + Math.round((s0 + l * k / n) * 10) % 4000 : 0; const v = kind === 21 ? [vert(x, y, 0), vert(x, y, top)] : [vert(x - nx, y - ny, -.2), vert(x - nx, y - ny, top), vert(x + nx, y + ny, top), vert(x + nx, y + ny, -.2)]; if (old) for (let j = 1; j < v.length; j++) face(old[j - 1], v[j - 1], v[j], old[j]); old = v; }
    }
    run = 0;
  }

  /* ---- roads ---- */
  const HALF = [7.5, 7, 6, 5.5, 4.6, 3.9, 2.3, 3.6, 1, .9, 1.3];
  /* the points of a line, with extra ones wherever it crosses a fold of the ground (its 100 m squares and their diagonals) */
  function folds(p) {
    const out = [p[0], p[1]];
    for (let i = 2; i < p.length; i += 2) {
      const x0 = (p[i - 2] + ox - T.x0) / 100, y0 = (T.y1 - p[i - 1] - oy) / 100, x1 = (p[i] + ox - T.x0) / 100, y1 = (T.y1 - p[i + 1] - oy) / 100, cut = [];
      for (const [a, b] of [[x0, x1], [y0, y1], [x0 + y0, x1 + y1]]) for (let k = Math.ceil(Math.min(a, b)); k < Math.max(a, b); k++) { const t = (k - a) / (b - a); if (t > .02 && t < .98) cut.push(t); }
      for (const t of cut.sort((a, b) => a - b)) out.push(p[i - 2] + (p[i] - p[i - 2]) * t, p[i - 1] + (p[i + 1] - p[i - 1]) * t); out.push(p[i], p[i + 1]);
    }
    return out;
  }
  function rv(x, y, u, s, half, kind, deck) { RA.room(4); RB.room(4); let i = RA.n; const a = RA.a, b = RB.a; a[i] = x * 50; a[i + 1] = -y * 50; a[i + 2] = u * 50; a[i + 3] = s * 50; b[i] = (deck ? deck - 1.6 : land(x + ox, y + oy)) * 50; b[i + 1] = half * 50; b[i + 2] = kind; b[i + 3] = (deck ? 1.68 : .1) * 50; RA.n = RB.n = i + 4; return i / 4; }
  function ribbon(layer, kind, half, p, deck, cap) {
    const t = RI[layer], n = p.length / 2; t.room(n * 6 + 60); let s = 0, old = null;
    for (let i = 0; i < n; i++) {
      const x = p[i * 2], y = p[i * 2 + 1]; let ax = 0, ay = 0, bx = 0, by = 0; if (i) { ax = x - p[i * 2 - 2]; ay = y - p[i * 2 - 1]; const l = Math.hypot(ax, ay) || 1; s += l; ax /= l; ay /= l; } if (i < n - 1) { bx = p[i * 2 + 2] - x; by = p[i * 2 + 3] - y; const l = Math.hypot(bx, by) || 1; bx /= l; by /= l; }
      if (!i) { ax = bx; ay = by; } if (i === n - 1) { bx = ax; by = ay; } let nx = -(ay + by), ny = ax + bx; const l = Math.hypot(nx, ny) || 1; nx /= l; ny /= l; const m = half / Math.max(.45, Math.abs(-ay * nx + ax * ny)), v = [rv(x + nx * m, y + ny * m, half, s, half, kind, deck), rv(x - nx * m, y - ny * m, -half, s, half, kind, deck)];
      if (old) t.a.set([old[0], old[1], v[1], old[0], v[1], v[0]], t.n), t.n += 6; old = v;
      if (cap && (i === 0 || i === n - 1)) { const g = i ? 1 : -1, c = rv(x, y, 0, s, half, kind, deck); let q = v[g > 0 ? 1 : 0]; for (let k = 1; k <= 4; k++) { const e = -Math.PI / 2 + k * Math.PI / 4, f = k === 4 ? v[g > 0 ? 0 : 1] : rv(x + (Math.cos(e) * ax + Math.sin(e) * nx * g) * half * g, y + (Math.cos(e) * ay + Math.sin(e) * ny * g) * half * g, half * .6, s, half, kind, deck); t.a.set([c, q, f], t.n); t.n += 3; q = f; } }
    }
    return s;
  }
  /* a flat patch on the ground, cut finely enough to follow it: centre, half sizes along u and v, turn */
  function patch(kind, x, y, hu, hv, turn) {
    const t = RI[0], c = Math.cos(turn), s = Math.sin(turn), nu = Math.max(1, Math.ceil(hu / 9)), nv = Math.max(1, Math.ceil(hv / 9)); t.room(nu * nv * 6); let b0 = 0;
    for (let i = 0; i <= nu; i++) for (let j = 0; j <= nv; j++) { const u = (i / nu * 2 - 1) * hu, v = (j / nv * 2 - 1) * hv, k = rv(x + u * c - v * s, y + u * s + v * c, v, u, hv, kind, 0); if (!i && !j) b0 = k; if (kind >= 60) RB.a[k * 4 + 3] = 1000 + hu * 20; if (i && j) { const a = b0 + (i - 1) * (nv + 1) + j - 1, d = a + nv + 1; t.a.set([a, d, a + 1, d, d + 1, a + 1], t.n); t.n += 6; } }
  }
  /* parked cars, traffic and lamps along a road: always the same ones in the same places */
  function* along(kind, p, len, crowd) {
    const half = HALF[kind], busy2 = Math.round(crowd * [0, 12, 34, 26, 16, 8, 0, 60][kind]); let s = 0, side = 0; const h0 = hash(p[0] * 50 + ox, p[1] * 50 + oy);
    for (let i = 2; i < p.length; i += 2) {
      const x0 = p[i - 2], y0 = p[i - 1], dx = p[i] - x0, dy = p[i + 1] - y0, l = Math.hypot(dx, dy); if (l < .01) continue; const ux = dx / l, uy = dy / l, turn = Math.atan2(uy, ux);
      for (let k = Math.ceil(s / 5.8); k * 5.8 < s + l; k++) {
        const m = k * 5.8 - s, S1 = k * 5.8, h = hash(h0, k), x = x0 + ux * m, y = y0 + uy * m, put = (o, t) => { const X = x - uy * o, Y = y + ux * o; gz = land(X + ox, Y + oy); lift = .1; place(X, Y, turn + t); };
        if (kind > 3 && kind < 6 && S1 > 11 && S1 < len - 11) for (const e of [1, -1]) if (hash(h, e) % 100 < 58) { put(e * (half - 1.05), e > 0 ? Math.PI : 0); car(hash(h, e + 5)); }
        if (kind < 5 && kind && S1 > 9 && S1 < len - 9 && h % 6 === 0) { const e = h >>> 5 & 1 ? 1 : -1; put(e * half * (kind < 4 ? .42 : .2), e > 0 ? Math.PI : 0); if (kind < 4 && h % 7 === 0) bus(); else car(h >>> 3); }
        if (busy2 && S1 > 3 && S1 < len - 3) for (const e of [1, -1]) { const r = hash(h, e + 9); if (r % 100 < busy2) { put(kind === 7 ? e * half * (r >>> 8 & 63) / 70 : e * (half + .7 + (r >>> 8 & 15) / 14), (r >>> 12 & 3) * 1.5); person(r); } }
        if (k % 5 === 2 && len > 26 && kind < 6) { side ^= 1; put((side ? 1 : -1) * (half + .55), side ? 0 : Math.PI); lamp(h); }
      }
      s += l; yield;
    }
  }

  /* ---- cells ---- */
  const files = new Map(), cells = new Map(); let names = null, busy = null, loading = false;
  const fetchFile = n => new Promise(r => { const s = document.createElement('script'); s.src = `detail/${n}.js`; s.onload = () => { s.remove(); r(true); }; s.onerror = () => { s.remove(); r(false); }; document.head.append(s); });
  function* build(i, j, f) {
    const c = f.at[(i - Math.floor(i / TILE) * TILE) + TILE * (j - Math.floor(j / TILE) * TILE)], out = { m: [], n: [], things: 0 }; if (!c) return out;
    let [o, nr, np, nt, nh] = c; const q = f.d; ox = (i + .5) * CELL; oy = (j + .5) * CELL; for (const b of [A, B, C, RA, RB, ...IX, ...RI]) b.n = 0;
    const own = [ox, oy], back = () => { [ox, oy] = own; }, lines = [], roads = [];
    for (let e = o + nr; o < e;) { const kind = q[o], n = q[o + 1], deck = q[o + 2] / 10, p = new Array(n * 2); for (let k = 0; k < n * 2; k++) p[k] = q[o + 3 + k] / 50; o += 3 + n * 2; lines.push([kind, p, deck]); }
    out.things += lines.length;
    for (const [kind, p, deck] of lines) { if (kind >= 30) { const [x0, y0, x1, y1, x2, y2] = p; patch(kind + 30, (x0 + x2) / 2, (y0 + y2) / 2, Math.hypot(x1 - x0, y1 - y0) / 2, Math.hypot(x2 - x1, y2 - y1) / 2, Math.atan2(y1 - y0, x1 - x0)); } else if (kind >= 20) barrier(kind, p); else roads.push([kind, deck ? p : folds(p), deck, p]); yield; back(); }
    const crowd = Math.min(1, nh / 8 / 260) * (Math.hypot(ox - 300, oy - 300) < 5000 ? 1 : .45);        // people: where buildings stand close together, most of all in the middle of town
    for (let i = o + np + nt, e = i + nh; i < e; i += 8) if (q[i] & 4096) { const b = q[i + 4] / 50, a = q[i + 3] / 50, t = q[i + 5] / 1e4, s = q[i] & 2048 ? 1 : -1, d = s * (b / 2 + 5.4); patch(50, q[i + 1] / 50 - Math.sin(t) * d, q[i + 2] / 50 + Math.cos(t) * d, a / 2 - .15, 5.2, t); }
    yield; roads.sort((a, b) => b[0] - a[0]);
    for (const [kind, p, deck, raw] of roads) { if (kind < 6) ribbon(0, 20, HALF[kind] + 2.1, p, deck, !deck); const len = ribbon(1, kind, HALF[kind], p, deck, kind !== 6 && !deck); if ((kind < 6 || kind === 7) && !deck) yield* along(kind, raw, len, crowd); yield; }
    for (let e = o + np; o < e; o += 5) { const kind = q[o], x = q[o + 1] / 50, y = q[o + 2] / 50, turn = q[o + 3] / 1e4, size = q[o + 4], h = hash(q[o + 1], q[o + 2]);
      if (kind === 7) { const w = size / 20, t = RI[2], c2 = Math.cos(turn), s2 = Math.sin(turn); t.room(6 * 20); for (let v = -w + .5; v < w - .3; v += 1.2) { const a = [[-1.3, v], [1.3, v], [1.3, v + .6], [-1.3, v + .6]].map(([u, z]) => rv(x + u * c2 - z * s2, y + u * s2 + z * c2, 0, 0, 1, 40, 0)); t.a.set([a[0], a[1], a[2], a[0], a[2], a[3]], t.n); t.n += 6; } out.things++; }
      else if (THING[kind]) { gz = land(x + ox, y + oy); lift = 0; place(x, y, turn); THING[kind](h, size); out.things++; } if ((o & 15) === 0) yield; }
    for (let e = o + nt; o < e; o += 2) { tree(q[o] / 50, q[o + 1] / 50); out.things++; if ((o & 15) === 0) yield; }
    for (let e = o + nh; o < e; o += 8) { roof(q, o); out.things++; if ((o & 63) === 0) yield; }
    const far = m => { m.position.set(ox, 0, -oy); m.updateMatrix(); m.matrixAutoUpdate = false; m.matrixWorld.copy(m.matrix); scene.add(m); return m; };
    const tidy = (geo, list, room) => { let n = 0; for (const b of list) n += b.n; const Ix = room > 65535 ? Uint32Array : Uint16Array, ix = new Ix(n); n = 0; const ends = []; for (const b of list) { ix.set(b.a.subarray(0, b.n), n); n += b.n; ends.push(n); } geo.setIndex(new THREE.BufferAttribute(ix, 1)); return ends; };
    const attr = (geo, name, b, k, norm) => { const at2 = new THREE.BufferAttribute(b.take(), k, norm); geo.setAttribute(name, at2); };
    const g0 = land(ox, oy), sphere = geo => { geo.boundingBox = null; geo.boundingSphere = new THREE.Sphere(new V3(0, g0 * U.vex.value + 10, 0), 240 + 12 * U.vex.value); };
    if (A.n) { const geo = new THREE.BufferGeometry(); attr(geo, 'a', A, 4); attr(geo, 'b', B, 2); attr(geo, 'c', C, 4, true); out.n = tidy(geo, [IX[3], IX[2], IX[1], IX[0]], A.n / 4); sphere(geo); out.s = far(new THREE.Mesh(geo, solid)); out.s.renderOrder = 7.5; out.m.push(out.s); yield; }
    if (RA.n) { const geo = new THREE.BufferGeometry(); attr(geo, 'a', RA, 4); attr(geo, 'b', RB, 4); const e = tidy(geo, RI, RA.n / 4); sphere(geo); geo.addGroup(0, e[0], 0); const geo2 = geo.clone(); geo2.clearGroups();
      for (const [k, start, n] of [[0, 0, e[0]], [1, e[0], e[2] - e[0]]]) if (n) for (const mt of PAVE) { const g = new THREE.BufferGeometry(); g.setAttribute('a', geo.attributes.a); g.setAttribute('b', geo.attributes.b); g.setIndex(geo.index); g.boundingSphere = geo.boundingSphere; g.setDrawRange(start, n); const m = far(new THREE.Mesh(g, mt)); m.renderOrder = 3.1 + k * .1; out.m.push(m); } }
    out.g0 = g0; return out;
  }
  const drop = c => { for (const m of c.m || []) { scene.remove(m); m.geometry.dispose(); } };
  async function pull(n) { loading = true; await fetchFile(n); const f = window.DETAIL && window.DETAIL[n]; if (f) { files.set(n, { at: f.at, d: new Int16Array(Uint8Array.from(atob(f.b), c => c.charCodeAt(0)).buffer), used: 0 }); delete window.DETAIL[n]; } else files.set(n, null); loading = false; }
  fetchFile('index').then(() => { names = new Set(window.DETAIL_FILES || []); });
  let vexed = 0; const V = new V3();
  return {
    opt, cells, S, budget: 3, count: () => { let n = 0; for (const c of cells.values()) n += c.things || 0; return n; }, busy: () => !!(busy || loading), land,
    update(cam, under) {
      if (!names) return; const k = TubeCity.range, reach = REACH.map(r => r * k), far = Math.max(reach[3], ROAD * k); S.reach.value.set(...reach); S.road.value = ROAD * k;
      const x = cam.position.x, y = -cam.position.z, g = land(x, y) * U.vex.value, up = Math.max(0, cam.position.y - g), on = opt.on && TubeCity.opt.on && under < .98 && up < far; TubeCity.S.treeNear.value += ((on ? reach[2] : 0) - TubeCity.S.treeNear.value) * .1; let best = null, bd = 1e9;
      if (on) {
        const i0 = Math.floor(x / CELL), j0 = Math.floor(y / CELL), n = Math.ceil(far / CELL) + 1;
        for (let i = i0 - n; i <= i0 + n; i++) for (let j = j0 - n; j <= j0 + n; j++) {
          const d = Math.hypot((i + .5) * CELL - x, (j + .5) * CELL - y, up) - 170; if (d > far || d >= bd || cells.has(i + ',' + j)) continue; const f = `${Math.floor(i / TILE)}_${Math.floor(j / TILE)}`; if (!names.has(f)) continue; best = [i, j, f]; bd = d;
        }
        if (best && !busy) { const f = files.get(best[2]); if (f) busy = { key: best[0] + ',' + best[1], x: (best[0] + .5) * CELL, y: (best[1] + .5) * CELL, run: build(best[0], best[1], f) }; else if (f === undefined && !loading) pull(best[2]); else if (f === null) cells.set(best[0] + ',' + best[1], { m: [], x: 1e9, y: 0 }); }
      }
      if (busy) { const t = performance.now(); let r; do r = busy.run.next(); while (!r.done && performance.now() - t < TubeDetail.budget); if (r.done) { cells.set(busy.key, { ...r.value, x: busy.x, y: busy.y }); busy = null; } }
      const moved = vexed !== U.vex.value; vexed = U.vex.value;
      for (const [key, c] of cells) {
        const d = Math.max(0, Math.hypot(c.x - x, c.y - y) - 180), full = Math.hypot(d, Math.max(0, up - 60)); if (d > far * 1.35 + 200) { drop(c); cells.delete(key); continue; }
        if (moved && c.m.length) for (const m of c.m) { const s = m.geometry.boundingSphere; s.center.y = c.g0 * vexed + 10; s.radius = 240 + 12 * vexed; }
        for (const m of c.m) m.visible = on && full < (m === c.s ? reach[3] : ROAD * k); if (c.s) c.s.geometry.setDrawRange(0, full < reach[0] ? c.n[3] : full < reach[1] ? c.n[2] : full < reach[2] ? c.n[1] : c.n[0]);
      }
      if (files.size > 6) for (const n of files.keys()) { const [i, j] = n.split('_').map(Number), s = CELL * TILE; if (Math.abs((i + .5) * s - x) > s * 1.6 || Math.abs((j + .5) * s - y) > s * 1.6) files.delete(n); }
    }
  };
})();
