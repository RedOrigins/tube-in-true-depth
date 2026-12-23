"""Build one section of the city above ground: surface/s<N>.js.

usage: python3 tools/surface.py <section 1-8> <dir with bld.pq part.pq infra.pq use.pq land.pq water.pq (Overture Maps extracts)>

Every section gets its real buildings (ordinary ones merged into street blocks), bridges, parks, lakes and trees. Landmarks are refined in tools/sections/s<N>.py and s<N>_<subject>.py (everything optional):
  PICK    = {"building name or overture id": {"color": 3, "height": 87, "roof": 2, "rh": 10, "parts": False}}   real outlines to correct; detailed 3D parts are used when there are any
  SKIP    = ["name or id", ...]        drop a building, a single part or a bridge
  RECOLOR = {"overture id of a part": 7}
  LABELS  = [["Name", x, y, height]]   names shown in the page
  def build(c): ...                    hand-made solids with the helpers on class Shape below

Local metres: x east, y north of OSGB 530200,180400. Heights are metres above the ground (or above sea level when gz=0 is given).
Everything is drawn at true proportions; only the ground beneath follows the page's height stretch.
Hand-made solids, landmark parts and bridges are seen from afar; other buildings under 32 m fade out by about 5 km.
Roofs: 0 flat, 1 pyramid, 2 dome, 3 ridge (four-cornered outlines only).
"""
import base64, glob, json, math, os, re, runpy, struct, sys, zlib
import numpy as np, pyarrow.compute as pc, pyarrow.parquet as pq, shapely
from pyproj import Transformer
from shapely.geometry import Polygon

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
CENTRE = (-7000, 9000, -4500, 5500); SPLIT = (0, 600)
NAMES = {1: 'West End and Camden', 2: 'City and East End', 3: 'Westminster to Battersea', 4: 'South Bank to Docklands', 5: 'North west', 6: 'North east', 7: 'South west', 8: 'South east'}
# palette: 0 brick 1 stone 2 render 3 glass 4 dark glass 5 concrete 6 slate roof 7 lead/copper 8 steel 9 white 10 red brick 11 gold 12 blue 13 green 14 bridge stone 15 brown brick
PALETTE = ['#b98d6b', '#e3d6bb', '#efe8da', '#9fc0d2', '#6d8ea6', '#c3bfb7', '#7d8289', '#9db3ab', '#a9b4bd', '#f7f5ef', '#b5674f', '#d8b04a', '#7fa9d0', '#8aa777', '#cfc3a9', '#9a7a62']


def section_of(x, y):
    """1-4 inside the central rectangle, 5-8 outside; both split west/east at x=0 and north/south at y=600."""
    q = (x >= SPLIT[0]).astype(int) + 2 * (y < SPLIT[1])
    c = (x >= CENTRE[0]) & (x < CENTRE[1]) & (y >= CENTRE[2]) & (y < CENTRE[3])
    return np.where(c, 1, 5) + q




