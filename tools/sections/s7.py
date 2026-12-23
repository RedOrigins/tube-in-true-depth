"""Section 7, south west: Heathrow, Kew, Wimbledon, Twickenham and the bridges from Putney to Richmond."""
import math
import numpy as np
from shapely.geometry import Polygon

T5A, T5B, T5C = (-25060, -4567), (-24618, -4646), (-24257.5, -4610.5)
CENTRE_COURT = 'e281c05c-46df-4b89-814f-b6c3982a40fa'; COURT_1 = 'aabca2c8-7266-4a5a-80f4-ce74d100d739'
TWICKENHAM = '4715cf67-7e02-4685-b2ec-c1f1d45a53d7'; TOWER = '31e3474c-297e-461c-a8c7-63e253156ede'
SKIP = ['Palm House', 'Pagoda', CENTRE_COURT, COURT_1, TWICKENHAM, TOWER,
        '2748e5ec-17c4-337e-b285-008b4857bc7b', 'ba17e7fc-0896-3d7b-9d12-fdc1ca26f69a', '95205cb1-6cac-3929-b326-275142c22b5f', '6a4a6b5b-2cfe-3cd5-9c1f-ab256ca131ae']     # low decks beside Fulham Railway Bridge: the line stands on arches there
PICK = {
    'Heathrow Terminal 5B': {'height': 11, 'color': 3, 'parts': False}, 'Heathrow Terminal 5C': {'height': 11, 'color': 3, 'parts': False},
    'Terminal 3': {'height': 17, 'color': 5}, 'Terminal 3, Pier 6': {'height': 14, 'color': 3}, 'Terminal 1': {'height': 14, 'color': 2},
    'Terminal 2A': {'height': 28, 'color': 9}, 'Terminal 4': {'height': 18, 'color': 8}, 'Heathrow Terminal 5 short stay car park': {'height': 20, 'color': 5, 'parts': False},
    'Temperate House': {'height': 8, 'color': 9, 'roof': 0}, 'Waterlily House': {'color': 9},
    'Kew Palace': {'height': 12.3, 'color': 10}, 'Syon House': {'height': 14, 'color': 1},
    '5a31baaf-e7b3-4eed-9a2e-24739ee64f5e': {'height': 58, 'color': 0, 'roof': 1, 'rh': 7},          # Kew Bridge standpipe tower
}
LABELS = [['Heathrow control tower', -23523, -4527, 92], ['Heathrow Terminal 5', -25060, -4567, 46], ['Great Pagoda, Kew', -11730, -4322, 54], ['Palm House', -11544, -3452, 24],
          ['Centre Court', -5956, -8347, 24], ['Twickenham Stadium', -14874, -6087, 40], ['Hammersmith Bridge', -7228, -2308, 24], ['Richmond Bridge', -12480, -5883, 10]]

TW_OUT = [(-14752, -6081.5), (-14822, -5982.7), (-14846, -5961.7), (-14882, -5952), (-14917, -5957.4), (-14990, -6012.6), (-15003.4, -6042.6), (-15003, -6077.6), (-14990, -6104.4), (-14915.6, -6206), (-14895.5, -6218), (-14880, -6223.7), (-14863, -6223.5), (-14833.7, -6217.5), (-14764, -6169.3), (-14750, -6144.4), (-14744, -6114.8)]
CC_OUT = [(-5884.7, -8353.7), (-5922.7, -8283.4), (-5939.8, -8279.4), (-6026.7, -8327.4), (-6031.7, -8336.9), (-5994.3, -8405.6), (-5979.1, -8417.2), (-5949.2, -8409.9), (-5918.5, -8393), (-5891.8, -8369.3)]
C1_OUT = [(-6012.5 + 61.5 * math.cos(i * math.pi / 14), -8188.3 + 61.5 * math.sin(i * math.pi / 14)) for i in range(28)]


