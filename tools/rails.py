"""Main-line railway track above ground, across the whole map: surface/rails.js, from Overture Maps rail lines.

usage: python3 tools/rails.py <folder with rail.pq and water.pq from fetch_overture.py>        needs: numpy, pyarrow, shapely, pyproj

Rails follow the smoothed ground. A station model in tools/sections that has join(c) leaves its tracks to this file: they are laid on
its deck, then come down to the ground over the next `run` metres on a brick viaduct, so there is no seam where the model ends. Railway bridges
over the Thames are handled the same way.
"""
import base64, collections, glob, heapq, json, os, re, runpy, sys
import numpy as np, pyarrow.parquet as pq, shapely
from pyproj import Transformer

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); data = sys.argv[1]; STEP = 10
tf = Transformer.from_crs(4326, 27700, always_xy=True)
def local(g): return shapely.transform(shapely.force_2d(g), lambda a: np.column_stack(tf.transform(a[:, 0], a[:, 1])) - [530200, 180400])
src = open(ROOT + '/data.js').read(); T = json.JSONDecoder().raw_decode(src[src.index('"terrain":') + 10:])[0]; H = np.frombuffer(base64.b64decode(T['b']), '<i2').reshape(T['h'], T['w'])
def ground(x, y):
    c, r = np.clip((np.asarray(x) - T['x0']) / 100, 0, T['w'] - 1.001), np.clip((T['y1'] - np.asarray(y)) / 100, 0, T['h'] - 1.001); i, j = c.astype(int), r.astype(int); u, v = c - i, r - j
    q = np.array([H[j, i], H[j, i + 1], H[j + 1, i], H[j + 1, i + 1]], float); return np.where(q.min(0) > -32768, ((q[0] * (1 - u) + q[1] * u) * (1 - v) + (q[2] * (1 - u) + q[3] * u) * v) / 10, np.nan)

# ---- every track as a chain of points; points at the same spot are one node, so junctions stay joined
key, X, B, lines, hidden = {}, [], [], [], []
def node(p):
    k = (round(p[0] * 20), round(p[1] * 20))
    if k not in key: key[k] = len(X); X.append(p); B.append(True)
    return key[k]
