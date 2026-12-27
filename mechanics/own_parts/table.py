"""Minutes per part and the table of own_parts/README.md, from plans.json and params/own_parts.yaml.

python3 -m own_parts.table            writes the table into the README and own_parts/minutes.png
python3 -m own_parts.table render     own_parts/parts.png (needs solidcraft-cli)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from intuilathe.params import load

from . import parts as Q

HERE = Path(__file__).parent
Y = load("own_parts")
MARK = ("<!-- table: own_parts/table.py -->", "<!-- end of table -->")
KINDS = {"bar": ("#257de0", "from the bar, needs a power chuck and a bar puller"), "hand": ("#f47230", "one by one, blank changed by hand"),
         "saw": ("#00b894", "sawn off or turned round by hand as well")}


def rows():
    """{part: how it is held, machine and handling seconds, open findings}"""
    H, plans, out = Y["handling"], json.loads((HERE / "plans.json").read_text()), {}
    for k, q in Y["parts"].items():
        r = plans[k]
        saw, again = r.get("saw", False), q.get("again_s", 0)
        how = "saw" if saw or again or r["setups"] > 1 else "bar" if q["stock"][0] <= H["through_chuck"] and not q["stock"][1] else "hand"
        hand = {"bar": H["bar_s"], "hand": H["hand_s"], "saw": H["hand_s"] + (H["saw_s"] if saw else H["hand_s"])}[how]
        left = r["findings"]["critical"] + r["findings"]["incomplete"]
        out[k] = {"n": q["n"], "how": how, "cut_s": r["cycle_s"] + again, "hand_s": hand, "min": (r["cycle_s"] + again + hand) / 60, "open": left, "more_tools": not r["standard_set"]}
    return out


def totals(R=None):
    R = R or rows()
    ok = {k: r for k, r in R.items() if not r["open"]}
    s = lambda q, f: sum(r["n"] * f(r) for r in q) / 60
    bar = [r for r in ok.values() if r["how"] == "bar"]
    return {"parts": len(R), "planned": len(ok), "pieces": sum(r["n"] for r in ok.values()), "cut_min": s(ok.values(), lambda r: r["cut_s"]), "min": s(ok.values(), lambda r: r["cut_s"] + r["hand_s"]),
            "bar_parts": len(bar), "bar_pieces": sum(r["n"] for r in bar), "bar_min": s(bar, lambda r: r["cut_s"] + r["hand_s"])}


def table():
    R, t = rows(), totals()
    out = ["| Part | Name in the files | Per lathe | Blank | On the lathe, min | With handling, min | Held | Left to do elsewhere |", "|---|---|---|---|---|---|---|---|"]
    for k, r in R.items():
        q = Y["parts"][k]
        od, bore = q["stock"]
        time = [f"{r['cut_s'] / 60:.1f}", f"{r['min']:.1f}"] if not r["open"] else ["open", "open"]
        out.append(f"| {q['name']} | `{k}` | {q['n']} | {q['material']} {'tube' if bore else 'bar'} {od:g}{f' / {bore:g}' if bore else ''} | {time[0]}{' *' if r['more_tools'] else ''} | {time[1]} | {r['how']} | {q.get('after', '')} |")
    out += ["", f"{t['planned']} of {t['parts']} parts come out complete in IntuiCAM. For one lathe they are {t['pieces']} pieces, {t['cut_min']:.0f} minutes of machine time and {t['min']:.0f} with handling; "
            f"{t['bar_pieces']} of the pieces ({t['bar_parts']} parts, {t['bar_min']:.0f} minutes) can come from the bar without a hand. Machine time calculated, handling assumed."]
    return "\n".join(out)


def write():
    f = HERE / "README.md"
    a, rest = f.read_text().split(MARK[0])
    f.write_text(a + MARK[0] + "\n" + table() + "\n" + MARK[1] + rest.split(MARK[1])[1])


def chart():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from intuilathe.figures import BG, GRID, INK, MUTED
    R = {k: r for k, r in rows().items() if not r["open"]}
    R = dict(sorted(R.items(), key=lambda q: -q[1]["n"] * q[1]["min"]))
    fig, a = plt.subplots(figsize=(10, 8.6), facecolor=BG)
    for i, (k, r) in enumerate(R.items()):
        v = r["n"] * r["min"]
        a.barh(i, v, height=.62, color=KINDS[r["how"]][0])
        a.text(v + .08, i, f"{v:.1f}", va="center", fontsize=8.5, color=INK)
    a.set_yticks(range(len(R)), [f"{Y['parts'][k]['name']}{f' ({r['n']}x)' if r['n'] > 1 else ''}" for k, r in R.items()], color=INK, fontsize=9)
    a.invert_yaxis()
    a.set_facecolor(BG), a.xaxis.grid(True, color=GRID, lw=.8), a.set_axisbelow(True), a.tick_params(length=0, labelcolor=MUTED)
    a.tick_params(axis="y", labelcolor=INK)
    for s in a.spines.values():
        s.set_visible(False)
    a.set_title("Minutes on an Intui lathe for the parts of one lathe, handling included", loc="left", color=INK, fontsize=12)
    a.legend([plt.Rectangle((0, 0), 1, 1, color=c) for c, _ in KINDS.values()], [t for _, t in KINDS.values()], loc="lower right", frameon=False, labelcolor=INK, fontsize=9)
    fig.text(.01, .01, "Machine time calculated by IntuiCAM, handling assumed (params/own_parts.yaml). Nothing has been cut.", color=MUTED, fontsize=8.5)
    fig.tight_layout(rect=(0, .025, 1, 1))
    fig.savefig(HERE / "minutes.png", dpi=130, facecolor=BG)


def render():
    """All parts standing in rows, one row for each group, coloured by how they are held; grey: still open."""
    from intuilathe import scene as S
    from intuilathe.sclib import emit, frame, mat, run_script, snapshot
    R, cmds, y = rows(), [], 0.0
    for g in dict.fromkeys(q["group"] for q in Y["parts"].values()):
        x, deep = 0.0, 0.0
        for k, s in Q.sections().items():
            if Y["parts"][k]["group"] != g:
                continue
            d, l, _ = Q.size(s)
            lying = l > 1.6 * d                                                         # long parts lie, short ones stand on their back face
            w, h = (l, d) if lying else (d, d)
            M = mat(frame([0, 0, 1], [0, 1, 0], [-1, 0, 0]), [x, y - h / 2, d / 2]) if lying else mat(None, [x + d / 2, y - d / 2, l])
            cmds += emit(Q.body(k, s, "#8b939b" if R[k]["open"] else KINDS[R[k]["how"]][0]), k, M)
            x, deep = x + w + 14, max(deep, h)
        y -= deep + 16
    out = S.OUT / "own_parts"
    out.mkdir(parents=True, exist_ok=True)
    run_script(cmds, str(out / "all.json"), save=str(out / "all.scdesign"))
    snapshot(str(out / "all.scdesign"), str(HERE / "parts.png"), 1800, 1100, camera=dict(target=[240, y / 2 + 8, 0], yaw=0.0, pitch=1.0, distance=455, fov=0))


if __name__ == "__main__":
    render() if "render" in sys.argv else (write(), chart())
