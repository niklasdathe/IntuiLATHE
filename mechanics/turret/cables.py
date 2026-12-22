"""The two moving cables over the whole X travel, solved by SolidCraft (route.check): python3 -m turret.cables"""
from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from intuilathe.params import load
from intuilathe.scene import OUT
from intuilathe.sclib import run_script

P = load("turret")
CB = P["cables"]


def pose(k, xt):
    ax = xt + P["tip_r"]
    a, b = CB["start"][k], CB["end"][k]
    cmds = [{"command": "solid.box", "params": {"length": 96, "width": 96, "height": 82, "center": [ax, 0, 87], "operation": "new", "body_name": "housing"}},
            {"command": "route.create", "params": {"name": "c", "od": CB["od"], "cut_length": CB["len"], "anchors": [
                {"occurrence": 0, "point": [ax + a[0], a[1], a[2]], "direction": [0, -1, 0]}, {"occurrence": 0, "point": b, "direction": [0, -1, 0]}]}},
            {"command": "route.check", "params": {"route": "c", "radius": CB["bend"], "current_pose": True}}]
    r = run_script(cmds, str(OUT / f"cable_{k}_{xt:g}.json"), results=True)
    shape = (r["results"] if isinstance(r, dict) else r)[-1]
    shape = shape.get("result", shape)["shape"]
    s = shape["samples"][0]
    if s["result"] != "solved":
        raise RuntimeError(f"cable {k} at X {xt}: {s}")
    return round(s["tightest_mm"], 1), shape["self_contact"]


def check(n=9):
    xs = [float(x) for x in np.linspace(*CB["tip_x"], n)]
    with ThreadPoolExecutor(4) as ex:
        out = {name: list(ex.map(lambda x: pose(k, x), xs)) for k, name in enumerate(("motor", "sensor"))}
    return xs, out


if __name__ == "__main__":
    xs, out = check()
    for name, v in out.items():
        print(name, "bend radius over X", dict(zip(xs, (q[0] for q in v))), "touches itself:", any(q[1] for q in v))
        print("  smallest", min(q[0] for q in v), "allowed", CB["bend"])
    print(json.dumps({k: min(q[0] for q in v) for k, v in out.items()}))
