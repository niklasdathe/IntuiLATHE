"""Everything around the working parts of the chosen lathe: side walls, lid, pull-out tub, dry end modules.

python3 -m design.enclosure [--fit]  prints volumes and cost; --fit adds clearances, collision check and renders

The bed is back, floor and front edge of the machine; two side walls are glued to its ends and give the profile that lid
and end modules share. Modules come off without tools or with four screws: tub (chips, coolant, pump, filter), lid,
drive module (spindle motor, belt, bar tube, electronics), end plate.
Bench frame: h to the rear, u up from the bench, z along the spindle (ISO 841), all mm.
"""
from __future__ import annotations

import math
import sys

import numpy as np
from shapely.geometry import Point, Polygon, box

from intuilathe.cost import Cost
from intuilathe.params import ROOT

from . import concept
from . import spindle as SP
from .concept import BOX_T, MOTOR_BOX

M, Q = concept.M, concept.Q
R2 = math.sqrt(2)
T, TW = 1.5, concept.T_WALL                       # covers; side walls
Z = M.BED_Z                                   # inside of the side walls
HF, HB = -181.0, 336.6                        # front and back of the profile
TOP, SLOPE = 498.0, 437.0                     # roof; the lid front runs along u = h + SLOPE, parallel to the bed; 12 more than before, for the motor cover of the finished turret
SILL = 118.0                                  # lower edge of the lid, upper edge of the tub front
CAP_L, CAP_R, GAP_R = 25.5, 1.5, 1.5                      # depth of the left cover over belt and scanner pocket; thickness of the flat right one and of the foam behind it
PLATE = {"u": (176.0, 222.0), "z": (Z[0] + 24.0, Z[0] + 148.0)}                  # name plate on the front of the lid
GAP, HEM = 4.0, 12.0                          # one shadow gap between all outer panels; edges folded back, so the sheet looks solid
BACK_LOW, BACK_H = 330.0, HB + 0.2            # lower edge of the back sheet, on the back wall of the bed, and its outside
LID = {"kg": 6.7, "at": (-21.0, 353.0)}      # with window and handle, mass and centre (h, u) of the solids of `lid`, balls and frame added; checked in tests/test_lid.py
SILL_IN, SILL_FALL = 22.5, 3.0                # upper edge of the tub front: width inwards and its fall, so that drops run into the drawer with the lid open too
TOE = 18.0                                    # the plinth stands back, the body seems to float
R, BOT = 30.0, -4.7                          # outer corner radius and lower edge of the profile
TUB = {"h": (HF + 21.0, 38.0), "u": (3.0, 62.0), "z": (Z[0] + 4, Z[1] - 4)}      # settling tank
DRAWER_U, BACK = (66.0, 106.0), 98.0          # chip drawer on the tank, low rear wall under the chute
DRAWER_H = (HF + 15.0, 38.0)                  # it stands 6 mm over the front of the tank, so the edge of the tub front drips into it
LEVEL, WEIR, WEIR_Z = 45.0, 47.0, Z[1] - 115.0       # coolant depth in the tank; the weir keeps settled fines out of the clean end
CHUTE = ((45.8, 116.0), (18.0, 101.0))         # upper end touches the front of the bed (h 45.9): a gap there leads coolant behind the tank
PULLEY = (SP.PM["dp"], SP.PS["dp"])          # 32 and 48 teeth, 5 mm pitch: 1.5 : 1, more would push the back-EMF over the 220 V supply
SAND_X, SAND_D, SAND_Z = concept.SAND_X, concept.SAND_D, concept.SAND_Z
# Look: reseda green (RAL 6011, the machine-tool paint of DIN 1844), bright steel, black ball handles; hex values approximate
GREEN, BLACK, INNER, STEEL, GLASS, METAL, DRY = "#68825b", "#23272a", "#dcd9cc", "#d5d9dc", "#8fb9cf", "#a7afb6", "#3b6ea5"
POSES = ("cut", "chuck", "bore", "scan", "scan_end", "scan_long", "scan_long_start", "master", "tailstock", "tailstock_near", "drill", "swing", "swing_master")


def xy(h, u):
    s = Q.BENCH / R2
    return ((h + u + s) / R2, (-h + u + s) / R2)


def quad(h, u):
    return [(h[0], u[0]), (h[1], u[0]), (h[1], u[1]), (h[0], u[1])]


def poly(P, pts, z, op="join"):
    P.prism([0, 0, z[0]], [1, 0, 0], [0, 1, 0], [xy(*p) for p in pts], z[1] - z[0], op=op)


def body(name, color, quads=(), cuts=(), opacity=1.0, group="enclosure"):
    """quads, cuts: (points in (h, u), (z0, z1))"""
    P = M.Part(name, kind="machined", color=color, opacity=opacity)
    for p, z in quads:
        poly(P, p, z)
    for p, z in cuts:
        poly(P, p, z, "cut")
    return (name, P, None, group)


def rounded(pts, radii, n=6):
    """Polygon with rounded corners."""
    out = []
    for i, (p, r) in enumerate(zip(pts, radii)):
        a, b = np.subtract(pts[i - 1], p), np.subtract(pts[(i + 1) % len(pts)], p)
        a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
        if not r:
            out.append(tuple(p))
            continue
        half = math.acos(np.clip(a @ b, -1, 1)) / 2
        c = np.add(p, (a + b) / np.linalg.norm(a + b) * r / math.sin(half))
        s, e = np.add(p, a * r / math.tan(half)) - c, np.add(p, b * r / math.tan(half)) - c
        a0 = math.atan2(s[1], s[0])
        d = (math.atan2(e[1], e[0]) - a0 + math.pi) % (2 * math.pi) - math.pi
        out += [(c[0] + r * math.cos(a0 + d * k / n), c[1] + r * math.sin(a0 + d * k / n)) for k in range(n + 1)]
    return out


def profile(inset=0.0):
    """Side view that walls, lid and end modules share."""
    i = inset
    s = SLOPE - i * R2
    pts = [(HF + i, BOT + i), (HB - i, BOT + i), (HB - i, TOP - i), (TOP - i - s, TOP - i), (HF + i, HF + i + s)]
    return rounded(pts, [8 - min(i, 6), 8 - min(i, 6), R - i, 2 * R - i, 2 * R - i])


def lid_line(inset=0.0):
    """Front, slope and roof of the lid from the sill to the hinge."""
    p = profile(inset)
    i = next(k for k, q in enumerate(p) if q[1] > TOP - inset - 1e-6 and q[0] < HB - R - 1)
    return [(HB - R - 14, TOP - inset), *p[i:], (HF + inset, SILL)]


# Lid: three pieces of rolled hinge (Pinet, steel, 25 mm wide open, 1 mm thick, read at rs-online.com; knuckle of 4.5 mm assumed) on the roof, riveted to lid and back sheet.
# Between them there is room for belts and foam of the packed machine. Two gas springs 15/6, 285 mm long, stroke 110, 100 N (sizes read at kaufland.de) end the way of the lid.
HINGE = {"pieces": ((-175.0, -35.0), (116.0, 256.0), (405.0, 545.0)), "h": HB - R - 13.5, "u": TOP + 2.27, "knuckle": 4.5, "leaf": (12.5, 1.0), "rivets": (16.0, 52.0, 88.0, 124.0), "row": 7.5}
OPEN_DEG = 78.0
SPRING = {"long": 285.0, "stroke": 110.0, "N": 100.0, "rise": 1.27, "tube": 15.0, "rod": 6.0, "eye": (16.0, 10.0, 8.0), "wall": 18.0, "foot": ((-36.0, 18.0), (-20.5, 4.5)), "plate": 5.0, "ear_web": (8.5, 4.0),
          "on_wall": ((131.6, 308.4), (32.0, 408.0)), "on_lid": ((215.0, 466.0), (195.0, 474.0))}      # (h, u) of the pins, left and right; foot: plate around the pin, machine X and Y from it; plate: thickness of foot and ear; ear_web: from the middle of the spring to the web, and its thickness; rise: force when pushed in, share (assumed)
TAB = {"h": (HB - R - 11.5, HB - R - 0.6), "out": 16.0, "screw": 9.5}      # of each side wall, folded inwards under the back sheet


def turned(pts, deg):
    a, ho, uo = math.radians(deg), HINGE["h"], HINGE["u"]
    return [(ho + (h - ho) * math.cos(a) + (u - uo) * math.sin(a), uo - (h - ho) * math.sin(a) + (u - uo) * math.cos(a)) for h, u in pts]


HANDLE = {"bar": 14.0, "post": 12.0, "hole": 5.5, "reach": 28.5, "length": 300.0, "in": 28.0,          # reach: outside of the sheet to the middle of the bar; in: posts from the ends of the bar
          "on": {"lid": (HF, SILL + 36), "tub": (HF - T, 72.0)}}                    # outside of the sheet, height
HANDLE["seat"] = math.sqrt(HANDLE["bar"] ** 2 - HANDLE["post"] ** 2) / 2             # the post stands on a flat of its own width: distance of the flat from the middle of the bar


