"""Does the lid shut while the key is still in the chuck? Free way from the chuck's rim outwards to what stands still, for every
direction in which a key can point. `python3 -m design.chuck_key` writes chuck_key.png."""
import numpy as np

from . import enclosure as E
from .flat import solid
from .spindle import P

KEY = {"model": "Hoffmann 317810 100, 8 mm square, spring sleeve pushes it out", "long": 130.0, "r": 5.0,        # read: hoffmann-group.com, 2026-12-27; r assumed
       "in": 10.0}                                 # depth in the chuck, assumed
OUT = KEY["long"] - KEY["in"]                      # stands out of the rim
FIXED = ("enclosure", "cover", "structure", "coolant", "headstock")


def triangles(z, groups=FIXED):
    """Triangles of the bodies near the plane of the key, with the name of the body. Bodies the solid maker does not know are left out: springs and the like."""
    tri, names = [], []
    for name, part, at, group in E.scene("cut"):
        if group not in groups:
            continue
        try:
            m = solid(part, 48).to_mesh()
        except (ValueError, RuntimeError):
            continue
        v = np.asarray(m.vert_properties, float)[:, :3]
        t = (v if at is None else v @ np.asarray(at)[:3, :3].T + np.asarray(at)[:3, 3])[np.asarray(m.tri_verts)]
        t = t[(t[:, :, 2].min(axis=1) < z + 2 * KEY["r"]) & (t[:, :, 2].max(axis=1) > z - 2 * KEY["r"])]
        tri.append(t)
        names += [name] * len(t)
    return np.concatenate(tri), np.array(names)


def way(tri, o, d):
    """Distance along the ray from o in direction d to the nearest triangle, and its number (Moeller and Trumbore)."""
    a, e1, e2 = tri[:, 0], tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    h = np.cross(d, e2)
    det = (e1 * h).sum(axis=1)
    ok = abs(det) > 1e-9
    f = 1 / np.where(ok, det, 1.0)
    s = o - a
    q = np.cross(s, e1)
    u, w, r = f * (s * h).sum(axis=1), f * (q @ d), f * (e2 * q).sum(axis=1)
    r = np.where(ok & (u >= -1e-9) & (w >= -1e-9) & (u + w <= 1 + 1e-9) & (r > 0), r, np.inf)
    return r.min(), int(r.argmin())


def room(step=5):
    """[(angle, free way from the rim, what is there)]; angle 0 points up the slope (X), 90 away from the bed (Y), to the lid."""
    z, R = P["chuck"]["body"] / 2, P["chuck"]["d"] / 2
    tri, names = triangles(z)
    out = []
    for a in range(0, 360, step):
        d = np.array([np.cos(np.radians(a)), np.sin(np.radians(a)), 0.0])
        side = np.array([-d[1], d[0], 0.0])
        rays = [way(tri, d * R + side * i + np.array([0, 0, z + j]), d) for i in (-KEY["r"], 0, KEY["r"]) for j in (-KEY["r"], 0, KEY["r"])]
        r, k = min(rays)
        out.append((a, round(float(r), 1), str(names[k]) if np.isfinite(r) else ""))
    return out


def blocked(rows):
    """Angles at which a key left in the chuck keeps the lid from shutting."""
    return [a for a, r, what in rows if r < OUT and what in ("lid", "window", "window_frame")]


def picture(rows, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    f, ax = plt.subplots(figsize=(6.4, 5.6), subplot_kw={"projection": "polar"})
    a, r = np.radians([q[0] for q in rows]), np.array([min(q[1], 300.0) for q in rows])
    stop = set(blocked(rows))
    ax.fill(np.radians(range(360)), np.full(360, 50.0), color="#8fa3b5")
    ax.text(0, 0, "chuck", ha="center", va="center", fontsize=9)
    ax.plot(np.append(a, a[0]), 50 + np.append(r, r[0]), color="#1f2933", lw=1.6, label="lid, tub and covers, what stands nearest")
    for hit, c, t in ((True, "#1f5fa8", "key keeps the lid open"), (False, "#c8102e", "lid shuts, key still in")):
        k = [np.radians(q[0]) for q in rows if (q[0] in stop) == hit]
        ax.plot([], [], color=c, lw=2.2, label=f"{t}: {len(k) / len(rows):.0%} of all directions")
        for x in k:
            ax.plot([x, x], [50, 50 + OUT], color=c, lw=2.2)
    ax.set_theta_offset(np.radians(-45 + 90)), ax.set_yticks([]), ax.set_xticks([]), ax.spines["polar"].set_visible(False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.01), frameon=False, fontsize=9)
    ax.set_title("A key of 130 mm forgotten in the chuck, lid shut, seen from the tailstock", fontsize=10)
    f.savefig(path, dpi=140, bbox_inches="tight")


if __name__ == "__main__":
    rows = room()
    for q in rows:
        print(*q)
    print("keeps the lid open at", blocked(rows))
    picture(rows, E.ROOT / "design" / "chuck_key.png")
