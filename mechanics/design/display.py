"""Touch screen fixed to the right side of the machine: one bent sheet holds the case beside the lid, with hand wheel, its axis switch, load dial and stop button below the glass.

It replaces the swivel arm (decided 2026-12-26). How far it gives way is calculated in design/screen_flex.py. All masses assumed unless a source is named.
"""
from __future__ import annotations

import math

import numpy as np

from shapely.geometry import MultiPoint, Point, Polygon

from . import enclosure as E

M = E.M
EZ, EH, EU = np.array([0, 0, 1.0]), np.array([1, -1, 0]) / E.R2, np.array([1, 1, 0]) / E.R2
SCREEN = (344.0, 194.0)                       # visible area of a 15.6 inch 16:9 panel: 15.6 x 25.4 x 16 / sqrt(337), x 9
CASE = (392.0, 306.0, 34.0)                   # aluminium case: width, height, depth
MASS = {"screen": 1.3, "case, glass, wheel, stop button": 2.6, "computer": 0.4}
LEAN = 12.0                                   # degrees backwards
BACK = (-40.0, 440.0)                         # h, u of the middle of the back of the case: beside the lid, which opens freely past it
SIDE = E.Z[1] + E.TW + E.GAP_R + E.CAP_R      # outside of the cover on the right wall
GAP = 14.0                                    # between that cover and the case
ZC = SIDE + GAP + CASE[0] / 2
_T12 = math.tan(math.radians(LEAN))
# Steel bracket, one sheet with three bends: a level shelf runs along the side of the machine to the bed and out behind the case. One leg stands on the wall, one leans on the case, and a
# tab of the first lies behind the second, held by the same screws, so the corner is closed. Heights u, x to the right from the side of the machine, h to the back
BRACKET = {"t": 3.0, "u": 265.0, "deep": 45.0, "corner": 50.0, "wall_leg": 120.0, "case_leg": 140.0, "right": 270.0, "tab": (12.0, 40.0), "end": 18.0,
           "wall_u": (283.0, 340.0), "wall_h": (26.0, 112.0), "case_u": (309.0, 368.0), "case_x": (30.0, 252.0), "slot": (284.0, 400.0, 11.0, 28.0), "ear": (262.0, 422.0), "case_hole": (72.0, 326.0), "hole": 22.0}
GLUED = (5.0, 22.0)                           # the angle that joins wall and bed is glued to the wall this far inside the outline of the bed
BEHIND = 23.0                                 # last pair of screws, along h behind that outline: through the wall into the angle, so the load goes straight into the bed
WALL_END = 318.0
WALL_NUT = (8.75, 11.0, 4.1)                  # self-clinching nut M6 in wall or angle: hole, width, height behind the sheet (PEM S-M6-2, unverified)
CABLES = {"supply 24 V, 2 x 0.75 mm2": 6.0, "network": 6.0, "stop button, hand wheel, axis switch": 5.2}     # outside diameters, the last one read (params/cables.yaml), the others assumed; their plugs are fitted when the screen is mounted
BUNDLE = ((0.0, -6.9), (0.0, 0.0), (0.0, 6.4))                       # the three, one above the other, in the hole of the case, (x, u)
ROW = (-7.6, -0.2, 7.0)                       # and one above the other in the slot of the wall, u: the only place that slide, chain and gutter leave free
# For shipping the bracket comes off and lies in the chip drawer; the screen lies face up in the middle of the roof (z, h) on four foam pads. Two belts around the machine
# hold it, one on either side of the handle of the lid: (z0, z1), (h0, h1) of the pads, which stand on the flat of the lid and on the fixed back sheet behind it
SHIP = ((E.Z[0] + E.Z[1]) / 2, 172.0)
REST = [(z, h) for h in ((100.0, 135.0), (296.0, 324.0)) for z in ((-9.0, 26.0), (346.0, 381.0))]
BELT = {"z": ((-8.0, 12.0), (360.0, 380.0)), "t": 1.0}
# Axis switch beside the hand wheel: a lever that stays left (X), upright (off) or right (Z), one common contact and two others, 12 mm thread, rubber boot. A finger's width
# stays free to the wheel (64 mm) and to the cup of the stop button (52 mm). A 22 mm switch with contact blocks reaches about 45 mm back, the case has 28 mm of room; this one takes about 20.
# Sizes of the usual class of lever switches, assumed. X, 0 and Z are lasered into the case around it.
SWITCH = {"x": 62.0, "nut": 17.0, "boot": 13.0, "lever": 5.0, "out": 26.0, "hole": 12.2, "behind": 20.0, "room": 28.0}

