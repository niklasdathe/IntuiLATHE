"""Where water runs and stays in a body of air with overhangs: the machine as small cubes.

The height map of intuilathe/drain.py sees only the uppermost surface, so a cover with room below it looks like a dam. Here the CAD bodies fill
cubes of `STEP`; water falls through air, runs on a floor to the nearest edge and fills a hollow until it finds a way out (communicating
vessels). A cube with any solid in it counts as closed, so slits below about 2 mm do not drain; real slits that narrow hold water by its surface
tension too (capillary length 2.7 mm). Speed, sticking drops and films are not covered.
"""
from __future__ import annotations

import heapq
from dataclasses import dataclass

import numpy as np
from scipy import ndimage

STEP, FINE = 2.0, 2                           # mm; samples per cube and axis
CROSS = ndimage.generate_binary_structure(2, 1)


def read_obj(path):
    """(vertices, triangles, body of every triangle, names)"""
    v, f, own, names = [], [], [], []
    for line in open(path):
        if line.startswith("v "):
            v.append([float(q) for q in line.split()[1:4]])
        elif line[:2] in ("o ", "g "):
            names.append(line.split()[1])
        elif line.startswith("f "):
            i = [int(q.split("/")[0]) - 1 for q in line.split()[1:]]
            f += [(i[0], a, b) for a, b in zip(i[1:], i[2:])]
            own += [max(len(names) - 1, 0)] * (len(i) - 2)
    return np.array(v), np.array(f), np.array(own), names


