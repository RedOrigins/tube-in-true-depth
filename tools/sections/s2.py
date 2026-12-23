"""City and East End: landmark corrections and the Olympic Park."""
import math
import numpy as np, shapely, shapely.affinity
from shapely.geometry import Polygon, box

PICK = {
    '22 Bishopsgate Tower': {'color': 3}, 'Heron Tower': {'color': 4}, '100 Bishopsgate': {'color': 8}, '41926dbb-79a0-4423-a1cb-18aaa91eadda': {'color': 8},
    'The Leadenhall Building': {'color': 3}, "Lloyd's of London": {'color': 8}, 'Willis Towers Watson': {'color': 8}, "St. Helen's": {'color': 4},
    'Lauderdale Tower': {'color': 5}, 'Cromwell Tower': {'color': 5}, '8feefeef-14c2-4273-b592-588520a0dbd9': {'color': 5}, 'The Heron': {'color': 3},
    'Copper Box Arena': {'color': 15, 'height': 20}, '30 St Mary Axe': {'color': 3},
}
RECOLOR = {
    # St Paul's: lead dome, gilded ball and cross
    'bbac6d80-9191-3c9e-82bf-48b7574177a1': 7, 'd22f509e-c673-3245-aae4-109f7bb6c2c6': 11, '65d43401-ce71-345c-ae8a-21f90c1b800a': 11, 'ff314801-66c9-3c9a-bddd-c52194cff844': 11,
    # Tower 42: three steel lobes round a dark core
    '4985258e-be14-37bb-aa88-b6a879b6eaf1': 8, '5d1cc026-5d44-34cb-b48b-a68e0c62dae7': 8, 'a9bafa37-242f-3205-8c48-cf9c6317cac4': 8, '18c1658f-b394-3844-bbf2-c66c07a0a18c': 4,
}
SKIP = ['3bd6469a-75ae-3926-8573-55b90a8095f1', 'c0d26f63-6900-486a-89f4-f244f0d83f8c', '1c2dc7c9-e390-4c9c-ad32-5f25a4775388', 'ArcelorMittal Orbit', 'London Aquatics Centre', 'Lee Valley VeloPark', '1ac0e2ed-70ab-4c98-8265-4fbb8e1e3308', '444469b2-6f4f-4eee-b60f-7266cf4c40cb']
LABELS = [["St Paul's Cathedral", 1857, 743, 111], ['The Gherkin', 3102, 852, 180], ['22 Bishopsgate', 2916, 841, 278], ['The Cheesegrater', 2968, 780, 224], ['Tower 42', 2858, 925, 183],
          ['Barbican towers', 2075, 1466, 123], ['London Stadium', 7450, 3661, 52], ['ArcelorMittal Orbit', 7702, 3625, 114], ['Aquatics Centre', 7864, 3837, 32], ['Velodrome', 7509, 4967, 26]]

POOL = [[7812.9, 3834.5], [7820.1, 3817.5], [7827.6, 3807.4], [7839.1, 3798.1], [7867.9, 3783.9], [7888.9, 3776.2], [7906.2, 3772.8], [7914.5, 3775.8], [7923.4, 3784.3], [7926.3, 3794.4], [7922.8, 3812.5], [7915.7, 3835.5], [7907.1, 3856.6], [7900.8, 3866.8], [7893.7, 3874.6], [7880, 3884.3], [7860.7, 3891.7], [7825.5, 3900], [7814.6, 3899.2], [7804.4, 3888.7], [7803.6, 3884.8], [7806.6, 3860.5]]


def ell(x, y, a, b, n=56): return [(x + a * math.cos(i * 2 * math.pi / n), y + b * math.sin(i * 2 * math.pi / n)) for i in range(n)]


def level(c, ring):
    q = np.array(ring); return float(np.nanpercentile(c.g(q[:, 0], q[:, 1]), 75))