# Stop button: usual 22 mm button with two opening contacts, (diameter, how far behind the plate it sits in) of its contacts and (diameter, height) of its head, assumed for the
# common class. It stands on a yellow cup, (diameter, height), because the case has only 28 mm of room behind its front
STOP = {"x": 112.0, "head": (40.0, 24.0), "contacts": (32.0, 45.0), "cup": (52.0, 20.0)}


def at(z, h, u):
    return np.array([*E.xy(h, u), z])


def screen(centre, turn, lean):
    """Case with its face towards the operator. turn: degrees about the vertical, lean: degrees backwards."""
    t, l = math.radians(turn), math.radians(lean)
    right = EZ * math.cos(t) + EH * math.sin(t)
    back = EH * math.cos(t) - EZ * math.sin(t)
    up = EU * math.cos(l) + back * math.sin(l)
    n = np.cross(right, up)                                      # towards the operator or away from him
    n = n if n @ back < 0 else -n
    w, h, d = CASE
    pos = lambda x, y, z: centre + right * x + up * y + n * z
    flip = np.cross(right, up) @ n > 0

    def plate(P, x, y, z0, z1, r=10.0, op="join"):
        pts = E.rounded([(x[0], y[0]), (x[1], y[0]), (x[1], y[1]), (x[0], y[1])], [r] * 4)
        o = pos(0, 0, z0 if flip else z1)
        P.prism(list(o), list(right), list(up), pts, z1 - z0, op=op)
    parts = []

    def new(name, color):
        P = M.Part(name, kind="bought", color=color)
        parts.append((name, P, None, "enclosure"))
        return P
    y1 = h / 2 - 16.0                                            # upper edge of the glass
    C = new("display_case", E.GREEN)
    plate(C, (-w / 2, w / 2), (-h / 2, h / 2), -d, 0, 22.0)
    plate(C, (-w / 2 + 2, w / 2 - 2), (-h / 2 + 2, h / 2 - 2), -d + 2, -4.0, 20.0, op="cut")          # hollow: panel, computer and plugs inside
    G = new("display_bezel", E.BLACK)
    plate(G, (-SCREEN[0] / 2 - 10, SCREEN[0] / 2 + 10), (y1 - SCREEN[1] - 20, y1), 0.02, 2.0, 8.0)
    S = new("display_glass", "#25465a")
    plate(S, (-SCREEN[0] / 2, SCREEN[0] / 2), (y1 - SCREEN[1] - 10, y1 - 10), 2.02, 2.4, 2.0)
    yc = -h / 2 + 38.0                                           # row of controls below the screen
    disc = lambda P, x, D, a, b, op="join": P.cyl(list(pos(x, yc, a)), list(n), D, b - a, op=op)
    W, K, R, F, N = (new(q, c) for q, c in (("hand_wheel", E.STEEL), ("wheel_knob", E.BLACK), ("dial_ring", E.STEEL), ("dial_face", "#f4f1e6"), ("stop_button", "#c8202a")))
    disc(W, 0, 34, 0.02, 10), disc(W, 0, 64, 9, 18), disc(W, 0, 52, 14, 19, "cut"), disc(W, 0, 20, 9, 20)
    K.cyl(list(pos(19, yc, 14.01)), list(n), 8, 12), K.sphere(list(pos(19, yc, 28)), 7)
    disc(R, -110, 60, 0.02, 8), disc(R, -110, 52, 3, 9, "cut"), disc(F, -110, 51.8, 3, 4)
    Y = new("stop_button_cup", "#f2c200")                        # yellow behind the red head (ISO 13850, clause unverified); gives the contacts their room (issue 238)
    b, top = STOP["x"], STOP["cup"][1]
    disc(Y, b, STOP["cup"][0], 0.02, top), disc(Y, b, STOP["cup"][0] - 5, -1, top - 2.5, "cut"), disc(Y, b, 22.3, top - 4, top + 1, "cut")
    disc(C, b, STOP["contacts"][0] + 2, -5, 1, "cut")
    disc(N, b, STOP["contacts"][0], top - STOP["contacts"][1], top - 2.52), disc(N, b, 22, top - 4, top + 5), disc(N, b, STOP["head"][0], top + 4, top + STOP["head"][1])
    A = new("axis_switch", E.BLACK)                              # which axis the hand wheel moves: X, off, Z from left to right (issue 209)
    disc(A, SWITCH["x"], SWITCH["nut"], 0.02, 3), disc(A, SWITCH["x"], SWITCH["boot"], 2, 9), disc(A, SWITCH["x"], SWITCH["lever"], 8, SWITCH["out"] - 3)
    A.sphere(list(pos(SWITCH["x"], yc, SWITCH["out"] - 4)), 4)
    return parts, pos(0, 0, -d), n


