"""Work out the Elizabeth line's two running tracks and stations from Overture Maps rail lines: elizabeth.json, read by build_data.py.

usage: python3 tools/elizabeth.py <folder with rail.pq from fetch_overture.py> <london3d/data dir> <out.json>     needs: pyarrow, shapely, pyproj, pillow

Track positions are mapped (OpenStreetMap, through Overture). Depths are NOT official: they are published estimates, listed in LEVELS
with where they come from, joined by straight slopes to street level at each tunnel mouth.
"""
import collections, heapq, io, json, math, os, sys, urllib.request
import numpy as np, pyarrow.parquet as pq, shapely, shapely.ops
from PIL import Image
from pyproj import Transformer

rail, land, out = sys.argv[1:4]
OX, OY = 530200, 180400; fwd = Transformer.from_crs(4326, 27700, always_xy=True); inv = Transformer.from_crs(27700, 4326, always_xy=True)
def local(lon, lat): x, y = fwd.transform(lon, lat); return x - OX, y - OY

STOPS = {'Reading': (-.9729, 51.4592), 'Twyford': (-.8637, 51.4751), 'Maidenhead': (-.7228, 51.5183), 'Taplow': (-.6817, 51.5235), 'Burnham': (-.6464, 51.5234), 'Slough': (-.5924, 51.5124), 'Langley': (-.5412, 51.5079),
         'Iver': (-.5065, 51.5086), 'West Drayton': (-.4719, 51.5098), 'Hayes & Harlington': (-.4196, 51.503), 'Southall': (-.3774, 51.5062), 'Hanwell': (-.3386, 51.5118), 'West Ealing': (-.3205, 51.5135), 'Ealing Broadway': (-.3015, 51.5148),
         'Acton Main Line': (-.2672, 51.5171), 'Paddington': (-.1777, 51.5162), 'Bond Street': (-.1480, 51.5134), 'Tottenham Court Road': (-.1315, 51.5155), 'Farringdon': (-.1033, 51.5192), 'Liverpool Street': (-.0842, 51.5181),
         'Whitechapel': (-.0613, 51.5205), 'Stratford': (-.0039, 51.5424), 'Maryland': (.0062, 51.5462), 'Forest Gate': (.0241, 51.5495), 'Manor Park': (.0458, 51.5524), 'Ilford': (.0699, 51.559), 'Seven Kings': (.0971, 51.5639),
         'Goodmayes': (.111, 51.5655), 'Chadwell Heath': (.1291, 51.5679), 'Romford': (.1834, 51.5749), 'Gidea Park': (.2053, 51.5816), 'Harold Wood': (.233, 51.5927), 'Brentwood': (.2998, 51.6135), 'Shenfield': (.3306, 51.6311),
         'Canary Wharf': (-.0175, 51.5063), 'Custom House': (.0267, 51.5099), 'Woolwich': (.0708, 51.4918), 'Abbey Wood': (.1204, 51.4911), 'Heathrow Terminals 2 & 3': (-.4550, 51.4725), 'Heathrow Terminal 4': (-.4454, 51.4587), 'Heathrow Terminal 5': (-.4901, 51.4725)}
names = list(STOPS)
ROUTES = [names[:21], ['Whitechapel'] + names[21:34], ['Whitechapel'] + names[34:38], ['Hayes & Harlington', 'Heathrow Terminals 2 & 3', 'Heathrow Terminal 4'], ['Heathrow Terminals 2 & 3', 'Heathrow Terminal 5']]
# metres above Ordnance Datum. Central stations: Diamond Geezer's reading of a Crossrail cross-section; the rest: github.com/vwillcox/tube-time-machine tools/history.py, which gives a source beside each
LEVELS = [(51.5162, -.1777, 5), (51.5134, -.1480, -3), (51.5155, -.1315, 2), (51.5192, -.1033, -15), (51.5181, -.0842, -23), (51.5205, -.0613, -14), (51.51776, -.04481, -14), (51.5282, -.0195, -14.4), (51.5063, -.0175, -19), (51.51056, .00886, -15.8),
          (51.50678, .04002, -11.9), (51.49802, .06428, -8.5), (51.49179, .07081, -7), (51.45866, -.44543, 3), (51.4725, -.4550, -1), (51.47656, -.44793, 3.6), (51.48441, -.45034, 6), (51.49247, -.4519, 6), (51.49719, -.45183, 9), (51.47255, -.49008, 10.3)]

