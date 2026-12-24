"""Street-level detail: detail/<col>_<row>.js, loaded only near the camera by detail.js.

usage: python3 tools/detail.py streets <dir> <work>        roads, street furniture, walls, hedges and trees of the whole map
       python3 tools/detail.py roofs <1-8> <dir> <work>    the real houses of one section, as roofs for the blocks in surface/s<N>.js
       python3 tools/detail.py pack <work>                 writes the files
<dir> has bld.pq, land.pq, road.pq and furn.pq (tools/fetch_overture.py); <work> is any empty folder.

The map is cut into cells of 250 m; a file holds 16 x 16 of them. Everything is int16, positions in fiftieths of a metre from the middle of the cell:
  r  lines    [class, points, height, x, y, x, y ...]            height: 0 on the ground, else tenths of a metre above sea level (unstretched) of a bridge deck
  p  objects  [class, x, y, turn, size]                          turn in ten-thousandths of a radian, size depends on the class
  t  trees    [x, y]
  h  roofs    [kind (bits: 0-3 shape, 4-6 variety, 7-10 colour, 11-12 garden), x, y, along, across, turn, base, top]       base: tenths above sea level, top: fiftieths above the base
"""
import base64, collections, glob, json, math, os, pickle, re, struct, sys, zlib
import numpy as np, pyarrow.parquet as pq, shapely
from pyproj import Transformer
from shapely.ops import substring

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); CELL, TILE = 250, 16
ROADS = {'motorway': 0, 'trunk': 1, 'primary': 2, 'secondary': 3, 'tertiary': 4, 'residential': 5, 'unclassified': 5, 'living_street': 5, 'service': 6, 'pedestrian': 7, 'footway': 8, 'path': 9, 'cycleway': 8, 'steps': 10, 'track': 9, 'bridleway': 9}
WALLS = {'wall': 20, 'fence': 21, 'hedge': 22, 'retaining_wall': 20, 'guard_rail': 23, 'city_wall': 20}
THINGS = {'street_lamp': 0, 'bench': 1, 'bus_stop': 2, 'waste_basket': 3, 'post_box': 4, 'traffic_signals': 5, 'bollard': 6, 'crossing': 7, 'bicycle_parking': 8, 'gate': 9, 'power_pole': 10, 'utility_pole': 10, 'power_tower': 11, 'information': 12, 'parking_space': 13,
          'recycling': 14, 'charging_station': 15, 'bicycle_rental': 16, 'atm': 15, 'vending_machine': 15, 'fountain': 17, 'drinking_water': 6, 'mobile_phone_tower': 18, 'lift_gate': 19, 'cycle_barrier': 9, 'kissing_gate': 9, 'swing_gate': 9, 'artwork': 20, 'toilets': 21,
          'storage_tank': 22, 'generator': 23, 'substation': 24, 'fire_hydrant': 6, 'motorcycle_parking': 8, 'stile': 9, 'transformer': 24, 'lighting': 0, 'flagpole': 25, 'telephone': 26, 'phone': 26, 'monitoring_station': 12, 'communication_tower': 18}
HALF = [7.5, 7, 6, 5.5, 4.6, 3.9, 2.3, 3.6, 1, .9, 1.3]                                                     # half widths by class, as in detail.js
tf = Transformer.from_crs(4326, 27700, always_xy=True)
src = open(ROOT + '/data.js').read(); T = json.loads(re.search(r'"terrain":(\{.*?\})', src).group(1)); H = np.frombuffer(base64.b64decode(T['b']), '<i2').reshape(T['h'], T['w'])


def on_land(x, y):
    c, r = (np.asarray(x) - T['x0']) / 100, (T['y1'] - np.asarray(y)) / 100; i, j = np.clip(np.nan_to_num(c), 0, T['w'] - 2).astype(int), np.clip(np.nan_to_num(r), 0, T['h'] - 2).astype(int)
    return (c >= 0) & (r >= 0) & (c < T['w'] - 1) & (r < T['h'] - 1) & (np.minimum(np.minimum(H[j, i], H[j, i + 1]), np.minimum(H[j + 1, i], H[j + 1, i + 1])) > -32768)


