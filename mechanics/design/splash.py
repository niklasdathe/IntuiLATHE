"""Splash, thrown chips and the coolant jets with the lid closed: python3 -m design.splash  writes design/splash.png, splash.json

Drops leave the rim of the chuck and the work at their full speed along the tangent, chips leave the edge at the cutting speed. Each flies through the
cubes of design/flow.py until it hits something; from there the water runs on as in design/flow.py. Mist, drops that burst on a wall and films
that creep along the underside of the lid are not in it: here water that hits the lid drips straight down, which is worse for what lies below.
"""
from __future__ import annotations

import json
import math
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from intuilathe import wet
from intuilathe.params import ROOT, load

from . import coolant as K
from . import enclosure as E
from . import flow

C, M = E.concept, E.M
G, AIR, NU_AIR, WATER, SIGMA = 9.81, 1.20, 1.52e-5, 998.0, 0.0725      # 20 deg C
WE = 12.0                                     # drops above this Weber number burst in the air stream (textbook value)
RPM = load("components")["spindle_drive"]["spindle_rpm"]
STEEL = 7850.0
N = 6000
V_CUT = 350 / 60                              # m/s: aluminium at 350 m/min, the fastest cut planned (assumed); a chip is never faster than the work
CHIP = 1.0                                    # mm, ball with the same volume as a short chip (assumed)


def drag(re):
    """Drag factor of a ball, Schiller and Naumann, 0.44 above Re 1000."""
    re = np.maximum(re, 1e-9)
    return np.where(re < 1000, 24 / re * (1 + 0.15 * re ** 0.687), 0.44)


def largest_drop(v):
    """mm: a larger drop bursts at v m/s."""
    return WE * SIGMA / (AIR * v ** 2) * 1e3


def fly(p, v, d_mm, rho, solid, lo, step=1.0, most=2.0):
    """p in mm (along the spindle, h, u), v in m/s. Last free cube of each path, True where it hit something, and the paths (every 8th step)."""
    p, v, d = p.astype(float).copy(), v.astype(float).copy(), d_mm * 1e-3
    n, live, cube = np.array(solid.shape), np.ones(len(p), bool), np.zeros(p.shape, int)
    hit, trace, t = np.zeros(len(p), bool), [p.copy()], np.zeros(len(p))
    cube[:] = np.floor((p - lo) / wet.STEP)
    k = 0
    while live.any() and k < 6000:
        s = np.linalg.norm(v, axis=1)
        dt = step * 1e-3 / np.maximum(s, 0.2)
        a = -0.75 * AIR / rho / d * (drag(s * d / NU_AIR) * s)[:, None] * v
        a[:, 2] -= G * (1 - AIR / rho)
        v[live] += (a * dt[:, None])[live]
        p[live] += (v * dt[:, None])[live] * 1e3
        t += dt
        q = np.floor((p - lo) / wet.STEP).astype(int)
        away = ((q < 0) | (q >= n)).any(1)
        q = np.clip(q, 0, n - 1)
        now = live & ~away & solid[q[:, 0], q[:, 1], q[:, 2]]
        hit |= now
        live &= ~away & ~now & (t < most)
        cube[live] = q[live]
        k += 1
        if k % 8 == 0:
            trace.append(np.where(live[:, None], p, np.nan))
    return cube, hit, np.array(trace)


def frame(v):
    """Machine X, Y, Z -> along the spindle, to the rear, up."""
    v = np.asarray(v, float)
    return np.stack([v[..., 2], (v[..., 0] - v[..., 1]) / E.R2, (v[..., 0] + v[..., 1]) / E.R2], -1)


def spray(r, z, rng, spread=10.0):
    """Drops off a rim of radius r between two z, along the tangent, up to `spread` degrees outwards and sideways. The work comes up at the edge."""
    a, out, side = rng.uniform(0, 2 * math.pi, N), np.radians(rng.uniform(1, spread, N)), np.radians(rng.normal(0, spread / 2, N))
    e, t = np.stack([np.cos(a), np.sin(a), 0 * a], 1), np.stack([-np.sin(a), np.cos(a), 0 * a], 1)
    p = e * (r + 3.0) + np.stack([0 * a, 0 * a, rng.uniform(*z, N)], 1)
    w = 2 * math.pi * RPM / 60 * r * 1e-3
    v = (t * np.cos(out)[:, None] + e * np.sin(out)[:, None]) * np.cos(side)[:, None] + np.array([0, 0, 1.0]) * np.sin(side)[:, None]
    return p, v * w, w


def chips(tip, rng):
    """Off the edge into the half space in front of the cutting face, which looks down in the slanted frame (-Y)."""
    v = rng.normal(0, 1, (N, 3))
    v[:, 1] = -np.abs(v[:, 1])
    v /= np.linalg.norm(v, axis=1)[:, None]
    return np.tile(np.array(tip, float) + [0, -6, -4], (N, 1)), v * rng.uniform(0.2, 1, N)[:, None] * V_CUT


def sources(pose, z0, xt):
    rng = np.random.default_rng(1)
    c = load("components")["chuck"]
    face = c["l"] + c["jaws"]                                 # front of the jaws
    rim = spray(c["d"] / 2 + 6, (4, face - 2), rng)
    out = {"chuck": (rim[0], rim[1], min(2.0, largest_drop(rim[2])), WATER)}
    r = max(xt, 5.0)
    s = spray(r, (z0 - 12, z0 - 2), rng)
    out["work"] = (s[0], s[1], min(2.0, largest_drop(s[2])), WATER)
    out["chips"] = (*chips((xt, 0, z0), rng), CHIP, STEEL)
    return out