# ---- ground: OS Terrain 50 where london3d has it, open terrain tiles beyond
T = json.load(open(land + '/terrain.json')); A = np.fromfile(land + '/terrain.bin', '<i2').reshape(T['h'], T['w']); tiles = {}; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import terrain; terrain.mend(A)
def tile_height(x, y):
    lon, lat = inv.transform(x + OX, y + OY); n = 2 ** 12; u = (lon + 180) / 360 * n; v = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n; k = int(u), int(v)
    if k not in tiles: tiles[k] = np.array(Image.open(io.BytesIO(urllib.request.urlopen(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/12/{k[0]}/{k[1]}.png', timeout=30).read())).convert('RGB'), float)
    r, g, b = tiles[k][int((v % 1) * 256), int((u % 1) * 256)]; return r * 256 + g + b / 256 - 32768
def ground(x, y):
    c, r = (x + OX - T['xll'] - 25) / 100, (T['yll'] + T['h'] * 100 - y - OY - 25) / 100; j, i = int(c // 1), int(r // 1); u, v = c - j, r - i      # between cells, as the page draws it
    if 0 <= i < T['h'] - 1 and 0 <= j < T['w'] - 1 and (A[i:i + 2, j:j + 2] > -32768).all(): return float((A[i, j] * (1 - u) + A[i, j + 1] * u) * (1 - v) + (A[i + 1, j] * (1 - u) + A[i + 1, j + 1] * u) * v) / 10
    return A[i, j] / 10 if 0 <= i < T['h'] and 0 <= j < T['w'] and A[i, j] > -32768 else tile_height(x, y)

# ---- a graph of all main-line track, cut at every junction
nodes, edges, adj = {}, [], collections.defaultdict(list)
for r in pq.read_table(rail + '/rail.pq').to_pylist():
    if r['class'] not in ('standard_gauge', 'unknown'): continue
    flags = [(f['values'], f['between'] or [0, 1]) for f in r['rail_flags'] or []]; name = ((r['names'] or {}).get('primary') or '').lower()
    if any(v in ('is_abandoned', 'is_disused') for vs, _ in flags for v in vs): continue
    g = shapely.from_wkb(r['geometry']); P = np.array(g.coords); P = np.column_stack(local(P[:, 0], P[:, 1])); g = shapely.LineString(P); cs = sorted(r['connectors'], key=lambda c: c['at'])
    w = .35 if 'elizabeth' in name else .8 if any(k in name for k in ('great western', 'great eastern', 'heathrow')) else 1.6 if r['class'] == 'standard_gauge' else 4
    for a, b in zip(cs, cs[1:]):
        q = shapely.ops.substring(g, a['at'], b['at'], normalized=True) if b['at'] > a['at'] else None
        if q is None or q.length < .05: continue
        p = np.array(q.coords); m = (a['at'] + b['at']) / 2; cuts = [(k, s) for vs, s in flags for k in vs]
        i = len(edges); edges.append((p, q.length, q.length * w, cuts, (a['at'], b['at']))); A_, B_ = a['connector_id'], b['connector_id']; nodes[A_], nodes[B_] = p[0], p[-1]; adj[A_].append((i, 1, B_)); adj[B_].append((i, -1, A_))
lines = [shapely.LineString(e[0]) for e in edges]; tree = shapely.STRtree(lines); used = collections.Counter()
def way(i, d): p = edges[i][0]; return p if d > 0 else p[::-1]
def heading(p, end): q = p[-1] - p[-2] if end else p[1] - p[0]; return q / (np.linalg.norm(q) + 1e-9)

def leg(starts, goal):
    """cheapest path over directed edges, never turning sharply; starts: {(edge, dir): cost so far}"""
    best, prev, Q = {}, {}, [(c, k, None) for k, c in starts.items()]; heapq.heapify(Q); gx = shapely.Point(goal)
    ends = {int(i) for i in tree.query(shapely.buffer(gx, 160))}; hits = {}; ends = {i for i in ends if lines[i].distance(gx) < 160}
    while Q:
        c, k, p = heapq.heappop(Q)
        if k in best: continue
        best[k] = c; prev[k] = p
        if k[0] in ends: hits[k] = c + lines[k[0]].distance(gx) * 6
        if len(hits) > 24 or (hits and c > min(hits.values()) + 1500): break
        i, d = k; h = heading(way(i, d), True)
        for j, e, _ in adj[FAR[k]]:
            if j != i and heading(way(j, e), False) @ h > .5: heapq.heappush(Q, (c + edges[j][2] * (8 if used[j] else 1), (j, e), k))
    return hits, prev
FAR = {(i, d): far for L in adj.values() for i, d, far in L}

def route(stops):
    P0 = shapely.Point(local(*STOPS[stops[0]])); near = [int(i) for i in tree.query(shapely.buffer(P0, 200)) if lines[int(i)].distance(P0) < 200]
    state = {(i, d): lines[i].distance(P0) * 6 for i in near for d in (1, -1)}; trail = {k: [k] for k in state}
    for s in stops[1:]:
        hits, prev = leg(state, local(*STOPS[s]))
        if not hits: raise SystemExit(f'no track found to {s}')
        new = {}
        for k in hits:
            path, q = [], k
            while q is not None: path.append(q); q = prev[q]
            path.reverse(); new[k] = trail[path[0]] + path[1:]
        state, trail = hits, new
    return trail[min(state, key=state.get)]

ways, tracks, drawn = [], [], set()
KNOT = [(*local(lo, la), z) for la, lo, z in LEVELS]
for stops in ROUTES:
    for track in (0, 1):
        path = route(stops)
        for i, _ in path: used[i] += 1
        pts, tun, bri, again = [], [], [], []
        for i, d in path:                                      # points every 25 m or so, each with its tunnel and bridge flag
            g = shapely.segmentize(lines[i], 25); p = np.array(g.coords); a, b = edges[i][4]; f = np.append(0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))) / lines[i].length; at = a + (b - a) * f
            has = lambda k: np.array([any(n == k and s[0] - 1e-9 <= t <= s[1] + 1e-9 for n, s in edges[i][3]) for t in at]); q = [p, has('is_tunnel'), has('is_bridge')]
            if d < 0: q = [v[::-1] for v in q]
            again += [i in drawn] * (len(p) - bool(pts))
            for L, v in zip((pts, tun, bri), q): L.extend(v[1:] if L else v)
        drawn |= {i for i, _ in path}
        p, tun, bri = np.array(pts), np.array(tun), np.array(bri); s = np.append(0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1)))
        g = np.array([ground(*q) for q in p]); ease = lambda q, w: np.array([q[(s > t - w) & (s < t + w)].mean() for t in s]); smooth = ease(np.maximum(ease(g, 400), g - .5), 250)
        # joined tunnel runs; gaps under 60 m are gratings, not daylight
        runs, i = [], 0
        while i < len(p):
            if tun[i]:
                j = i
                while j + 1 < len(p) and (tun[j + 1] or (tun[j + 1:] & (s[j + 1:] < s[j] + 60)).any()): j += 1
                runs.append((i, j)); i = j + 1
            else: i += 1
        z = smooth + ease(np.where(bri, 1.5, .3), 120); kind = np.where(bri & (z > g + 1), 'E', 'S').astype(object)
        for i, j in runs:
            if s[j] - s[i] < 120: continue
            kn = [] if i == 0 else [(s[i], z[i])]; kn += [] if j == len(p) - 1 else [(s[j], z[j])]
            for x, y, lv in KNOT:
                d = np.hypot(p[i:j + 1, 0] - x, p[i:j + 1, 1] - y); m = int(d.argmin())
                if d[m] < 220: kn.append((s[i + m], lv))
            kn.sort(); k0 = np.array(kn); z[i:j + 1] = np.interp(s[i:j + 1], k0[:, 0], k0[:, 1]) if len(kn) else g[i:j + 1] - 12; kind[i:j + 1] = 'U'
        tracks.append((stops, p, z)); cuts = [0] + [i for i in range(1, len(p) - 1) if kind[i] != kind[i - 1] or again[i + 1] != again[i]] + [len(p) - 1]
        for a, b in zip(cuts, cuts[1:]):
            if b > a and not again[a + 1]: ways.append(dict(cls=str(kind[a]), lines=['Elizabeth'], pts=[[round(float(v), 2) for v in (*p[k], z[k])] for k in range(a, b + 1)]))
        print(f'{stops[0]} to {stops[-1]}, track {track + 1}: {s[-1] / 1000:.1f} km, tunnel {sum(s[j] - s[i] for i, j in runs if s[j] - s[i] >= 120) / 1000:.1f} km, lowest {z.min():.1f} m')

stations = []
for n, ll in STOPS.items():
    x, y = local(*ll); best = []
    for st, p, z in tracks:
        if n not in st: continue
        d = np.hypot(p[:, 0] - x, p[:, 1] - y); m = int(d.argmin()); best.append((*p[m], z[m], d[m]))
    b = np.array(best)[:2]; m = b.mean(0); stations.append(dict(name=n, x=round(float(m[0]), 1), y=round(float(m[1]), 1), ground=round(float(ground(m[0], m[1])), 1), z=round(float(m[2]), 1)))
    if b[:, 3].max() > 110: print('check', n, b.round(1).tolist())
# ground for the stretches west and east of london3d's terrain: [column, row, height] on its 100 m grid, 2.5 km either side of the track
cells = set()
for w in ways:
    for x, y, _ in w['pts'][::4]:
        j, i = int((x + OX - T['xll']) // 100), int((T['yll'] + T['h'] * 100 - y - OY) // 100)
        if j < 26 or j > T['w'] - 27: cells |= {(j + a, i + b) for a in range(-26, 27) for b in range(-26, 27) if a * a + b * b < 700 and not 0 <= j + a < T['w']}
patch = [[j, i, round(float(tile_height(T['xll'] + j * 100 + 50 - OX, T['yll'] + T['h'] * 100 - i * 100 - 50 - OY)) * 10)] for j, i in sorted(cells)]
W = [(r, shapely.from_wkb(r['geometry'])) for r in pq.read_table(rail + '/water.pq').to_pylist() if r['class'] == 'river']; W = [(r, shapely.transform(shapely.force_2d(g), lambda a: np.column_stack(local(a[:, 0], a[:, 1])))) for r, g in W]
W = [(r, shapely.make_valid(g)) for r, g in W]; mid = shapely.buffer(shapely.union_all([g for r, g in W if 'River Thames' in ((r['names'] or {}).get('primary') or '') and 'Line' in g.geom_type]), 5)
thames = [np.round(np.array(shapely.simplify(q, 3).exterior.coords)).tolist() for r, g in W if g.area > 3e4 and g.intersects(mid) for q in shapely.get_parts(g) if q.geom_type == 'Polygon']      # the river's outline, for build_data.py
json.dump(dict(ways=ways, stations=stations, terrain=patch, thames=thames), open(out, 'w')); print(len(patch), 'extra ground cells'); print(len(ways), 'ways', len(stations), 'stations'); print([(q['name'], round(q['ground'] - q['z'], 1)) for q in stations if q['ground'] - q['z'] > 3])