def handle(name, deg=0.0):
    """Bright bar with black balls at both ends on two posts, on the front. One screw M5 from inside passes sheet and post and holds in the bar (fastening.screws);
    a post may turn about its own axis, the bar can not."""
    H = HANDLE
    (face, u), length = H["on"][name], H["length"]
    zm, h = (Z[0] + Z[1]) / 2, face - H["reach"]
    ax = lambda p: xy(*turned([p], deg)[0])
    bar, posts, balls = (M.Part(f"{name}_{n}", kind=k, color=c) for n, k, c in (("bar", "machined", STEEL), ("posts", "machined", STEEL), ("balls", "bought", BLACK)))
    bar.cyl([*ax((h, u)), zm - length / 2], [0, 0, 1], H["bar"], length)
    a, b = ax((h, u)), ax((face - 0.05, u))
    d = [(b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b), 0]
    for q in (-1, 1):
        p = np.array([*a, zm + q * (length / 2 - H["in"])]) + np.array(d) * H["seat"]
        bar.prism(list(p), [0, 0, 1], [d[1], -d[0], 0], [(-6.2, -8), (6.2, -8), (6.2, 8), (-6.2, 8)], 8, op="cut")
        posts.cyl(list(p), d, H["post"], math.dist(a, b) - H["seat"]), posts.cyl(list(p - np.array(d)), d, H["hole"], 40, op="cut")
        balls.sphere([*a, zm + q * (length / 2 + 9)], 14) if q < 0 else balls.sphere([*a, zm + q * (length / 2 + 9)], 14)
    balls.cyl([*a, zm - length / 2 - 9], [0, 0, 1], 7, length + 18)
    return [(q.name, q, None, "enclosure") for q in (bar, posts, balls)]


def round_hole(P, ends, z, r):
    """Cut with rounded corners through a sheet; ends: two points (h, u) on the sheet, across z."""
    a, b = (np.array([*xy(*q), 0.0]) for q in ends)
    e = (b - a) / np.linalg.norm(b - a)
    n = np.cross(e, [0, 0, 1.0])
    L = np.linalg.norm(b - a)
    P.prism([*(a - 15 * n)], [*e], [0, 0, 1], rounded([(0, z[0]), (L, z[0]), (L, z[1]), (0, z[1])], [r] * 4), 30.0, op="cut")


LIP, BULB = 27.5, 7.0                         # drip lip of the lid behind the front; rubber bulb, pressed from 9 to 7 mm


def seals(deg=0.0):
    """EPDM profiles pushed on or glued: around the opening of the lid on both walls, on the tub, under the hinge joint (glued to the back sheet and over the rivets, the lid closes on it), between tub and walls."""
    out = []
    keep = Polygon([(HF - 1, SILL + T), (HB - R - 26, SILL + T), (HB - R - 26, TOP + 1), (HF - 1, TOP + 1)])
    strip = Polygon(profile(T + 0.03)).difference(Polygon(profile(T + BULB))).intersection(keep)
    strip = max(getattr(strip, "geoms", [strip]), key=lambda g: g.area)
    for i, z in enumerate(((Z[0] - TW + 0.1, Z[0] + 3), (Z[1] - 3, Z[1] + TW - 0.1))):
        out.append(body(f"seal_wall{i}", BLACK, [(list(strip.exterior.coords)[:-1], z)]))
    out.append(body("seal_tub", BLACK, [(turned(quad((HF + 2, HF + HEM - 0.5), (SILL - GAP + 0.02, SILL - 0.02)), deg), (Z[0] - TW, Z[1] + TW))]))      # sits on the lid, so nothing stands on the tub when it is open
    out.append(body("seal_hinge", BLACK, [(quad((HB - R - 25, HB - R - 1.5), (TOP - T - 4, TOP - T - 0.03)), (Z[0] + 16.5, Z[1] - 16.5))]))
    for i, z in enumerate(((Z[0] - TW + 0.1, Z[0] - 0.1), (Z[1] + 0.1, Z[1] + TW - 0.1))):
        out.append(body(f"seal_front{i}", BLACK, [(quad((HF + 0.03, HF + 8.9), (32.0, SILL - GAP - T - 1.5)), z)]))
    return out


def lid(deg=0.0):
    z = (Z[0] - TW, Z[1] + TW)
    ring = lid_line() + lid_line(T)[::-1]
    a, b = (HF + 34.0, HF + 34.0 + SLOPE), (TOP - 26 - SLOPE, TOP - 26)       # window ends along the slope
    n = (-1 / R2, 1 / R2)
    band = lambda p, q, t0, t1: [(p[0] + n[0] * t0, p[1] + n[1] * t0), (q[0] + n[0] * t0, q[1] + n[1] * t0),
                                 (q[0] + n[0] * t1, q[1] + n[1] * t1), (p[0] + n[0] * t1, p[1] + n[1] * t1)]
    w = (Z[0] + 60, Z[1] - 60)
    k = 14 / R2
    L = body("lid", GREEN, [(turned(ring, deg), z)])
    # lower edge folded inwards: presses on the rubber on the tub and ends in a drip lip inside the chip drawer, so the tub comes out only with the lid open
    poly(L[1], turned([(HF + T / 2, SILL), (HF + LIP, SILL), (HF + LIP, SILL + T), (HF + T / 2, SILL + T)], deg), (Z[0] + 11, Z[1] - 11))
    poly(L[1], turned([(HF + LIP - T, SILL - 8), (HF + LIP, SILL - 8), (HF + LIP, SILL + T / 2), (HF + LIP - T, SILL + T / 2)], deg), (Z[0] + 11, Z[1] - 11))
    round_hole(L[1], turned([(a[0] + k, a[1] + k), (b[0] - k, b[1] - k)], deg), (w[0] + 14, w[1] - 14), 20.0)
    G = body("window", GLASS, [(turned(band(a, b, -T - 6, -T), deg), w)], opacity=0.35)
    # black border printed on the pane: hides tape and clamp strips, the pane presses outwards against the sheet
    F = body("window_frame", BLACK, [(turned(band(a, b, -T - 6.6, -T - 6.01), deg), w)])
    round_hole(F[1], turned([(a[0] + 2 * k, a[1] + 2 * k), (b[0] - 2 * k, b[1] - 2 * k)], deg), (w[0] + 28, w[1] - 28), 14.0)
    N = body("name_plate", STEEL, [(turned(quad((HF - 1.6, HF - 0.01), PLATE["u"]), deg), PLATE["z"])])
    return [L, G, F, N, *handle("lid", deg)]


def hinges(deg=0.0):
    """Leaves and knuckles; the pin is the pivot of the lid."""
    ho, uo, (w, t), r = HINGE["h"], HINGE["u"], HINGE["leaf"], HINGE["knuckle"] / 2
    lo = uo - r
    A, B = M.Part("hinge_fixed", kind="bought", color=STEEL), M.Part("hinge_lid", kind="bought", color=STEEL)
    for a, b in HINGE["pieces"]:
        poly(A, quad((ho + r + 0.03, ho + w), (lo, lo + t)), (a, b))
        A.cyl([*xy(ho, uo), a], [0, 0, 1], 2 * r, b - a)
        poly(B, turned(quad((ho - w, ho - r - 0.03), (lo, lo + t)), deg), (a, b))
    return [(A.name, A, None, "enclosure"), (B.name, B, None, "enclosure")]


def spring_ends(deg=0.0):
    """Pins of both gas springs: [(on the wall, on the lid, z, +1 or -1 = away from the wall)]."""
    return [(np.array(a), np.array(turned([b], deg)[0]), z, d) for a, b, z, d in zip(SPRING["on_wall"], SPRING["on_lid"], (Z[0] + SPRING["wall"], Z[1] - SPRING["wall"]), (1, -1))]


PIN = {"l": 21.0, "deep": 10.0}               # length of the four pins, one part for foot and ear, and depth of the thread M4 in their end; the screw that clamps a pin holds the foot as well


def pin(P, at, z, up, length):
    """Pin that stands on the face of a plate at z and points along up; hole and screw: fastening.screws."""
    P.cyl([*at, z + up * 0.02], [0, 0, up], SPRING["eye"][2], length)


def gas_springs(deg=0.0):
    """Two gas springs with eyes, rod down; a foot of 5 mm steel under a pin on each wall, an ear with a pin under the lid."""
    S, F, H, PF, PE = (M.Part(n, kind=k, color=c) for n, k, c in (("gas_springs", "bought", BLACK), ("gas_feet", "machined", METAL), ("gas_ears", "machined", METAL), ("gas_foot_pins", "machined", STEEL), ("gas_ear_pins", "machined", STEEL)))
    D, wide, hole = SPRING["eye"]
    both = lambda z, d, a, b: tuple(sorted((z + d * a, z + d * b)))
    for (a, b, z, d), (hb, ub) in zip(spring_ends(deg), SPRING["on_lid"]):
        e = (b - a) / np.linalg.norm(b - a)
        full, tube = np.linalg.norm(b - a), SPRING["long"] - SPRING["stroke"] - 2 * 22.0
        at = lambda s: [*xy(*(a + e * s)), z]
        v = [*(np.array(xy(*b)) - np.array(xy(*a))) / full, 0]
        for q in (a, b):
            S.cyl([*xy(*q), z - wide / 2], [0, 0, 1], D, wide)
        S.cyl(at(D / 2 - 1), v, SPRING["rod"], full - 22.0 - tube)
        S.cyl(at(full - 22.0 - tube), v, SPRING["tube"], tube), S.cyl(at(full - 22.5), v, 10.0, 22.5 - D / 2 + 1)
        for q in (a, b):
            S.cyl([*xy(*q), z - wide / 2 - 1], [0, 0, 1], hole + 0.1, wide + 2, op="cut")
        n0, (h0, web) = SPRING["plate"] + 0.03 - SPRING["wall"], SPRING["ear_web"]
        # foot: plate on the wall, under the pin of 8 mm; one sunk screw from outside clamps both on the wall and carries no turning moment, because the spring pushes through its axis
        (x0, x1), (y0, y1), (x, y), (lo, hi) = *SPRING["foot"], xy(*a), both(z, d, 0.03 - SPRING["wall"], n0)
        F.box([x + x0, y + y0, lo], [x + x1, y + y1, hi])
        pin(PF, xy(*a), z + d * n0, d, PIN["l"])
        # ear: plate under the roof of the lid, one screw above the spring; web beside the spring, pin towards the wall
        r = 10.0
        poly(H, turned(quad((hb - 20, hb + 20), (TOP - T - SPRING["plate"], TOP - T - 0.03)), deg), both(z, d, -5.0, 19.0))
        poly(H, turned([(hb - r, TOP - T - 4.9), (hb - r, ub), (hb - r * 0.7, ub - r * 0.7), (hb, ub - r), (hb + r * 0.7, ub - r * 0.7), (hb + r, ub), (hb + r, TOP - T - 4.9)], deg), both(z, d, h0, h0 + web))
        pin(PE, xy(*b), z + d * h0, -d, PIN["l"])
    return [(P.name, P, None, "enclosure") for P in (S, F, H, PF, PE)]


