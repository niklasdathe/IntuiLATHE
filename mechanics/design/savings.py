"""How the lathe gets cheaper at scale: each saving alone, and all of them together.

python3 -m design.savings   writes design/savings.png and savings.json. Ideas and assumptions: params/savings.yaml, explained in docs/savings.md.
Every number comes out of design/price.py with changed inputs, so two savings on the same minute or part do not count twice in the sum.
"""
from __future__ import annotations

import json
from contextlib import contextmanager
from copy import deepcopy

from intuilathe.params import ROOT, _merge, load

from . import price as K

O = load("savings")["options"]
STEPS = {"same": "same machine", "less": "less in the box", "place": "where and how many"}


def _add(dst, src):
    """Changes of several options add up: numbers and lists together, extra parts side by side."""
    for k, v in src.items():
        if isinstance(v, dict):
            _add(dst.setdefault(k, {}), v)
        elif isinstance(v, (int, float)):
            dst[k] = dst.get(k, 0.0) + v
        elif k in ("without", "sheets_out"):
            dst[k] = dst.get(k, []) + v
        else:
            dst[k] = v


@contextmanager
def with_options(names):
    keep = deepcopy(K.P)
    try:
        tools = 0.0
        for n in (n for n in O if n in names):                 # always in the order of the file, so that the sum does not depend on the order of picking
            new, was = deepcopy(O[n].get("set", {})), dict(K.P["scale"]["assembly_min"])
            _merge(K.P, new)
            for k, v in was.items():                           # two options on the same work: the shorter time counts
                K.P["scale"]["assembly_min"][k] = min(v, K.P["scale"]["assembly_min"][k])
            _add(K.P.setdefault("change", {}), O[n].get("change", {}))
            tools += O[n].get("tools_eur", 0.0)
        K.P["scale"]["one_time"]["eur"] += tools
        yield
    finally:
        for k in list(K.P):
            if k not in keep:
                del K.P[k]
        for k, v in keep.items():                      # in place: price.py holds P["scale"] under a name of its own
            if isinstance(v, dict) and isinstance(K.P.get(k), dict):
                K.P[k].clear(), K.P[k].update(v)
            else:
                K.P[k] = v


def cost(names=()):
    with with_options(names):
        return K.total(K.at_scale())


def alone():
    """{option: EUR it saves on today's lathe}"""
    base = cost()
    return {n: base - cost([n]) for n in O}


def ladder():
    """[(option, EUR saved on top of the ones before it)], step by step, the largest of each step first, and the price after each step."""
    out, done, now, after = [], [], cost(), {}
    for step in STEPS:
        left = [n for n, o in O.items() if o["step"] == step]
        while left:
            best = min(left, key=lambda n: cost([*done, n]))
            new = cost([*done, best])
            out.append((best, now - new))
            done, now = [*done, best], new
            left.remove(best)
        after[step] = now
    return out, after


def drivers():
    """[(what drives the price, EUR)] of today's lathe, largest first."""
    rows = K.at_scale()
    pick = lambda *names: sum(e for _, n, e, _ in rows if n.startswith(names))
    f = K.factory()
    g = K.by_group(rows)
    head = {"assembly by hand": f["assembly_eur"] - f["wiring_eur"], "wiring by hand": f["wiring_eur"], "motors and drives": g["motors and drives"], "turning and milling with bars": g["turned and milled parts"],
            "sheet metal and paint": g["sheet metal"], "planning, hall, fixtures": pick("planning", "hall", "fixtures"), "scanner parts": g["scanner, bought parts"], "computer and touch screen": pick("computer", "touch screen"),
            "rails, screws, bellows": pick("rails_", "screws_supports", "SFU2005", "bellows", "two X bellows"), "tools, chuck, collets": pick("starter_tools", "chuck_100", "collet_"), "packing": pick("packing")}
    head["other bought parts"] = K.total(rows) - sum(head.values())
    return sorted(head.items(), key=lambda q: -q[1])


def report():
    a, (steps, after) = alone(), ladder()
    same = [n for n, o in O.items() if o["step"] == "same"]
    return {"today": round(cost()), "same_machine_in": {"Poland": round(cost([*same, "poland"])), "Poland, 100,000 pieces": round(cost([*same, "poland", "volume"]))}, "after": {STEPS[k]: round(v) for k, v in after.items()}, "drivers": [[n, round(e)] for n, e in drivers()],
            "options": [{"id": n, "name": O[n]["name"], "step": STEPS[O[n]["step"]], "alone": round(a[n]), "in_order": round(e), "tools_eur": O[n].get("tools_eur", 0), "lose": O[n]["lose"], "tag": O[n]["tag"]} for n, e in steps]}


def picture(r, out=ROOT / "design" / "savings.png"):
    import matplotlib.pyplot as plt

    from intuilathe.figures import BG, GRID, INK, MUTED
    col = {"same machine": "#257de0", "less in the box": "#f47230", "where and how many": "#00b894"}
    ro = r["options"]
    marks = []                                                          # (text, start, width, colour, bold)
    now = r["today"]
    marks.append(("Today", 0, now, INK, True))
    for i, o in enumerate(ro):
        now -= o["in_order"]
        marks.append((o["name"], now, o["in_order"], col[o["step"]], False))
        if i + 1 == len(ro) or ro[i + 1]["step"] != o["step"]:
            now = r["after"][o["step"]]
            marks.append(({"same machine": "Same machine, all of the above", "less in the box": "Smallest box, rest sold apart", "where and how many": "In Poland, 100,000 pieces"}[o["step"]], 0, now, INK, True))
    fig, a = plt.subplots(figsize=(13, 8.6), facecolor=BG)
    a.set_facecolor(BG)
    a.spines[["top", "right", "left", "bottom"]].set_visible(False)
    y = list(range(len(marks)))[::-1]
    for i, (n, x, w, c, b) in zip(y, marks):
        a.barh(i, max(w, 0), left=x, color=c, height=0.62)
        a.text(x + max(w, 0) + 14, i, f"EUR {w:,.0f}" if b else f"-{w:.0f}", va="center", color=INK, fontsize=11 if b else 10, weight="bold" if b else "normal")
    a.set_yticks(y, [m[0] for m in marks], color=INK, fontsize=10)
    for t, m in zip(a.get_yticklabels(), marks):
        t.set_weight("bold" if m[4] else "normal")
    a.set_xticks([])
    a.tick_params(length=0)
    a.set_xlim(0, r["today"] * 1.13)
    for k, c in col.items():
        a.barh(0, 0, color=c, label={"same machine": "the buyer notices nothing", "less in the box": "sold apart or left out", "where and how many": "where and how many"}[k])
    a.legend(frameon=False, labelcolor=INK, loc="lower right", bbox_to_anchor=(1, 0.0), fontsize=10)
    a.set_title("What makes one lathe of 30,000 cheaper, EUR without VAT", color=INK, loc="left", fontsize=13, weight="bold")
    fig.text(0.01, 0.012, "Calculated, each saving on top of the ones above it, moulds and equipment included. Most inputs are assumed, nothing is quoted or tried. Without profit, development, warranty and freight.", color=MUTED, fontsize=9.5)
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(out, dpi=150)


def main():
    r = report()
    (ROOT / "design" / "savings.json").write_text(json.dumps(r, indent=1) + "\n")
    print(r["today"], r["after"], r["drivers"])
    for o in r["options"]:
        print(f"{o['alone']:5d} {o['in_order']:5d}  {o['step'][:10]:10s} {o['name']}")
    picture(r)


if __name__ == "__main__":
    main()
