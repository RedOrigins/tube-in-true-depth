"""Euston station: the long low front of 1968, the great hall, the parcels deck with its rooflights, platforms and tracks out to Hampstead Road,
the piazza with bus station and office blocks, the two lodges with the war memorial, and the High Speed 2 site to the west.
Everything is laid out in the station's own axes: u metres east along the front, v metres north-west into the station."""
import math
import numpy as np
import shapely
from shapely.geometry import LineString, Polygon, box as rect

PICK = {'Euston CCE&HR Tube Station': {'color': 10, 'height': 10}}
SKIP = ['d9c2777a-4e42-3f14-8d38-68c820b2d7fc', '7a477120-c6c6-3926-b2a1-bd5c9ca185a7',      # road decks that would lie across the raised tracks
        'fdd87522-e73d-40d6-a8b6-1db5f549888c', 'd2b6f59d-9f4b-475f-9a80-5e7edfd308ea', '7839fffd-5a1f-4d02-bd9e-fc965ccd1144', '390484c6-d084-43b3-b206-53889427765f',
        '30fd6bc3-cdc1-421f-9b55-4e51a47e633e', 'c2e619e7-4c53-4fdf-942d-399679713249', '5c79846c-8a7c-41c2-9909-7bd4b3398e52', '57520b9e-a0c1-4838-8f6d-90f0ad5264ae',
        '515530a0-58e1-4425-a7d7-22c5ee191dfb', 'd22eda23-a0e6-4b23-b84f-9d27dee0e062', '30179b8e-be83-43b0-9167-f2aa674b4e72', 'f0349b2a-ac8b-41e1-9d5b-c913faae34e2']
LABELS = []

