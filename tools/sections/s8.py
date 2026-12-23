"""South east: Thames Barrier, the cable car, ExCeL and Millennium Mills. London City Airport."""
import math

BARRIER = {'d6da9361': (11265.5, -611.5, 38, 7, 0), '291900b9': (11271, -650, 38, 8, 0), '8db90bb6': (11272.5, -689, 50, 9, 1), '6f15ec94': (11280.5, -729.5, 64, 12, 2), 'dd0d5164': (11290, -800.5, 64, 12, 2),
           'c7e245b3': (11298.5, -872.5, 64, 12, 2), 'eb0c2982': (11307.5, -944, 64, 12, 2), '4fb89275': (11315.5, -1015.5, 64, 12, 2), '8d2823d2': (11316.5, -1056.5, 50, 9, 1)}
SKIP = ['d6da9361-a4df-45d5-b699-903170801e28', '8db90bb6-5b26-4087-8f9d-a883d72a575f', '291900b9-d96d-4be9-a601-b6163fbf52c6', '6f15ec94-a3d6-4d6e-b1b5-f74dbddb8e80', 'dd0d5164-0f40-487d-95e0-47f25780c559', 'c7e245b3-2144-4f38-b96e-1eef5340e5d2', 'eb0c2982-ba8b-4e72-9fbc-e20205e4665b', '4fb89275-ee9e-4456-9a8f-fa2378ed4d34', '8d2823d2-c373-45ac-aeaf-e63cb8f0ff2e']        # the barrier's piers, rebuilt below
PICK = {
    'Millennium Mills': {'height': 38, 'color': 9},
    'Excel': {'height': 17, 'color': 9}, 'ICC London': {'height': 24, 'color': 9},
    'Royal Docks': {'height': 11, 'color': 3},
    '4689fcb4-7931-489e-b57b-fa03fdab583e': {'height': 11, 'color': 3, 'parts': False},
}
LABELS = [['London City Airport', 12400, 90, 30], ['Thames Barrier', 11299, -872, 34], ['Cable car', 9617, -182, 100], ['ExCeL London', 10760, 352, 46], ['Millennium Mills', 10810, 20, 48]]


def shell(c, x, y, a, length, width, lo, top):
    """a hood like an upturned boat: blunt at the west end, drawn out to a point at the east"""
    ca, sa = math.cos(a), math.sin(a); ring = []
    side = [(-.5, .0), (-.495, .16), (-.48, .27), (-.45, .36), (-.41, .43), (-.35, .48), (-.27, .5), (-.1, .48), (.12, .37), (.32, .2), (.5, .0)]
    for u, v in side + [(u, -v) for u, v in side[-2:0:-1]]: ring.append((x + u * length * ca - v * width * sa, y + u * length * sa + v * width * ca))
    c.prism(ring, lo, top, 8, roof=2, rh=top - lo - 1.5, gz=0)


def barrier(c):
    a = math.radians(6); ca, sa = math.cos(a), math.sin(a)
    for x, y, L, W, kind in BARRIER.values():
        at = lambda u, v=0: (x + u * ca - v * sa, y + u * sa + v * ca)
        l, w = L / 2, W / 2; hull = [(-l, 0), (-l + 3, -w * .7), (-l + 8, -w), (l - 8, -w), (l - 3, -w * .7), (l, 0), (l - 3, w * .7), (l - 8, w), (-l + 8, w), (-l + 3, w * .7)]
        c.prism([at(*p) for p in hull], -14, 7.5 if kind else 5.5, 5, gz=0)
        if kind == 2:
            shell(c, *at(2), a, 40, 11.4, 7, 25); shell(c, *at(-24), a, 12, 8, 7, 14)
            for v in (-6.6, 6.6): c.beam((*at(-9, v), 4), (*at(9, v), 11), 1.3, 11, gz=0)          # the yellow arms that swing the gates
        elif kind == 1: shell(c, *at(0), a, 26, 8.4, 7, 18)


