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
    hov: { value: new V3(-1, -1, -1) }, hovA: { value: 0 }, sel: { value: new V3(-1, -1, -1) }, selA: { value: 0 }, streets: { value: 1 }
  };
  const FOG = 'uniform vec3 fogc;uniform float fog;vec3 fogged(vec3 c,float d){return mix(c,fogc,1.-exp(-d*d/(fog*fog)));}';
  const SUN = 'const vec3 SUN=vec3(-.52,.62,.58);';
  const scene = new THREE.Scene();
  const add = (geo, mat, order, Kind = THREE.Mesh) => { const m = new Kind(geo, mat); m.frustumCulled = false; m.renderOrder = order; scene.add(m); return m; };
  const buffer = (parts, index) => { const g = new THREE.BufferGeometry(); for (const [n, a, s] of parts) g.setAttribute(n, new THREE.Float32BufferAttribute(a, s)); if (index) g.setIndex(index); return g; };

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
    for (let j = 0; j < T.h - 1; j++) for (let i = 0; i < T.w - 1; i++) if (quad(i, j)) {
      const a = id[j * T.w + i], b = id[j * T.w + i + 1], c = id[(j + 1) * T.w + i], d = id[(j + 1) * T.w + i + 1]; ix.push(a, c, b, b, c, d);
      if (!quad(i, j - 1)) { pt(i, j); pt(i + 1, j); } if (!quad(i, j + 1)) { pt(i, j + 1); pt(i + 1, j + 1); }
      if (!quad(i - 1, j)) { pt(i, j); pt(i, j + 1); } if (!quad(i + 1, j)) { pt(i + 1, j); pt(i + 1, j + 1); }
    }
    surface = add(buffer([['position', p, 3], ['slope', sl, 2]], ix), new THREE.ShaderMaterial({
      uniforms: U, transparent: true, depthWrite: false, side: THREE.DoubleSide, extensions: { derivatives: true },
      vertexShader: 'uniform float vex;attribute vec2 slope;varying vec3 wp,n;void main(){n=vec3(-slope.x*vex,1.,-slope.y*vex);wp=vec3(position.x,position.y*vex,position.z);gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);}',
      fragmentShader: `uniform float under,streets;varying vec3 wp,n;${FOG}${SUN}
float grid(vec2 p,float w){vec2 f=fwidth(p)+1e-5,g=abs(fract(p-.5)-.5)/f;return (1.-smoothstep(w,w+1.,min(g.x,g.y)))*(1.-smoothstep(.1,.35,max(f.x,f.y)));}
void main(){float d=distance(wp,cameraPosition);vec3 N=normalize(n);bool above=dot(N,cameraPosition-wp)>0.;
float g=max(grid(wp.xz/100.,.1)*.3,grid(wp.xz/500.,.5)*.6)*streets,l=dot(N,normalize(SUN));
vec3 c;float a;
if(above){c=mix(vec3(.55,.46,.33),vec3(1.,.90,.66),clamp(l*1.15,0.,1.));c=mix(c,vec3(.98,.95,.84),smoothstep(60.,150.,wp.y*.25)*.4);c=mix(c,vec3(.42,.33,.2),g);a=mix(.30,.62,g);
 float s=pow(1.-abs(dot(N,normalize(cameraPosition-wp))),3.);a=mix(a,.75,s*.55);}
else{float lamp=exp(-d/420.);c=vec3(.36,.245,.165)*(.75+.5*l)+vec3(.30,.19,.11)*lamp;c=mix(c,vec3(.16,.095,.055),g);a=.86;}
gl_FragColor=vec4(fogged(c,d),a*smoothstep(1.,25.,d));}` }), 1);
    const line = (col, dark, alpha, key) => new THREE.ShaderMaterial({
      uniforms: { ...U, col: { value: new THREE.Color(col) }, dark: { value: new THREE.Color(dark) }, alpha: { value: alpha } }, transparent: true, depthWrite: false,
      vertexShader: 'uniform float vex;varying vec3 wp;void main(){wp=vec3(position.x,position.y*vex,position.z);gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);}',
      fragmentShader: `uniform vec3 col,dark;uniform float alpha,under;varying vec3 wp;${FOG}void main(){float d=distance(wp,cameraPosition);gl_FragColor=vec4(fogged(mix(col,dark,under),d),alpha*smoothstep(2.,60.,d)${key ? `*(1.-smoothstep(${key}.,${key * 2}.,d))` : ''});}` });
    edges = add(buffer([['position', e, 3]]), line('#5b4630', '#8a6444', .9), 3, THREE.LineSegments);
    const q = [], v = (x, y) => q.push(x, ground(x, y) + .6, -y);
    for (const s of D.streets) for (let i = 2; i < s.length; i += 2) { v(s[i - 2], s[i - 1]); v(s[i], s[i + 1]); }
    streets = add(buffer([['position', q, 3]]), line('#fffdf6', '#a07a58', .8, 9000), 3, THREE.LineSegments);
  }

  /* ---- the Thames ---- */
  {
    const p = D.river[0].map((v, i) => i % 3 === 2 ? 0 : v), out = []; for (let i = 0; i < p.length; i += 3) out.push(p[i], D.river[0][i + 2] + 1.5, -p[i + 1]);
    add(buffer([['position', out, 3]], D.river[1]), new THREE.ShaderMaterial({
      uniforms: U, transparent: true, depthWrite: false, side: THREE.DoubleSide,
      vertexShader: 'uniform float vex;varying vec3 wp;void main(){wp=vec3(position.x,position.y*vex,position.z);gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);}',
      fragmentShader: `uniform float time,under;varying vec3 wp;${FOG}${SUN}
void main(){vec3 v=cameraPosition-wp;float d=length(v);v/=d;vec2 p=wp.xz;float f=1.-smoothstep(300.,3500.,d);
vec2 w=vec2(sin(p.x*.11+p.y*.05+time*1.3)+sin(p.x*.031-p.y*.083-time*.8)+.6*sin(p.x*.27+p.y*.21+time*2.1),cos(p.y*.12-p.x*.04+time*1.1)+cos(p.y*.037+p.x*.071+time*.7)+.6*cos(p.y*.25-p.x*.23-time*1.9))*.05*f;
vec3 n=normalize(vec3(w.x,1.,w.y));vec3 c;float a;
if(v.y>0.){float fr=pow(1.-max(dot(n,v),0.),4.);c=mix(vec3(.09,.42,.62),vec3(.72,.87,.95),fr*.85);c+=vec3(1.,.93,.75)*pow(max(dot(reflect(-v,n),normalize(SUN)),0.),90.)*.8;a=mix(.74,.95,fr);}
else{c=vec3(.10,.36,.50)+(w.x+w.y)*.7;a=.88;}
gl_FragColor=vec4(fogged(c,d),a*smoothstep(2.,30.,d));}` }), 2);
  }

  /* ---- tunnels ---- */
  const chains = [];                                                // centre lines kept for aiming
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
      const near = ls.flatMap(l => stations[l] || []), r = ls.some(l => SUB.includes(D.lines[l][0])) ? 2.5 : 1.9, C = new Float32Array(Q.length * 4), box = [1e9, -1e9, 1e9, -1e9]; let along = 0;
      const ring = Q.map((p, i) => {
        const a = Q[Math.max(0, i - 1)], b = Q[Math.min(Q.length - 1, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1; if (i) along += Math.hypot(p[0] - Q[i - 1][0], p[1] - Q[i - 1][1]);
        const st = cls === 'U' && near.some(q => Math.abs(q[0] - p[0]) < 75 && Math.hypot(q[0] - p[0], q[1] - p[1]) < 75 && Math.abs(q[2] + RAIL - p[2]) < 6) ? 1 : 0;
        C.set([p[0], p[2], -p[1], st], i * 4); box[0] = Math.min(box[0], p[0]); box[1] = Math.max(box[1], p[0]); box[2] = Math.min(box[2], -p[1]); box[3] = Math.max(box[3], -p[1]);
        return [p[0], p[2], -p[1], (b[0] - a[0]) / l, -(b[1] - a[1]) / l, along, st];
      });
      chains.push({ ls, r, p: C, x: (box[0] + box[1]) / 2, z: (box[2] + box[3]) / 2, R: Math.hypot(box[1] - box[0], box[3] - box[2]) / 2 });
      for (let s = 0; s < ring.length - 1; s += 60) {                // pieces go into 5 km tiles so off-screen ones are skipped
        const part = ring.slice(s, s + 61), m = part[part.length >> 1], key = Math.floor(m[0] / 5000) + ',' + Math.floor(m[2] / 5000);
        if (!tiles.has(key)) tiles.set(key, { pos: [], dir: [], tube: [], ids: [], kind: [], ix: [], b: [1e9, -1e9, 1e9, -1e9] });
        const t = tiles.get(key); let base = t.pos.length / 3;
        part.forEach((q, i) => {
          for (let k = 0; k <= SIDES; k++) { t.pos.push(q[0], q[1], q[2]); t.dir.push(q[3], q[4]); t.tube.push(k / SIDES, q[5]); t.ids.push(ls[0], ls[1 % ls.length], ls[2 % ls.length]); t.kind.push(cls === 'U' ? 1 : 0, r, q[6]); }
          if (i) for (let k = 0; k < SIDES; k++) { const n = SIDES + 1, v = base + i * n + k; t.ix.push(v - n, v, v - n + 1, v, v + 1, v - n + 1); }
          t.b = [Math.min(t.b[0], q[0]), Math.max(t.b[1], q[0]), Math.min(t.b[2], q[2]), Math.max(t.b[3], q[2])];
        });
      }
    }
    const mat = new THREE.ShaderMaterial({
      uniforms: U, side: THREE.DoubleSide, extensions: { derivatives: true },
      vertexShader: `uniform float vex,hovA,selA;uniform vec3 hov,sel,pal[${D.lines.length}];attribute vec2 dir,tube;attribute vec3 ids,kind;
varying vec3 a0,a1,a2,wp,nn;varying float an,al,ug,st,glow,dim;
float one(float a,vec3 v){return step(min(abs(a-v.x),min(abs(a-v.y),abs(a-v.z))),.5);}
float among(vec3 v){return max(one(ids.x,v),max(one(ids.y,v),one(ids.z,v)));}
void main(){a0=pal[int(ids.x+.5)];a1=pal[int(ids.y+.5)];a2=pal[int(ids.z+.5)];an=tube.x;al=tube.y;ug=kind.x;st=kind.z;
glow=among(hov)*hovA;dim=(1.-among(sel))*selA;
vec3 c=vec3(position.x,position.y*vex,position.z);float d=distance(c,cameraPosition),t=tube.x*6.2831853;
float r=max(kind.y+kind.z*1.3,d*.0021*(1.+glow*.45)*(1.-dim*.45));
nn=vec3(-dir.y,0.,dir.x)*cos(t)+vec3(0.,sin(t),0.);vec3 o=nn*r;if(kind.x<.5)o.y=o.y*.2-kind.y*.7;
wp=c+o;gl_Position=projectionMatrix*viewMatrix*vec4(wp,1.);}`,
      fragmentShader: `uniform float under;varying vec3 a0,a1,a2,wp,nn;varying float an,al,ug,st,glow,dim;${FOG}${SUN}
float line(float x,float w){float f=fwidth(x)+1e-5;return (1.-smoothstep(w,w+f,abs(x)))*clamp(w*2./f,0.,1.);}
void main(){vec3 V=cameraPosition-wp;float d=length(V);V/=d;vec3 N=normalize(nn);bool inside=dot(N,V)<0.;
float k=fract(an*2.)*3.;vec3 c=k<1.?a0:k<2.?a1:a2;float lum=dot(c,vec3(.3,.59,.11)),black=step(lum,.12);
c=mix(c,mix(vec3(.10,.105,.12),vec3(.33,.325,.34),under),black);
c=mix(c,mix(vec3(.70,.68,.63),vec3(.24,.19,.16),under),dim*.88);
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
gl_FragColor=vec4(fogged(o,d*(1.-glow*.35)),1.);}` });
    for (const t of tiles.values()) {
      const g = buffer([['position', t.pos, 3], ['dir', t.dir, 2], ['tube', t.tube, 2], ['ids', t.ids, 3], ['kind', t.kind, 3]], t.ix), hx = (t.b[1] - t.b[0]) / 2, hz = (t.b[3] - t.b[2]) / 2;
      g.boundingSphere = new THREE.Sphere(new V3(t.b[0] + hx, 450, t.b[2] + hz), Math.hypot(hx, hz, 900) + 150); add(g, mat, 0).frustumCulled = true;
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
    add(buffer([['position', p, 3], ['li', own, 1]]), new THREE.ShaderMaterial({
      uniforms: U, transparent: true,
      vertexShader: 'uniform float vex,px,selA;uniform vec3 sel;attribute float li;varying float d,off;void main(){vec3 w=vec3(position.x,position.y*vex,position.z);d=distance(w,cameraPosition);off=step(.5,min(abs(li-sel.x),min(abs(li-sel.y),abs(li-sel.z))))*selA;gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);gl_Position.z-=.0007*gl_Position.w;gl_PointSize=px*smoothstep(70.,190.,d)*clamp(56000./d,4.,17.)*(1.-off*.5);}',
      fragmentShader: `varying float d,off;${FOG}void main(){float r=length(gl_PointCoord-.5)*2.;if(r>1.)discard;gl_FragColor=vec4(fogged(mix(vec3(1.),mix(vec3(.05),vec3(.45),off),smoothstep(.55,.66,r)),d*.6),1.-smoothstep(.9,1.,r));}` }), 5, THREE.Points);
    add(buffer([['position', s, 3]]), new THREE.ShaderMaterial({
      uniforms: U, transparent: true, depthWrite: false,
      vertexShader: 'uniform float vex;varying float d;void main(){vec3 w=vec3(position.x,position.y*vex,position.z);d=distance(w,cameraPosition);gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);}',
      fragmentShader: `uniform float under;varying float d;${FOG}void main(){gl_FragColor=vec4(fogged(mix(vec3(.08),vec3(.95,.85,.72),under),d),.65);}` }), 4, THREE.LineSegments);
  }

  /* ---- landmarks, simplified but at their real heights ---- */
  const marks = new THREE.Group(), markList = [];
  {
    const mat = new THREE.ShaderMaterial({
      uniforms: { ...U, tint: { value: new THREE.Color('#f7f1e4') } }, side: THREE.DoubleSide,
      vertexShader: 'varying vec3 wp,n;void main(){vec4 w=modelMatrix*vec4(position,1.);wp=w.xyz;n=normalize(mat3(modelMatrix)*normal);gl_Position=projectionMatrix*viewMatrix*w;}',
      fragmentShader: `uniform vec3 tint;varying vec3 wp,n;${FOG}${SUN}void main(){float d=distance(wp,cameraPosition);gl_FragColor=vec4(fogged(tint*(.60+.44*max(dot(normalize(n),normalize(SUN)),0.)),d),1.);}` });
    const box = (w, h, d, x = 0, y = 0, z = 0) => new THREE.BoxGeometry(w, h, d).translate(x, y + h / 2, z), cyl = (a, b, h, x = 0, y = 0, z = 0, n = 20) => new THREE.CylinderGeometry(a, b, h, n).translate(x, y + h / 2, z);
    const make = {
      'The Shard': () => [cyl(3, 38, 310, 0, 0, 0, 4)],
      "St Paul's Cathedral": () => [box(75, 34, 36), box(150, 30, 38, 10), cyl(18, 18, 26, 0, 34), new THREE.SphereGeometry(18, 20, 10, 0, 7, 0, Math.PI / 2).translate(0, 60, 0), cyl(1, 4, 33, 0, 78)],
      'Elizabeth Tower': () => [box(12, 62, 12), box(14.5, 13, 14.5, 0, 56), cyl(0, 10, 27, 0, 69, 0, 4)],
      'London Eye': () => [new THREE.TorusGeometry(60, 2.2, 8, 48).rotateY(1.2).translate(0, 74, 0), cyl(1.5, 3, 74, 14), cyl(1.5, 3, 74, -4)],
      'BT Tower': () => [cyl(8, 8, 110), cyl(12, 12, 38, 0, 110), cyl(6, 6, 18, 0, 148), cyl(1, 2, 11, 0, 166)],
      'One Canada Square': () => [box(56, 205, 56), cyl(0, 40, 30, 0, 205, 0, 4)],
      'Wembley Stadium': () => [new THREE.CylinderGeometry(140, 125, 45, 36, 1, true).translate(0, 22, 0), new THREE.TorusGeometry(1, .022, 8, 40, Math.PI).scale(157, 133, 157)],
      "Nelson's Column": () => [box(9, 6, 9), cyl(2, 2.4, 40, 0, 6), cyl(1, 1.3, 6, 0, 46)],
      'Battersea Power Station': () => [box(150, 45, 70), ...[-65, 65].flatMap(x => [-26, 26].map(z => cyl(4, 5, 64, x, 45, z)))],
      'Tower Bridge': () => [-41, 41].flatMap(z => [box(18, 50, 18, 0, 0, z), cyl(0, 12, 15, 0, 50, z, 4)]).concat(box(12, 3, 270, 0, 9), box(4, 3, 66, 0, 40))
    };
    for (const [name, x, y, h] of D.marks) {
      const o = new THREE.Group(); for (const g of make[name]()) { const m = new THREE.Mesh(g, mat); o.add(m); }
      if (name === 'Tower Bridge') o.rotation.y = .35; o.position.set(x, ground(x, y), -y); marks.add(o); markList.push({ name, x, y, top: ground(x, y) + h, h, mark: true });
    }
    scene.add(marks);
  }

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
    D, T, U, scene, ground, chains, stations, markList, RAIL, clamp, mix,
    show(k, on) { if (k === 'streets') { streets.visible = on; U.streets.value = on ? 1 : 0; } if (k === 'marks') marks.visible = on; },
    update(under) { U.fogc.value.copy(DAY).lerp(CLAY, under); U.fog.value = mix(15000, 5200, under); for (const o of marks.children) { const w = Math.sqrt(U.vex.value); o.scale.set(w, U.vex.value, w); o.position.y = ground(o.position.x, -o.position.z) * U.vex.value; } }
  };
})();
