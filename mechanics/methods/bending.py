"""Can the sheet be folded on a press brake? Every fold order is played through against the punch.

Air bending: the sheet lies on the die, the punch comes from above, both sides swing up. All folds of
the bed point inwards, so the punch stands inside the profile. Checked for each fold from flat to the final
angle: the profile against the punch, clamp and ram. Tool sizes are typical, assumed: straight punch 10 mm wide and
200 mm tall (long type), clamp 60 mm wide and 100 mm tall, ram 120 mm wide above it.
  python3 -m methods.bending     writes docs/figures/bending.png
"""
from __future__ import annotations

from itertools import permutations

import numpy as np
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

from .methods import A, B, C, D, Y0

PUNCH = unary_union([Polygon([(0, 0), (5, 8), (5, 200), (-5, 200), (-5, 8)]), Polygon([(-30, 200), (30, 200), (30, 300), (-30, 300)]),
                     Polygon([(-60, 300), (60, 300), (60, 900), (-60, 900)])])


def flanges(path):
    """Lengths and the fold angles (0 = flat) of a cross-section path; all folds must turn the same way."""
    v = np.diff(np.asarray(path, float), axis=0)
    a = np.unwrap(np.arctan2(v[:, 1], v[:, 0]))
    t = np.diff(a)
    if not (np.all(t > 0) or np.all(t < 0)):
        raise ValueError("folds in both directions")
    return np.hypot(*v.T), np.abs(t)


def shape(ln, ang, at):
    """Profile with fold `at` at the origin, its two sides rising evenly; the inside is up."""
    out = [np.zeros(2)]
    d = ang[at] / 2                                     # right side
    p = np.zeros(2)
    for i in range(at + 1, len(ln)):
        p = p + ln[i] * np.array([np.cos(d), np.sin(d)])
        out.append(p)
        d += ang[i] if i < len(ang) else 0
    d, p = np.pi - ang[at] / 2, np.zeros(2)             # left side
    for i in range(at, -1, -1):
        p = p + ln[i] * np.array([np.cos(d), np.sin(d)])
        out.insert(0, p)
        d -= ang[i - 1] if i > 0 else 0
    return np.array(out)


def play(path, order, steps=30):
    """(ok, fold index of the clash, reached share of that fold, profile then)."""
    ln, final = flanges(path)
    ang = np.zeros(len(final))
    for k in order:
        for s in np.linspace(0, 1, steps + 1):
            ang[k] = s * final[k]
            p = shape(ln, ang, k)
            tip = LineString([[0, 2], [0, 3]])
            if LineString(p).difference(tip.buffer(12)).intersects(PUNCH) or not LineString(p).is_simple:
                return False, k, s, p
    return True, None, 1.0, p


def best(path):
    """Fold order that gets furthest: (ok, order, number of folds done, clash)."""
    n = len(flanges(path)[1])
    res = []
    for o in permutations(range(n)):
        r = play(path, o)
        res.append((n if r[0] else o.index(r[1]) + r[2], o, r))
    return max(res, key=lambda q: q[0])


F = 30.0 / np.sqrt(2)
CANDIDATES = {
    "closed profile with web (4 folds)": [(62.0, Y0), C, D, A, B, C],
    "closed profile, web separate (3 folds)": [C, D, A, B, C],
    "open profile, foot flanges (4 folds)": [(D[0] + F, D[1] - F), D, A, B, C, (C[0] - F, C[1] + F)],
    "open profile (2 folds)": [D, A, B, C],
}


def figure():
    import matplotlib.pyplot as plt

    from intuilathe.figures import BG, FIG, INK, MUTED
    fig, ax = plt.subplots(1, len(CANDIDATES), figsize=(15, 5.4), facecolor=BG)
    for a, (n, path) in zip(ax, CANDIDATES.items()):
        done, order, (ok, k, s, p) = best(path)
        for g in PUNCH.geoms if hasattr(PUNCH, "geoms") else [PUNCH]:
            a.fill(*g.exterior.xy, color="#c4c3bd")
        a.plot(*p.T, color="#2a78d6" if ok else "#c0392b", lw=3, solid_joinstyle="round")
        a.set_title(f"{n}\n" + ("can be folded" if ok else f"stops at {done:.1f} of {len(order)} folds"), fontsize=10.5, color=INK, loc="left")
        a.set_xlim(-290, 290)
        a.set_ylim(-20, 620)
        a.set_aspect("equal")
        a.set_axis_off()
    fig.text(0.13, 0.04, "Last fold, or first clash, of the best fold order. Grey: punch, clamp and ram, typical sizes assumed.", color=MUTED, fontsize=10)
    fig.savefig(FIG / "bending.png", dpi=120, facecolor=BG, bbox_inches="tight")


if __name__ == "__main__":
    for n, path in CANDIDATES.items():
        d, o, r = best(path)
        print(f"{n}: {'ok' if r[0] else 'clash'} order {o} folds done {d:.2f}")
    figure()