def stack(c, ring, lo, hi, step, keep, color):
    """a tower with sloping faces, one storey-high slice at a time; keep(z) is the area left at height z"""
    n = round((hi - lo) / step); P = Polygon(ring); gz = level(c, ring)
    for i in range(n):
        a, b = lo + (hi - lo) * i / n, lo + (hi - lo) * (i + 1) / n
        for q in shapely.get_parts(shapely.intersection(P, keep((a + b) / 2))):
            if q.geom_type == 'Polygon' and q.area > 1: c.prism(list(q.exterior.coords)[:-1], a, b, color, gz=gz)


def cells(P, u, size, cross):
    """cut an outline into tiles along the direction u; yields (tile, s, t) with s along and t across from the middle"""
    o = P.centroid; ang = math.degrees(math.atan2(u[1], u[0])); Q = shapely.affinity.rotate(P, -ang, origin=o); x0, y0, x1, y1 = Q.bounds; nx, ny = round((x1 - x0) / size), cross
    for i in range(nx):
        for j in range(ny):
            q = Q.intersection(box(x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny, x0 + (x1 - x0) * (i + 1) / nx, y0 + (y1 - y0) * (j + 1) / ny))
            for k in shapely.get_parts(q):
                if k.geom_type == 'Polygon' and k.area > 2: yield list(shapely.affinity.rotate(k, ang, origin=o).exterior.coords)[:-1], x0 + (x1 - x0) * (i + .5) / nx - o.x, y0 + (y1 - y0) * (j + .5) / ny - o.y


def stadium(c):
    x, y = 7450, 3661; e = lambda a, b=None: ell(x, y, a, a + 20 if b is None else b); gz = level(c, e(125)); out = e(129)
    c.prism(e(57), 0, .8, 10, gz=gz); c.box(x + 7, y - 1, 68, 106, .8, 1.3, 13, turn=-4, gz=gz)
    n = 9                                                                     # seats, in claret with a pale gangway
    for i in range(n): c.prism(e(57 + 58 * (i + 1) / n), 0, 3 + 31 * (i / n) ** 1.15, 9 if i in (3, 8) else 10, gz=gz, holes=[e(57 + 58 * i / n)])
    c.prism(e(121), 0, 36, 4, gz=gz, holes=[e(115)])
    foot, rim = e(123), out
    for i in range(0, 56, 2):                                                 # white zigzag tubes outside, and the ring truss over them
        j, k = (i + 1) % 56, (i + 2) % 56
        c.beam((*foot[i], 0), (*rim[j], 40), 1.5, 9, gz); c.beam((*rim[j], 40), (*foot[k], 0), 1.5, 9, gz)
    for h in (40, 51): c.path([(*p, h) for p in rim + rim[:1]], 1.7, 9, gz)
    for i in range(56): c.beam((*rim[i], 40 if i % 2 else 51), (*rim[(i + 1) % 56], 51 if i % 2 else 40), 1.1, 9, gz)
    m = 5                                                                     # roof: a white ring dipping slightly towards the pitch
    for i in range(m): c.prism(e(127 - 60 * i / m), 47.4 - i * .7, 48.4 - i * .7, 9, gz=gz, holes=[e(127 - 60 * (i + 1) / m)])
    a, b = e(127), e(67)
    for i in range(0, 56, 2): c.beam((*a[i], 49.2), (*b[i], 46.2), .7, 8, gz)
    c.path([(*p, 46) for p in b + b[:1]], 1.4, 8, gz)


