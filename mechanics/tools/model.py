"""Detailed models of the standard tools, built only from params/tools.yaml.

`tool_parts(t)` gives [(body, Part)] in the tool frame of params/tools.yaml: cutting corner at the
origin, shank to -y, z up out of the cutting face. The bodies "Holder" and "Insert" are the ones
IntuiCAM's 3D playback looks for; "Screw", "Sleeve" and "Chuck" complete the picture.
"""
from __future__ import annotations

import math

import numpy as np

from intuilathe.params import load
from intuilathe.sclib import Part, _r

STEEL, GOLD, CARBIDE, DARK, HSS = "#4a5057", "#d4a017", "#8a8f98", "#24272b", "#b9bec4"
X, Y, Z = [1, 0, 0], [0, 1, 0], [0, 0, 1]
# ISO 1832: shape angle, inscribed circle, thickness, clearance (7 deg = C) and screw hole (assumed)
INSERTS = {"CCMT060204": (80, 6.35, 2.38, 0.4, 2.8), "CCMT09T304": (80, 9.525, 3.97, 0.4, 4.4), "DCMT070204": (55, 6.35, 2.38, 0.4, 2.8)}


def spec():
    return load("tools")


def tool(t):
    """Tool in place t (its number), or any tool or swap part by its id."""
    if isinstance(t, str):
        return next(q for q in every_tool() if q["id"] == t)
    return next(q for q in spec()["tools"] if q["t"] == t)


def every_tool():
    return spec()["tools"] + spec()["swaps"]


def _ext(p, pts, z_top, depth, op="join", taper=0.0, round_=(), tilt=0.0):
    """Outline pts (x, y) extruded down from z_top; round_ = [(corner index, radius)]; taper > 0 narrows downwards.
    tilt (deg) turns the whole feature about the line x = z = 0, wall side down (radial rake of a boring bar)."""
    u, n = _tilted(tilt)
    name = p._sketch(list(n * z_top), list(u), Y)
    p.raw("sketch.line", {"points": [list(map(float, q)) for q in pts], "closed": True})
    n = len(pts)
    for i, r in round_:
        p.raw("sketch.fillet", {"a": f"l{(i - 1) % n + 1}", "b": f"l{i + 1}", "radius": r})
    p.raw("sketch.finish", {})
    q = {"sketch": name, "distance": depth, "direction": "negative"}
    if taper:
        q["taper"] = f"{-taper} deg"
    q.update(p._op(op))
    p.raw("solid.extrude", q)


def _tilted(deg):
    """Directions of the tool's x and z after a turn by deg about y."""
    a = math.radians(deg)
    return np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])


def rhombic(code, kapr):
    """ISO 1832 rhombic insert outline with its corner touching x = 0 and y = 0: sharp corners, centre, data."""
    e, ic, s, r, hole = INSERTS[code]
    side = ic / math.sin(math.radians(e))
    a0 = math.radians(180 - kapr - e)                 # minor edge below +x, ISO 3002-1 kr' = 180 - kr - er
    a1 = a0 + math.radians(e)
    u, v = np.array([math.cos(a0), -math.sin(a0)]), np.array([math.cos(a1), -math.sin(a1)])
    bis = (u + v) / np.linalg.norm(u + v)
    p0 = np.array([r, -r]) - bis * r / math.sin(math.radians(e / 2))      # nose centre at (r, -r)
    pts = [p0, p0 + side * u, p0 + side * (u + v), p0 + side * v]
    return pts, p0 + side * (u + v) / 2, (e, ic, s, r, hole)


def _screw(c, d1, s, head, tilt=0.0):
    u, n = _tilted(tilt)
    at = lambda z: list(u * c[0] + n * z + [0, c[1], 0])
    p = Part("Screw", kind="bought", color=DARK)
    p.cone(at(-0.35), -n, head, d1 * 0.8, (head - d1 * 0.8) / 2)
    p.cyl(at(-0.5), -n, d1 * 0.8, s + 3)
    p.hexagon(at(-1.6), list(u), Y, head * 0.42, 2.5)
    return p


