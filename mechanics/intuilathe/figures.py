"""Charts of the scored results (mechanics/docs/figures). Values come from result.json files."""
from __future__ import annotations

import json
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .params import ROOT, load

INK, MUTED, GRID, BAR, BG = "#0b0b0b", "#52514e", "#e1e0d9", "#2a78d6", "#fcfcfb"
FIG = ROOT / "docs" / "figures"


def results(ids):
    return [json.loads((ROOT / "concepts" / i / "result.json").read_text()) for i in ids]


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


if __name__ == "__main__":
    comparison(*([tuple(sys.argv[1:])] if len(sys.argv) > 1 else []))
