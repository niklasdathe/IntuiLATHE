"""Minutes of hand work in the assembly, step by step, and what each change takes away: python3 -m design.assembly_time   writes design/assembly_time.json and .png

Steps and times stand in params/assembly_steps.yaml, described in docs/assembly-time.md. Nothing is built or timed. Wiring is counted in design/wiring.py.
"""
from __future__ import annotations

import json

from intuilathe.params import ROOT, load

P = load("assembly_steps")
T = P["times"]


def seconds(steps):
    return sum(T[k]["s"] * n for k, n in steps)


def after(names=None):
    """{station: {group: steps}} with the ways of these names applied, in the order of the file."""
    out = {s: {g: [list(q) for q in steps] for g, steps in groups.items()} for s, groups in P["stations"].items()}
    for n, w in P["ways"].items():
        if names is not None and n not in names:
            continue
        for s, groups in w.get("stations", {}).items():
            for g, steps in groups.items():
                if g not in out[s]:
                    raise KeyError(f"{n}: {s} has no group {g}")
                # a driver that is not bought can not be used by a later way
                fed = names is None or "fed screws" in names
                out[s][g] = [[("screw" if k == "fed_screw" else "rivet" if k == "fed_rivet" and "glue" not in n else k) if not fed else k, c] for k, c in steps]
        for groups in out.values():
            for g, steps in groups.items():
                if g not in w.get("by_hand", ()):
                    for q in steps:
                        q[0] = f"fed_{q[0]}" if q[0] in w.get("fed", ()) else q[0]
    return out


def minutes(stations):
    return {s: sum(seconds(q) for q in groups.values()) / 60 for s, groups in stations.items()}


def ladder():
    """[(way, minutes saved on top of those before it)]"""
    names, last, out = [], sum(minutes(P["stations"]).values()), []
    for n in P["ways"]:
        names.append(n)
        now = sum(minutes(after(names)).values())
        out.append((n, last - now))
        last = now
    return out


def by_kind(stations):
    """{step: [how many, minutes]}, longest first."""
    out = {}
    for groups in stations.values():
        for steps in groups.values():
            for k, n in steps:
                q = out.setdefault(k, [0, 0.0])
                q[0] += n
                q[1] += n * T[k]["s"] / 60
    return dict(sorted(out.items(), key=lambda q: -q[1][1]))


def result():
    one = lambda m: {k: round(v, 1) for k, v in m.items()}
    a, b = minutes(P["stations"]), minutes(after())
    return {"today": one(a), "after": one(b), "sum": {"today": round(sum(a.values()), 1), "after": round(sum(b.values()), 1)},
            "ways": [{"name": n, "minutes": round(v, 1), "kind": P["ways"][n]["kind"], "eur": P["ways"][n]["eur"], "mill_min": P["ways"][n].get("mill_min", 0.0)} for n, v in ladder()],
            "steps_today": {k: [n, round(m, 1)] for k, (n, m) in by_kind(P["stations"]).items()}}


def main():
    import matplotlib.pyplot as plt

    from intuilathe.figures import BG, GRID, INK, MUTED
    r = result()
    (ROOT / "design" / "assembly_time.json").write_text(json.dumps(r, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps(r, indent=1, ensure_ascii=False))
    names = sorted(r["today"], key=lambda s: r["today"][s])
    fig, ax = plt.subplots(figsize=(11, 6.2), facecolor=BG)
    ax.set_facecolor(BG), ax.spines[["top", "right", "bottom"]].set_visible(False), ax.spines["left"].set_color(GRID)
    for y, s in enumerate(names):
        ax.barh(y + 0.2, r["today"][s], 0.36, color="#9a9890", label="today" if not y else None)
        ax.barh(y - 0.2, r["after"][s], 0.36, color="#2a78d6", label="with all changes" if not y else None)
        ax.text(r["today"][s] + 0.5, y + 0.2, f"{r['today'][s]:.0f}", va="center", color=MUTED, fontsize=10)
        ax.text(r["after"][s] + 0.5, y - 0.2, f"{r['after'][s]:.0f}", va="center", color=INK, fontsize=10)
    ax.set_yticks(range(len(names)), names, color=INK, fontsize=11), ax.set_xticks([]), ax.tick_params(length=0)
    ax.legend(frameon=False, labelcolor=INK, loc="lower right", fontsize=11)
    ax.set_title(f"Minutes of hands to put one lathe together: {r['sum']['today']:.0f} today, {r['sum']['after']:.0f} with all changes", color=INK, loc="left", fontsize=14, pad=14)
    fig.text(0.01, 0.012, "Calculated, step by step, from times of Boothroyd and Dewhurst where they could be read, the rest assumed; nothing is timed. Wiring (20 min) is not in it.", color=MUTED, fontsize=9)
    fig.tight_layout(rect=(0, 0.035, 1, 1))
    fig.savefig(ROOT / "design" / "assembly_time.png", dpi=130)


if __name__ == "__main__":
    main()
