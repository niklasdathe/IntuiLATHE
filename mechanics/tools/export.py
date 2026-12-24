"""Writes the tools as STEP solids, renders and IntuiCAM's library.

    python -m tools.export step OUT      one STEP file per tool
    python -m tools.export renders OUT   one picture per tool
    python -m tools.export library FILE  IntuiCAM's `intui-standard` library (JSON)
    python -m tools.export prices FILE   price table of one set (Markdown)
"""
from __future__ import annotations

import json
import os
import sys

from intuilathe.sclib import emit, run_script, snapshot

from .library import library
from .model import every_tool, spec, tool_parts


def build(q, out, save=None):
    cmds = [c for name, p in tool_parts(q) for c in emit(p, name)]
    cmds.append({"command": "browser.visibility", "params": {"visible": False, "folder": "sketches"}})
    os.makedirs(out, exist_ok=True)
    step = os.path.join(out, f"{q['id']}.step")
    run_script(cmds, os.path.join("/tmp/tools-build", f"{q['id']}.json"), outs=[step], save=save)
    return step


def price_table():
    p = spec()["prices"]
    rows, total = ["| Item | For | Read price | EUR without VAT |", "|---|---|---|---|"], 0.0
    for q in [*p["items"], None, *p["extras"]]:
        if q is None:
            rows.append(f"| **One set** | | | **{total:.0f}** |")
            continue
        eur = q["price"] * p["eur"][q["cur"]] / (1.19 if q["vat"] else 1.0) * q.get("n", 1)
        total += eur
        n = f"{q['n']} x " if q.get("n", 1) > 1 else ""
        item = f"{q['item']} (assumed)" if q.get("assumed") else f"[{q['item']}]({q['src']})"
        rows.append(f"| {item} | {q['t']} | {n}{q['cur']} {q['price']:.2f} | {eur:.0f} |")
    return "\n".join([*rows, ""])


def main(argv):
    what, out = argv
    if what == "library":
        with open(out, "w") as f:
            json.dump(library(), f, indent=1)
            f.write("\n")
        return
    if what == "prices":
        with open(out, "w") as f:
            f.write(price_table())
        return
    only = os.environ.get("TOOLS", "")
    for q in every_tool():
        if only and q["id"] not in only.split(","):
            continue
        if what == "step":
            print(build(q, out))
        elif what == "renders":
            sc = f"/tmp/tools-build/{q['id']}.sc"
            build(q, "/tmp/tools-build", save=sc)
            ax = q["kind"] in ("centre", "drill", "boring", "threading_in", "grooving_in", "threading_bar")
            iso = {"drill": ([5, -40, -5], 125), "boring": ([5, -28, -5], 88), "threading_in": ([5, -28, -5], 88), "grooving_in": ([5, -28, -5], 88), "centre": ([0, -24, -3], 72), "threading_bar": ([5, -30, -5], 100)}.get(q["kind"], ([5, -30, -5], 90))
            yaw = 2.45 if ax else 2.6
            for view, cam in (("iso", {"target": iso[0], "yaw": yaw, "pitch": 0.6, "distance": iso[1]}),
                              ("tip", {"target": [4, -8, -2], "yaw": yaw, "pitch": 0.75, "distance": 42})):
                print(snapshot(sc, os.path.join(out, f"{q['id']}-{view}.png"), 1200, 900, camera=cam))


if __name__ == "__main__":
    main(sys.argv[1:])