def _insert(code, kapr, tilt=0.0):
    pts, c, (e, ic, s, r, hole) = rhombic(code, kapr)
    p = Part("Insert", kind="bought", color=GOLD)
    u, n = _tilted(tilt)
    _ext(p, pts, 0, s, taper=7, round_=[(i, r) for i in range(4)], tilt=tilt)
    p.cyl(list(u * c[0] + n + [0, c[1], 0]), -n, hole, s + 2, "cut")
    p.cone(list(u * c[0] + n * 0.01 + [0, c[1], 0]), -n, hole * 1.35, hole, hole * 0.175, "cut")
    return p, pts, c, s, hole


def turning_head(q):
    """Plan of the head behind the insert, tip at the origin."""
    pts = rhombic(q["insert"], q["kapr"])[0]
    b, f, l2 = q["b"], q["f"], q["head_l"]
    g = 0.35                                            # the insert stands this far proud of the seat (assumed)
    if q["kapr"] < 90:                                  # neutral: the head is a wedge that follows both edges out to the sides of the shank
        c = np.array(pts[0]) - [0, g / math.sin(math.radians(INSERTS[q["insert"]][0] / 2))]
        k = math.tan(math.radians(q["kapr"]))
        return [tuple(c), (f, c[1] - k * (f - c[0])), (f, -l2 - 3), (f - b, -l2 - 3), (f - b, c[1] - k * (c[0] - f + b))], None
    a0 = math.radians(180 - q["kapr"] - INSERTS[q["insert"]][0])
    p0, major = np.array(pts[0]), math.radians(q["kapr"] - 90)
    front = lambda x: p0[1] - g / math.cos(a0) - math.tan(a0) * (x - p0[0])
    left = lambda y: p0[0] + g - (p0[1] - y) * -math.tan(major)
    head = [(g, front(g)), (f, front(f)), (f, -l2), (f - b, -l2), (left(-l2 * 0.75), -l2 * 0.75)]
    return [w for i, w in enumerate(head) if i == 0 or math.dist(w, head[i - 1]) > 0.2], front


def turning(q):
    ins, pts, c, s, hole = _insert(q["insert"], q["kapr"])
    b, h, f, l2, l1 = q["b"], q["h"], q["f"], q["head_l"], spec()["holding"]["outside"]["cut_to"]
    p = Part("Holder", kind="bought", color=STEEL)
    a0 = math.radians(180 - q["kapr"] - INSERTS[q["insert"]][0])
    head, front = turning_head(q)
    _ext(p, head, -0.0, h, taper=0)
    p.box([f - b, -l1, -h], [f, -l2 + (1 if front else -2), 0])
    # clearance under the cutting edges: 7 deg, below the insert seat
    t7 = math.tan(math.radians(7))
    p.prism([-30, 0, 0], Y, Z, [(front(0) + 3, 0.5), (front(0) + 3, -h - 1), (front(0) - (h + 1) * t7, -h - 1), (front(0) + 0.5 * t7, 0.5)], 30 + f + 1, op="cut") if front and a0 < 0.3 else None
    _ext(p, pts, 0.5, s + 0.5, "cut")                  # insert pocket
    p.cyl([c[0], c[1], 0], [0, 0, -1], hole * 0.8, h - 1, "cut")
    return [("Holder", p), ("Insert", ins), ("Screw", _screw(c, hole, s, hole * 1.3))]


