"""Landmarks of section 4: Westminster's river edge, the South Bank, Tower Bridge, Canary Wharf, the O2."""
import math

PICK = {
    'Tate Modern': {'color': 15}, 'HMS Belfast': {'color': 8}, 'One Canada Square': {'color': 8}, 'White Tower': {'color': 1},
}
SKIP = ['The Shard', 'London Eye', 'The O2', 'Tower Bridge North Tower', 'Tower Bridge South Tower', '6f7179cf-0ec4-48af-a4d7-d5e997ed474e', 'Southern Gate', 'Northern Gate', "Bridgemaster's Dining Room",
        # plain bridge decks, laid again below with their own piers and arches
        'Lambeth Bridge', 'Westminster Bridge', 'Hungerford Bridge', 'Golden Jubilee Bridge', 'Waterloo Bridge', 'Southwark Bridge', 'Millennium Bridge', 'c0f8b729-d9a8-3984-90a0-43169b791bf7',
        'Blackfriars Bridge', 'Blackfriars Railway Bridge', 'Tower Bridge', 'London Bridge', 'Cannon Street Railway Bridge', 'London Blackfriars Railway Station', 'Blackfriars Station']
LABELS = [['Blackfriars station', 1524, 290, 28], ['Tower Bridge', 3473, -135, 66], ['The Shard', 2703, -272, 312], ['London Eye', 404, -457, 138], ['Big Ben', 72, -759, 98], ['The O2', 8933, -276, 102],
          ['Tate Modern', 1803, 87, 101], ['HMS Belfast', 3059, -29, 40], ['Tower of London', 3416, 148, 38], ['One Canada Square', 7350, -96, 238]]


RAIL = 4                                               # base of the railway bridges, the same as rails.py gives their tracks


class Line:
    """a bridge's own axes: u metres along from a, v metres to the left"""
    def __init__(s, c, a, b, gz):
        s.c, s.a, s.gz = c, a, gz; s.L = math.hypot(b[0] - a[0], b[1] - a[1]); s.d = ((b[0] - a[0]) / s.L, (b[1] - a[1]) / s.L); s.turn = math.degrees(math.atan2(s.d[1], s.d[0])); s.water = -18 - 4 * gz
    def at(s, u, v): return s.a[0] + s.d[0] * u - s.d[1] * v, s.a[1] + s.d[1] * u + s.d[0] * v
    def box(s, u, v, w, d, lo, h, col, **k): s.c.box(*s.at(u, v), w, d, lo, h, col, s.turn, gz=s.gz, **k)
    def p(s, u, v, h): return (*s.at(u, v), h)
    def beam(s, a, b, t, col): s.c.beam(s.p(*a), s.p(*b), t, col, s.gz)
    def curve(s, a, b, mid, t, col, n=10): return s.c.curve(s.p(*a), s.p(*b), mid, t, col, s.gz, n)


def arched(c, a, b, gz, width, spans, col, pier=14, ends=12, rise=7, rail=True):
    """deck on piers with an arch rib along both sides of every span"""
    l = Line(c, a, b, gz); l.box(l.L / 2, 0, l.L, width, -.6, 1.2, 14 if col in (10, 13) else col)
    if rail:
        for v in (-1, 1): l.box(l.L / 2, v * (width / 2 - .3), l.L, .6, 1.3, 2.5, col)
    step = (l.L - 2 * ends) / spans
    for i in range(spans + 1): l.box(ends + i * step, 0, 6, width + 3, l.water, -1, pier); [l.box(ends + i * step, v * (width / 2 + .5), 4, 1.8, -.9, 3.2, pier) for v in (-1, 1)]
    for i in range(spans):
        for v in (-1, 1):
            y = v * (width / 2 - .9); q = l.curve((ends + i * step + 2.8, y, -1.6 - rise), (ends + (i + 1) * step - 2.8, y, -1.6 - rise), -1.4, 1.6, col, 6); c.hangers([q[0], q[1], q[5], q[6]], -.7, .8, col, gz)
    return l