def crossings(tri, lo, n, d):
    """Where vertical lines through the samples cross the triangles: (column, height, +1 upwards or -1 downwards)."""
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    det = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
    keep = abs(det) > 1e-9
    tri, det = tri[keep], det[keep]
    i0 = np.clip(np.ceil((tri[:, :, :2].min(1) - lo[:2]) / d).astype(int), 0, np.array(n[:2]))
    i1 = np.clip(np.floor((tri[:, :, :2].max(1) - lo[:2]) / d).astype(int) + 1, 0, np.array(n[:2]))
    size = np.maximum(i1 - i0, 0)
    count = size.prod(1)
    order = np.argsort(count)
    out, total = [], np.cumsum(count[order])
    cuts = np.searchsorted(total, np.arange(4_000_000, total[-1] + 4_000_000, 4_000_000)) + 1
    for part in np.split(order, np.unique(np.clip(cuts, 0, len(order)))):
        k = np.repeat(part, count[part])
        if not len(k):
            continue
        local = np.arange(len(k)) - np.repeat(np.cumsum(count[part]) - count[part], count[part])
        i, j = i0[k, 0] + local // size[k, 1], i0[k, 1] + local % size[k, 1]
        x, y = lo[0] + i * d, lo[1] + j * d
        a, b, c = tri[k, 0], tri[k, 1], tri[k, 2]
        s = ((x - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (y - a[:, 1])) / det[k]
        t = ((b[:, 0] - a[:, 0]) * (y - a[:, 1]) - (x - a[:, 0]) * (b[:, 1] - a[:, 1])) / det[k]
        m = (s >= 0) & (t >= 0) & (s + t <= 1)
        out.append((i[m] * n[1] + j[m], (a[:, 2] + s * (b[:, 2] - a[:, 2]) + t * (c[:, 2] - a[:, 2]))[m], np.sign(det[k][m]).astype(np.int8)))
    return tuple(np.concatenate(q) for q in zip(*out))


def fill(v, f, lo, shape, step=STEP, fine=FINE):
    """(grid (x, y, z up), True where a cube holds solid; height of the floor right below each cube, NaN where no face is there).
    Bodies may overlap; every one has to be closed."""
    d = step / fine
    n = [q * fine for q in shape]
    off = np.array([0.4137, 0.4639, 0.4871]) * d              # samples off the round numbers of the design, so none falls on an edge
    first = np.asarray(lo, float) + off
    col, z, up = crossings(v[f], first, n, d)
    k = np.clip(np.ceil((z - first[2]) / d).astype(int), 0, n[2])
    out = np.zeros(shape, bool)
    band = shape[0] // 8 + 1                                  # in slabs, to save memory
    x = col // n[1]
    for a in range(0, shape[0], band):
        b = min(a + band, shape[0])
        m = (x >= a * fine) & (x < b * fine)
        w = np.zeros(((b - a) * fine, n[1], n[2] + 1), np.int8)
        np.add.at(w, (x[m] - a * fine, col[m] % n[1], k[m]), -up[m])
        w = np.cumsum(w, axis=2, dtype=np.int8)[:, :, :-1] > 0
        out[a:b] = w.reshape(b - a, fine, shape[1], fine, shape[2], fine).any(axis=(1, 3, 5))
    floor = np.full(shape, np.nan, np.float32)                # upper faces, so that water finds the lower side of a floor that falls less than a cube
    m = (up > 0) & (k > 0)
    i, j, c = col[m] // n[1] // fine, col[m] % n[1] // fine, (k[m] - 1) // fine + 1
    q = c < shape[2]            # the cube over the highest sample inside
    np.fmax.at(floor, (i[q], j[q], c[q]), z[m][q].astype(np.float32))
    return out, floor


@dataclass
class Way:
    """Way of the water in every layer."""
    fall: np.ndarray                          # cube drops to the one below
    into: np.ndarray                          # flat index in the layer of the next cube on the way to an edge, -1 for none
    dist: np.ndarray                          # steps to that edge
    pool: np.ndarray                          # water stands here once it has rained long enough
    basin: np.ndarray                         # number of the pool, 0 for none
    spill: dict                               # basin -> (layer, flat indices in the layer) where it runs over, missing if it never does


def ways(solid, drain, floor=None):
    """solid, drain: grids (x, y, z). Drains swallow everything. floor: exact heights from fill(), else floors are taken as level."""
    nx, ny, nz = solid.shape
    air = ~solid
    fall = np.zeros_like(solid)
    into = np.full(solid.shape, -1, np.int32)
    dist = np.zeros(solid.shape, np.int32)
    pool = np.zeros_like(solid)
    flat = np.arange(nx * ny, dtype=np.int32).reshape(nx, ny)
    below, over = np.zeros((nx, ny), bool), []
    for k in range(nz):
        A = air[:, :, k]
        free = np.zeros((nx, ny), bool) if k == 0 else air[:, :, k - 1] & ~below
        X = A & (free | drain[:, :, k])                      # an edge or a drain
        fall[:, :, k] = A & free & ~drain[:, :, k]
        lab, m = ndimage.label(A, CROSS)
        has = np.zeros(m + 1, bool)
        has[lab[X]] = True
        has[0] = False
        P = A & ~has[lab]
        pool[:, :, k] = P
        rises = A & ~P & below                                # the pool below runs over in this layer
        if rises.any():
            over.append((k, rises))
        level = np.zeros((nx, ny)) if floor is None else np.where(np.isfinite(floor[:, :, k]) & ~below, floor[:, :, k], -1e9)
        _towards_edges(A & ~P, X, level, into[:, :, k], dist[:, :, k])
        below = P
    basin, _ = ndimage.label(pool)
    spill = {}
    for k, r in over:
        ij = np.argwhere(r)
        b = basin[ij[:, 0], ij[:, 1], k - 1]
        for q in np.unique(b):
            spill[int(q)] = (k, flat[ij[b == q, 0], ij[b == q, 1]])
    return Way(fall, into, dist, pool, basin, spill)


def _towards_edges(A, X, level, into, dist):
    """Next cube for the water on the floors of one layer: priority flood from the edges (Barnes, Lehman, Mulla 2014), so it leaves over the lowest one."""
    nx, ny = A.shape
    a, x, h = np.pad(A, 1).ravel().tolist(), np.pad(X, 1).ravel().tolist(), np.pad(level, 1).ravel().tolist()
    w, done = ny + 2, {}
    turn = 0
    heap = []
    for i in np.flatnonzero(np.pad(X & ndimage.binary_dilation(A & ~X, CROSS), 1)).tolist():
        done[i] = 0
        for j in (i - w, i + w, i - 1, i + 1):
            if a[j] and not x[j]:
                turn += 1
                heap.append((h[j], turn, j, i))
    heapq.heapify(heap)
    while heap:
        z, _, i, src = heapq.heappop(heap)
        if i in done:
            continue
        around = [j for j in (i - w, i + w, i - 1, i + 1) if j in done and not x[j]]
        low = min(around, key=h.__getitem__, default=None)
        if low is not None and h[low] < h[i] - 0.02:          # downhill on the floor rather than over an edge beside it
            src = low
        done[i] = done[src] + 1
        r, c = divmod(i, w)
        into[r - 1, c - 1] = (src // w - 1) * ny + src % w - 1
        dist[r - 1, c - 1] = done[i]
        for j in (i - w, i + w, i - 1, i + 1):
            if a[j] and not x[j] and j not in done:
                turn += 1
                heapq.heappush(heap, (max(z, h[j]), turn, j, i))


def rain(w, source, drain, rounds=60):
    """Lets the amounts in `source` (grid) run. Returns (amount that passes every cube, amount swallowed by every cube of a drain, basins that got
    water, amount that never leaves). A basin passes on what it gets once it is full."""
    nx, ny, nz = source.shape
    passed, gone, wet, stuck = np.zeros(source.shape, np.float32), np.zeros(source.shape, np.float32), set(), 0.0
    src = source.astype(np.float32).copy()
    total = src.sum()
    for _ in range(rounds):
        if src.sum() < 1e-6 * total:
            break
        inside = np.zeros(int(w.basin.max()) + 1)
        for k in range(nz - 1, -1, -1):
            q = src[:, :, k].ravel()
            if not q.any():
                continue
            I, D = w.into[:, :, k].ravel(), w.dist[:, :, k].ravel()
            at = np.flatnonzero(q)
            for g in range(int(D[at].max()), 0, -1):          # along the floor, the farthest first
                at = np.flatnonzero((D == g) & (q > 0))
                np.add.at(q, I[at], q[at])
            q = q.reshape(nx, ny)
            passed[:, :, k] += q
            edge = w.dist[:, :, k] == 0
            hit = q * (edge & drain[:, :, k])
            gone[:, :, k] += hit
            P = w.pool[:, :, k]
            if (q[P] > 0).any():
                np.add.at(inside, w.basin[:, :, k][P], q[P])
            if k:
                wet.update(np.unique(w.basin[:, :, k - 1][(q > 0) & ~P & w.pool[:, :, k - 1]]).tolist())      # runs over a full pool
                src[:, :, k - 1] += q * (edge & w.fall[:, :, k])
        src = np.zeros_like(src)
        for b in np.flatnonzero(inside):
            wet.add(int(b))
            if b in w.spill:
                k, i = w.spill[b]
                src[i // ny, i % ny, k] += inside[b] / len(i)
            else:
                stuck += inside[b]
    return passed, gone, sorted(wet), float(stuck + src.sum())


def upper(solid):
    """Grid that is True in the air cube right over the uppermost solid of every column: where even rain lands."""
    top = solid.shape[2] - 1 - np.argmax(solid[:, :, ::-1], axis=2)
    out = np.zeros_like(solid)
    ok = solid.any(axis=2) & (top < solid.shape[2] - 1)
    i, j = np.nonzero(ok)
    out[i, j, top[ok] + 1] = True
    return out
