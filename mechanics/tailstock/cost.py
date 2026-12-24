"""What the tailstock costs at 1, 10 and 100 pieces, EUR without VAT. python3 -m tailstock.cost   writes cost.json

Minutes on the machines, prices of stock and small parts are assumed (params/tailstock_cost.yaml says which are read); no quotes.
Assembly is left out, as in design/machine_cost.py for the other bought groups: `assembly_min`.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from shapely.geometry import Polygon

from intuilathe.cost import Cost
from intuilathe.params import load

from . import model as T

P, Q = T.P, load("tailstock_cost")


def cost():
    c, B = Cost(), P["body"]
    for t, n, r in ((20, 3, B["head_r"]), (10, 1, B["rear_r"])):
        g = T.outline(r)
        cut = (g.length + math.pi * (B["bore"] + 3 * 8)) * 1e-3
        c.laser("body plates", "S355_plate", t, n * g.envelope.area * 1e-6, n * cut, 5 * n, parts=n)
    g = [Polygon(T.front_cell(z)) for z in P["plates"]["z"]]
    c.laser("cross plates", "S235_sheet", int(P["plates"]["t"]), sum(q.area for q in g) * 1.25e-6, sum(q.length + 320 for q in g) * 1e-3, 3 * len(g), parts=len(g))
    c.bends("cross plates", 12)
    n, (xa, xb) = len(P["pads"]["z"]), P["pads"]["x"]
    c.laser("pads and thrust ring", "S235_sheet", 5, n * (xb - xa) * P["pads"]["l"] * 1.3e-6 + 0.006, n * 0.15 + 0.4, 2 * n, parts=n + 1)
    flat = lambda w, h, l: w * h * l * 7.85e-6
    (z0, z1), (a, b) = P["rail"]["z"], P["rail"]["x"]
    c.mat("rail", "cold_drawn_flat", flat(b - a, P["rail"]["h"], z1 - z0 + 5))
    c.mat("thread bars", "cold_drawn_flat", sum(flat(30, P["bar"]["t"], v - u + 5) for u, v in P["bar"]["z"]))
    c.mat("jaw", "cold_drawn_flat", flat(20, 55, T.LENGTH + 5))
    for part, ops in Q["work"].items():
        for what, process, setup, run in ops:
            c.op(part, what, process, setup, run)
    for what, q in Q["bought"].items():
        c.bought.append((what, q["eur"], q["tag"]))
    c.one_time += [("programs, drill jig", Q["one_time_eur"])]
    return c


def by_part(c, n=100):
    """EUR per part, overhead spread evenly."""
    pr = load("process")
    out = {}
    for part, key, kg in c.material:
        out[part] = out.get(part, 0) + kg * pr["material_eur_per_kg"][key]
    for o in c.ops:
        out[o.part] = out.get(o.part, 0) + (o.setup_min / n + o.run_min) / 60 * pr["rate_eur_per_h"][o.process]
    for what, eur, _ in c.bought:
        out[what] = out.get(what, 0) + eur
    out["programs, drill jig"] = sum(e for _, e in c.one_time) / n
    return {k: round(v * pr["overhead"], 1) for k, v in sorted(out.items(), key=lambda q: -q[1])}


def main():
    c = cost()
    out = {"total_eur": {str(n): round(c.total(n)) for n in (1, 10, 100)}, "at_100": by_part(c), "assembly_min": Q["assembly_min"]}
    print(json.dumps(out, indent=1))
    (Path(__file__).parent / "cost.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
