"""King's Cross: the two long train sheds, the plain brick front with its pair of great arched windows and clock turret, and the half-round western concourse.
Outlines from Overture Maps; heights are estimates."""
import math

SKIP = ["London King's Cross Railway Station"]
PICK = {'Platform 37': {'height': 46, 'color': 3}}                                          # Google's long office between the stations
LABELS = [["King's Cross", 74, 2606, 38]]
T = 89.1


def build(c):
    gz = c.base(70, 2700, None); a = math.radians(T); at = lambda u, v: (73 + u * math.cos(a) + v * math.sin(a), 2604 + u * math.sin(a) - v * math.cos(a))      # u north from the front, v east
    def box(u, v, du, dv, lo, h, col, **k): c.box(*at(u, v), du, dv, lo, h, col, T, gz=gz, **k)
    for v in (-16.6, 16.6):
        for i in range(14):                                                                 # arched shed: glass crown, slate sides
            t = (i + .5) / 14; box(126, v, 250 - i * .6, 32 * (1 - i / 14), 9 if i else 0, 11 + 11.5 * math.sqrt(1 - (1 - t) ** 2), 0 if not i else 6 if i < 5 else 3)
        for u in range(12, 250, 15): box(u, v, .8, 6, 22.2, 23, 9)
    box(1.5, 0, 4, 70, 0, 21, 0); box(1.5, 0, 4.8, 71, 21.1, 22.2, 1)                        # the front
    for v in (-16.6, 16.6):
        for i in range(12): t = (i + .5) / 12; box(-.6 - i * .02, v, .7, 23 * (1 - i / 12), 6.5, 9.5 + 9.8 * math.sqrt(1 - (1 - t) ** 2), 4)
        for k in (-7.6, -3.8, 0, 3.8, 7.6): box(-1.1, v + k, .4, .5, 6.5, 9.5 + 9.8 * math.sqrt(1 - (k / 11.5) ** 2), 1)
    for v in (-34, 0, 34): box(1.2, v, 6, 4.6, 0, 24 if v else 25, 0)
    box(1.2, 0, 5.4, 5.4, 25.1, 33, 1); box(-1.6, 0, .4, 3.4, 27.5, 31, 9); box(1.2, 0, 6.2, 6.2, 33.1, 34, 1); box(1.2, 0, 4.6, 4.6, 34.1, 39, 7, roof=1, rh=4)
    box(-9, 0, 15, 72, 0, 6, 9); box(-9, 0, 16, 73, 6.1, 6.8, 8)                             # canopy on the square
    half = lambda r: [at(88 + r * math.cos(t), -35.5 - r * 1.0 * math.sin(t)) for t in [math.pi * k / 24 for k in range(25)]]      # the concourse: white steel shell against the west wall
    c.prism(half(74), 0, 6.5, 3, gz=gz); hub = at(88, -36)
    for i in range(9): t = i / 9; c.prism(half(75 * math.cos(t * math.pi / 2) + 1), 6.6 + 13 * math.sin(t * math.pi / 2) if i else 6.6, 6.6 + 13 * math.sin((i + 1) / 9 * math.pi / 2), 9 if i % 2 else 3, gz=gz)
    for k in range(1, 16): t = math.pi * k / 16; c.beam((*at(88 + 75 * math.cos(t), -35.5 - 75 * math.sin(t)), 7.6), (*at(88 + 40 * math.cos(t), -35.5 - 40 * math.sin(t)), 18.6), .7, 9, gz)
    box(195, -52, 105, 31, 0, 8, 0); box(195, -52, 106, 32, 8.1, 9, 6)                       # suburban platforms