def tower_bridge(c):
    l = Line(c, (3416.5, -282.1), (3532.3, 17.3), .9); mid = (3473 - 3416.5) * l.d[0] + (-135 + 282.1) * l.d[1]; T = 41; S = T + 92          # towers 82 m apart, side spans 82 m
    l.box(l.L / 2, 0, l.L, 16, -.6, 1.2, 14)
    for v in (-1, 1): l.box(l.L / 2, v * 7.8, l.L, .5, 1.3, 2.6, 12)
    for side in (-1, 1):
        u = mid + side * T
        l.box(u, 0, 21, 34, l.water, -1.2, 14)                                                                                               # pier with pointed ends
        for e in (-1, 1): c.prism([l.at(u - 10.5, e * 17), l.at(u + 10.5, e * 17), l.at(u, e * 27)], l.water, -1.4, 14, gz=.9)
        for v in (-1, 1): l.box(u, v * 7.6, 15, 6.8, 1.3, 13, 1)                                                                             # road passes between two legs
        l.box(u, 0, 15, 22, 13, 40, 1)
        for h in (13, 22, 31, 39.4): l.box(u, 0, 16.2, 23.2, h - .5, h + .6, 14)                                                            # string courses
        c.prism([l.at(u + a, b) for a, b in ((-6.8, -10.2), (6.8, -10.2), (6.8, 10.2), (-6.8, 10.2))], 40.3, 58, 6, 1, 17, gz=.9)
        l.beam((u, 0, 57), (u, 0, 62), .7, 11)
        for a in (-1, 1): l.box(u + a * 6.3, 0, 3, 7, 40.2, 49, 1, roof=3, rh=4)                                                            # gables
        for a in (-1, 1): l.box(u, a * 9.5, 5.5, 3.4, 40.2, 48, 1, roof=3, rh=4)
        for a in (-1, 1):
            for b in (-1, 1): x, y = l.at(u + a * 7.6, b * 11.1); c.drum(x, y, 2.1, 1.3, 45, 1, 8, gz=.9); c.drum(x, y, 2.4, 45.2, 54, 6, 8, roof=1, rh=8, gz=.9); c.beam((x, y, 53.5), (x, y, 56), .4, 11, .9)
        w = mid + side * S                                                                                                                  # small gate tower on the bank
        for v in (-1, 1): l.box(w, v * 8, 9, 5, l.water, 11, 1); l.box(w, v * 8, 9.4, 5.4, 11.2, 16, 6, roof=1, rh=4.5)
        l.box(w, 0, 6.5, 11, 8, 12.5, 1, roof=3, rh=3)
        low = mid + side * (S - 24)
        for v in (-1, 1):
            y = v * 8.6; top = l.curve((u + side * 7, y, 33), (low, y, 4), 14.5, 1.5, 12, 12); bot = l.curve((u + side * 7, y, 29.5), (low, y, 3), 9, .9, 12, 12)     # stiffened chain
            for i in range(1, 12): c.beam(top[i], bot[i], .5, 9, .9); c.beam(bot[i], bot[i][:2] + (1.2,), .5, 9, .9)
            for i in range(11): c.beam(top[i], bot[i + 1], .4, 9, .9)
            l.beam((low, y, 4), (w - side * 4, y, 12), 1.5, 12)
    for v in (-5.6, 5.6):                                                                                                                    # the high walkways
        l.box(mid, v, 2 * T - 15.4, 3.4, 32.5, 36.8, 9); l.box(mid, v, 2 * T - 15.4, 3.9, 31.7, 32.4, 12); l.box(mid, v, 2 * T - 15.4, 3.9, 36.9, 37.5, 12)
        for s in (-1, 1): l.beam((mid + s * (T - 7.6), v, 25.5), (mid + s * (T - 19), v, 31.6), 1, 12)


