"""Section 5, north west: Wembley Stadium (hand-made: the data has only solid blocks), Neasden temple, churches, Watford, Hendon."""
import math

MANDIR = '45dfb6c8-655a-4c18-bb7f-2c6fa3b84572'
SKIP = ['9374911d-ea7b-3ccc-a90c-938026119845',                                                  # Watford viaduct, half of it off the edge of the ground
        '2b0dd649-5fb3-3040-af84-9c62485a8bd8', '7cec4dc0-26a5-3ab1-9e5a-26f86489709e',                                                                          # St Jude's tower and spire, 20 m too tall
        'be6e3fa4-f79c-4345-ad0e-3ceb941b71f7', 'b4ada71a-1fd8-467a-af01-93cfe7556e9b', '3d8e0ea4-407e-42f3-b36b-66571e93e485', '1c1045a7-5ab0-4e3a-a568-f7c0e8844afe',      # stadium, arch, two roofs
        'c32793bd-2f6b-480d-81ef-e7c70d9fdf03',                                                                                                                                # St Mary's, Harrow
        '9854a943-f41d-36a2-9057-2965d6e80d11', '4716c985-d58b-3830-83bf-2fa7f347b4f1', 'b053c407-3a03-37e5-8dc9-b1f882207731', '3253788e-fe8f-3200-8c11-90663fa43bc9',
        'b1bf0bb4-5e42-357f-8639-e95665f5588a', '01c1e980-6919-35d8-8a22-a876d89389c0', '62b645b2-e42c-3b22-908f-6602179c6485']                                               # flat-topped temple spires
PICK = {MANDIR: {'color': 9}, 'd4c22568-9b7d-4b88-bfc6-4c1572cca0e0': {'color': 10},
        'OVO Arena Wembley': {'height': 24, 'color': 5, 'roof': 3, 'rh': 7},
        'The Rookery Stand': {'height': 16, 'color': 8}, 'The Graham Taylor Stand': {'height': 18, 'color': 8}, 'Vicarage Road Stand': {'height': 16, 'color': 8}, 'The Sir Elton John Stand': {'height': 15, 'color': 8},
        'H5 - Bomber Command Hall': {'height': 16, 'color': 8}, 'H3 and H4 - Historic Hangars': {'height': 12, 'color': 6}}
LABELS = [['Wembley Stadium', -10832, 5200, 140], ['Neasden Temple', -9508, 4214, 26], ["St Mary's, Harrow on the Hill", -14897, 7054, 48], ['Vicarage Road, Watford', -19515, 15377, 22], ['St Jude-on-the-Hill', -4679, 7962, 57], ['RAF Museum', -8080, 9950, 20]]

OUT = [[-10801, 5271], [-10844, 5275], [-10889, 5263], [-10931, 5236], [-10957, 5206], [-10970, 5180], [-10978, 5148], [-10980, 5114], [-10967, 5062], [-10950, 5035], [-10908, 5003], [-10847, 4992], [-10805, 4993], [-10762, 5003], [-10731, 5023], [-10706, 5050], [-10698, 5068], [-10689, 5102], [-10686, 5135], [-10691, 5171], [-10703, 5201], [-10722, 5227], [-10746, 5247], [-10772, 5262]]
CX, CY = -10831, 5124                                # middle of the pitch