def rect(x, y, w, d, turn, cut=0):
    """w by d outline, corners cut off by cut metres"""
    a = math.radians(turn); u, v = w / 2, d / 2; k = cut
    p = [(-u + k, -v), (u - k, -v), (u, -v + k), (u, v - k), (u - k, v), (-u + k, v), (-u, v - k), (-u, -v + k)] if k else [(-u, -v), (u, -v), (u, v), (-u, v)]
    return [(x + a_ * math.cos(a) - b * math.sin(a), y + a_ * math.sin(a) + b * math.cos(a)) for a_, b in p]


class Way:
    """places along and across a bridge from a to b"""
    def __init__(self, a, b, w, gz):
        self.a, self.w, self.gz = a, w, gz; self.L = math.dist(a, b); self.u = ((b[0] - a[0]) / self.L, (b[1] - a[1]) / self.L); self.turn = math.degrees(math.atan2(self.u[1], self.u[0]))
    def at(self, s, o=0, z=None):
        p = (self.a[0] + self.u[0] * s - self.u[1] * o, self.a[1] + self.u[1] * s + self.u[0] * o); return p if z is None else (*p, z)
    def box(self, c, s, o, l, w, lo, h, col, **k): c.box(*self.at(s, o), l, w, lo, h, col, turn=self.turn, gz=self.gz, **k)
    def parapets(self, c, s0, s1, col, h=2.7):
        for o in (-1, 1): self.box(c, (s0 + s1) / 2, o * (self.w / 2 + .7), s1 - s0, .7, -.6, h, col)
    def arches(self, c, piers, col, pier=4, spring=-9, crown=-1.4, n=9):
        """solid masonry between piers, hollowed by arches"""
        for s in piers: self.box(c, s, 0, pier, self.w + 2.4, -17.5, -.3, col)
        for s0, s1 in zip(piers, piers[1:]):
            s0 += pier / 2; s1 -= pier / 2; d = (s1 - s0) / n
            for i in range(n):
                f = (i + .5) / n * 2 - 1; z = spring + (crown - spring) * math.sqrt(1 - f * f)
                self.box(c, s0 + (i + .5) * d, 0, d, self.w - .6, z, 0, col)
            for o in (-1, 1):
                pts = [self.at(s0 + (s1 - s0) * (1 - math.cos(math.pi * i / 6)) / 2, o * (self.w / 2 - .2), spring + (crown - spring) * math.sin(math.pi * i / 6)) for i in range(7)]
                c.path(pts, .9, 1 if col != 1 else 14, gz=self.gz)


def hammersmith(c):
    w = Way((-7162.4, -2201), (-7292.6, -2415.8), 15.5, 4); t0, t1, G, A = 67, 189, 13, 11
    w.parapets(c, 4, 247, G, 3)
    for s in (t0, t1):
        w.box(c, s, 0, 9, 22, -18, -.6, 14)
        for o in (-9.4, 9.4):
            w.box(c, s, o, 4.6, 3.6, -.4, 14.5, G); w.box(c, s, o, 5.6, 4.6, 14.5, 15.5, A); w.box(c, s, o, 4, 3.2, 15.5, 18, G); w.box(c, s, o, 4.6, 3.8, 18, 21.5, G, roof=1, rh=3.2); w.box(c, s, o, .7, .7, 21, 23.5, A)
        w.box(c, s, 0, 3, 15.2, 11.3, 14.2, G); w.box(c, s, 0, 3.6, 14.2, 14.2, 14.9, A)
        for o in (-1, 1): c.beam(w.at(s, o * 7.4, 7.8), w.at(s, o * 3, 11.5), 1, G, gz=w.gz)
    for s in (17, 239):
        for o in (-9.4, 9.4): w.box(c, s, o, 6, 3.6, -6, 5.5, 14); w.box(c, s, o, 4.4, 2.8, 5.5, 7.5, G, roof=1, rh=1.6)
    for o in (-9, 9):
        for a, b, m in ((w.at(t0, o, 14.8), w.at(t1, o, 14.8), 3.6), (w.at(17, o, 4.8), w.at(t0, o, 14.8), 8.2), (w.at(t1, o, 14.8), w.at(239, o, 4.8), 8.2)):
            p = c.curve(a, b, m, .9, G, gz=w.gz, n=16 if m < 5 else 6); c.hangers(p, 1.5, .3, G, gz=w.gz)