def lid_forces():
    """Lid with its window: mass, centre, and along its way the hand force at the handle; load on the hinges. Mass and springs calculated from the drawing, force of the springs from the shop."""
    m, h, u = LID["kg"], *LID["at"]
    out = []
    for deg in np.arange(0.0, OPEN_DEG + 0.1, 2.0):
        q = turned([(h, u)], deg)[0]
        weight, push = m * 9.81 * (HINGE["h"] - q[0]), 0.0
        force = np.array([0.0, -m * 9.81])
        for a, b, *_ in spring_ends(deg):
            n = np.linalg.norm(b - a)
            N = SPRING["N"] * (1 + (SPRING["rise"] - 1) * (SPRING["long"] - n) / SPRING["stroke"])
            r, d = np.array([HINGE["h"], HINGE["u"]]) - a, (b - a) / n
            push += N * (d[1] * r[0] - d[0] * r[1])
            force += N * d
        grip = math.dist((HF - HANDLE["reach"], SILL + 36), (HINGE["h"], HINGE["u"]))
        out.append((float(deg), float(weight), float(push), float((weight - push) / grip), float(np.hypot(*force))))
    return out


def tub():
    h, u, z = TUB["h"], TUB["u"], TUB["z"]
    f = (HF - T, HF)
    wide = (Z[0] - TW, Z[1] + TW)
    tank = body("tank", METAL, [(quad(h, u), z)], [(quad((h[0] + T, h[1] - T), (u[0] + T, u[1] + 1)), (z[0] + T, z[1] - T))])
    poly(tank[1], quad((h[0] + T / 2, h[1] - T / 2), (u[0] + T / 2, u[0] + WEIR)), (WEIR_Z, WEIR_Z + T))
    (a, b), d = DRAWER_U, DRAWER_H
    slots = [(quad((x, x + 56), (a - 1, a + T + 1)), (q, q + 3)) for q in np.arange(z[0] + 20, WEIR_Z - 20, 24.0) for x in (-152.0, -89.0, -26.0)]      # clear of both folds
    dr = body("chip_drawer", METAL, [(quad(d, (a, a + T)), z), (quad((d[1] - T, d[1]), (a, BACK)), z), (quad((d[0], d[0] + T), (a, b)), z),
                                     *[(quad(d, (a, BACK)), (q, q + T)) for q in (z[0], z[1] - T)]], slots)
    front = body("tub_front", GREEN, [(quad(f, (30.0, SILL - GAP)), wide), ([(HF - T / 2, SILL - GAP - T), (HF + SILL_IN, SILL - GAP - SILL_FALL - T), (HF + SILL_IN, SILL - GAP - SILL_FALL), (HF - T / 2, SILL - GAP)], wide), (quad((HF - T / 2, HF + TOE + T), (30.0, 30.0 + T)), (Z[0] + 0.5, Z[1] - 0.5))])
    stops = body("sill_stops", BLACK, [(quad((HF + SILL_IN - 4, HF + SILL_IN), (SILL - GAP - SILL_FALL + 0.55, SILL - GAP - SILL_FALL + 4)), q)      # rubber, or the water at both ends falls between wall and drawer
                                       for q in ((wide[0] + 0.1, Z[0] + 8), (Z[1] - 8, wide[1] - 0.1))])
    plinth = body("tub_plinth", BLACK, [(quad((HF + TOE, HF + TOE + T), (u[0] - 4, 29.99)), wide)])
    from . import coolant
    l, w, hi = coolant.P["pump"]["size"]
    pump = body("pump", DRY, [(quad((-88 - w, -88), (u[0] + T + 1, u[0] + T + 1 + hi)), (Z[1] - 15 - l, Z[1] - 15))])
    filt = body("filter", "#d9d2b0", [(quad((-60, 10), (u[0] + T + 1, u[0] + 50)), (Z[1] - 80.5, Z[1] - 5.5))])
    return [tank, dr, front, stops, plinth, *handle("tub"), pump, filt]


HS = M.HS_X + M.HS_TS / 2                    # half width of the headstock


def collar():
    """Outside of the ring around the spindle and, below it, around belt and front of the encoder."""
    room = Point(0, 0).buffer(57.0, 24).union(box(-51.8, SP.G["encoder_at"]["plate_y"][0] - 13.8, 51.8, 0))
    return list(room.exterior.coords)[:-1]


def collar_roof():
    """Section of the sheet that roofs the pit behind the headstock: from its side wall tangent to the ring."""
    x = M.HS_X + M.HS_TS / 2
    return [(55.3, 13.7), (x, -60.0), (x, M.Y_FACE), (x - T, M.Y_FACE), (x - T, -60.4), (53.7, 13.7)]


def drive():
    """Left end, dry and only 28 mm deep: belt of the spindle, bar tube. The motor sits in its box in the bed, the electronics in the bays at the back."""
    z0 = Z[0] - TW
    zh = M.HS_Z[0] - M.HS_T / 2 - 0.2
    # Dry room between side wall and headstock: around the spindle, and below it around belt and front of the encoder
    P = M.Part("spindle_collar", kind="machined", color=INNER)
    P.prism([0, 0, Z[0]], [1, 0, 0], [0, 1, 0], collar(), zh - Z[0])
    P.prism([0, 0, Z[0]], [1, 0, 0], [0, 1, 0], collar_roof(), zh - Z[0])
    P.prism([0, 0, Z[0] - 1], [1, 0, 0], [0, 1, 0], list(Polygon(collar()).buffer(-T).exterior.coords)[:-1], 60, op="cut")
    out = [("spindle_collar", P, None, "enclosure")]
    return out + SP.tail() + SP.motor(z0 + concept.FLANGE_IN) + SP.encoder((z0, Z[0]))


# Electronics: (bay, h, u, z). The servo drives stand upright; the manual (2.2) asks for 50 mm free above and below, the axis drives get 21 below and 4 to 60 under the sloping ceiling, so a fan moves the air and have the sizes of its figures 2-1 and 2-4:
# A6-400RS 40 wide, 170 high, 150 deep, front to the back of the machine; A6-1500RS 80 wide, 170 high, 182 deep, front to the right, 27 mm for its plugs. Sizes of the others and their sources: params/cables.yaml.
BOXES = {"spindle_drive": ("power", (246.2, 326.2), (62.0, 232.0), (303.0, 485.0)),
         "axis_drive_x": ("axes", (174.2, 324.2), (41.0, 211.0), (145.0, 185.0)), "axis_drive_z": ("axes", (174.2, 324.2), (41.0, 211.0), (195.0, 235.0)),
         # 24 V supply on the fold of the carrier. The room to its left stays free: a Mesa 7C81 with a Raspberry Pi (107 x 80 x 36) fits there for tests
         "power_supply": ("control", (184.0, 281.0), (22.0, 151.0), (50.85, 80.85)),
         # Main board flat on the back wall above the bay "control", plugs along its edges; mains board in the bay of the spindle drive, below it, and the inlet above it
         "main_board": ("channel", (339.4, 356.4), (172.0, 317.0), (-8.0, 102.0)), "mains_board": ("power", (245.5, 318.5), (16.0, 61.0), (340.0, 500.0)),
         "mains_inlet": ("power", (303.5, 363.5), (246.0, 280.0), (455.0, 511.5))}
BAY_FRONT = 332.0                             # h of the edge of the trays; their depth counts from here
DOOR_H = 26.5                                 # depth of the rear cover, 361.9 at the outside: the plugs of the axis drives need 36 mm before their fronts, the encoder plug of the spindle drive 34 (docs/cables.md)
COVER = {"u": (5.0, 432.0), "z": (-16.0, 556.0)}      # rear cover: closes the three bays and the channel in which all cables cross the back wall; reaches over the rear fold of the bed (u 403), where the cables of the chains come over it
NOTCH = {"z": (196.0, 334.0), "u": 424.0}      # opening in the lower edge of the back sheet, up to u, for the cables of both chains that come over the fold
SIDE_GATE = {"h": 351.0, "u": (320.0, 348.0)}      # open slot in the right edge of the rear cover, filled with a slotted rubber: the cables of the screen
CARRIER = {"h": (HB - 1.3 + 0.1, HB - 1.3 + 1.6), "u": (7.0, 326.0), "z": (-10.0, 109.0), "out": ((139.0, 171.0), (50.0, 110.0))}      # 1.5 mm sheet that holds main board, 24 V supply and fan, wired on a bench; "out": (u, z) of the corner cut out for the cables of the bay
FAN = {"size": 60.0, "deep": 25.0, "hole": 56.0, "at": {"control": (102.0, 40.0), "axes": (268.0, 191.0), "power": (266.0, 407.5)}}          # u and z of the middle, against the inside of the rear cover but held by the carrier and by a strap across the opening, so that no wire goes to the cover
GUARD = {"slot": 4.0, "pitch": 5.5, "web": 2.0}         # finger guard over each fan: slots cut into the cover itself. ISO 13857, table 4: a slot up to 4 mm wide lets a finger tip in by less than 2 mm (from memory, unverified)
VENT = {"u": (22.0, 54.0), "pitch": 8.0, "slot": 4.0, "mat": 8.0, "z": {"axes": (131.0, 251.0), "power": (330.0, 486.0)}}                   # inlets below the drives, filter mat behind them


