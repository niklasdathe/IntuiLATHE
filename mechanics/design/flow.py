"""Where coolant runs, what it touches and where it stays. python3 -m design.flow  writes design/flow.png, flow.json

The whole machine as cubes of 2 mm (intuilathe/wet.py), with everything in place, so covers with room below them are seen as what they are.
Even rain on every surface with the lid open is the hardest case; design/splash.py lets the water start where chuck, nozzle and chips throw it.
"""
from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import dataclass

import numpy as np

from intuilathe import wet
from intuilathe.params import ROOT
from intuilathe.scene import rot_to_world

from . import enclosure as E

BENCH = E.Q.BENCH / E.R2                                      # world height of the bench plane
LID = ("lid", "window", "window_frame", "lid_bar", "lid_posts", "lid_balls", "lid_key", "name_plate", "seal_tub", "hinge_lid", "gas_springs", "gas_ears", "gas_ear_pins", "cover_screws_lid")
ABOVE = ("scan_beam", "display_case", "display_glass", "display_bezel", "display_cable0", "display_cable1", "display_cable2", "post_bracket", "hand_wheel", "wheel_knob", "axis_switch", "dial_ring", "dial_face", "stop_button")
# must stay dry: guides, screws with their bearings, plugs and belts of the motors, the cavity with the sand, the bays and the dry room at the left end
DRY = {"Z rails": ("zrail",), "Z screw": ("z_screw", "z_float", "z_fixed", "z_nut"), "X rails": ("xrail",), "X screw": ("x_screw", "x_float", "x_fixed", "x_nut"),
       "belt of the X motor": ("x_belt", "x_screw_pulley", "x_motor_pulley"), "coupling of the Z motor": ("z_coupling",), "cable chains": ("chain_left", "chain_right"),
       "spindle belts and encoder": ("spindle_belt", "encoder_belt", "spindle_motor", "encoder")}
LEAST = 1.0                                   # ml, smaller pools are not listed


@dataclass
class Room:
    solid: np.ndarray
    floor: np.ndarray
    lo: np.ndarray
    x: np.ndarray                             # along the spindle, to the rear, height over the bench
    h: np.ndarray
    u: np.ndarray
    good: np.ndarray                          # chip drawer and tank below it
    out: np.ndarray                           # left the machine
    near: dict                                # name of DRY -> air cubes that touch it
    tri: np.ndarray
    own: np.ndarray
    names: list

    def names_at(self, i, j, k, n=6):
        """Bodies closest to a cube."""
        p = np.array([self.x[i], self.h[j], self.u[k] + BENCH])
        d = ((self.tri.mean(1) - p) ** 2).sum(1)
        return sorted({self.names[a] for a in self.own[np.argsort(d)[:n]]})


def plugs():
    """Screws that the model does not draw: without them the threads in the bed would be drains."""
    from . import concept as C
    from . import holes
    P = E.M.Part("bed_screws", kind="bought", color="#23272a")
    for q in holes.bed(C):
        P.cyl([q.x, E.M.Y_FACE - 18, q.z], [0, 1, 0], holes.PASS[q.thread] + 0.4, 18.1)
    for i, x in enumerate(E.M.ZR_X):                            # caps in the rails, supplied with them (HIWIN)
        for q in holes.bed(C):
            if q.why == "Z rail" and q.x == x:
                P.cyl([x, E.M.Y_FACE, q.z], [0, 1, 0], 9.5, 17.4)
    return ("bed_screws", P, None, "rails")


def room(pose, lid=False, parts=None):
    """The machine in one position as a grid. The lid is taken away or closed."""
    from turret.meshfit import triangles
    parts = parts or [*E.scene(pose, hide=ABOVE + (() if lid else LID)), plugs()]
    with ThreadPoolExecutor(4) as ex:
        tri = list(ex.map(lambda q: triangles(q[1], 0.1), parts))
    R, V, own = rot_to_world(45.0), [], []
    for i, ((_, _, A, _), (v, f)) in enumerate(zip(parts, tri)):
        if A is not None:
            v = v @ np.asarray(A)[:, :3].T + np.asarray(A)[:, 3]
        V.append((v @ R.T)[f]), own.append(np.full(len(f), i))
    V, own, names = np.concatenate(V), np.concatenate(own), [q[0] for q in parts]
    lo = np.array([E.Z[0] - 40, E.HF - 40, V[:, :, 2].min() - 6])
    hi = np.array([E.Z[1] + 14, E.HB + 20, V[:, :, 2].max() + 8])
    n = np.ceil((hi - lo) / wet.STEP).astype(int)
    cubes = lambda T: wet.fill(T.reshape(-1, 3), np.arange(3 * len(T)).reshape(-1, 3), lo, n)
    S, floor = cubes(V)
    x, h, u = (lo[i] + (np.arange(n[i]) + 0.5) * wet.STEP - (BENCH if i == 2 else 0) for i in range(3))
    good, t = np.zeros(S.shape, bool), E.TUB
    good[np.ix_((x > t["z"][0]) & (x < t["z"][1]), (h > E.DRAWER_H[0]) & (h < t["h"][1]), (u > t["u"][0]) & (u < E.DRAWER_U[0] + 8))] = True
    out = np.zeros(S.shape, bool)
    out[:, :, 0] = out[0] = out[-1] = out[:, 0] = out[:, -1] = True
    near = {}
    for name, keys in DRY.items():
        sel = np.isin(own, [i for i, q in enumerate(names) if q.startswith(keys) and not q.endswith("_cover")])
        b, _ = cubes(V[sel])
        g = b.copy()
        for ax in range(3):
            g |= np.roll(b, 1, ax) | np.roll(b, -1, ax)
        near[name] = g & ~S
    return Room(S, floor, lo, x, h, u, good & ~S, out & ~S, near, V, own, names)