def read(path, cols, keep=None):
    t = pq.read_table(path, columns=cols + ['geometry'])
    if keep is not None: t = t.filter(np.isin(np.array(t['class'].to_pylist(), dtype=object).astype(str), list(keep)))
    g = shapely.from_wkb(t['geometry'].to_numpy(zero_copy_only=False)); g = shapely.transform(shapely.force_2d(g), lambda a: np.column_stack(tf.transform(a[:, 0], a[:, 1])) - [530200, 180400])
    b = shapely.bounds(g); m = on_land((b[:, 0] + b[:, 2]) / 2, (b[:, 1] + b[:, 3]) / 2) & on_land(b[:, 0], b[:, 1]) & on_land(b[:, 2], b[:, 3]); return t.drop(['geometry']).filter(m), g[m]


def solids(n):
    """the outlines, bases and tops already in surface/s<n>.js"""
    raw = base64.b64decode(re.search(r'"solids":"([^"]*)"', open(f'{ROOT}/surface/s{n}.js').read()).group(1)); o = 0; out = []
    while o < len(raw):
        x, y, gz, lo, h, rh, kind, col, nr = struct.unpack_from('<iihhhHBBB', raw, o); o += 19; rings = []
        for _ in range(nr): k = struct.unpack_from('<H', raw, o)[0]; o += 2; rings.append(np.frombuffer(raw, '<i2', k * 2, o).reshape(-1, 2) / 5 + [x / 10, y / 10]); o += k * 4
        out.append((rings, gz / 10, lo / 10, h / 10, kind, col))
    return out


