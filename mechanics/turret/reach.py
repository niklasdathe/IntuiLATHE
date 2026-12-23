"""Do the standard tools reach every cut of params/jobs.yaml without anything else touching? python3 -m turret.reach [render]

The test cuts that set the tools are checked too. For each cut the active tool stands at its deepest point. Reported: smallest gap between everything on the turret and the
chuck, the work and the tailstock, and how far the X slide travels. The chuck jaws are taken as the ring they sweep.
Frame: spindle axis, nose at z 0, as in the lathe model.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

from intuilathe.params import load

from . import model as M

CH = load("components")["chuck"]
JAW = CH["l"] + CH["jaws"]                     # front of the jaws
OUTER_JAW_R = 62.0                             # jaws holding D100 from outside reach over the chuck (assumed)
CHUCK_BORE = 22.0                              # through hole of a D100 chuck (assumed)
CENTRE_OUT = load("components")["tailstock"]["centre_out"]      # work face to quill; at 13 T1 touches the quill (issue 39)
LONGER = {"bore 30 through": 4.0}               # the bar is set 36 mm out instead of 32: at 32 the head of T1 meets the rim
FAR = 40.0                                     # gaps above this are not looked for


def cuts():
    """(job, cut, tool, tip radius X, tip z, work [(z0, z1, outer d, bore d)], extra)."""
    f1, f2, f4 = JAW + 35.0, JAW + 170.0, JAW + 22.0
    bush = [(JAW - 15, f1, 40, 0)]
    drilled, bored = [(JAW - 15, f1 - 33, 40, 0), (f1 - 33, f1, 40, 10.3)], [(JAW - 15, f1 - 33, 40, 0), (f1 - 33, f1, 40, 16.1)]
    thread = [(JAW - 15, f1 - 33, 40, 0), (f1 - 33, f1 - 14, 40, 16.1), (f1 - 14, f1, 40, 17.9)]
    done = [(JAW - 15, f1 - 28, 40, 0), (f1 - 28 + 2.02, f1, 36, 16.1)]
    shaft = [(JAW - 15, JAW + 4.9, 40, 0), (JAW + 4.9, f2, 24.98, 0)]
    disc, disc_d = [(JAW - 8, f4, 100, 0)], [(JAW - 8, f4, 100, 10.2)]
    return [
        ("J1", "face to the centre", 1, -0.4, f1, bush, ""), ("J1", "centre drill", 5, 0, f1 - 6, bush, ""), ("J1", "drill 10.2, 33 deep", 6, 0, f1 - 33, bush, ""),
        ("J1", "bore 16, 30 deep", 7, 8, f1 - 30, bored, ""), ("J1", "finish outside, 5 mm from the jaws", 1, 18, JAW + 5, [(JAW - 15, JAW + 4.9, 40, 0), (JAW + 4.9, f1, 35.98, 16.1)], ""),
        ("J1", "thread M18x1, 12 deep", 8, 8.95, f1 - 12, thread, ""), ("J1", "part off through the bore", 3, 7.9, f1 - 28, done, ""),
        ("J2", "rough to 25, 5 mm from the jaws", 1, 12.5, JAW + 5, shaft, "tail"), ("J2", "rough at the tailstock end", 1, 12.5, f2, shaft, "tail"),
        ("J2", "finish at the tailstock end", 1, 12.5, f2, shaft, "tail"), ("J2", "groove 2 mm deep near the jaws", 3, 10.5, JAW + 15, [(JAW - 15, JAW + 4.9, 40, 0), (JAW + 4.9, JAW + 15, 24.98, 0), (JAW + 15, JAW + 17.02, 20.9, 0), (JAW + 17.02, f2, 24.98, 0)], "tail"),
        ("J2", "thread M24x1.5 at the tailstock end", 4, 11.1, f2 - 25, [(JAW - 15, JAW + 4.9, 40, 0), (JAW + 4.9, f2, 22.1, 0)], "tail"),
        ("J3", "hard finish, 5 mm from the jaws", 1, 20, JAW + 5, [(JAW - 15, JAW + 4.9, 40.3, 0), (JAW + 4.9, f1, 39.98, 0)], ""),
        ("J4", "drill 10.2 through", 6, 0, JAW - 11, disc, "outer"), ("J4", "face after drilling, to D10", 1, 5.0, f4, disc_d, "outer"),
        ("J4", "rough outside", 1, 49.5, JAW + 3, [(JAW - 8, JAW + 2.9, 100, 0), (JAW + 2.9, f4, 98.98, 0)], "outer"),
        ("J4", "bore 30 through", 7, 15, JAW - 9, [(JAW - 8, JAW + 2.9, 100, 29.95), (JAW + 2.9, f4, 98.98, 29.95)], "outer"),    ] + setting() + setter()


def setting():
    """Test cuts that set the seven tools on a scrap bar D22, 60 mm out of the jaws (docs/tool-setting.md): the deepest
    point of each, as IntuiCAM's tool_setting plans them for this set. Distances from the front of the bar."""
    f, j = JAW + 60.0, "set tools"
    grip, body = (JAW - 15, f - 36.2, 22, 0), 19.4
    cone = [(f - 19.2, f - 17, 14.7, 0), (f - 17, f - 14, 13.6, 0)]
    noses = [grip, (f - 36.2, f - 11, body, 0), (f - 11, f - 5.5, 8.16, 0), (f - 5.5, f, 4.92, 0)]
    def cut(a, b):                             # the bar with a stretch turned to where the tool stands
        return [grip, (f - 36.2, a, body, 0), (a, b, 18.2, 0), (b, f - 11, body, 0)] + noses[2:]
    bored = [grip, (f - 36.2, f - 21, body, 0), (f - 21, f - 19.2, body, 10.2)] + [(a, b, d, 10.2) for a, b, d, _ in cone]
    return [
        (j, "turn the bar", 1, 9.7, f - 36.2, noses, ""), (j, "groove", 3, 9.15, f - 25.7, cut(f - 25.75, f - 20.6), ""), (j, "shallow thread cut", 4, 9.15, f - 31.7, cut(f - 32.1, f - 28.2), ""),
        (j, "centre drill", 5, 0, f - 5.5, noses, ""), (j, "drill 10.2 for the bars", 6, 0, f - 21.9, noses, ""),
        (j, "turn the cone", 1, 7.4, f - 19.2, bored, ""),
        (j, "bore into the cone", 7, 5.65, f - 14.2, bored, ""), (j, "face the cone from inside", 7, 6.6, f - 12, bored[:-1] + [(f - 14, f - 12, 13.0, 10.2)], ""),
        (j, "thread tooth into the cone", 8, 6.35, f - 16, bored[:-1] + [(f - 14, f - 13, 13.0, 11.3)], ""),
    ]


