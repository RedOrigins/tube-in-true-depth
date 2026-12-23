"""Section 3, Westminster to Battersea: landmarks set right on top of the real outlines."""
import math
from shapely.geometry import Polygon
import shapely

PICK = {
    'Buckingham Palace': {'color': 1},
    'Royal Albert Hall': {'color': 10},
    'Westminster Cathedral': {'color': 10},
    'Natural History Museum': {'color': 14, 'height': 16},
    'Victoria and Albert Museum': {'color': 10, 'height': 18},
    'Science Museum': {'color': 1, 'height': 22},
    'Harrods': {'color': 0, 'height': 27, 'parts': False},
    'Tate Britain': {'color': 1, 'height': 17},
    'Brompton Oratory': {'color': 1, 'height': 22},
    "Queen's Tower": {'color': 1, 'height': 68},
    'Banqueting House': {'color': 1, 'height': 23},
    "Nelson's Column": {'color': 1},
}
CATHEDRAL_DOMES = ['f50cd92e-6a02-32fe-bfdb-2edf74e0e83f', '803594b1-df0a-32c1-bfb8-bd3224b4ddca', '33168021-1e16-3ef6-9bec-6b9b14ba993f', '0d3fcc8d-5634-33f7-9700-b5a335fd5df6']   # lying on the ground in the data
SKIP = CATHEDRAL_DOMES + ['Battersea Power Station', 'Victoria Memorial', 'Peace Pagoda', 'Wellington Arch', '4807fb6d-2ebe-4de4-94ac-9122b798d3f8', 'West Stand', 'East Stand', 'Shed End', 'Matthew Harding Stand']
RECOLOR = {'8650298d-e392-3db3-b81c-e359ea1d2de2': 8, '33326746-1698-3fab-8405-2a495c1ade3e': 9, '20fb1f2d-9639-3d88-a98d-50e4da02af44': 7}
LABELS = [['Battersea Power Station', -1261, -2897, 108], ['Buckingham Palace', -1132, -722, 45], ['Royal Albert Hall', -3596, -816, 52], ['Westminster Abbey', -157, -906, 75], ['Westminster Cathedral', -951, -1283, 94],
          ['Natural History Museum', -3512, -1381, 70], ['Victoria and Albert Museum', -3205, -1335, 62], ["Nelson's Column", -181, 19, 58], ['Stamford Bridge', -4484, -2987, 42], ['Albert Bridge', -2803, -2877, 30], ['Harrods', -2623, -964, 54]]


class Frame:
    """local axes: u along the bearing turn (degrees anticlockwise from east), v to its left"""
    def __init__(self, x, y, turn): self.x, self.y, self.t = x, y, turn; a = math.radians(turn); self.c, self.s = math.cos(a), math.sin(a)
    def __call__(self, u, v=0, *z): return (self.x + u * self.c - v * self.s, self.y + u * self.s + v * self.c, *z)


def between(a, b): return Frame((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))), math.dist(a, b)


def parapets(c, f, L, w, gz, col):
    for s in (-1, 1): c.box(*f(0, s * (w / 2 + .1)), L, .7, .4, 3, col, turn=f.t, gz=gz)


def arches(c, f, w, piers, ends, gz, col, pier_col=14, pier=5, rise=-.6, low=-8):
    for p in piers: c.box(*f(p), pier, w + 5, -14, -.4, pier_col, turn=f.t, gz=gz)
    stops = [ends[0]] + list(piers) + [ends[1]]
    for a, b in zip(stops, stops[1:]):
        for s in (-1, 1):
            v = s * (w / 2 + .5); pts = c.curve(f(a, v, low), f(b, v, low), rise, 1.3, col, gz=gz, n=10)
            for x, y, z in pts[1:-1]:
                if z < -2: c.beam((x, y, z), (x, y, .6), .6, col, gz=gz)


# lawns the map data lacks: Buckingham Palace garden, Royal Hospital Chelsea
GRASS = [[(-1205, -655), (-1330, -628), (-1500, -606), (-1650, -640), (-1700, -700), (-1772, -1030), (-1640, -1010), (-1430, -930), (-1215, -820)],
         [(-2262, -2270), (-2160, -2180), (-2060, -2290), (-1960, -2430), (-2010, -2490), (-2110, -2500), (-2200, -2500), (-2335, -2360)]]


def build(c):
    battersea(c); palace(c); cathedral(c); museums(c); small(c); stadium(c); bridges(c)


