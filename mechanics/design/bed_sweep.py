"""Which sheet of the bed is worth its weight: one change at a time on the finished design. python3 -m design.bed_sweep   writes bed_sweep.json and bed_sweep.png

Every line is the whole machine with its tool, calculated with the shell model of design/concept.py. Nothing is measured.
"""
from __future__ import annotations

import json
import os
import sys

from intuilathe.params import ROOT


def _bars(C, t):
    C.BARS_X = (C.BARS_X[0], t)


def _no_openings(C):
    C.plate_holes, C.SAND_Z, C.MOTOR_BOX, C.CONDUIT = lambda z: (), (), {}, (305.0, 200.0, 0.1)


def _no_head_bar(C):
    all_ = C.bars
    C.bars = lambda: [b for b in all_() if b[3] != "head bar"]


def _thin(C):
    C.S.te, C.S.tb = 2.0, 1.5


CASES = {
    "as designed": lambda C: None,
    "no bar below the headstock": _no_head_bar,
    "no tabs on the bars": lambda C: setattr(C, "TABS", False),
    "sheet 4 mm": lambda C: setattr(C.S, "t", 4.0),
    "sheet 6 mm": lambda C: setattr(C.S, "t", 6.0),
    "cross plates 2 mm": lambda C: setattr(C.S, "te", 2.0),
    "cross plates 4 mm": lambda C: setattr(C.S, "te", 4.0),
    "side walls 3 mm": lambda C: setattr(C, "T_WALL", 3.0),
    "floor 1.5 mm": lambda C: setattr(C.S, "tb", 1.5),
    "motor box and bays 2 mm": lambda C: setattr(C, "BOX_T", 2.0),
    "cross plates 2, floor 1.5 mm": _thin,
    "bars below the rails 16 mm": lambda C: _bars(C, 16.0),
    "without the cross plate at z 530": lambda C: setattr(C.S, "ribs", C.S.ribs[:-1]),
    "openings closed (not possible)": _no_openings,
}


def run(name):
    from intuilathe.loop import flexibility, stable_depth

    from . import concept as C
    CASES[name](C)
    m, tool, work, pt = C.build_model()
    F, _ = flexibility(m, tool, work, pt)
    return {"k": [round(float(1 / F[i, i]), 2) for i in range(3)], "chatter_free_mm": round(min(stable_depth(m, tool, work, pt).values()), 2),
            "kg": round(C.mass_structure_kg(), 1)}


def main():
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(4, max_tasks_per_child=1) as ex:            # a fresh process each: the changes are made in the module
        r = dict(zip(CASES, ex.map(run, CASES)))
    for n, q in r.items():
        print(f"{n:36s} {q['k']} N/um  {q['chatter_free_mm']} mm  {q['kg']} kg")
    (ROOT / "design" / "bed_sweep.json").write_text(json.dumps(r, indent=1) + "\n")
    figure(r)


def figure(r):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from matplotlib.colors import to_rgb
    from mpl_toolkits.mplot3d.art3d import Poly3DCollection

    from intuilathe.figures import BG, INK, MUTED

    from . import concept as C
    m, _, _ = C.glued_mesh()
    names = np.array([p.name for p in C.panels_with_boxes()[0]] + ["head"] * len(C.head_with_hole()[0]) + [b[3] for b in C.bars()])[m.panel]
    colour = {"plate": "#2a78d6", "tailstock plate": "#8db8ea", "wall": "#c9c8c0", "motor box": "#e4cf9a", "bay": "#e4cf9a", "floor": "#dedcd4", "back": "#dedcd4",
              "head bar": "#d1495b", "rail bar": "#4d555c", "screw pad": "#4d555c", "tailstock bar": "#4d555c"}
    show = np.isin(names, [n for n in colour if n not in ("floor", "back", "bay")]) & ~((names == "wall") & (m.x[m.q][:, :, 2].mean(axis=1) > 0))
    fig = plt.figure(figsize=(14, 6.4), facecolor=BG)
    a = fig.add_axes([0, 0.06, 0.46, 0.84], projection="3d", proj_type="ortho", facecolor=BG)
    turn = np.array([[1, 1, 0], [0, 0, 1], [-1, 1, 0]]) / np.array([[2**0.5], [1], [2**0.5]])        # to the rear, along the spindle, up
    x = m.x @ np.array([turn[1], turn[2] * 0 + [2**-0.5, -(2**-0.5), 0], [2**-0.5, 2**-0.5, 0]]).T
    q = x[m.q[show]]
    n = np.cross(q[:, 2] - q[:, 0], q[:, 3] - q[:, 1])
    light = 0.72 + 0.28 * abs(n @ np.array([0.5, 0.4, 0.77])) / np.linalg.norm(n, axis=1)
    a.add_collection3d(Poly3DCollection(q, facecolors=[np.array(to_rgb(colour[k])) * v for k, v in zip(names[show], light)], edgecolors="none", antialiaseds=False))
    for k, f in enumerate((a.set_xlim, a.set_ylim, a.set_zlim)):
        c = (q[:, :, k].min() + q[:, :, k].max()) / 2
        f(c - 390, c + 390)
    a.set_box_aspect((1, 1, 1), zoom=1.45)
    a.view_init(elev=24, azim=-58)
    a.set_axis_off()
    fig.text(0.02, 0.94, "Bed without its face, back and floor", color=INK, fontsize=13)
    fig.text(0.02, 0.035, "red: new bar below the headstock    blue: cross plates with their openings    dark: thread bars", color=MUTED, fontsize=10.5)
    a = fig.add_axes([0.70, 0.12, 0.27, 0.76], facecolor=BG)
    base = r["as designed"]
    rows = [(k, 100 * (v["k"][2] / base["k"][2] - 1), v["kg"] - base["kg"]) for k, v in r.items() if k != "as designed"]
    rows.sort(key=lambda t: t[1])
    a.barh(range(len(rows)), [v for _, v, _ in rows], height=0.6, color=["#d1495b" if v < 0 else "#2a78d6" for _, v, _ in rows])
    for i, (_, v, kg) in enumerate(rows):
        a.text(max(v, 0) + 0.25, i, f"{v:+.1f} %   {kg:+.1f} kg", va="center", color=INK, fontsize=10.5)
    a.set_yticks(range(len(rows)), [k for k, _, _ in rows], fontsize=11, color=INK)
    a.set_xlim(min(v for _, v, _ in rows) - 0.5, max(v for _, v, _ in rows) + 6)
    a.axvline(0, color=INK, lw=0.8)
    a.invert_yaxis()
    a.set_xticks([])
    a.tick_params(length=0)
    for s in a.spines.values():
        s.set_visible(False)
    a.set_title(f"Change of the stiffness along Z and of the weight.\nAs designed: {base['k'][2]:.1f} N/µm, structure {base['kg']:.0f} kg", loc="left", fontsize=12.5, color=INK)
    fig.text(0.56, 0.035, "Calculated, one change at a time, whole machine with its tool. Nothing measured.", color=MUTED, fontsize=10.5)
    fig.savefig(ROOT / "design" / "bed_sweep.png", dpi=110, facecolor=BG)


if __name__ == "__main__":
    sys.exit(main())