PLATFORMS = {
    '1': [[191.9, 95.9],[190.4, 161.9],[186.9, 215.8],[182.5, 238.6],[172.5, 270.6],[165.4, 285.4],[148.7, 313.2],[92.8, 391.7],[79.7, 411.5],[62.0, 442.4],[54.8, 456.8],[57.0, 458.3],[71.3, 429.9],[81.4, 412.5],[92.9, 394.9],[151.2, 323.2],[158.4, 309.0],[168.3, 291.8],[196.6, 292.1],[195.6, 169.7],[195.9, 96.4]],
    '2': [[56.9, 437.7],[76.1, 404.8],[83.0, 394.1],[101.3, 368.2],[140.8, 310.2],[156.1, 284.3],[166.1, 263.9],[176.9, 233.1],[180.7, 211.7],[183.5, 159.0],[183.6, 93.0],[177.7, 92.5],[177.4, 159.3],[175.1, 211.5],[172.6, 232.2],[161.4, 261.0],[150.9, 281.3],[135.9, 307.2],[133.0, 305.8],[120.9, 327.6],[73.9, 403.5],[63.5, 421.6],[55.6, 437.4]],
    '3': [[161.6, 50.9],[158.7, 168.3],[155.0, 212.3],[147.6, 244.9],[139.9, 268.1],[129.7, 292.8],[121.5, 310.8],[93.4, 363.6],[68.0, 409.1],[62.1, 420.4],[54.4, 436.8],[55.6, 437.4],[63.5, 421.6],[73.9, 403.5],[120.9, 327.6],[133.0, 305.8],[130.3, 304.1],[146.6, 267.9],[153.5, 245.5],[160.7, 212.6],[164.9, 167.7],[166.2, 93.1],[166.6, 50.7]],
    '5': [[142.0, 93.0],[140.9, 168.1],[138.3, 211.5],[130.5, 244.7],[124.3, 267.1],[114.4, 292.5],[105.2, 314.7],[76.8, 374.0],[78.0, 374.6],[86.2, 359.1],[108.1, 315.3],[115.3, 300.0],[118.3, 292.5],[127.6, 267.4],[134.5, 244.5],[142.1, 211.8],[144.7, 168.1],[145.6, 93.0]],
    '6': [[74.3, 363.5],[91.3, 328.9],[101.0, 307.5],[108.5, 287.5],[124.4, 239.8],[129.6, 206.8],[133.7, 163.7],[134.7, 88.6],[130.1, 88.5],[129.3, 163.7],[125.7, 206.6],[120.5, 240.2],[113.4, 262.7],[102.2, 294.3],[88.3, 327.9],[72.7, 362.8]],
    '12': [[82.7, 51.0],[79.1, 50.9],[76.8, 168.0],[71.8, 223.6],[61.0, 299.3],[38.5, 409.0],[39.6, 409.2],[61.3, 316.9],[64.1, 303.7],[66.1, 291.6],[75.4, 223.8],[81.4, 168.1]],
    '13': [[36.8, 408.9],[38.5, 409.0],[61.0, 299.3],[71.8, 223.6],[76.8, 168.0],[78.1, 92.8],[73.8, 92.8],[72.5, 168.0],[68.0, 223.7],[62.4, 267.0],[54.4, 316.3]],
    '14': [[70.9, 59.8],[66.6, 59.7],[65.5, 134.9],[63.1, 190.4],[58.0, 233.5],[53.9, 257.6],[52.9, 270.0],[23.7, 431.8],[25.4, 432.1],[41.1, 352.4],[54.3, 282.3],[61.6, 233.8],[68.7, 135.0]],
    '15': [[14.5, 464.1],[17.6, 464.8],[20.7, 448.3],[50.9, 281.6],[52.9, 270.0],[53.9, 257.6],[58.0, 233.5],[63.1, 190.4],[65.5, 134.9],[66.7, 54.5],[67.6, 18.0],[63.5, 17.9],[62.0, 135.0],[60.0, 190.5],[53.8, 233.5],[45.9, 281.0],[21.6, 424.2]],
    '10': [[98.9, 111.1],[94.9, 111.0],[94.1, 167.5],[90.0, 211.3],[79.3, 266.5],[75.5, 291.1],[70.6, 316.5],[71.7, 316.7],[77.4, 294.6],[83.4, 266.3],[86.9, 244.0],[92.9, 211.1],[98.3, 167.6]],
    '9': [[106.5, 168.0],[101.7, 211.2],[91.7, 266.8],[84.9, 291.9],[81.2, 307.0],[77.1, 321.0],[78.6, 321.5],[87.7, 291.7],[94.3, 266.9],[99.5, 244.9],[105.3, 211.5],[111.1, 168.0],[111.6, 111.7],[107.6, 111.6]],
    '8': [[79.8, 321.9],[90.5, 291.9],[98.1, 267.3],[108.8, 211.9],[114.9, 168.0],[115.7, 50.8],[111.2, 50.7],[111.6, 111.7],[111.1, 168.0],[105.3, 211.5],[99.5, 244.9],[94.3, 266.9],[87.7, 291.7],[78.6, 321.5]],
    '7': [[130.1, 88.5],[130.1, 46.4],[125.9, 46.3],[124.9, 163.6],[121.4, 206.9],[115.7, 238.9],[109.2, 262.7],[99.4, 287.9],[91.0, 312.0],[74.4, 353.4],[71.4, 362.2],[72.7, 362.8],[88.3, 327.9],[102.2, 294.3],[113.4, 262.7],[120.5, 240.2],[125.7, 206.6],[129.3, 163.7]],
    '4': [[78.0, 374.6],[79.3, 375.2],[88.0, 360.0],[114.9, 308.3],[122.1, 292.6],[131.3, 267.3],[138.7, 245.0],[146.2, 211.3],[149.3, 168.2],[150.6, 50.8],[146.4, 50.7],[144.7, 168.1],[142.1, 211.8],[134.5, 244.5],[127.6, 267.4],[118.3, 292.5],[115.3, 300.0],[108.1, 315.3],[86.2, 359.1]],
    '11': [[70.6, 316.5],[75.5, 291.1],[79.3, 266.5],[90.0, 211.3],[94.1, 167.5],[94.9, 111.0],[95.1, 50.3],[91.5, 50.3],[90.0, 167.6],[86.0, 210.7],[75.9, 266.2],[71.4, 304.2],[68.9, 316.3]],
    '16': [[39.6, 42.8],[34.1, 42.3],[31.8, 160.0],[27.5, 214.9],[25.2, 215.0],[17.5, 281.6],[10.8, 332.5],[7.5, 364.5],[7.1, 396.1],[10.4, 396.4],[28.7, 281.9],[36.9, 215.2],[40.5, 159.6]],
    '18': [[4.4, 399.5],[7.4, 399.4],[7.1, 396.1],[7.5, 364.5],[10.8, 332.5],[17.5, 281.6],[25.2, 215.0],[20.4, 215.0],[23.9, 159.9],[24.9, 106.0],[19.8, 106.1],[18.7, 159.9],[14.9, 237.0],[8.4, 294.5],[2.1, 342.5],[1.3, 364.3],[2.6, 384.1]],
}
TRACKS = [
    [[-8.4, 521.9],[-16.9, 546.0]],
    [[-8.4, 521.9],[0.4, 498.7],[3.7, 484.0]],
    [[55.4, 47.8],[55.2, 55.7],[58.0, 164.9],[53.5, 221.2],[13.3, 463.6],[9.1, 479.2],[1.7, 502.0],[-8.4, 521.9]],
    [[-2.4, 537.7],[17.6, 476.7]],
    [[-2.4, 537.7],[13.4, 504.0]],
    [[28.6, 467.4],[16.6, 508.1],[7.1, 535.2],[2.9, 546.0]],
    [[3.7, 484.0],[6.3, 461.4],[6.9, 451.5]],
    [[23.2, 377.3],[10.7, 453.4],[3.7, 484.0]],
    [[6.9, 546.0],[10.5, 536.9],[20.1, 507.9],[34.9, 456.9],[49.5, 408.6]],
    [[18.0, 106.8],[15.6, 192.2],[10.0, 260.1],[1.6, 345.6],[0.5, 364.0],[0.9, 380.9],[6.0, 424.9],[6.9, 451.5]],
    [[6.9, 451.5],[8.6, 428.1],[11.9, 395.6],[20.5, 339.2],[29.6, 287.1],[33.6, 259.8],[38.3, 219.2],[42.4, 164.1],[41.4, 47.7]],
    [[13.4, 504.0],[20.2, 484.8],[36.3, 427.7]],
    [[13.4, 504.0],[22.3, 483.9],[28.6, 467.4]],
    [[14.3, 541.2],[42.2, 449.3]],
    [[31.3, 498.7],[14.3, 541.2]],
    [[17.6, 476.7],[22.1, 456.3],[32.6, 400.8],[53.9, 294.3],[58.1, 263.9],[63.7, 216.6],[67.6, 167.0],[70.6, 89.4]],
    [[17.6, 476.7],[26.7, 444.7],[39.9, 387.2],[60.2, 271.5],[65.3, 235.7],[67.9, 210.5],[71.4, 167.2],[72.9, 89.3]],
    [[18.8, 538.6],[24.8, 520.8],[31.3, 498.7]],
    [[35.6, 497.9],[18.8, 538.6]],
    [[45.2, 47.6],[47.9, 166.3],[46.5, 188.3],[44.0, 222.3],[37.1, 267.0],[30.5, 303.1],[27.0, 328.1],[23.2, 377.3]],
    [[51.8, 48.2],[54.6, 165.6],[49.0, 221.6],[43.7, 260.5],[39.2, 288.7],[30.7, 333.5],[23.2, 377.3]],
    [[36.6, 440.8],[28.6, 467.4]],
    [[43.5, 459.6],[31.3, 498.7]],
    [[184.5, 88.4],[183.8, 177.6],[181.9, 213.8],[178.2, 232.1],[173.7, 247.0],[168.7, 261.3],[157.1, 284.6],[139.9, 313.1],[123.2, 339.0],[87.8, 389.5],[68.2, 420.1],[58.0, 438.8],[49.9, 455.0],[41.2, 477.7],[35.6, 497.9]],
    [[189.4, 88.6],[188.5, 155.8],[185.7, 214.9],[180.2, 237.7],[176.4, 251.1],[171.6, 264.2],[160.9, 286.3],[144.3, 314.3],[127.0, 340.7],[82.9, 404.0],[67.2, 429.3],[60.0, 443.0],[45.5, 473.8],[35.6, 497.9]],
    [[36.3, 427.7],[56.5, 340.8],[63.0, 315.2],[66.4, 298.3],[78.7, 211.5],[83.4, 166.5],[84.5, 46.1]],
    [[36.3, 427.7],[53.8, 370.6]],
    [[44.2, 415.1],[36.6, 440.8]],
    [[36.6, 440.8],[49.5, 408.6]],
    [[42.2, 449.3],[61.6, 383.9],[73.0, 351.3],[94.1, 299.3],[97.7, 288.0],[105.6, 266.5],[114.7, 237.1],[119.6, 207.6],[122.8, 165.7],[122.6, 46.5]],
    [[42.2, 449.3],[55.9, 412.8]],
    [[75.6, 373.1],[65.5, 397.0],[61.0, 408.8],[50.9, 437.0],[43.5, 459.6]],
    [[43.5, 459.6],[59.5, 420.5]],
    [[44.2, 415.1],[53.8, 370.6]],
    [[44.2, 415.1],[55.1, 378.2]],
    [[58.0, 381.3],[49.5, 408.6]],
    [[53.8, 370.6],[65.2, 326.1],[71.8, 292.8],[75.3, 266.5],[84.1, 211.4],[88.7, 167.0],[89.7, 46.6]],
    [[55.1, 378.2],[61.2, 355.3],[76.0, 306.2],[89.4, 244.4],[97.3, 189.1],[99.5, 167.3],[101.0, 108.0]],
    [[55.1, 378.2],[65.4, 349.5],[70.7, 336.2]],
    [[55.9, 412.8],[67.4, 382.2],[75.6, 363.8],[92.2, 330.0],[100.8, 310.5],[109.4, 288.2],[125.9, 239.6],[130.9, 211.1],[134.7, 164.8],[135.9, 88.4]],
    [[55.9, 412.8],[66.5, 390.7],[75.6, 373.1]],
    [[58.0, 381.3],[61.6, 366.4],[70.7, 336.2]],
    [[58.0, 381.3],[69.6, 350.4],[87.4, 305.3],[99.6, 266.7],[104.8, 241.9],[110.9, 207.2],[116.6, 167.8],[117.3, 57.0],[117.7, 46.7]],
    [[59.5, 420.5],[68.7, 398.5],[116.0, 309.7],[121.9, 296.6],[127.5, 282.7],[133.3, 267.0],[140.1, 247.0],[148.1, 211.8],[150.9, 164.7],[152.8, 64.2],[152.7, 52.0]],
    [[59.5, 420.5],[81.8, 381.8],[115.6, 318.8],[122.8, 304.0],[128.7, 289.7],[138.1, 265.9],[145.3, 245.0],[152.2, 212.7],[155.9, 164.1],[159.2, 51.4]],
    [[70.7, 336.2],[75.9, 320.3],[90.2, 266.7],[99.7, 212.0],[104.8, 167.1],[105.6, 114.2],[105.4, 107.2]],
    [[139.7, 88.5],[139.7, 122.0],[138.9, 164.3],[136.1, 211.8],[130.3, 238.8],[126.6, 253.0],[117.9, 279.3],[105.4, 309.8],[75.6, 373.1]],
]

