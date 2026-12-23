"""St Pancras International: Barlow's arched shed, the flat glazed extension over the long trains, and the Gothic Midland Grand hotel.

Own axes: u metres north along the platforms from the south end of the shed, v metres east; both read off the mapped outline of the station.
"""
import math

SKIP = ['St Pancras International Station', 'St Pancras Renaissance London Hotel', '3d30daf7-a05c-4f12-a36d-8c889d5e06dc']      # the last is a nameless slab mapped across the tracks
LABELS = [['St Pancras clock tower', -13, 2514, 90]]
GZ, UX, UY = 18.3, -.459, .888; TURN = math.degrees(math.atan2(UY, UX))
RAIL, PLAT = 5.8, 6.9                                                                      # the trains run a storey above the street, on the brick undercroft
MID, HALF, CROWN = -1.4, 36.8, 35.5                                                        # the shed: centre line, half span, top
BRICK, STONE, SLATE, GLASS, STEEL, WHITE, BLUE, GOLD, LEAD, CONC, DARK = 10, 1, 6, 3, 8, 9, 12, 11, 7, 5, 4


def xy(u, v): return -52 + UX * u + UY * v, 2514 + UY * u - UX * v


class Site:
    def __init__(s, c): s.c = c
    def box(s, u, v, du, dv, lo, h, col, turn=0, **k): s.c.box(*xy(u, v), du, dv, lo, h, col, TURN - turn, gz=GZ, **k)
    def prism(s, pts, lo, h, col, **k): s.c.prism([xy(*p) for p in pts], lo, h, col, gz=GZ, **k)
    def beam(s, a, b, t, col): s.c.beam((*xy(a[0], a[1]), a[2]), (*xy(b[0], b[1]), b[2]), t, col, GZ)
    def path(s, pts, t, col): [s.beam(a, b, t, col) for a, b in zip(pts, pts[1:])]
    def drum(s, u, v, r, lo, h, col, n=8, **k): s.c.drum(*xy(u, v), r, lo, h, col, n, gz=GZ, **k)
    def wall(s, a, b, t, lo, h, col, **k):
        """upright slab from a to b"""
        s.box((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, math.hypot(b[0] - a[0], b[1] - a[1]), t, lo, h, col, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])), **k)


def arch(f):
    """height of the shed's outer skin at the fraction f of the half span: full haunches and Barlow's slight point"""
    return PLAT + (CROWN - 1.1 - PLAT) * (1 - f ** 2.25) ** .56 + 1.1 * max(0, 1 - f / .3)


FR = [1, .98, .91, .8, .68, .54, .38, .2, 0]


def ring(u, out=0): return [(u, MID + s * (HALF + out) * f, arch(f) + out) for s, F in ((-1, FR), (1, FR[-2::-1])) for f in F]


