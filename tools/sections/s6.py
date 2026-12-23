"""Section 6, north east: Tottenham Hotspur Stadium, the Alexandra Palace mast and roofs, old Highbury, Walthamstow's town hall, Epping Forest's trees."""
import math, os, sys
import numpy as np, pyarrow.compute as pc, pyarrow.parquet as pq, shapely
from pyproj import Transformer

SPURS = '2f96c735-f1f4-4df1-bc7b-fb15b7125b94'
OUTLINE = [(3771.8, 10963.6), (3759.5, 10957.8), (3741.8, 10944.4), (3727.4, 10925.0), (3719.4, 10905.3), (3710.4, 10857.7), (3716, 10815), (3725, 10795), (3741.8, 10773.0), (3759.8, 10754.3), (3779.8, 10739.1), (3790.0, 10734.3), (3811.1, 10729.1), (3827.9, 10729.0), (3845.4, 10732.7),
           (3869.6, 10744.9), (3879.8, 10753.5), (3896.9, 10773.7), (3908.8, 10795.7), (3916.4, 10824.1), (3918.3, 10846.6), (3915.5, 10885.5), (3910.2, 10907.0), (3900.0, 10929.7), (3887.7, 10946.1), (3876.5, 10955.8), (3863.6, 10963.7), (3841.4, 10970.1), (3828.2, 10971.0), (3794.1, 10969.2)]
PALACE = [(-745, 9572), (-748, 9559), (-708, 9516), (-660, 9512), (-557, 9609), (-516, 9657), (-510, 9708), (-551, 9751), (-595, 9756), (-649, 9695), (-754, 9601)]

PALACE_WALL = [(-745, 9572), (-740, 9567), (-748, 9559), (-708, 9516), (-699, 9525), (-694, 9520), (-682, 9537), (-660, 9512), (-557, 9609), (-560, 9613), (-516, 9657), (-523, 9664), (-514, 9672), (-525, 9684), (-514, 9694), (-519, 9699), (-510, 9708), (-551, 9751), (-560, 9742), (-565, 9747), (-576, 9736), (-595, 9756), (-649, 9695), (-754, 9601)]


def around(x, y, r):
    """ordinary buildings beside a landmark that lies too far from the tube to have got its streets"""
    f = os.path.join(sys.argv[2], 'bld_s6.pq'); f = f if os.path.exists(f) else os.path.join(sys.argv[2], 'bld.pq'); back = Transformer.from_crs(27700, 4326, always_xy=True); a = back.transform(530200 + x - r, 180400 + y - r); b = back.transform(530200 + x + r, 180400 + y + r)
    t = pq.read_table(f, columns=['id', 'geometry']); g = shapely.from_wkb(t['geometry'].to_numpy(zero_copy_only=False)); c = shapely.centroid(g); cx, cy = shapely.get_x(c), shapely.get_y(c); m = (cx > a[0]) & (cx < b[0]) & (cy > a[1]) & (cy < b[1]) & (shapely.area(g) * 111320 ** 2 * .621 > 110)
    return {i: {} for i in t['id'].filter(m).to_pylist()}


SKIP = [SPURS, '849bb8ad-f508-403b-bf48-c246bdc3c856']
PICK = {**around(3815, 10880, 430), **around(7560, 9500, 260),
        '7bfd92d9-4e67-4e2a-8cef-1c06f373d01e': {'height': 22, 'color': 4},                                  # Lilywhite House
        '75d3605c-7e6a-44b1-960f-e1b4aad233e7': {'height': 22, 'color': 3}, 'ee904722-fc46-4573-8eee-e9b6a6b03d37': {'height': 22, 'color': 3},     # Highbury Square, Arsenal's old ground
        'ceff2479-d271-4205-b696-1405fecd86d8': {'height': 24, 'color': 9}, '7c5c497a-7507-4cc7-a4bf-92e408366b1a': {'height': 22, 'color': 9},
        'e2df5bd7-79fb-457a-8879-d8d16831188e': {'height': 17.9, 'color': 1}, 'fa2459d4-a52d-4a7c-8aa6-03a8a7d8bc02': {'height': 14.7, 'color': 1}}
for k in SKIP: PICK.pop(k, None)
TREES = 12000                                       # Epping Forest and the Lea Valley need more than the usual number
LABELS = [['Tottenham Hotspur Stadium', 3815, 10850, 52], ['Alexandra Palace', -580, 9620, 60], ['Walthamstow Wetlands', 4760, 8700, 12], ['Epping Forest', 10400, 15600, 25], ['Waltham Forest Town Hall', 7506, 9512, 40]]