A, TURN, GZ, F = (-694.5, 2189.4), 35.5, 23.3, 1                          # south-west corner of the front, its bearing, the level everything stands on, floor height
CO, SI = math.cos(math.radians(TURN)), math.sin(math.radians(TURN))


class Station:
    def __init__(s, c): s.c = c
    def at(s, u, v): return A[0] + u * CO - v * SI, A[1] + u * SI + v * CO
    def uv(s, x, y): return (x - A[0]) * CO + (y - A[1]) * SI, -(x - A[0]) * SI + (y - A[1]) * CO
    def box(s, u, v, w, d, lo, h, col, turn=0, gz=GZ, **k): s.c.box(*s.at(u, v), w, d, lo, h, col, TURN + turn, gz=gz, **k)
    def block(s, u0, u1, v0, v1, lo, h, col, **k): s.box((u0 + u1) / 2, (v0 + v1) / 2, u1 - u0, v1 - v0, lo, h, col, **k)
    def poly(s, g, lo, h, col, gz=GZ, **k):
        for q in shapely.get_parts(g):
            if q.geom_type == 'Polygon' and q.area > 1.5: s.c.prism([s.at(*p) for p in q.exterior.coords[:-1]], lo, h, col, gz=gz, holes=[[s.at(*p) for p in i.coords[:-1]] for i in q.interiors], **k)
    def drum(s, u, v, r, lo, h, col, n=12, gz=GZ, **k): s.c.drum(*s.at(u, v), r, lo, h, col, n, gz=gz, **k)
    def beam(s, a, b, t, col, gz=GZ): s.c.beam((*s.at(a[0], a[1]), a[2]), (*s.at(b[0], b[1]), b[2]), t, col, gz)


