"""St Pancras International: the shed, the glazed extension and the Gothic hotel."""
import math

PICK = {'St Pancras Renaissance London Hotel': {'color': 10, 'height': 27}}
SKIP = ['St Pancras International Station']
LABELS = [['St Pancras clock tower', -13, 2514, 90]]


def vault(c, x, y, w, length, turn, wall, top, color, n=12):
    """arched train shed: nested boxes, so no two faces share a plane; length runs along the bearing turn"""
    for i in range(n):
        u = (i + .5) / n; c.box(x, y, length - i * .7, w * (1 - i / n), wall - 6 if i else 0, wall + (top - wall) * math.sqrt(1 - (1 - u) ** 2), color if i < n * .45 else 3, turn)


def build(c):
    # St Pancras: Barlow's single-span shed, the flat glazed extension, and the red Gothic hotel
    ux, uy = -.459, .888; turn = math.degrees(math.atan2(uy, ux))
    def shed(a, b=0): return -52 + ux * a + uy * b, 2514 + uy * a - ux * b             # a along the platforms, b to the east
    px, py = shed(118); vault(c, px, py, 74, 208, turn, 10, 31, 6, 14)
    px, py = shed(326); c.box(px, py, 200, 100, 0, 15, 8, turn)
    for b in (-36, -18, 0, 18, 36): px, py = shed(326, b); c.box(px, py, 194, 9, 14, 19, 3, turn, roof=3, rh=4)
    t = 24.4; ex, ey = math.cos(math.radians(t)), math.sin(math.radians(t))
    def front(a, b=0): return -112 + ex * a - ey * b, 2464 + ey * a + ex * b             # a eastwards along the main front, b back from the street
    px, py = front(58, 13); c.box(px, py, 104, 15, 26, 39, 6, t, roof=3, rh=12.5)
    for a in range(14, 105, 10): px, py = front(a, 5); c.box(px, py, 4.5, 6, 24, 34, 10, t, roof=3, rh=4)
    c.box(-124, 2447, 14, 54, 26, 37, 6, 14, roof=3, rh=10.5); c.box(-131, 2512, 15, 50, 26, 37, 6, 20, roof=3, rh=10.5)
    def tower(px, py, w, body, top, turn):
        c.box(px, py, w, w, 0, body, 10, turn); c.box(px, py, w + 1.2, w + 1.2, body - 12, body - 10.5, 1, turn); c.box(px, py, w + 1.2, w + 1.2, body, body + 1.5, 1, turn)
        c.box(px, py, w - 1, w - 1, body + 1.5, top, 6, turn, roof=1, rh=top - body - 1.6)
        for k in range(4):
            a = math.radians(turn + 45 + 90 * k); r = w * .7; c.box(px + r * math.cos(a), py + r * math.sin(a), 2.6, 2.6, body - 14, body + 10, 10, turn, roof=1, rh=8)
    px, py = front(107, 7); tower(px, py, 10.5, 56, 82, t)
    for k in range(4):                                                                    # clock faces
        a = math.radians(t + 90 * k); c.box(px + 5.4 * math.cos(a), py + 5.4 * math.sin(a), .8, 6, 47.5, 53.5, 9, t + 90 * k)
    px, py = front(4, 8); tower(px, py, 15, 46, 68, t)