def shed(s):
    U0, U1 = 1, 208; L = U1 - U0; um = (U0 + U1) / 2
    for i, (a, b) in enumerate(zip(FR, FR[1:])):                                            # each facet is one side of a long low gable; its other half stays hidden inside
        for k in (-1, 1) if b else (1,):
            s.box(um, MID + k * HALF * b, L, 2 * HALF * (a - b), arch(a) - .3, arch(b), SLATE if a > .69 else GLASS, roof=3, rh=arch(b) - arch(a))
    n = 24
    for i in range(n + 1):                                                                  # the lattice ribs, 8.6 m apart, pale blue
        u = U0 + .4 + (L - .8) * i / n; s.path(ring(u, .25), .9, BLUE)
        if i < n:
            for j in (1, 2): s.path([p for p in ring(u + (L - .8) / n * j / 3, .15) if p[2] > arch(.69)], .42, WHITE)      # ridge-and-furrow glazing
    for f, t, col in ((0, 1.1, LEAD), (.2, .5, WHITE), (.38, .5, WHITE), (.54, .5, WHITE), (.68, 1.2, LEAD), (.91, .5, LEAD)):
        for k in (-1, 1) if f else (1,): v = MID + k * HALF * f; s.beam((U0, v, arch(f) + .4), (U1, v, arch(f) + .4), t, col)
    for u, sg in ((U0 - .6, -1), (U1 + .6, 1)):                                             # glazed gables under a deep blue arch
        low = 25 if sg < 0 else 13.5; m = 22
        for i in range(m):
            f0, f1 = -1 + 2 * i / m, -1 + 2 * (i + 1) / m; h = arch(max(abs(f0), abs(f1))) - .6
            if h > low + 1: s.box(u, MID + HALF * (f0 + f1) / 2, .5, HALF * 2 / m, low, h, GLASS)
            if arch(abs(f0)) > low + 1: s.beam((u + sg * .5, MID + HALF * f0, low), (u + sg * .5, MID + HALF * f0, arch(abs(f0)) - .3), .45, WHITE)
        for h in range(int(low), 34, 5):
            f = next(q / 100 for q in range(100, -1, -1) if arch(q / 100) >= h); s.beam((u + sg * .55, MID - HALF * f, h), (u + sg * .55, MID + HALF * f, h), .6 if h > low + 1 else 1.2, BLUE)
        s.path([(p[0], p[1], p[2] + .1) for p in ring(u + sg * .5, -.2)], 1.7, BLUE)
    # brick flanks: the undercroft arcade with the tall blind arches of the wall above
    for k, v in ((1, 38.2), (-1, -40.6)):
        s.box(um, v, L, 3.6, RAIL, 13.6, BRICK); s.box(um, v, L + .4, 4.6, 13.7, 14.6, STONE); s.box(um, v + k * 1.7, L, .9, 14.7, 15.7, BRICK)
        for i in range(n + 1): u = U0 + 1 + (L - 2) * i / n; s.box(u, v + k * 1.9, 1.5, 1.6, .3, 13.5, BRICK) if k > 0 else 0; k > 0 and s.box(u, v + k * 1.9, 1.9, 2, 14.8, 16.8, STONE, roof=1, rh=1.2)
    for i in range(n):
        u = U0 + 1 + (L - 2) * (i + .5) / n
        for lo, h, w in ((.4, 4.6, 5.2),): s.box(u, 40.55, w, .7, lo, h, DARK if i % 2 else SLATE); s.path([(u - 2.9, 41.0, 3.7), (u - 1.7, 41, 5.0), (u, 41, 5.5), (u + 1.7, 41, 5.0), (u + 2.9, 41, 3.7)], .55, STONE)
        s.box(u, 40.05, 3, .5, 7.6, 11.6, GLASS); s.path([(u - 1.8, 40.4, 10.6), (u - 1.1, 40.4, 11.9), (u, 40.4, 12.4), (u + 1.1, 40.4, 11.9), (u + 1.8, 40.4, 10.6)], .5, STONE)
    s.box(um, 40.4, L, 1.2, 6.1, 6.8, STONE)


ROWS = (-46.2, -20.6, 1.2, 25.6, 42.5, 57.2)


