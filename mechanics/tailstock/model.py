"""The movable tailstock as CAD bodies. Data: params/tailstock.yaml.

python3 -m tailstock.model            pictures: tailstock.png, section.png, apart.png, sizes.png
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
        q.cyl([x, RAIL_TOP - 8, z], [0, 1, 0], 11, 9, op="cut"), q.cyl([x, Y_FACE, z], [0, 1, 0], 6.6, 30, op="cut")
        screws.cyl([x, RAIL_TOP - 8, z], [0, 1, 0], 10, 6), screws.cyl([x, Y_FACE + g + 0.1, z], [0, 1, 0], 6, 14)
    stops = part("ts_stops", DARK, "bought")
    (a, b) = P["travel"]["front"]
    for z in (a - 4.0, b + LENGTH + 4.0):                       # beside the line of the rail screws
        stops.cyl([x + 12, RAIL_TOP - 8, z], [0, 1, 0], 6, 14)
        q.cyl([x + 12, RAIL_TOP - 8, z], [0, 1, 0], 6, 9, op="cut")
    (xa, xb), t = P["bar"]["x"], P["bar"]["t"]
    y = Y_FACE - 5.0 - 0.3
    for z0, z1 in P["bar"]["z"]:
        bars.box([xa, y - t, z0], [xb, y, z1])
    return [(q.name, q, None, "tailstock") for q in (q, pads, screws, stops, bars)]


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
            q.cyl([x, y, z - 1], [0, 0, 1], 8.0, t + 2, op="cut")
        out.append(q)
        z += t
    ties = part("ts_ties", DARK, "bought")
    for x, y in TIES:
        ties.cyl([x, y, 0.5], [0, 0, 1], 7.9, LENGTH - 1)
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
        lev.cyl([x0 - 26, J["bolt_y"], z], [1, 0, 0], 18, 26), lev.cyl([x0 - 1, J["bolt_y"], z], [1, 0, 0], J["bolt_d"] - 0.05, 32)
        d = np.array([-0.35, 1.0, 0.0]) / math.hypot(0.35, 1.0)      # the arm stands out towards the operator
        lev.cyl([x0 - 18, J["bolt_y"], z], d, 9, J["lever"]), lev.sphere(list(np.array([x0 - 18, J["bolt_y"], z]) + d * J["lever"]), 7)
    return [q, lev]


def fixed_small():
    L, s = P["sleeve"], P["seat"]
    t = part("ts_sleeve", BRIGHT)
    tube(t, 0, LENGTH, L["od"], L["id"])
    # slot along the bottom, 24 wide
    t.prism([0, 0, -1], [K, -K, 0], [K, K, 0], [(-L["slot"] / 2, -30), (L["slot"] / 2, -30), (L["slot"] / 2, 0), (-L["slot"] / 2, 0)], LENGTH + 2, op="cut")
    r = part("ts_resin", "#b9a27c")
    tube(r, 0, LENGTH, P["body"]["bore"] - 0.04, L["od"] + 0.04)
    plugs, springs, grubs = part("ts_plugs", BRASS), part("ts_seat_springs", "#7d868e", "bought"), part("ts_seat_screws", DARK, "bought")
    up, d = -DOWN, P["quill"]["d"] / 2
    key, kd, *_ = P["quill"]["key"]
    for i, z in enumerate(s["z"]):
        for q in (t, r):
            q.cyl([*(up[:2] * 10), z], up, s["plug_d"] + 0.1, 25, op="cut")
        plugs.cyl([*(up[:2] * (d - 1.5)), z], up, s["plug_d"], 6.0)
        springs.cyl([*(up[:2] * (d + 4.5)), z], up, s["disc"][0] - 0.1, 3.8)
        grubs.cyl([*(up[:2] * (d + 8.4)), z], up, s["screw_d"] - 0.05, P["body"]["head_r"] - d - 8.4 - 0.2)
    tube(plugs, -1, LENGTH + 1, P["quill"]["d"], op="cut")
    zk = s["z"][1]                                              # the rear plug carries the key
    w = key / 2 - 0.05
    plugs.prism(list(up * (d - kd + 0.2) + [0, 0, zk - 3]), [0, 0, 1], [K, -K, 0], [(0, -w), (6, -w), (6, w), (0, w)], kd + 1.0)
    return [t, r, plugs, springs, grubs]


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
    c = part("ts_centre", "#e0c060")
    h = C["nose_d"] / 2 / math.tan(math.radians(C["angle"] / 2))
    tip = f - C["out"] - C["tip"]
    c.cyl([0, 0, tip + h], [0, 0, 1], C["nose_d"], f + 1 - tip - h), c.cone([0, 0, tip], [0, 0, 1], 0.2, C["nose_d"], h)
    c.cyl([0, 0, f + 0.5], [0, 0, 1], C["collar_d"], B["front"] - 0.5), c.cyl([0, 0, f + 1], [0, 0, 1], C["shaft_d"] - 0.02, 35)
    b1, b2 = f + B["front"], f + B["front"] + B["B"] + B["spacer"]
    br = part("ts_bearings", "#8e8f60", "bought")
    br.cyl([0, 0, b1], [0, 0, 1], B["D"] - 0.02, b2 + B["B"] - b1)          # both bearings and their spacers, drawn as one body
    br.cyl([0, 0, f], [0, 0, 1], B["d"], 60, op="cut")
    n = part("ts_centre_nut", DARK, "bought")
    tube(n, b2 + B["B"], b2 + B["B"] + 6, 18, C["shaft_d"])
    s = part("ts_seal", DARK, "bought")                        # snap ring DIN 472 with a rubber lip on the collar
    tube(s, f + 1, f + B["front"] - 0.1, B["D"] - 0.02, C["collar_d"] + 0.1)
    nut = part("ts_screw_nut", BRASS)
    tube(nut, f + Q["l"] - Q["nut"][1], f + Q["l"], Q["nut"][0] - 0.02, P["knob"]["screw"][0])
    return [q, c, br, n, s, nut]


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
        bolts.cyl([x, y, L - 9], [0, 0, 1], 4.98, h - L + 9.5), bolts.cyl([x, y, h + 0.02], [0, 0, 1], 8.5, 2.75)
        spr.cyl([x, y, r0 + N["ring_t"] + 0.01], [0, 0, 1], T["disc"][0] - 0.5, T["discs"] * T["disc"][3] - 0.02)
        spr.cyl([x, y, r0], [0, 0, 1], T["disc"][1], 20, op="cut")
    grip = part("ts_grip", DARK)
    grip.cyl([0, 0, N["end_z"] - N["grip_l"] + 0.02], [0, 0, 1], N["grip_d"], N["grip_l"] - 0.02)
    for i in range(10):
        a = math.radians(36 * i)
        grip.cyl([31 * math.cos(a), 31 * math.sin(a), 60], [0, 0, 1], 10, 50, op="cut")
    return [*wash, cup, ring, bolts, spr, grip]


def front_cell():
    """Shape of an extra cross plate: the front of the bed up to the bays, corners in (x, y)."""
    from design import concept as C
    r, k, s = P["plates"]["right"], P["plates"]["bay"], sum(C.Q.C)           # x - y in front of the bays; x + y of the bench plane
    return [C.Q.A, (r, Y_FACE), (r, r - k), ((s + k) / 2, (s - k) / 2), C.Q.D]


def plates():
    """The extra cross plates as solids, clear of the sheets, with a notch for the thread bars and holes for the sand."""
    from shapely.geometry import LineString
    q, (xa, xb) = front_cell(), P["bar"]["x"]
    g = Polygon(q).difference(LineString([*q, q[0]][-3:] + [q[1]]).buffer(2.7))        # half of the 5 mm sheet and the glue
    g = Polygon([(x, y - 2.5) for x, y in g.exterior.coords])                           # the solids lie below the mounting face
    y = Y_FACE - 5.3 - P["bar"]["t"] - 1
    cells, out = g.difference(box(xa - 1, y, xb + 1, 0)), []
    for z in P["plates"]["z"]:
        q = part(f"ts_cross_{z:g}", "#8b7765")
        ring_poly(q, cells, z - P["plates"]["t"] / 2, z + P["plates"]["t"] / 2)
        for x, y, d in P["plates"]["holes"]:
            q.cyl([x, y, z - 5], [0, 0, 1], d, 10, op="cut")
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


KEEP = ("ts_centre", "ts_bearings", "ts_cup", "ts_levers", "ts_plugs", "ts_seat_screws", "ts_seat_springs", "ts_thrust_bolts", "ts_centre_nut")


def picture(name, parts, cam, w=1600, h=1000, slant=45.0):
    from intuilathe.sclib import snapshot
    S.OUT.mkdir(exist_ok=True)
    f = S.OUT / f"tailstock_{name}.json"
    f.write_text(json.dumps({"commands": S.scene_cmds(parts, slant)}))
    return snapshot(str(f), str(HERE / f"{name}.png"), w, h, camera=cam)


def apart(parts):
    """Pulls the bodies apart along the spindle, the jaw towards the operator."""
    dz = {"ts_centre": -190, "ts_seal": -165, "ts_bearings": -140, "ts_centre_nut": -115, "ts_quill": -80, "ts_plate1": 0, "ts_plate2": 25, "ts_plate3": 50, "ts_plate4": 75,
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
    box_(b, 0, 62, -50, 50, "#c4c9cd"), box_(b, 62, 84, -50, 50, "#9aa3ad")
    box_(b, *P["rail"]["z"], RAIL_TOP - 20, RAIL_TOP, BRIGHT), box_(b, -20, 564, Y_FACE - 5, Y_FACE, "#cfcdc2")
    for z in P["pads"]["z"]:
        box_(b, z - 13, z + 13, Y_FACE, Y_FACE + 5, STEEL)
    for z in (*P["plates"]["z"],):
        box_(b, z - 1.5, z + 1.5, -200, Y_FACE - 5, "#c96a2b")
    for z in (109.0, 274.0, 530.0):
        box_(b, z - 1.5, z + 1.5, -200, Y_FACE - 5, "#8b7765")
    for f, e, al, name in ((f0, P["quill"]["work_out"], 0.35, "nearest"), (327.0, P["quill"]["work_out"], 0.8, "200 mm shaft"), (f1, P["quill"]["out"][0], 0.35, "parked")):
        box_(b, f, f + LENGTH, RAIL_TOP, 34, GREEN, alpha=al), box_(b, f + 84, f + 97, -28, 28, DARK, alpha=al), box_(b, f - e, f, -17.5, 17.5, "#e3e6e8", alpha=al + 0.2)
        draw(b, [(f - e, -8), (f - e - 10, -8), (f - e - 24, 0), (f - e - 10, 8), (f - e, 8)], "#e0c060", alpha=al + 0.2)
        b.text(f + LENGTH / 2, 42, name, ha="center", color=INK, fontsize=10)
    box_(b, 69, 284, -20, 20, "#d6a24a", alpha=0.6, zorder=0)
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
    with ThreadPoolExecutor(3) as ex:
        list(ex.map(lambda k: jobs[k](), [k for k in jobs if not only or k in only]))
    if not only or "sizes" in only:
        sizes()


if __name__ == "__main__":
    pictures(sys.argv[1:])