def shard(c):
    gz = c.base(2700, -272, None); m = (2702, -271)
    out = [(2668, -283), (2684, -306), (2708, -309), (2731, -297), (2735, -262), (2720, -245), (2700, -235), (2677, -257)]
    c.prism(out, 0, 300, 3, 1, 299.5, gz=gz)
    for k, (a, col, h) in enumerate([(12, 8, 310), (57, 3, 306)]):                                                                           # leaning glass sheets that catch different light
        c.prism([(m[0] + 37 * math.cos(math.radians(a + i * 90)), m[1] + 37 * math.sin(math.radians(a + i * 90))) for i in range(4)], 0, h, col, 1, h - .5, gz=gz)
    c.prism([(2712, -312), (2732, -329), (2740, -310), (2726, -299)], 0, 70, 3, gz=gz)
    c.prism([(2731, -298), (2742, -283), (2735, -276), (2728, -284)], 0, 74, 4, gz=gz)


def eye(c):
    gz, z, r = -2.5, 71, 60; d, e = (.1, .995), (.995, -.1); at = lambda a, b, h: (404 + d[0] * a + e[0] * b, -457 + d[1] * a + e[1] * b, h)       # a along the wheel, b inland
    ring = lambda i, n, q, b: at(q * math.cos(i * 2 * math.pi / n), b, z + q * math.sin(i * 2 * math.pi / n))
    for b in (-3, 3): c.path([ring(i, 48, r, b) for i in range(49)], 1.1, 9, gz)
    c.path([ring(i, 48, r - 5, 0) for i in range(49)], 1.1, 9, gz)
    for i in range(48): c.beam(ring(i, 48, r, 3 if i % 2 else -3), ring(i, 48, r - 5, 0), .5, 9, gz)
    for i in range(32):
        c.beam(at(0, -4 if i % 2 else 4, z), ring(i, 32, r - 5, 0), .3, 9, gz); x, y, h = ring(i + .5, 32, r + 3.6, 0)
        c.drum(x, y, 2.3, h - 1.7, h + 2.3, 3, 8, roof=2, rh=1.6, gz=gz); c.drum(x, y, 2.5, h - 2.3, h - 1.8, 9, 8, gz=gz)
    c.beam(at(0, -6, z), at(0, 12, z), 3.4, 9, gz)
    for a in (-24, 24): c.beam(at(0, 11, z), at(a, 44, -4), 2.6, 9, gz); c.beam(at(0, 11, z), at(a * .5, 80, -4), .5, 9, gz)
    c.box(*at(0, 0, 0)[:2], 9, 100, -7.5, -4, 8, -5.7, gz=gz); c.box(*at(0, 0, 0)[:2], 6, 46, -3.9, -.6, 9, -5.7, gz=gz)


def dome(c):
    x, y, gz = 8933, -276, c.base(8933, -276, None); at = lambda i, r, h: (x + r * math.cos(math.radians(i * 30 + 15)), y + r * math.sin(math.radians(i * 30 + 15)), h)
    c.drum(x, y, 178, -8, 5, 5, 48, gz=gz); c.drum(x, y, 174, 5.2, 50, 9, 48, roof=2, rh=44, gz=gz)
    c.drum(x, y, 15, 49, 52, 8, 16, gz=gz)
    for i in range(12):
        c.beam(at(i, 96, 34), at(i, 112, 100), 3.4, 11, gz)
        for r, h in ((30, 50.5), (62, 47.5), (150, 27), (176, 6)): c.beam(at(i, 112, 98), at(i, r, h), .5, 9, gz)
        for s in (-.45, .45): c.beam(at(i, 112, 98), at(i + s, 150, 27), .4, 9, gz)


def hungerford(c):
    l = Line(c, (523.2, -223.9), (210.3, -71.7), RAIL); L = l.L; l.box(L / 2, 0, L, 22, -1.2, 1, 5)
    for v in (-10.6, 10.6):                                                                                                                  # lattice girders of the railway
        l.box(L / 2, v, L, .9, 5, 5.8, 8); n = 28
        for i in range(n): l.beam((L * i / n, v, 1), (L * (i + 1) / n, v, 5.2) if i % 2 == 0 else (L * i / n, v, 5.2), .5, 8); l.beam((L * i / n, v, 5.2), (L * (i + 1) / n, v, 1), .5, 8)
    for i in range(7):
        u = 26 + i * (L - 52) / 6; l.box(u, 0, 5, 26, l.water, -1.4, 10)
        for s in (-1, 1):                                                                                                                    # white masts leaning out, a fan of rods to each footbridge
            l.beam((u, s * 20.5, l.water), (u, s * 20.5, -1), 1.8, 9); l.beam((u, s * 20.5, -1), (u + 2, s * 29, 27), 1.3, 9)
            for k in (-21, -14, -7, 7, 14, 21): l.beam((u + 2, s * 29, 26.4), (u + k, s * 17.6, 1.4), .3, 9)
            l.beam((u + 2, s * 29, 26.4), (u, s * 11.5, 2), .35, 9)
    for s in (-1, 1): l.box(L / 2, s * 17.6, L, 4.7, -.2, .7, 9); l.box(L / 2, s * 19.8, L, .25, .8, 2, 8)


