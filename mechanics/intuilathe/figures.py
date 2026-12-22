"""Charts of the scored results (mechanics/docs/figures). Values come from result.json files."""
from __future__ import annotations

import json
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap, Normalize

from .params import ROOT, load

INK, MUTED, GRID, BAR, BG = "#0b0b0b", "#52514e", "#e1e0d9", "#2a78d6", "#fcfcfb"
FIG = ROOT / "docs" / "figures"


def results(ids):
    return [json.loads(((ROOT / "design" if i == "design" else ROOT / "concepts" / i) / "result.json").read_text()) for i in ids]


def comparison(ids=("monoplate", "foldbox", "twintube", "spindletable"), out="concepts_compared.png"):
    """One panel per measure, one bar per concept, the requirement as a line."""
    rq = {r["check"]: r for r in load("requirements")["requirements"]}
    panels = [("cost_100", "Structure cost at batch 100, EUR"), ("k_xx", "Radial stiffness at the tool, N/µm"),
              ("c_xx_structure", "Compliance owned by the structure, µm/N"), ("mass_structure", "Empty structure, kg")]
    R = results(ids)
    fig, ax = plt.subplots(1, 4, figsize=(15, 3.3), facecolor=BG)
    for i, (a, (key, title)) in enumerate(zip(ax, panels)):
        v = [r["metrics"][key] for r in R]
        lim = rq[key].get("min", rq[key].get("max"))
        a.barh(range(len(v)), v, height=0.5, color=BAR)
        a.axvline(lim, color=INK, lw=1.2, ls=(0, (4, 3)))
        a.set_xlim(0, max(max(v), lim) * 1.25)
        for j, x in enumerate(v):
            a.text(x + a.get_xlim()[1] * 0.02, j, f"{x:.3g}", va="center", color=INK, fontsize=9,
                   bbox={"facecolor": BG, "edgecolor": "none", "pad": 1})
        a.text(lim, -0.75, f"{'min' if 'min' in rq[key] else 'max'} {lim:g}", ha="center", color=MUTED, fontsize=9,
               bbox={"facecolor": BG, "edgecolor": "none", "pad": 1}, zorder=5)
        a.set_yticks(range(len(v)), [r["id"] for r in R] if i == 0 else [""] * len(v), color=INK)
        a.set_ylim(len(v) - 0.5, -1.0)
        a.set_title(title, loc="left", fontsize=10, color=INK, pad=10)
        a.set_facecolor(BG)
        a.tick_params(length=0, labelsize=9, labelcolor=INK if i == 0 else MUTED)
        a.xaxis.grid(True, color=GRID, lw=0.8)
        a.set_axisbelow(True)
        for s in a.spines.values():
            s.set_visible(False)
    fig.text(0.01, 0.01, "Calculated with assumed joint stiffnesses, prices and rates; nothing measured. Dashed: requirement.", color=MUTED, fontsize=8)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    FIG.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG / out, dpi=130, facecolor=BG)


RAMP = LinearSegmentedColormap.from_list("blue", ["#b6d5f8", "#338ced", "#0e3d7e"])


