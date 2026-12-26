"""Gives each cable its place in the bundles, so that cables run side by side and none winds around another.

Where the guides of several cables pass the same spot (design/cables.py), the bundle has a station: places on a hexagonal grid across the way of the bundle.
Which cable gets which place is found by swapping two at a time until the ways from place to place are short and bend little (simulated annealing,
Kirkpatrick et al. 1983). In a plane, the shortest pairing of two sets of points has no crossings, so short ways untangle the bundle."""
from __future__ import annotations

import math

import numpy as np

NEAR = 13.0                                    # mm: guide points of two cables closer than this belong to one station
TURN = 12.0                                    # mm of way that a bend of one radian costs


def hexagon(n, pitch):
    """The n places of a hexagonal grid nearest to the middle, their mean at the middle."""
    k = int(math.sqrt(n)) + 2
    q = np.array([((i + 0.5 * (j % 2)) * pitch, j * pitch * math.sqrt(3) / 2) for i in range(-k, k + 1) for j in range(-k, k + 1)])
    q = q[np.argsort(np.round(np.hypot(*(q - (0.21 * pitch, 0.13 * pitch)).T), 6), kind="stable")[:n]]
    return q - q.mean(axis=0)


def way(p):
    """Length of a way with corners, and what its bends cost."""
    v = np.diff(p, axis=0)
    n = np.linalg.norm(v, axis=1)
    c = (v[1:] * v[:-1]).sum(1) / np.maximum(n[1:] * n[:-1], 1e-9)
    return float(n.sum() + TURN * np.arccos(np.clip(c, -1, 1)).sum())


def stations(runs):
    """[[(cable, index of the point)]]: every cable at most once in each; ends of cables stay where they are."""
    left = [(i, k) for i, q in enumerate(runs) for k in range(1, len(q) - 1)]
    at = {(i, k): np.asarray(runs[i][k], float) for i, k in left}
    out = []
    while left:
        # the spot that most cables pass comes first
        near = {a: {} for a in left}
        for a in left:
            for b in left:
                d = np.linalg.norm(at[a] - at[b])
                if d <= NEAR and (b[0] not in near[a] or d < near[a][b[0]][0]):
                    near[a][b[0]] = (d, b)
        best = max(left, key=lambda a: (len(near[a]), -sum(d for d, _ in near[a].values())))
        if len(near[best]) < 2:
            break
        group = [b for _, b in near[best].values()]
        out.append(group)
        left = [a for a in left if a not in group]
    return out


def arrange(runs, sizes, gap=1.0, seed=1, moves=60000):
    """The runs [(points)] of cables of the diameters `sizes` with every shared point moved to a place of its own."""
    rng = np.random.default_rng(seed)
    ps = [np.array(q, float) for q in runs]
    groups = [g for g in stations(runs)]
    seats = []
    for g in groups:
        ways = [H / max(np.linalg.norm(H), 1e-9) for H in (ps[i][k + 1] - ps[i][k - 1] for i, k in g)]
        t = sum(w if w @ ways[0] >= 0 else -w for w in ways)
        t = t / max(np.linalg.norm(t), 1e-9)
        a = np.cross(t, (0, 1, 0) if abs(t[1]) < 0.8 else (0, 0, 1))
        a /= np.linalg.norm(a)
        b = np.cross(t, a)
        middle = np.mean([ps[i][k] for i, k in g], axis=0)
        pitch = math.sqrt(np.mean([sizes[i] ** 2 for i, _ in g])) + gap
        q = hexagon(len(g), pitch)
        seats.append([middle + x * a + y * b for x, y in q])
    for g, s in zip(groups, seats):
        for (i, k), p in zip(g, s):
            ps[i][k] = p
    cost = [way(p) for p in ps]
    for m in range(moves if groups else 0):
        warm = 15.0 * (1 - m / moves) ** 2 + 1e-6
        g = groups[rng.integers(len(groups))]
        (i, k), (j, n) = (g[c] for c in rng.choice(len(g), 2, replace=False))
        ps[i][k], ps[j][n] = ps[j][n].copy(), ps[i][k].copy()
        new = way(ps[i]), way(ps[j])
        d = sum(new) - cost[i] - cost[j]
        if d <= 0 or rng.random() < math.exp(-d / warm):
            cost[i], cost[j] = new
        else:
            ps[i][k], ps[j][n] = ps[j][n].copy(), ps[i][k].copy()
    return ps, sum(cost)