def follow(r, source):
    """Lets the water of `source` run: dict of shares and pools, and the grid of what passes each cube."""
    w = wet.ways(r.solid, r.good | r.out, r.floor)
    p, gone, basins, left = wet.rain(w, source, r.good | r.out)
    total = float(source.sum())
    ml = np.bincount(w.basin.ravel()) * wet.STEP ** 3 * 1e-3
    pools = []
    first = {}
    for i, j, k in np.argwhere(np.isin(w.basin, basins)):
        b = w.basin[i, j, k]
        if b not in first or k < first[b][2]:
            first[b] = (i, j, k)
    for b in sorted(basins, key=lambda b: -ml[b]):
        if ml[b] >= LEAST:
            i, j, k = first[b]
            pools.append({"ml": round(float(ml[b]), 1), "z": round(float(r.x[i])), "h": round(float(r.h[j])), "u": round(float(r.u[k])), "beside": r.names_at(i, j, k)})
    res = {"to_drawer_or_tank": round(float((gone * r.good).sum()) / total, 4), "out_of_machine": round(float((gone * r.out).sum()) / total, 4), "stays_ml": round(float(ml[basins].sum()), 1),
           "pools": pools, "touches": {n: round(float((p * g).max()) / total, 5) for n, g in r.near.items() if (p * g).max() > 1e-6 * total}}
    return res, p, np.isin(w.basin, basins), gone


def rain_from_above(r):
    src = wet.upper(r.solid)
    e = E.BULB / 2                                                # what falls on the rubber on top of the side walls is not in the machine
    src &= ((r.x > E.Z[0] + e) & (r.x < E.Z[1] - e))[:, None, None] & ((r.h > E.HF + 1) & (r.h < E.HB - E.R - 14))[None, :, None]
    return src.astype(np.float32)


POSES = {"cut": "turning", "scan": "scanning", "bore": "boring", "tailstock": "with tailstock"}


def run(pose):
    r = room(pose)
    res, p, pool, gone = follow(r, rain_from_above(r))
    return pose, res, p.max(axis=2), pool.sum(axis=2) * wet.STEP, (gone * r.out).sum(axis=2), wet.upper(r.solid).argmax(axis=2), (r.x, r.h)


def main():
    import matplotlib.pyplot as plt
    from matplotlib.colors import LightSource, LogNorm

    from intuilathe.figures import BG, INK, MUTED
    with ProcessPoolExecutor(2) as ex:
        res = list(ex.map(run, POSES))
    (ROOT / "design" / "flow.json").write_text(json.dumps({q[0]: q[1] for q in res}, indent=1) + "\n")
    fig, ax = plt.subplots(2, 2, figsize=(13, 9.6), facecolor=BG)
    for a, (pose, q, p, d, lost, top, (x, h)) in zip(ax.flat, res):
        ext = (x[0], x[-1], h[0], h[-1])
        a.imshow(LightSource(300, 40).hillshade(top.T * wet.STEP * 1.0, vert_exag=0.5), origin="lower", cmap="gray", vmin=-0.6, vmax=1.15, extent=ext)
        a.imshow(np.where(p > 15, p, np.nan).T, origin="lower", cmap="Blues", norm=LogNorm(3, 3000), extent=ext)
        a.imshow(np.where(d > 0, 1.0, np.nan).T, origin="lower", cmap="Purples", vmin=0, vmax=1.2, extent=ext)
        a.set(xlim=(E.Z[0] - 6, E.Z[1] + 6), ylim=(E.HF - 6, E.HB))
        a.set_axis_off()
        a.set_title(f"{POSES[pose].capitalize()}: {100 * q['to_drawer_or_tank']:.1f} % reaches drawer or tank, {q['stays_ml']:.0f} ml stays", loc="left", fontsize=12, color=INK)
        print(pose, json.dumps(q, indent=1))
    fig.text(0.015, 0.012, "Seen from above, operator at the bottom, lid open, even rain on everything. Dark blue: streams. Purple: water stays. Calculated on 2 mm cubes.", fontsize=10, color=MUTED)
    fig.tight_layout(rect=(0, 0.035, 1, 1))
    fig.savefig(ROOT / "design" / "flow.png", dpi=110, facecolor=BG)


if __name__ == "__main__":
    main()
