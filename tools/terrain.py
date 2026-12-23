"""Repairs shared by build_data.py and elizabeth.py for the 100 m ground heights."""
import numpy as np

NONE = -32768

def mend(A):
    """Fill false pits: the source stamps a canal's water level on single cells of much higher ground, and drags their neighbours halfway down.
    A cell counts as a pit when it is well below nearly everything 300 m around it and has a height that turns up in many such pits;
    real valleys do not repeat to the decimetre. Heights are in tenths of a metre. Returns the cells changed."""
    pad = np.pad(A, 3, constant_values=NONE).astype(float); pad[pad == NONE] = np.nan; h, w = A.shape
    ring = np.stack([pad[3 + a:3 + a + h, 3 + b:3 + b + w] for a in range(-3, 4) for b in range(-3, 4) if max(abs(a), abs(b)) == 3]); full = np.isfinite(ring).all(0) & (A != NONE)
    low = np.where(full, np.sort(np.nan_to_num(ring, nan=1e6), 0)[3], np.nan); core = full & (A < low - 50)
    v, n = np.unique(A[core], return_counts=True); core &= np.isin(A, v[n >= 12]) | (A < np.median(ring, 0) - 200) & (A < np.nan_to_num(ring, nan=1e6).min(0) - 80); halo = np.pad(core, 1); halo = np.any([halo[1 + a:1 + a + h, 1 + b:1 + b + w] for a in (-1, 0, 1) for b in (-1, 0, 1)], 0) & full & (A < low - 15); bad = core | halo
    F = A.astype(float); F[bad] = low[bad]
    for _ in range(60): p = np.pad(F, 1, mode='edge'); F = np.where(bad, (p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 4, F)
    A[bad] = np.round(F[bad])
    A[(A != NONE) & (A < 3)] = 3                    # nothing lower than the river's surface, or the water would stand above its banks
    return bad

def level(A, X, Y, a, b, flat, edge):
    """level ground along the line from a to b: flat to one distance from it, back to the real ground at the other"""
    dx, dy = b[0] - a[0], b[1] - a[1]; gx, gy = X[None] - a[0], Y[:, None] - a[1]; t = np.clip((gx * dx + gy * dy) / (dx * dx + dy * dy + 1e-9), 0, 1); d = np.hypot(gx - t * dx, gy - t * dy); m = (d < edge) & (A != NONE); top = np.percentile(A[(d < flat) & (A != NONE)], 80); k = np.clip((edge - d) / (edge - flat), 0, 1); k = k * k * (3 - 2 * k)
    A[m] = np.round(A * (1 - k) + np.maximum(A, top) * k)[m]; near = d < flat; A[near & m] = round(top)

def grow(m, r):
    """every cell within r cells of m"""
    out = m.copy(); h, w = m.shape
    for a in range(-r, r + 1):
        b = int((r * r - a * a) ** .5); c = np.pad(m, ((0, 0), (b + 1, b))).astype(np.int32).cumsum(1); wide = c[:, 2 * b + 1:] - c[:, :w] > 0
        out[max(0, a):h + min(0, a)] |= wide[max(0, -a):h + min(0, -a)]
    return out

def close(near, r):
    """fill gaps and notches up to 2r cells wide, without growing the outer edge"""
    p = np.pad(near, r + 1); return ~grow(~grow(p, r), r)[r + 1:-r - 1, r + 1:-r - 1] | near

def fill_holes(near):
    """land wherever it is fully surrounded by land"""
    out = np.pad(~near, 1, constant_values=True); sea = np.zeros_like(out); sea[0] = sea[-1] = True; sea[:, 0] = sea[:, -1] = True; n = -1
    while sea.sum() != n:
        n = sea.sum()
        for _ in range(20): g = sea.copy(); g[1:] |= sea[:-1]; g[:-1] |= sea[1:]; g[:, 1:] |= sea[:, :-1]; g[:, :-1] |= sea[:, 1:]; sea = g & out
    return ~sea[1:-1, 1:-1]
