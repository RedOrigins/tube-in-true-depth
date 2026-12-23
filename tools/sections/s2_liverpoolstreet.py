"""Liverpool Street: four glazed iron roofs over the platforms, the red brick west and south ranges with their gables and clock tower.
The outline is real (Overture Maps); heights are estimates."""
import math

SKIP = ['e660bc52-370a-4be4-ad97-16832ef231cb']
LABELS = [['Liverpool Street station', 3010, 1325, 34]]
A, B = (2944, 1246), (3000, 1428)                        # west side of the platforms, south to north


def build(c):
    L = math.dist(A, B); u = ((B[0] - A[0]) / L, (B[1] - A[1]) / L); v = (u[1], -u[0]); T = math.degrees(math.atan2(u[1], u[0])); at = lambda s, o: (A[0] + u[0] * s + v[0] * o, A[1] + u[1] * s + v[1] * o)
    gz = c.base(*at(L / 2, 45), None); box = lambda s, o, w, d, lo, h, col, **k: c.box(*at(s, o), w, d, lo, h, col, T, gz=gz, **k)
    W = 99; box(L / 2, W / 2, L, W, 0, 10, 0); x = 0
    for w, top in ((17, 17), (33, 24), (33, 24), (16, 17)):                                   # pitched and rounded glass roofs
        for i in range(9):
            t = (i + .5) / 9; box(L / 2, x + w / 2, L - 1 - i * .4, w * (1 - i / 9) - .4, 10.1, 10.6 + (top - 10.6) * math.sqrt(1 - (1 - t) ** 1.7), 6 if i < 2 else 3)
        for s in range(10, int(L), 12): box(s, x + w / 2, .7, w * .28, top - .8, top + .5, 9)
        x += w
    for o in (0, 17, 50, 83, 99): box(L / 2, o, L, .9, 9.8, 12, 9)
    box(-14, 44, 26, 104, 0, 14, 10); box(-14, 44, 27, 105, 14.1, 15, 1)                        # south range on Liverpool Street
    for o in (4, 24, 44, 64, 84): box(-14, o, 26.4, 13, 15.1, 16, 10, roof=3, rh=8); box(-27.4, o, .5, 6, 3, 11, 4)
    for o in (-6, 94): box(-20, o, 11, 11, 0, 27, 10); box(-20, o, 12, 12, 27.1, 28.2, 1); box(-20, o, 10.5, 10.5, 28.3, 29, 6, roof=1, rh=13)