CUP = {"od": 26.0, "bore": 18.0, "deep": 10.0, "stem": 12.0, "body": 40.0, "front": 60.0}      # own design, not built


def setter():
    """The tool setter in the chuck (docs/tool-setting.md): a cup on a touch switch. Outside tools and drills touch its
    outside, bars its bore, and all of them the rim at its front. Each tool where it touches."""
    f, j, c = JAW + CUP["front"], "tool setter", CUP
    ro, ri = c["od"] / 2, c["bore"] / 2
    cup = [(JAW - 15, f - 25, c["body"], 0), (f - 25, f - c["deep"] - 2, c["stem"], 0), (f - c["deep"] - 2, f - c["deep"], c["od"], 0), (f - c["deep"], f, c["od"], c["bore"])]
    out = []
    for t, name in ((1, "turning tool"), (3, "blade"), (4, "thread tool")):
        side = M.toolset.tool(t).get("edge_x", 0.0)        # the flank of the thread tooth touches the rim, its tip stands further out
        out += [(j, f"{name}, X", t, ro, f - 3, cup, ""), (j, f"{name}, Z", t, (ro + ri) / 2, f + side, cup, "")]
    for t, name in ((5, "centre drill"), (6, "drill 10.2")):
        q = M.toolset.tool(t)
        out += [(j, f"{name}, X", t, ro + q.get("d", q.get("d_shank")) / 2, f - 8, cup, ""), (j, f"{name}, Z", t, (ro + ri) / 2, f, cup, "")]
    for t, name in ((7, "boring bar"), (8, "inside thread bar")):
        out += [(j, f"{name}, X", t, ri, f - 5, cup, ""), (j, f"{name}, Z", t, (ro + ri) / 2, f, cup, "")]
    return out


def cyl(m3, z0, z1, d, n=180):
    return m3.Manifold.cylinder(z1 - z0, d / 2 / math.cos(math.pi / n), quality=n).translate((0, 0, z0))


def surroundings(m3, work, extra):
    r = OUTER_JAW_R if extra == "outer" else CH["d"] / 2
    grip = work[0][2] - 0.2                    # the jaws close on the work; behind it the space between them is free
    chuck = cyl(m3, 0, CH["l"], CH["d"]) - cyl(m3, -1, CH["l"] + 1, CHUCK_BORE)
    chuck += cyl(m3, CH["l"], JAW, 2 * r) - cyl(m3, CH["l"] - 1, JAW + 1, grip)
    w = m3.Manifold()
    for a, b, od, bore in work:
        c = cyl(m3, a, b, od)
        w += c - m3.Manifold.cylinder(b - a + 2, bore / 2, quality=180).translate((0, 0, a - 1)) if bore else c
    out = {"chuck": chuck, "work": w}
    if extra == "tail":                        # quill and head as in methods/machine.py, centre in the work
        f = work[-1][1]
        out["tailstock"] = cyl(m3, f + CENTRE_OUT, f + CENTRE_OUT + 127, 35) + m3.Manifold.cube((114, 36, 100)).translate((-78, -26, f + CENTRE_OUT + 23))
    return out