def orbit(c):
    x, y, red = 7702, 3625, 10; gz = c.base(x, y, None)
    leg = lambda k, h: (x + 4.5 * math.cos(k * 2.0944), y + 4.5 * math.sin(k * 2.0944), h)
    for k in range(3):
        c.beam(leg(k, 0), leg(k, 92), 1.3, red, gz)
        for i in range(13): c.beam(leg(k, i * 7), leg(k + 1, i * 7 + 7), .6, red, gz)
    for i in range(6): c.drum(x, y, 15 - i * 1.8, 5 + i * 2.6, 7.6 + i * 2.6, 15, gz=gz)      # rusty canopy at the foot
    c.drum(x, y, 9, 76, 79.5, 8, gz=gz); c.drum(x, y, 10.5, 79.5, 84, 4, gz=gz); c.drum(x, y, 9.5, 84, 85.2, 8, gz=gz)
    n = 84; S = []
    for i in range(n):                                                        # one endless red lattice tube looping round the stem
        a = i / n * 2 * math.pi; r = 15.5 + 5 * math.cos(5 * a + .6); f = 3 * a; z = 58 + 54 * math.sin(2 * a + .4 * math.sin(a)); r *= 1 if z > 12 else .9
        S.append([(x + (r + p) * math.cos(f), y + (r + p) * math.sin(f), max(z + q, .5)) for p, q in ((1.5, -1), (-1.5, -1), (0, 1.6))])
    for i in range(n):
        A, B = S[i], S[(i + 1) % n]
        for k in range(3): c.beam(A[k], B[k], .95, red, gz); c.beam(A[k], B[(k + 1) % 3], .5, red, gz)


def pool(c):
    P = Polygon(POOL); u = (.333, -.943); gz = level(c, POOL); h = lambda s, t: 22 + 7.5 * math.cos(2 * math.pi * s / 112) - 6 * (t / 45) ** 2
    for r, s, t in cells(P.buffer(-8), u, 4, 1): c.prism(r, 0, h(s, 40) - 2.5, 3, gz=gz)
    for r, s, t in cells(P, u, 3.5, 5): c.prism(r, h(s, t) - 3.4, h(s, t), 8, gz=gz)


def velodrome(c):
    P = Polygon(ell(0, 0, 70, 60, 48)); P = shapely.affinity.translate(shapely.affinity.rotate(P, 27.6), 7511, 4966); u = (.886, .464); gz = level(c, list(P.exterior.coords)[:-1]); h = lambda s, t: 15 + 10 * (s / 70) ** 2 - 3.5 * (t / 60) ** 2
    c.prism(list(P.buffer(-7).exterior.coords)[:-1], 0, 8, 3, gz=gz)
    for r, s, t in cells(P, u, 3.5, 1): c.prism(r, 7, h(s, 60) - .3, 15, gz=gz)
    for r, s, t in cells(P.buffer(-1.5), u, 3.5, 5): c.prism(r, h(s, 60) - 1.5, h(s, t) + .3, 8, gz=gz)


def gherkin(c):
    x, y = 3102, 852; gz = level(c, ell(x, y, 26, 26)); Z = [0, 8, 20, 37, 53, 70] + [70 + 110 * math.sin(k * math.pi / 10) for k in range(1, 6)]; R = [25.6, 26.4, 27.5, 28.3, 28.6, 28.8] + [28.6 * math.cos(k * math.pi / 10) + .3 for k in range(1, 6)]
    for turn in (1, -1):                                                      # the dark spirals
        for k in range(6):
            f = lambda i: (k * math.pi / 3 + turn * i * .167, 8 * i + 1)
            c.path([(x + np.interp(z, Z, R) * math.cos(a), y + np.interp(z, Z, R) * math.sin(a), z) for a, z in map(f, range(21))], 1.5, 4, gz)


def build(c):
    big = 1e4
    stack(c, [(2992.8, 754.4), (2991.7, 789.9), (2943.1, 789.9), (2944.3, 752.9)], 28.5, 224.5, 4, lambda z: box(0, 753 + (z - 28.5) / 196 * 36, big, big), 3)                  # Cheesegrater
    for lo, hi, step in ((0, 148, 4), (148, 190, 1)): stack(c, [(3018.6, 732.1), (3048.7, 688.3), (3051.5, 690.3), (3077.7, 689.3), (3075.6, 709), (3073.1, 732.6)], lo, hi, step, lambda z: box(0, 0, 3037 + (191 - z), 732.6 - z / 190 * 25), 4)   # Scalpel
    gherkin(c); stadium(c); orbit(c); pool(c); velodrome(c)