def bridges(c):
    hammersmith(c)
    w = Way((-5908.7, -4577.5), (-6037.4, -4769.7), 28, 4); w.arches(c, [5, 45.5, 90.5, 140.5, 185.5, 225], 14, 5, -11, -1.8); w.parapets(c, 2, 229, 14)          # Putney
    for s in (45.5, 90.5, 140.5, 185.5):
        for o in (-13.6, 13.6): w.box(c, s, o, .8, .8, 2.7, 7, 4); w.box(c, s, o, 1.8, 1.8, 7, 8, 11)
    w = Way((-12434, -5837.6), (-12535, -5937), 10, 4); w.arches(c, [17, 34, 52, 74, 93, 111], 1, 3, -12, -1.4); w.parapets(c, 4, 138, 1, 2.9)                       # Richmond
    w = Way((-11188.6, -2734.2), (-11201.7, -2427.2), 16, 4.5); w.arches(c, [116, 157, 202, 245], 5, 5, -14, -1.6); w.parapets(c, 90, 270, 14)                         # Kew
    w = Way((-10010.5, -4151), (-9857, -3988), 27, 4.7); w.arches(c, [38, 82, 130, 174], 1, 5, -14, -1.6); w.parapets(c, 5, 218, 1)                                    # Chiswick
    w = Way((-13019.5, -5596.7), (-12964.3, -5526.4), 26, 4); w.arches(c, [2, 29, 60, 87], 5, 3, -11, -1.4); w.parapets(c, 1, 88, 5)                                # Twickenham
    w = Way((-8766, -4142), (-8871.5, -4045), 15, 4)                                                                                                                  # Barnes: three bowstring arches
    for s in (19, 57, 95, 133): w.box(c, s, 0, 4, 18, -17, -1.4, 0)
    for s in (19, 57, 95):
        for o in (-7.8, 7.8):
            p = c.curve(w.at(s + 1, o, 1.8), w.at(s + 37, o, 1.8), 8.6, .9, 8, gz=w.gz, n=10); c.hangers(p, 1.7, .4, 8, gz=w.gz)
    for a, b, wd, gz, piers, col in (((-10558, -2765), (-10665.4, -2941.7), 11, 4, [50, 77, 113, 148.5, 183, 205], 8), ((-12890.5, -5529), (-12970.5, -5644), 10, 4, [22, 54, 86, 118], 7), ((-5696, -4639), (-5773.4, -4898.4), 17, 12.3, [31, 75, 119, 163, 207, 251], 7)):
        w = Way(a, b, wd, gz)                                                                                                                                            # Kew and Fulham railway bridges: lattice girders, at the height of the District line
        for s in piers:
            for o in (-wd / 3, wd / 3): c.drum(*w.at(s, o), 2.1, -1 - gz * 4, -1.2, 7, n=10, gz=gz)
        for s0, s1 in zip(piers, piers[1:]):
            k = 4; d = (s1 - s0) / k
            for o in (-wd / 2 - .9, wd / 2 + .9):
                c.beam(w.at(s0, o, 5.4), w.at(s1, o, 5.4), .7, col, gz=gz); c.beam(w.at(s0, o, .6), w.at(s1, o, .6), .9, col, gz=gz)
                for i in range(k): z = (.8, 5.2) if i % 2 else (5.2, .8); c.beam(w.at(s0 + i * d, o, z[0]), w.at(s0 + (i + 1) * d, o, z[1]), .45, col, gz=gz)
    w = Way((-4153.8, -4947.7), (-4291.6, -4729), 18, 4); w.parapets(c, 20, 235, 12, 2.6)                                                                              # Wandsworth: plain blue girder
    for s in (80, 171): w.box(c, s, 0, 5, 20, -18, -2.2, 5)
    for o in (-6, 0, 6): w.box(c, 126, o, 205, 1.4, -2.2, -.5, 12)