def banded(s, u0, u1, v0, v1, lo, h, storey, fin):
    """office block: dark glass behind polished stone bands and upright fins"""
    s.block(u0 + .7, u1 - .7, v0 + .7, v1 - .7, lo, h - .4, 4); n = round((h - lo) / storey)
    for i in range(n + 1): z = lo + (h - lo) * i / n; s.block(u0, u1, v0, v1, max(z - .55, .1) if i else z, z + .55 if i < n else z + 1.2, 6)
    for a, b, w in ((u0, u1, 0), (v0, v1, 1)):
        k = round((b - a) / fin)
        for i in range(k + 1):
            q = a + (b - a) * i / k
            for e in ((v0, v1) if w == 0 else (u0, u1)): s.box(*((q, e) if w == 0 else (e, q)), .5, .5, lo + .1, h + 1, 8)


def letters(s, text, u, v, z, size, col, t=.42):
    """signs made of bars"""
    G = {'E': ['00 02', '00 10', '01 .81', '02 12'], 'U': ['02 00', '00 10', '10 12'], 'S': ['12 02', '02 01', '01 11', '11 10', '10 00'], 'T': ['02 12', '.50 .52'], 'O': ['00 02', '02 12', '12 10', '10 00'], 'N': ['00 02', '02 10', '10 12']}
    w = size * .6
    def p(q): a, b = (float(q[:2]), int(q[2])) if q[0] == '.' else (int(q[0]), int(q[1])); return a * w, z + b * size / 2
    for ch in text:
        for bar in G[ch]: (a, b), (c, d) = map(p, bar.split()); s.beam((u + a, v, b), (u + c, v, d), t, col)
        u += w + size * .42
    return u


def arrows(s, u, v, z, k, col=10):
    """the railway's double arrow"""
    for a, b in (((-1.6, .42), (1.6, .42)), ((-1.6, -.42), (1.6, -.42)), ((-.55, 1.2), (.75, .42)), ((.75, .42), (-.75, -.42)), ((-.75, -.42), (.55, -1.2))): s.beam((u + a[0] * k, v, z + a[1] * k), (u + b[0] * k, v, z + b[1] * k), .3, col)


def front(s):
    foot = Polygon([(0, 0), (57, 0), (57, -13.5), (156, -13.5), (156, -9), (197, -9), (197, 51), (0, 51)]); edge = shapely.buffer(foot, .9, join_style='mitre')
    s.poly(shapely.buffer(foot, 2.6, join_style='mitre'), 0, F, 5)                                                          # floor
    s.poly(shapely.buffer(foot, -2.4, join_style='mitre'), F + .1, 6.6, 4)                                                  # glass wall, set back behind the columns
    s.poly(edge, 6.7, 9.3, 6)                                                                                               # deep fascia of polished stone
    s.poly(shapely.buffer(edge, .3, join_style='mitre'), 6.4, 6.75, 9); s.poly(shapely.buffer(edge, -.9, join_style='mitre'), 9, 9.65, 5)
    s.poly(shapely.buffer(foot, -2.1, join_style='mitre'), 3.5, 3.9, 8)                                                     # transom over the doors
    ring = list(foot.exterior.coords)
    for (a, b), (c, d) in zip(ring[:6], ring[1:7]):                                                                         # slim columns and the glazing bars between them
        L = math.hypot(c - a, d - b); n = max(1, round(L / 7.1)); e = ((c - a) / L, (d - b) / L); inn = (-e[1], e[0])
        if a == c == 197 or b == d == 51: continue
        for i in range(n + 1): s.box(a + (c - a) * i / n + inn[0] * .2, b + (d - b) * i / n + inn[1] * .2, .75, .75, F, 6.5, 9)
        for i in range(n * 2): q = (i + .5) / (n * 2); s.box(a + (c - a) * q + inn[0] * 2.35, b + (d - b) * q + inn[1] * 2.35, .35, .35, F, 6.5, 8)
    for i in range(9): s.block(196.5, 197.5, -4 + i * 6.2, -1.6 + i * 6.2, F, 6.5, 5)
    u = letters(s, 'EUSTON', 90, -14.7, 7.15, 1.7, 9); arrows(s, u + 2.2, -14.7, 8, 1.0, 9)
    s.block(98, 112, -18.5, -13.9, 5.3, 5.8, 9); [s.box(q, -18, .4, .4, F, 5.3, 8) for q in (98.6, 111.4)]                    # canopy over the main doors
    # great hall: glass clerestory, thick roof on slim posts, square coffers with rooflights
    a, b, c, d = 42, 156, 3, 49
    s.block(a, b, c, d, 9.4, 13.6, 3); nu, nv = 18, 7
    for i in range(nu + 1): [s.box(a + (b - a) * i / nu, v, .45, .6, 9.5, 13.6, 9) for v in (c - .3, d + .3)]
    for i in range(1, nv): [s.box(u, c + (d - c) * i / nv, .6, .45, 9.5, 13.6, 9) for u in (a - .3, b + .3)]
    s.block(a - 2.6, b + 2.6, c - 2.6, d + 2.6, 13.7, 14.1, 9); s.block(a - 2.2, b + 2.2, c - 2.2, d + 2.2, 13.9, 16, 6)
    s.block(a - 1.4, b + 1.4, c - 1.4, d + 1.4, 15.8, 16.4, 5)
    for i in range(nu + 1): s.block(a + (b - a) * i / nu - .4, a + (b - a) * i / nu + .4, c - .8, d + .8, 16.1, 17, 9)
    for i in range(nv + 1): s.block(a - .8, b + .8, c + (d - c) * i / nv - .4, c + (d - c) * i / nv + .4, 16.1, 17.3, 9)
    for i in range(nu):
        for j in range(nv): s.box(a + (b - a) * (i + .5) / nu, c + (d - c) * (j + .5) / nv, 3.6, 3.8, 16.2, 17.6, 3, roof=1, rh=1.1)
    for u, v, w, e, h in ((12, 14, 14, 9, 12.4), (26, 34, 10, 14, 11.8), (14, 36, 7, 7, 13), (174, 8, 16, 10, 12.2), (184, 32, 10, 18, 12.8), (168, 34, 7, 9, 11.6)):   # plant on the lower roof
        s.box(u, v, w, e, 9.5, h, 8); [s.box(u, v - e / 2 + e * (k + .5) / 4, w - 1.4, .7, h - .2, h + .5, 6) for k in range(4)]


