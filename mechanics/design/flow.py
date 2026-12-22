"""Where coolant and chips end up: chip drawer or pan. python3 -m design.flow  writes design/flow.png

Every cell of the plan view runs down over the CAD surfaces. Splash, throw from the chuck and chips that stick are not covered.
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
SKIP = ("turret", "spindle", "scanner", "motors")           # above the wet surfaces; they drip onto them
DROP = ("door", "window", "hood", "side_left", "side_right")
SAD = E.Q.BENCH / E.R2                                        # world height of the bench plane


def run(pose):
    OUT.mkdir(exist_ok=True)
    o = str(OUT / f"flow_{pose}.obj")
    run_script(scene_cmds(E.scene(pose, hide=DROP), 45.0, SKIP), str(OUT / f"flow_{pose}.json"), outs=[o])
    H, x0, y0 = drain.height_map(*drain.read_obj(o), STEP)
    z = x0 + (np.arange(H.shape[0]) + 0.5) * STEP
    h = y0 + (np.arange(H.shape[1]) + 0.5) * STEP
    Zz, Hh = np.meshgrid(z, h, indexing="ij")
    d = E.DRAWER
    s = np.zeros(H.shape, int)
    s[H < SAD - E.LIFT + 2] = 2
    s[(H < SAD + d["u"][0] + 4) & (Hh > d["h"][0]) & (Hh < d["h"][1]) & (Zz > d["z"][0]) & (Zz < d["z"][1])] = 1
    room = (Zz > E.Z[0]) & (Zz < E.BAY) & (Hh > E.H[0]) & (Hh < E.H[1])
    return pose, H, np.where(room, drain.drains_to(H, s), 0), (z[0], z[-1], h[0], h[-1])


def main():
    names = {"cut": "turning", "bore": "boring", "tailstock": "with the tailstock"}
    with ProcessPoolExecutor(3) as ex:
        res = list(ex.map(run, names))
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.6), facecolor=BG)
    for a, (p, H, L, ext) in zip(ax, res):
        Z = np.where(np.isfinite(H), H, np.nanmin(H[np.isfinite(H)]))
        a.imshow(LightSource(300, 40).hillshade(Z.T, vert_exag=0.7), origin="lower", cmap="gray", vmin=-0.3, vmax=1.2, extent=ext)
        a.imshow(np.where(L > 0, L, np.nan).T, origin="lower", cmap=ListedColormap(["#2a78d6", "#eb6834"]), vmin=1, vmax=2, alpha=0.45, extent=ext)
        near = np.zeros(L.shape, bool)                        # under the chuck and 160 mm of work, 50 mm to each side of the axis
        z = np.linspace(ext[0], ext[1], L.shape[0])
        h = np.linspace(ext[2], ext[3], L.shape[1])
        near[np.ix_((z > 0) & (z < 244), abs(h) < 50)] = True
        share, cut = (L == 1).sum() / (L > 0).sum(), (L[near] == 1).sum() / max(1, (L[near] > 0).sum())
        a.set_title(f"{names[p]}: {100 * cut:.0f} % from under the work", loc="left", fontsize=12, color=INK)
        a.set_axis_off()
        print(p, f"drawer gets {share:.1%} of the wet room and {cut:.1%} from under the work")
    fig.legend(handles=[Patch(color="#2a78d6", alpha=0.6, label="runs into the chip drawer"), Patch(color="#eb6834", alpha=0.6, label="runs into the pan beside or behind it")],
               loc="lower left", bbox_to_anchor=(0.01, 0.06), ncol=2, frameon=False, fontsize=11)
    fig.text(0.015, 0.02, "Seen from above, operator at the bottom. Percentages: share that lands in the drawer. Calculated; splash and thrown chips not covered.", fontsize=10, color=MUTED)
    fig.tight_layout(rect=(0, 0.13, 1, 1))
    fig.savefig(ROOT / "design" / "flow.png", dpi=110, facecolor=BG)


if __name__ == "__main__":
    main()