def arched(c, x, y, w, d, lo, eaves, top, glass=3, roof=9, n=18):
    """long hall, its curved roof made of n narrow steps"""
    gz = c.base(x, y, None); c.box(x, y, w - 6, d - 6, lo, eaves, glass, gz=gz)
    for i in range(n):
        f = (i + .5) / n * 2 - 1; c.box(x + f * w / 2, y, w / n, d, eaves - 1.2, eaves + (top - eaves) * (1 - f * f) + .4, roof, gz=gz)


def plane(c, x, y, heading, s=1.0, tail=12):
    """airliner about 60 m long; heading in degrees anticlockwise from east"""
    a = math.radians(heading); gz = c.base(x, y, None); p = lambda u, v: (x + s * (u * math.cos(a) - v * math.sin(a)), y + s * (u * math.sin(a) + v * math.cos(a)))
    c.prism([p(30, 0), p(27, 2.2), p(22, 2.9), p(-16, 2.9), p(-30, .7), p(-30, -.7), p(-16, -2.9), p(22, -2.9), p(27, -2.2)], 2.2 * s, 7.8 * s, 9, gz=gz)
    for k in (-1, 1):
        c.prism([p(9, 2.5 * k), p(-3, 2.5 * k), p(-14, 28 * k), p(-10.5, 28 * k)], 3.4 * s, 4.3 * s, 8, gz=gz)
        c.prism([p(-21, 1 * k), p(-26, 1 * k), p(-30, 10 * k), p(-27, 10 * k)], 6 * s, 6.7 * s, 8, gz=gz)
        c.beam((*p(6, 9.5 * k), 2.5 * s), (*p(0, 9.5 * k), 2.5 * s), 2.6 * s, 4, gz=gz)
    c.prism([p(-20.5, .35), p(-29, .35), p(-29, -.35), p(-20.5, -.35)], 7 * s, 11 * s, tail, gz=gz); c.prism([p(-24.5, .3), p(-31, .3), p(-31, -.3), p(-24.5, -.3)], 11 * s, 17 * s, tail, gz=gz)