def battersea(c):
    """rebuilt whole: the ground slopes, and in pieces its four towers would stand at four different levels"""
    g = 7.5; f = Frame(-1262.5, -2898, -11.5)
    c.prism([(-1305, -2827), (-1330, -2822), (-1352, -2933), (-1330, -2959), (-1313, -2962), (-1213, -2989), (-1196, -2971), (-1172, -2842), (-1207, -2835), (-1235, -2823)], 0, 13, 15, gz=g)
    c.box(*f(0), 50, 152, 0, 50, 15, turn=f.t, gz=g); c.box(*f(0), 38, 120, 49.7, 53, 4, turn=f.t, gz=g)
    for s in (-1, 1):
        c.box(*f(s * 43), 37, 118, 0, 30, 15, turn=f.t, gz=g); c.box(*f(s * 43), 22, 106, 29.7, 33, 4, turn=f.t, gz=g)
        for v in (-78.5, 78.5):
            p = f(s * 25, v); c.box(*p, 18, 18, 0, 53, 15, turn=f.t, gz=g); c.box(*p, 15, 15, 52.7, 57, 15, turn=f.t, gz=g); c.box(*p, 12.5, 12.5, 56.7, 60, 1, turn=f.t, gz=g)
            for lo, h, r in ((59.7, 76, 4.7), (75.8, 89, 4.35), (88.8, 101, 4), (100.8, 103, 4.5)): c.drum(*p, r, lo, h, 9, gz=g, n=16)


def palace(c):
    f = Frame(-1112, -731, 124.4); g = c.base(-1132, -722, None)                                                   # east front, facing the Mall
    c.box(*f(0, 6), 26, 14, 23, 26, 1, turn=f.t, gz=g); c.prism([f(-13, -2), f(13, -2), f(13, 6), f(-13, 6)], 26, 30, 1, roof=3, rh=4, gz=g)
    for u in (-50, 50): c.box(*f(u, 7), 16, 13, 23, 26.5, 1, turn=f.t, gz=g)
    c.beam(f(0, 9, 24), f(0, 9, 44), .5, 9, gz=g); c.box(*f(2.8, 9), 5, .4, 40, 43, 10, turn=f.t, gz=g)
    x, y = -1043, -661                                                                                                 # Victoria Memorial
    for r, lo, h in ((19, 0, 1), (15, 1, 2.2), (10, 2.2, 4)): c.drum(x, y, r, lo, h, 9, n=24)
    c.box(x, y, 8, 8, 4, 9, 9, turn=34); c.box(x, y, 5.5, 5.5, 9, 17, 9, turn=34); c.drum(x, y, 2.4, 17, 19.5, 9, n=10); c.drum(x, y, 1.1, 19.5, 25, 11, n=8, roof=1, rh=3)
    a = math.radians(34)
    for s in (-1, 1): c.beam((x, y, 21.5), (x + s * 2.6 * math.cos(a), y + s * 2.6 * math.sin(a), 24), .6, 11)


BODY = [(-994.8, -1295.4), (-943.2, -1372.8), (-938.4, -1386.1), (-922, -1374.9), (-912, -1358), (-916.1, -1353.8), (-909.4, -1343.5), (-909.4, -1338.5), (-954, -1270.4), (-967.9, -1279), (-970, -1275.7), (-985.1, -1285.1), (-983, -1288.4)]


def cathedral(c):
    g = c.base(-951, -1325, None); c.prism(BODY, 0, 19, 10, gz=g); f = Frame(-951, -1322.5, -56.6)
    c.box(*f(0), 88, 22, 18.5, 26, 10, turn=f.t, gz=g)
    for u in (-30.5, -10, 10.4, 30.6): c.box(*f(u), 17.5, 25, 18.8, 27, 1, turn=f.t, gz=g); c.drum(*f(u), 8.6, 26.7, 35, 7, roof=2, rh=6.5, gz=g)
    t = Frame(-951.5, -1282.7, 33)
    for z in range(8, 78, 7): c.box(*t(0), 10.4, 10.4, z, z + 1.3, 1, turn=t.t, gz=g)                             # the striped campanile
    c.box(*t(0), 11.4, 11.4, 74, 76, 1, turn=t.t, gz=g); c.drum(*t(0), 3.2, 81.8, 90, 7, roof=2, rh=3.4, n=12, gz=g); c.beam(t(0, 0, 89), t(0, 0, 94), .5, 11, gz=g)


