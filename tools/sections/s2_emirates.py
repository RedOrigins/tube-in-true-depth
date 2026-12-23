"""Emirates Stadium: glass and pale grey bowl, red stands, white roof dipping towards the pitch. Outline from Overture Maps, the rest from memory."""
import math

SKIP = ['cbd9fb85-722e-4431-881a-f7ee62c211a0', 'f0925a4a-3ecb-4018-82f8-d7eac3a05c38', 'c7af170e-6ba8-4e15-a1e4-1d620a192ca9', 'ed47d223-1308-43d4-8113-ee8dec012049']
LABELS = [['Emirates Stadium', 1038, 5314, 44]]


def build(c):
    X, Y = 1038, 5314; gz = max(c.base(X + a, Y + b, None) for a in (-95, 0, 95) for b in (-118, 0, 118))
    def ring(f):                                                                            # 0 beside the pitch, 1 the outer wall
        out = []
        for i in range(56):
            t = 2 * math.pi * i / 56; C, S = math.cos(t), math.sin(t); r = lambda a, b, k: (abs(C / a) ** k + abs(S / b) ** k) ** (-1 / k); q = r(42, 60, 6) * (1 - f) + r(99, 122, 2.3) * f; out.append((X + q * C, Y + q * S))
        return out
    def band(f0, f1, lo, h, col): c.prism(ring(f1), lo, h, col, gz=gz, holes=[ring(f0)])
    c.prism(ring(.03), 0, .6, 13, gz=gz); c.prism(ring(1.25), -12, .3, 14, gz=gz)
    for i, (f0, f1, h) in enumerate([(0, .13, 3), (.13, .26, 7), (.26, .39, 11), (.39, .5, 15), (.5, .6, 21), (.6, .7, 26), (.7, .8, 31)]): band(f0, f1, .3, h, 9 if i == 3 else 10)
    band(.8, .93, .3, 9, 4); band(.8, 1, 9.2, 13, 9); band(.8, .96, 13.2, 26, 3); band(.8, 1, 26.2, 34, 8)
    for f0, f1, lo, h in ((.84, .99, 34.2, 40.5), (.68, .86, 36.5, 39.8), (.52, .7, 35.6, 38.6), (.36, .54, 34.6, 37.2), (.25, .38, 33.8, 35.8)): band(f0, f1, lo, h, 9)
    for sx in (-1, 1): c.beam((X + sx * 34, Y - 104, 41.5), (X + sx * 34, Y + 104, 41.5), 2.2, 8, gz)