def heathrow(c):
    for a, b in (((-25198, -3925), (-21299, -3823)), ((-24985, -5334), (-21325, -5239))):                                                                                # runways in 130 m lengths that follow the ground
        L = math.dist(a, b); n = round(L / 130); u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L); turn = math.degrees(math.atan2(u[1], u[0])); side = 1 if a[1] < -5000 else -1
        for i in range(n):
            f = (i + .5) / n; x, y = a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f; l = L / n
            gz = max(float(np.nan_to_num(c.g(x + u[0] * l * k - u[1] * o, y + u[1] * l * k + u[0] * o))) for k in (-.5, -.25, 0, .25, .5) for o in (-25, 0, 25))
            c.box(x, y, l, 50, 0, .4, 6, turn=turn, gz=gz); c.box(x, y, 75, 1.8, .3, .8, 9, turn=turn, gz=gz)
            if i in (0, n - 1):
                e = -45 if i == 0 else 45
                for o in range(-18, 19, 4):
                    if o: c.box(x + u[0] * e - u[1] * o, y + u[1] * e + u[0] * o, 32, 1.9, .3, .8, 9, turn=turn, gz=gz)
            tx, ty = x - u[1] * 185 * side, y + u[0] * 185 * side; gt = max(float(np.nan_to_num(c.g(tx + l * k, ty + o))) for k in (-.5, -.25, 0, .25, .5) for o in (-12, 12))
            c.box(tx, ty, l, 24, 0, .35, 5, turn=turn, gz=gt)
    arched(c, *T5A, 176, 396, 0, 24, 39)
    for k in range(-5, 6):
        for s in (-1, 1): c.beam((T5A[0] + s * 86.5, T5A[1] + k * 36, 0), (T5A[0] + s * 86.5, T5A[1] + k * 36, 23), 1.8, 9)
    arched(c, *T5B, 60, 300, 10.5, 15, 21, n=8); arched(c, *T5C, 48, 276, 10.5, 15, 21, n=8)
    # control tower: slim white mast on a three-cornered base, glass cab at the top
    x, y = -23523.5, -4527; gz = c.base(x, y, None)
    c.prism([(-23513, -4542), (-23504, -4524), (-23505, -4516), (-23511, -4511), (-23535, -4511), (-23542, -4519), (-23529, -4543), (-23520, -4547)], 0, 12, 3, gz=gz)
    c.drum(x, y, 2.9, 12, 68, 9, n=14, gz=gz)
    for i in range(3):
        a = math.radians(90 + i * 120); c.beam((x + 15 * math.cos(a), y + 15 * math.sin(a), 11), (x + 2.5 * math.cos(a), y + 2.5 * math.sin(a), 50), .7, 8, gz=gz)
    for r, lo, h, col in ((5, 66, 69, 9), (7.5, 69, 71.5, 9), (9.6, 71.5, 75, 4), (10.6, 75, 76, 9), (8.6, 76, 80.5, 4), (9.4, 80.5, 81.6, 9), (4, 81.6, 83, 8)): c.drum(x, y, r, lo, h, col, n=18, gz=gz)
    c.beam((x, y, 83), (x, y, 87), .6, 8, gz=gz)
    tails = [12, 12, 10, 12, 4, 12, 13, 12]; k = 0
    for px, head, ys in ((T5A[0] + 88 + 38, 180, range(-4735, -4390, 80)), (T5B[0] - 58 - 34, 0, range(-4780, -4500, 80)), (T5B[0] + 58 + 34, 180, range(-4780, -4500, 80)), (T5C[0] - 60 - 34, 0, range(-4735, -4480, 80)), (T5C[0] + 60 + 34, 180, range(-4735, -4480, 80))):
        for yy in ys: plane(c, px, yy, head, .95, tails[k % 8]); k += 1
    plane(c, -24300, -3901.5, 1.5, 1.1); plane(c, -23000, -5098, 181.5, 1.1, 10); plane(c, -22750, -5091, 181.5, 1); plane(c, -23900, -4076, 1.5, 1, 13)


def kew(c):
    x, y = -11730.2, -4322.4; gz = c.base(x, y, None); z = 0                                                                                                               # Great Pagoda: ten storeys, each a little smaller
    c.drum(x, y, 9.6, 0, .8, 1, n=8, gz=gz)
    for i in range(10):
        r = 7.2 - i * .36; h = 5.4 - i * .24; c.drum(x, y, r, z, z + h, 0, n=8, gz=gz)
        for a in range(0, 8, 2): t = math.radians(22.5 + a * 45); c.box(x + r * .925 * math.cos(t), y + r * .925 * math.sin(t), .5, 1.5, z + 1, z + h - 1.6, 9, turn=22.5 + a * 45, gz=gz)
        c.drum(x, y, r + 1.7, z + h - .9, z + h + (.5 if i < 9 else 3.2), 10 if i % 2 else 7, n=8, roof=1, rh=1.3 if i < 9 else 3.8, gz=gz); z += h
    c.beam((x, y, z + 2), (x, y, 50), .8, 11, gz=gz)
    x, y, t = -11721, -3947, -11; gz = c.base(x, y, None); a = math.radians(t); at = lambda v: (x - v * math.sin(a), y + v * math.cos(a))                                   # Temperate House: tall middle, lower wings
    c.box(x, y, 38, 58, 7.5, 12, 3, turn=t, gz=gz); c.box(x, y, 34, 54, 12, 19, 9, turn=t, roof=3, rh=6, gz=gz)
    for v in (-70, 70): c.box(*at(v), 15, 30, 7.5, 12.5, 9, turn=t, roof=3, rh=4, gz=gz)