def guard():
    """Slots of the finger guard over a fan: [((u0, u1), (z0, z1))] from the middle of the fan, inside a circle of FAN["hole"], in two halves with a web between them."""
    r, w, out = FAN["hole"] / 2, GUARD["slot"] / 2, []
    n = int((r - w) / GUARD["pitch"])
    for d in (GUARD["pitch"] * k for k in range(-n, n + 1)):
        end = math.sqrt(r * r - (abs(d) + w) ** 2)
        out += [((d - w, d + w), z) for z in ((-end, -GUARD["web"] / 2), (GUARD["web"] / 2, end))]
    return out


def bay_shape(name, inside=False):
    """Corners of a tray across the spindle in (h, u): its outside, or the room inside it, open to the back."""
    q = [(BAY_FRONT - d, u) for d, u in concept.bay_section(name)]
    if not inside:
        return [(HB - 1.3 - S5, q[0][1]), *q[1:-1], (HB - 1.3 - S5, q[-1][1])]
    p = Polygon([(HB + 9, q[0][1]), *q[1:-1], (HB + 9, q[-1][1])]).buffer(-concept.BOX_T, join_style="mitre")
    return list(p.exterior.coords)[:-1]


def bays():
    """Trays for the electronics, open to the back, the carrier with its boards, the fans, one rear cover over all of them, and the way of the air from the motor box."""
    out = [body(n, DRY, [(quad(h, u), z)], group="drive") for n, (_, h, u, z) in BOXES.items() if n not in ("main_board", "mains_board")] + boards()
    back = HB - 1.3                                                  # outside of the back wall
    rear, t, o = [1 / R2, -1 / R2, 0], concept.BOX_T, back + 0.1
    (lo, hi), (a, b) = COVER["u"], COVER["z"]
    D = body("back_cover", GREEN, [(quad((o, o + DOOR_H), (lo, hi)), (a, b))], [(quad((o - 1, o + DOOR_H - T), (lo + T, hi - T)), (a + T, b - T))])
    poly(D[1], quad((o - 1, BACK_H + 0.1), (BACK_LOW - 1, hi + 1)), (a - 1, b + 1), "cut")          # its upper part stands on the back sheet
    poly(D[1], quad((o - 1, SIDE_GATE["h"]), SIDE_GATE["u"]), (b - T - 1, b + 1), "cut")
    for name, ((u0, u1), (z0, z1)) in concept.BAY.items():
        P = body(f"bay_{name}", INNER, [(bay_shape(name), (z0, z1))], [(bay_shape(name, True), (z0 + t, z1 - t))], group="structure")
        if name == "control":
            poly(P[1], concept.air_hole(), (z0 - 1, z0 + t + 1), "cut")
        uf, zf = FAN["at"][name]
        for (ua, ub), (za, zb) in guard():
            poly(D[1], quad((o + DOOR_H - T - 1, o + DOOR_H + 1), (uf + ua, uf + ub)), (zf + za, zf + zb), "cut")
        F = body(f"bay_fan_{name}", BLACK, [(quad((o + DOOR_H - T - FAN["deep"] - 0.05, o + DOOR_H - T - 0.05), (uf - FAN["size"] / 2, uf + FAN["size"] / 2)), (zf - FAN["size"] / 2, zf + FAN["size"] / 2))], group="drive")
        F[1].cyl([*xy(o - 20, uf), zf], rear, FAN["hole"], 40, op="cut")
        F[1].cyl([*xy(o + DOOR_H - T - 20, uf), zf], rear, 24, 16)
        out += [P, F]
        if name in VENT["z"]:
            (va, vb), (za, zb) = VENT["u"], VENT["z"][name]
            for k in range(int((vb - va) / VENT["pitch"]) + 1):
                q = va + k * VENT["pitch"]
                poly(D[1], quad((o + DOOR_H - T - 1, o + DOOR_H + 1), (q - VENT["slot"] / 2, q + VENT["slot"] / 2)), (za, zb), "cut")
            out.append(body(f"bay_filter_{name}", "#c9c8c0", [(quad((o + DOOR_H - T - 0.05 - VENT["mat"], o + DOOR_H - T - 0.05), (va - 7, vb + 7)), (za - 6, zb + 6))], group="drive"))
    _, _, (ua, ub), (za, zb) = BOXES["mains_inlet"]
    poly(D[1], quad((o + DOOR_H - T - 1, o + DOOR_H + 1), (ua - 0.5, ub + 0.5)), (za - 0.5, zb + 0.5), "cut")      # the inlet looks through the cover, which comes off only with the mains plug pulled
    out += [D, carrier(), *fan_straps()]
    a, b = MOTOR_BOX["spindle"][1][1], concept.BAY["control"][1][0]
    out.append(body("air_duct", "#8b7765", [(concept.air_hole(t), (a + 0.02, b - 0.02))], [(concept.air_hole(), (a - 1, b + 1))], group="structure"))
    return out


PLUG_BOARDS = {"axis_drive_x": ((324.7, 353.0), (122.0, 169.4), (176.0, 193.9)), "axis_drive_z": ((324.7, 353.0), (122.0, 169.4), (226.0, 243.9)), "spindle_drive": ((306.0, 326.0), (84.6, 132.0), (485.3, 508.7))}      # (h, u, z) of the small boards with the D-sub HD 44 on plug CN1


def boards():
    """Main board and mains board with their tallest parts, inside the room that BOXES keeps for them, and the plug boards of the drives. Not laid out: places on the boards are ours."""
    from .cables import guides
    (h0, h1), (u0, u1), (z0, z1) = BOXES["main_board"][1:]
    top, blocks = h0 + 1.0, [(quad((h0, h0 + 1.6), (u0, u1)), (z0, z1)),
                             (quad((h0 + 1.0, h0 + 7.0), (205.0, 260.0)), (20.0, 60.0)), (quad((h0 + 1.0, h0 + 3.0), (225.0, 235.0)), (76.0, 86.0)), (quad((h0 + 1.0, h0 + 11.0), (180.0, 194.0)), (4.0, 24.0))]          # Linux module, RP2350, coil of the 5 V converter; all parts reach 0.6 mm into the board, so that the solids join
    near = lambda p: all(a - 4.0 < q < b + 4.0 for q, (a, b) in zip(p, BOXES["main_board"][1:]))
    ends = [p for runs in guides().values() for _, q in runs for p in (q[0], q[-1]) if near(p)]
    for h, u, z in ends:                                             # a plug at the end of each cable
        a, b = (z - 5.5, z + 5.5), (u - 5.5, u + 5.5)
        blocks.append((quad((top, h1), (u0 + 0.4, u0 + 13.0)), a) if u < u0 else (quad((top, h1), (u1 - 13.0, u1 - 0.4)), a) if u > u1 else (quad((top, h1), b), (z1 - 13.0, z1 - 0.4)))      # 0.4 behind the edge of the board
    out = [body("main_board", DRY, blocks, group="drive")]
    (h0, h1), (u0, u1), (z0, z1) = BOXES["mains_board"][1:]
    tall = [(z0 + 8.0, z0 + 42.0, h1 - 2.0), (z0 + 44.0, z0 + 72.0, h1 - 2.0), (z0 + 78.0, z0 + 112.0, 290.0), (z0 + 116.0, z0 + 150.0, 290.0)]          # plugs of the cables, two relays
    out.append(body("mains_board", DRY, [(quad((h0, h0 + 1.6), (u0, u1)), (z0, z1)), *((quad((h0 + 1.0, h), (u0 + 6.0, u1 - 4.0)), (a, b)) for a, b, h in tall)], group="drive"))
    return out + [body(f"plug_board_{n.split('_')[-1] if n.startswith('axis') else 'spindle'}", DRY, [(quad(h, u), z)], group="drive") for n, (h, u, z) in PLUG_BOARDS.items()]


def carrier():
    """One sheet: its web lies on the back wall around the bay "control" and carries main board and fan, one fold reaches into the bay behind the 24 V supply."""
    (h0, h1), (u0, u1), (z0, z1), ((n0, _), (nz, _)) = (CARRIER[k] for k in ("h", "u", "z", "out"))
    uf, zf = FAN["at"]["control"]
    s = FAN["size"] / 2 + 0.3
    folds = [(quad((BOXES["power_supply"][1][0], h1), (24.0, n0 - 4.0)), (80.9, 82.4))]
    P = body("carrier", STEEL, [(quad((h0, h1), (u0, u1)), (z0, z1)), *folds], [(quad((h0 - 1, h1 + 1), (n0, CARRIER["out"][0][1])), (nz, z1 + 1)), (quad((h0 - 1, h1 + 1), (uf - s, uf + s)), (zf - s, zf + s)),
                                                                                        (quad((h0 - 1, h1 + 1), (u0 - 1, 17.6)), (z0 - 1, -1.0)),                      # clear of a screw of the rear cover
                                                                                        (quad((h0 - 1, h1 + 1), (u0 - 1, n0 + 1)), (82.4, z1 + 1))], group="drive")          # the fold is bent up from this edge
    for u in (180.0, 309.0):
        for z in (0.0, 94.0):
            P[1].cyl([*xy(h1 - 0.1, u), z], [1 / R2, -1 / R2, 0], 7.0, BOXES["main_board"][1][0] - h1 + 0.05)          # posts of the main board
    return P


def fan_straps():
    """Holders of the other two fans: a sheet screwed to the back wall above the opening, with the fan through it."""
    out, h0, s = [], CARRIER["h"][0], FAN["size"] / 2
    for name in ("axes", "power"):
        uf, zf = FAN["at"][name]
        around = [(quad((h0 - 1, CARRIER["h"][1] + 1), (uf - s - 0.3, uf + s + 0.3)), (zf - s - 0.3, zf + s + 0.3))]
        out.append(body(f"fan_strap_{name}", STEEL, [(quad(CARRIER["h"], (uf - s - 7, FAN_SCREW + 8)), (zf - s - 6, zf + s + 6))], around, group="drive"))
    return out