def stadium(c):
    gz = 47.5                                        # level of the pitch; walls that start at 0 follow the slope down
    def ring(f, wide=62, deep=42):
        """f=0 the real outline, f=1 a rounded rectangle round the pitch"""
        r = []
        for x, y in OUT:
            a = math.atan2(y - CY, x - CX); k = (abs(math.cos(a) / wide) ** 5 + abs(math.sin(a) / deep) ** 5) ** -.2
            r.append((x + (CX + k * math.cos(a) - x) * f, y + (CY + k * math.sin(a) - y) * f))
        return r
    band = lambda f, g, lo, h, col: c.prism(ring(f), lo, h, col, gz=gz, holes=[ring(g)[::-1]])
    band(0, .07, 0, 30, 3); band(.012, .07, 30, 46.4, 9)                                                      # glass below, white above
    for i in range(9): band(.07 + i * .1, .07 + (i + 1) * .1 if i < 8 else 1, 0, 41 - i * 4.6, 5 if i == 4 else 10)   # red seats in steps, a grey box tier between
    c.prism(ring(1.0), 0, 1, 13, gz=gz); c.box(CX, CY, 105, 68, 1, 1.4, 13, gz=gz)
    c.prism(ring(-.015), 46, 50, 9, gz=gz, holes=[ring(.8)[::-1]])                                               # roof, open over the pitch
    c.path([(x, y, 50.6) for x, y in ring(.79) + ring(.79)[:1]], 1.8, 8, gz)
    # the arch: 315 m span, 133 m high, leaning north by 22 degrees
    lean = math.tan(math.radians(22)); arch = []
    for i in range(37):
        t = math.pi * i / 36; x, z = -10832 - 157.5 * math.cos(t), 133 * math.sin(t) ** .92 - 2; arch.append((x, 5171 + max(z, 0) * lean, z))
    c.path(arch, 7.4, 9, gz)
    for x, y, z in (arch[0], arch[-1]): c.box(x, y, 13, 13, 0, 3, 5, gz=gz)
    for x, y, z in (arch[0], arch[-1]): c.beam((x, y, -22), (x, y, z), 7.4, 9, gz)
    for i in range(6, 31, 2):
        x, y, z = arch[i]; u = (i - 18) / 18
        c.beam((x, y, z), (CX + u * 105, 5164, 50.5), .6, 9, gz)                                                # cables to the edge of the north roof
        if i % 4 == 2: c.beam((x, y, z), (CX + u * 150, 5226 - 24 * abs(u), 50), .6, 9, gz)


def spire(c, x, y, w, lo, top, col, gz=None, turn=0):
    """a temple shikhara: stepped shaft that narrows to a gold finial"""
    n = 4; h = top - lo
    for i in range(n): c.box(x, y, w * (1 - i * .17), w * (1 - i * .17), lo + h * .19 * i, lo + h * .19 * (i + 1), col, turn, gz=gz)
    c.box(x, y, w * .36, w * .36, lo + h * .76, lo + h * .97, col, turn, gz=gz, roof=1, rh=h * .16); c.beam((x, y, lo + h * .9), (x, y, top + 1.6), .35, 11, gz)


def build(c):
    stadium(c)
    g = c.base(-9508, 4210, None)
    for x, y, w, top in ((-9508, 4210, 6, 21.4), (-9513, 4210.5, 4.6, 19), (-9504, 4210, 4.4, 19), (-9513.5, 4228.5, 4, 17), (-9499, 4227.5, 4, 17), (-9497, 4219, 4, 17), (-9518, 4221, 4, 17)): spire(c, x, y, w, 10.5, top, 9, g)
    # St Mary's, Harrow on the Hill: flint tower with a lead spire, seen for miles
    g = 122; t = -9
    c.box(-14882, 7053.5, 32, 9, 0, 15, 1, t, gz=g, roof=3, rh=5); c.box(-14882, 7053, 30, 19, 0, 7.5, 1, t, gz=g)
    c.box(-14865, 7051.5, 13, 8, 0, 12, 1, t, gz=g, roof=3, rh=4.5); c.box(-14870, 7055, 8, 32, 0, 12.5, 1, t, gz=g, roof=3, rh=4.5)
    c.box(-14900, 7055, 8.5, 8.5, 0, 20, 5, t, gz=g); c.drum(-14900, 7055, 4, 20, 45, 7, 8, gz=g, roof=1, rh=25)
    # St Jude-on-the-Hill, Hampstead Garden Suburb: brick tower, lead spire to 54 m
    g = c.base(-4679, 7962, None); c.box(-4679, 7962, 9, 9, 0, 33, 10, 32, gz=g); c.drum(-4679, 7962, 4.2, 33, 54, 7, 8, gz=g, roof=1, rh=20.5)
    # Watford's pitch, inside the four stands
    c.box(-19514, 15377, 68, 105, 0, 1, 13, 42.5, gz=c.base(-19514, 15377, None) + 1)