def palm_house(c):
    x, y, t = -11544.5, -3452, 20; gz = c.base(x, y, None); a = math.radians(t); at = lambda u, v: (x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a))
    def vault(v, w, d, h, lo, n):
        for i in range(n):
            k = math.sqrt(1 - (i / n) ** 2.2); q = (1 - k) * w; c.prism(rect(*at(0, v), w - q, d - q, t, (w - q) * .22), lo + h * i / n, lo + h * (i + 1) / n + (.6 if i == n - 1 else 0), 9 if i % 2 else 3, gz=gz)
    for s in (-1, 1): vault(s * 37, 15.5, 37, 9.5, 0, 8)
    vault(0, 30, 44, 11, 0, 8); vault(0, 14, 28, 7.5, 11.2, 6)                                     # middle block with its raised second vault
    for s in (-1, 1): c.box(*at(s * 16, 0), 4, 7, 0, 6, 9, turn=t, gz=gz)


def bowl(c, out, x, y, turn, tiers, roof, skin, seat, grass, white=9):
    """stadium: tiers = [(opening w, d, height), ...] from the pitch up; roof = (opening w, d, underside, top)"""
    o = Polygon(out); gz = c.base(x, y, None)
    for i, (w, d, h) in enumerate(tiers): c.prism(list(o.buffer(-1.2 * (len(tiers) - 1 - i) - 1, join_style='mitre').exterior.coords)[:-1], 0, h, seat if i < len(tiers) - 1 else skin, gz=gz, holes=[rect(x, y, w, d, turn, w * .12)])
    c.prism(out, roof[2], roof[3], white, gz=gz, holes=[rect(x, y, roof[0], roof[1], turn, roof[0] * .1)])
    c.prism(rect(x, y, tiers[0][0] - .5, tiers[0][1] - .5, turn, tiers[0][0] * .12), .1, .5, grass, gz=gz)


def stadiums(c):
    bowl(c, CC_OUT, -5955.5, -8360, 27.8, [(24, 45, 3), (33, 54, 7), (42, 63, 11), (51, 72, 14.5)], (50, 70, 15, 17.5), 13, 13, 13)
    bowl(c, C1_OUT, -6012, -8188.6, 27.8, [(24, 45, 3), (33, 54, 7), (42, 63, 11), (51, 72, 14.5)], (50, 70, 15, 17.5), 13, 13, 13)
    for x, y in ((-5955.5, -8360), (-6012, -8188.6)):                                                                                                                       # white roof trusses parked at both ends, and the court
        a = math.radians(27.8); at = lambda u, v: (x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)); gz = c.base(x, y, None)
        for v in (-46, -41, -36, 36, 41, 46): c.curve((*at(-33, v), 17.8), (*at(33, v), 17.8), 22.5, 1.1, 9, gz=gz, n=8)
        for u in (-5.5, 5.5): c.box(*at(u, 0), .35, 23.8, .4, .85, 9, turn=27.8, gz=gz)
        for v in (-11.9, 0, 11.9): c.box(*at(0, v), 11.4, .35, .4, .9 if v else 1.5, 9, turn=27.8, gz=gz)
    x, y, t = -14874.5, -6088.5, 36.4
    bowl(c, TW_OUT, x, y, t, [(84, 148, 6), (108, 172, 14), (134, 196, 22), (150, 210, 29)], (112, 172, 31, 34), 5, 13, 13)
    a = math.radians(t); at = lambda u, v: (x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a)); gz = c.base(x, y, None)
    for v in (-50, -28, -11, 0, 11, 28, 50): c.box(*at(0, v), 69, .5 if abs(v) != 28 else .4, .4, .85, 9, turn=t, gz=gz)
    for v in (-51, 51):
        for u in (-2.8, 2.8): c.beam((*at(u, v), .5), (*at(u, v), 15), .4, 9, gz=gz)
        c.beam((*at(-2.8, v), 3), (*at(2.8, v), 3), .4, 9, gz=gz)


def build(c): bridges(c); heathrow(c); kew(c); palm_house(c); stadiums(c)