def parting(q):
    b, h, f, l2, w, reach = q["b"], q["h"], q["f"], q["head_l"], q["width"], q["reach"]
    l1, x0 = spec()["holding"]["outside"]["cut_to"], (q["width"] - q["blade_t"]) / 2
    up, dn, li, hi = q["head_up"], q["head_down"], q["insert_l"], q["insert_h"]
    p = Part("Holder", kind="bought", color=STEEL)
    # side view on the blade: lower jaw under the insert, upper jaw 2 mm behind the edge
    blade = [(-0.6, -hi + 0.4), (-2.5, -h - dn + 4), (-6, -h - dn), (-reach - 3, -h - dn), (-reach - 3, up), (-9, up), (-2.2, 1.2), (-2.2, -hi + 0.4)]
    p.prism([x0, 0, 0], Y, Z, blade, q["blade_t"])
    p.box([x0, -l2, -h - dn], [f, -reach, up])
    p.box([f - b, -l1, -h], [f, -l2 + 1, 0])
    _ext(p, [(f - 7, -reach + 1), (f + 1, -reach + 1), (f + 1, -reach - 7)], up + 1, h + dn + up + 2, "cut")   # far corner bevelled
    p.box([-1, -li, -hi], [w + 1, 1, 0.02], "cut")                                                             # insert seat
    p.box([-1, -l2 + 5, -1.6], [f + 1, -li + 0.5, -0.6], "cut")                                                 # clamping slit
    sx, sy = f / 2 + 1, -reach - 9
    p.cyl([sx, sy, up + 1], [0, 0, -1], 8.6, 4.5, "cut")
    p.cyl([sx, sy, up], [0, 0, -1], 5.2, h, "cut")
    sc = Part("Screw", kind="bought", color=DARK)
    sc.cyl([sx, sy, up - 3.4 + 3.2], [0, 0, -1], 8.4, 3.6)
    sc.cyl([sx, sy, up - 3], [0, 0, -1], 5, h - 4)
    sc.hexagon([sx, sy, up - 2.4], X, Y, 4, 3)
    i = Part("Insert", kind="bought", color=GOLD)
    r = q["corner_r"]
    _ext(i, [(0, 0), (w, 0), (w - 0.25, -li + 0.1), (0.25, -li + 0.1)], 0, hi, round_=[(0, r), (1, r)])
    i.prism([-1, 0, 0], Y, Z, [(0.5, -0.0), (0.5, -hi - 1), (-(hi + 1) * math.tan(math.radians(7)), -hi - 1), (0, 0)], w + 2, op="cut")
    i.cyl([-1, -2.6, 1.9], X, 4.4, w + 2, "cut")       # chip groove
    return [("Holder", p), ("Insert", i), ("Screw", sc)]


def thread_outline(q):
    """16ER lay-down triangle whose corner carries a 60 deg point at the origin, edge_x from the left side."""
    ex, ey, side, k = q["edge_x"], q["edge_y"], q["insert_ic"] * math.sqrt(3), math.tan(math.radians(30))
    p0 = np.array([-ex, -ey + ex * k])
    x = ey / (1 / k - k)
    return [(0, 0), (x, -x / k), tuple(p0 + side * np.array([math.cos(math.radians(30)), -0.5])), tuple(p0 + [0, -side]), (-ex, -ex / k)], p0 + np.array([q["insert_ic"] / 2, -side / 2])


def threading_head(q):
    f, l2, k = q["f"], q["head_l"], math.tan(math.radians(30))
    fr = lambda x: -q["edge_y"] - 0.8 - k * x
    return [(-1.2, -3.2), (0.6, -3.2), (0.9, fr(0.9)), (f - 1, fr(f - 1)), (f, fr(f - 1) - 1), (f, -l2), (f - q["b"], -l2), (-1.2, -l2 + 5.2)]


def threading(q):
    b, h, f, l2, l1 = q["b"], q["h"], q["f"], q["head_l"], spec()["holding"]["outside"]["cut_to"]
    pts, c = thread_outline(q)
    s = q["insert_s"]
    p = Part("Holder", kind="bought", color=STEEL)
    _ext(p, threading_head(q), 0, h)
    p.box([f - b, -l1, -h], [f, -l2 + 1, 0])
    _ext(p, pts, 0.5, s + 0.5, "cut")
    p.cyl([c[0], c[1], 0], [0, 0, -1], 3.2, h - 1, "cut")
    i = Part("Insert", kind="bought", color=GOLD)
    _ext(i, pts, 0, s, round_=[(0, 0.08)])
    i.cyl([c[0], c[1], 1], [0, 0, -1], 4.0, s + 2, "cut")
    return [("Holder", p), ("Insert", i), ("Screw", _screw(c, 4.0, s, 5.4))]


def sleeve(axis_x, front, kind="sleeve"):
    """Split sleeve round the axis x = axis_x, its collar face `front` behind the tip."""
    q = spec()["holding"][kind]
    p = Part("Sleeve", kind="bought", color="#6f7780")
    dn = [0, -1, 0]
    p.cyl([axis_x, -front, 0], dn, q["collar_d"], q["collar_l"])
    p.cyl([axis_x, -front - q["collar_l"] + 0.5, 0], dn, q["od"], q["in_disc"] + 0.5)
    p.cyl([axis_x, -front + 1, 0], dn, q["bore"], q["in_disc"] + q["collar_l"] + 2, "cut")
    p.box([axis_x, -front - q["collar_l"] - q["in_disc"] - 1, -q["slit"] / 2], [axis_x + 20, -front + 1, q["slit"] / 2], "cut")
    return ("Sleeve", p)