def millennium(c):
    l = Line(c, (1851.4, 112.8), (1855.2, 439.3), 1.7); l.box(l.L / 2, 0, l.L, 4, -.4, .6, 8); P = (90, 234); edge = (28, P[0], P[1], l.L - 6)
    for u in P:
        l.box(u, 0, 7, 11, l.water, -8, 5)
        for s in (-1, 1): l.beam((u, s * 1.5, -8.2), (u, s * 8, 3.4), 1.3, 8)
    for s in (-1, 1):
        for a, b in zip(edge, edge[1:]):
            q = l.curve((a, s * (8 if a in P else 4), 3.4 if a in P else .6), (b, s * (8 if b in P else 4), 3.4 if b in P else .6), .3, .5, 8, 14)
        for i in range(1, 40): u = i * l.L / 40; l.beam((u, s * 1.9, .2), (u, s * 5, .8), .3, 8)


def blackfriars(c):
    """the station that stands on the railway bridge: platforms, glass sides and a roof of solar panels, with an entrance on each bank"""
    l = Line(c, (1525.5, 157), (1523.5, 425), RAIL); L = l.L
    for v in (-13.6, 0, 13.6): l.box(L / 2, v, L - 8, 6.2 if v else 5, 1.7, 2.9, 5)
    for i in range(23):
        u = (i + .5) * L / 23
        for v in (-15.8, 0, 15.8): l.box(u, v, .5, .5, 1.3, 8.4, 8)
    for v in (-16.4, 16.4): l.box(L / 2, v, L, .3, 3.4, 8.2, 3)
    l.box(L / 2, 0, L, 35, 8.5, 9.3, 9)
    for i in range(23): u = (i + .5) * L / 23; [l.box(u, v, 9.6, 15.4, 9.4, 10.2, 4) for v in (-8.4, 8.4)]
    c.box(1540, 137, 48, 30, 0, 22, 3, -3); c.box(1540, 137, 50, 32, 22.1, 23.2, 9, -3); c.box(1523, 468, 54, 72, 0, 25, 3, -3); c.box(1523, 468, 56, 74, 25.1, 26.3, 9, -3)


def build(c):
    blackfriars(c)
    tower_bridge(c); shard(c); eye(c); dome(c); hungerford(c); millennium(c)
    for w, d in ((13.9, 7.2), (7.2, 13.9)): c.box(71.7, -759.2, w, d, 51.4, 58.6, 9, -6)                                                     # Big Ben's four clock faces
    arched(c, (79.2, -1423.7), (316.1, -1455.2), .6, 18, 5, 10)
    arched(c, (140.2, -735.4), (389.9, -740.3), 2.1, 26, 7, 13)
    arched(c, (696, -59.7), (474.8, 315.2), 7.1, 25, 5, 9, 5, 45, 8, False)
    arched(c, (1444.2, 437.2), (1449.3, 142.6), 1.3, 32, 5, 10, 14, 10)
    arched(c, (1530, 451.6), (1531, 152.7), RAIL, 34, 5, 8, 10, 10)
    arched(c, (2124.6, 86), (2202.1, 317.8), 1, 17, 5, 13, 14, 8)
    arched(c, (2637.7, 258.7), (2584.1, -17), 6.1, 32, 3, 5, 5, 22, 9, False)
    arched(c, (2357.5, 254.1), (2295.3, 26.3), RAIL, 32, 5, 5, 5, 10, 3)