def deflection(models, out, load_n=100.0, scale=2500.0):
    """End view (from the tailstock, slanted as installed) of each frame model under a radial
    load pair at the tool: grey at rest, blue deformed and magnified. models: [(title, model,
    tool, work, point, slant_deg)]."""
    fig, ax = plt.subplots(1, len(models), figsize=(4.6 * len(models), 4.9), facecolor=BG, squeeze=False)
    data = []
    for t, m, tool, work, pt, sl in models:
        F = (m.point_vector(tool, pt, (1, 0, 0)) - m.point_vector(work, pt, (1, 0, 0))) * load_n
        data.append((t, m, m.solve(F), F, pt, sl))
    top = max(np.abs(u.reshape(-1, 6)[:, :3]).max() for _, _, u, *_ in data) * 1e3
    norm = Normalize(0, top)
    for a, (t, m, u, F, pt, sl) in zip(ax[0], data):
        c, s_ = np.cos(np.radians(sl)), np.sin(np.radians(sl))
        W = np.array([[c, -s_, 0], [s_, c, 0]])          # to rear, up
        ix = m._index()
        d = {n: u[i:i + 3] for n, i in ix.items()}
        a0, a1, col = [], [], []
        for _, _, n1, n2, _, _ in m.elems:
            if n2 is None:
                continue
            p, q = m.nodes[n1], m.nodes[n2]
            a0.append([W @ p, W @ q])
            for k in range(6):
                f0, f1 = k / 6, (k + 1) / 6
                u0, u1 = d[n1] * (1 - f0) + d[n2] * f0, d[n1] * (1 - f1) + d[n2] * f1
                a1.append([W @ (p + (q - p) * f0 + scale * u0), W @ (p + (q - p) * f1 + scale * u1)])
                col.append(np.linalg.norm(u0 + u1) / 2 * 1e3)
        a.add_collection(LineCollection(a0, colors="#c4c3bd", lw=1.4))
        lc = LineCollection(a1, cmap=RAMP, norm=norm, lw=2.6)
        lc.set_array(np.array(col))
        a.add_collection(lc)
        a.autoscale()
        a.margins(0.08)
        a.set_aspect("equal")
        a.set_axis_off()
        a.set_title(f"{t}\ntool to work {float(F @ u) / load_n * 1e3:.0f} µm at {load_n:.0f} N", loc="left", fontsize=11, color=INK)
    cb = fig.colorbar(lc, ax=ax[0].tolist(), shrink=0.7, pad=0.01)
    cb.outline.set_visible(False)
    cb.set_label("movement, µm", color=MUTED)
    fig.text(0.01, 0.01, f"Frame simulation, end view from the tailstock. Grey: unloaded. Movement magnified {scale:g}x. "
             "Joint stiffnesses assumed.", color=MUTED, fontsize=9)
    fig.savefig(FIG / out, dpi=120, facecolor=BG, bbox_inches="tight")


CATS = [("spindle and bearings", ("spindle", "bearing")), ("chuck and work", ("chuck", "work")),
        ("turret and tool", ("turret", "tool")), ("screws", ("screw",)), ("guide blocks", ("block",)), ("structure and slides", ("",))]
CAT_COL = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]


def owners(named, out):
    """Stacked bars: who owns the radial compliance. named: [(label, c_xx_owners)]."""
    fig, a = plt.subplots(figsize=(11, 0.75 * len(named) + 1.9), facecolor=BG)
    lim = 1 / next(r["min"] for r in load("requirements")["requirements"] if r["check"] == "k_xx")
    for i, (_, o) in enumerate(named):
        tot = [0.0] * len(CATS)
        for g, v in o.items():
            tot[next(j for j, (_, keys) in enumerate(CATS) if any(q in g.lower() for q in keys))] += v
        x = 0.0
        for j, v in enumerate(tot):
            a.barh(i, v, left=x, height=0.5, color=CAT_COL[j], edgecolor=BG, lw=1.5, label=CATS[j][0] if i == 0 else None)
            if v > 0.012:
                a.text(x + v / 2, i, f"{v * 1e3:.0f}", ha="center", va="center", fontsize=9, color=INK)
            x += v
        a.text(x + 0.002, i, f"{x * 1e3:.0f} nm/N", va="center", fontsize=10, color=INK)
    a.axvline(lim, color=INK, lw=1.2, ls=(0, (4, 3)))
    a.text(lim, -0.62, f"allowed {lim * 1e3:.0f}", ha="center", fontsize=9, color=MUTED, bbox={"facecolor": BG, "edgecolor": "none", "pad": 1})
    a.set_yticks(range(len(named)), [n for n, _ in named], color=INK)
    a.set_ylim(len(named) - 0.5, -0.9)
    a.set_xticks([])
    a.margins(x=0.1)
    a.tick_params(length=0)
    for s in a.spines.values():
        s.set_visible(False)
    a.set_facecolor(BG)
    a.set_title("Who owns the radial flex at the tool, nm per newton", loc="left", fontsize=11, color=INK)
    a.legend(ncol=6, loc="upper left", bbox_to_anchor=(0, -0.02), frameon=False, fontsize=9, labelcolor=INK, handlelength=1)
    fig.savefig(FIG / out, dpi=130, facecolor=BG, bbox_inches="tight")


def concept_simulation(ids=("monoplate", "foldbox", "twintube", "spindletable")):
    from .scorecard import load_concept
    cs = [(i, load_concept(i)) for i in ids]
    deflection([(i, *c.build_model(), c.SLANT_DEG) for i, c in cs], "concepts_deflection.png")
    owners([(r["id"], r["c_xx_owners"]) for r in results(ids)], "concepts_owners.png")


if __name__ == "__main__":
    concept_simulation()
    comparison(*([tuple(sys.argv[1:])] if len(sys.argv) > 1 else []))
