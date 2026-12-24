"""Place for a milling head on the cross slide (R16): python3 -m design.milling   writes milling.json, milling.png

The turret comes off with its four screws M8, and a plate with a small milling spindle goes onto the same four threads of the turret foot. The cutter points at the
axis of the work: cross holes, flats, keyways. The lathe spindle holds the work at an angle with its servo. This only keeps the place free and shows what it reaches:
the head is an envelope, its stiffness and a brake for the lathe spindle are not designed.
"""
from __future__ import annotations

import json

import numpy as np

from intuilathe.params import ROOT, load

from . import concept as C, enclosure as E

M, P = C.M, load("milling")
POSES = ("cut", "scan", "scan_end", "tailstock")
OFF = ("coolant_tube", "coolant_loop")                      # go with the turret


def tip_offset():
    """X of the end of the cutter from the turret axis."""
    return P["spindle"]["x"][0] - P["nut"]["l"] - P["cutter"]["out"]


def head(xa, z0):
    from turret.model import BOX, FOOT_BOLTS
    p, a, s, n, c = P["plate"], P["arm"], P["spindle"], P["nut"], P["cutter"]
    y, zc, r = -BOX, s["z"], s["d"] / 2
    A = M.Part("mill_bracket", kind="machined", color="#8d959c")
    A.box([xa + p["x"][0], y + 0.05, z0 + p["z"][0]], [xa + p["x"][1], y + p["t"], z0 + p["z"][1]])
    A.box([xa + a["x"][0], y + 0.05, z0 + zc - r - 5], [xa + a["x"][1], a["y"], z0 + p["z"][0] + 6])
    A.cyl([xa + a["x"][0] - 1, 0, z0 + zc], [1, 0, 0], s["d"] + 0.1, a["x"][1] - a["x"][0] + 2, op="cut")
    B = M.Part("mill_screws", kind="bought", color="#23272a")
    for x, z in FOOT_BOLTS:
        A.cyl([xa + x, y - 1, z0 + z], [0, 1, 0], 9, 90, op="cut"), A.cyl([xa + x, y + p["t"] - 0.02, z0 + z], [0, 1, 0], 16, 90, op="cut")
        B.cyl([xa + x, y - 18, z0 + z], [0, 1, 0], 8, 18 + p["t"] + 0.05), B.cyl([xa + x, y + p["t"] + 0.05, z0 + z], [0, 1, 0], 13, 8)
    S = M.Part("mill_spindle", kind="bought", color="#2f6db3")
    S.cyl([xa + s["x"][0], 0, z0 + zc], [1, 0, 0], s["d"], s["x"][1] - s["x"][0])
    T = M.Part("mill_cutter", kind="bought", color="#c9a45b")
    T.cyl([xa + s["x"][0] - n["l"], 0, z0 + zc], [1, 0, 0], n["d"], n["l"] - 0.05), T.cyl([xa + tip_offset(), 0, z0 + zc], [1, 0, 0], c["d"], c["out"])
    return [(q.name, q, None, "milling") for q in (A, B, S, T)]


def place(parts):
    """X of the turret axis and Z of the tool plane, read off the foot."""
    from turret.meshfit import meshes
    foot = [q for q in parts if q[0] == "turret_foot"]
    b = meshes(foot)["turret_foot"].bounding_box()
    return (b[0] - M.FT_X[0]) if M.EAR[0] == 0 else (b[0] + b[3]) / 2, b[2] - M.FT_DZ[0]


def scene(pose):
    parts = E.scene(pose)
    xa, z0 = place(parts)
    return [q for q in parts if q[3] != "turret" and not q[0].startswith(OFF) and q[0] != "scan_beam"] + head(xa, z0), xa, z0


def overlaps(pose):
    """What the head runs into in a position of the lathe: the work counts only for the body of the spindle and the bracket."""
    from turret.meshfit import meshes, overlaps as cross
    parts, xa, z0 = scene(pose)
    mine = [q for q in parts if q[3] == "milling"]
    lo, hi = np.array([xa - 100, -60, z0 - 25]), np.array([xa + 135, 40, z0 + 140])
    near = []
    for q in parts:
        if q[3] != "milling":
            near.append(q)
    solid = meshes(mine) | meshes(near, 0.05)
    keep = []
    for q in near:
        s = solid[q[0]] if q[2] is None else solid[q[0]].transform(np.asarray(q[2]))
        b = np.array(s.bounding_box())
        if (b[:3] < hi).all() and (b[3:] > lo).all():
            keep.append(q)
    bad = [q for q in cross(mine + keep, solid) if {q[0], q[1]} & {m[0] for m in mine}]
    known = ({"mill_screws", "turret_foot"}, {"mill_cutter", "work"})                       # in the thread; the cutter cuts
    return [q for q in bad if {q[0], q[1]} not in known and not {q[0], q[1]} <= {m[0] for m in mine}]


def reach():
    """Where the cutter gets: least and largest X of its end (radius on the work), and its axis along Z from the jaws."""
    zc, r = P["spindle"]["z"], P["spindle"]["d"] / 2
    a = M.PARTS["turret"]["tip_r"] + tip_offset()
    x = [t + a for t in C.X_TIP]
    z0 = max(C.Z_RANGE[0], C.JAWS + P["clear"] + r - zc)
    return {"x_mm": [round(q, 1) for q in x], "z_from_jaws_mm": [round(z0 + zc - C.JAWS, 1), round(C.Z_RANGE[1] + zc - C.JAWS, 1)]}


def picture(r):
    from . import sketch
    parts, _, _ = scene("cut")
    show = ("mill_", "work", "chuck", "turret_foot", "saddle", "xrail", "xblock", "headstock", "cable_shelf", "x_motor", "zrail")
    sketch.draw([q for q in parts if q[0].startswith(show) and q[0] != "saddle_caps"], ROOT / "design" / "milling.png",
                ((0.40, 0.77, "Room for a small milling spindle (blue)"), (0.14, 0.245, "Work, held at an angle\nby the lathe spindle"), (0.63, 0.30, "Turret foot: the same four screws M8")),
                f"Only the room is kept free, the head is not designed. Cutter axis {r['z_from_jaws_mm'][0]:.0f} to {r['z_from_jaws_mm'][1]:.0f} mm from the jaws")


def main():
    r = reach() | {"overlaps_mm3": {p: overlaps(p) for p in POSES}}
    picture(r)
    print(json.dumps(r, indent=1))
    (ROOT / "design" / "milling.json").write_text(json.dumps(r, indent=1) + "\n")


if __name__ == "__main__":
    main()