def extension(s):
    a, b, w, e = 214, 447, -50.5, 60.6; um = (a + b) / 2; vm = (w + e) / 2; T = 18.4
    s.box(um, vm, b - a, e - w, T - 1.1, T, WHITE); s.box(um, vm, b - a + 2.4, e - w + 2.4, T - .8, T - .3, STEEL)                          # the thin flat roof, its edge a sharp line
    n = 24; p = (b - a - 6) / n
    for i in range(n):                                                                      # north lights: louvred ridges from side to side
        u = a + 3 + p * (i + .5); s.box(u + 1.3, vm, p * .52, e - w - 7, T + .1, T + 2.5, GLASS, roof=3, rh=2.2); s.box(u - 2.9, vm, 1.5, e - w - 7, T + .1, T + .9, STEEL)
        s.beam((u + 1.3, w + 3.5, T + 2.6), (u + 1.3, e - 3.5, T + 2.6), .45, WHITE)
    for v in ROWS[1:-1]: s.beam((a + 1, v, T + 2.7), (b - 1, v, T + 2.7), .8, WHITE)
    for v in ROWS:                                                                          # slim columns, each branching to the roof
        for i in range(8):
            u = a + 6 + (b - a - 12) * i / 7; s.drum(u, v, .55, RAIL, T - 1.2, WHITE, 8)
            for k in (-1, 1): s.beam((u, v, T - 5.5), (u + k * 4.5, v, T - 1.3), .45, WHITE)
        s.beam((a, v, T - 1.5), (b, v, T - 1.5), .7, STEEL)
    for v, k in ((w + 1.2, -1), (e - 1.4, 1)):                                              # side walls: glass above a stone base, open at the top
        s.box(um + 1, v, b - a - 4, .5, 7.2, 13.6, GLASS)
        for i in range(30): u = a + 4 + (b - a - 8) * i / 29; s.beam((u, v + k * .45, 6.2), (u, v + k * .45, T - 1.2), .4, STEEL)
        for h in (7.2, 10.4, 13.7): s.beam((a + 2, v + k * .4, h), (b - 1, v + k * .4, h), .45, WHITE)
    s.box(210.9, -1.2, 5.4, 88, RAIL, 13.2, GLASS); s.box(211, -1.2, 5.8, 89, 13.3, 14, WHITE)                                              # the link between old and new
    for i in range(13): u = a + 8 + i * 17.8; s.box(u, e - 1.2, 11, 1.4, .5, 4.6, DARK)     # shopfronts to Pancras Road


# platforms as mapped: two long edges, west and east, as (u, v) pairs
PLATFORMS = [((30.6, -5.4), (254, -7), (526, -14), (526, -4.8), (30.8, 1.6)), ((30.6, 9.3), (105, 8.1), (526, 1.4), (526, 10.5), (30.6, 16.4)), ((30.5, 24.1), (526, 17.3), (526, 23.8), (518, 25.1), (30.4, 31.1)),
             ((258, -33.1), (526, -40), (526, -34.2), (258, -26.6)), ((258, -19.7), (526, -28.3), (526, -20.8), (258, -13.2)), ((254, 37.3), (292, 37.2), (444, 34.9), (571, 33.8), (571, 42.3), (292, 44.3), (292, 51.8), (571, 49.1), (570, 54.6), (292, 56.7), (254, 57.2))]
TRACKS = [((32, -8), (244, -7.8), (524, -15.7)), ((33, 3.9), (80, 3.8), (524, -3)), ((33, 6.8), (80, 6.1), (524, .2)), ((33, 19), (80, 18.1), (524, 11.8)), ((33, 20.7), (80, 19.9), (524, 15.7)), ((33, 33.4), (80, 33.4), (527, 27.9)),
          ((259, -35), (444, -39.7), (526, -42)), ((259, -25), (444, -29.9), (526, -32.2)), ((259, -21.7), (444, -27.1), (524, -29.5)), ((253, -11.3), (444, -17.1), (524, -19.4)), ((294, 49.1), (444, 48.1), (578, 47.5)), ((294, 46.4), (444, 45.5), (578, 43.9)), ((294, 37.1), (444, 34.4), (571, 32.7))]


def along(t, u):
    for a, b in zip(t, t[1:]):
        if u <= b[0]: break
    return a[1] + (b[1] - a[1]) * (u - a[0]) / (b[0] - a[0])


def train(s, track, u0, cars, L, body, band, nose):
    for i in range(cars):
        a, b = u0 + i * L + .4, u0 + (i + 1) * L - .4; end = i in (0, cars - 1); p, q = (a, along(track, a)), (b, along(track, b)); r = b - a
        if end: d = 1 if i else -1; m = b - 6 if i else a + 6; tip = b if i else a; p, q = ((a, p[1]), (m, along(track, m))) if i else ((m, along(track, m)), (b, q[1])); s.wall((m, along(track, m)), (tip, along(track, tip)), 2.5, RAIL + .9, RAIL + 3.1, nose); s.wall((m, along(track, m)), (tip - 2.6 * d, along(track, tip)), 2.2, RAIL + 3.2, RAIL + 4.1, nose)
        s.wall(p, q, 2.9, RAIL + .8, RAIL + 4.6, body)
    ends = u0 + 6.5, u0 + cars * L - 6.5; n = 4                                             # the window band
    for i in range(n): a, b = (ends[0] + (ends[1] - ends[0]) * (i + k) / n for k in (0, 1)); s.wall((a, along(track, a)), (b, along(track, b)), 3.3, RAIL + 2.7, RAIL + 3.6, band)