FAN_SCREW = 308.0                             # u of the two screws of each holder


S5 = 5.2                                      # thickness of the bed sheet and glue


COVER_SLOTS = {"n": 12, "h": (150.0, 320.0), "u": 340.0, "pitch": 11.0, "wide": 4.0}


def cover_mat():
    """Filter mat behind the slots of the left cover."""
    s, a = COVER_SLOTS, Z[0] - TW - GAP - CAP_L + T
    return body("cover_filter", "#c9c8c0", [(quad((s["h"][0] + 2, s["h"][1] - 2), (s["u"] - 6, s["u"] + s["pitch"] * (s["n"] - 1) + s["wide"] + 6)), (a + 0.05, a + 0.05 + VENT["mat"]))], group="drive")


def cap(name, z, wall_at_low):
    """End module: folded cover with the shared profile, open towards the side wall."""
    a, b = z
    inner = (a + T, b + 1) if wall_at_low else (a - 1, b - T)
    P = body(name, GREEN, [(profile(), z)], [(profile(T), inner)])
    e = (b - T, b) if wall_at_low else (a, a + T)            # edge folded inwards, bright side of the shadow gap
    o, i = profile(T / 2), profile(T + HEM)                 # ring with a 1 mm slit in the corner that the toe cuts away
    poly(P[1], [*o, (o[0][0], o[0][1] + 1), (i[0][0], i[0][1] + 1), *i[::-1]], e)
    # toe: the front stands back below the plinth line, like the tub between the modules
    poly(P[1], quad((HF - 1, HF + TOE), (BOT - 1, 29.0)), (a - 1, b + 1), "cut")
    poly(P[1], quad((HF + 0.5, HF + TOE + T), (29.0, 29.0 + T)), (a, b))
    if wall_at_low:
        P[1].cyl([0, 0, a - 1], [0, 0, 1], BAR_SHUT["hole"], 4, op="cut")
        P[1].cyl([*bar_screws(True)[1], a - 1], [0, 0, 1], 3.4, 4, op="cut")          # for the screw of the shutter while it is open
        for k in range(COVER_SLOTS["n"]):                    # air for the spindle motor, with a filter mat behind
            u = COVER_SLOTS["u"] + COVER_SLOTS["pitch"] * k
            poly(P[1], quad(COVER_SLOTS["h"], (u, u + COVER_SLOTS["wide"])), (a - 1, a + 4), "cut")
    return P


# Shutter behind the bar opening of the left cover (#287): a strip on two screws M3. A bar can not stick out while it is shut. For a long bar in a support tube: take out the upper screw,
# turn the strip by 90 degrees about the lower one with a finger through the opening and put the screw into the hole beside it. Nothing stands out and nothing gets lost.
BAR_SHUT = {"hole": 35.0, "t": 2.0, "wide": 46.0, "end": 8.0, "r": 45.0, "gap": 0.05}      # r: screws from the spindle axis, outside the belt; end: from a screw to the end of the strip


def bar_screws(opened=False):
    """(pivot, lock) of the shutter in machine x and y."""
    r = BAR_SHUT["r"]
    return (0.0, -r), ((2 * r, -r) if opened else (0.0, r))


def bar_shutter(opened=False):
    B, (px, py), (qx, qy) = BAR_SHUT, *bar_screws(opened)
    n, w, e = np.array([qx - px, qy - py]) / (2 * B["r"]), B["wide"] / 2, B["end"]
    s, a, b = np.array([-n[1], n[0]]), np.array([px, py]) - n * e, np.array([qx, qy]) + n * e
    P = M.Part("bar_shutter", kind="machined", color=STEEL)
    P.prism([0, 0, Z[0] - TW - GAP - CAP_L + T + B["gap"]], [1, 0, 0], [0, 1, 0], [tuple(map(float, q)) for q in (a - s * w, b - s * w, b + s * w, a + s * w)], B["t"])
    return ("bar_shutter", P, None, "enclosure")


def trim():
    """Dark bottom of the shadow gaps beside the lid, and the set-back plinth of the end modules."""
    zl, zr = Z[0] - TW, Z[1] + TW
    toe = lambda z: quad((HF - 1, HF + TOE + T), (BOT - 1, 29.0))
    gaps = [body("reveal0", BLACK, [(profile(8.0), z)], [(profile(8.0 + HEM), (z[0] - 1, z[1] + 1)), (toe(z), (z[0] - 1, z[1] + 1))]) for z in ((zl - GAP, zl),)]
    gaps.append(body("reveal1", BLACK, [(profile(5.0), (zr, zr + GAP_R))], [(profile(5.0 + HEM), (zr - 1, zr + GAP_R + 1)), (toe(0), (zr - 1, zr + GAP_R + 1))]))     # foam strip
    ends = ((zl - GAP - CAP_L, zl - GAP),)
    return [*gaps, *[body(f"plinth{i}", BLACK, [(quad((HF + TOE, HF + TOE + T), (BOT + T + 0.05, 28.99)), (z[0] + T + 0.05, z[1] - T - 0.05))]) for i, z in enumerate(ends)]]


def _edge():
    """What the lid, its rubber and the front of the tub take away from the side walls."""
    lid_side = Polygon(quad((HF - 5, HB - R - 25.5), (SILL - 1, TOP + 5))).difference(Polygon(profile(T + BULB + 0.03)))
    g = max(getattr(lid_side, "geoms", [lid_side]), key=lambda q: q.area)
    return [list(g.exterior.coords)[:-1], quad((HF - 1, HF + 9), (-1, SILL)), quad((HF - 1, HF + SILL_IN + 1), (108, SILL)), quad((HF - 1, HF + TOE + T + 1), (-1, 31.9))]


EDGE = _edge()


def walls():
    out = []
    for name, z in (("wall_left", (Z[0] - TW, Z[0])), ("wall_right", (Z[1], Z[1] + TW))):
        P = body(name, INNER, [(profile(T), z)], [(q, (z[0] - 1, z[1] + 1)) for q in EDGE], group="structure")
        poly(P[1], quad(TAB["h"], (TOP - T - TW - 0.03, TOP - T - 0.03)), (z[0] - TAB["out"] + TW, z[1]) if z[0] > 0 else (z[0], z[1] + TAB["out"] - TW))
        if name == "wall_left":
            P[1].prism([0, 0, z[0] - 1], [1, 0, 0], [0, 1, 0], list(concept.spindle_opening().exterior.coords)[:-1], TW + 2, op="cut")
            P[1].box([POCKET["x"][0] + T, POCKET["y"][0] + T, z[0] - 1], [POCKET["x"][1] - T, POCKET["y"][1] - T, z[1] + 1], op="cut")
            P[1].prism([0, 0, z[0] - 1], [1, 0, 0], [0, 1, 0], outline("spindle", -BOX_T), TW + 2, op="cut")
            P[1].cyl([44, SP.G["encoder_at"]["xy"][1] - 30, z[0] - 1], [0, 0, 1], 9, 6, op="cut")          # cable of the spindle encoder, grommet
        out.append(P)
    return out


# Lower X bellows: from the strip on the ears of the turret foot to a sheet in front of the end of the saddle. The sheet stands off, so that the bellows has room
# when the turret is all the way down; 3.5 mm to the column of the tailstock. Its roof passes over the plate of the screw's end bearing.
X_FRAME = {"x": -32.5, "z": (35.0, 163.0), "y": M.Y_SAD + 48.5, "feet": ((20.0, 34.0), (164.0, 178.0)), "foot": (M.Y_SAD + 12.0, -8.0), "screw_x": -15.0}
# Cover over the belt of the X motor: a tray, open towards the slide and downhill, on two spacers that are the nuts of the outer motor screws; its lower edge stands 0.4 above the 5 mm sheet for the scanner cables
BELT_COVER = {"x": (concept.X_FLANGE + 4.0, concept.X_FLANGE + 35.5), "y": (M.Y_SAD + 5.4, M.Y_SAD + 65.0), "z": (74.5, concept.X_MOTOR_DZ + 31.0), "ear": (concept.X_MOTOR_DZ + 19.0, M.Y_SAD + 72.0)}


def belt_cover_screws(z0):
    """Points on the outside of the cover, over the two motor screws away from the belt."""
    r = concept.bought.B["motor"]["hole_circle"] / math.sqrt(8)
    return [(BELT_COVER["x"][1], M.Y_SAD + concept.X_MOTOR_DY + s * r, z0 + concept.X_MOTOR_DZ + r) for s in (-1, 1)]


def x_bellows_low_room():
    """(open length, room when closed) of the lower X bellows, mm."""
    p = lambda x: x + M.PARTS["turret"]["tip_r"] + M.FT_X[0] - M.EAR[0] - 0.5 - X_FRAME["x"] - T
    return p(concept.X_TIP[1]), p(concept.X_TIP[0])