def museums(c):
    f = Frame(-3512, -1381, 7.5); g = c.base(-3512, -1381, None)                                                   # Natural History Museum
    c.box(*f(8, 15), 206, 19, 0, 21, 14, turn=f.t, gz=g); c.box(*f(8, 15), 207, 20, 20.7, 28, 6, turn=f.t, roof=3, rh=7, gz=g)
    c.box(*f(0, 42), 27, 72, 0, 25, 14, turn=f.t, gz=g); c.box(*f(0, 42), 28, 73, 24.7, 34, 6, turn=f.t, roof=3, rh=9, gz=g)
    for u in (-13, 13):
        c.box(*f(u, 4), 9, 9, 0, 46, 14, turn=f.t, gz=g); c.box(*f(u, 4), 9.8, 9.8, 38, 39.2, 1, turn=f.t, gz=g); c.drum(*f(u, 4), 4, 45.7, 52, 14, n=8, gz=g); c.drum(*f(u, 4), 4.4, 51.7, 64, 6, roof=1, rh=11.5, n=8, gz=g)
        c.box(*f(u * 1.3, 88), 7, 7, 0, 44, 14, turn=f.t, gz=g); c.box(*f(u * 1.3, 88), 7.6, 7.6, 43.7, 53, 6, turn=f.t, roof=1, rh=9, gz=g)
    c.box(*f(0, 2), 17, 8, 0, 30, 14, turn=f.t, gz=g); c.box(*f(0, 2), 17.6, 8.6, 29.7, 35, 6, turn=f.t, roof=3, rh=5, gz=g)
    for u in (-98, 114): c.box(*f(u, 14), 18, 23, 0, 28, 14, turn=f.t, gz=g); c.box(*f(u, 14), 18.8, 23.8, 27.7, 41, 6, turn=f.t, roof=1, rh=13, gz=g)
    f = Frame(-3205, -1341, 17.9); g = c.base(-3205, -1341, None)                                                  # Victoria and Albert Museum
    c.box(*f(0, 9), 200, 15, 0, 25, 10, turn=f.t, gz=g); c.box(*f(0, 9), 201, 16, 17, 18.2, 1, turn=f.t, gz=g); c.box(*f(0, 9), 201, 16, 24.7, 26, 1, turn=f.t, gz=g)
    c.box(*f(0, 7), 24, 21, 0, 31, 1, turn=f.t, gz=g); c.box(*f(0, 7), 13, 13, 30.7, 39, 1, turn=f.t, gz=g); c.drum(*f(0, 7), 5.2, 38.7, 46, 1, n=8, gz=g); c.drum(*f(0, 7), 4, 45.7, 53, 1, roof=2, rh=3, n=8, gz=g); c.beam(f(0, 7, 52), f(0, 7, 57), .7, 11, gz=g)
    for u in (-92, -48, 48, 92): c.box(*f(u, 8), 13, 18, 0, 28, 10, turn=f.t, gz=g); c.box(*f(u, 8), 11, 11, 27.7, 34, 7, turn=f.t, roof=2, rh=5, gz=g)
    x, y = -3552.5, -1112.5; g = c.base(x, y, None)                                                                     # Queen's Tower
    c.box(x, y, 13, 13, 67.7, 72, 1, turn=8, gz=g); c.drum(x, y, 5.8, 71.7, 82, 7, roof=2, rh=7, n=16, gz=g); c.drum(x, y, 1.2, 81, 87, 7, roof=1, rh=3, n=8, gz=g)
    x, y = -3046, -1229; g = c.base(x, y, None)                                                                         # Brompton Oratory
    c.drum(x, y, 10, 21.7, 34, 1, gz=g); c.drum(x, y, 9.6, 33.7, 49, 7, roof=2, rh=12, gz=g); c.drum(x, y, 1.8, 48, 58, 1, roof=1, rh=3, n=8, gz=g)
    x, y = -110, -1832; g = c.base(x, y, None); c.drum(x, y, 9, 16.7, 22, 1, gz=g); c.drum(x, y, 8.5, 21.7, 30, 3, roof=2, rh=7, gz=g)   # Tate Britain