class Shape:
    """Helpers for hand-made solids. gz: height of the base above sea level; by default the ground at the first point."""
    def __init__(self, solids, ground): self.s, self.g = solids, ground
    def base(self, x, y, gz): return float(np.nan_to_num(self.g(x, y))) if gz is None else gz
    def prism(self, ring, lo, h, color=1, roof=0, rh=0, gz=None, holes=()):
        """upright solid on an outline [[x, y], ...] from lo to h; with a roof, its top rh metres are the roof"""
        q = shapely.geometry.polygon.orient(Polygon(ring), 1); r = np.array(q.exterior.coords)[:-1]; self.s.append((r, [np.array(o, float) for o in holes], lo, h, roof | 32, rh, color, self.base(*r[0], gz)))
    def box(self, x, y, w, d, lo, h, color=1, turn=0, **k):
        """w by d box centred on x, y, turned anticlockwise by degrees"""
        a = math.radians(turn); c, s = math.cos(a), math.sin(a); self.prism([(x + u * w / 2 * c - v * d / 2 * s, y + u * w / 2 * s + v * d / 2 * c) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))], lo, h, color, **k)
    def drum(self, x, y, r, lo, h, color=1, n=20, **k): self.prism([(x + r * math.cos(i * 2 * math.pi / n), y + r * math.sin(i * 2 * math.pi / n)) for i in range(n)], lo, h, color, **k)
    def beam(self, a, b, t, color=8, gz=None):
        """straight bar of thickness t from a=(x, y, height) to b=(x, y, height), at any slope"""
        self.s.append((np.array([a[:2], b[:2]], float), [], a[2], b[2], 36, t, color, self.base(a[0], a[1], gz)))
    def path(self, pts, t, color=8, gz=None):
        gz = self.base(pts[0][0], pts[0][1], gz)
        for a, b in zip(pts, pts[1:]): self.beam(a, b, t, color, gz)
    def curve(self, a, b, mid, t, color=8, gz=None, n=12):
        """parabola from a to b passing the height mid half way: cables (mid low) and arches (mid high)"""
        m = lambda f: (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] * (1 - f) + b[2] * f + 4 * f * (1 - f) * (mid - (a[2] + b[2]) / 2)); pts = [m(i / n) for i in range(n + 1)]; self.path(pts, t, color, gz); return pts
    def hangers(self, pts, deck, t=.4, color=8, gz=None):
        for x, y, z in pts[1:-1]: self.beam((x, y, deck), (x, y, z), t, color, gz)
    def wheel(self, x, y, z, r, turn, t=1.5, color=9, spokes=16, gz=None, n=40):
        """upright ring centred at height z, its plane facing the bearing turn"""
        a = math.radians(turn); p = lambda i, k: (x + r * math.cos(i * 2 * math.pi / k) * math.cos(a), y + r * math.cos(i * 2 * math.pi / k) * math.sin(a), z + r * math.sin(i * 2 * math.pi / k)); gz = self.base(x, y, gz); self.path([p(i, n) for i in range(n + 1)], t, color, gz)
        for i in range(spokes): self.beam((x, y, z), p(i, spokes), .35, color, gz)