def slide_covers(z0, xa):
    F, B, out = X_FRAME, BELT_COVER, []
    P = M.Part("x_frame", kind="machined", color="#d08a3c")
    P.box([F["x"], M.Y_SAD, z0 + F["z"][0]], [F["x"] + T, F["y"], z0 + F["z"][1]])
    P.box([F["x"], M.Y_SAD, z0 + F["feet"][0][0]], [F["x"] + T, F["foot"][0], z0 + F["feet"][1][1]])
    for a, b in F["feet"]:                                          # folded back onto the saddle beside the bellows
        P.box([F["x"], M.Y_SAD, z0 + a], [F["foot"][1], M.Y_SAD + T, z0 + b])
    out.append((P.name, P, None, "cover"))
    out.append(concept.folds("x_bellows_low", (F["x"] + T, M.Y_SAD + 3.5, z0 + F["z"][0]), (xa + M.FT_X[0] - M.EAR[0] - 0.5, F["y"], z0 + F["z"][1]), 0, 8, 2.5))
    P = M.Part("x_belt_cover", kind="machined", color="#d08a3c")
    (x0, x1), (y0, y1), (za, zb) = B["x"], B["y"], B["z"]
    P.box([x0, y0, z0 + za], [x1, y1, z0 + zb]), P.box([x0 - 1, y0 - 1, z0 + za + T], [x1 - T, y1 - T, z0 + zb - T], op="cut")
    ze, ye = B["ear"]                                               # beside the pulley it reaches up to the second screw; the coolant hose passes lower over the rest
    P.box([x1 - T, y1 - T, z0 + ze], [x1, ye, z0 + zb]), P.box([x0, y1 - T, z0 + zb - T], [x1, ye, z0 + zb]), P.box([x0 - 1, y1 - T - 1, z0 + ze], [x1 - T, y1 + 1, z0 + zb - T], op="cut")
    out.append((P.name, P, None, "cover"))
    return out


def outline(name, grow=0.0):
    return list(Polygon(MOTOR_BOX[name][0]).buffer(grow, join_style="mitre").exterior.coords)[:-1]


# The receiver of the scanner dips into the left module when the tool is at the chuck: a pocket in the wall instead of 10 mm more machine
POCKET = {"x": (62.0, 152.0), "y": (-68.0, 67.0), "z": -204.2}


def scan_pocket():
    (x0, x1), (y0, y1), z = POCKET["x"], POCKET["y"], POCKET["z"]
    P = M.Part("scan_pocket", kind="machined", color=INNER)
    P.box([x0, y0, z - T], [x1, y1, Z[0] - TW])
    P.box([x0 + T, y0 + T, z], [x1 - T, y1 - T, Z[0]], op="cut")
    return ("scan_pocket", P, None, "enclosure")


def motor_boxes():
    out = []
    for name, (_, (a, b)) in MOTOR_BOX.items():
        P = M.Part(f"motor_box_{name}", kind="machined", color="#8b7765")
        P.prism([0, 0, a], [1, 0, 0], [0, 1, 0], outline(name), b - a)
        P.prism([0, 0, a - 1], [1, 0, 0], [0, 1, 0], outline(name, -BOX_T), b - a - BOX_T + 1, op="cut")
        poly(P, concept.air_hole(), (b - BOX_T - 1, b + 1), "cut")
        out.append((P.name, P, None, "structure"))
    return out


S_BED = 5.0


def _end_plate(z):
    """Flat green sheet over the right wall."""
    return body("end_cover", GREEN, [(profile(), (z, z + CAP_R))], [(quad((HF - 1, HF + TOE), (BOT - 1, 29.0)), (z - 1, z + CAP_R + 1))])



GUTTER = {"z": (-158.0, Z[1]), "x": (251.0, 260.0), "up": 22.0, "foot": 10.0, "plug_d": 30.0}      # upstand that leans downhill to the left, foot uphill, cut out around the sand plugs
RAIL_GUTTER = {"z": (19.5, 557.0), "x": (240.0, 236.4), "up": 3.5}      # beside the uphill rail, falls 3.6 mm to the right end; passes below the carriages, which stand 4.6 mm over the bed (HIWIN H1)
RAMP_LIP = 8.0
RAMP_UP = (0.5, 27.0)                         # height of the ramp over the bed at its two ends
DRIP = (10.0, 9.0)                            # drip edge: leg on the wall, reach and drop of the lip


PLUG_ROOM = 17.0                              # opening of the ramp at the plugs of the Z motor: the encoder cable leaves between plug and lip


def scene(pose, open_deg=0.0, hide=(), folded=False):
    from . import cables, coolant, display, fastening, safety, scan_head, transport
    z0 = M.plane({"swing": "scan", "swing_master": "master"}.get(pose, pose))
    parts = [p for p in concept.scene(pose) if p[0] not in ("end0", "end1", "spindle_pulley_guard")]
    for n, P, *_ in parts:
        if n == "bed_sheet":
            for (u0, u1), (z0b, z1b) in concept.BAY.values():
                poly(P, quad((HB - 24, HB), (u0, u1)), (z0b, z1b), "cut")
                                                             # sand openings under the cable chain, in the dry strip behind the covers
            for z in SAND_Z:
                P.cyl([SAND_X, M.Y_FACE - 8, z], [0, 1, 0], SAND_D, 10, op="cut")
        if n.startswith("rib"):
            z = float(n.split("_")[1])
            for h, u, d in concept.plate_holes(z):
                P.cyl([*xy(h, u), z - 5], [0, 0, 1], d, 10, op="cut")
            if concept.in_air(z):
                poly(P, concept.air_hole(concept.BOX_T + 0.2), (z - 5, z + 5), "cut")
            for name, (_, (a, b)) in MOTOR_BOX.items():
                if a < z < b:
                    P.prism([0, 0, z - 5], [1, 0, 0], [0, 1, 0], outline(name, 0.2), 10, op="cut")
    strip = []
    for i, z in enumerate(SAND_Z):
        P = M.Part(f"sand_plug{i}", kind="bought", color=BLACK)
        P.cyl([SAND_X, M.Y_FACE - 5.9, z], [0, 1, 0], SAND_D - 0.2, 6)
        P.cyl([SAND_X, M.Y_FACE + 0.05, z], [0, 1, 0], SAND_D + 4, 3)
        strip.append((P.name, P, None, "enclosure"))
    P = M.Part("gutter", kind="machined", color="#d08a3c")        # upstand uphill of the rails, runs 9 mm downhill to the left
    (ga, gb), (g0, g1) = GUTTER["z"], GUTTER["x"]
    P.prism([0, M.Y_FACE, 0], [0, 0, 1], [1, 0, 0], [(ga, g0), (gb, g1), (gb, g1 + T), (ga, g0 + T)], GUTTER["up"])
    P.prism([0, M.Y_FACE, 0], [0, 0, 1], [1, 0, 0], [(ga, g0), (gb, g1), (gb, g1 + GUTTER["foot"]), (ga, g0 + GUTTER["foot"])], T)      # foot, glued to the bed
    for z in SAND_Z:
        P.cyl([SAND_X, M.Y_FACE - 1, z], [0, 1, 0], GUTTER["plug_d"], T + 1.5, op="cut")
    strip.append(("gutter", P, None, "cover"))
    P = M.Part("rail_gutter", kind="bought", color=BLACK)         # rubber strip: what runs down the side of the bellows creeps below it and would reach the uphill rail
    P.prism([0, M.Y_FACE + 0.02, 0], [0, 0, 1], [1, 0, 0], [(RAIL_GUTTER["z"][0], RAIL_GUTTER["x"][0]), (RAIL_GUTTER["z"][1], RAIL_GUTTER["x"][1]), (RAIL_GUTTER["z"][1], RAIL_GUTTER["x"][1] + 3.0), (RAIL_GUTTER["z"][0], RAIL_GUTTER["x"][0] + 3.0)], RAIL_GUTTER["up"])
    strip.append(("rail_gutter", P, None, "cover"))
    # Water uphill of the Z motor runs left on the ramp, down behind the motor, and forward between motor and headstock on the chute
    P, out = M.Part("ramp", kind="machined", color=METAL), concept.Z_FLANGE - 92.0          # just behind the motor
    x0, front = concept.Z_GUARD["x"][1] + 2.5, concept.Z_NEAR + 1.0
    rise, y0, y1 = (RAMP_UP[1] - RAMP_UP[0]) / (front - out), M.Y_FACE + RAMP_UP[0], M.Y_FACE + RAMP_UP[1]
    drop = T * math.hypot(1, rise)                                # one sheet: top, leg at the bearing, leg along the motor
    P.prism([250, 0, 0], [0, 0, 1], [0, 1, 0], [(out, M.Y_FACE), (front, M.Y_FACE), (front, y1), (out, y0)], 250 - x0)
    P.prism([251, 0, 0], [0, 0, 1], [0, 1, 0], [(out - 1, M.Y_FACE - 5), (front - T, M.Y_FACE - 5), (front - T, y1 - T * rise - drop), (out - 1, y0 - rise - drop)], 251 - x0 - T, op="cut")
    P.box([x0 - 1, M.Y_FACE - 1, out - 1], [x0 + PLUG_ROOM, M.Y_FACE + 30, concept.Z_FLANGE - 10], op="cut")      # room for the plugs of the motor
    f = lambda z: y0 + rise * (z - out)                          # lip along its lower side, or the water runs over it to the bearing of the Z screw
    strip.append(("ramp", P, None, "cover"))
    for i, (x, (za, zb)) in enumerate(((x0, (concept.Z_FLANGE - 10, front)), (x0 + PLUG_ROOM, (out, concept.Z_FLANGE - 10)))):
        P = M.Part(f"ramp_lip{i}", kind="machined", color=METAL)
        P.prism([x + T, 0, 0], [0, 0, 1], [0, 1, 0], [(za, f(za) + 0.05), (zb, f(zb) + 0.05), (zb, f(zb) + RAMP_LIP), (za, f(za) + RAMP_LIP)], T)
        strip.append((P.name, P, None, "cover"))
    P = M.Part("motor_chute", kind="machined", color=METAL)       # three-cornered sheet: lies on the face from its front end to the left wall, 20 mm up at the headstock
    (xa, xb), (za, zb), up = (HS, concept.Z_GUARD["x"][0] - 1), (Z[0], M.HS_Z[1]), 20.0
    P.prism([0, M.Y_FACE + 0.02, 0], [0, 0, 1], [1, 0, 0], [(za, xa), (zb, xa), (za, xb)], up)      # flat sheet, sealed along its three edges
    e, d = np.array([0, up, za - zb]), np.array([xb - xa, 0, za - zb])                      # two edges of the sheet from its front end
    e, d = e / np.linalg.norm(e), d / np.linalg.norm(d)
    n = np.cross(e, d) if np.cross(e, d)[1] > 0 else np.cross(d, e)
    n = n / np.linalg.norm(n)
    d = np.cross(n, e)
    P.prism([xa, M.Y_FACE + 0.02, zb], [*e], [*d], [(-300, -300), (300, -300), (300, 300), (-300, 300)], 60, op="cut")
    P.prism([*(np.array([xa, M.Y_FACE + 0.02, zb]) - n * (T + 60))], [*e], [*d], [(-300, -300), (300, -300), (300, 300), (-300, 300)], 60, op="cut")
    strip.append(("motor_chute", P, None, "cover"))
    # one sheet from the back wall of the bed up and over the corner to the hinge
    strip.append(body("back_sheet", GREEN, [(rounded(quad((HB - R - 13, BACK_H), (BACK_LOW, TOP)), [0, 0, R, 0]), Z)],
                      [(rounded(quad((HB - R - 14, BACK_H - T), (BACK_LOW - 1, TOP - T)), [0, 0, R - T, 0]), (Z[0] - 1, Z[1] + 1)),
                       (quad((BACK_H - T - 1, BACK_H + 1), (BACK_LOW - 1, NOTCH["u"])), NOTCH["z"])]))
    P = M.Part("chain_arm", kind="machined", color="#d08a3c")
    P.box([168.0, M.Y_SAD, z0 + 162], [scan_head.ARM["x"][1], M.Y_SAD + concept.ARM_T, z0 + 184])
    P.box([concept.X_BRACKET, M.Y_SAD, z0 + 183], [270.0, M.Y_SAD + concept.ARM_T, z0 + concept.X_MOTOR_DZ + 30])      # lies under the bracket of the X motor
    for q in (-20.0, 20.0):                                         # slots for the two screws of the bracket, as in the bracket itself
        x, z = concept.X_BRACKET + 9.0, z0 + concept.X_MOTOR_DZ + q
        P.box([x - 3.3, M.Y_SAD - 1, z - 4], [x + 3.3, M.Y_SAD + concept.ARM_T + 1, z + 4], op="cut")
        for e in (-4, 4):
            P.cyl([x, M.Y_SAD - 1, z + e], [0, 1, 0], 6.6, concept.ARM_T + 2, op="cut")
    strip.append(("chain_arm", P, None, "cover"))
    (ha, ua), (hb, ub) = CHUTE
    strip.append(body("chute", METAL, [([(ha, ua), (hb, ub), (hb, ub - T), (ha - T, ua - T - 1), (ha - T, ua - 14), (ha, ua - 14)], (Z[0], Z[1]))]))
    # Drip edges along both walls: what runs down a wall ends in the drawer, not in the 4 mm between drawer and wall
    for i, (zw, s) in enumerate(((Z[0], 1), (Z[1], -1))):
        P = M.Part(f"drip{i}", kind="machined", color=METAL)
        top, h0, h1 = 116.0, TUB["h"][0] + T + 1.0, hb - 0.2          # the tip clears the end walls of the drawer (u 98)
        q, c = T / math.sqrt(2), T * math.tan(math.radians(22.5))                  # leg on the wall, then a bend of 45 degrees
        pts = [(zw, top), (zw + s * DRIP[1], top - DRIP[1]), (zw + s * (DRIP[1] + q), top - DRIP[1] + q), (zw + s * T, top + c), (zw + s * T, top + DRIP[0]), (zw, top + DRIP[0])]
        P.prism([*xy(h1, 0), 0], [0, 0, 1], [1 / R2, 1 / R2, 0], pts, h1 - h0)      # extruded towards the front
        strip.append((P.name, P, None, "cover"))
        P = M.Part(f"drip_stop{i}", kind="bought", color=BLACK)                      # rubber in its front end
        P.prism([*xy(h0 + 4, 0), 0], [0, 0, 1], [1 / R2, 1 / R2, 0], [(zw + s * (T + 0.05), top + c + 0.1), (zw + s * (DRIP[1] + q - 0.4), top - DRIP[1] + q + 0.6), (zw + s * (DRIP[1] + q - 0.4), top + 3), (zw + s * (T + 0.05), top + 3)], 4)
        strip.append((P.name, P, None, "cover"))
    feet = []
    for i, (h, z) in enumerate((h, z) for h in (-150.0, 70.0, 305.0) for z in (Z[0] + 25, Z[1] - 25)):
        P = M.Part(f"foot{i}", kind="bought", color="#16181a")
        x, y = xy(h, -18)
        P.cyl([x, y, z], [1 / R2, 1 / R2, 0], 36, 14.8)
        feet.append((P.name, P, None, "enclosure"))
    from .handling import front_feet
    feet += front_feet()
    t = tub()
    zl, zr = Z[0] - TW, Z[1] + TW
    xa = next(p[2] for p in parts if p[0] == "turret_body")[0][3]
    parts += [*walls(), *motor_boxes(), scan_pocket(), *strip, *lid(open_deg), *safety.lock(open_deg), safety.release_plug(), *cables.edge_strips(), *hinges(open_deg), *gas_springs(open_deg), *t, *coolant.parts(z0, xa), *seals(open_deg), *bays(), cover_mat(), *display.parts(folded), *drive(), cap("drive_cover", (zl - GAP - CAP_L, zl - GAP), True), bar_shutter(), _end_plate(zr + GAP_R), *trim(), *feet]
    parts += [*cables.pipes(), *cables.bodies(z0), *cables.straps(), *cables.battery_boxes(z0)]
    coolant.cut(parts), cables.cut(parts), display.cut(parts), safety.cut(parts)
    parts += [*slide_covers(z0, xa)]
    if pose == "packed":
        parts = transport.lock(parts, z0)
    fastening.drill(parts, z0, xa, open_deg)
    parts += fastening.bodies(z0, xa, open_deg, folded)
    return [p for p in parts if p[0].split(".")[0] not in hide]