def small(c):
    x, y = -3619.7, -661.4; g = c.base(x, y, None)                                                                      # Albert Memorial
    for w, lo, h in ((34, 0, 1.2), (28, 1.2, 2.4), (22, 2.4, 3.6), (12, 3.6, 8)): c.box(x, y, w, w, lo, h, 9 if w == 12 else 14, turn=8, gz=g)
    f = Frame(x, y, 8)
    for u in (-4.6, 4.6):
        for v in (-4.6, 4.6): c.box(*f(u, v), 1.7, 1.7, 7.7, 21, 14, turn=8, gz=g); c.box(*f(u, v), 1.8, 1.8, 20.7, 32, 11, turn=8, roof=1, rh=7, gz=g)
    c.box(x, y, 3.2, 3.2, 7.7, 11, 9, turn=8, gz=g); c.drum(x, y, 1.6, 10.7, 16, 11, n=8, roof=1, rh=2, gz=g)
    c.box(x, y, 10.2, 10.2, 21.2, 31, 6, turn=8, roof=1, rh=7, gz=g); c.box(x, y, 3.8, 3.8, 27, 36, 11, turn=8, gz=g); c.box(x, y, 3.2, 3.2, 35.7, 52, 6, turn=8, roof=1, rh=14, gz=g); c.beam((x, y, 50), (x, y, 54), .5, 11, gz=g)
    x, y = -2269.5, -2898; g = c.base(x, y, None)                                                                       # Peace Pagoda
    for r, lo, h, col, roof, rh in ((11, 0, 2.5, 9, 0, 0), (7, 2.5, 5, 9, 0, 0), (4.6, 5, 12, 9, 0, 0), (8.6, 11, 15, 15, 1, 3.4), (3.7, 14, 20, 9, 0, 0), (6.8, 19, 23, 15, 1, 3.4), (2.6, 22, 26, 9, 2, 2), (.7, 25.5, 33.5, 11, 1, 3)): c.drum(x, y, r, lo, h, col, n=16 if r > 1 else 6, roof=roof, rh=rh, gz=g)
    x, y = -1755, -601; g = c.base(x, y, None)                                                                          # Wellington Arch
    for s in (-1, 1): c.box(x, y + s * 7.6, 14, 7.6, 0, 13, 1, gz=g)
    c.box(x, y, 14.6, 23.6, 12.7, 15, 1, gz=g); c.box(x, y, 12, 20, 14.7, 18.5, 1, gz=g); c.box(x, y, 7, 8, 18.2, 20, 7, gz=g)
    for s in (-2.7, -.9, .9, 2.7): c.box(x + 2.2, y + s, 3.4, .9, 19.7, 22.6, 7, gz=g)
    c.drum(x - 1, y, .9, 19.7, 27, 7, n=8, roof=1, rh=3, gz=g)
    for s in (-1, 1): c.beam((x - 1, y, 24), (x - 2.5, y + s * 4, 27), .7, 7, gz=g)
    f = Frame(-2633.5, -954, 43.5); g = c.base(-2623, -964, None)                                                      # Harrods
    c.box(*f(0, -14), 26, 22, 0, 31, 0, turn=f.t, gz=g); c.drum(*f(0, -14), 9, 30.7, 35, 0, gz=g); c.drum(*f(0, -14), 8.6, 34.7, 44, 10, roof=2, rh=8, gz=g); c.drum(*f(0, -14), 1.5, 43, 49, 1, roof=1, rh=3, n=8, gz=g)
    for u in (-56, -28, 28, 54): c.box(*f(u, -10), 9, 9, 26, 32, 0, turn=f.t, gz=g); c.box(*f(u, -10), 8.4, 8.4, 31.7, 37, 10, turn=f.t, roof=2, rh=4.5, gz=g)
    c.drum(-181, 19.3, 1.2, 45.7, 51.6, 1, n=8, roof=1, rh=1.5)                                                           # Nelson


def stadium(c):
    pitch = Polygon([(-4545, -2965), (-4482, -3050), (-4422, -3004), (-4483, -2925)]); g = max(c.base(x, y, None) for x, y in ((-4484, -2987), (-4545, -3030), (-4437, -2952)))
    def put(p, lo, h, col):
        for q in shapely.get_parts(p):
            if q.geom_type == 'Polygon' and q.area > 25:
                q = shapely.simplify(q, .3); c.prism(list(q.exterior.coords)[:-1], lo, h, col, gz=g, holes=[list(i.coords)[:-1] for i in q.interiors])
    put(pitch.buffer(-3, join_style='mitre'), 0, .7, 13)
    west = [[-4545, -2965], [-4587, -2997], [-4568, -3037], [-4571, -3039], [-4566, -3049], [-4544, -3066], [-4523, -3081], [-4482, -3050]]
    north = [[-4487, -2920], [-4483, -2925], [-4456, -2903], [-4463, -2894], [-4484, -2886], [-4502, -2890], [-4509, -2904], [-4564, -2945], [-4573, -2953], [-4575, -2966], [-4574, -2986]]
    east = [[-4483, -2925], [-4422, -3004], [-4390, -2982], [-4450, -2902]]
    south = [[-4438, -3082], [-4456, -3060], [-4398, -3016], [-4396, -3004], [-4405, -2991], [-4422, -3004], [-4521, -3080], [-4516, -3087], [-4482, -3091], [-4456, -3082]]
    ring = lambda d: pitch.buffer(d, join_style='mitre')
    taken = pitch.buffer(.3)
    for pts, H in ((west, 36), (east, 32), (north, 24), (south, 23)):
        s = Polygon(pts).buffer(0) - taken; taken = taken | s.buffer(.4); inner = s.buffer(-2.4, join_style='mitre')
        put(s - inner - ring(9), 0, H - 1.5, 2)
        for k in range(9):
            h = min(2 + k * 3.1, H - 6); put(inner & (ring(5 * k + 5) - ring(5 * k)), 0, h, 12)
        put(s - ring(7), H - 1.5, H, 9)