def axes():
    """Directions of the fixed screen: up along the case, and from the case to the back."""
    l = math.radians(LEAN)
    return EU * math.cos(l) + EH * math.sin(l), EH * math.cos(l) - EU * math.sin(l)


def spot(x, a, j):
    """Point x to the right of the machine's side, a behind the back of the case, j up along the case."""
    up, back = axes()
    return at(SIDE + x, *BACK) + back * a + up * j


def rests():
    """Foam under the screen on the roof and two belts around the whole machine, only for shipping."""
    foam = [E.body(f"pack_rest{i}", "#e9e6da", [(E.quad(h, (E.TOP + 0.05, E.TOP + 47.95)), z)]) for i, (z, h) in enumerate(REST)]
    h, half = SHIP[1], CASE[1] / 2
    around = MultiPoint([*E.profile(), *E.quad((h - half, h + half), (E.TOP + 48.0, E.TOP + 84.0)),            # over the edge of the bezel, 2 mm proud of the case,
                         *E.quad((E.HF - 2.0, E.HB - 1.2 + E.DOOR_H), (5.0, 309.0))]).convex_hull           # the front of the tub and the doors of the bays
    line = lambda g: list(around.buffer(g, join_style="mitre").exterior.coords)[:-1]
    return foam + [E.body(f"pack_belt{i}", "#3c4650", [(line(0.3 + BELT["t"]), z)], [(line(0.3), (z[0] - 1, z[1] + 1))]) for i, z in enumerate(BELT["z"])]


def case_h(u):
    """h of the back of the case at height u."""
    return BACK[0] + (u - BACK[1]) * _T12


def glue_h(u):
    """h where the slanted face of the bed is glued to the side wall."""
    return u + (E.Q.BENCH - 2 * E.Q.A[1]) / E.R2


def wall_screws():
    """(h, u): four in front, two close to the bed."""
    B = BRACKET
    return [(case_h(u) + h, u) for h in B["wall_h"] for u in B["wall_u"]] + [(glue_h(u) + BEHIND, u) for u in B["wall_u"]]


def case_screws():
    return [(x, u) for x in BRACKET["case_x"] for u in BRACKET["case_u"]]


def shelf():
    """(x, h), seen from above."""
    B = BRACKET
    h, d, c = case_h(B["u"]), B["deep"], B["corner"]
    return Polygon([(0, h), (B["right"], h), (B["right"], h + d), (d + c, h + d), (d, h + d + c), (d, glue_h(B["u"]) + BEHIND + B["end"]), (0, glue_h(B["u"]) + BEHIND + B["end"])])


def wall_leg():
    """(h, u), its rear end parallel to the bed, with an ear around the slot of the cables."""
    B = BRACKET
    u0, u1, k = B["u"], B["u"] + B["wall_leg"], 2 * B["t"] / math.cos(math.radians(LEAN))
    end = lambda u: glue_h(u) + BEHIND + B["end"]
    top = u1 - max(0.0, end(u1) - WALL_END)                      # its corner stays on the side of the machine
    return Polygon([(case_h(u0) + k, u0), (end(u0), u0), (end(top), top), (end(top), B["ear"][1]), (B["ear"][0], B["ear"][1]), (B["ear"][0] - 30, u1), (case_h(u1) + k, u1)])


def slot():
    """Opening of the cables in wall, cover and bracket, (h, u)."""
    h, u, w, long = BRACKET["slot"]
    return [(float(a), float(b)) for a, b in E.rounded([(h - w / 2, u - long / 2), (h + w / 2, u - long / 2), (h + w / 2, u + long / 2), (h - w / 2, u + long / 2)], [w / 2 - 0.1] * 4)]