S, N = (9307, -622), (9944, 282)
def cable_car(c):
    dx, dy = N[0] - S[0], N[1] - S[1]; D = math.hypot(dx, dy); ux, uy = dx / D, dy / D
    at = lambda f, v=0: (S[0] + dx * f - uy * v, S[1] + dy * f + ux * v)
    masts = [(.2, 88), (.585, 88), (.8, 62)]; GZ = 0
    for f, h in masts:
        x, y = at(f); lo = -14 if f < .3 else 0; k = 11
        r = lambda t: 2.3 + 4.2 * abs(t - .3) ** 1.3 * 1.5                                       # narrow low down, opening towards the head
        c.drum(x, y, 7, lo, 3.5, 5, n=12, gz=GZ)
        for s in range(6):
            p = [(x + r(i / k) * math.cos(s * math.pi / 3 + i * .33), y + r(i / k) * math.sin(s * math.pi / 3 + i * .33), 3 + (h - 5) * i / k) for i in range(k + 1)]; c.path(p, .95, 9, gz=GZ)
        for i in (4, 8, 11):
            z = 3 + (h - 5) * i / k; q = [(x + r(i / k) * math.cos(j * math.pi / 4), y + r(i / k) * math.sin(j * math.pi / 4), z) for j in range(9)]; c.path(q, .6, 9, gz=GZ)
        for e in (-3.5, 3.5): c.beam((*[a + b * e for a, b in zip(at(f, -8), (ux, uy))], h), (*[a + b * e for a, b in zip(at(f, 8), (ux, uy))], h), 1.1, 9, gz=GZ)
        for v in (-6, 6): c.beam((*[a - b * 7 for a, b in zip(at(f, v), (ux, uy))], h + .6), (*[a + b * 7 for a, b in zip(at(f, v), (ux, uy))], h + .6), 1, 8, gz=GZ)
    stops = [(.012, 24, 0)] + [(f, h + 1, 0) for f, h in masts] + [(.99, 9, 0)]
    for (f0, h0, _), (f1, h1, _) in zip(stops, stops[1:]):
        sag = 26 * ((f1 - f0) / .385) ** 2; n = max(6, round((f1 - f0) * 40)); z = lambda t: h0 + (h1 - h0) * t - 4 * t * (1 - t) * sag * .55
        for v in (-6, 6):
            c.path([(*at(f0 + (f1 - f0) * i / n, v), z(i / n)) for i in range(n + 1)], .35, 4, gz=GZ)
            m = max(2, round((f1 - f0) * D / 62))
            for i in range(m):
                t = (i + (.3 if v > 0 else .7)) / m; x, y = at(f0 + (f1 - f0) * t, v); q = z(t)
                c.beam((x, y, q - 3), (x, y, q), .3, 4, gz=GZ); c.drum(x, y, 1.6, q - 5.6, q - 3, 12, n=8, gz=GZ)


def excel(c):
    """two rows of white masts with ties holding up the hall roofs"""
    g = c.base(10760, 352, None)
    for x in range(10520, 11010, 35):
        for y, s in ((300, 1), (404, -1)):
            for e in (-2, 2): c.beam((x + e, y, 16), (x, y, 41), .9, 9, gz=g)
            for d in (-42, 42): c.beam((x, y, 40), (x, y + d, 17.5), .45, 8, gz=g)
    c.prism([(10500, 343), (11015, 343), (11015, 361), (10500, 361)], 16, 25, 3, roof=3, rh=6, gz=g)     # glazed central boulevard
    for x in (10560, 10660, 10760, 10860, 10960):                                                       # the old dockside cranes on the quay
        y = 221
        for a in (-3, 3):
            for b in (-3, 3): c.beam((x + a, y + b, 0), (x + a * .5, y + b * .5, 15), .7, 4, gz=g)
        c.box(x, y, 5, 5, 15, 20, 4, gz=g); c.beam((x, y, 19), (x + 7, y - 15, 38), .9, 4, gz=g); c.beam((x, y, 24), (x + 7, y - 15, 38), .4, 4, gz=g); c.beam((x, y, 20), (x, y, 25), .7, 4, gz=g)


def airport(c):
    """London City: one short runway on the strip between the docks, its apron and a row of small jets"""
    a, b = (11790, -14), (13290, 25); L = math.dist(a, b); n = 12; u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L); T = math.degrees(math.atan2(u[1], u[0])); at = lambda s, o: (a[0] + u[0] * s - u[1] * o, a[1] + u[1] * s + u[0] * o)
    gz = max(c.base(*at(s, o), None) for s in range(0, 1501, 50) for o in (-60, 0, 20)); box = lambda s, o, w, d, lo, h, col: c.box(*at(s, o), w, d, lo, h, col, T, gz=gz)
    box(L / 2, 0, L, 32, 0, .4, 6)
    for i in range(n * 2): box((i + .5) * L / n / 2, 0, 30, 1.2, .3, .7, 9)
    for s in (24, L - 24):
        for o in (-12, -9, -6, -3, 3, 6, 9, 12): box(s, o, 28, 1.5, .3, .7, 9)
    for i in range(14):
        x, y = at(345 + i * 40, -47); g = c.base(x, y, None)
        if i % 7 != 3: small(c, x, y, T + 90, gz)
    box(620, -40, 640, 44, 0, .3, 5); box(330, -20, 14, 20, 0, .35, 5); box(900, -20, 14, 20, 0, .35, 5)


def small(c, x, y, heading, gz):
    """a jet about 32 m long"""
    a = math.radians(heading); p = lambda u, v: (x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a))
    c.prism([p(16, 0), p(14, 1.3), p(-9, 1.5), p(-16, .4), p(-16, -.4), p(-9, -1.5), p(14, -1.3)], 1.6, 4.6, 9, gz=gz)
    for k in (-1, 1): c.prism([p(3, 1.3 * k), p(-2, 1.3 * k), p(-5, 13 * k), p(-3.4, 13 * k)], 2, 2.5, 8, gz=gz); c.beam((*p(3, 4.6 * k), 1.5), (*p(-.5, 4.6 * k), 1.5), 1.5, 4, gz=gz); c.prism([p(-13, .3 * k), p(-15.5, .3 * k), p(-16.5, 5.5 * k), p(-15.2, 5.5 * k)], 4.2, 4.6, 8, gz=gz)
    c.prism([p(-11, .2), p(-16, .2), p(-16, -.2), p(-11, -.2)], 4.6, 9.6, 12, gz=gz)


def build(c): barrier(c); cable_car(c); excel(c); airport(c)