def main(n, data):
    p = f'{HERE}/sections/s{n}.py'; cfg = runpy.run_path(p) if os.path.exists(p) else {}; builds = [cfg['build']] if 'build' in cfg else []
    for p in sorted(glob.glob(f'{HERE}/sections/s{n}_*.py')):                                  # big single subjects have files of their own, such as s1_euston.py
        more = runpy.run_path(p); builds += [more['build']] if 'build' in more else []
        for k, new in (('PICK', dict), ('RECOLOR', dict), ('SKIP', list), ('LABELS', list), ('GRASS', list)): old = cfg.get(k) or new(); cfg[k] = {**old, **more.get(k, {})} if new is dict else list(old) + list(more.get(k, []))
    pick, skip, recolor, centre = cfg.get('PICK', {}), set(cfg.get('SKIP', [])), cfg.get('RECOLOR', {}), n <= 4; n_trees = cfg.get('TREES', 6000 if centre else 3500)
    min_area, single_area, single_h, track_m = (60, 700, 24, None) if centre else (250, 1800, 30, 700)            # outside the centre only what is near the track, large or tall
    tf = Transformer.from_crs(4326, 27700, always_xy=True)

    def local(g):
        def f(a):
            x, y = tf.transform(a[:, 0], a[:, 1]); return np.column_stack([x - 530200, y - 180400])
        return shapely.transform(shapely.force_2d(g), f)

    # the page's own ground, so everything sits on it
    src = open(ROOT + '/data.js').read(); T = json.loads(re.search(r'"terrain":(\{.*?\})', src).group(1)); H = np.frombuffer(base64.b64decode(T['b']), '<i2').reshape(T['h'], T['w'])
    def ground(x, y):
        c, r = np.clip((np.asarray(x) - T['x0']) / 100, 0, T['w'] - 1.001), np.clip((T['y1'] - np.asarray(y)) / 100, 0, T['h'] - 1.001); i, j = c.astype(int), r.astype(int); u, v = c - i, r - j
        a = (H[j, i] * (1 - u) + H[j, i + 1] * u) * (1 - v) + (H[j + 1, i] * (1 - u) + H[j + 1, i + 1] * u) * v; ok = np.minimum(np.minimum(H[j, i], H[j, i + 1]), np.minimum(H[j + 1, i], H[j + 1, i + 1])) > -32768
        return np.where(ok, a / 10, np.nan)

    track = None
    if track_m:
        ways = json.loads('[' + re.search(r'"ways":\[\n(.*?)\n?\],\n"', src, re.S).group(1) + ']'); lines = np.array([shapely.LineString(np.array(w[2]).reshape(-1, 3)[:, :2]) for w in ways if len(w[2]) >= 6]); core = shapely.box(CENTRE[0], CENTRE[2], CENTRE[1], CENTRE[3])
        def track(p, ids):                           # everything close to the track or the centre, then fewer and fewer, so the city thins out instead of ending at a line
            out = np.zeros(len(p), bool); luck = np.array([zlib.crc32(i.encode()) // 7 % 100 for i in ids])
            for far, share in ((0, 100), (300, 82), (600, 64), (900, 47), (1200, 32), (1500, 18), (1800, 8)): zone = shapely.union(shapely.union_all(shapely.buffer(lines, track_m + far * .6, quad_segs=2)), core.buffer(900 + far)); shapely.prepare(zone); out |= shapely.contains(zone, p) & (luck < share)
            return out

    def load(name, every=False):
        """rows of this section with local geometry"""
        own = f'{data}/{name}_s{n}.pq'; t = pq.read_table(own if os.path.exists(own) and not every else f'{data}/{name}.pq')
        g = shapely.from_wkb(t['geometry'].to_numpy(zero_copy_only=False)); c = shapely.centroid(g); x, y = tf.transform(shapely.get_x(c), shapely.get_y(c)); x -= 530200; y -= 180400
        m = np.full(len(g), True) if every else (section_of(x, y) == n) & np.isfinite(ground(x, y)); t, g = t.filter(m), g[m]
        g = local(g)
        if name == 'bld' and not centre: b = shapely.bounds(g); m = np.isfinite(ground(b[:, 0], b[:, 1]) + ground(b[:, 0], b[:, 3]) + ground(b[:, 2], b[:, 1]) + ground(b[:, 2], b[:, 3])); t, g = t.filter(m), g[m]      # nothing hangs over the edge of the land
        return t.drop(['geometry']).to_pylist(), g

    tracks = shapely.STRtree([g for r, g in zip(*load('rail', every=True)) if r['class'] in ('standard_gauge', 'subway', 'light_rail') and not any('is_tunnel' in v['values'] for v in r['rail_flags'] or [])])
    def along(g): k = tracks.query(g, predicate='intersects'); return shapely.length(shapely.intersection(tracks.geometries[k], g)).sum() if len(k) else 0        # metres of open track on it
    tube = [np.array(w[2]).reshape(-1, 3) for w in json.loads('[' + re.search(r'"ways":\[\n(.*?)\n?\],\n"', src, re.S).group(1) + ']') if w[0] != 'U']; tube = [(shapely.LineString(p[:, :2]), p) for p in tube if len(p) > 1]
    solids = []                                     # (ring, holes, min height, height, roof, roof height, colour, ground z)
    title = lambda r: (r.get('names') or {}).get('primary') or ''
    seed = lambda s: zlib.crc32(s.encode())
    def tone(r, h, area):
        k = seed(r['id']) % 100; c = r.get('class') or ''
        if r.get('subtype') == 'religious' or c in ('church', 'cathedral', 'chapel'): return 1
        if h > 45: return 3 if k < 55 else 4 if k < 80 else 5
        if area > 3000: return 5 if k < 45 else 2 if k < 75 else 8
        return [0, 1, 2, 15, 10, 1][k % 6]
    def height(r, area):
        if r.get('height'): return float(r['height'])
        if r.get('num_floors'): return r['num_floors'] * 3.3 + 1
        return None
    def css(c):
        try: v = np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], float)
        except Exception: return None
        return int(np.argmin([((v - [int(q[i:i + 2], 16) for i in (1, 3, 5)]) ** 2).sum() for q in PALETTE]))
    ROOF = {'pyramidal': 1, 'dome': 2, 'onion': 2, 'gabled': 3, 'hipped': 3, 'round': 3, 'half_hipped': 3, 'gambrel': 3, 'mansard': 0, 'skillion': 0}
    def put(g, lo, h, roof, rh, col, gz=None, tol=.8, far=0):
        for q in shapely.get_parts(g):
            if q.geom_type != 'Polygon' or q.area < 4: continue
            q = shapely.simplify(q, tol if q.area > 60 else .25)
            if q.is_empty or q.geom_type != 'Polygon' or len(q.exterior.coords) < 4: continue
            ring = np.array(shapely.geometry.polygon.orient(q, 1).exterior.coords)[:-1]
            z = gz if gz is not None else float(np.nanmin(np.append(ground(ring[:, 0], ring[:, 1]), ground(q.centroid.x, q.centroid.y))))
            if not math.isfinite(z): continue
            holes = [np.array(i.coords)[:-1] for i in q.interiors if Polygon(i).area > 250][:4]
            solids.append((ring, holes, lo, max(h, lo + .5), roof | far, rh, col, z))

    # --- landmarks first: detailed parts replace a building's outline when there are any
    W = list(zip(*load('water', every=True))); line = shapely.buffer(shapely.union_all([g for r, g in W if 'River Thames' in title(r) and 'LineString' in g.geom_type]), 5); thames = shapely.union_all([g for r, g in W if r['class'] == 'river' and 'Polygon' in g.geom_type and g.area > 3e4 and shapely.intersects(g, line)]); shapely.prepare(thames)
    rows, geo = load('bld'); near = track(shapely.centroid(geo), [r['id'] for r in rows]) if track_m else np.full(len(geo), True); used = set(); info = {}
    for r in rows:
        f = pick.get(r['id'], pick.get(title(r)))
        if f is not None: info[r['id']] = f; used.update({r['id'], title(r)} & set(pick))
    gone = {r['id'] for r in rows if r['id'] in skip or title(r) in skip}
    has = set(); parts = list(zip(*load('part'))); base = {}
    for r, g in parts:                                # all parts of one building stand on the same level
        c = np.array(g.convex_hull.exterior.coords) if 'Polygon' in g.geom_type else np.zeros((0, 2)); z = ground(c[:, 0], c[:, 1]); z = z[np.isfinite(z)]
        if len(z): base[r['building_id']] = min(base.get(r['building_id'], 1e9), float(z.min()))
    for r, g in parts:
        if r['building_id'] in gone or r['id'] in skip: continue
        f = info.get(r['building_id'], {}); h = height(r, g.area)
        if h is None or f.get('parts') is False: continue
        has.add(r['building_id']); roof = ROOF.get(r['roof_shape'] or '', 0); rh = float(r['roof_height'] or 0) or (min(h - (r['min_height'] or 0), math.sqrt(g.area) * .5) if roof else 0)
        put(g, float(r['min_height'] or 0), h, roof, min(rh, h), recolor.get(r['id'], f.get('color', css(r['facade_color']) if r['facade_color'] else tone(r, h, g.area))), gz=base.get(r['building_id']), tol=.3, far=32)
    # --- other buildings: tall, large or corrected ones singly, the rest merged into street blocks
    low = {}
    for r, g, by in zip(rows, geo, near):
        if r['id'] in has or r['id'] in gone: continue
        if r['id'] not in info and g.area < 1500 and thames.contains(g.centroid): put(g, .1, 3, 0, 0, 9, gz=1.5); continue                      # houseboats and pontoons, afloat
        if r['id'] not in info and r.get('class') != 'train_station' and g.area > 150 and along(g) * 3.5 > g.area * .3: continue                                # railway arches: rails.py draws that viaduct, with the tracks on top
        f = info.get(r['id']); a = g.area; h = (f or {}).get('height') or height(r, a)
        if f is None and not by and a < 2500 and (h or 0) < single_h: continue
        if h is None: h = 6 + (seed(r['id']) % 40) / 10 + min(6, a / 250) if a < 4000 else 11
        if f is not None or a >= single_area or h >= single_h or r['roof_shape'] in ('dome', 'pyramidal'):
            f = f or {}; roof = f.get('roof', ROOF.get(r['roof_shape'] or '', 0)); put(g, float(r['min_height'] or 0), h, roof, f.get('rh', float(r['roof_height'] or 0) or (min(h * .4, 9) if roof else 0)), f.get('color', tone(r, h, a)))
        elif a >= 12: c = g.centroid; low.setdefault((int(c.x // 250), int(c.y // 250), 0 if h < 8 else 1 if h < 12.5 else 2 if h < 18 else 3), []).append((g, h))
    for key, v in low.items():
        m = shapely.buffer(shapely.union_all(shapely.buffer(np.array([g for g, _ in v]), 1.6, join_style='mitre', quad_segs=1)), -1.6, join_style='mitre', quad_segs=1); hh = sum(h * g.area for g, h in v) / sum(g.area for g, _ in v)
        for i, q in enumerate(shapely.get_parts(m)):
            if q.area >= min_area: put(q, 0, hh + ((i * 7) % 5) * .35, 0, 0, [0, 1, 15, 2, 10, 0, 1][(abs(key[0] * 7 + key[1] * 13) + i) % 7], tol=1.6)
    n_build = len(solids)
    if set(pick) - used: print('not found in this section:', sorted(set(pick) - used))

    # --- bridges over the Thames: real deck outlines, level with the banks
    n_bridge = 0
    for r, g in zip(*load('infra')):
        nm = title(r); river = shapely.area(shapely.intersection(g, thames)) > g.area * .3
        if r['id'] in skip or nm in skip or r['class'] in ('pier', 'boardwalk') or 'Polygon' not in g.geom_type or g.area < (150 if centre else 400): continue
        if not river and along(g) > max(12, .35 * shapely.length(g) / 2 - 5): continue                                 # rails.py builds its own viaducts under the railways
        c = np.concatenate([np.array(q.exterior.coords) for q in shapely.get_parts(shapely.segmentize(shapely.buffer(g, 40), 15) if river else g)]); c = c[~shapely.contains_xy(thames, c[:, 0], c[:, 1])]; z = ground(c[:, 0], c[:, 1]); z = z[np.isfinite(z)]
        if not len(z): continue
        z = max(float(np.percentile(z, 85)), 4) if river else float(z.max())                                       # deck level with the banks; a base above 0 keeps city.js from filling it down to the ground
        if river:
            over = [q[shapely.contains_xy(g, q[:, 0], q[:, 1])] for l, q in tube if l.intersects(g) and shapely.length(shapely.intersection(l, g)) > .5 * max(g.bounds[2] - g.bounds[0], g.bounds[3] - g.bounds[1])]; over = [q[:, 2].max() for q in over if len(q)]
            if over: print('carries the Tube:', nm, 'deck', round(z, 1), 'line', round(max(over), 1)); z = max(z, float(max(over)) + .5)
        put(g, .1, 1.6, 0, 0, pick.get(nm, {}).get('color', 14), gz=z, far=32); n_bridge += river
        if river and '-v' in sys.argv: print('bridge', r['id'], nm, 'bounds', [round(v) for v in g.bounds], 'gz', round(z, 1))
    made = len(solids)
    for f in builds: f(Shape(solids, ground))

    # --- green space, water, trees
    areas = {0: [], 1: [], 2: []}                    # 0 grass, 1 wood, 2 water
    def area(kind, g, least, tol):
        for q in shapely.get_parts(shapely.simplify(g, tol)):
            if q.geom_type == 'Polygon' and q.area >= least: areas[kind].append([np.array(q.exterior.coords)[:-1]] + [np.array(i.coords)[:-1] for i in q.interiors if Polygon(i).area > least])
    least, tol = (900, 3) if centre else (12000, 10); parks = []
    for q in cfg.get('GRASS', []): area(0, Polygon(q), 0, .5); parks.append(Polygon(q))
    for r, g in zip(*load('use')):
        if r['class'] in ('farmland', 'meadow', 'pitch') and centre is False and g.area < 40000: continue
        area(0, g, least, tol)
        if r['class'] in ('park', 'cemetery', 'common', 'nature_reserve') and g.area > 4000: parks.append(g)
    rows, geo = load('land'); trees = []; woods = []
    for r, g in zip(rows, geo):
        if g.geom_type == 'Point': trees.append((g.x, g.y))
        elif r['class'] in ('wood', 'forest'): area(1, g, least, tol); woods.append(g)
        else: area(0, g, least, tol)
    lines, canals = [], []                           # canals and small rivers are too narrow for the painted map: ribbons, [half width, x, y, x, y ...]
    for r, g in zip(*load('water')):
        nm = (r['names'] or {}).get('primary') or ''
        if 'Line' in g.geom_type and (r['class'] == 'canal' or r['class'] == 'river' and (not centre or nm == 'Channelsea River')) and 'Tunnel' not in nm and nm not in ('River Fleet', 'River Effra', 'River Tyburn', 'River Westbourne', 'Falcon Brook', 'Black Ditch', 'Hackney Brook'): lines.append((g, 20 if nm == 'Barking Creek' else 6.5 if r['class'] == 'canal' else 8))
        if 'Polygon' not in g.geom_type or shapely.intersection(g, thames).area > g.area * .5: continue
        area(2, g, 600 if centre else 2500, 2 if centre else 3)
    pools = shapely.union_all([Polygon(q[0], q[1:]).buffer(0) for q in areas[2]] + [thames.buffer(5)]) if centre else shapely.union_all([Polygon(q[0], q[1:]).buffer(0).buffer(-14).buffer(16) for q in areas[2]] + [thames.buffer(5)])
    for g, w in lines:
        for q in shapely.get_parts(shapely.simplify(shapely.difference(g, pools), 2)):
            if q.length > 30: canals.append([w] + [round(float(v)) for v in np.array(q.coords)[:, :2].ravel()])
    rng = np.random.default_rng(n); trees = np.array(trees).reshape(-1, 2)
    if len(trees) > n_trees * .6: trees = trees[rng.choice(len(trees), int(n_trees * .6), replace=False)]
    want = n_trees - len(trees); green = [(g, g.area ** .8 * (3 if w else 1)) for w, L in ((0, parks), (1, woods)) for g in L if g.area > 3000]; tot = sum(a for _, a in green) or 1
    if green:
        extra = [];
        for g, a in green:
            k = int(want * a / tot * 1.6) + 1; b = g.bounds; q = np.column_stack([rng.uniform(b[0], b[2], k * 2), rng.uniform(b[1], b[3], k * 2)]); extra.append(q[shapely.contains_xy(g, q[:, 0], q[:, 1])][:k])
        extra = np.concatenate(extra); trees = np.concatenate([trees, extra[rng.permutation(len(extra))[:want]]])
    trees = trees[np.isfinite(ground(trees[:, 0], trees[:, 1]))] if len(trees) else trees
    if len(trees):                                   # none in water, on a building or inside a stadium
        solid = [Polygon(q[0]) for q in solids if len(q[0]) > 2 and q[2] < 3]; wet = [Polygon(v[0], v[1:]) for v in areas[2]] + list(shapely.get_parts(shapely.buffer(thames, 7))); tr = shapely.STRtree(solid + wet); trees = np.delete(trees, np.unique(tr.query(shapely.points(trees), predicate='intersects')[0]), axis=0)

    # --- stretches of the Thames that the page's own river mesh lacks
    river = [[], []]
    if not centre:
        i = src.index('"river":') + 8; (p, ix), _ = json.JSONDecoder().raw_decode(src[i:]); p = np.array(p).reshape(-1, 3)[:, :2]; have = shapely.union_all(shapely.buffer(shapely.polygons(p[np.array(ix).reshape(-1, 3)]), 1)); lost = shapely.difference(thames, have); b = lost.bounds
        gx, gy = np.meshgrid(np.arange(b[0] // 100 * 100 + 25, b[2], 100), np.arange(b[1] // 100 * 100 + 75, b[3], 100)); ok = np.isfinite(ground(gx, gy)) & (section_of(gx, gy) == n); lost = shapely.intersection(lost, shapely.union_all(shapely.box(gx[ok] - 50.5, gy[ok] - 50.5, gx[ok] + 50.5, gy[ok] + 50.5)))
        for q in shapely.get_parts(lost):
            if q.geom_type != 'Polygon' or q.area < 3000: continue
            for t in shapely.get_parts(shapely.constrained_delaunay_triangles(shapely.simplify(q, 2))):
                c = np.array(shapely.geometry.polygon.orient(t, 1).exterior.coords)[:3]; river[1] += [len(river[0]) // 2 + k for k in range(3)]; river[0] += [round(float(v), 1) for v in c.ravel()]

    # --- write: little-endian int16s in base64; positions in fifths of a metre from an origin per solid
    solids.sort(key=lambda s: (s[0][0][0] // 1000, s[0][0][1] // 1000)); b = bytearray()
    for ring, holes, lo, h, roof, rh, col, z in solids:
        rings = [ring] + holes; o = ring[0]; b += struct.pack('<iihhhHBBB', round(o[0] * 10), round(o[1] * 10), round(z * 10), round(lo * 10), round(h * 10), round(rh * 10), roof, col, len(rings))
        for q in rings:
            q = np.clip(np.round((q - o) * 5), -32767, 32767).astype('<i2'); b += struct.pack('<H', len(q)) + q.tobytes()
    enc = lambda v: base64.b64encode(bytes(v)).decode()
    out = dict(name=NAMES[n], solids=enc(b), count=len(solids), river=river, canals=canals, areas={k: [[[round(float(c)) for c in q.ravel()] for q in a] for a in v] for k, v in areas.items()}, labels=cfg.get('LABELS', []), trees=enc(np.round(trees).astype('<i4').tobytes()))
    path = f'{ROOT}/surface/s{n}.js'; open(path, 'w').write(f'(window.CITY=window.CITY||{{}})[{n}]=' + json.dumps(out, separators=(',', ':')) + ';\n')
    print(f'section {n} {NAMES[n]}: {n_build} buildings, {n_bridge} bridge decks, {len(solids) - made} hand-made solids, areas {[len(v) for v in areas.values()]}, trees {len(trees)}, {os.path.getsize(path) / 1e3:.0f} kB')


if __name__ == '__main__': main(int(sys.argv[1]), sys.argv[2])