def case_leg():
    """(x, u) with u along the lean divided by its cosine: heights, not lengths."""
    B = BRACKET
    x0, x1, u0, u1 = B["t"] + 1.0, B["right"], B["u"], B["u"] + B["case_leg"]
    return Polygon([(x0, u0), (x1 - 40, u0), (x1, u0 + 30), (x1, u1), (x0, u1)])


def _slab(P, poly, origin, ax, ay, t, into):
    """Sheet of thickness t with its lower side at origin, growing in direction `into`."""
    if np.cross(ax, ay) @ into < 0:
        origin = origin + into * t
    P.prism([float(v) for v in origin], list(ax), list(ay), [tuple(map(float, q)) for q in poly.exterior.coords[:-1]], t)


def on_case(x, a, u):
    """Point on the level u of the back of the case, a behind it."""
    return spot(x, a, (u - BACK[1]) / math.cos(math.radians(LEAN)))


def bracket():
    B, (up, back), P = BRACKET, axes(), M.Part("post_bracket", kind="machined", color=E.GREEN)
    t, c, zero, gap = B["t"], math.cos(math.radians(LEAN)), at(SIDE, 0, 0), 0.05
    lean = lambda poly: Polygon([(x, (u - BACK[1]) / c) for x, u in poly.exterior.coords])
    _slab(P, shelf(), zero + EU * B["u"] + EZ * gap + EH * gap, EZ, EH, t, EU)
    _slab(P, wall_leg(), zero + EZ * gap, EH, EU, t, EZ)
    _slab(P, lean(case_leg()), spot(0, gap, 0), EZ, up, t, back)
    (d0, x1), u1 = B["tab"], B["u"] + B["wall_leg"]
    _slab(P, lean(Polygon([(gap, B["u"] + d0), (x1, B["u"] + d0), (x1, u1 - 4), (gap, u1 - 4)])), spot(0, gap + t, 0), EZ, up, t, back)
    P.prism(list(at(SIDE - 1, 0, 0)), list(EH), list(EU), slot(), t + 2, op="cut")
    P.cyl(list(on_case(B["case_hole"][0], -1.0, B["case_hole"][1])), list(back), B["hole"], t + 2, op="cut")
    return ("post_bracket", P, None, "enclosure")


def cut(parts):
    """Hole for the three cables through wall and cover, and through the back of the case."""
    _, back = axes()
    for n, p, *_ in parts:
        if n in ("wall_right", "end_cover"):
            p.prism(list(at(E.Z[1] - 1, 0, 0)), list(EH), list(EU), slot(), 8, op="cut")
        elif n == "display_case":
            p.cyl(list(on_case(BRACKET["case_hole"][0], 0.5, BRACKET["case_hole"][1])), list(-back), BRACKET["hole"], 8, op="cut")


def tails():
    """The three cables from the side of the machine over the shelf into the case, plugged when the screen is mounted."""
    from . import coolant as K
    (h, u0, *_), (x, u1), out = BRACKET["slot"], BRACKET["case_hole"], []
    for i, ((dx, du), d) in enumerate(zip(BUNDLE, CABLES.values())):
        x0, row = 25.0, u0 + ROW[i]
        way = [at(SIDE + 0.5, h, row), at(SIDE + x0, h, row), at(SIDE + x0, 110.0, 291.0 + 7 * i), at(SIDE + x + dx, 55.0, u1 + du), on_case(x + dx, -6.0, u1 + du)]
        out += K.pieces(f"display_cable{i}", K.rounded([[p, r] for p, r in zip(way, (0.0, 21.0, 40.0, 40.0, 0.0))], 6), d, E.BLACK, "enclosure")
    return out


def parts(folded=False):
    if folded:                                                   # the screen lies over the roof for shipping, the bracket is in the chip drawer
        return [*screen(at(*SHIP, E.TOP + 82.0), 0.0, 90.0)[0], *rests()]
    body, *_ = screen(spot(ZC - SIDE, -CASE[2], 0.0), 0.0, LEAN)
    return [bracket(), *tails(), *body]


def bundle(d):
    """Diameter of a round bundle of cables, usual rule 1.2 x root of the sum of squares."""
    return 1.2 * math.sqrt(sum(q * q for q in d))


if __name__ == "__main__":
    print(f"screen {sum(MASS.values()):.1f} kg, reaches {ZC + CASE[0] / 2 - SIDE:.0f} mm past the side, machine {ZC + CASE[0] / 2 - E.Z[0] + E.TW + E.GAP + E.CAP_L:.0f} mm wide in use")
