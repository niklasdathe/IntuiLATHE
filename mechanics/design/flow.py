"""Where coolant and chips end up, and where water stays. python3 -m design.flow  writes design/flow.png

Lid open, machine seen from above: every cell runs down over the CAD surfaces until it reaches the chip drawer or a
hollow. The map sees only the top surface, so a third run without the apron shows the way of the water below it. Splash, throw from the chuck and chips that stick are not covered.
"""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LightSource, ListedColormap
from matplotlib.patches import Patch

from intuilathe import drain
from intuilathe.figures import BG, INK, MUTED
from intuilathe.params import ROOT
from intuilathe.scene import OUT, scene_cmds
from intuilathe.sclib import run_script

from . import enclosure as E

STEP = 2.0
SKIP = ("turret", "spindle", "scanner", "motors", "drive")  # above the wet surfaces; they drip onto them
DROP = ("lid", "window", "window_frame", "lid_bar", "lid_balls", "tub_bar", "tub_balls", "chain_arm", "hinge_rail", "drive_cover", "end_cover", "hand_wheel", "wheel_knob", "dial_ring",
        "dial_face", "stop_button", "name_plate")
BENCH = E.Q.BENCH / E.R2                                      # world height of the bench plane
CHAIN_H = E.CHAIN["h"][0]                                     # behind this line: cable chain, no run-off counted


def run(pose):
    OUT.mkdir(exist_ok=True)
    o = str(OUT / f"flow_{pose}.obj")
    parts = [(*q[:3], "headstock") if q[0] == "spindle_shaft" else q for q in E.scene(pose if pose != "under" else "cut", hide=DROP + (("apron", "apron_lip", "scan_foot", "z_guard") if pose == "under" else ()))]     # closes the bore of the cartridge
    run_script(scene_cmds(parts, 45.0, SKIP), str(OUT / f"flow_{pose}.json"), outs=[o], extra=("--chord", "0.2", "--flat-faces", "compact"))
    H, x0, y0 = drain.height_map(*drain.read_obj(o), STEP)
    z = x0 + (np.arange(H.shape[0]) + 0.5) * STEP
    h = y0 + (np.arange(H.shape[1]) + 0.5) * STEP
    Z, D = np.meshgrid(z, h, indexing="ij")
    room = (Z > E.Z[0]) & (Z < E.Z[1]) & (D > E.HF) & (D < CHAIN_H)
    s = np.zeros(H.shape, int)
    s[room & (D < E.TUB["h"][1]) & (H < BENCH + E.DRAWER_U[0] + 4)] = 1
    s[~room] = 2                                              # over a wall or out of the machine
    H = np.where(np.isfinite(H), H, np.nanmin(H[np.isfinite(H)]))
    W = drain.pools(np.where(s == 1, -np.inf, H))           # the drawer takes everything: open, not a basin that fills to its brim
    return pose, H, np.where(room, drain.drains_to(H, s), 0), np.where(room & (s == 0), W, 0), (z, h)


def main():
    names = {"cut": "turning", "scan": "scanning", "under": "turning, apron off"}
    with ProcessPoolExecutor(3) as ex:
        res = list(ex.map(run, names))
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.6), facecolor=BG)
    for a, (p, H, L, W, (z, h)) in zip(ax, res):
        ext = (z[0], z[-1], h[0], h[-1])
        a.imshow(LightSource(300, 40).hillshade(H.T, vert_exag=0.7), origin="lower", cmap="gray", vmin=-0.3, vmax=1.2, extent=ext)
        for M, c in ((L == 1, "#2a78d6"), (L == 2, "#eb6834"), (W > 1, "#7a2fb5")):
            a.imshow(np.where(M, 1.0, np.nan).T, origin="lower", cmap=ListedColormap([c]), alpha=0.8 if c == "#7a2fb5" else 0.4, extent=ext)
        near = np.zeros(L.shape, bool)                        # under the chuck and 160 mm of work, 50 mm to each side of the axis
        near[np.ix_((z > 0) & (z < 244), abs(h) < 50)] = True
        share, cut = (L == 1).sum() / (L > 0).sum(), (L[near] == 1).sum() / max(1, (L[near] > 0).sum())
        ml = W[W > 1].sum() * STEP**2 * 1e-3
        a.set_title(f"{names[p]}: {100 * share:.0f} % runs into the drawer, {ml:.0f} ml stays", loc="left", fontsize=12, color=INK)
        a.set_axis_off()
        print(p, f"drawer gets {share:.1%} of the wet room, {cut:.1%} from under the work; {ml:.1f} ml stays, deepest {W.max():.1f} mm")
        for i, j in sorted(np.argwhere(W > 2.5), key=lambda c: -W[tuple(c)])[:1]:
            print("   deepest at z %.0f, h %.0f, u %.0f" % (z[i], h[j], H[i, j] - BENCH))
        bad = np.argwhere(L == 2)
        if len(bad):
            print("   lost: z %.0f..%.0f, h %.0f..%.0f" % (z[bad[:, 0].min()], z[bad[:, 0].max()], h[bad[:, 1].min()], h[bad[:, 1].max()]))
    fig.legend(handles=[Patch(color=c, alpha=0.6, label=t) for c, t in (("#2a78d6", "runs into the chip drawer"), ("#eb6834", "runs elsewhere"), ("#7a2fb5", "water stays, deeper than 1 mm"))],
               loc="lower left", bbox_to_anchor=(0.01, 0.06), ncol=3, frameon=False, fontsize=11)
    fig.text(0.015, 0.02, "Seen from above, operator at the bottom, turret, spindle and scanner hidden. Calculated; splash and thrown chips not covered.", fontsize=10, color=MUTED)
    fig.tight_layout(rect=(0, 0.13, 1, 1))
    fig.savefig(ROOT / "design" / "flow.png", dpi=110, facecolor=BG)


if __name__ == "__main__":
    main()