def bush(axis_x, front, d):
    """Slit bush that brings a bar of diameter d up to the 8 mm of the sleeve; its collar rests on the sleeve."""
    q = spec()["holding"]["bush"]
    p = Part("Bush", kind="machined", color="#a88b5a")
    dn = [0, -1, 0]
    p.cyl([axis_x, -front + q["collar_l"], 0], dn, q["collar_d"], q["collar_l"])
    p.cyl([axis_x, -front + 0.5, 0], dn, q["od"], q["len"] + 0.5)
    p.cyl([axis_x, -front + q["collar_l"] + 1, 0], dn, d, q["len"] + 4, "cut")
    p.box([axis_x, -front - q["len"] - 1, -q["slit"] / 2], [axis_x + 10, -front + q["collar_l"] + 1, q["slit"] / 2], "cut")
    return ("Bush", p)


def boring(q):
    t = q["tilt"]
    ins, pts, c, s, hole = _insert(q["insert"], q["kapr"], t)
    d, f, l1 = q["d"], q["f"], q["out"] + sum(spec()["holding"]["sleeve"][k] for k in ("collar_l", "in_disc"))
    p = Part("Holder", kind="bought", color=STEEL)
    p.cyl([f, -0.8, 0], [0, -1, 0], d, l1 - 0.8)
    # head: a stub beside the bar, still inside the smallest bore, that carries the insert out to the wall
    (cx, dh), sh = q["head_c"], q["head_s"]
    p.cyl([cx, -sh[0], 0], [0, -1, 0], dh, sh[1] - sh[0])
    u, n = _tilted(t)
    _ext(p, [(-3, 1), (d + 4, 1), (d + 4, -7.4), (-3, -7.4)], 6, 6, "cut", tilt=t)     # chip gullet over the insert
    o = u * -3 - [0, 7.35, 0]
    p.prism(list(o), Y, list(n), [(0, 0), (0, 6), (-5.5, 6), (-3, 1.5)], d + 7, op="cut")
    p.box([f - 6, -l1 - 1, q["flat"] - d / 2], [f + 6, -q["head_l"], 6], "cut")
    _ext(p, pts, 0.5, s + 0.5, "cut", tilt=t)
    p.cyl(list(u * c[0] + [0, c[1], 0]), -n, hole * 0.8, 6, "cut")
    p.cyl([f + 2.0, -10.3, 0], [0, -1, 0], 1.4, l1, "cut")   # through coolant, clear of the screw
    return [("Holder", p), ("Insert", ins), ("Screw", _screw(c, hole, s - 1.6, hole * 1.3, t)), sleeve(f, q["out"])]


def threading_in(q):
    """Solid carbide bar: blank, neck, half cut away in front, one tooth: a 60 deg one for threads, a square one for grooves."""
    d, f, l1, (n0, n1), gl = q["d"], q["f"], q["total_l"], q["neck"], q["gullet"]
    p = Part("Holder", kind="bought", color=CARBIDE)
    p.cyl([f, -q["reach"] - d / 4, 0], [0, -1, 0], d, l1 - q["reach"] - d / 4)
    p.cyl([(n0 + n1) / 2, 0, 0], [0, -1, 0], n1 - n0, q["reach"] + d / 4 + 1)
    p.box([-1, -gl, 0], [d + 2, 1, d], "cut")
    p.prism([-1, 0, 0], Y, Z, [(-gl, 0), (-gl, d), (-gl - 0.45 * d, d)], d + 3, op="cut")
    k = math.tan(math.radians(30))
    i = Part("Insert", kind="bought", color=GOLD)
    w, z, y0 = q["tooth"] + 0.075 * d, q["edge_z"], -q["edge_y"]
    back = w + 0.15 * d
    if q["kind"] == "grooving_in":
        a, c = q["width"], q["corner_r"]
        _ext(i, [(0, y0), (back, y0), (back, y0 - a), (0, y0 - a)], 0, z, round_=[(0, c), (3, c)])
    else:
        _ext(i, [(0, y0), (w, y0 + w * k), (back, y0 + w * k), (back, y0 - w * k), (w, y0 - w * k)], 0, z, round_=[(0, min(0.08, 0.1 * q["pitch"][0]))])
    # the flank under the edge must clear the wall of the smallest bore
    rl = math.tan(math.radians(q["relief"]))
    i.prism([-2, 1, 0], X, Z, [(2, 0), (2 + 2 * z * rl, -2 * z), (0, -2 * z), (0, 0)], 8, op="cut")
    out = [("Holder", p), ("Insert", i), sleeve(f, q["out"])]
    return out + ([bush(f, q["out"], d)] if d < 8 else [])