def deck(s):
    """the parcels deck: a flat concrete roof over the platforms, open rooflights in rows, the long depot on top"""
    V0, V1, lo, h = 51.3, 290, 9.3, 11; pitch = 197 / 14; slots = [(k * pitch + pitch / 2, a, b) for k in range(14) for a, b in ((58, 112), (119, 173))]; W = 3.6
    holes = [rect(u - W, a, u + W, b) for u, a, b in slots]
    s.poly(shapely.difference(rect(0, V0, 197, V1), shapely.union_all(holes)), lo, h, 6)
    for u, a, b in slots:
        for e in (-W, W): s.block(u + e - .35, u + e + .35, a - .3, b + .3, lo + .3, h + .9, 9)
        for e in (a, b): s.block(u - W - .6, u + W + .6, e - .35, e + .35, lo + .3, h + 1.2, 9)
        n = 4
        for i in range(n + 1):
            v = a + (b - a) * i / n; [s.beam((u + e * W, v, h + .8), (u, v, h + 2.9), .4, 9) for e in (-1, 1)]
        s.beam((u, a, h + 2.9), (u, b, h + 2.9), .5, 9)
    for u0, u1, v0, v1 in ((-.4, .5, V0, V1), (196.5, 197.4, V0, V1), (-.4, 197.4, V1 - .5, V1 + .5)): s.block(u0, u1, v0, v1, lo - .4, h + 1.3, 6)                  # parapet
    # depot on the deck, ridged rooflights across it
    s.block(7, 151, 179, 285, h + .1, h + 4.6, 8); s.block(6.2, 151.8, 178.2, 285.8, h + 4.3, h + 5.3, 6); s.block(8, 150, 180, 284, h + 4.8, h + 5.7, 14)
    for i in range(9):
        v = 188 + i * 11
        for j in range(4): s.box(26 + j * 35.3, v, 30, 4.6, h + 5.5, h + 7.9, 3, roof=3, rh=2.1); s.box(26 + j * 35.3, v, 30.8, 5.4, h + 5.4, h + 6, 9)
    for u in (9, 27, 45, 63, 81, 99, 117, 135): s.block(u, u + 11, 177.7, 179.2, h + .1, h + 3.9, 6)                          # loading doors
    for u, v, w, d, k in ((166, 196, 14, 18, 4), (176, 222, 10, 12, 3), (166, 246, 16, 14, 4.6), (184, 268, 12, 20, 3.2)): s.box(u, v, w, d, h + .1, h + k, 8); s.box(u, v, w - 3, d - 3, h + k - .1, h + k + .8, 6)
    # side walls with piers; the north end stays open on rows of columns
    s.block(196.2, 197, V0, V1, 0, lo + .1, 6); s.block(0, .8, V0, V1, 0, lo + .1, 6)
    for i in range(17): v = 55 + i * 14; s.block(196.9, 197.7, v, v + 1.4, 0, lo + .3, 14); s.block(-.7, .1, v, v + 1.4, 0, lo + .3, 14)
    for i in range(16): s.block(196.8, 197.3, 58 + i * 14, 67.4 + i * 14, 5.6, 8, 4)
    for v in (288.6, 272, 256): s.block(1, 196, v - .6, v + .6, lo - 1.1, lo + .1, 6)


TOP = 545                                                                  # where this model hands over to the rails of the wider map


def roadbed(s):
    P = {k: Polygon(v).buffer(0) for k, v in PLATFORMS.items()}; T = [LineString(t) for t in TRACKS]; top = TOP
    bed = shapely.buffer(shapely.union_all([shapely.buffer(g, 3.4) for g in list(P.values()) + T]), 3).buffer(-3); bed = shapely.intersection(bed, rect(-60, 45, 260, top))
    # rail level: flat under the deck, then climbing with the drawn ground
    vs = list(range(290, top + 1, 5)); raw = []
    for v in vs:
        b = shapely.intersection(bed, rect(-90, v - 1, 260, v + 1)).bounds; raw.append(max(4 * (s.c.base(*s.at(b[0] + (b[2] - b[0]) * k / 8, v), None) - GZ) for k in range(9)) + .3)
    lev = lambda v: 0 if v <= 290 else max(0, max(r - .07 * abs(v - w) for r, w in zip(raw, vs))) * min(1, (v - 290) / 30)
    return P, T, bed, lev