def stadium(c):
    P = np.array(OUTLINE); mid = np.array([3816.0, 10856.5]); gz = max(c.base(x, y, None) for x, y in OUTLINE + [tuple(mid)]); a = math.radians(5.4); u, v = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)])
    d = P - mid; ang = np.arctan2(d @ v, d @ u); k = 5; r = (np.abs(np.cos(ang) / 41) ** k + np.abs(np.sin(ang) / 61) ** k) ** (-1 / k); inner = mid + r[:, None] * np.column_stack([np.cos(ang), np.sin(ang)]) @ np.array([u, v])      # rounded oblong round the pitch
    ring = lambda f: inner + (P - inner) * f                                                                 # 0 beside the pitch, 1 the outer wall
    def band(f0, f1, lo, h, col): c.prism(ring(f1), lo, h, col, gz=gz, holes=[ring(f0)])
    c.prism(ring(.02), 0, .5, 13, gz=gz)
    for i, (f0, f1, h) in enumerate([(.0, .12, 3), (.12, .24, 7), (.24, .36, 11.5), (.36, .48, 17), (.48, .60, 23), (.60, .72, 29), (.72, .84, 34)]): band(f0, f1, 0, h, 12 if i != 3 else 9)
    band(.84, .95, 0, 12, 4); band(.84, 1.0, 12.3, 16, 9); band(.84, .97, 16.3, 24, 3); band(.84, 1.0, 24.3, 38, 8)      # glass foot, white band, glass, silver panels
    for f0, f1, lo, h in [(.80, .985, 38.3, 41), (.55, .88, 41.2, 43.5), (.30, .62, 43.7, 45.5), (.12, .36, 45.7, 47)]: band(f0, f1, lo, h, 9)       # roof rises towards the opening
    s = mid - v * 72; c.drum(*s, 1.6, 47.2, 49, 8, 8, gz=gz); c.drum(*s, 1.3, 49.2, 52, 11, 8, roof=2, rh=1.5, gz=gz); c.beam((*(s + v * .5), 51), (*(s + v * 2.6), 53.5), .9, 11, gz=gz); c.beam((*(s - v * .5), 51), (*(s - v * 2.2), 53), .7, 11, gz=gz)     # golden cockerel


def palace(c):
    """the whole palace, 0.6 m outside the plain outline that section 5 draws: that one starts at the foot of the hill and drowns in the stretched slope"""
    z = sorted(c.base(x, y, None) for x, y in PALACE + [(-625, 9635), (-580, 9592)]); gz = z[4]; top = 17.4
    ring = lambda d: np.array(shapely.buffer(shapely.Polygon(PALACE_WALL), d, join_style='mitre').exterior.coords)[:-1]
    c.prism(ring(4), -5, .4, 14, gz=gz); [c.prism(ring(4 + 4 * i), -45, -7 * i, 13, gz=gz) for i in range(1, 4)]; c.prism(ring(.6), .5, 17, 0, gz=gz); c.prism(ring(-1.5), 16, 17.35, 6, gz=gz)       # grass terraces down the slope, walls, slate
    hall = lambda q, h, col=6: c.prism(q, top, h, col, roof=3, rh=h - top - 1.5, gz=gz)
    hall([(-601, 9572), (-560, 9613), (-645, 9695), (-686, 9661)], 31); hall([(-545, 9681), (-530, 9693), (-572, 9735), (-586, 9723)], 25); hall([(-692, 9536), (-678, 9549), (-718, 9591), (-732, 9579)], 25)
    for x, y, h in [(-528, 9655, 27), (-699, 9530, 27), (-655, 9521, 24), (-563, 9606, 24)]: c.box(x, y, 13, 13, top, h, 0, 45, gz=gz); c.box(x, y, 14.5, 14.5, h + .3, h + 1.5, 1, 45, gz=gz); (x == -528) or c.box(x, y, 12, 12, h + 1.8, h + 8, 6, 45, roof=1, rh=6, gz=gz)
    x, y, lo, hi = -528, 9655, 28.5, 92; w = lambda z: 4.2 * (1 - (z - lo) / (hi - lo)) + .5; zs = [28.5, 38, 47, 55, 62, 68, 74]
    for sx, sy in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        c.path([(x + sx * w(z), y + sy * w(z), z) for z in zs], .7, 8, gz)
        for i, z in enumerate(zs[:-1]): z2 = zs[i + 1]; tx, ty = -sy, sx; c.beam((x + sx * w(z), y + sy * w(z), z), (x + tx * w(z2), y + ty * w(z2), z2), .35, 8, gz); c.beam((x + sx * w(z2), y + sy * w(z2), z2), (x + tx * w(z2), y + ty * w(z2), z2), .35, 8, gz)
    c.beam((x, y, 73), (x, y, hi), .9, 8, gz)
    for z in (77, 81, 85, 89): c.beam((x - 2.4, y, z), (x + 2.4, y, z), .4, 9, gz); c.beam((x, y - 2.4, z + .6), (x, y + 2.4, z + .6), .4, 9, gz)


def town_hall(c):
    gz = min(c.base(x, y, None) for x, y in ((7474, 9524), (7547, 9492), (7507, 9508))); t = -5
    c.box(7505, 9495.8, 30, 5, 0, 14.5, 9, t, gz=gz)
    c.box(7505, 9495.8, 32, 6, 14.8, 17.5, 1, t, gz=gz); c.box(7506, 9507, 9, 9, 18.2, 25, 1, t, gz=gz); c.box(7506, 9507, 7, 7, 25.3, 31, 7, t, gz=gz); c.box(7506, 9507, 4.6, 4.6, 31.3, 37, 7, t, roof=1, rh=3, gz=gz)


def build(c): stadium(c); palace(c); town_hall(c)
