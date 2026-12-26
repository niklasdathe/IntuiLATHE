"""Do the standard tools reach every cut of params/jobs.yaml without anything else touching? python3 -m turret.reach [render | swaps ID ...]

`swaps` checks only the named swap parts and puts them into reach.json, for a change that leaves the turret and the other tools alone.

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
from . import setter as TS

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
        ("J4", "bore 30 through", 7, 15, JAW - 9, [(JAW - 8, JAW + 2.9, 100, 29.95), (JAW + 2.9, f4, 98.98, 29.95)], "outer"),    ] + jaw_threads() + thin_shaft() + setting() + setter()


def thin_shaft():
    """The thinnest shaft for the tailstock, turned and threaded up to its end: the quill passes the lugs of the disc (issue 156), the tools pass the point of the centre."""
    f, d = JAW + 170.0, 6.0
    return [("thin shaft", f"{what} D6 at the tailstock end", t, d / 2, f, [(JAW - 15, f, d - 0.02, 0)], "tail") for what, t in (("turn", 1), ("thread", 4))]


def jaw_threads():
    """Outside threads that end 5 mm in front of the jaws, where the drill chuck beside T4 passes them (issue 81): the smallest
    and two larger ones, each on a turned stub 15 long. The M2 insert of T4 has its tip in the same place as the standard one. Core diameters of ISO 965-1's d3: d - 1.2269 P."""
    j, z = "thread by the jaws", JAW + 5.0
    out = []
    for name, d, P in (("M2", 2.0, 0.4), ("M8", 8.0, 1.25), ("M24", 24.0, 3.0)):
        core = d - 1.2269 * P
        bar = [(JAW - 15, z - 1.5 * P - 1, d + 6, 0), (z - 1.5 * P - 1, z + 15, core - 0.02, 0)]
        out.append((j, f"{name} 5 mm from the jaws", 4, core / 2, z, bar, ""))
    return out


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




def setter():
    """The tool setter in the chuck (docs/tool-setting.md): a cup on a touch switch. Outside tools and drills touch its
    outside, bars its bore, and all of them the rim at its front. Each tool where it touches."""
    f, j = JAW + TS.C["front"], "tool setter"
    ro, ri = TS.C["outside"] / 2, TS.C["bore"] / 2
    back = f - TS.FREE - TS.W["body_l"]
    cup = [(back - TS.W["shank_l"], back, TS.W["shank_d"], 0), (back, f - TS.FREE, TS.W["body_d"], 0), (f - TS.FREE, f - TS.LENGTH, TS.W["seat_d"], 0)]
    cup += [(f + a, f + b, d, i) for a, b, d, i in reversed(TS.rings())]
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
    if extra == "tail":                        # the bodies of tailstock/model.py, centre in the work
        from tailstock import model as K
        from .meshfit import meshes
        outside = ("ts_plate", "ts_jaw", "ts_levers", "ts_rail", "ts_quill", "ts_centre", "ts_cup", "ts_grip", "ts_thrust_ring")
        q = [p for p in K.scene(work[-1][1] + CENTRE_OUT + K.P["quill"]["work_out"], K.P["quill"]["work_out"]) if p[0].startswith(outside)]
        solid, t = meshes(q, 0.1), m3.Manifold()
        for n, _, A, _ in q:
            t += solid[n] if A is None else solid[n].transform(np.asarray(A))
        out["tailstock"] = t
    return out


# swap part: (thread, outer d of the finished thread, core hole of an inside thread); drills are not listed. ISO 261 sizes; core holes per ISO 2306
THREADS = {"is-thread-m3": ("M3", 3.0, 2.5), "is-thread-m5": ("M5", 5.0, 4.2), "is-thread-m8": ("M8", 8.0, 6.8), "is-thread-m20": ("M20", 20.0, 17.5), "is-thread-m2": ("M2", 2.0, None), "is-thread-m2.5": ("M2.5", 2.5, None)}
SWAP_BAR, CLEAR = {"is-thread-m20": 30.0, "is-centre-1.6": 6.0}, 1.0   # work diameter if not 20; smallest gap wanted when looking for the shortest work
RUN_OUT = 1.0                                  # the tooth stops this much before the end of its reach


