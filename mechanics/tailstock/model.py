"""The movable tailstock as CAD bodies. Data: params/tailstock.yaml.

python3 -m tailstock.model            pictures: tailstock.png, section.png, apart.png, sizes.png, scale.png
A stack of laser-cut plates slides on a dovetail rail; a loose jaw with two levers clamps it. The quill lies on the two edges of a
slotted tube, held down by two sprung plugs. A knob drives it; its bearing ring stands on springs, so the thrust follows the work.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
from shapely.geometry import Point, Polygon, box

from intuilathe import scene as S
from intuilathe.params import load
from intuilathe.sclib import Part, compose, mat

P = load("tailstock")
HERE = Path(__file__).parent
Y_FACE = -151.0                               # bed face, as design/concept.py (tests compare)
K = math.sqrt(0.5)
DOWN = np.array([-K, -K, 0.0])                # straight down in the installed machine
RAIL_TOP = Y_FACE + P["rail"]["gap"] + P["rail"]["h"]
S6, S8, S5 = (P["bought"][k] for k in ("rail_screw", "tie_screw", "thrust_screw"))
LENGTH = sum(P["body"]["plates"])
GREEN, STEEL, DARK, BRASS, BRIGHT = "#557a55", "#8d959c", "#23272a", "#c7a04a", "#c4c9cd"


def part(name, color, kind="machined"):
    return Part(name, kind=kind, color=color)


def tube(p, z0, z1, od, id_=0.0, op="join"):
    p.cyl([0, 0, z0], [0, 0, 1], od, z1 - z0, op=op)
    if id_:
        p.cyl([0, 0, z0 - 0.5], [0, 0, 1], id_, z1 - z0 + 1, op="cut")


def ring_poly(p, g, z0, z1):
    p.prism([0, 0, z0], [1, 0, 0], [0, 1, 0], [tuple(c) for c in list(g.exterior.coords)[:-1]], z1 - z0)


def spin(p, pts, z=0.0, op="join"):
    """Body of revolution about the spindle axis from its half section [(radius, z), ...]."""
    p.revolve([0, 0, z], [1, 0, 0], [0, 0, 1], [("line", [*pts, pts[0]])], [0, 0, 0], [0, 0, 1], op=op)


def hex_socket(p, top, inward, af, depth):
    """Hexagon socket cut from `top` in the direction `inward`."""
    w = np.array(inward, float)
    u = np.cross(w, [0, 0, 1.0]) if abs(w[2]) < 0.9 else np.array([1.0, 0, 0])
    u /= np.linalg.norm(u)
    p.hexagon(list(np.array(top, float) - w * 0.01), list(u), list(np.cross(w, u)), af, depth + 0.01)


def socket_screw(p, seat, d, axis, l, size):
    """Cap screw ISO 4762: `seat` under the head, `axis` from there towards the thread."""
    a, h = np.array(axis, float), size
    p.cyl(seat, list(a), d, l), p.cyl(list(np.array(seat, float) - a * h["k"]), list(a), h["head"], h["k"])
    hex_socket(p, np.array(seat, float) - a * h["k"], a, h["af"], h["t"])


def spring_at(p, De, Di, t, height, base, axis, up):
    """One disc spring DIN EN 16983 pressed to `height`, a cone standing on `base` along `axis`."""
    w, o, c = np.array(axis, float), np.array(base, float), height - t
    u = np.array([1.0, 0, 0]) if abs(w[2]) > 0.9 else np.array([0, 0, 1.0])
    a, b = (0.0, c) if up else (c, 0.0)                          # height of the outer and of the inner edge
    q = [(De / 2, a), (De / 2, a + t), (Di / 2, b + t), (Di / 2, b)]
    p.revolve(list(o), list(u), list(w), [("line", [*q, q[0]])], list(o), list(w))


def rail_section():
    """Dovetail: a land, a flank of 45 deg, a neck."""
    (a, b), t, l, f, h = P["rail"]["x"], RAIL_TOP, P["rail"]["land"], P["rail"]["flank"], P["rail"]["h"]
    return [(a, t), (a, t - l), (a + f, t - l - f), (a + f, t - h), (b - f, t - h), (b - f, t - l - f), (b, t - l), (b, t)]


def rail():
    """Parts that stay on the bed, machine frame."""
    q = part("ts_rail", BRIGHT)
    (z0, z1), g = P["rail"]["z"], P["rail"]["gap"]
    q.prism([0, 0, z0], [1, 0, 0], [0, 1, 0], rail_section(), z1 - z0)
    pads, bars = part("ts_pads", STEEL), part("ts_bars", "#4d555c")
    screws, x = part("ts_rail_screws", DARK, "bought"), sum(P["rail"]["x"]) / 2
    for z in P["pads"]["z"]:
        l = P["pads"]["l"] / 2
        pads.box([P["pads"]["x"][0], Y_FACE, z - l], [P["pads"]["x"][1], Y_FACE + g, z + l])
        pads.cyl([x, Y_FACE - 1, z], [0, 1, 0], 6.6, g + 2, op="cut")
        q.cyl([x, RAIL_TOP - 8, z], [0, 1, 0], 11, 9, op="cut"), q.cyl([x, Y_FACE, z], [0, 1, 0], 6.6, 30, op="cut")
        socket_screw(screws, [x, RAIL_TOP - 8, z], 5.95, [0, -1, 0], S6["l"], S6)
    stops = part("ts_stops", DARK, "bought")
    (a, b) = P["travel"]["front"]
    for z in (a - 4.0, b + LENGTH + 4.0):                       # beside the line of the rail screws
        stops.cyl([x + 12, RAIL_TOP - 8, z], [0, 1, 0], 6, 14)
        q.cyl([x + 12, RAIL_TOP - 8, z], [0, 1, 0], 6, 9, op="cut")
    (xa, xb), t = P["bar"]["x"], P["bar"]["t"]
    y = Y_FACE - 5.0 - 0.3
    for z0, z1 in P["bar"]["z"]:
        bars.box([xa, y - t, z0], [xb, y, z1])
        for z in P["pads"]["z"]:
            if z0 < z < z1:
                bars.cyl([x, y - t - 1, z], [0, 1, 0], S6["d"], t + 2, op="cut")
    return [(q.name, q, None, "tailstock") for q in (q, pads, screws, stops, bars, scale())]


SEGMENTS = {"0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd", "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg"}


def scale_marks():
    """The scale on the rail as rectangles (x0, x1, z0, z1): a line per mm over the travel, 1, 5 and 10 mm in three lengths, and the numbers.
    The operator looks at the rail from below (-x), the spindle on the left: digits stand on their -x side and run along +z."""
    q, (a, b) = P["scale"], P["travel"]["front"]
    x0, w, h, s = q["x"], q["w"], q["digit"], q["stroke"]
    b_, out, texts = h * 0.55, [], []
    for z in range(round(a), round(b) + 1):
        l = q["line"][2 if z % 10 == 0 else 1 if z % 5 == 0 else 0]
        out.append((x0, x0 + l, z - w / 2, z + w / 2))
        if z % 10 == 0:
            texts.append((str(z), z - 1.0 - 3 * b_ - 2 * q["gap"], x0 + q["line"][1] + 1.0))
    for text, z, x in texts:                                      # above the short lines, up to 1 mm in front of the long one
        for i, c in enumerate(text):
            u = z + i * (b_ + q["gap"])
            box_ = {"a": (h - s, h, 0, b_), "g": (h / 2 - s / 2, h / 2 + s / 2, 0, b_), "d": (0, s, 0, b_), "f": (h / 2, h, 0, s), "b": (h / 2, h, b_ - s, b_), "e": (0, h / 2, 0, s), "c": (0, h / 2, b_ - s, b_)}
            out += [(x + p, x + r, u + v, u + t) for p, r, v, t in (box_[k] for k in SEGMENTS[c])]
    return out


def scale():
    """The engraving, drawn as 0.02 mm of paint on the rail. One body: hairlines of 0.02 mm join the marks, slits as wide open the closed digits."""
    from shapely.ops import unary_union
    q, w, (a, b), x0 = part("ts_scale", DARK), 0.02, P["travel"]["front"], P["scale"]["x"]
    marks = scale_marks()
    digits = [m for m in marks if m[0] > x0]
    foot = min(m[0] for m in digits)
    lines = [box(x0, a, x0 + w, b)]
    for z in range(math.ceil(a / 10) * 10, int(b) + 1, 10):               # along the foot of each number to its line
        lines.append(box(foot, min(m[2] for m in digits if z - 10 < m[2] < z), foot + w, z))
    g = unary_union([box(x, u, y, v) for x, y, u, v in marks] + lines)
    for r in g.interiors:
        x, z = r.centroid.x, r.centroid.y
        g = g.difference(box(x, z, x + w, z + P["scale"]["digit"] * 0.55))
    q.prism([0, RAIL_TOP + 0.02, 0], [1, 0, 0], [0, 0, 1], [tuple(c) for c in list(g.exterior.coords)[:-1]], 0.02)          # x cross z is -y
    return q


def bed_holes():
    """(x, z) of the screws of the rail, through the bed sheet."""
    return [(sum(P["rail"]["x"]) / 2, z) for z in P["pads"]["z"]]


def outline(r):
    """Contour of one plate: column, head of radius r, fixed jaw under the uphill flank."""
    B, R = P["body"], P["rail"]
    (a, b), top = B["column"], RAIL_TOP
    from shapely.ops import unary_union
    head = unary_union([Point(0, 0).buffer(r, 32), box(a, B["shoulder_y"], b, -20.0)]).convex_hull
    xr, l, f = R["x"][1], R["land"], R["flank"]
    jaw = Polygon([(b, -100.0), (B["jaw_x"], -112.0), (B["jaw_x"], B["jaw_y"]), (xr - f + 0.6, B["jaw_y"]), (xr - f + 0.6, top - l - f + 0.6),
                   (xr + 0.3, top - l + 0.3), (xr + 0.3, top), (b - 5, top), (b - 5, -100.0)])
    return unary_union([box(a, top, b, B["shoulder_y"] + 1), head, jaw]).simplify(0.01)


def body():
    B, J, out, z = P["body"], P["jaw"], [], 0.0
    for i, t in enumerate(B["plates"]):
        last = i == len(B["plates"]) - 1
        q = part(f"ts_plate{i + 1}", GREEN)
        ring_poly(q, outline(B["rear_r"] if last else B["head_r"]), z, z + t)
        tube(q, z - 0.5, z + t + 0.5, B["bore"], op="cut")
        for zb in J["bolt_z"]:                                   # threads of the clamping levers
            if z < zb < z + t:
                q.cyl([P["rail"]["x"][0] - 1, J["bolt_y"], zb], [1, 0, 0], J["bolt_d"], 25, op="cut")
        for zp in P["seat"]["z"]:
            if z < zp < z + t:
                q.cyl([*(-DOWN[:2] * 20), zp], -DOWN, P["seat"]["screw_d"], 40, op="cut")
        for a in bolt_angles():
            q.cyl([*bolt_at(a), z - 1], [0, 0, 1], 5, t + 2, op="cut") if last else None
        for x, y in TIES:                                       # three screws hold the stack while the glue sets
            q.cyl([x, y, z - 1], [0, 0, 1], S8["d"] if i == 0 else 9.0, t + 2, op="cut")
            q.cyl([x, y, LENGTH - S8["k"] - 0.8], [0, 0, 1], 14.0, 20, op="cut") if last else None
        out.append(q)
        z += t
    ties = part("ts_ties", DARK, "bought")
    for x, y in TIES:
        socket_screw(ties, [x, y, LENGTH - S8["k"] - 0.8], S8["d"] - 0.05, [0, 0, -1], S8["l"], S8)
    return [*out, ties]


TIES = ((-56.0, -92.0), (-62.0, -56.0), (-56.0, -20.0))


def bolt_angles():
    return [90.0 + 120.0 * i for i in range(P["thrust"]["bolts"])]


def bolt_at(a):
    r = P["thrust"]["bolt_r"]
    return r * math.cos(math.radians(a)), r * math.sin(math.radians(a))


def jaw():
    J, R = P["jaw"], P["rail"]
    (x0, x1), (y0, y1), top = J["x"], J["y"], RAIL_TOP
    xl, l, f, a = R["x"][0], R["land"], R["flank"], P["body"]["column"][0]
    q = part("ts_jaw", GREEN)
    q.prism([0, 0, 0], [1, 0, 0], [0, 1, 0], [(a, y1), (x0, y1), (x0, y0), (xl + f - 0.6, y0), (xl + f - 0.6, top - l - f + 0.6), (xl - 0.3, top - l + 0.3), (x1, top + 1),
                                              (x1, y1 - J["heel"]), (a, y1 - J["heel"])], LENGTH)
    lev = part("ts_levers", DARK, "bought")
    for z in J["bolt_z"]:
        q.cyl([x0 - 1, J["bolt_y"], z], [1, 0, 0], 9.0, 20, op="cut")
        V, d = P["bought"]["lever"], np.array([0.0, 1.0, 0.0])       # out = away from the jaw, d = along the arm
        at = lambda h, l=0.0: [x0 - h, J["bolt_y"] + l, z]
        lev.cyl(at(0), [1, 0, 0], J["bolt_d"] - 0.05, V["stud"]), lev.cyl(at(V["bush_h"]), [1, 0, 0], V["bush_d"], V["bush_h"])
        lev.cyl(at(V["hub_h"]), [1, 0, 0], V["hub_d"], V["hub_h"] - V["bush_h"])
        r1, r0, h0 = V["end_d"] / 2, V["hub_d"] / 2 - 2.0, V["hub_h"] - V["hub_d"] / 2
        p0, p1 = np.array(at(h0)), np.array(at(V["top"] - r1, J["lever"] - r1))
        n = float(np.linalg.norm(p1 - p0))
        w = (p1 - p0) / n
        lev.revolve(list(p0), [0, 0, 1], list(w), [("line", [(0, n + r1), (0, 0), (r0, 0), (r1, n)]), ("arc", (r1, n), (r1 * K, n + r1 * K), (0, n + r1))], list(p0), list(w))
    return [q, lev]


def fixed_small():
    L, s = P["sleeve"], P["seat"]
    t = part("ts_sleeve", BRIGHT)
    tube(t, 0, LENGTH, L["od"], L["id"])
    # slot along the bottom, 24 wide
    t.prism([0, 0, -1], [K, -K, 0], [K, K, 0], [(-L["slot"] / 2, -30), (L["slot"] / 2, -30), (L["slot"] / 2, 0), (-L["slot"] / 2, 0)], LENGTH + 2, op="cut")
    r = part("ts_resin", "#b9a27c")
    tube(r, 0, LENGTH, P["body"]["bore"] - 0.04, L["od"] + 0.04)
    plugs, springs, grubs = part("ts_plugs", BRASS), part("ts_seat_springs", "#7d868e", "bought"), part("ts_seat_screws", DARK)
    up, d = -DOWN, P["quill"]["d"] / 2
    key, kd, *_ = P["quill"]["key"]
    for i, z in enumerate(s["z"]):
        for q in (t, r):
            q.cyl([*(up[:2] * 10), z], up, s["plug_d"] + 0.1, 25, op="cut")
        plugs.cyl([*(up[:2] * (d - 1.5)), z], up, s["plug_d"], 6.0)
        De, Di, t_, _ = s["disc"]
        for j in range(s["discs"]):                             # drawn under load
            spring_at(springs, De, Di, t_, s["drawn"] - 0.01, up * (d + 4.52 + j * s["drawn"]) + [0, 0, z], up, j % 2)
        grubs.cyl([*(up[:2] * (d + 8.4)), z], up, s["screw_d"] - 0.05, P["body"]["head_r"] - d - 8.4 - 0.2)
        hex_socket(grubs, up * (P["body"]["head_r"] - 0.2) + [0, 0, z], DOWN, 8.0, 4.0)
    tube(plugs, -1, LENGTH + 1, P["quill"]["d"], op="cut")
    zk = s["z"][1]                                              # the rear plug carries the key
    w = key / 2 - 0.05
    plugs.prism(list(up * (d - kd + 0.2) + [0, 0, zk - 3]), [0, 0, 1], [K, -K, 0], [(0, -w), (6, -w), (6, w), (0, w)], kd + 1.0)
    return [t, r, plugs, springs, grubs]


def bearing(rings, balls, cage, z, load_up):
    """One 7001: two rings with their raceways, balls, cage. load_up: the outer ring takes a push towards +z."""
    B, w = P["bearing"], P["bearing"]["B"]
    rm, rg, m = (B["d"] + B["D"]) / 4, B["groove"] * B["ball_d"], w / 2
    def race(r_low, r_high, out):
        """Groove from the shoulder at r_low (small z) to the one at r_high, as points."""
        a, b = (math.asin((abs(r - rm)) / rg) for r in (r_low, r_high))
        t = np.linspace(-(math.pi / 2 - a), math.pi / 2 - b, 13)
        return [(rm + (1 if out else -1) * rg * math.cos(q), m + rg * math.sin(q)) for q in t]
    inner = [(B["d"] / 2, 0), (B["d1"] / 2, 0), *race(B["d1"] / 2, B["d1"] / 2, False), (B["d1"] / 2, w), (B["d"] / 2, w)]
    outer = [(B["D"] / 2 - 0.01, 0), (B["D2"] / 2, 0), *race(B["D2"] / 2, B["D1"] / 2, True), (B["D1"] / 2, w), (B["D"] / 2 - 0.01, w)]
    cg = [(rm - 0.9, 1.0), (rm + 0.9, 1.0), (rm + 0.9, w - 1.0), (rm - 0.9, w - 1.0)]
    turn = (lambda pts: pts) if load_up else (lambda pts: [(r, w - q) for r, q in pts])
    spin(rings, turn(inner), z), spin(rings, turn(outer), z), spin(cage, cg, z)
    for i in range(B["balls"]):
        a = 2 * math.pi * i / B["balls"]
        c = [rm * math.cos(a), rm * math.sin(a), z + m]
        cage.sphere(c, B["ball_d"] / 2 + 0.1, op="cut"), balls.sphere(c, B["ball_d"] / 2)


def quill(e):
    """Quill, centre and bearings, standing e in front of the head."""
    Q, C, B, f = P["quill"], P["centre"], P["bearing"], -e
    q = part("ts_quill", BRIGHT)
    tube(q, f, f + Q["l"], Q["d"] - 0.02)
    for d, a, b in ((Q["front_bore"][0], -1, Q["front_bore"][1]), (Q["mid_bore"][0], Q["front_bore"][1] - 1, Q["mid_bore"][1]), (Q["screw_bore"], Q["mid_bore"][1] - 1, Q["l"]),
                    (Q["nut"][0], Q["l"] - Q["nut"][1], Q["l"] + 1)):
        tube(q, f + a, f + b, d, op="cut")
    w, k, a, b = Q["key"]
    q.prism(list(-DOWN * (Q["d"] / 2 - k)), [0, 0, 1], [K, -K, 0], [(f + a, -w / 2), (f + b, -w / 2), (f + b, w / 2), (f + a, w / 2)], 5, op="cut")     # keyway, up
    R = P["bought"]["snap_ring"]
    zr = f + B["front"] - R["groove_w"]
    tube(q, zr, zr + R["groove_w"], R["groove_d"], op="cut")
    c = part("ts_centre", "#e0c060")
    h = C["nose_d"] / 2 / math.tan(math.radians(C["angle"] / 2))
    tip = f - C["out"] - C["tip"]
    c.cyl([0, 0, tip + h], [0, 0, 1], C["nose_d"], f + 1 - tip - h), c.cone([0, 0, tip], [0, 0, 1], 0.2, C["nose_d"], h)
    c.cyl([0, 0, f + 0.5], [0, 0, 1], C["collar_d"], B["front"] - 0.5), c.cyl([0, 0, f + 1], [0, 0, 1], C["shaft_d"] - 0.02, 35)
    b1, b2 = f + B["front"], f + B["front"] + B["B"] + B["spacer"]
    br, balls, cage = part("ts_bearings", "#aab0b5", "bought"), part("ts_balls", "#dfe3e6", "bought"), part("ts_cages", "#b98a4a", "bought")
    bearing(br, balls, cage, b1, load_up=True), bearing(br, balls, cage, b2, load_up=False)
    sp = part("ts_spacers", STEEL)
    tube(sp, b1 + B["B"] + 0.01, b2 - 0.01, B["D"] - 0.02, B["D1"]), tube(sp, b1 + B["B"] + 0.01, b2 - 0.01, B["d1"], B["d"])      # the outer one first: its bore would cut the other
    n, N = part("ts_centre_nut", DARK, "bought"), P["bought"]["centre_nut"]
    n.hexagon([0, 0, b2 + B["B"] + 0.01], [1, 0, 0], [0, 1, 0], N["af"], N["m"], op="join")
    n.cyl([0, 0, b2 + B["B"] - 1], [0, 0, 1], C["shaft_d"], 10, op="cut")
    s = part("ts_seal", DARK)                                  # rubber disc behind the snap ring, its lip on the collar
    tube(s, f + 0.9, zr - 0.05, B["D"] - 0.02, C["collar_d"] + 0.1)
    ring = part("ts_snap_ring", DARK, "bought")
    ro, z0, t = R["groove_d"] / 2, zr + 0.05, R["s"]
    tube(ring, z0, z0 + t, 2 * ro - 0.05, 2 * (ro - R["b"]))
    g, w = math.radians(R["gap_deg"] / 2), 2 * R["a"] * 0.55
    ring.prism([0, 0, z0 - 1], [1, 0, 0], [0, 1, 0], [(0, 0), (20 * math.cos(g), -20 * math.sin(g)), (20 * math.cos(g), 20 * math.sin(g))], t + 2, op="cut")
    for k in (-1, 1):                                           # two lugs with the holes for the pliers
        a = k * (g + w / 2 / ro)
        u, v = np.array([math.cos(a), math.sin(a), 0]), np.array([-math.sin(a), math.cos(a), 0])
        ring.prism([0, 0, z0], list(u), list(v), [(ro - R["a"], -w / 2), (ro - 0.6, -w / 2), (ro - 0.6, w / 2), (ro - R["a"], w / 2)], t)
        ring.cyl(list(u * (ro - R["a"] / 2 - 0.2) + [0, 0, z0 - 1]), [0, 0, 1], R["hole"], t + 2, op="cut")
    nut = part("ts_screw_nut", BRASS)
    tube(nut, f + Q["l"] - Q["nut"][1], f + Q["l"], Q["nut"][0] - 0.02, P["knob"]["screw"][0])
    return [q, c, br, balls, cage, sp, n, s, ring, nut]


def knob():
    N, T, L = P["knob"], P["thrust"], LENGTH
    f1 = L + N["washer"]                                       # two plastic washers with the flange of the cup between them
    wash = [part(f"ts_washer{i}", "#e8e4d8", "bought") for i in (1, 2)]
    for q, z in zip(wash, (L, f1 + 4.0)):
        tube(q, z + 0.01, z + N["washer"] - 0.01, N["flange_d"], N["cup"][1] + 1)
    cup = part("ts_cup", BRIGHT)
    tube(cup, L + 0.1, N["end_z"] - N["grip_l"], N["cup"][1]), cup.cyl([0, 0, f1 + 0.02], [0, 0, 1], N["flange_d"], 3.96)
    cup.cyl([0, 0, L - 1], [0, 0, 1], N["cup"][0], 13.0, op="cut")
    cup.cyl([0, 0, 37.0], [0, 0, 1], N["screw"][0] - 0.05, N["end_z"] - N["grip_l"] - 37)
    r0 = f1 + 4.0 + N["washer"]
    ring = part("ts_thrust_ring", STEEL)
    from shapely.ops import unary_union
    g = unary_union([Point(0, 0).buffer(29.5, 32), *[Point(*bolt_at(a)).buffer(5.5, 12) for a in bolt_angles()]]).convex_hull
    ring_poly(ring, g, r0, r0 + N["ring_t"])
    ring.cyl([0, 0, r0 - 1], [0, 0, 1], N["cup"][1] + 1, 10, op="cut")
    bolts, spr = part("ts_thrust_bolts", DARK, "bought"), part("ts_thrust_springs", "#7d868e", "bought")
    h = r0 + N["ring_t"] + T["discs"] * T["disc"][3]
    for a in bolt_angles():
        x, y = bolt_at(a)
        ring.cyl([x, y, r0 - 1], [0, 0, 1], 5.5, 10, op="cut")
        bolts.cyl([x, y, h + 0.02 - S5["l"]], [0, 0, 1], S5["d"] - 0.02, S5["l"]), bolts.cone([x, y, h + 0.02], [0, 0, 1], S5["head"], S5["head"] * 0.55, S5["k"])
        hex_socket(bolts, [x, y, h + 0.02 + S5["k"]], [0, 0, -1], S5["af"], S5["t"])
        De, Di, t, l0 = T["disc"]
        for j in range(T["discs"]):                             # drawn without load
            spring_at(spr, De, Di, t, l0 - 0.01, [x, y, r0 + N["ring_t"] + 0.01 + j * l0], [0, 0, 1], j % 2)
    grip = part("ts_grip", DARK)
    grip.cyl([0, 0, N["end_z"] - N["grip_l"] + 0.02], [0, 0, 1], N["grip_d"], N["grip_l"] - 0.02)
    for i in range(10):
        a = math.radians(36 * i)
        grip.cyl([31 * math.cos(a), 31 * math.sin(a), 60], [0, 0, 1], 10, 50, op="cut")
    return [*wash, cup, ring, bolts, spr, grip]


def front_cell(z):
    """Shape of the extra cross plate at z: the front of the bed up to the bay behind it, corners in (x, y)."""
    from design import concept as C
    deep = max([C.BAY_D[n] for n, (_, (a, b)) in C.BAY.items() if a < z < b], default=0.0)
    r, k, s = P["plates"]["right"], min(P["plates"]["bay"], C.Q.C[0] - C.Q.C[1] - 2**0.5 * (deep + 2.3)), sum(C.Q.C)           # x - y in front of the bays; x + y of the bench plane
    return [C.Q.A, (r, Y_FACE), (r, r - k), ((s + k) / 2, (s - k) / 2), C.Q.D]


def plates():
    """The extra cross plates as solids, clear of the sheets, with a notch for the thread bars and holes for the sand."""
    from shapely.geometry import LineString
    (xa, xb), y, out = P["bar"]["x"], Y_FACE - 5.3 - P["bar"]["t"] - 1, []
    for z in P["plates"]["z"]:
        c = front_cell(z)
        g = Polygon(c).difference(LineString([*c, c[0]][-3:] + [c[1]]).buffer(2.7))        # half of the 5 mm sheet and the glue
        g = Polygon([(px, py - 2.5) for px, py in g.exterior.coords])                       # the solids lie below the mounting face
        q = part(f"ts_cross_{z:g}", "#8b7765")
        ring_poly(q, g.difference(box(xa - 1, y, xb + 1, 0)), z - P["plates"]["t"] / 2, z + P["plates"]["t"] / 2)
        for hx, hy, d in P["plates"]["holes"]:
            q.cyl([hx, hy, z - 5], [0, 0, 1], d, 10, op="cut")
        out.append((q.name, q, None, "structure"))
    return out


def scene(front, out=None):
    """All bodies in the machine frame; front = z of the head, out = how far the quill stands out."""
    e = P["quill"]["out"][0] if out is None else out
    A = mat(None, (0, 0, front))
    return rail() + plates() + [(q.name, q, A, "tailstock") for q in [*body(), *jaw(), *fixed_small(), *quill(e), *knob()]]


def cut_open(parts, y=0.0):
    """Cuts away everything in front of the plane that holds the axis and the direction straight up."""
    out = []
    for n, p, A, g in parts:
        import copy
        q = copy.deepcopy(p)
        o = np.zeros(3) if A is None else np.asarray(A)[:, 3]
        q.prism([*(DOWN * 260 - o)[:2], 0 - o[2]], [K, K, 0], [-K, K, 0], [(0, 0), (400, 0), (400, 200), (0, 200)], 900, op="cut") if n not in KEEP else None
        out.append((n, q, A, g))
    return out


KEEP = ("ts_centre", "ts_cup", "ts_levers", "ts_plugs", "ts_seat_screws", "ts_seat_springs", "ts_thrust_bolts", "ts_centre_nut")


def picture(name, parts, cam, w=1600, h=1000, slant=45.0):
    from intuilathe.sclib import snapshot
    S.OUT.mkdir(exist_ok=True)
    f = S.OUT / f"tailstock_{name}.json"
    f.write_text(json.dumps({"commands": S.scene_cmds(parts, slant)}))
    return snapshot(str(f), str(HERE / f"{name}.png"), w, h, camera=cam)


def apart(parts):
    """Pulls the bodies apart along the spindle, the jaw towards the operator."""
    dz = {"ts_centre": -190, "ts_seal": -165, "ts_bearings": -140, "ts_centre_nut": -98, "ts_spacers": -118, "ts_cages": -140, "ts_balls": -140, "ts_snap_ring": -172, "ts_quill": -80, "ts_plate1": 0, "ts_plate2": 25, "ts_plate3": 50, "ts_plate4": 75,
          "ts_ties": 130, "ts_sleeve": 150, "ts_resin": 150, "ts_screw_nut": 160, "ts_washer1": 195, "ts_cup": 210, "ts_washer2": 225, "ts_thrust_ring": 240, "ts_thrust_springs": 255,
          "ts_thrust_bolts": 275, "ts_grip": 300}
    up = {"ts_plugs": 45, "ts_seat_springs": 60, "ts_seat_screws": 78}
    out = []
    for n, p, A, g in parts:
        t = np.array([0, 0, dz.get(n, 0)], float) - DOWN * up.get(n, 0) - np.array([{"ts_jaw": 45, "ts_levers": 75}.get(n, 0), 0, 0])
        out.append((n, p, compose(mat(None, t), mat() if A is None else A), g))
    return out


def sizes():
    """Section across the rail and along the axis with the main sizes. Writes sizes.png."""
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as Pg
    from intuilathe.figures import BG, INK, MUTED
    fig, (a, b) = plt.subplots(1, 2, figsize=(13, 7), facecolor=BG, gridspec_kw={"width_ratios": [1, 1.25]})
    draw = lambda ax, pts, c, **k: ax.add_patch(Pg(pts, closed=True, fc=c, ec=INK, lw=0.8, **k))
    draw(a, list(outline(P["body"]["head_r"]).exterior.coords), GREEN, alpha=0.75)
    draw(a, rail_section(), BRIGHT)
    J, (x0, x1) = P["jaw"], P["pads"]["x"]
    draw(a, jaw()[0].cmds[1]["params"]["points"], "#7d9a70")
    draw(a, [(x0, Y_FACE), (x1, Y_FACE), (x1, Y_FACE + 5), (x0, Y_FACE + 5)], STEEL)
    draw(a, [(-81, Y_FACE - 5), (45, Y_FACE - 5), (45, Y_FACE), (-81, Y_FACE)], "#cfcdc2")
    (u, v), t = P["bar"]["x"], P["bar"]["t"]
    draw(a, [(u, Y_FACE - 5.3 - t), (v, Y_FACE - 5.3 - t), (v, Y_FACE - 5.3), (u, Y_FACE - 5.3)], "#4d555c")
    for r, c in ((24, "#b9a27c"), (22.5, BRIGHT), (17.5, BG)):
        a.add_patch(plt.Circle((0, 0), r, fc=c, ec=INK, lw=0.8))
    s = P["sleeve"]["slot"] / 2
    draw(a, [tuple(DOWN[:2] * d + np.array([K, -K]) * w) for d, w in ((13, -s), (22.4, -s), (22.4, s), (13, s))], BG, zorder=3)
    a.add_patch(plt.Circle((0, 0), 17.4, fc="#e3e6e8", ec=INK, lw=0.8, zorder=4))
    a.plot([J["x"][0] - 26, -52], [J["bolt_y"]] * 2, color=DARK, lw=5, solid_capstyle="butt", zorder=5)
    lab = lambda ax, t, at, to: ax.annotate(t, at, to, color=INK, fontsize=10, arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.8), va="center", zorder=9)
    lab(a, "two sprung plugs press\nthe quill down", (17, 17), (32, 48)), lab(a, "quill lies on two lines", (-5, -17), (22, -50))
    lab(a, "fixed jaw, uphill:\nthe weight seats it", (-31, -128), (-8, -108)), lab(a, "loose jaw with\ntwo hand levers", (-88, -114), (-150, -88))
    lab(a, "water runs\nunder the rail", (-40, -148.5), (2, -136)), lab(a, "thread bar behind the sheet", (-45, -168), (-10, -178))
    a.annotate("", (66, 0), (66, Y_FACE), arrowprops=dict(arrowstyle="<->", color=INK)), a.text(68, -75, "151", color=INK)
    a.set_title("Across the spindle (x to the right, y up; the machine leans 45 deg)", color=INK, loc="left", fontsize=11)
    a.set_xlim(-155, 85), a.set_ylim(-185, 60)
    f0, f1 = P["travel"]["front"]
    box_ = lambda ax, z0, z1, y0, y1, c, **k: draw(ax, [(z0, y0), (z1, y0), (z1, y1), (z0, y1)], c, **k)
    c = load("components")["chuck"]
    j = c["l"] + c["jaws"]
    box_(b, 0, c["l"], -50, 50, "#c4c9cd"), box_(b, c["l"], j, -50, 50, "#9aa3ad")
    box_(b, *P["rail"]["z"], RAIL_TOP - 20, RAIL_TOP, BRIGHT), box_(b, -20, 564, Y_FACE - 5, Y_FACE, "#cfcdc2")
    for z in P["pads"]["z"]:
        box_(b, z - 13, z + 13, Y_FACE, Y_FACE + 5, STEEL)
    for z in (*P["plates"]["z"],):
        box_(b, z - 1.5, z + 1.5, -200, Y_FACE - 5, "#c96a2b")
    for z in (109.0, 274.0, 530.0):
        box_(b, z - 1.5, z + 1.5, -200, Y_FACE - 5, "#8b7765")
    for f, e, al, name in ((f0, P["quill"]["work_out"], 0.35, "nearest"), (j + 243.0, P["quill"]["work_out"], 0.8, "200 mm shaft"), (f1, P["quill"]["out"][0], 0.35, "parked")):
        box_(b, f, f + LENGTH, RAIL_TOP, 34, GREEN, alpha=al), box_(b, f + 84, f + 97, -28, 28, DARK, alpha=al), box_(b, f - e, f, -17.5, 17.5, "#e3e6e8", alpha=al + 0.2)
        draw(b, [(f - e, -8), (f - e - 10, -8), (f - e - 24, 0), (f - e - 10, 8), (f - e, 8)], "#e0c060", alpha=al + 0.2)
        b.text(f + LENGTH / 2, 42, name, ha="center", color=INK, fontsize=10)
    box_(b, j - 15, j + 200, -20, 20, "#d6a24a", alpha=0.6, zorder=0)
    lab(b, "three extra cross plates", (360, -185), (380, -215)), lab(b, "", (195, -185), (380, -215)), lab(b, "", (445, -185), (430, -210))
    b.annotate("", (f0, 62), (f1, 62), arrowprops=dict(arrowstyle="<->", color=INK)), b.text((f0 + f1) / 2, 66, f"travel {f1 - f0:.0f} mm", ha="center", color=INK)
    b.set_title("Along the spindle", color=INK, loc="left", fontsize=11)
    b.set_xlim(-25, 575), b.set_ylim(-230, 85)
    for ax in (a, b):
        ax.set_aspect("equal"), ax.set_axis_off()
    fig.tight_layout()
    fig.savefig(HERE / "sizes.png", dpi=120, facecolor=BG)


def pictures(only=()):
    from concurrent.futures import ThreadPoolExecutor
    e, at = P["quill"]["work_out"], 327.0
    parts = [q for q in scene(at, e) if not q[0].startswith("ts_cross")]
    jobs = {"tailstock": lambda: picture("tailstock", parts, dict(target=[350, -55, -65], yaw=-0.65, pitch=0.35, distance=390, fov=0)),
            "section": lambda: picture("section", cut_open(parts), dict(target=[352, 0, -10], yaw=0.0, pitch=0.0, distance=200, fov=0)),
            "apart": lambda: picture("apart", apart([q for q in parts if q[3] == "tailstock" and q[0] not in ("ts_rail", "ts_pads", "ts_bars", "ts_stops", "ts_rail_screws")]),
                                     dict(target=[415, -20, -40], yaw=-0.45, pitch=0.35, distance=660, fov=0), 2000, 1000)}
    jobs["scale"] = lambda: picture("scale", [q for q in scene(244.0, e) if not q[0].startswith(("ts_cross", "ts_bars"))], dict(target=[228, -85, -80], yaw=0.35, pitch=0.35, distance=105, fov=0))
    with ThreadPoolExecutor(3) as ex:
        list(ex.map(lambda k: jobs[k](), [k for k in jobs if not only or k in only]))
    if not only or "sizes" in only:
        sizes()


if __name__ == "__main__":
    pictures(sys.argv[1:])