def join(c):
    """for tools/rails.py, which draws the rails: the bed they stand on and their height above GZ"""
    s = Station(c); _, T, bed, lev = roadbed(s)
    return dict(gz=GZ, run=450, bed=shapely.transform(bed, lambda a: np.array([s.at(*p) for p in a])), level=lambda x, y: F + lev(min(s.uv(x, y)[1], TOP - 3)) + .55)


def railway(s):
    P, T, bed, lev = roadbed(s); top = TOP
    s.block(.9, 196.1, 51.4, 290, 0, F, 6)
    for v in range(290, top, 6): s.poly(shapely.simplify(shapely.intersection(bed, rect(-90, v, 260, min(v + 6, top))), .2), 0, F + lev(v + 3), 15)
    for k, g in P.items():
        g = shapely.intersection(g, rect(1, 45, 196, top)); inner = shapely.buffer(g, -.55, join_style='mitre')
        s.poly(shapely.intersection(g, rect(0, 51.4, 200, 290)), F, F + 1.1, 9); s.poly(shapely.intersection(inner, rect(0, 51.4, 200, 290)), F, F + 1.45, 14)
        for v in range(290, 470, 8): s.poly(shapely.simplify(shapely.intersection(inner, rect(-60, v, 260, v + 8)), .1), F + lev(v + 4) - .8, F + lev(v + 4) + 1, 14)
        for q in shapely.get_parts(shapely.intersection(shapely.simplify(inner, .5).exterior, rect(-60, 290, 260, 470))):   # sloping edge stones
            if q.geom_type == 'LineString':
                for a, b in zip(q.coords, q.coords[1:]):
                    n = max(1, round(abs(b[1] - a[1]) / 36))
                    for k in range(n): x, y = ([a[e] + (b[e] - a[e]) * (k + f) / n for e in (0, 1)] for f in (0, 1)); s.beam((*x, F + lev(x[1]) + .85), (*y, F + lev(y[1]) + .85), 1.1, 9)
        for v in range(300, 460, 27):                                                                                       # lamps
            m = shapely.intersection(g, rect(-60, v - .2, 260, v + .2))
            if not m.is_empty and m.area > .9 and k in ('1', '2', '3', '5', '7', '9', '12', '14', '16'): u, z = m.centroid.x, F + lev(v); s.beam((u, v, z + 1), (u, v, z + 6), .35, 8); s.beam((u - 1.3, v, z + 6), (u + 1.3, v, z + 6), .4, 9)
        for v in (270, 284):                                                                                                # columns carrying the deck
            m = shapely.intersection(g, rect(0, v - .5, 197, v + .5))
            if not m.is_empty: s.box(m.centroid.x, v, .9, .9, F + 1, 8.6, 9)
    for t in T:
        t = shapely.intersection(t, rect(-60, 45, 260, top)); q = shapely.simplify(t, .6)
        for q in shapely.get_parts(q):
            if q.geom_type != 'LineString': continue
            pts = list(q.coords)
            a = min(pts, key=lambda p: p[1])
            if a[1] < 120: s.box(a[0], a[1] + 1.2, 2.6, 1, F, F + 1.6, 10)                                                     # buffer stops
    # trains: which track (u at v=140), nose at v, cars, colours of body, roof and stripe
    main = [t for t in T if t.bounds[1] < 120]
    def track(u): return min(main, key=lambda t: min(abs(q.x - u) for q in shapely.get_parts(shapely.intersection(t, rect(-60, 139, 260, 141)).centroid) if not q.is_empty) if t.intersects(rect(-60, 139, 260, 141)) else 1e9)
    for u, v0, n, car, body, roof, band in ((41, 56, 11, 23.6, 9, 6, 7), (54, 56, 11, 23.6, 9, 6, 7), (69, 95, 9, 23.6, 9, 6, 7), (84, 54, 8, 20.4, 8, 6, 13), (101, 113, 12, 20.4, 8, 6, 13), (117, 54, 12, 20.4, 8, 6, 13), (136, 95, 10, 20.4, 9, 6, 11), (154, 60, 11, 23.6, 9, 6, 7), (187, 95, 10, 20.4, 9, 6, 11)):
        t = track(u); pts = sorted(t.coords, key=lambda p: p[1]); t = LineString(pts); d0 = t.project(shapely.Point(u, v0))
        for i in range(n):
            a, b = t.interpolate(d0 + i * car), t.interpolate(d0 + (i + 1) * car - .8)
            if a.distance(b) < car - 3: break
            z = F + lev((a.y + b.y) / 2) + .4; w = math.degrees(math.atan2(b.y - a.y, b.x - a.x)); m = ((a.x + b.x) / 2, (a.y + b.y) / 2); L = a.distance(b)
            s.box(*m, L, 2.8, z + .3, z + 3.3, body, w); s.box(*m, L - .4, 2.2, z + 3.1, z + 3.8, roof, w); s.box(*m, L - .6, 3.05, z + 1.4, z + 2.4, band, w)
    # portals carrying the overhead wires
    for v in (312, 342, 372, 402, 432, 464, 498, 530):
        b = shapely.intersection(bed, rect(-90, v - .5, 260, v + .5)).bounds; z = F + lev(v); n = max(3, round((b[2] - b[0]) / 7))
        for u in (b[0] + .8, (b[0] + b[2]) / 2, b[2] - .8): s.beam((u, v, z - 1), (u, v, z + 8.4), .55, 8)
        for h in (7, 8.4): s.beam((b[0] + .8, v, z + h), (b[2] - .8, v, z + h), .4, 8)
        for i in range(n): x0, x1 = (b[0] + .8 + (b[2] - b[0] - 1.6) * (i + e) / n for e in (0, 1)); s.beam((x0, v, z + (7 if i % 2 else 8.4)), (x1, v, z + (8.4 if i % 2 else 7)), .35, 8)