def jet(name, r, xa, z0, v, step=0.5):
    """Middle of one stream from its nozzle: where it goes and which body it meets first."""
    n = K.P["nozzles"][name]
    a, b = (np.array(n[k]) + [xa, 0, z0] for k in ("at", "to"))
    d = frame((b - a) / np.linalg.norm(b - a))
    p = frame(a) + [0, 0, -flow.BENCH] + d * 5.0
    cube, hit, tr = fly(p[None], d[None] * v, K.P["nozzles"]["bore"], WATER, r.solid, r.lo - [0, 0, flow.BENCH])
    i, j, k = cube[0]
    on = r.names_at(i, j, k, 1)[0]
    return {"meets": on if on.startswith(("work", "tool")) else "nothing at the edge", "after_mm": round(float(np.linalg.norm([r.x[i] - p[0], r.h[j] - p[1], r.u[k] - p[2]])) + 5)}, tr[:, 0]


def run(pose):
    z0 = M.plane(pose)
    parts = [*E.scene(pose, hide=flow.ABOVE), flow.plugs()]
    xa = next(p[2] for p in parts if p[0] == "turret_body")[0][3]
    xt = xa - M.PARTS["turret"]["tip_r"]
    r = flow.room(pose, lid=True, parts=parts)
    lo = r.lo - [0, 0, flow.BENCH]
    up = np.array([0, 0, -flow.BENCH])
    out, traces = {}, {}
    for name, (p, v, d, rho) in sources(pose, z0, xt).items():
        cube, hit, tr = fly(frame(p) + up, frame(v), d, rho, r.solid, lo)
        i, j, k = cube.T
        free = ~r.solid[i, j, k]
        q = {"speed_m_s": round(float(np.linalg.norm(v, axis=1).max()), 1), "size_mm": round(d, 2), "straight_into_drawer": round(float(r.good[i, j, k].mean()), 3),
             "out_of_machine": round(float((~hit).mean()), 4), "hits": {n: round(float(g[i, j, k].mean()), 4) for n, g in r.near.items() if g[i, j, k].any()}}
        if rho == WATER:
            src = np.zeros(r.solid.shape, np.float32)
            np.add.at(src, (i[free], j[free], k[free]), 1.0)
            f = flow.follow(r, src)[0]
            q["then"] = {n: f[n] for n in ("to_drawer_or_tank", "out_of_machine", "touches")}
        out[name], traces[name] = q, tr[:, ::40]
    v = K.working_point()["jet_m_s"]
    js = {n: jet(n, r, xa, z0, v) for n in ("outside", "inside")}
    out["jets"] = {n: q[0] for n, q in js.items()}
    traces["jets"] = np.stack([np.pad(q[1], ((0, 200 - len(q[1])), (0, 0)), constant_values=np.nan) for q in js.values()], 1)
    iz = int((z0 - 20 - r.x[0]) / wet.STEP)
    return pose, out, traces, r.solid[iz - 3:iz + 3].any(0), (r.x, r.h, r.u)


POSES = {"cut": "turning", "bore": "boring", "tailstock": "with tailstock"}


def main():
    import matplotlib.pyplot as plt

    from intuilathe.figures import BG, INK, MUTED
    with ProcessPoolExecutor(3) as ex:
        res = list(ex.map(run, POSES))
    (ROOT / "design" / "splash.json").write_text(json.dumps({q[0]: q[1] for q in res}, indent=1) + "\n")
    pose, out, tr, cut, (x, h, u) = res[0]
    fig, ax = plt.subplots(1, 3, figsize=(15, 6.2), facecolor=BG)
    look = {"chuck": ("Drops off the chuck", "#2a78d6"), "work": ("Drops off the work", "#2a78d6"), "chips": ("Chips off the edge", "#c4562a")}
    for a, (name, (title, color)) in zip(ax, look.items()):
        a.imshow(np.where(cut, 0.35, np.nan).T, origin="lower", cmap="gray", vmin=0, vmax=1, extent=(h[0], h[-1], u[0], u[-1]))
        for q in range(tr[name].shape[1]):
            a.plot(tr[name][:, q, 1], tr[name][:, q, 2], color=color, lw=0.5, alpha=0.5)
        for q in range(2):
            a.plot(tr["jets"][:, q, 1], tr["jets"][:, q, 2], color="#12a5a0", lw=2.2)
        o = out[name]
        a.set_title(f"{title}, {o['speed_m_s']:g} m/s", loc="left", fontsize=12, color=INK)
        a.set(xlim=(-190, 345), ylim=(-8, 505), aspect="equal")
        a.set_axis_off()
    fig.text(0.015, 0.02, "Seen along the spindle, lid closed, cut 20 mm in front of the tools; the paths are from the whole length. Green: the two coolant jets. Calculated, mist not included.", fontsize=10, color=MUTED)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(ROOT / "design" / "splash.png", dpi=110, facecolor=BG)
    print(json.dumps({q[0]: q[1] for q in res}, indent=1))


if __name__ == "__main__":
    main()