class Cells:
    def __init__(self): self.c = collections.defaultdict(lambda: collections.defaultdict(bytearray)); self.n = collections.Counter()
    def of(self, x, y): i, j = math.floor(x / CELL), math.floor(y / CELL); return i, j, (i + .5) * CELL, (j + .5) * CELL
    def line(self, kind, pts, z=0):
        m = pts[len(pts) // 2] if len(pts) > 2 else pts.mean(0); i, j, cx, cy = self.of(*m); q = np.round((pts - [cx, cy]) * 50)
        if np.abs(q).max() > 32000: return
        self.c[i, j]['r'] += struct.pack('<hhh', kind, len(pts), round(z * 10)) + q.astype('<i2').tobytes(); self.n['line %d' % kind] += 1
    def thing(self, kind, x, y, turn=0, size=0): i, j, cx, cy = self.of(x, y); self.c[i, j]['p'] += struct.pack('<hhhhh', kind, round((x - cx) * 50), round((y - cy) * 50), round(math.remainder(turn, 2 * math.pi) * 10000), int(size)); self.n['thing %d' % kind] += 1
    def tree(self, x, y): i, j, cx, cy = self.of(x, y); self.c[i, j]['t'] += struct.pack('<hh', round((x - cx) * 50), round((y - cy) * 50)); self.n['tree'] += 1
    def roof(self, kind, x, y, a, b, turn, gz, top): i, j, cx, cy = self.of(x, y); self.c[i, j]['h'] += struct.pack('<hhhhhhhh', kind, round((x - cx) * 50), round((y - cy) * 50), min(32000, round(a * 50)), min(32000, round(b * 50)), round(math.remainder(turn, 2 * math.pi) * 10000), round(gz * 10), min(32000, round(top * 50))); self.n['roof %d' % (kind & 15)] += 1
    def save(self, path): pickle.dump(({k: {a: bytes(b) for a, b in v.items()} for k, v in self.c.items()}, dict(self.n)), open(path, 'wb')); print(path.split('/')[-1], sum(self.n.values()), dict(self.n))


def pieces(g, most=260):
    k = max(1, math.ceil(g.length / most)); return [g] if k == 1 else [substring(g, i / k, (i + 1) / k, normalized=True) for i in range(k)]


def streets(data, work):
    C = Cells(); t, g = read(f'{data}/road.pq', ['class', 'subclass', 'road_flags'], ROADS); g = shapely.simplify(g, .35)
    decks = []
    for n in range(1, 9): decks += [(shapely.Polygon(r[0]).buffer(1.5), gz + h) for r, gz, lo, h, kind, col in solids(n) if kind & 32 and lo == .1 and h == 1.6 and len(r[0]) > 2]
    dt = shapely.STRtree([d for d, _ in decks]); drive, keep = [], []
    for k, sub, flags, line in zip(t['class'].to_pylist(), t['subclass'].to_pylist(), t['road_flags'].to_pylist(), g):
        if line.length < 1.5 or sub in ('crosswalk', 'cycle_crossing', 'sidewalk') and k == 'footway': continue
        cuts = [(tuple(f['between'] or (0, 1)), 'B' if 'is_bridge' in f['values'] else 'X') for f in flags or [] if {'is_bridge', 'is_tunnel', 'is_indoor', 'is_covered', 'is_abandoned', 'is_under_construction'} & set(f['values'])]
        ends = sorted({0, 1} | {e for c, _ in cuts for e in c})
        for a, b in zip(ends, ends[1:]):
            m = (a + b) / 2; what = [w for c, w in cuts if c[0] <= m <= c[1]]; q = line if (a, b) == (0, 1) else substring(line, a, b, normalized=True)
            if 'X' in what or q.geom_type != 'LineString' or q.length < 1.5: continue
            z = 0
            if 'B' in what:                          # on a bridge deck of the city model, or left out
                on = [(shapely.intersection(q, decks[i][0]).length, decks[i][1]) for i in dt.query(q, predicate='intersects')]; best = max(on, default=(0, 0))
                if best[0] < q.length * .6: continue
                q = shapely.intersection(q, decks[[i for i in dt.query(q, predicate='intersects')][int(np.argmax([o[0] for o in on]))]][0]); z = best[1]
                if q.geom_type != 'LineString': continue
            keep.append((q, ROADS[k], z))
            if ROADS[k] < 7: drive.append((q, ROADS[k]))
    # alleys and paths stop at the kerb of the wider roads they meet
    wide = [(q, k) for q, k, z in keep if k < 7 and not z]; kerb = shapely.buffer(np.array([q for q, _ in wide]), [HALF[k] + (.4 if k < 6 else -.3) for _, k in wide], quad_segs=2); wt = shapely.STRtree(kerb); q0 = np.array([q for q, _, _ in keep]); hit = collections.defaultdict(list)
    for a, b in wt.query(q0, predicate='intersects').T:
        if keep[a][1] > 5 and not keep[a][2] and wide[b][1] < 6 or keep[a][1] > 7 and not keep[a][2]: hit[a].append(b)
    for i, (q, k, z) in enumerate(keep):
        for r in shapely.get_parts(shapely.difference(q, shapely.union_all(kerb[hit[i]]))) if i in hit else [q]:
            if r.geom_type == 'LineString' and r.length > 1.5:
                for s in pieces(r): C.line(k, np.array(s.coords), z)
    np.save(f'{work}/drive.npy', np.array(shapely.to_wkb(np.array([q for q, _ in drive])), dtype=object), allow_pickle=True)          # for roofs(): gardens lie on the side away from the road
    roads = shapely.STRtree([q for q, _ in drive]); WIDE = [7, 7, 6, 5.5, 4.5, 3.8, 2.4]
    t, g = read(f'{data}/furn.pq', ['class', 'height'], set(THINGS) | set(WALLS)); mid = shapely.centroid(g); near = np.full(len(g), -1); q = roads.query_nearest(mid, max_distance=40, all_matches=False); near[q[0]] = q[1]
    for i, (k, hgt) in enumerate(zip(t['class'].to_pylist(), t['height'].to_pylist())):
        f = g[i]
        if k in WALLS:
            for q in shapely.get_parts(shapely.boundary(f) if 'Polygon' in f.geom_type else f):
                for r in shapely.get_parts(q):
                    if r.geom_type in ('LineString', 'LinearRing') and r.length > 1:
                        for s in pieces(shapely.simplify(shapely.LineString(r.coords), .3), 200): C.line(WALLS[k], np.array(s.coords))
            continue
        c, x, y, turn, size = THINGS[k], mid[i].x, mid[i].y, 0, 0
        if near[i] >= 0:                             # face the nearest road
            road, rank = drive[near[i]]; s = road.project(mid[i]); a, b = road.interpolate(max(0, s - 1)), road.interpolate(min(road.length, s + 1)); turn = math.atan2(b.y - a.y, b.x - a.x); e = road.interpolate(s); side = (b.x - a.x) * (y - a.y) - (b.y - a.y) * (x - a.x); off = e.distance(mid[i])
            if c == 7:
                if off > 3: continue
                size = WIDE[rank] * 20
            elif c != 13 and off < WIDE[rank] + .4 and rank < 6 and c not in (19, 9):    # mapped on the carriageway: to the kerb
                nx, ny = -(b.y - a.y), b.x - a.x; l = math.hypot(nx, ny) or 1; w = (WIDE[rank] + .6) * (1 if side >= 0 else -1); x, y = e.x + nx / l * w, e.y + ny / l * w
            if side < 0: turn += math.pi
        elif c == 7: continue
        if 'Polygon' in f.geom_type:
            r = np.array(shapely.minimum_rotated_rectangle(f).exterior.coords); e = r[1:3] - r[:2]; l = np.hypot(*e.T); turn = math.atan2(*e[int(l[1] > l[0])][::-1]); size = min(3000, l.max() * 10)
            if c == 23 and f.area > 400: continue
        C.thing(c, x, y, turn, hgt * 10 if hgt and c in (11, 18, 25) else size)
    t, g = read(f'{data}/use.pq', ['class'], {'pitch'})
    for f in g:                                      # sports pitches, as the rectangle that fits them: [30 big, 31 court, two opposite corners' sides]
        if 'Polygon' not in f.geom_type or not 120 < f.area < 16000: continue
        b = shapely.minimum_rotated_rectangle(f); r = np.array(b.exterior.coords)
        if f.area < b.area * .8: continue
        if math.dist(r[0], r[1]) < math.dist(r[1], r[2]): r = r[1:]
        C.line(30 if f.area > 2500 else 31, r[:4] if len(r) > 4 else np.vstack([r, 2 * (r[0] + r[2]) / 2 - r[1]])[:4])
    seen = set()
    for n in range(1, 9):                            # the city's own scattered trees first, so near and far agree
        for x, y in np.frombuffer(base64.b64decode(re.search(r'"trees":"([^"]*)"', open(f'{ROOT}/surface/s{n}.js').read()).group(1)), '<i4').reshape(-1, 2): seen.add((int(x), int(y))); C.tree(x, y)
    t, g = read(f'{data}/land.pq', ['class'], {'tree'}); g = g[shapely.get_type_id(g) == 0]
    for x, y in shapely.get_coordinates(g):
        if not {(round(x) + a, round(y) + b) for a in (-1, 0, 1) for b in (-1, 0, 1)} & seen: C.tree(x, y)
    C.save(f'{work}/streets.pkl')


def roofs(n, data, work):                             # streets() must have run first
    C = Cells(); S = [(shapely.Polygon(r[0], r[1:]).buffer(0), gz, h, kind, col) for r, gz, lo, h, kind, col in solids(n) if len(r[0]) > 2 and lo == 0]; tree = shapely.STRtree([s[0] for s in S]); rnd = np.random.default_rng(n)
    own = f'{data}/bld_s{n}.pq'; t, g = read(own if os.path.exists(own) else f'{data}/bld.pq', ['id', 'roof_shape', 'height']); area = shapely.area(g); mid = shapely.centroid(g); box = shapely.minimum_rotated_rectangle(g); fill = area / np.maximum(shapely.area(box), 1)
    own = np.full(len(g), -1); q = tree.query(mid, predicate='within'); own[q[0]] = q[1]; touch = shapely.STRtree(g); full = collections.Counter()
    pick = np.flatnonzero((own >= 0) & (area > 22) & (area < 420) & (fill > .68)); pairs = touch.query(g[pick], predicate='dwithin', distance=.4); beside = collections.defaultdict(list)
    for a, b in pairs.T:
        if pick[a] != b and area[b] > 22: beside[pick[a]].append(b)
    roads = shapely.STRtree(shapely.from_wkb(np.load(f'{work}/drive.npy', allow_pickle=True)))
    xy = shapely.get_coordinates(mid); shape = t['roof_shape'].to_pylist(); ids = t['id'].to_pylist()
    for i in pick:
        poly, gz, h, kind, col = S[own[i]]
        if kind & 15 or h > 26 or h < 2.2: continue
        r = shapely.get_coordinates(box[i]); e = r[1:3] - r[:2]; l = np.hypot(*e.T); a = [math.atan2(v[1], v[0]) for v in e]; k = int(l[1] > l[0])
        if beside[i]: d = xy[beside[i]] - xy[i]; w = [sum(abs(v[0] * math.cos(q) + v[1] * math.sin(q)) / (np.hypot(*v) + 1e-6) for v in d) for q in a]; k = int(w[1] > w[0])       # the ridge runs along the terrace
        s = zlib.crc32(ids[i].encode()); flat = shape[i] == 'flat' or h > 13 and s % 100 < 45 or area[i] > 260; kind = 1 if flat else 2 if shape[i] == 'hipped' or not beside[i] and s % 100 < 35 else 0
        c = (r[0] + r[2]) / 2; garden = 0
        if area[i] < 200 and h < 13:                 # a back garden, unless something stands there
            n0 = np.array([-math.sin(a[k]), math.cos(a[k])]); near = roads.query_nearest(mid[i], max_distance=60, all_matches=False)
            if len(near):
                p = shapely.get_coordinates(shapely.shortest_line(mid[i], roads.geometries[near[0]]))[1] - c; side = -1 if n0 @ p > 0 else 1; m = shapely.Point(c + n0 * side * (l[1 - k] / 2 + 6))
                if not any(S[q][0].contains(m) for q in tree.query(m)) and roads.geometries[near[0]].distance(m) > 9: garden = 4096 + 2048 * (side > 0)
        C.roof(garden + kind + 4 * min(2, len(beside[i])) + 16 * (s >> 8 & 7) + 128 * int(col), c[0], c[1], l[k], l[1 - k], a[k], gz, h); full[own[i]] += area[i]
    for i, (poly, gz, h, kind, col) in enumerate(S):   # plant, tanks and stair heads on the big flat roofs that have no houses on them
        if kind & 15 or h < 7 or poly.area < 260 or full[i] > poly.area * .3 or poly.geom_type != 'Polygon': continue
        inner = poly.buffer(-3)
        if inner.is_empty: continue
        b = inner.bounds; k = min(14, int(2 + poly.area / 450)); p = np.column_stack([rnd.uniform(b[0], b[2], k * 4), rnd.uniform(b[1], b[3], k * 4)]); p = p[shapely.contains_xy(inner, p[:, 0], p[:, 1])][:k]; r = shapely.get_coordinates(shapely.minimum_rotated_rectangle(poly)); turn = math.atan2(*(r[1] - r[0])[::-1])
        for x, y in p: C.roof(3 + 16 * int(rnd.integers(8)) + 128 * int(col), x, y, rnd.uniform(2, 5.5), rnd.uniform(1.6, 3.6), turn, gz, h)
        if n <= 4 or poly.area > 900:                # a parapet round the edge
            q = np.array(shapely.simplify(poly, .5).exterior.coords)
            for u, v in zip(q, q[1:]):
                d = v - u; w = math.hypot(*d)
                if 2 < w < 600: C.roof(15 + 128 * int(col), *(u + v) / 2, w, .35, math.atan2(d[1], d[0]), gz, h)
    C.save(f'{work}/roofs{n}.pkl')


def pack(work):
    tiles = collections.defaultdict(dict); total = collections.Counter()
    for f in sorted(glob.glob(f'{work}/*.pkl')):
        cells, n = pickle.load(open(f, 'rb')); total.update(n)
        for (i, j), v in cells.items():
            c = tiles[i // TILE, j // TILE].setdefault((i % TILE) + TILE * (j % TILE), {})
            for k, b in v.items(): c[k] = c.get(k, b'') + b
    os.makedirs(f'{ROOT}/detail', exist_ok=True); [os.remove(f) for f in glob.glob(f'{ROOT}/detail/*.js')]; size = 0
    for (i, j), cells in tiles.items():
        blob, at = bytearray(), {}
        for c, v in sorted(cells.items()):
            row = []
            for k in 'rpth': row.append(len(v.get(k, b'')) // 2); blob += v.get(k, b'')
            at[c] = [(len(blob) // 2 - sum(row))] + row
        p = f'{ROOT}/detail/{i}_{j}.js'; open(p, 'w').write(f'(window.DETAIL=window.DETAIL||{{}})["{i}_{j}"]=' + json.dumps({'at': at, 'b': base64.b64encode(bytes(blob)).decode()}, separators=(',', ':')) + ';\n'); size += os.path.getsize(p)
    names = sorted(f'{i}_{j}' for i, j in tiles); open(f'{ROOT}/detail/index.js', 'w').write('window.DETAIL_FILES=' + json.dumps(names, separators=(',', ':')) + ';\n')
    print(len(names), 'files', round(size / 1e6, 1), 'MB', 'largest', round(max(os.path.getsize(f) for f in glob.glob(f'{ROOT}/detail/*.js')) / 1e6, 2)); print(sum(total.values()), 'objects', dict(total))


if __name__ == '__main__':
    a = sys.argv[1:]; streets(*a[1:]) if a[0] == 'streets' else roofs(int(a[1]), *a[2:]) if a[0] == 'roofs' else pack(a[1])