def piazza(s):
    s.poly(Polygon([(58, -72), (200, -72), (200, -9), (156, -9), (156, -13.5), (57, -13.5), (57, 0), (30, 0), (30, -30), (58, -46)]).buffer(-2.7, join_style='mitre').buffer(2.7 - .4, join_style='mitre'), 0, F - .35, 14)
    banded(s, 163, 186, -49.5, -18, F, 51, 3.6, 4.4); s.block(167, 182, -44, -24, 51.2, 55, 6); s.block(169, 176, -40, -34, 54.8, 57.5, 8)                                       # the 14-storey tower
    banded(s, 81, 180, -67, -51, 6.2, 17.4, 3.7, 4.1)                                                                       # low block bridging the bus station
    for i in range(13): [s.box(82.5 + i * 8, v, .9, .9, 0, 6, 9) for v in (-65.5, -52.5)]
    for u, w in ((96, 9), (134, 9), (170, 9)): s.box(u, -59, w, 8, 0, 6, 4)
    s.block(66, 78, -65.5, -53.2, 0, 4.6, 4); s.block(65.2, 78.8, -66.3, -52.4, 4.7, 5.6, 6)                                 # travel kiosk
    s.block(182.2, 193, -66, -53.2, 0, 4.4, 4); s.block(181.6, 193.8, -66.6, -52.6, 4.5, 5.4, 6)
    for v in (-73, -81.5):                                                                                                  # bus stands
        s.block(70, 196, v - 1.6, v + 1.6, 4.6, 5.1, 9); s.block(69.6, 196.4, v - .3, v + .3, 5, 5.5, 8)
        for i in range(16): s.box(72 + i * 8.13, v, .4, .4, 0, 4.7, 8)
    for u, v in ((78, -77.3), (92, -77.3), (118, -77.3), (145, -77.3), (159, -77.3), (186, -77.3), (84, -85.8), (111, -85.8), (138, -85.8), (165, -85.8)):
        s.box(u, v, 10.9, 2.5, .3, 4.4, 10); s.box(u, v, 11.2, 2.8, 1.4, 2, 4); s.box(u, v, 11.2, 2.8, 2.9, 3.6, 4)
    s.block(68, 198, -88.5, -69.8, 0, .25, 6)
    for u0, u1, v0, v1 in ((129.5, 139.6, -47.5, -24.5), (140.6, 154.5, -48, -25.5)): s.block(u0 + .8, u1 - .8, v0 + .8, v1 - .8, 0, 4.4, 4); s.block(u0, u1, v0, v1, 4.5, 5.5, 6); s.block(u0 + 2, u1 - 2, v0 + 2, v1 - 2, 5.3, 6.3, 5)
    for u, v in ((66, -36), (66, -24), (80, -42), (94, -42), (108, -42), (122, -42), (122, -26), (80, -24)):                 # planters
        s.box(u, v, 5, 5, .3, 1.5, 5); s.box(u, v, 4, 4, 1.4, 1.8, 13); s.beam((u, v, 1.4), (u, v, 4.6), .4, 15); s.drum(u, v, 2.7, 3.4, 8.2, 13, 9, roof=2, rh=4.7)
    s.box(101, -31, 3.2, 3.2, .4, 3, 1); s.box(101, -31, 1.1, .9, 3, 5.2, 7); s.drum(101, -31, .4, 5.1, 5.8, 7, 8)              # Robert Stephenson
    s.box(60, -50, 2.4, .7, .3, 8.4, 9); arrows(s, 60, -50.6, 6.9, .72)                                                     # sign post
    for u in (70, 86, 102, 118): s.block(u, u + 6, -20.6, -19.4, .4, 1.1, 1)


def lodges(s):
    mid = []
    for x, y in ((-557.3, 2148.4), (-528.9, 2165.1)):
        gz = s.c.base(x, y, None); c = s.c; t = 32.9; a = math.radians(t); p = lambda q, r: (x + q * math.cos(a) - r * math.sin(a), y + q * math.sin(a) + r * math.cos(a)); mid.append((x, y))
        b = lambda q, r, w, d, lo, h, col, **k: c.box(*p(q, r), w, d, lo, h, col, t, gz=gz, **k)
        b(0, 0, 9, 8.6, 0, .9, 14); b(0, 0, 7.8, 7.4, .9, 7.2, 1)
        for q in (-1, 1):
            for r in (-1, 1):
                b(q * 3.3, r * 3.1, 1.9, 1.9, .8, 7.1, 1)                                                                   # corner piers, each course cut with the name of a town
                for k in range(6): b(q * 3.3, r * 3.1, 2.5, 2.5, 1.2 + k, 1.85 + k, 14)
        b(0, 0, 9.6, 9.2, 7.1, 7.9, 14); b(0, 0, 8.6, 8.2, 7.8, 8.9, 1); b(0, 0, 9, 8.6, 8.8, 9.2, 14); b(0, 0, 7.4, 7, 9, 10.4, 6, roof=1, rh=1.3)
        for q, r, w, d in ((0, -1, 1, 0), (0, 1, 1, 0), (-1, 0, 0, 1), (1, 0, 0, 1)):
            b(q * 4, r * 3.8, 2.4 if w else .7, .7 if w else 2.4, .9, 5.6, 6); b(q * 4.05, r * 3.85, 3.4 if w else .9, .9 if w else 3.4, 5.7, 6.4, 14); b(q * 4.1, r * 3.9, 3 if w else .8, .8 if w else 3, 8, 9.7, 1)
    x, y = (mid[0][0] + mid[1][0]) / 2 - 2.5, (mid[0][1] + mid[1][1]) / 2 + 4; gz = s.c.base(x, y, None); c = s.c; t = 32.9; a = math.radians(t)
    for w, lo, h, col in ((9, 0, .5, 14), (7.4, .4, 1, 1), (4.2, .9, 3.6, 1), (4.8, 3.5, 4, 14), (2.5, 3.9, 5.4, 1)): c.box(x, y, w, w, lo, h, col, t, gz=gz)
    for k, w in enumerate((2.1, 1.95, 1.8, 1.65)): c.box(x, y, w, w, 5.3 + k * 1.9, 7.3 + k * 1.9, 1, t, gz=gz)                                 # the obelisk
    c.box(x, y, 1.5, 1.5, 12.8, 14.6, 1, t, gz=gz, roof=1, rh=1.6)
    for i in range(4):
        q = a + math.pi / 4 + i * math.pi / 2; X, Y = x + 3.9 * math.cos(q), y + 3.9 * math.sin(q); c.box(X, Y, 1.3, 1.3, .9, 1.9, 1, t, gz=gz); c.box(X, Y, .75, .6, 1.9, 3.6, 7, t, gz=gz); c.drum(X, Y, .3, 3.5, 4.1, 7, 6, gz=gz)


