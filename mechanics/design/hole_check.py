"""Are the holes of design/holes.py really in the solids? python3 -m design.hole_check

SolidCraft finds the holes on the finished bodies by itself (inspect.holes) and knows nothing of our list, so a hole that another cut has eaten,
that sits elsewhere or that is not deep enough shows up here. Needs solidcraft-cli 0.69 or later.
"""
from __future__ import annotations

import sys

from intuilathe.scene import OUT
from intuilathe.sclib import emit, run_script

from . import concept as C
from . import enclosure as E
from . import holes as H

NEAR = 0.01                 # mm: place, diameter and depth


def found(part):
    """The holes SolidCraft finds on one body."""
    OUT.mkdir(exist_ok=True)
    r = run_script([*emit(part, part.name), {"command": "inspect.holes", "params": {"bodies": [part.name]}}], str(OUT / f"holes_{part.name}.json"), results=True)
    r = (r["results"] if isinstance(r, dict) else r)[-1]
    if r["unchecked"]:
        raise RuntimeError(f"{part.name}: {r['unchecked']}")
    return r["holes"]


def missing(wanted, there, z0=0.0):
    """Holes of the list that the solid does not have: [(hole, what is wrong)]."""
    bad = []
    for h in wanted:
        near = [q for q in there if abs(q["center"][0] - h.x) < NEAR and abs(q["center"][2] - z0 - h.z) < NEAR and abs(q["axis"][1]) > 1 - 1e-6]
        d = (H.CORE if h.kind == "tap" else H.PASS)[h.thread]
        same = [q for q in near if abs(q["diameter"] - d) < NEAR]
        if not same:
            bad.append((h, f"no hole of {d} mm there" + (f", but {near[0]['diameter']} mm" if near else "")))
        elif h.sink:
            s = same[0].get("counterbore") or {"diameter": 0.0, "depth": 0.0}
            if abs(s["diameter"] - H.SINK[h.thread]) > NEAR or abs(s["depth"] - h.depth) > NEAR:
                bad.append((h, f"head sunk {s['diameter']} x {s['depth']} mm instead of {H.SINK[h.thread]} x {h.depth}"))
    return bad


def check(pose="cut"):
    """{body: (holes in the list, what is wrong)}"""
    parts = {n: p for n, p, *_ in E.scene(pose)}
    lists = {"bed_sheet": (H.bed(C), 0.0), "saddle": (H.saddle(C), C.M.plane(pose))}
    return {n: (len(w), missing(w, found(parts[n]), z0)) for n, (w, z0) in lists.items()}


if __name__ == "__main__":
    got = check()
    for n, (k, bad) in got.items():
        print(f"{n}: {k - len(bad)} of {k} holes as listed", *(f"\n  {h.why} x {h.x:g} z {h.z:g}: {w}" for h, w in bad))
    sys.exit(any(b for _, b in got.values()))
