"""Pour test on the CAD: where water stays on the surfaces seen from above, in the installed tilt.

The meshed bodies become a height map (grid in the bench plane); a priority flood from the open
border fills every hollow (Barnes, Lehman, Mulla 2014). Slits narrower than the grid, undersides and
splash are not covered.
"""
from __future__ import annotations

import heapq

import numpy as np


def read_obj(path):
    v, f = [], []
    for line in open(path):
        w = line.split()
        if line.startswith("v "):
            v.append([float(q) for q in w[1:4]])
        elif line.startswith("f "):
            i = [int(q.split("/")[0]) - 1 for q in w[1:]]
            f += [(i[0], a, b) for a, b in zip(i[1:], i[2:])]
    return np.array(v), np.array(f)


def height_map(v, f, h=2.0, border=3):
    """(heights, x0, y0); cells with nothing below are -inf. z is up."""
    lo = v[:, :2].min(axis=0) - border * h
    n = np.ceil((v[:, :2].max(axis=0) - lo) / h).astype(int) + border
    H = np.full(n, -np.inf)
    for a, b, c in v[f]:
        d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(d) < 1e-9:
            continue
        p = np.array([a, b, c])
        i0 = np.maximum(np.floor((p[:, :2].min(axis=0) - lo) / h - 0.5).astype(int), 0)
        i1 = np.ceil((p[:, :2].max(axis=0) - lo) / h).astype(int) + 1
        X, Y = np.meshgrid(lo[0] + (np.arange(i0[0], i1[0]) + 0.5) * h, lo[1] + (np.arange(i0[1], i1[1]) + 0.5) * h, indexing="ij")
        s = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / d
        t = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / d
        z = np.where((s >= -1e-9) & (t >= -1e-9) & (s + t <= 1 + 1e-9), a[2] + s * (b[2] - a[2]) + t * (c[2] - a[2]), -np.inf)
        W = H[i0[0]:i1[0], i0[1]:i1[1]]
        np.maximum(W, z[:W.shape[0], :W.shape[1]], out=W)
    return H, *lo


def pools(H):
    """Water depth left on every cell; cells of -inf are open and drain."""
    F = np.full(H.shape, np.inf)
    q = []
    edge = np.zeros(H.shape, bool)
    edge[[0, -1]] = edge[:, [0, -1]] = True
    for i, j in np.argwhere(edge | ~np.isfinite(H)):
        F[i, j] = H[i, j]
        heapq.heappush(q, (F[i, j], i, j))
    while q:
        z, i, j = heapq.heappop(q)
        for a in (i - 1, i, i + 1):
            for b in (j - 1, j, j + 1):
                if 0 <= a < H.shape[0] and 0 <= b < H.shape[1] and F[a, b] == np.inf:
                    F[a, b] = max(H[a, b], z)
                    heapq.heappush(q, (F[a, b], a, b))
    return np.where(np.isfinite(H), F - np.where(np.isfinite(H), H, 0), 0.0)


def drains_to(H, sinks):
    """Label of the sink every cell runs into, over the lowest saddle on its way. sinks: labels > 0 on sink cells,
    0 elsewhere. Cells of -inf carry nothing and get 0."""
    L = np.where(np.isfinite(H), sinks, 0).astype(int)
    q = [(H[i, j], int(i), int(j)) for i, j in np.argwhere(L > 0)]
    heapq.heapify(q)
    while q:
        z, i, j = heapq.heappop(q)
        for a in (i - 1, i, i + 1):
            for b in (j - 1, j, j + 1):
                if 0 <= a < H.shape[0] and 0 <= b < H.shape[1] and L[a, b] == 0 and np.isfinite(H[a, b]):
                    L[a, b] = L[i, j]
                    heapq.heappush(q, (max(H[a, b], z), a, b))
    return L