def hs2(s):
    """cleared land west of the station: hoardings, the outline of the new box, cranes and cabins"""
    c = s.c; ring = [(-5, 64), (-5, 288), (-62, 288), (-62, 64)]; G = lambda u, v: c.base(*s.at(u, v), None)
    for (a, b), (d, e) in zip(ring, ring[1:] + ring[:1]):
        L = math.hypot(d - a, e - b); n = round(L / 14); t = math.degrees(math.atan2(e - b, d - a))
        for i in range(n): u, v = a + (d - a) * (i + .5) / n, b + (e - b) * (i + .5) / n; s.box(u, v, L / n - .3, .4, 0, 3, 9 if i % 3 else 12, t, gz=G(u, v))
    for u, v0, v1 in ((-52, 80, 270), (-49, 80, 270), (-18, 80, 270), (-15, 80, 270)):
        for k in range(8): v = v0 + (v1 - v0) * (k + .5) / 8; s.box(u, v, .8, (v1 - v0) / 8, 0, .9, 5, gz=G(u, v))
    for v in range(92, 270, 22): s.box(-33.5, v, 29, 1.1, .2, 1.4, 8, gz=G(-33.5, v))
    for i, (u, v) in enumerate(((-55, 274), (-44, 274), (-33, 274), (-22, 274))):
        g = G(u, v)
        for k in range(3 if i % 2 else 2): s.box(u, v + 6, 9.6, 5.6, k * 3, k * 3 + 2.8, (9, 12, 13)[(i + k) % 3], gz=g); s.box(u, v + 6, 9.9, 5.9, k * 3 + 2.6, k * 3 + 3.1, 8, gz=g)
    for u, v, r, h in ((-34, 104, 9, 5), (-28, 126, 7, 4)): s.drum(u, v, r, 0, h, 15, 10, gz=G(u, v), roof=1, rh=h - .3)
    for u, v, H, jib, brg in ((-34, 150, 46, 38, 60), (-33, 222, 56, 40, 160)):                                              # tower cranes
        g = G(u, v); B = lambda a, b, t=.4, col=11: s.beam(a, b, t, col, g); q = [(-.9, -.9), (.9, -.9), (.9, .9), (-.9, .9)]; s.box(u, v, 6, 6, 0, 1.4, 5, gz=g)
        for a, b in q: B((u + a, v + b, 1), (u + a, v + b, H))
        n = int(H // 4)
        for i in range(n):
            for k in (i % 2, i % 2 + 2): a, b = q[k], q[(k + 1) % 4]; B((u + a[0], v + a[1], 1 + i * (H - 1) / n), (u + b[0], v + b[1], 1 + (i + 1) * (H - 1) / n), .35)
        x, y = math.cos(math.radians(brg)), math.sin(math.radians(brg)); J = lambda r, z: (u + r * x, v + r * y, z); s.box(u, v, 2.4, 2.4, H, H + 2.4, 9, gz=g)
        B(J(-13, H + 2.2), J(jib, H + 2.2), .8); B(J(3, H + 4), J(jib - 4, H + 3.4), .45); B(J(0, H + 2), J(0, H + 9), .8); B(J(0, H + 9), J(-12, H + 2.6), .35); B(J(0, H + 9), J(jib * .65, H + 4), .35)
        for i in range(9): r0, r1 = 3 + i * (jib - 8) / 9, 3 + (i + 1) * (jib - 8) / 9; B(J(r0, H + (2.4 if i % 2 else 3.9)), J(r1, H + (3.9 if i % 2 else 2.4)), .35)
        w = J(-11.5, 0); s.box(w[0], w[1], 3, 3, H - 1, H + 1.7, 5, brg, gz=g); B(J(jib * .7, H + 2), J(jib * .7, 14), .35, 8)
    for u, v in ((-44, 118), (-22, 196)): g = G(u, v); s.box(u, v, 5, 3.4, .3, 3, 11, gz=g); s.beam((u + 3, v, .5), (u + 3, v, 21), .9, 11, g); s.beam((u - 2, v, 3), (u + 3, v, 17), .4, 8, g)     # piling rigs


def build(c):
    s = Station(c); front(s); deck(s); railway(s); piazza(s); lodges(s); hs2(s)