def railway(s):
    s.prism([(0, -42.4), (62.5, -42.4), (65.5, -58.6), (97.5, -59.2), (97.8, -68.2), (148, -63.3), (206, -54.5), (208, -49.3), (444, -49.4), (578, -46), (640, -30), (640, 44), (578, 57), (444, 59.4), (213.4, 58), (213.4, 40.2), (0, 40.2)], 0, RAIL, BRICK)
    s.prism([(446, -48.6), (577, -45.2), (639, -29.2), (639, 43.2), (577, 56.2), (446, 58.6)], RAIL + .03, RAIL + .35, 15); s.prism([(209, -48), (445.4, -48), (445.4, 58), (214, 57), (209, 39)], RAIL + .03, RAIL + .35, 15)      # ballast
    s.prism([(66.5, -57), (99, -57.6), (99, -66.6), (148, -61.7), (205, -53), (206, -43.4), (66.5, -43.4)], RAIL + .2, 10.2, BRICK); s.prism([(68, -55.5), (101, -56), (101, -64.6), (148, -60), (203, -51.6), (204, -44.6), (68, -44.6)], 10.4, 11.4, GLASS)       # taxi side on Midland Road
    for p in PLATFORMS: s.prism(p, RAIL + .1, PLAT, STONE)
    for u in (470, 505, 540, 570):                                                          # overhead line gantries
        s.beam((u, -45.5, 14.2), (u, 57, 14.2), .6, STEEL)
        for v in (-45.5, -11.5 if u < 520 else -9, 30.5, 57): s.beam((u, v, RAIL), (u, v, 14.6), .6, STEEL)
    train(s, TRACKS[1], 112, 16, 24.4, WHITE, BLUE, WHITE); train(s, TRACKS[4], 118, 16, 24.4, BLUE, WHITE, BLUE); train(s, TRACKS[5], 36, 16, 24.4, WHITE, BLUE, WHITE); train(s, TRACKS[0], 40, 16, 24.4, BLUE, WHITE, BLUE)
    train(s, TRACKS[7], 292, 10, 23, STEEL, DARK, GOLD); train(s, TRACKS[9], 262, 7, 23, STEEL, DARK, GOLD); train(s, TRACKS[10], 300, 12, 20, BLUE, DARK, BLUE)


def dormers(s, a, b, n, out, base, size=2.8):
    """steep little gables along a roof slope; out = the direction they face"""
    face = math.degrees(math.atan2(out[1], out[0]))
    for i in range(n):
        f = (i + .5) / n; u, v = a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f; s.box(u, v, size * 1.9, size, base, base + 5.6, BRICK, face, roof=3, rh=3.2); s.box(u + out[0] * size * .95, v + out[1] * size * .95, .4, size * .5, base + .4, base + 2.4, WHITE, face)


def ridge(s, mid, half, lo, h):
    """steep slate roof along a bent line, mitred at the bends"""
    d = [math.atan2(b[1] - a[1], b[0] - a[0]) for a, b in zip(mid, mid[1:])]; side = []
    for i, (u, v) in enumerate(mid):
        a, b = d[max(i - 1, 0)], d[min(i, len(d) - 1)]; m = (a + b) / 2; w = half / math.cos((a - b) / 2); side.append(((u - w * math.sin(m), v + w * math.cos(m)), (u + w * math.sin(m), v - w * math.cos(m))))
    for i, ((a, b), (c, e)) in enumerate(zip(side, side[1:])): s.prism([a, b, e, c], lo, h, SLATE, roof=3, rh=h - lo - .3); s.beam((*mid[i], h + .1), (*mid[i + 1], h + .1), .6, LEAD)


