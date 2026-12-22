"""Pictures of the comparison: simulated flex of every bed, stiffness and cost by batch, render sheet.
  python3 -m methods.figures        writes docs/figures/methods_*.png"""
from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import Normalize
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from PIL import Image, ImageDraw, ImageFont

from intuilathe.figures import BG, FIG, GRID, INK, MUTED, RAMP
from intuilathe.params import ROOT
from intuilathe.scene import rot_to_world

from .methods import METHODS, Machine, bed

ORDER = ("sheet", "box", "concrete", "cast_alu", "tube", "pipes", "plate", "extrusion", "sheet_open")
LOAD = 100.0


def flex(mid):
    """Bed movement in um under a radial 100 N pair at the tool, whole-body motion removed."""
    m, tool, work, pt = Machine(mid).build_model()
    b = bed(mid)
    u = m.solve((m.point_vector(tool, pt, (1, 0, 0)) - m.point_vector(work, pt, (1, 0, 0))) * LOAD)
    ui = np.concatenate([u[m._index()[n]:m._index()[n] + 6] for n in b.names])
    s = (b.H @ (b.K @ ui)).reshape(-1, 6)[:, :3]
    s = s - (ui[-6:-3] + np.cross(ui[-3:], b.mesh.x - b.cg))
    return b.mesh.x, b.mesh.q, s * 1e3


def simulation():
    with ProcessPoolExecutor(3) as ex:
        data = dict(zip(ORDER, ex.map(flex, ORDER)))
    res = {i: json.loads((ROOT / "methods" / i / "result.json").read_text()) for i in ORDER}
    W = rot_to_world(45.0)
    norm = Normalize(0, 4.0)
    fig = plt.figure(figsize=(15, 13), facecolor=BG)
    for i, mid in enumerate(ORDER):
        x, q, s = data[mid]
        a = fig.add_subplot(3, 3, i + 1, projection="3d", proj_type="ortho", facecolor=BG)
        y = (x + s * 12.0) @ W.T                                    # um x 12 = 12000 times
        c = np.linalg.norm(s, axis=1)[q].mean(axis=1)
        a.add_collection3d(Poly3DCollection(y[q], facecolors=RAMP(norm(c)), edgecolors="none", antialiaseds=False))
        for k, f in enumerate((a.set_xlim, a.set_ylim, a.set_zlim)):
            mid_ = (y[:, k].min() + y[:, k].max()) / 2
            f(mid_ - 265, mid_ + 265)
        a.set_box_aspect((1, 1, 1), zoom=1.45)
        a.view_init(elev=26, azim=-62)
        a.set_axis_off()
        a.set_title(f"{METHODS[mid].name}\nbed adds {res[mid]['c_xx_owners']['bed'] * LOAD:.1f} µm at the tool",
                    fontsize=12, color=INK, y=1.03)
    fig.subplots_adjust(0, 0.07, 1, 0.95, 0, 0.08)
    cax = fig.add_axes([0.3, 0.05, 0.4, 0.012])
    cb = fig.colorbar(plt.cm.ScalarMappable(norm, RAMP), cax=cax, orientation="horizontal", extend="max")
    cb.outline.set_visible(False)
    cb.set_label("bed movement, µm, under 100 N radial cutting force (shape magnified 12,000 times). Shell simulation, nothing measured.", color=MUTED, fontsize=11)
    fig.savefig(FIG / "methods_simulation.png", dpi=110, facecolor=BG)


def chart():
    R = [json.loads((ROOT / "methods" / i / "result.json").read_text()) for i in ORDER]
    fig, ax = plt.subplots(1, 4, figsize=(15, 4.6), facecolor=BG, width_ratios=(1, 1, 1, 1))
    cols = [("Radial stiffness at the tool, N/µm", [r["metrics"]["k_xx"] for r in R], "{:.1f}"),
            ("Bed mass, kg", [r["bed_kg"] for r in R], "{:.0f}"),
            ("Bed cost at 100 pieces, EUR", [r["bed_cost"]["100"] for r in R], "{:.0f}"),
            ("Bed cost at 1000 pieces, EUR", [r["bed_cost"]["1000"] for r in R], "{:.0f}")]
    top = max(cols[2][1])
    for i, (a, (t, v, f)) in enumerate(zip(ax, cols)):
        a.barh(range(len(v)), v, height=0.55, color="#2a78d6")
        a.set_xlim(0, (top if i > 1 else max(v)) * 1.18)
        for j, x in enumerate(v):
            a.text(x + a.get_xlim()[1] * 0.015, j, f.format(x), va="center", fontsize=10, color=INK)
        a.set_yticks(range(len(v)), [METHODS[k].name for k in ORDER] if i == 0 else [""] * len(v), fontsize=11, color=INK)
        a.invert_yaxis()
        a.set_title(t, loc="left", fontsize=11, color=INK)
        a.set_xticks([])
        a.tick_params(length=0)
        a.set_facecolor(BG)
        for s in a.spines.values():
            s.set_visible(False)
    fig.text(0.01, 0.01, "Same headstock, slides, turret and scanner on every bed. Simulated stiffness; shop rates and most prices assumed.", fontsize=9, color=MUTED)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(FIG / "methods_chart.png", dpi=130, facecolor=BG)


def sheet_of(pic, out):
    """3 x 3 sheet of the renders with names."""
    w, h, cap = 750, 500, 44
    im = Image.new("RGB", (3 * w, 3 * (h + cap)), BG)
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(plt.matplotlib.get_data_path() + "/fonts/ttf/DejaVuSans.ttf", 24)
    for i, mid in enumerate(ORDER):
        p = Image.open(ROOT / "methods" / mid / pic).convert("RGB").resize((w, h), Image.LANCZOS)
        x, y = i % 3 * w, i // 3 * (h + cap)
        im.paste(p, (x, y + cap))
        d.text((x + 14, y + 8), METHODS[mid].name, fill=INK, font=f)
    im.save(FIG / out)


if __name__ == "__main__":
    chart()
    simulation()
    sheet_of("bed.png", "methods_beds.png")
    sheet_of("machine.png", "methods_machines.png")