def bridges(c):
    f, L = between((-2762.5, -2990), (-2843, -2764)); w = 15.8; gz = 4                                               # Albert Bridge: stays fanning from four slim towers
    parapets(c, f, L, w, gz, 9)
    for t in (-58, 58):
        for s in (-1, 1):
            v = s * (w / 2 + 1.6); c.drum(*f(t, v), 3, -14, .4, 14, n=12, gz=gz); c.drum(*f(t, v), 1.7, .2, 17, 9, n=8, gz=gz); c.drum(*f(t, v), 2.2, 16.7, 18, 2, n=8, gz=gz); c.drum(*f(t, v), 1.5, 17.7, 23, 9, n=8, roof=1, rh=4, gz=gz)
            for d in (-50, -38, -26, -14, 14, 26, 38, 50): c.beam(f(t, v, 17), f(t + d, s * (w / 2 + .3), 2.6), .5, 9, gz=gz)
        c.beam(f(t, -w / 2 - 1.6, 14.5), f(t, w / 2 + 1.6, 14.5), 1.6, 9, gz=gz); c.beam(f(t, -w / 2 - 1.6, 11.5), f(t, w / 2 + 1.6, 11.5), .7, 9, gz=gz)
    for s in (-1, 1):
        v = s * (w / 2 + 1.6); c.curve(f(-58, v, 17.5), f(58, v, 17.5), 4, .5, 9, gz=gz)
        for e in (-1, 1): c.curve(f(e * 58, v, 17.5), f(e * 112, v, 2), 7.5, .5, 9, gz=gz, n=6)
    c.box(*f(0), 5, w - 2, -14, -.4, 14, turn=f.t, gz=gz)
    f, L = between((-1615, -2726), (-1648, -2496)); w = 26                                                            # Chelsea Bridge: a plain suspension bridge
    parapets(c, f, L, w, gz, 9)
    for t in (-53.5, 53.5):
        c.box(*f(t), 8, w + 9, -14, -.4, 14, turn=f.t, gz=gz)
        for s in (-1, 1): c.box(*f(t, s * (w / 2 + 1.6)), 2.4, 1.8, -.4, 18, 9, turn=f.t, gz=gz)
    for s in (-1, 1):
        v = s * (w / 2 + 1.6); c.hangers(c.curve(f(-53.5, v, 18), f(53.5, v, 18), 4, .9, 9, gz=gz, n=14), 2, .35, 9, gz=gz)
        for e in (-1, 1): c.hangers(c.curve(f(e * 53.5, v, 18), f(e * 106, v, 1.6), 7.4, .9, 9, gz=gz, n=7), 2, .35, 9, gz=gz)
        for e in (-1, 1):
            c.beam(f(e * 114, v, 0), f(e * 114, v, 11), 1.1, 9, gz=gz); c.drum(*f(e * 114, v), 1.3, 11, 13.2, 11, n=8, roof=2, rh=1.2, gz=gz)
    f, L = between((-3137, -3128.5), (-3259, -2921.5)); w = 12.6; parapets(c, f, L, w, gz, 13); arches(c, f, w, (-76, -26, 26, 76), (-112, 112), gz, 13)                       # Battersea Bridge
    f, L = between((49, -2298), (-170, -2146)); w = 24.4; parapets(c, f, L, w, gz, 11); arches(c, f, w, (-70, -24, 24, 70), (-112, 112), gz, 10)                                  # Vauxhall Bridge
    f, L = between((-1461, -2727.5), (-1466.5, -2474.5)); w = 51; arches(c, f, w, (-54, 0, 54), (-108, 108), 4.5, 8, pier=6)                                                    # Grosvenor Bridge
    f, L = between((-3529, -3985), (-3745.5, -3867)); w = 10.3; parapets(c, f, L, w, gz, 7); arches(c, f, w, (-66, -22, 22, 66), (-108, 108), gz, 7)                              # Battersea Railway Bridge