def check():
    import manifold3d as m3
    from .meshfit import meshes
    base = [q for q in M.scene() if not q[0].startswith(("cable", "tool_"))]
    tools = M.standard_tools()
    solid = meshes(base + [(n, p, A, "") for n, p, A in tools])
    fixed = [(n, solid[n].transform(np.asarray(T))) for n, _, T, g in base if n in ("turret_body", "turret_cover", "rear_cover")]
    rim = [(n, solid[n].transform(np.asarray(T))) for n, _, T, g in base if n.startswith(("turret_disc", "wedge", "set_"))]
    rows = []
    for job, cut, t, x, z, work, extra in cuts():
        k = M.STATIONS.index(t)
        turn = np.asarray(M.mat(M.rotz(-45.0 * k)))
        r, zt = M.tip(t)
        long = LONGER.get(cut, 0.0)
        at = (x + r, 0, z - zt + long)
        around = surroundings(m3, work, extra)
        best, hit = (FAR, "", ""), 0.0
        for n, s in fixed + [(n, s.transform(turn)) for n, s in rim] + [(n, solid[n].transform(np.asarray(M.compose(turn, A)))) for n, _, A in tools]:
            s = s.translate(at)
            active = n.split("_")[0] == "tool" and n.split("_")[1] == str(k + 1)
            if active and "sleeve" not in n:
                s = s.translate((0, 0, -long))
            for name, a in around.items():
                if active and name == "work":
                    hit += max(0.0, (s ^ a).volume()) if t not in (5, 6) else 0.0      # drills stand in solid work here
                    continue
                g = s.min_gap(a, best[0])
                if g < best[0]:
                    best = (g, n, name)
        rows.append({"job": job, "cut": cut, "tool": f"T{t}", "x_axis": round(at[0], 1), "x_tip_slide": round(at[0] - M.P["tip_r"], 1), "z_plane": round(at[2], 1),
                     "gap_mm": round(best[0], 1), "between": list(best[1:]), "in_work_mm3": round(hit, 1)})
    return rows


def swing():
    """Largest radius while turning, and how far the longest tool stands in front of the disc."""
    from .meshfit import meshes
    parts = [q for q in M.scene() if q[3] == "turning"]
    solid = meshes(parts)
    r, z = 0.0, 0.0
    for n, _, T, _ in parts:
        v = np.asarray(solid[n].transform(np.asarray(T)).to_mesh().vert_properties)[:, :3]
        r, z = max(r, np.hypot(v[:, 0], v[:, 1]).max()), min(z, v[:, 2].min())
    return round(float(r), 2), round(float(M.D["z"][0] - z), 1)


def picture(name, k, folder):
    """Render of one of the cuts with the work cut open: chuck, work and the turret's front at the tool's deepest point."""
    from intuilathe.sclib import Part
    from intuilathe.scene import spindle_parts
    _, cut, t, x, z, work, _ = next(q for q in cuts() if q[1] == k)
    r, zt = M.tip(t)
    at = (x + r, 0, z - zt)
    turn = M.compose(M.mat(None, at), M.mat(M.rotz(-45.0 * M.STATIONS.index(t))))
    parts = [(n, p, M.compose(turn, A), "") for n, p, A in M.standard_tools()]
    parts += [(n, p, M.compose(turn, T), "") for n, p, T, g in M.scene() if n.startswith(("turret_disc", "wedge", "set_"))]
    w = Part("work", kind="bought", color="#d6a24a")
    for a, b, d, _ in work:
        w.cyl([0, 0, a], [0, 0, 1], d, b - a)
    for a, b, _, bore in work:
        if bore:
            w.cyl([0, 0, a], [0, 0, 1], bore, b - a + 0.01, op="cut")
    w.prism([0, 0, JAW], [1, 0, 0], [0, 1, 0], [(-40, 0), (40, 0), (40, 40), (-40, 40)], 200, op="cut")
    parts += [q for q in spindle_parts() if q[0] == "chuck"] + [("work", w, None, "")]
    return M.picture(name, parts, dict(target=[JAW + 55, 25, 0], yaw=0.3, pitch=0.8, distance=150, fov=0), 0.0, 1500, 1000, folder)


if __name__ == "__main__" and sys.argv[1:] == ["render"]:
    for name, k in (("tool_setting_drill", "drill 10.2 for the bars"), ("tool_setting_bore", "bore into the cone"), ("tool_setter_drill", "drill 10.2, X"), ("tool_setter_bar", "boring bar, X")):
        print(picture(name, k, Path(__file__).parents[1] / "docs/figures"))
elif __name__ == "__main__":
    rows, (r, out) = check(), swing()
    for q in rows:
        print(f"{q['job']} {q['cut']:36s} {q['tool']}  slide {q['x_tip_slide']:6.1f}  z {q['z_plane']:6.1f}  gap {q['gap_mm']:5.1f} {'/'.join(q['between']):34s} inside work {q['in_work_mm3']}")
    print("radius while turning", r, " longest tool in front of the disc", out)
    (Path(__file__).parent / "reach.json").write_text(json.dumps({"cuts": rows, "swing_radius": r, "longest": out}, indent=1) + "\n")