def swap_cut(q, stick):
    """The deepest cut of swap part q (row of params/tools.yaml) on a bar that stands `stick` out of the jaws: (what, x, z, work)."""
    f, d = JAW + stick, SWAP_BAR.get(q["id"], 20.0)
    a = JAW - 15
    if q["kind"] == "drill":
        deep = q.get("hole", q["flute_l"])
        return f"{'spot' if 'hole' in q else 'drill'} {q['d']}, {deep} deep", 0.0, f - deep, [(a, f, d, 0)]
    if q["kind"] == "centre":                  # in the end of the thinnest shaft for the tailstock
        return f"centre hole A{q['d_pilot']} in a shaft D{d:g}", 0.0, f - q["hole"][1], [(a, f, d, 0)]
    if q["kind"] == "stop":                    # the bar pulled out against the head of the screw, whose axis is the spindle's
        return "bar D20 against the stop", -load("tools")["holding"]["stop_screw"]["head_d"] / 2, f, [(a, f, d, 0)]
    if q["kind"] == "grooving_in":             # a circlip groove in a bore of 16: DIN 472, d2 16.8, 1.1 wide
        z = f - q["reach"] + RUN_OUT
        return f"groove 16.8 in a bore of 16, {f - z:g} deep", 8.4, z, [(max(u, a), v, *w) for u, v, *w in ((a, z - 1, d, 0), (z - 1, z, d, 16.0), (z, z + 1.1, d, 16.82), (z + 1.1, f, d, 16.0)) if v > a]
    if q["kind"] == "turning":                 # a neck behind a collar, 5 deep, its walls as steep as the insert is
        k = 5 / math.tan(math.radians(q["kapr"])) + 1.0
        z = f - 5 - k
        steps = [(z + s * (0.5 + k * i / 20), z + s * (0.5 + k * (i + 1) / 20), 2 * (15 + 5 * (i / 20)) - 0.02) for s in (1, -1) for i in range(20)]
        neck = sorted((min(u, v), max(u, v), w) for u, v, w in steps)
        return "neck 30 behind a collar 40, both walls", 15.0, z, [(a, neck[0][0], 40, 0), *[(u, v, w, 0) for u, v, w in neck], (z - 0.5, z + 0.5, 29.98, 0), (neck[-1][1], f, 40, 0)]
    name, od, core = THREADS[q["id"]]
    if core is None:                           # outside thread, 5 long, behind a shoulder
        core = od - 1.2269 * q["pitch"][0]     # d3 of ISO 965-1
        return f"thread {name}, 5 long, 3 from a shoulder", core / 2, f - 5, [(a, f - 8, d, 0), (f - 8, f, core - 0.03, 0)]
    L = q["reach"] - RUN_OUT
    z0 = f - q["reach"] - 1
    work = [(z0, f - L, d, core), (f - L, f, d, od + 0.02)]
    pieces = [(a, z0, d, 0), *work]
    return f"thread {name} inside, {L:g} deep", od / 2, f - L, [(max(u, a), v, *w) for u, v, *w in pieces if v > a]


def place(solid, base, tools, k, at, around, long=0.0, drill=False):
    """Smallest gap [mm, turret part, other part] with station k at the work and the turret at `at`, and the volume of the tool that stands inside the work."""
    turn = np.asarray(M.mat(M.rotz(-45.0 * k)))
    fixed = [(n, solid[n].transform(np.asarray(T))) for n, _, T, g in base if n in ("turret_body", "turret_cover", "rear_cover")]
    rim = [(n, solid[n].transform(np.asarray(T))) for n, _, T, g in base if n.startswith(("turret_disc", "wedge", "set_"))]
    best, hit, pairs = (FAR, "", ""), 0.0, []
    for n, s in fixed + [(n, s.transform(turn)) for n, s in rim] + [(n, solid[m].transform(np.asarray(M.compose(turn, A)))) for n, m, A in tools]:
        s = s.translate(at)
        active = n.split("_")[0] == "tool" and n.split("_")[1] == str(k + 1)
        if active and "sleeve" not in n:
            s = s.translate((0, 0, -long))
        for name, a in around.items():
            if active and name == "work":
                hit += 0.0 if drill else max(0.0, (s ^ a).volume())      # drills stand in solid work here
                continue
            p, q = np.array(s.bounding_box()), np.array(a.bounding_box())
            pairs.append((float(np.linalg.norm(np.maximum(0, np.maximum(p[:3] - q[3:], q[:3] - p[3:])))), n, name, s, a))
    for far, n, name, s, a in sorted(pairs, key=lambda q: q[0]):          # nearest boxes first; the rest is further away than the gap found
        if far >= best[0]:
            break
        g = s.min_gap(a, best[0])
        if g < best[0]:
            best = (g, n, name)
    return best, hit


def check():
    import manifold3d as m3
    from .meshfit import meshes
    base = [q for q in M.scene() if not q[0].startswith(("cable", "tool_"))]
    tools = M.standard_tools()
    solid = meshes(base + [(n, p, A, "") for n, p, A in tools])
    rows = []
    for job, cut, t, x, z, work, extra in cuts():
        k = M.STATIONS.index(t)
        r, zt = M.tip(t)
        long = LONGER.get(cut, 0.0)
        at = (x + r, 0, z - zt + long)
        best, hit = place(solid, base, [(n, n, A) for n, _, A in tools], k, at, surroundings(m3, work, extra), long, t in (5, 6))
        rows.append({"job": job, "cut": cut, "tool": f"T{t}", "x_axis": round(at[0], 1), "x_tip_slide": round(at[0] - M.P["tip_r"], 1), "z_plane": round(at[2], 1),
                     "gap_mm": round(best[0], 1), "between": list(best[1:]), "in_work_mm3": round(hit, 1)})
    return rows


