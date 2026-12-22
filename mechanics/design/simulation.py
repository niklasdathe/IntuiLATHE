"""Flex of the chosen lathe under a radial cutting force. python3 -m design.simulation  writes design/simulation.png"""
from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import Normalize
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

from intuilathe.figures import BG, CAT_COL, INK, MUTED, RAMP
from intuilathe.params import ROOT, load
from intuilathe.scene import rot_to_world
from intuilathe.scorecard import load_concept, score

LOAD, MAG = 100.0, 12.0


def main():
    c = load_concept("design")
    r = score(c, "design")
    s, body = c._MC.shell_motion(LOAD)
    b = c._MC.bed
    u = (s[:, :3] - body[:3] - np.cross(body[3:], b.mesh.x - b.cg)) * 1e3
    fig = plt.figure(figsize=(14, 6), facecolor=BG)
    a = fig.add_axes([0, 0.16, 0.5, 0.8], projection="3d", proj_type="ortho", facecolor=BG)
    y, q, n = (b.mesh.x + u * MAG) @ rot_to_world(c.SLANT_DEG).T, b.mesh.q, np.linalg.norm(u, axis=1)
    norm = Normalize(0, float(n.max()))
    a.add_collection3d(Poly3DCollection(y[q], facecolors=RAMP(norm(n[q].mean(axis=1))), edgecolors="none", antialiaseds=False))
    for k, f in enumerate((a.set_xlim, a.set_ylim, a.set_zlim)):
        m = (y[:, k].min() + y[:, k].max()) / 2
        f(m - 290, m + 290)
    a.set_box_aspect((1, 1, 1), zoom=1.35)
    a.view_init(elev=26, azim=-62)
    a.set_axis_off()
    cb = fig.colorbar(plt.cm.ScalarMappable(norm, RAMP), cax=fig.add_axes([0.12, 0.17, 0.26, 0.018]), orientation="horizontal")
    cb.outline.set_visible(False)
    cb.set_label(f"movement of bed and headstock, µm, at {LOAD:.0f} N (shape x {MAG * 1000:.0f})", color=MUTED)
    sh, o = c._MC.shares(), r["c_xx_owners"]
    g = lambda *k: sum(v for n_, v in o.items() if any(w in n_ for w in k)) * LOAD
    rows = [("chuck and work", g("chuck", "work")), ("spindle and bearings", g("spindle")), ("X screw", g("x screw")),
            ("bed", sh["bed"] * LOAD), ("headstock and its resin", sh["head"] * LOAD + g("epoxy")), ("guides and rail seats", g("blocks", "seats")),
            ("saddle", g("saddle")), ("turret and tool", g("turret", "tool"))]
    rows.sort(key=lambda t: -t[1])
    a = fig.add_axes([0.66, 0.16, 0.3, 0.66], facecolor=BG)
    own = ("bed", "headstock and its resin", "saddle")
    a.barh(range(len(rows)), [v for _, v in rows], height=0.55, color=[CAT_COL[0] if n_ in own else "#b9b8b1" for n_, _ in rows])
    for i, (_, v) in enumerate(rows):
        a.text(v + 0.05, i, f"{v:.1f}", va="center", color=INK, fontsize=11)
    a.set_yticks(range(len(rows)), [n_ for n_, _ in rows], fontsize=11, color=INK)
    a.invert_yaxis()
    a.set_xticks([])
    a.tick_params(length=0)
    for sp in a.spines.values():
        sp.set_visible(False)
    need = next(q["min"] for q in load("requirements")["requirements"] if q["check"] == "k_xx")
    a.set_title(f"Tool moves {LOAD / r['metrics']['k_xx']:.1f} µm from the work at {LOAD:.0f} N (goal {LOAD / need:.1f})\nblue: parts we make", loc="left", fontsize=12, color=INK)
    fig.text(0.02, 0.02, "Calculated. Chuck, bearing seat, resin and joint stiffness are assumed; nothing measured.", color=MUTED, fontsize=10)
    fig.savefig(ROOT / "design" / "simulation.png", dpi=110, facecolor=BG)


if __name__ == "__main__":
    main()
