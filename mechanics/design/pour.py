"""Pour test of the chosen lathe in three positions. python3 -m design.pour  writes design/pour.png"""
from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LightSource, ListedColormap

from intuilathe import drain
from intuilathe.figures import BG, INK, MUTED
from intuilathe.params import ROOT
from intuilathe.scene import OUT, scene_cmds
from intuilathe.sclib import run_script

SKIP = ("turret", "spindle", "scanner", "motors")           # above the wet surfaces; they drip onto them
STEP = 2.0


def run(pose):
    from intuilathe.scorecard import load_concept
    c = load_concept("design")
    OUT.mkdir(exist_ok=True)
    obj = str(OUT / f"pour_{pose}.obj")
    run_script(scene_cmds(c.scene(pose), c.SLANT_DEG, SKIP), str(OUT / f"pour_{pose}.json"), outs=[obj])
    H, *_ = drain.height_map(*drain.read_obj(obj), STEP)
    return H, drain.pools(H)


def main():
    poses = {"cut": "turning", "bore": "boring", "scan": "scanning"}
    with ProcessPoolExecutor(3) as ex:
        res = list(ex.map(run, poses))
    fig, ax = plt.subplots(1, 3, figsize=(15, 5), facecolor=BG)
    for a, (p, n), (H, W) in zip(ax, poses.items(), res):
        Z = np.where(np.isfinite(H), H, np.nan)
        a.imshow(LightSource(300, 40).hillshade(np.nan_to_num(Z, nan=np.nanmin(Z)).T, vert_exag=0.7), origin="lower", cmap="gray", vmin=-0.3, vmax=1.2)
        wet = np.where(W > 1.0, 1.0, np.nan)
        a.imshow(wet.T, origin="lower", cmap=ListedColormap(["#2a78d6"]))
        vol = W[W > 1.0].sum() * STEP**2 * 1e-3
        a.set_title(f"{n}: {vol:.0f} ml stays, deepest {W.max():.0f} mm", loc="left", fontsize=12, color=INK)
        a.set_axis_off()
        print(p, round(vol, 1), "ml, deepest", round(float(W.max()), 1))
        for v, i, j in sorted(((W[i, j], i, j) for i, j in np.argwhere(W > 3)), reverse=True)[:1]:
            print("   deepest cell", i, j, round(float(v), 1))
    fig.text(0.01, 0.03, "Seen from above, operator at the bottom. Blue: water deeper than 1 mm that can not run off. Turret, spindle and scanner hidden.", fontsize=10, color=MUTED)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(ROOT / "design" / "pour.png", dpi=110, facecolor=BG)


if __name__ == "__main__":
    main()