for r in pq.read_table(data + '/rail.pq').to_pylist():
    if r['class'] != 'standard_gauge': continue
    flags = [(k, f['between'] or [0, 1]) for f in r['rail_flags'] or [] for k in f['values']]
    if any(k in ('is_abandoned', 'is_disused') for k, _ in flags): continue
    g = local(shapely.from_wkb(r['geometry']))
    if g.length < 2: continue
    at = sorted({0, 1, *[c['at'] for c in r['connectors']], *[float(b) for _, s in flags for b in s], *(g.project(shapely.Point(p), normalized=True) for p in g.coords), *np.linspace(0, 1, int(g.length // STEP) + 2)}); at = [a for i, a in enumerate(at) if i in (0, len(at) - 1) or (a - at[i - 1]) * g.length > .05]
    pts = [g.interpolate(a, normalized=True).coords[0] for a in at]; ids = [node(p) for p in pts]; inside = lambda k, m: any(k == n and s[0] <= m <= s[1] for n, s in flags); cur = [ids[0]]
    for i in range(len(at) - 1):
        m = (at[i] + at[i + 1]) / 2
        if inside('is_tunnel', m):
            if len(cur) > 1: lines.append(cur)
            hidden.append((ids[i], ids[i + 1], len(hidden) and hidden[-1][1] == ids[i])); B[ids[i]] = B[ids[i + 1]] = False; cur = [ids[i + 1]]; continue
        if not inside('is_bridge', m): B[ids[i]] = B[ids[i + 1]] = False
        cur.append(ids[i + 1])
    if len(cur) > 1: lines.append(cur)
# tracks in tunnel are left out, except where they only duck under a road or a building for up to 200 m
COVER, near, run = 100, collections.defaultdict(list), {}; X = np.array(X); B = np.array(B); Q = [(0., i) for i in {i for l in lines for i in l}]; heapq.heapify(Q)
for a, b, _ in hidden: d = float(np.hypot(*(X[a] - X[b]))); near[a].append((b, d)); near[b].append((a, d))
while Q:
    d, i = heapq.heappop(Q)
    if i in run: continue
    run[i] = d
    for j, l in near[i]:
        if j not in run: heapq.heappush(Q, (d + l, j))
group = {}
for i in near:                                                                                  # a tunnel counts as one piece, however many bits it is mapped in
    if i in group: continue
    todo, seen = [i], {i}
    while todo:
        for j, _ in near[todo.pop()]:
            if j not in seen and run.get(j, 1e9) > 0: seen.add(j); todo.append(j)
    deep = max(run.get(j, 1e9) for j in seen)
    for j in seen: group[j] = max(deep, group.get(j, 0)) if run.get(j, 1e9) > 0 else 0
kept = 0
for a, b, joined in hidden:
    if max(group[a], group[b]) > COVER or a == b: continue
    kept += 1
    if joined and lines and lines[-1][-1] == a: lines[-1].append(b)
    else: lines.append([a, b])
print(kept, 'of', len(hidden), 'covered bits of track kept')
E = np.array([(a, b) for l in lines for a, b in zip(l, l[1:]) if a != b]); g0 = ground(X[:, 0], X[:, 1]); land = np.isfinite(g0)

# ---- level: the ground, smoothed along the track; bridges span straight from bank to bank
z = np.where(land, g0, 0.); ok = land.astype(float); n = len(X)
def spread(v, w): return np.bincount(E[:, 0], v[E[:, 1]] * w[E[:, 1]], n) + np.bincount(E[:, 1], v[E[:, 0]] * w[E[:, 0]], n), np.bincount(E[:, 0], w[E[:, 1]], n) + np.bincount(E[:, 1], w[E[:, 0]], n)
for _ in range(30): s, w = spread(z, ok * ~B); z = np.where((w > 0) & ~B, .5 * z + .5 * s / np.maximum(w, 1e-9), z)
z = np.where(B, z, np.maximum(z, np.where(land, g0, 0)))
for _ in range(400): s, w = spread(z, ok); z = np.where(B & (w > 0), s / np.maximum(w, 1e-9), z)
z = np.where(land, np.maximum(z, np.nan_to_num(g0)), z); h = np.full(n, .7)

# ---- raised stretches: decks of the station models, and railway bridges over the Thames
W = [(r, shapely.from_wkb(r['geometry'])) for r in pq.read_table(data + '/water.pq').to_pylist() if r['class'] == 'river']; W = [(r, local(g)) for r, g in W]
mid = shapely.buffer(shapely.union_all([g for r, g in W if 'River Thames' in ((r['names'] or {}).get('primary') or '') and 'Line' in g.geom_type]), 5); thames = shapely.union_all([g for r, g in W if 'Polygon' in g.geom_type and g.area > 3e4 and g.intersects(mid)]); shapely.prepare(thames)
adj = collections.defaultdict(list)
for a, b in E: d = float(np.hypot(*(X[a] - X[b]))); adj[a].append((b, d)); adj[b].append((a, d))
class Ground:
    def base(self, x, y, gz): return float(np.nan_to_num(ground(x, y))) if gz is None else gz
drop = np.zeros(n, bool); bare = np.zeros(n, bool); P = shapely.points(X); joins, extra = [], []; sys.path.insert(0, HERE)
for f in sorted(glob.glob(HERE + '/sections/s?_*.py')):
    mod = runpy.run_path(f)
    if 'join' in mod: joins.append((os.path.basename(f), mod['join'](Ground())))
wet = shapely.contains(thames, P); crossing = np.zeros(n, bool)
for r in pq.read_table(data + '/infra.pq').to_pylist():                                       # same level as the decks in surface.py
    g = shapely.from_wkb(r['geometry'])
    if 'Polygon' not in g.geom_type or r['class'] in ('pier', 'boardwalk'): continue
    g = local(g)
    if not g.intersects(thames) or shapely.intersection(g, thames).area < g.area * .3: continue
    on = shapely.contains(g, P)
    if not on.any(): continue
    c = np.concatenate([np.array(q.exterior.coords) for q in shapely.get_parts(shapely.segmentize(shapely.buffer(g, 40), 15))]); c = c[~shapely.contains_xy(thames, c[:, 0], c[:, 1])]; q = ground(c[:, 0], c[:, 1]); q = q[np.isfinite(q)]
    if len(q): crossing |= on; joins.append(('bridge ' + str((r['names'] or {}).get('primary') or r['id']), dict(gz=max(float(np.percentile(q, 85)), 4), run=160, bed=g, level=lambda x, y: 1.85)))
for name, J in joins:
    bed = shapely.buffer(J['bed'], .5); shapely.prepare(bed); on = shapely.contains(bed, P); drawn = shapely.contains(J['drawn'], P) if 'drawn' in J else np.zeros(n, bool); Q = []; dist, frm = {}, {}
    for i in np.where(on | drawn)[0]: heapq.heappush(Q, (0., int(i), J['level'](*X[i])))
    while Q:
        d, i, lv = heapq.heappop(Q)
        if i in dist: continue
        dist[i], frm[i] = d, lv
        for j, l in adj[i]:
            if j not in dist and not on[j] and not drawn[j] and d + l < J['run']: heapq.heappush(Q, (d + l, j, lv))
    k = np.array(list(dist)); t = np.array([dist[i] for i in k]) / J['run']; t = t * t * (3 - 2 * t); z[k], h[k] = J['gz'] * (1 - t) + z[k] * t, np.array([frm[i] for i in k]) * (1 - t) + h[k] * t
    free = k[~(on | drawn)[k] & land[k]]; h[free] += np.maximum(0, 4 * (g0[free] - z[free]) + .5 - h[free]) * np.minimum(1, np.array([dist[i] for i in free]) / 200)         # up to the ground, at the usual 4x height, but without a jump
    bare |= on if name.startswith('bridge') else on & (shapely.distance(shapely.boundary(J['bed']), P) > 14)            # the deck carries these: no brick wall under them
    if J.get('tracks'):                                                                                                       # the model's tracks are straightened: ease the real ones onto them
        ends = np.array([t[-1] for t in J['tracks']]); extra += [np.array([[x, y, J['gz'], J['level'](x, y)] for x, y in t]) for t in J['tracks']]; moved = 0; shift = {}
        for i in k:
            if drawn[i] or not any(drawn[j] for j, _ in adj[i]): continue
            e = ends[np.hypot(*(ends - X[i]).T).argmin()]; v = e - X[i]; inner = next(j for j, _ in adj[i] if drawn[j]); u = X[i] - X[inner]; u = u / (np.hypot(*u) + 1e-9); v = v - u * (v @ u)
            if np.hypot(*v) < 6: shift[int(i)] = v; moved += 1
        Q = [(0., i, tuple(v)) for i, v in shift.items()]; heapq.heapify(Q); seen = {}
        while Q:
            d, i, v = heapq.heappop(Q)
            if i in seen: continue
            seen[i] = v; t = 1 - d / 150; X[i] = X[i] + np.array(v) * t * t * (3 - 2 * t)
            for j, l in adj[i]:
                if j not in seen and not drawn[j] and d + l < 150: heapq.heappush(Q, (d + l, j, v))
        print(f'  eased {moved} tracks sideways by up to {max([float(np.hypot(*v)) for v in shift.values()] or [0]):.1f} m')
    drop |= drawn; print(name, int(on.sum()), 'points on it;', len(free), 'beyond')

# ---- leave out open water without a bridge and anything off the map's ground; then thin out and write
drop |= ~land | (wet & ~crossing)
def thin(ids):
    A = np.column_stack([X[ids], z[ids] * 4, h[ids]]); turn = [k for i in range(len(ids) - 1) if bare[ids[i]] != bare[ids[i + 1]] for k in (i, i + 1)]; stop = sorted({0, len(ids) - 1, *turn}); keep = set(stop); todo = list(zip(stop, stop[1:]))       # where a wall ends at a bridge is always kept
    while todo:
        a, b = todo.pop()
        if b - a < 2: continue
        d = A[b] - A[a]; q = A[a + 1:b] - A[a]; t = np.clip(q @ d / (d @ d + 1e-9), 0, 1); e = np.linalg.norm((q - t[:, None] * d) * [1, 1, .35, .7], axis=1); i = int(e.argmax())
        if e[i] > .22 or np.hypot(*d[:2]) > 400: i = i if e[i] > .22 else (b - a) // 2 - 1; i += a + 1; keep.add(i); todo += [(a, i), (i, b)]
    return [ids[i] for i in sorted(keep)]
out, count, km = bytearray(), 0, 0
for l in lines:
    cur = []
    for a, b in list(zip(l, l[1:])) + [(None, None)]:
        gone = a is None or (drop[a] and drop[b]) or not (land[a] and land[b])                                              # a stretch with one end in the model is kept: it starts under the model's last rail
        if gone:
            if len(cur) > 1:
                q = thin(cur); count += 1; km += np.hypot(*np.diff(X[q], axis=0).T).sum() / 1000; out += np.array([len(q)], '<i4').tobytes()
                out += np.round(np.column_stack([X[q] * 10, z[q] * 10, h[q] * 10, np.where(bare[q], z[q] + h[q] / 4, np.nan_to_num(ground(*X[q].T))) * 10])).astype('<i4').tobytes()
            cur = []
        else: cur = cur or [a]; cur.append(b)
for t in extra: count += 1; out += np.array([len(t)], '<i4').tobytes(); out += np.round(np.column_stack([t, t[:, 2] + t[:, 3] / 4]) * 10).astype('<i4').tobytes()
# ---- Tube lines in the open: a brick viaduct under every stretch that stands clear of the ground
src = open(ROOT + '/data.js').read(); LN = [l[0] for l in json.loads(re.search(r'"lines":(\[\[.*?\]\]),?\n', src).group(1))]; walls, tube = bytearray(), 0
for cls, ls, p in json.loads('[' + re.search(r'"ways":\[\n(.*?)\n?\],\n"', src, re.S).group(1) + ']'):
    p = np.array(p).reshape(-1, 3)
    if cls == 'U' or len(p) < 2 or 'Elizabeth' in [LN[l] for l in ls]: continue
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p[:, :2], axis=0).T))]); t = np.union1d(s, np.arange(0, s[-1], 35.)); q = np.column_stack([np.interp(t, s, p[:, k]) for k in range(3)]); g = ground(q[:, 0], q[:, 1]); up = np.isfinite(g) & (q[:, 2] * 4 + 3.6 - g * 4 > 1); over = shapely.contains_xy(thames, q[:, 0], q[:, 1]); foot = np.where(over, q[:, 2] + .7, g); i = 0
    while i < len(q):
        j = i
        while j < len(q) and up[j]: j += 1
        a, b = max(0, i - 1), min(len(q), j + 1)
        if j > i and b - a > 1: k = [m for m in range(a, b) if np.isfinite(foot[m])]; tube += 1; walls += np.array([len(k)], '<i4').tobytes(); walls += np.round(np.column_stack([q[k], np.full(len(k), 3.6), foot[k]]) * 10).astype('<i4').tobytes()
        i = j + 1
print(tube, 'stretches of viaduct under the Tube,', len(walls) // 1000, 'kB'); out += walls
open(ROOT + '/surface/rails.js', 'w').write('window.RAILS=' + json.dumps(dict(tube=tube, count=count, b=base64.b64encode(bytes(out)).decode())) + ';\n')
print(count, 'tracks', round(km), 'km', os.path.getsize(ROOT + '/surface/rails.js') // 1000, 'kB')
