"""What an online maker asks for our sheets against what the cost model calculates for the same flat pattern.

python3 -m design.sheet_prices  writes design/sheet_prices.png. Read prices: params/sheet_prices.yaml (100 pieces, not painted, not deburred, without freight). The
difference goes into design/machine_cost.py, so the machine's price holds the read ones. Sheets that nobody asked for keep the calculated price.
"""
from __future__ import annotations

import json

from intuilathe.cost import Cost
from intuilathe.params import ROOT, load

# which line of machine_cost.py holds the sheet; the others are in "lid, tub, modules, controls"
BODY = ("bed", "cross_plate", "wall_", "floor", "headstock", "bay_power", "bay_axes")
SLIDE = ("apron",)


def calculated(row):
    """EUR per piece at 100 pieces of one row of design/flat/flat.json: laser, bends, sheet at the usual waste, overhead; no paint."""
    c = Cost()
    t = row["thickness_mm"]
    c.laser(row["name"], "S235_sheet", t, row["kg"] / 7850 / t * 1e3, row["cut_m"], row["openings"])
    if row["bends_deg"]:
        c.bends(row["name"], len(row["bends_deg"]))
    return c.total(100)


def table():
    """[(sheet, read, "volume" or "single", calculated)], dearest against ours first. "volume" is the lower price that the page offers on request; where it was not read the first one counts."""
    rows = {r["name"]: r for r in json.loads((ROOT / "design" / "flat" / "flat.json").read_text())}
    out = {}
    for name, p in load("sheet_prices").items():
        n = name.removesuffix(" (flat)")
        if name == "tank":                                       # the page unfolds it wrongly, the flat one counts
            continue
        out[n] = (n, *((p["100 volume"], "volume") if "100 volume" in p else (p[100], "single")), calculated(rows[n]))
    return sorted(out.values(), key=lambda q: -(q[1] - q[3]))


def group(name):
    return "body" if name.startswith(BODY) else "slide" if name.startswith(SLIDE) else "cover"


def dearer(which):
    """Read minus calculated of all sheets in one line of the price list, EUR per machine."""
    return sum(q[1] - q[3] for q in table() if group(q[0]) == which)


def main():
    import matplotlib.pyplot as plt

    from intuilathe.figures import BAR, BG, GRID, INK, MUTED
    r = table()
    fig, a = plt.subplots(figsize=(11, 7.6), facecolor=BG)
    a.set_facecolor(BG)
    a.spines[["top", "right", "left", "bottom"]].set_visible(False)
    a.tick_params(length=0, labelcolor=INK)
    y = range(len(r))[::-1]
    a.barh(y, [q[1] for q in r], color=BAR, height=0.7, label="price read, 100 pieces")
    a.barh(y, [q[3] for q in r], color=GRID, height=0.32, label="calculated by us")
    for i, q in zip(y, r):
        a.text(max(q[1], q[3]) + 0.7, i, f"{q[1]:.2f} instead of {q[3]:.2f}" + ("" if q[2] == "volume" else "  (first price, a lower one may be offered)"), va="center", color=INK, fontsize=9.5)
        print(f"{q[0]:20s} {q[1]:6.2f} {q[2]:7s} {q[3]:6.2f}  x {q[1] / q[3]:.1f}")
    a.set_yticks(list(y), [q[0].replace("_", " ") for q in r])
    a.set_xticks([])
    a.set_xlim(0, 100)
    a.legend(frameon=False, labelcolor=INK, loc="lower right")
    s, o = sum(q[1] for q in r), sum(q[3] for q in r)
    print(f"{len(r)} sheets: {s:.0f} read, {o:.0f} calculated; body {dearer('body'):+.0f}, cover {dearer('cover'):+.0f}, slides {dearer('slide'):+.0f}")
    a.set_title(f"{len(r)} sheets at an online maker: EUR {s:.0f} instead of the {o:.0f} we calculate", color=INK, loc="left", fontsize=13)
    fig.text(0.01, 0.01, "EUR per piece without VAT, freight and paint, read on 2026-12-26 at kalkulator.laserteile-online.eu.", color=MUTED)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(ROOT / "design" / "sheet_prices.png", dpi=130)


if __name__ == "__main__":
    main()