def check_swaps(stick=35.0, only=()):
    """Every swap part (or those with the ids `only`) of params/tools.yaml in its station at its deepest cut, with the work `stick` out of the jaws; and the shortest work (whole mm) that keeps CLEAR."""
    import manifold3d as m3
    from .meshfit import meshes
    base, swaps = [q for q in M.scene() if not q[0].startswith(("cable", "tool_"))], [q for q in load("tools")["swaps"] if not only or q["id"] in only]
    sets = {q["id"]: M.standard_tools(q["id"]) for q in swaps}
    own = {}                                   # mesh name of a body: the standard tools once, each swap part by itself
    for q in swaps:
        s = M.station(q["id"]) + 1
        for n, p, A in sets[q["id"]]:
            m = f"{n}_{q['num']}" if n.split("_")[1] == str(s) else n
            if m not in own:
                p.name, own[m] = m, (m, p, A, "")
    solid = meshes(base + list(own.values()))
    rows = []
    for q in swaps:
        k = M.station(q["id"])
        tools = [(n, f"{n}_{q['num']}" if n.split("_")[1] == str(k + 1) else n, A) for n, _, A in sets[q["id"]]]
        r, zt = M.tip(q["id"])

        def at_stick(p):
            what, x, z, work = swap_cut(q, p)
            at = (x + r, 0, z - zt)
            best, hit = place(solid, base, tools, k, at, surroundings(m3, work, ""), 0.0, q["kind"] in ("drill", "centre"))
            return what, at, best, hit
        what, at, best, hit = at_stick(stick)
        near = at_stick(0)[2]
        lo, hi = 0, int(stick) + (0 if best[0] >= CLEAR else 10) if near[0] < CLEAR else 0          # the gaps along the spindle only grow with the length that stands out
        while hi - lo > 1:
            mid = (lo + hi) // 2
            lo, hi = (lo, mid) if at_stick(mid)[2][0] >= CLEAR else (mid, hi)
        near = at_stick(max(0, hi - 1))[2] if hi else near
        rows.append({"part": q["id"], "tool": f"T{q['t']}", "cut": what, "x_tip_slide": round(at[0] - M.P["tip_r"], 1), "z_plane": round(at[2], 1), "gap_mm": round(best[0], 1),
                     "between": list(best[1:]), "in_work_mm3": round(hit, 2), "shortest_work_mm": hi, "then_limited_by": list(near[1:])})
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
    """Render of one of the cuts (its name, or the id of a swap part) with the work cut open: chuck, work and the turret's front at the tool's deepest point."""
    from intuilathe.sclib import Part
    from intuilathe.scene import spindle_parts
    swap = next((q for q in load("tools")["swaps"] if q["id"] == k), None)
    if swap:
        (_, x, z, work), t = swap_cut(swap, 35.0), swap["t"]
    else:
        _, _, t, x, z, work, _ = next(q for q in cuts() if q[1] == k)
    r, zt = M.tip(k if swap else t)
    at = (x + r, 0, z - zt)
    turn = M.compose(M.mat(None, at), M.mat(M.rotz(-45.0 * (M.station(k) if swap else M.STATIONS.index(t)))))
    parts = [(n, p, M.compose(turn, A), "") for n, p, A in M.standard_tools(k if swap else None)]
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
elif __name__ == "__main__" and sys.argv[1:2] == ["swaps"]:
    f = Path(__file__).parent / "reach.json"
    new = {q["part"]: q for q in check_swaps(only=sys.argv[2:])}
    done = json.loads(f.read_text())
    old = {q["part"]: q for q in done["swaps"]}
    done["swaps"] = [{**old, **new}[q["id"]] for q in load("tools")["swaps"] if q["id"] in {**old, **new}]
    f.write_text(json.dumps(done, indent=1) + "\n")
    print("\n".join(json.dumps(q) for q in new.values()))
elif __name__ == "__main__":
    rows, (r, out) = check(), swing()
    for q in rows:
        print(f"{q['job']} {q['cut']:36s} {q['tool']}  slide {q['x_tip_slide']:6.1f}  z {q['z_plane']:6.1f}  gap {q['gap_mm']:5.1f} {'/'.join(q['between']):34s} inside work {q['in_work_mm3']}")
    swaps = check_swaps()
    for q in swaps:
        print(f"{q['part']:14s} {q['cut']:34s} slide {q['x_tip_slide']:6.1f}  gap {q['gap_mm']:5.1f} {'/'.join(q['between']):30s} inside work {q['in_work_mm3']}  shortest work {q['shortest_work_mm']} ({'/'.join(q['then_limited_by'])})")
    print("radius while turning", r, " longest tool in front of the disc", out)
    (Path(__file__).parent / "reach.json").write_text(json.dumps({"cuts": rows, "swaps": swaps, "swing_radius": r, "longest": out}, indent=1) + "\n")
