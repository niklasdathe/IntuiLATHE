"""Minutes of hand work in the wiring, before and after: python3 -m design.wiring   writes design/wiring.json, wiring.png

Steps and their times stand in params/wiring.yaml; lengths and pipes of the way before come from its own routes, kept in `BEFORE`. Nothing is built or timed.
"""
from __future__ import annotations

import json

from intuilathe.params import ROOT, load

P = load("wiring")
T = P["times"]
# (m along its way with the chain, [mm of each pipe]) of the cables of PR 240: lengths() and guides() of design/cables.py at commit 24c271a; the two chain pipes, the pipes of screen, lid and pump by their drawn lengths
S = P["strips"]["thick_mm"]
BEFORE = {"spindle motor": (0.76, [100, S, S]), "spindle motor encoder": (0.68, [100, S, S]), "Z motor": (0.98, [2, 100, S]), "Z motor encoder": (0.97, [2, 100, S]), "X motor": (1.02, [90]), "X motor encoder": (1.05, [90]),
          "turret motor": (1.11, [90]), "turret driver supply": (0.41, [S]), "turret driver signals": (0.19, [S]), "turret sensors": (1.36, [90, S]), "scanner supply": (1.37, [90, S]), "scanner data": (1.57, [90, S]),
          "spindle encoder": (0.60, [2, 100]), "control spindle": (0.46, [S, S]), "control X": (0.22, [S]), "control Z": (0.28, [S]), "mains to the axis drives": (0.64, [S]), "mains to the 24 V supply": (0.38, [S, S]),
          "supply 5 V": (0.43, [S]), "contactor coils": (0.37, [S, S]), "screen supply": (0.73, [90, S, S]), "screen network": (0.99, [90, S, S]), "screen controls": (0.83, [90, S, S]), "pump": (0.95, [237, S, S]),
          "lid latch": (0.98, [280, S, S]), "lid sensor": (0.20, [])}
STRAPS_BEFORE = 14


def step(what, n, contacts=0):
    """Seconds for n steps of a kind with so many contacts each."""
    t = T[what]
    return n * (t["s"] + t.get("more", 0.0) * max(contacts - t.get("from", 0), 0))


def lay(m, pipes=()):
    """Seconds to lay a cable of m metres and put it through pipes of these lengths in mm."""
    return (T["lay"]["s"] + T["lay"]["metre"] * m if m else 0.0) + sum(T["pipe"]["s"] + T["pipe"]["inch"] * max(q / 25.4 - 1, 0) for q in pipes)


def before():
    """{cable or group of wires: s at the machine}; every cable gets its name at both ends."""
    out = {n: lay(*BEFORE[n]) + 2 * step("label", 1) + sum(step(*q) for q in steps) for n, steps in P["before"].items()}
    out |= {n: sum(step(*q) for q in steps) for n, steps in P["before_short"].items()}
    return out | {"straps": step("tie", STRAPS_BEFORE)}


def after():
    """({lead: s on the bench}, {cable: s at the machine})"""
    return ({n: sum(step(*q) for q in steps) for n, steps in P["after_unit"].items()},
            {n: lay(c["m"], c.get("pipes", ())) + sum(step(*q) for q in c["steps"]) for n, c in P["after"].items()})


def at_the_maker():
    """Seconds that the maker of the finished cables needs on machines: both ends of every wire."""
    k = P["ready_made"]
    return 2 * (sum(c.get("wires", 0) for c in P["after"].values()) + k["unit_wires"]) * (k["wire_end"] + k["contact_in"])


def result():
    unit, line = after()
    ends = sum(q[1] for s in P["before"].values() for q in s if q[0] in ("crimp_plug", "solder_plug", "ribbon_plug", "terminal", "screw", "joint"))
    return {"minutes": {"before, at the machine": round(sum(before().values()) / 60, 1), "after, on the bench": round(sum(unit.values()) / 60, 1), "after, at the machine": round(sum(line.values()) / 60, 1),
                        "after, ends at the maker of the cables, on machines": round(at_the_maker() / 60, 1)},
            "steps_that_make_ends_by_hand": {"before": ends, "after": 0},
            "times_through_a_pipe_or_wall": {"before": sum(len(p) for _, p in BEFORE.values()), "after": sum(len(c.get("pipes", ())) for c in P["after"].values())}}


def main():
    import matplotlib.pyplot as plt

    from intuilathe.figures import BG, INK, MUTED
    r = result()
    (ROOT / "design" / "wiring.json").write_text(json.dumps(r, indent=1) + "\n")
    print(json.dumps(r, indent=1))
    kinds = {"ends made by hand": ("crimp_plug", "solder_plug", "ribbon_plug", "terminal", "screw", "joint", "strip"), "plugs put in, lugs": ("plug", "plug_screwed", "plug_round", "flat_plug", "lug"), "straps, labels": ("tie", "label")}
    colour = {"ends made by hand": "#eb6834", "plugs put in, lugs": "#2a78d6", "laid": "#1baf7a", "through pipes and walls": "#8a5bd1", "straps, labels": "#9a9890"}

    def split(groups, ways):
        s = dict.fromkeys(colour, 0.0)
        for steps in groups:
            for q in steps:
                s[next(k for k, v in kinds.items() if q[0] in v)] += step(*q) / 60
        for m, pipes in ways:
            s["laid"] += lay(m) / 60
            s["through pipes and walls"] += lay(0, pipes) / 60
        return s
    a = split([*P["before"].values(), *P["before_short"].values(), [["label", 2 * len(BEFORE)], ["tie", STRAPS_BEFORE]]], BEFORE.values())
    u = split(P["after_unit"].values(), ())
    m = split([c["steps"] for c in P["after"].values()], [(c["m"], c.get("pipes", ())) for c in P["after"].values()])
    fig, ax = plt.subplots(figsize=(11, 3.9), facecolor=BG)
    ax.set_facecolor(BG), ax.spines[["top", "right", "bottom", "left"]].set_visible(False)
    rows = (("Before: all at the machine", a), ("After: electronics unit, on a bench", u), ("After: at the machine", m))
    for y, (name, s) in zip((2, 1, 0), rows):
        x = 0.0
        for k, v in s.items():
            ax.barh(y, v, left=x, color=colour[k], height=0.6, label=k if y == 2 else None, edgecolor=BG, linewidth=1.5)
            x += v
        ax.text(x + 1, y, f"{x:.0f} min", va="center", color=INK, fontsize=12)
    ax.set_yticks((2, 1, 0), [q[0] for q in rows], color=INK, fontsize=11), ax.set_xticks([]), ax.tick_params(length=0)
    ax.legend(frameon=False, labelcolor=INK, ncol=5, loc="upper center", bbox_to_anchor=(0.4, -0.02), columnspacing=1.2, handlelength=1.0)
    ax.set_title("Hand work in the wiring of one lathe", color=INK, loc="left")
    fig.text(0.01, 0.015, "Calculated from the times of Boothroyd and Dewhurst for each step; nothing is timed. Walking, testing and making the finished cables at their maker are not in it.", color=MUTED, fontsize=8.5)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(ROOT / "design" / "wiring.png", dpi=130)


if __name__ == "__main__":
    main()