def threading_bar(q):
    """Bar for laydown inserts (16IR): the outside insert mirrored, tooth to the wall, its short side to the front."""
    d, dn, f, ex, s = q["d"], q["d_neck"], q["f"], q["edge_x"], q["insert_s"]
    l1, t = q["out"] + sum(spec()["holding"]["sleeve16"][k] for k in ("collar_l", "in_disc")), q["tilt"]
    pts, c = thread_outline(q)
    pts, c = [(-y, -x - ex) for x, y in pts], (-c[1], -c[0] - ex)            # front side of the insert at y = 0
    u, n = _tilted(t)
    p = Part("Holder", kind="bought", color=STEEL)
    p.cyl([f, -0.7, 0], [0, -1, 0], dn, q["reach"] + 1)
    p.cyl([f, -q["reach"], 0], [0, -1, 0], d, l1 - q["reach"])
    _ext(p, [(-3, 1), (d + 6, 1), (d + 6, -14), (-3, -14)], 9, 9, "cut", tilt=t)      # chip gullet over the insert
    p.prism(list(u * -3 - [0, 13.95, 0]), Y, list(n), [(0, 0), (0, 9), (-9, 9), (-5, 1.5)], d + 9, op="cut")
    _ext(p, pts, 0.5, s + 0.5, "cut", tilt=t)
    p.cyl(list(u * c[0] + [0, c[1], 0]), -n, 3.2, 6, "cut")
    i = Part("Insert", kind="bought", color=GOLD)
    far = max(range(len(pts)), key=lambda k: pts[k][0])
    _ext(i, pts, 0, s, round_=[(0, 0.08), (far, 1.2)], tilt=t)
    rl, x1 = math.tan(math.radians(q["relief"])), pts[far][0] - 0.73 * 1.2     # both ends lean in to clear the bore
    for a, side in ((0.0, 1), (x1, -1)):
        i.prism([0, 3, 0], list(u), list(n), [(a - side * 3, 0), (a, 0), (a + side * 2 * s * rl, -2 * s), (a - side * 3, -2 * s)], 25, op="cut")
    i.cyl(list(u * c[0] + n + [0, c[1], 0]), -n, 4.0, s + 2, "cut")
    return [("Holder", p), ("Insert", i), ("Screw", _screw(c, 4.0, s - 1.5, 5.4, t)), sleeve(f, q["out"], "sleeve16")]


def centre(q):
    d, dp, l = q["d_shank"], q["d_pilot"], q["total_l"]
    p = Part("Insert", kind="bought", color=HSS)
    tip = dp / 2 / math.tan(math.radians(59))
    cone = (d - dp) / 2 / math.tan(math.radians(30))
    a = tip + q["pilot_l"]
    prof = [(0, 0), (dp / 2, -tip), (dp / 2, -a), (d / 2, -a - cone)]
    prof += [(x, -l - y) for x, y in reversed(prof)]
    p.revolve([0, 0, 0], X, Y, [("line", prof + [(0, 0)])], [0, 0, 0], Y)
    for end in (0, 1):                                  # two straight flutes a side, turned 180 deg
        for sgn in (1, -1):
            y0, y1 = (1, -a - cone - 3) if end == 0 else (-l - 1, -l + a + cone + 3)
            lo = [0.25, min(y0, y1), 0.0] if sgn > 0 else [-d, min(y0, y1), -d]
            hi = [d, max(y0, y1), d] if sgn > 0 else [-0.25, max(y0, y1), 0.0]
            p.box(lo, hi, "cut")
    out = [("Insert", p), sleeve(0, q["out"])]
    return out + ([bush(0, q["out"], d)] if d < 8 else [])