def volumes():
    h, z = TUB["h"], TUB["z"]
    w = (h[1] - h[0] - 2 * T) * 1e-6
    return {"settling tank": w * (WEIR_Z - z[0]) * LEVEL, "clean tank": w * (z[1] - WEIR_Z) * LEVEL, "chip drawer": (DRAWER_H[1] - DRAWER_H[0] - 2 * T) * (z[1] - z[0]) * (BACK - DRAWER_U[0]) * 1e-6}


def settles_from(flow_l_min, rho=2700.0, rho_f=1000.0, mu=1.0e-3):
    """Smallest round particle (um) that reaches the tank floor: Hazen's overflow rate against Stokes' settling speed.
    Even flow, water-like coolant; eddies under the drawer make it worse."""
    h, z = TUB["h"], TUB["z"]
    v = flow_l_min / 6e4 / ((h[1] - h[0]) * (WEIR_Z - z[0]) * 1e-6)
    return 1e6 * math.sqrt(18 * mu * v / (9.81 * (rho - rho_f)))


def ring(d1, d0, length):
    return math.pi / 4 * (d1**2 - d0**2) * length * 1e-6


# litres of solid metal removed per piece, from the shapes in params/jobs.yaml where given; the rest assumed
REMOVED = {"J1": ("aluminium bush", ring(40, 30, 30) + ring(16, 0, 45) + ring(40, 0, 3)), "J2": ("steel shaft", ring(40, 25, 100)),
           "J4": ("cast-iron disc", ring(100, 95, 25) + ring(100, 0, 2) + ring(30, 0, 30))}
BULK = (5.0, 10.0, 40.0)                      # loose over solid volume: short, mixed, stringy chips (assumed)


