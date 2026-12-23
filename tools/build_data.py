"""Build data.js (whole network) from the london3d dataset, and cross-check platform levels.

usage: python3 -I build_data.py <london3d/data dir> <tube-time-machine/data/network.json> <out.js> [elizabeth.json from tools/elizabeth.py]

Coordinates are metres east/north of OSGB 530200,180400; heights are metres above sea level (Ordnance Datum Newlyn).
"""
import base64, heapq, json, math, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import terrain

src, check, out = sys.argv[1:4]
load = lambda f: json.load(open(f))
net, water, roads = load(src + '/network.json'), load(src + '/water.json'), load(src + '/roads.json')
extra = load(sys.argv[4]) if len(sys.argv) > 4 else None
if extra:                                          # the Elizabeth line: its tracks, and its platforms at stations the Tube already has
    net['line_colours']['Elizabeth'] = '#6950a1'; net['ways'] += extra['ways']; joined = 0
    for s in extra['stations']:
        same = sorted((math.dist((t['x'], t['y']), (s['x'], s['y'])), i) for i, t in enumerate(net['stations']) if t['name'] == s['name'] or t['name'].split(' (')[0] == s['name'])
        if same and same[0][0] < 450: net['stations'][same[0][1]]['platforms'].append(['Elizabeth', s['x'], s['y'], s['z']]); joined += 1
        else: net['stations'].append(dict(name=s['name'], x=s['x'], y=s['y'], ground=s['ground'], platforms=[['Elizabeth', s['x'], s['y'], s['z']]]))
    print('Elizabeth line:', len(extra['stations']), 'stations,', joined, 'shared with the Tube')
LN = sorted(net['line_colours'])
MASK_KM = 2.5                                      # how much land to keep either side of the track


