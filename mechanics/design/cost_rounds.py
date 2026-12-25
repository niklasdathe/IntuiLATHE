"""What each round of cost cutting changed, line by line. python3 -m design.cost_rounds  writes design/cost_rounds.png"""
from __future__ import annotations

from intuilathe.params import ROOT, load

from .machine_cost import lines


def changes():
    """[(line, before, now, why)], largest saving first."""
    r = load("cost_rounds")
    now = {n: e for n, e, _ in lines()}
    out = [(n, r["first_design"]["lines"][n], now[q[0]] if q[0] else 0.0, q[1]) for n, q in r["round_1"].items()]
    return sorted(out, key=lambda c: c[2] - c[1])


NAMES = {"tailstock quill centre": "Tailstock", "turret 8": "Turret", "tool holders and inserts": "Tools", "lid, tub, modules, controls": "Cover, controls, touch screen", "z scale 1um": "Z scale", "scanner": "Scanner",
         "rails z 20 600 4blocks": "Z rails", "saddle, covers, bridge, other slide parts": "Slide parts", "collet er40 flange": "Collet chuck", "mist filter fan": "Mist filter",
         "rails x 15 300 4blocks": "X rails", "spindle encoder": "Spindle encoder", "spindle bearings": "Spindle bearings", "controller drives psu": "Controller, computer",
         "body: sheet, plates, headstock": "Body",
         "axis servos 2x400": "Axis servos", "cabinet wiring safety": "Wiring, safety relay"}


def main():
    import matplotlib.pyplot as plt

    from intuilathe.figures import BAR, BG, GRID, INK, MUTED
    c = changes()
    old, new = load("cost_rounds")["first_design"]["total"], sum(e for _, e, _ in lines())
    fig, a = plt.subplots(figsize=(12, 6.6), facecolor=BG)
    a.set_facecolor(BG)
    a.spines[["top", "right", "left", "bottom"]].set_visible(False)
    a.tick_params(length=0, labelcolor=INK, labelsize=11)
    ys = range(len(c))[::-1]
    for y, (n, b, e, why) in zip(ys, c):
        a.barh(y, b, color=GRID, height=0.66)
        a.barh(y, e, color=BAR, height=0.36)
        a.text(max(b, e) + 8, y, f"{b:.0f} → {e:.0f}", va="center", color=INK, fontsize=10.5)
        a.text(805, y, why, va="center", color=MUTED, fontsize=10.5)
    a.barh(0, 0, color=GRID, label="first design")
    a.barh(0, 0, color=BAR, label="now")
    a.legend(frameon=False, loc="lower right", bbox_to_anchor=(0.62, 0.0), labelcolor=INK)
    a.set_yticks(list(ys), [NAMES[n] for n, *_ in c])
    a.set_xticks([])
    a.set_xlim(0, 1230)
    a.set_title(f"Full machine, every main part kept: EUR {old:.0f} → {new:.0f} in parts", color=INK, loc="left", fontsize=13)
    fig.text(0.01, 0.01, "EUR per machine at 100 pieces, without VAT and assembly. Prices read on web pages or assumed, no quotes yet.", color=MUTED)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(ROOT / "design" / "cost_rounds.png", dpi=130)
    for n, b, e, why in c:
        print(f"{e - b:6.0f}  {n}: {why}")
    print(f"{new - old:6.0f}  total {new:.0f}")


if __name__ == "__main__":
    main()