def cost():
    """Lid, tub, end modules, covers of the electronics. Motors, drives and pump are in components.yaml."""
    from . import safety
    c = Cost()
    L = (Z[1] - Z[0]) * 1e-3
    run = sum(math.dist(a, b) for a, b in zip(lid_line(), lid_line()[1:])) * 1e-3
    c.laser("lid", "S235_sheet", T, L * run, 2 * (L + run) + 2.2, 16)
    c.bends("lid", 6)
    c.laser("tank", "S235_sheet", T, (L + .12) * 0.36, 3.0, 10)
    c.bends("tank", 5)
    c.laser("chip drawer", "S235_sheet", T, (L + .1) * 0.33, 12.0, 90)
    c.bends("chip drawer", 6)
    c.laser("end covers", "S235_sheet", T, 2 * 0.25 + CAP_L * 1.65e-3, 12.2, 36, parts=3)      # cut and openings: flat.json
    c.bends("end covers", 6)
    c.laser("rear cover, carrier of the electronics, holders of the fans", "S235_sheet", T, 0.382, 10.9, 84, parts=4)      # blanks of flat.json
    c.bends("rear cover, carrier of the electronics, holders of the fans", 5)
    c.laser("collar, ramp, gutter, chute, back sheet, scanner pocket, drip edges, chain arm", "S235_sheet", T, 0.29, 11.5, 14, parts=14)      # sums of design/flat/flat.json
    c.bends("collar, ramp, gutter, chute, back sheet, scanner pocket, drip edges, chain arm", 16)
    c.laser("belt cover, frame of the lower X bellows", "S235_sheet", T, 0.039, 1.2, 5, parts=2)      # flat.json
    c.bends("belt cover, frame of the lower X bellows", 5)
    c.laser("bracket of the screen", "S235_sheet", 3, 0.1057, 2.29, 14)      # flat.json
    c.bends("bracket of the screen", 3)
    c.op("feet and ears of the gas springs", "four pins of 8 mm with a thread in one end, 5 mm flats, 6 threads and 6 screws, minutes assumed", "assembly", 0, 3.0)
    c.laser("angles of the front feet", "S235_sheet", 3, 0.0117, 0.66, 4, parts=2)      # flat.json
    c.bends("angles of the front feet", 2)
    c.laser("shutter of the bar opening", "S235_sheet", 2, 0.0049, 0.3, 1)      # flat.json
    c.op("front feet and shutter", "6 threads M3, 0.3 min each, assumed", "assembly", 0, 1.8)
    c.laser("foot of the scanner", "S235_sheet", 5, 0.0094, 0.7, 11)
    c.op("covers", "41 threads M3 to M6, 19 rivet nuts, 24 rivets, 0.3 min each, assumed", "assembly", 0, 25.2)
    c.laser("bracket of the X motor", "S235_sheet", 4, 0.0055, 0.6, 7)
    c.bends("bracket of the X motor", 1)
    c.laser("plate of the Z motor", "S355_plate", 15, 0.0055, 0.5, 5)
    k = 6                                                                 # flat.json: holes that design/flat.py leaves out of the laser cut, 4 in the angles and 1 in each side wall
    c.op("sheets", f"drill {k} holes after bending, 0.3 min each, assumed", "saw_drill", 0, 0.3 * k)
    c.op("plate of the Z motor", "drill 6 holes, tap 4, minutes assumed", "saw_drill", 5, 3.0)
    c.laser("guard of the Z drive", "S235_sheet", T, 0.018, 0.7, 2)
    c.bends("guard of the Z drive", 3)
    c.op("modules", "rivet and seal, fit window, hinges, seals", "assembly", 10, 45)
    c.bought += [("main switch with padlock, in a box in the mains cable", safety.P["main_switch"]["eur"], "params/safety.yaml, switch read, box assumed"),
                 ("two thermostats for the bays of the drives", 2 * safety.P["fan_stop"]["thermostat"]["eur"], "params/safety.yaml, read"),
                 ("set of 8 labels", 4.0, "assumed: printed film with a clear cover"), ("two bars for lifting and for the bench", safety.P["lifting"]["eur"], "params/safety.yaml, assumed")]
    c.bought += [("6 mm polycarbonate 690 x 220", 16.0, "read at GBP 93.06 a square metre cut to size (plasticbuildingsupplies.com, 2026-12-25), 0.152 m2"), ("three hinges of 140 mm cut from rolled hinge 25 x 1, 2 gas springs 15/6 of 100 N, handle", 15.0, "a pair of small gas springs read at EUR 13.24 with VAT (250 N; 100 N assumed the same), hinge and handle 4 assumed; was 18"), ("latch of the lid with a contact, magnet sensor", safety.sensor_eur(), "latch at USD 3.85 and sensor at USD 2.77 for 100 read (params/safety.yaml), 7 EUR for magnet, striker, cover and cable assumed; was 192 for a coded lock"),
                 ("seals: beads of sealant, plugs", 9.0, "assumed; was 20 with rivets, feet and rubber profiles, which have their own lines"), ("about 70 screws M3 to M6, 19 closed rivet nuts M3 and M4, 24 blind rivets, 20 spacers for the covers", 8.0, "assumed"), ("filter basket 100 um, hose coupling", 12.0, "assumed"), ("three fans 60 x 60 x 25, 24 V, at least 45 m3/h and 77 Pa, no brand; four filter mats", 17.0, "fans of this size read at USD 0.70 to 1.84 each at 50 (winsinn, air flow not stated), 3 EUR each for one that states it and mats 2 EUR each assumed; was 27 with Sunon MF60252VX"), ("hand wheel with encoder, axis switch, dial, stop button with two contacts, name plate, bright handles, LED strip", 37.0 + safety.P["prices"]["stop_contact"]["eur"], "hand wheel 60 mm with 100 pulses read at USD 14.20 with freight, stop button at EUR 7.83 with VAT (ebay, 2026-12-25), axis switch EUR 3 assumed, the rest 13 assumed; was 52"),
                 ("two cable chains 15 x 20 mm, bend 38 mm, 0.71 m, with ends", 14.5, "chain read at USD 17.49 a metre with one pair of ends (params/coolant.yaml), second pair 2 EUR assumed; was 34 with igus"), ("coupling of the Z screw, D30 x 35, bores 14 and 10 (KTR ROTEX GS 14 or the same size), cable gland", 9.0, "assumed; a copy of this size is read at USD 39.99 for one"), ("two pulleys 21-5M-09 bored, belt 300 5M 9", 16.0, "pulleys read at GBP 8.02 for one, GBP 5 each at 100 and the belt assumed; was missing"), ("touch screen 15.6 inch, 1920 x 1080, 10 points, portable monitor", 68.0, "read at USD 59 each at 500 and 55 to 62 at 20 (alibaba.com, 2026-12-25); 15 % for freight and duty assumed; was 80 from a single price of USD 76.99"),
                 ("case and glass seal of the screen", 20.0, "assumed; was 55 with the swivel arm"), ("rubber profiles for walls, tub, hinge and rear cover, 6 m", 14.0, "assumed")]
    c.coat_m2 = 2 * (L * run + (L + .1) * 0.7 + 1.0)
    c.one_time += [("programs, fixtures", 250.0)]
    return c


def sand():
    """Litres inside, litres that stay empty under each filling cone, and kg at 1.5 kg per litre loose."""
    area = Polygon([Q.A, Q.B, Q.C, Q.D]).buffer(-S_T).area
    lost, edges = 0.0, sorted(SAND_Z)
    for a, b in zip([Z[0], *edges], [*edges, Z[1]]):         # ridge of 35 deg between openings, wall to opening at the ends
        s = (b - a) / (1 if a == Z[0] or b == Z[1] else 2)
        lost += (1 if a == Z[0] or b == Z[1] else 2) * s**2 / 2 * math.tan(math.radians(35)) * 250 / 3
    v = area * (Z[1] - Z[0]) * 1e-6 - sum(Polygon(o).area * (b - a) for o, (a, b) in MOTOR_BOX.values()) * 1e-6
    v -= sum(Polygon(concept.bay_section(n)).area * (w[1] - w[0]) for n, (_, w) in concept.BAY.items()) * 1e-6
    return v, lost * 1e-6, 1.5 * (v - lost * 1e-6)


S_T = 4.0


def bounds(pose):
    """Bounding box of the moving machine in (h, u, z), and its least distance from the lid slope."""
    from intuilathe import wet

    from . import coolant
    from intuilathe.scene import OUT, rot_to_world, scene_cmds
    from intuilathe.sclib import run_script
    OUT.mkdir(exist_ok=True)
    o = str(OUT / f"ext_{pose}.obj")
    keep = [p for p in concept.scene(pose) if p[3] not in ("structure", "headstock") and p[0] not in ("fence", "bellows", "z_motor", "spindle_pulley_guard")]
    run_script(scene_cmds(keep, concept.SLANT_DEG), str(OUT / f"ext_{pose}.json"), outs=[o], extra=("--chord", "0.1", "--flat-faces", "compact"))
    m = wet.read_obj(o)[0] @ rot_to_world(concept.SLANT_DEG)
    h, u = (m[:, 0] - m[:, 1]) / R2, (m[:, 0] + m[:, 1] - Q.BENCH) / R2
    return pose, h.min() - HF, coolant.H0 - h.max(), TOP - u.max(), m[:, 2].min() - Z[0], ((SLOPE - (u - h)) / R2).min()


FIT_IGNORE = concept.FIT_IGNORE + [("z_motor", "z_coupling"), *SP.TOUCH,
                                   ("lid_bar", "lid_balls"), ("tub_bar", "tub_balls"), ("transport_bar", "chuck_jaws")]


OUTSIDE = ("lid_bar", "lid_posts", "lid_balls", "window_frame", "tub_", "tank", "pump", "filter", "drive_cover", "bar_shutter", "end_cover", "hand_wheel", "wheel_knob", "axis_switch", "dial_", "stop_button", "name_plate", "hinge_", "post_bracket",
           "reveal", "plinth", "foot", "back_sheet", "sand_plug", "motor_box", "back_cover", "carrier", "fan_strap", "rib", "base", "bay_", "display_", "seal_tub", "seal_front")


def check(pose):
    """Overlaps in one position, without the turret: that is design/fit.py. Parts outside the machine room can not meet a moving part, so only "cut" looks at them."""
    from intuilathe.scene import interference
    parts = [p for p in scene(pose) if p[3] != "turret"]
    if pose != "cut":
        parts = [p for p in parts if not p[0].startswith(OUTSIDE) and p[3] != "drive"]
    return pose, interference(parts, concept.SLANT_DEG, f"enc_{pose}", FIT_IGNORE)


def main(argv):
    from concurrent.futures import ProcessPoolExecutor
    v, c = volumes(), cost()
    print({k: round(x, 1) for k, x in v.items()}, "litres")
    print("settles out down to", {n: round(settles_from(5.0, r)) for n, r in (("aluminium", 2700.0), ("steel", 7850.0))}, "um at 5 l/min")
    for j, (name, solid) in REMOVED.items():
        print(j, name, "drawer full after", " / ".join(f"{v['chip drawer'] / (solid * b):.0f}" for b in BULK), "pieces (short / mixed / stringy)")
    print("sand: %.0f l, %.1f l stay empty, %.0f kg" % sand())
    print("cost", {n: round(c.total(n)) for n in (1, 10, 100, 1000)}, {k: round(x) for k, x in c.breakdown(100).items()})
    if "--fit" in argv:
        from intuilathe.scene import render
        with ProcessPoolExecutor(3) as ex:
            print("room to front, cable chain, roof, left wall, lid slope")
            for p, *room in ex.map(bounds, POSES):
                print("  ", p, *(round(float(x), 1) for x in room))
            for p, bad in ex.map(check, POSES):
                print(p, "overlaps:", bad or "none", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