def rdp(P, tol):
    """Ramer-Douglas-Peucker line simplification, any dimension."""
    if len(P) < 3: return P
    A = np.array(P, float); keep = {0, len(P) - 1}; todo = [(0, len(P) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2: continue
        d = A[b] - A[a]; q = A[a + 1:b] - A[a]; L = d @ d
        t = np.clip(q @ d / L, 0, 1) if L else np.zeros(len(q))
        e = np.linalg.norm(q - t[:, None] * d, axis=1); i = int(e.argmax())
        if e[i] > tol: i += a + 1; keep.add(i); todo += [(a, i), (i, b)]
    return [P[i] for i in sorted(keep)]


# ---- ways, and chains of ways that join end to end (so tunnels are drawn as long smooth tubes)
ways = []
for w in net['ways']:
    ways.append([w['cls'], sorted(LN.index(l) for l in w['lines']), [round(c, 1) for p in rdp(w['pts'], .15) for c in p]])
# open-air track in the source dips into valleys that it really crosses on viaducts: hold it up so it never falls faster than 1 in 40
at, idx, link, hold = {}, [], {}, set()
for w in ways:
    p = w[2]; ids = []
    for i in range(0, len(p), 3): k = (round(p[i] / 3), round(p[i + 1] / 3), round(p[i + 2] / 4)); ids.append(at.setdefault(k, len(at)) if i in (0, len(p) - 3) else at.setdefault((id(w), i), len(at)))
    idx.append(ids)
    if w[0] == 'U': hold |= {ids[0], ids[-1]}
lev = {}
for w, ids in zip(ways, idx):
    if w[0] == 'U' or 'Elizabeth' in [LN[l] for l in w[1]]: continue
    for i, k in enumerate(ids): lev[k] = max(lev.get(k, -99), w[2][3 * i + 2])
    for i, (a, b) in enumerate(zip(ids, ids[1:])): d = math.dist(w[2][3 * i:3 * i + 2], w[2][3 * i + 3:3 * i + 5]); link.setdefault(a, []).append((b, d)); link.setdefault(b, []).append((a, d))
def spread(start, step, better):
    best = dict(start); todo = [(-v if better > 0 else v, k) for k, v in best.items()]; heapq.heapify(todo)
    while todo:
        v, k = heapq.heappop(todo); v = -v if better > 0 else v
        if v != best[k]: continue
        for j, d in link.get(k, []):
            n = v + step * d
            if (n - best.get(j, -1e9 if better > 0 else 1e9)) * better > 1e-6: best[j] = n; heapq.heappush(todo, (-n if better > 0 else n, j))
    return best
if extra and extra.get('thames'):                  # over the river: level with the decks that surface.py draws
    import shapely; W = shapely.union_all([shapely.Polygon(q).buffer(0) for q in extra['thames']]); shapely.prepare(W)
    for w, ids in zip(ways, idx):
        if w[0] == 'U' or 'Elizabeth' in [LN[l] for l in w[1]]: continue
        on = {k for i, (a, b) in enumerate(zip(ids, ids[1:])) if W.intersects(shapely.LineString([w[2][3 * i:3 * i + 2], w[2][3 * i + 3:3 * i + 5]])) for k in (a, b)}; top = max([3.6] + [lev[k] for k in on])
        for k in on: lev[k] = top
for w, ids in zip(ways, idx):                      # Fulham Railway Bridge: the source lets the line sag at the north bank, so hold it level across, then down to Putney Bridge station
    for i, k in enumerate(ids):
        x, y = w[2][3 * i:3 * i + 2]
        if k in lev and -5790 < x < -5675 and -4906 < y < -4504: lev[k] = max(lev[k], 11.8 - .8 * min(1, max(0, (y + 4640) / 136)))
raised, room, most = spread(lev, -.025, 1), spread({k: 0. for k in hold if k in lev}, .02, -1), []
for w, ids in zip(ways, idx):
    if w[0] == 'U' or 'Elizabeth' in [LN[l] for l in w[1]]: continue
    for i, k in enumerate(ids):
        up = min(raised[k] - w[2][3 * i + 2], room.get(k, 99))
        if up > .1: most.append((round(up, 1), round(w[2][3 * i]), round(w[2][3 * i + 1]), LN[w[1][0]])); w[2][3 * i + 2] = round(w[2][3 * i + 2] + up, 1)
print('open-air track held up over valleys:', len(most), 'points, most', sorted(most)[::-1][:12])
end = lambda i, e: tuple(round(c) for c in (ways[i][2][:2] if e == 0 else ways[i][2][-3:-1]))
chains = [[i + 1] for i in range(len(ways))]       # signed, 1-based; negative = reversed
tail = lambda c, e: end(abs(c[e]) - 1, 0 if (c[e] > 0) == (e == 0) else -1)
z_at = lambda c, e: ways[abs(c[e]) - 1][2][2 if (c[e] > 0) == (e == 0) else -1]
while True:
    at = {}
    for i, c in enumerate(chains):
        w = ways[abs(c[0]) - 1]
        for e in (0, -1): at.setdefault((w[0], tuple(w[1]), tail(c, e)), []).append((i, e))
    done, new = set(), []
    for v in at.values():
        if len(v) != 2 or v[0][0] == v[1][0] or {v[0][0], v[1][0]} & done: continue
        (i, a), (j, b) = v; A, B = chains[i], chains[j]
        if abs(z_at(A, a) - z_at(B, b)) > 1.5: continue
        flip = lambda c: [-x for x in reversed(c)]
        new.append((flip(A) if a == 0 else A) + (flip(B) if b == -1 else B)); done |= {i, j}
    if not new: break
    chains = [c for i, c in enumerate(chains) if i not in done] + new

# ---- stations, checked against a second reading of TfL's figures
stations = [[s['name'], round(s['x'], 1), round(s['y'], 1), [[LN.index(l), round(x, 1), round(y, 1), round(z, 1)] for l, x, y, z in s['platforms']]] for s in net['stations']]
other = {}
for s in load(check)['stations']: other.setdefault(s['n'], []).append(s)
key = {'Hammersmith & City': 'hammersmith', 'Waterloo & City': 'waterloo'}; d = []
for s in net['stations']:
    for l, x, y, z in s['platforms']:
        if l == 'Elizabeth': continue              # both datasets hold the same estimates
        v = [abs(z - o['lv'][key.get(l, l.lower())]) for o in other.get(s['name'], []) if key.get(l, l.lower()) in o.get('lv', {})]
        if v: d.append((min(v), s['name'], l, s['ground'] - z))
deep = [x for x in d if x[3] > 10]
print(f"stations {len(stations)}, names unique: {len({s[0] for s in stations}) == len(stations)}")
print(f"platform levels compared {len(d)}: within 0.2 m {sum(x[0] < .2 for x in d)}, within 1 m {sum(x[0] < 1 for x in d)}")
print(f"platforms deeper than 10 m {len(deep)}: within 0.2 m {sum(x[0] < .2 for x in deep)}; others {[x[:3] for x in deep if x[0] >= .2]}")

# ---- terrain, kept only near the track
T = load(src + '/terrain.json'); A = np.fromfile(src + '/terrain.bin', '<i2').reshape(T['h'], T['w']); print('false pits filled:', int(terrain.mend(A).sum()), 'cells')
if extra:
    P = np.array(extra['terrain']); L, Rt = max(0, -int(P[:, 0].min())), max(0, int(P[:, 0].max()) - T['w'] + 1); Up, Dn = max(0, -int(P[:, 1].min())), max(0, int(P[:, 1].max()) - T['h'] + 1)
    A = np.pad(A, ((Up, Dn), (L, Rt)), constant_values=-32768); A[P[:, 1] + Up, P[:, 0] + L] = P[:, 2]; T['w'] += L + Rt; T['h'] += Up + Dn; T['xll'] -= L * 100; T['yll'] -= Dn * 100
ox, oy = T['origin_osgb']; X = T['xll'] + np.arange(T['w']) * 100 + 25 - ox; Y = T['yll'] + T['h'] * 100 - np.arange(T['h']) * 100 - 25 - oy
terrain.level(A, X, Y, (11790, -14), (13290, 25), 160, 330)                  # City Airport's runway
terrain.level(A, X, Y, (-625, 9635), (-625, 9635), 210, 560)        # Alexandra Palace: its terrace is lost on the 100 m grid, and the stretched slope would swallow half the building
near = np.zeros(A.shape, bool); R = MASK_KM * 1000; k = int(R // 100)
gy, gx = np.mgrid[-k:k + 1, -k:k + 1]; disc = gx ** 2 + gy ** 2 <= k * k
for i, j in {(int((Y[0] - w[2][n + 1]) // 100), int((w[2][n] - X[0]) // 100)) for w in ways for n in range(0, len(w[2]), 3)}:
    a, b, c, e = max(i - k, 0), min(i + k + 1, T['h']), max(j - k, 0), min(j + k + 1, T['w'])
    near[a:b, c:e] |= disc[a - i + k:b - i + k, c - j + k:e - j + k]
near = terrain.fill_holes(terrain.close(near, 13)); rows, cols = np.where(near.any(1))[0], np.where(near.any(0))[0]; r0, r1, c0, c1 = rows[0], rows[-1] + 1, cols[0], cols[-1] + 1
near &= A > -32768; G = np.where(near, A, -32768)[r0:r1, c0:c1]
ok = lambda x, y: 0 <= (i := int((Y[0] - y) // 100)) < T['h'] and 0 <= (j := int((x - X[0]) // 100)) < T['w'] and near[i, j]

# ---- river and main roads
th = water['polys']['thames']; V = np.array(th['v']).reshape(-1, 3); tri = np.array(th['i']).reshape(-1, 3)
main = None
if extra and extra.get('thames'):                  # only the Thames itself: its creeks are painted on the ground, which is higher than the river
    import shapely; main = shapely.union_all([shapely.Polygon(q).buffer(0) for q in extra['thames']]).buffer(12); shapely.prepare(main); core = main.buffer(-14); shapely.prepare(core); tri = [t for t, a in zip(tri, shapely.contains_xy(main, V[tri, 0].mean(1), V[tri, 1].mean(1))) if a]
tri = [t for t in tri if all(ok(*V[i][:2]) for i in t)]; used = sorted({int(i) for t in tri for i in t}); new = {u: i for i, u in enumerate(used)}
river = [[round(float(c), 1) if n == 2 else round(c) for u in used for n, c in enumerate(V[u])], [new[int(i)] for t in tri for i in t]]
C, O = roads['major']['c'], roads['major']['o']; streets = []
for i, e in zip(O, O[1:] + [len(C) // 2]):
    cur = []
    pts = [C[2 * j:2 * j + 2] for j in range(i, e)]
    if main is not None and len(pts) > 1 and (l := shapely.LineString(pts)).intersects(core): pts = [p for q in shapely.get_parts(l.difference(core)) if q.length > 25 for p in [list(c) for c in q.coords] + [None]]        # tunnels and ferries: no road on the water
    for p in pts + [None]:
        if p and ok(*p): cur.append(p)
        else:
            if len(cur) > 1: streets.append([round(c) for q in rdp(cur, 12) for c in q])
            cur = []

# ---- landmarks: WGS84 -> local metres, by a quadratic fit through the stations
F = lambda lon, lat: np.array([1, lon + .1, lat - 51.5, (lon + .1) ** 2, (lat - 51.5) ** 2, (lon + .1) * (lat - 51.5)])
pairs = [(o['ll'], s['x'], s['y']) for s in net['stations'] for o in other.get(s['name'], []) if len(other[s['name']]) == 1]
M = np.array([F(*p[0]) for p in pairs]); B = np.array([p[1:] for p in pairs]); K = np.linalg.lstsq(M, B, rcond=None)[0]
print('landmark fit: median error', round(float(np.median(np.linalg.norm(M @ K - B, axis=1))), 1), 'm')
marks = [['The Shard', 51.5045, -.0865, 310], ["St Paul's Cathedral", 51.5138, -.0984, 111], ['Elizabeth Tower', 51.5007, -.1246, 96], ['London Eye', 51.5033, -.1196, 135],
         ['BT Tower', 51.5215, -.1389, 177], ['One Canada Square', 51.5049, -.0195, 235], ['Wembley Stadium', 51.5560, -.2795, 133], ["Nelson's Column", 51.5077, -.1280, 52],
         ['Battersea Power Station', 51.4820, -.1446, 109], ['Tower Bridge', 51.5055, -.0754, 65]]
marks = [[n, *(round(float(c)) for c in F(lo, la) @ K), h] for n, la, lo, h in marks]

length = {}
for c, _, p in ways: length[c] = length.get(c, 0) + sum(math.dist(p[i:i + 2], p[i + 3:i + 5]) for i in range(0, len(p) - 3, 3)) / 1000
print('track km', {k: round(v) for k, v in length.items()}, '| ways', len(ways), 'chains', len(chains), '| land cells', int(near.sum()))
D = dict(lines=[[l, net['line_colours'][l]] for l in LN], ways=ways, chains=chains, stations=stations, marks=marks,
         terrain=dict(w=int(c1 - c0), h=int(r1 - r0), x0=float(X[c0]), y1=float(Y[r0]), b=base64.b64encode(G.astype('<i2').tobytes()).decode()), river=river, streets=streets)
dump = lambda v: json.dumps(v, separators=(',', ':'), ensure_ascii=False)
with open(out, 'w') as f:
    f.write('window.TUBE = {\n' + ',\n'.join(f'"{k}":' + ('[\n' + ',\n'.join(map(dump, v)) + ']' if k in ('ways', 'stations') else dump(v)) for k, v in D.items()) + '};\n')
print({k: f'{len(dump(v)) // 1000}K' for k, v in D.items()})