def chimney(s, u, v, lo, h, turn=0):
    s.box(u, v, 3.2, 1.7, lo, h, BRICK, turn); s.box(u, v, 3.8, 2.3, h + .1, h + .8, STONE, turn)
    s.box(u, v, 2.6, .8, h + .9, h + 2, 0, turn)


def pinnacle(s, u, v, r, lo, body, top, cap=SLATE):
    s.drum(u, v, r, lo, body, BRICK); s.drum(u, v, r + .35, body + .1, body + .8, STONE); s.drum(u, v, r + .1, body + .9, top, cap, roof=1, rh=top - body - 1); s.beam((u, v, top - .5), (u, v, top + 1.6), .35, GOLD)


def hotel(s):
    E = 24; F, B = -23.8, -3.6                                                              # eaves; front and back of the range along Euston Road
    wing = [(-3.6, -57), (-23.8, -60.6), (-18.5, -68), (-18.7, -76), (-25, -82.4), (-30.9, -85.9), (-40.2, -88.4), (-49.2, -88), (-54.9, -90.5), (-56.2, -103.7), (-51, -107.6), (-38.9, -108.7), (-12.5, -100.9), (26.5, -89.1), (33.6, -88.2), (65.4, -79.1), (62.3, -62), (30, -70.5), (0, -78)]
    s.box((F + B) / 2, -7.5, B - F, 104, 0, E, BRICK); s.prism(wing, 0, E, BRICK); s.prism([(-3.3, -44.6), (61.8, -44.6), (62, -62.4), (30, -70), (0, -77), (-3.3, -57.5)], 0, 13, BRICK)
    front = [(F, 44), (F, -60.6), (-18.5, -68), (-18.7, -76), (-25, -82.4), (-30.9, -85.9), (-40.2, -88.4), (-49.2, -88)]; west = [(-51, -107.6), (-38.9, -108.7), (-12.5, -100.9), (26.5, -89.1), (33.6, -88.2), (65.4, -79.1)]
    for h, t in ((5, .7), (10.4, .5), (18.2, .5), (E, 1.2)): s.path([(u, v, h) for u, v in front], t, STONE); s.path([(u, v, h) for u, v in west], t, STONE)
    # the main front: steep slate roof, gables rising through the eaves, dormers above, a forest of chimneys
    s.box((F + B) / 2, -12.5, 18.6, 86, E + .2, 38, SLATE, roof=3, rh=13.4); s.beam(((F + B) / 2, -54, 38.1), ((F + B) / 2, 29, 38.1), .7, LEAD)
    for v in (24, 12.6, -10, -21.4, -44): s.box(F + 3.2, v, 7.6, 5.6, E - 3, 34.5, BRICK, roof=3, rh=6); s.box(F - .75, v, .4, 2.4, 21.2, 27.4, WHITE); s.path([(F - .7, v - 3.1, 28.3), (F - .7, v, 34.9), (F - .7, v + 3.1, 28.3)], .7, STONE); s.beam((F - .6, v, 34.4), (F - .6, v, 36.6), .45, STONE)
    s.box(F + 3.4, -1.2 - 31.4, 9.4, 9.6, E - 2, 39.5, BRICK, roof=3, rh=8.5); s.box(F - 1.4, -32.6, .5, 5, 22, 29.4, WHITE); s.path([(F - 1.4, -37.7, 30.6), (F - 1.4, -32.6, 39.9), (F - 1.4, -27.5, 30.6)], .8, STONE)      # the larger gable
    for v in (18.3, 6.8, -4.4, -15.8, -27.2, -38, -49.8): s.box(F + 6.2, v, 5, 2.4, 28, 33, SLATE, roof=3, rh=2.6); s.box(F + 3.55, v, .4, 1.4, 28.2, 30.4, WHITE)
    for v in (27.5, 15.5, 3.6, -8.2, -20, -32, -42): chimney(s, B - 5.5, v, 27, 42.4)
    for v in (9.6, -13, -38.8): chimney(s, F + 8.6, v, 30, 42)
    for i in range(20):                                                                     # tall stone-framed windows of the principal floors
        v = 29 - i * 4.5; s.box(F - .1, v, .9, 1.3, 11.2, 15, WHITE); s.box(F - .1, v, .9, 1.3, 5.9, 9.8, WHITE)
        if i % 2: s.box(F - .6, v + 2.25, 1.5, 1, .5, 20, BRICK); s.box(F - .5, v + 2.25, 1.9, 1.5, 20.8, 22.6, STONE, roof=1, rh=1.5)
    # the curved wing sweeping forward to the road, and the range up Midland Road
    ridge(s, [(63.5, -71.2), (-14, -91), (-50, -98.3)], 8, E + .2, 36); ridge(s, [(-10.8, -62), (-13, -83), (-30, -95)], 7.4, E + .3, 35.3)
    s.box(28, -54, 62, 15, 13.2, 18.5, SLATE, roof=3, rh=5.2)
    dormers(s, (-6, -96.6), (62, -78.2), 8, (.258, -.966), 24.4); dormers(s, (-21, -81), (-28.5, -87.6), 2, (-.62, .78), 24.4, 2.6); dormers(s, (-33, -89.7), (-48, -91.4), 2, (0, 1), 24.4); dormers(s, (-16, -101), (-46, -107), 4, (.18, -.98), 24.4)
    for u, v in ((0, -83.5), (16, -79.5), (32, -75.5), (48, -71.5)): chimney(s, u, v, 28, 40, 14.5)
    for u, v in ((-24, -89), (-43, -95.5)): chimney(s, u, v, 30, 42, 14)
    s.box(-51.4, -98, 11, 12, E - 1, 41, BRICK, roof=3, rh=9); s.box(-57.1, -98, .5, 3, 24.4, 31, WHITE)                                      # its end gable on Euston Road
    for v in (-104.6, -91.4): pinnacle(s, -55.4, v, 1.4, 10, 33, 42)
    for u, v in ((64.4, -79.2), (61.8, -64)): pinnacle(s, u, v, 1.4, 6, 29, 38)
    # west tower over the entrance: broad, hipped, four turrets
    tu, tv, w = -14.5, -62, 15; s.box(tu, tv, w, w, 0, 50, BRICK)
    for h in (24, 34, 40.5, 50): s.box(tu, tv, w + 1, w + 1, h, h + 1, STONE)
    s.box(tu, tv, w - 1.5, w - 1.5, 51.1, 69, SLATE, roof=1, rh=17); s.drum(tu, tv, 1, 66, 71, LEAD, roof=1, rh=3); s.beam((tu, tv, 70), (tu, tv, 76), .45, GOLD)
    for i in (-1, 1):
        for j in (-1, 1): pinnacle(s, tu + i * w / 2, tv + j * w / 2, 1.9, 14, 55, 66)
        for v in (-3.4, 0, 3.4): s.box(tu + i * (w / 2 + .1), tv + v, .7, 1.7, 41.8, 48.4, WHITE); s.box(tu + v, tv + i * (w / 2 + .1), 1.7, .7, 41.8, 48.4, WHITE); s.box(tu + i * (w / 2 + .1), tv + v, .7, 1.5, 35.4, 39.4, WHITE); s.box(tu + v, tv + i * (w / 2 + .1), 1.5, .7, 35.4, 39.4, WHITE)
        s.box(tu + i * 5.4, tv, 6, 4.4, 51.1, 59.5, BRICK, roof=3, rh=5); s.box(tu, tv + i * 5.4, 4.4, 6, 51.1, 59.5, BRICK, roof=3, rh=5)
    s.box(tu - 9.2, tv, 4.4, 9.6, 0, 13, STONE, roof=3, rh=4); s.box(tu - 11.5, tv, .6, 5, 1, 7.4, SLATE)
    # clock tower at the east end
    tu, tv, w = -15.5, 35.5, 10.6; s.box(tu, tv, w, w, 0, 56, BRICK)
    for h in (24, 32, 39.6, 43.4, 55.4): s.box(tu, tv, w + 1.1, w + 1.1, h, h + 1, STONE)
    s.box(tu, tv, w + .6, w + .6, 56.5, 58, STONE); s.box(tu, tv, w - 1, w - 1, 58.1, 79, SLATE, roof=1, rh=20.6); s.box(tu, tv, 3.4, 3.4, 67.2, 72.5, LEAD, roof=1, rh=2.6); s.drum(tu, tv, .7, 74, 80, LEAD, roof=1, rh=4); s.beam((tu, tv, 78), (tu, tv, 82.5), .5, GOLD)
    for i in (-1, 1):
        for j in (-1, 1): pinnacle(s, tu + i * w / 2, tv + j * w / 2, 1.35, 10, 60, 70)
    for k in range(4):
        a = math.pi / 2 * k; cu, su = round(math.cos(a)), round(math.sin(a)); P = lambda out, side, h: (tu + cu * out - su * side, tv + su * out + cu * side, h); r = w / 2; R = 3.3; m = 7
        for j in range(m):                                                                  # a round dial, built of strips
            z = -R + 2 * R * (j + .5) / m; hw = math.sqrt(R * R - z * z); p = P(r + .2, 0, 0); s.box(p[0], p[1], .7, 2 * hw, 50 + z - R / m, 50 + z + R / m, WHITE, math.degrees(a))
        s.path([P(r + .5, R * 1.04 * math.cos(q * math.pi / 8), 50 + R * 1.04 * math.sin(q * math.pi / 8)) for q in range(17)], .55, GOLD)
        s.beam(P(r + .75, 0, 50), P(r + .75, 0, 52.6), .4, SLATE); s.beam(P(r + .75, 0, 50), P(r + .75, 1.7, 49.3), .45, SLATE)
        for q in (-1.9, 1.9):
            p = P(r + .1, q, 0); s.box(p[0], p[1], .7, 1.8, 33.8, 39, WHITE, math.degrees(a)); s.box(p[0], p[1], .7, 1.8, 26, 31.2, WHITE, math.degrees(a))
        p = P(r - 1.6, 0, 0); s.box(p[0], p[1], 5.4, 4, 57.9, 65, BRICK, math.degrees(a), roof=3, rh=4.4); p = P(r + 1.2, 0, 0); s.box(p[0], p[1], .4, 1.6, 58.4, 61.4, WHITE, math.degrees(a))
    s.box(-13, 43.2, 18, 3.4, E + .1, 32, SLATE, roof=3, rh=6)
    # the terrace and carriage ramp in front
    s.prism([(-24.4, 45), (-24.4, -52), (-38, -52), (-38, 45)], 0, 3.6, BRICK); s.beam((-37.8, -52, 4.1), (-37.8, 45, 4.1), .9, STONE)
    for i in range(12): v = 41 - i * 8.2; s.box(-38, v, .7, 4.4, .2, 2.7, SLATE); s.box(-37.9, v + 4.1, 1.3, 1.3, 0, 5.2, STONE, roof=1, rh=.7); s.beam((-37.9, v + 4.1, 5), (-37.9, v + 4.1, 8.4), .3, SLATE); s.drum(-37.9, v + 4.1, .5, 8.3, 9.3, WHITE, 6)


def join(c):
    """for tools/rails.py, which draws the rails: the deck they stand on, their height above GZ, and the tracks as laid out here"""
    from shapely.geometry import LineString, Polygon; from shapely.ops import unary_union
    P = lambda q: Polygon([xy(*p) for p in q])
    return dict(gz=GZ, run=500, drawn=unary_union([P([(-5, -45), (522, -45), (522, 60), (-5, 60)])] + [LineString([xy(*p) for p in t]).buffer(2.5, cap_style='flat') for t in TRACKS]), tracks=[[xy(*p) for p in t] for t in TRACKS],
                bed=P([(0, -42.4), (208, -49.3), (444, -49.4), (578, -46), (640, -30), (640, 44), (578, 57), (444, 59.4), (0, 40.2)]), level=lambda x, y: RAIL + .75)


def build(c): s = Site(c); railway(s); shed(s); extension(s); hotel(s)
