"""The bed with a real glue: stiffness at the tool, cold, warm and hot, and the shear in the seams. python3 -m design.glue   writes glue.json and glue.png

Data of the glue: params/glue.yaml (maker's sheet). The bed is the shell model of design/concept.py with springs for the seams. Calculated, nothing measured.
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np

from intuilathe.params import ROOT, load

FORCE = 1000.0                          # N at the tool, larger than any cut of the four benchmark jobs


def params():
    return load("glue")


def modulus(t, table=None):
    """Shear modulus at t degrees C, N/mm2, straight between the points of the sheet."""
    q = table or params()["shear_modulus"]
    return float(np.interp(t, sorted(q), [q[k] for k in sorted(q)]))


def shear(K, x, u, stiff):
    """Largest stress in the seams between sheets, N/mm2, shear and pull together. K: springs between nodes (6 per node) at the places x, u: movement of all nodes, mm,
    stiff: G / thickness of the seam, N/mm3. The bars are glued with their whole width and left out."""
    c = K.tocoo()
    i, j = c.row // 6, c.col // 6
    ok = (i < j) & (c.row % 6 == c.col % 6) & (c.row % 6 < 3) & (c.data < -1)
    p = np.unique(np.c_[i[ok], j[ok]], axis=0)
    p = p[np.linalg.norm(x[p[:, 0]] - x[p[:, 1]], axis=1) < .01]             # the two sides of a seam lie at the same place
    d = u.reshape(-1, 6)[:, :3]
    return float(np.linalg.norm(d[p[:, 0]] - d[p[:, 1]], axis=1).max()) * stiff


def run(g):
    from intuilathe import shell
    from intuilathe.loop import flexibility

    from . import concept as C
    if g:
        C.GLUE_G = g
    mesh, joints, own = C.glued_mesh()
    q = C.Glued()
    q.bed = shell.condense(mesh, C.M.patches(), C.Q.feet(), joints=joints, own=own, modes=C.OWN_SHAPES)      # as concept.glued_bed; the mesher numbers nodes anew on each call
    m, tool, work, pt = q.build_model()
    F, _ = flexibility(m, tool, work, pt)
    ix, b, worst = m._index(), q.bed, {}
    for name, d in (("X", (1, 0, 0)), ("Y", (0, 1, 0)), ("Z", (0, 0, 1))):
        u = m.solve(m.point_vector(tool, pt, d) - m.point_vector(work, pt, d))
        full = b.H @ (b.K @ np.concatenate([u[ix[n]:ix[n] + 6] for n in b.names]))
        worst[name] = round(shear(joints, mesh.x, np.asarray(full) * FORCE, C.GLUE_G / C.GLUE_T), 2)
    return {"G": C.GLUE_G, "k": [round(float(1 / F[i, i]), 2) for i in range(3)], f"shear_at_{FORCE:.0f}_N": worst}


def main():
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    from concurrent.futures import ProcessPoolExecutor
    cases = {"in the design": None, "23 °C": modulus(23), "50 °C": modulus(50), "65 °C": modulus(65), "75 °C": modulus(75)}
    with ProcessPoolExecutor(3, max_tasks_per_child=1) as ex:
        r = dict(zip(cases, ex.map(run, cases.values())))
    (ROOT / "design" / "glue.json").write_text(json.dumps(r, indent=1, ensure_ascii=False) + "\n")
    figure(r)
    print(json.dumps(r, ensure_ascii=False, indent=1))


def figure(r):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from intuilathe.figures import BG, INK, MUTED
    q = [(int(n.split()[0]), v["k"][0]) for n, v in r.items() if "°C" in n]
    fig, a = plt.subplots(figsize=(8.6, 4.4), dpi=140, facecolor=BG)
    a.set_facecolor(BG)
    a.axvspan(33, 35, color="#8a9199", alpha=.35, lw=0)
    a.text(34, .35, "air in the\nbays today", ha="center", color=MUTED, fontsize=9.5)
    a.plot(*zip(*q), "o-", color="#2a78d6", lw=2, ms=8)
    for t, k in q:
        a.annotate(f"{k:.1f}", (t, k), (0, 9), textcoords="offset points", ha="center", color=INK, fontsize=11)
    a.set(xlim=(18, 80), ylim=(0, 8.4), xlabel="temperature of the seams, °C", ylabel="stiffness at the tool in X, N/µm")
    a.set_title("The glued bed keeps its stiffness to 50 °C and loses a third at 75 °C", loc="left", color=INK, fontsize=12.5)
    a.spines[["top", "right"]].set_visible(False)
    fig.text(.01, .012, "Calculated with the shear modulus of the maker's sheet (Araldite 2015-2). Nothing measured.", color=MUTED, fontsize=9)
    fig.tight_layout(rect=(0, .035, 1, 1))
    fig.savefig(ROOT / "design" / "glue.png", facecolor=BG)
    plt.close(fig)


if __name__ == "__main__":
    sys.exit(main())