def drill(q):
    d, l, out = q["d"], q["total_l"], q["out"]
    c = spec()["holding"]["chuck"]
    p = Part("Insert", kind="bought", color=HSS)
    tip = d / 2 / math.tan(math.radians(q["point"] / 2))
    p.revolve([0, 0, 0], X, Y, [("line", [(0, 0), (d / 2, -tip), (d / 2, -l + 0.5), (d / 2 - 0.5, -l), (0, -l), (0, 0)])], [0, 0, 0], Y)
    # two flutes: round grooves on a 30 deg helix, web 0.18 d (assumed)
    pitch = math.pi * d / math.tan(math.radians(30))
    fr = 0.32 * d
    for k in (0, 180):
        co = {"axis": {"origin": [0, 3.0, 0], "dir": [0, -1, 0]}, "diameter": 2 * (0.09 * d + fr), "pitch": pitch, "height": q["flute_l"] + 2,
              "section": "circular", "section_size": 2 * fr, "start_angle": k}
        co.update(p._op("cut"))
        p.raw("solid.coil", co)
    h = Part("Holder", kind="bought", color="#59616a")
    dn = [0, -1, 0]
    h.cone([0, -out, 0], dn, c["nut_d"] - 4, c["nut_d"], 2)
    h.cyl([0, -out - 1.99, 0], dn, c["nut_d"], c["nut_l"] - 2)
    h.cyl([0, -out - c["nut_l"] - 0.01, 0], dn, c["body_d"] - 1.5, 1.6)
    h.cyl([0, -out - c["nut_l"] - 1.5, 0], dn, c["body_d"], c["nose_l"] - c["nut_l"] - 1.5)
    h.cyl([0, -out - c["nose_l"] + 0.5, 0], dn, c["shank_d"], c["in_disc"] + 0.5)
    h.cyl([0, -out + 1, 0], dn, d, l - out + 2, "cut")
    h.cone([0, -out + 0.01, 0], dn, 20, d, 3, "cut")
    for k in range(6):                                  # spanner grooves of the nut
        a = math.radians(60 * k)
        u = np.array([math.cos(a), 0, math.sin(a)])
        h.cyl(list(u * (c["nut_d"] / 2 + 1.2) + [0, -out - 4, 0]), dn, 6, c["nut_l"] - 7, "cut")
    col = Part("Collet", kind="bought", color="#c9ced3")
    col.cyl([0, -out + 0.6, 0], dn, 15, 3.2)
    col.cyl([0, -out + 1, 0], dn, d, 6, "cut")
    for k in range(4):                                  # collet slits
        a = math.radians(45 * k)
        u, v = [math.cos(a), 0, math.sin(a)], [math.sin(a), 0, -math.cos(a)]
        col.prism([0, -out + 1, 0], u, v, [(-9, -0.3), (9, -0.3), (9, 0.3), (-9, 0.3)], -2.4 if np.cross(u, v)[1] > 0 else 2.4, op="cut")
    return [("Holder", h), ("Insert", p), ("Collet", col)]


def stop(q):
    """Bar stop: a screw with a locknut through the end of a plain bar, head to the chuck. The bar is pulled out against the head; its face is x = 0, its axis head_d / 2 behind the tip."""
    from intuilathe.params import load
    s, n = load("tools")["holding"]["stop_screw"], load("tools")["holding"]["stop_nut"]
    b, h, f, y, z = q["b"], q["h"], q["f"], -s["head_d"] / 2, -q["h"] / 2
    p = Part("Holder", kind="machined", color=STEEL)
    p.box([f - b, -spec()["holding"]["outside"]["cut_to"], -h], [f, 0, 0])
    p.cyl([f - b - 1, y, z], X, s["core"], b + 2, "cut")
    k = Part("Screw", kind="bought", color=DARK)
    k.cyl([0, y, z], X, s["head_d"], s["head_h"]), k.cyl([s["head_h"] - 0.5, y, z], X, s["core"], s["l"] + 0.5)
    k.hexagon([-0.01, y, z], Y, Z, s["key"], s["key_deep"])
    m = Part("Nut", kind="bought", color="#c9ced3")
    m.hexagon([f - b - n["h"] - 0.05, y, z], Y, Z, n["af"], n["h"], op="join")
    m.cyl([f - b - n["h"] - 1, y, z], X, s["core"], n["h"] + 2, "cut")
    return [("Holder", p), ("Screw", k), ("Nut", m)]


KINDS = {"stop": stop, "turning": turning, "parting": parting, "threading": threading, "boring": boring,
         "threading_in": threading_in, "grooving_in": threading_in, "threading_bar": threading_bar, "centre": centre, "drill": drill}


def tool_parts(t):
    q = t if isinstance(t, dict) else tool(t)
    return KINDS[q["kind"]](q)
