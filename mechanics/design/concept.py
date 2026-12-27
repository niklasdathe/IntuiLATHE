"""The chosen lathe, version 3: the bed is also back wall, floor and side walls. Glued and riveted, no welds.

One sheet with two folds between two side walls. Both Z rails sit uphill of the headstock, so a rigid apron on the
saddle slides past it and keeps them covered down to the master ring. One bellows covers the other side. A lip on the
turret pad covers the X rails.
"""
from __future__ import annotations

import json
import math
import sys
from functools import cache, cached_property

import numpy as np
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

from intuilathe import shell
from intuilathe.params import ROOT, load
from intuilathe.sclib import compose, mat  # noqa: F401  used by design.fit
from methods import machine, methods

from design import bought, holes, scan_head
from design import spindle as SP

JAWS = machine.JAWS                            # front of the chuck jaws
M = machine.variant("design_machine", ZR_X=(92.0, 226.0), FACE_X=(-85.0, 317.0), BED_Z=(-192.0, 564.0), ZS_X=146.0, X_BACK=65.0, X_BORE=-35.0,
                    SAD_X=(-24.0, 250.0),            # 8 mm more than the carriages need, for their screws
                    ZS_H=31.0, XS_H=25.0,            # room for the frame of the Z motor, nuts and support units
                    Z_SUPPORT=(3.5, -21.5, 28.5), Z_MOTOR_Z=-124.0,          # fixed bearing and motor of Z at the headstock end
                    HS_T=20.0, Y_FACE=-151.0, T_SADDLE=25.0, Y_ZB=-121.0,        # with the 5 mm bed: 7.4 to 8.0 N/um in X, structure cost unchanged, saddle EUR 8.5 more
                    ZR_Z=(19.0, 547.0), TS_Z=(440.0, 540.0), TS_WORK=(JAWS + 243.0, JAWS + 343.0), TS_TOOL=JAWS + 200.0, EAR=(16.5, 17.4), XB_Z=(57.0, 141.0), FT_DZ=(40.0, 160.0),     # 2 mm behind the disc of the turret
                    WORK_L=200.0, Z_MIN=77.0, Z_MAX=335.0, Z_END=17.0,
                    BEAM_D=109.0, SCAN_SHIFT=49.5)  # the scanner stands so, and is pushed SCAN_SHIFT nearer to the tools for parts over 150 mm; receiver and electronics box 3 mm in front of a 90 mm drill while the lifted disc turns (issue 91)
# SFU1605 in X instead of the shared SFU2005, whose nut does not fit between saddle and turret: nut 157 (0.8 x 196, read),
# core D13.5 x 150 mm 200, end bearing pair 250 (assumed), in series. Z: SFU2005, nut 196, core D17.1 x 195 mm 248
# from the bearing at the headstock end to the nut in the scoring pose, pair 250.
M.PARTS["stiffness"].update({"screw_axial_x": {"k": 65}, "screw_axial_z": {"k": 76}})
# Spindle bearings carry at the pressure centres of 32012 X back to back, 2 mm inside the back faces of the inner rings (design/spindle.py)
M.PARTS["spindle"].update(SP.PRESSURE)
# The finished turret (issue 38): seat, disc and housing from solid elements, masses from the CAD volumes, the tool as T1
M.PARTS["turret"].update({"flex": json.loads((ROOT / "turret" / "stiffness.json").read_text())["matrices"], "holder": [12, 12, 30],
                          "mass_kg": json.loads((ROOT / "turret" / "mass.json").read_text())})
Q = machine.load(methods.__file__, "design_methods", MACHINE=M, BENCH_SUM=-403.0)

NAME = "Bent sheet, version 3"
SUMMARY = "one 5 mm sheet with two folds is face, front and back of the machine; seven equal cross plates and a floor glued in, no welds"
SLANT_DEG, STRUCTURE_GROUPS = M.SLANT_DEG, M.STRUCTURE_GROUPS

S = Q.Sheet
S.t, S.tw, S.tb, S.te, S.summary, S.pieces = 5.0, 0.0, 2.0, 3.0, SUMMARY, 9
T_WALL = 2.0                                  # side walls: 3 mm weighs 3.2 kg more and makes nothing stiffer (issue 66)
S.ribs = (*(-20.0 if z == M.HS_Z[1] else z for z in S.ribs), 530.0)     # the second one makes room for the end of the spindle motor and stands under the Z motor; the last
#                    # carries the bed below the parked tailstock: without it the tool is as stiff, but the bed there gives way 1.7 times as much in X
GLUE_G, GLUE_T = 600.0, 0.3                   # two-part epoxy, N/mm2 (assumed) and bond line, mm (glass beads)
FLANGE, EDGE = 20.0, 20.0                     # glued flange of the inner plates; the 20 mm headstock ends stand on their edge
FLANGE_KG = 3.0                               # flanges of cross plates and floor and the loose angles, not in the shell model (from design/flat/flat.json, rounded up)


# The spindle motor sits in a closed 2 mm box inside the bed, glued into the cross plates it passes: (outline outside, (z0, z1)).
# Spindle motor A6M100-1500H2A1-M17, drawing A5981: 100 x 100, 147.4 behind the flange, power plug up to 95 from the axis. The channel
# beside it leaves 55 mm for the mating plug and the bend of its cable (assumed), so the motor slides in with its cables on.
# Placed so that the opening keeps clear of the back wall: 20 mm further back costs a third of the chatter-free depth.
MOTOR_XY = MX, MY = SP.MOTOR_XY             # one stock belt of 710 mm away from the spindle; the motor slides 4 mm towards it to put the belt on
MOTOR_BOX = {"spindle": ([(MX - 58, MY - 46), (MX - 46, MY - 58), (MX + 58, MY - 58), (MX + 58, MY - 22), (MX + 150, MY - 22), (MX + 150, MY + 22), (MX + 58, MY + 22), (MX + 58, MY + 58), (MX - 58, MY + 58)],
                         (M.BED_Z[0], -22.5))}
BOX_T = 1.5                                   # one corner of the spindle box is cut off by 12 mm: room for the fold of the cross plate at the floor
FLANGE_IN = 22.0                              # the flange of the spindle motor stands this far inside the left wall, so its shaft ends 23 mm outside
# Bays for the electronics, open to the back: heights above the bench, along the spindle. Between the cross plates and clear of their glue flanges (20 mm).
# "axes" is deeper: its two drives stand with their fronts to the door, and its ceiling slopes with the bed face. "control" is low, because the bed bends
# most beside the headstock, and deep enough to meet the box of the spindle motor: the air of that motor leaves through it.
BAY = {"control": ((18.0, 166.0), (5.0, 84.0)), "axes": ((18.0, 300.0), (114.0, 268.0)), "power": ((14.0, 300.0), (299.0, 516.0))}
BAY_D = {"control": 150.0, "axes": 160.0, "power": 88.0}
BAY_ROOM = 44.0                               # least h - u of a sloping ceiling below the bed face: clears the bars behind the face
# Way of the air, and of the cables of the spindle and Z motors, from the motor box into the bay "control", inside, (h, u). Its tip at the top right opens the channel beside the motor.
AIR = [(187.0, 36.0), (242.0, 91.0), (218.0, 115.5), (262.0, 159.5), (243.0, 159.5), (187.0, 143.5)]


def bay_section(name):
    """Corners of the inside of a bay as (depth from the back wall, height), from its lower edge around to the upper one."""
    (u0, u1), d = BAY[name][0], BAY_D[name]
    back = (Q.C[0] - Q.C[1]) / 2**0.5
    if name != "axes":
        return [(0.0, u0), (d, u0), (d, u1), (0.0, u1)]
    return [(0.0, u0), (d, u0), (d, back - d + BAY_ROOM), (back + BAY_ROOM - u1, u1), (0.0, u1)]


def bay_area(name):
    """Sheet of a tray in m2: its floor and walls all around, and the two ends."""
    q, (z0, z1) = bay_section(name), BAY[name][1]
    return (sum(math.dist(a, b) for a, b in zip(q, q[1:])) * (z1 - z0) + 2 * Polygon(q).area) * 1e-6


# Openings of the plates inside the bed, one source for solids and stiffness model: (h, u, diameter), h to the rear and u up from the bench
# Pipes for cables between two bays, (left bay, right bay, what runs in it): the drives stand clear of both ends, and power keeps away from signals (docs/cables.md)
LINKS = {("control", "axes", "signals"): (302.0, 88.0, 40.0), ("control", "axes", "power"): (303.0, 134.0, 36.0), ("control", "axes", "floor"): (305.0, 40.0, 36.0),
         ("axes", "power", "signals"): (305.0, 40.0, 32.0), ("axes", "power", "power"): (276.5, 263.5, 32.0)}


def plate_holes(z):
    """Round holes of a cross plate: two for the sand, the cable pipes between the bays beside it."""
    pipes = [q for (a, b, _), q in LINKS.items() if BAY[a][1][1] < z < BAY[b][1][0]]
    return ((79.0, 89.0, 40.0), (230.0, 220.0, 60.0) if z < 500 else (200.0, 90.0, 60.0), *pipes)


def air_hole(grow=0.0):
    """Section of the air duct behind the motor box, larger by `grow`, corners in (h, u)."""
    return list(Polygon(AIR).buffer(grow, join_style="mitre").exterior.coords)[:-1]


def in_air(z):
    return "spindle" in MOTOR_BOX and MOTOR_BOX["spindle"][1][1] < z < BAY["control"][1][0]


SAND_X, SAND_D, SAND_Z = 276.5, 24.0, (-165.0, -83.0, 40.0, 190.0, 340.0, 474.0)       # filling holes in the bed face beside the fold at the back: 10 mm (2 x thickness) from hole to bend
# Four more holes of 16 to 20 mm for cables and coolant stand in design/coolant.py (CABLE_PIPE, PIPE, SOCKET). The stiffness model leaves them out: small and away from the rails.
# Opening in the left wall around the spindle: (diameter, two boxes below it (x0, y0, x1, y1), corner radius). Rear cover, bearing nut, rear bearing, encoder and
# its belt come out through it. Both sides are dry, so it needs no lid. The corner at the lower right stays for the grommet of the encoder cable.
SPINDLE_OPENING = (104.0, ((-48.0, -118.0, 48.0, 0.0), (-48.0, -126.0, 36.0, -100.0)), 4.0)


@cache
def spindle_opening():
    """Its outline in the machine frame."""
    d, boxes, r = SPINDLE_OPENING
    g = unary_union([Point(0, 0).buffer(d / 2, 24), *[box(*b) for b in boxes]])
    return g.buffer(-r, 8).buffer(r, 8)                          # corners a tube laser likes, and none that starts a crack
SCAN_WINDOW = ((63.5, 150.5), (-66.5, 65.5))  # in the left wall: x and y of the pocket for the scanner's receiver, enclosure.POCKET less its sheet
WALL = ((-172.0, 0.0), (333.0, 0.0), (335.0, 466.5), (305.0, 496.5), (66.0, 487.0), (-172.0, 251.0), (-172.0, 118.0), (-162.0, 32.0))        # outline of the side walls, (h, u), corners cut straight
BARS_X = (30.0, 12.0)                         # steel bars glued behind the bed face: thread for rail screws, 2 x M5 needs 10 mm
HEAD_BAR = ((-76.0, 74.0), (-152.0, -8.0), 12.0)          # steel bar 150 x 12 behind the face below the headstock: passes both plates there, thread for its screws
PAD_HALF, PAD_Z = 38.0, ((-86.0, -58.0), (-10.0, 17.0), (524.0, 551.0))          # thread bars below Z motor and screw bearings


def xy(h, u):
    s = Q.BENCH / 2**0.5
    return ((h + u + s) / 2**0.5, (-h + u + s) / 2**0.5)


def on_sheet(x, y):
    """Solids lie below the mounting face, the shells lie in it: a point of the solids in the frame of the shells."""
    return (x, y + S.t / 2)


def bars():
    """Steel bars behind the bed face: ((x0, x1), (z0, z1), thickness, name)."""
    from tailstock import model as K
    w, t = BARS_X
    rails = [((x - w / 2, x + w / 2), M.ZR_Z, t, "rail bar") for x in M.ZR_X]
    pads = [((M.ZS_X - PAD_HALF, M.ZS_X + PAD_HALF), z, t, "screw pad") for z in PAD_Z]
    return [*rails, *pads, (*HEAD_BAR, "head bar"), *((tuple(K.P["bar"]["x"]), tuple(z), K.P["bar"]["t"], "tailstock bar") for z in K.P["bar"]["z"])]


def notches(z):
    """Boxes in (x, y) that the bars take out of the plate at z, 1 mm clear all around; frame of the shells."""
    y = lambda t: on_sheet(0, M.Y_FACE - S.t - t - 1)[1]
    return [box(a - 1, y(t), b + 1, M.Y_FACE + 1) for (a, b), (z0, z1), t, _ in bars() if z0 - 1 < z < z1 + 1]


def disc(x, y, d):
    return Point(*on_sheet(x, y)).buffer(d / 2, 4)


def sheet_panels(shape, z, t, name):
    """Upright plate at z as panels with their openings; crumbs under 1 cm2 are left out."""
    ring = lambda r: [(*q, z) for q in list(r.coords)[:-1]]
    return [shell.Panel(ring(g.exterior), t, name=name, holes=[ring(i) for i in g.interiors]) for g in getattr(shape, "geoms", [shape]) if g.area > 100]


def bays(p):
    """Panels of the bed with the back wall split around the openings of the bays."""
    up, foot = np.array([1, 1, 0]) / 2**0.5, np.array([*Q.C, 0.0])
    H = math.dist(Q.B, Q.C)
    is_back = lambda q: np.ptp([abs(c[0] - c[1] - Q.B[0] + Q.B[1]) for c in q.pts]) < 1e-6 and abs(q.pts[0][0] - q.pts[0][1] - Q.B[0] + Q.B[1]) < 1e-6
    k = next(i for i, q in enumerate(p) if is_back(q))
    zs = sorted({Q.ZA, Q.ZB, *(z for _, b in BAY.values() for z in b)})
    new = []
    for a, b in zip(zs, zs[1:]):
        u = next((u for u, (z0, z1) in BAY.values() if z0 <= a and b <= z1), None)
        for u0, u1 in [(0.0, H)] if u is None else [(0.0, u[0]), (u[1], H)]:
            new.append(shell.rect_panel(foot + up * u0 + [0, 0, a], up * (u1 - u0), (0, 0, b - a), S.t, name="back"))
    return p[:k] + new + p[k + 1:]


def face_panels():
    """The bed face, split where bars lie behind it, with the filling holes for the sand."""
    out, rects = [], [box(x0, z0, x1, z1) for (x0, x1), (z0, z1), _, _ in bars()]
    open_ = unary_union([Point(SAND_X, z).buffer(SAND_D / 2, 3) for z in SAND_Z])
    ring = lambda r: [(x, M.Y_FACE, z) for x, z in list(r.coords)[:-1]]
    for q in Q.face(S.t):
        c = np.array(q.pts)
        strip = box(c[:, 0].min(), c[:, 2].min(), c[:, 0].max(), c[:, 2].max()).difference(open_)
        for g in (strip.difference(unary_union(rects)), *(strip.intersection(r) for r in rects)):
            out += [shell.Panel(ring(k.exterior), S.t, name="face", holes=[ring(i) for i in k.interiors]) for k in getattr(g, "geoms", [g]) if k.area > 1]
    return out


def panels_with_boxes(extra=None):
    """Panels of the bed as it is cut: openings for motor box, sand and cables, notches for the bars, the full side walls, the boxes and the short
    plates below the tailstock at the places `extra` (as designed when None). Also which part each panel belongs to."""
    from tailstock import model as K
    front, back = Q.wall(S.path[:2], S.t), Q.wall(S.path[2:], S.t)
    for q in front:
        q.name = "front"
    out = bays(front + face_panels() + back)
    part = [0] * len(out)

    def add(panels):
        g = max(part) + 1
        out.extend(panels), part.extend([g] * len(panels))
    floor = Q.wall([Q.C, Q.D], S.tb)
    floor[0].name = "floor"
    add(floor)
    inside, wall = Polygon([Q.A, Q.B, Q.C, Q.D]), Polygon([on_sheet(*xy(*q)) for q in WALL])
    for z in (Q.ZA, Q.ZB, *S.ribs):
        end = z in (Q.ZA, Q.ZB)
        g = wall.union(inside) if end else inside
        g = g.difference(unary_union([Polygon(o) for o, (a, e) in MOTOR_BOX.values() if a - 1 < z < e + 1]))
        g = g.difference(unary_union([disc(*xy(h, u), d) for h, u, d in (() if end else plate_holes(z))]))
        if in_air(z):
            g = g.difference(Polygon([on_sheet(*xy(*q)) for q in air_hole(BOX_T)]))
        if z == Q.ZA:
            (x0, x1), (y0, y1) = SCAN_WINDOW
            g = g.difference(unary_union([Polygon([on_sheet(*q) for q in spindle_opening().simplify(1.0).exterior.coords]), box(x0, y0 + S.t / 2, x1, y1 + S.t / 2)]))
        add(sheet_panels(g if end else g.difference(unary_union(notches(z))), z, T_WALL if end else S.te, "wall" if end else "plate"))
    for pts, (z0, z1) in MOTOR_BOX.values():
        add([shell.rect_panel((*p0, z0), (p1[0] - p0[0], p1[1] - p0[1], 0), (0, 0, z1 - z0), BOX_T, name="motor box") for p0, p1 in zip(pts, pts[1:] + pts[:1])])
    if MOTOR_BOX:
        duct, za, zb = [on_sheet(*xy(*q)) for q in air_hole(BOX_T)], MOTOR_BOX["spindle"][1][1], BAY["control"][1][0]          # the air duct is glued into the plate it passes
        add([shell.rect_panel((*p0, za), (p1[0] - p0[0], p1[1] - p0[1], 0), (0, 0, zb - za), BOX_T, name="motor box") for p0, p1 in zip(duct, duct[1:] + duct[:1])])
    up, into, foot = np.array([1, 1, 0]) / 2**0.5, np.array([-1, 1, 0]) / 2**0.5, np.array([*Q.C, 0.0])
    for n, (_, (z0, z1)) in BAY.items():                     # tray glued into the opening
        q = [foot + into * d + up * u for d, u in bay_section(n)]
        add([shell.rect_panel(p + [0, 0, z0], r - p, (0, 0, z1 - z0), BOX_T, name="bay") for p, r in zip(q, q[1:])]
            + [shell.Panel([tuple(p + [0, 0, z]) for p in q], BOX_T, name="bay") for z in (z0, z1)])          # their holes for air and cables are left out
    for z in K.P["plates"]["z"] if extra is None else extra:
        g = Polygon(K.front_cell(z)).difference(unary_union([*(disc(*q) for q in K.P["plates"]["holes"]), *notches(z)]))
        add(sheet_panels(g, z, K.P["plates"]["t"], "tailstock plate"))
    return out, part


def head_flanges(P):
    """Flanges of the two side plates of the headstock, inside the box: at both end plates and at the bed, with their screws."""
    (za, zb), t, o, top = (M.HS_Z[0] + M.HS_T / 2, M.HS_Z[1] - M.HS_T / 2), M.HS_TS, M.HS_X + M.HS_TS / 2, M.HS_TOP - 5
    for s in (-1, 1):
        x0, x1 = sorted((s * o, s * (o - FLANGE)))
        for z in ((za, za + t), (zb - t, zb)):
            P.box([x0, M.Y_FACE + 8, z[0]], [x1, top - 5, z[1]])
        P.box([x0, M.Y_FACE, za + 8], [x1, M.Y_FACE + t, zb - 8])
        for h in holes.bed(sys.modules[__name__]):
            if h.why == "headstock" and h.x * s > 0:
                P.cyl([h.x, M.Y_FACE - 1, h.z], [0, 1, 0], holes.PASS[h.thread], t + 2, op="cut")
    for x, y in holes.headstock_ends():
        for z, a in ((za, 1), (zb, -1)):
            P.cyl([x, y, z - a * 12], [0, 0, a], holes.CORE["M5"], 13, op="cut"), P.cyl([x, y, z], [0, 0, a], holes.PASS["M5"], t + 1, op="cut")


def head_with_hole():
    """Plates of the headstock and the plate each belongs to; the rear end plate has a square opening for the encoder, as wide as its round hole, and is laid out in strips around it."""
    head = M.headstock()
    rear = Polygon([q[:2] for q in head[2].pts])
    (x, y), r = SP.G["encoder_at"]["xy"], SP.HOLE["d"] / 2
    z, out, own = M.HS_Z[0], head[:2], [0, 1]
    for a, b in ((-1e3, x - r), (x - r, x + r), (x + r, 1e3)):
        strip = rear.intersection(box(a, -1e3, b, 1e3))
        if a == x - r:
            strip = strip.difference(box(a - 1, y - r, b + 1, y + r))
        for g in getattr(strip, "geoms", [strip]):
            out.append(shell.Panel([(*q, z) for q in list(g.exterior.coords)[:-1]], M.HS_T, name="head"))
            own.append(2)
    return out + [head[3]], own + [3]


def add_bars(m, joints, names):
    """Glues the bars behind the bed face. Their quads follow all others and count as one more panel each."""
    face, c = np.array([n == "face" for n in names])[np.minimum(m.panel, len(names) - 1)] & (m.panel < len(names)), m.x[m.q].mean(axis=1)
    k = m.panel.max()
    for i, ((x0, x1), (z0, z1), t, _) in enumerate(bars()):
        on = face & (c[:, 0] > x0) & (c[:, 0] < x1) & (c[:, 2] > z0) & (c[:, 2] < z1)
        n = len(m.q)
        m, glue = shell.layer(m, on, t, (0, -(S.t / 2 + GLUE_T + t / 2), 0), GLUE_G / GLUE_T, k + 1 + i)
        joints = shell.grown(joints, len(m.x)) + glue
        face, c = np.concatenate([face, np.zeros(len(m.q) - n, bool)]), np.vstack([c, np.zeros((len(m.q) - n, 3))])
    return m, joints


def glued_mesh(h=14.0, extra=None, with_bars=True):
    """Shell mesh with every part on its own nodes, the springs of the glue lines, and the number of nodes before the
    seams were taken apart."""
    (plates, group), (head, own) = panels_with_boxes(extra), head_with_hole()
    n = max(group) + 1
    group += [n + i for i in own]                           # two sides, then two ends
    m, pairs = shell.loosen(shell.mesh(plates + head, h), group)
    before = len(m.x) - len(pairs)
    kind = np.array([next(p.name for p, g in zip(plates, group) if g == i) for i in range(n)] + ["head"] * 4)
    a, b = kind[pairs[:, 2]], kind[pairs[:, 3]]
    sheet, on_edge = pairs[:, 2] == 0, (pairs[:, 2] == 0) & (pairs[:, 3] >= n + 2)
    box_, bay_, short = b == "motor box", b == "bay", (a == "tailstock plate") | (b == "tailstock plate")
    x = m.x[pairs[:, 0]]
    u = ((x[:, :2] - Q.C).sum(axis=1)) / 2**0.5
    u0, u1 = BAY["axes"][0]
    no_room = (b == "plate") & sheet & (abs(x[:, 2] - 274.0) < 1) & (abs(x[:, 0] - x[:, 1] - Q.B[0] + Q.B[1]) < 1) & (u > u0) & (u < u1)      # no flange between the bays
    glued = ~(on_edge | box_ | bay_ | no_room) & (~short | sheet)       # the short plates have flanges at the face and the front only
    glue = lambda w: GLUE_G * w / GLUE_T                                # motor box and trays pass through openings: glued to the edge of the sheet only
    joints = sum(shell.fasteners(m, pairs[k], 0.0, line=glue(w))[0] for k, w in ((glued, FLANGE), (on_edge, EDGE), (box_, S.te), (bay_ & ~short, S.t)) if k.any())
    if not with_bars:
        return m, joints, before
    edges = [(i, p) for i, p in enumerate(plates) if p.name in ("plate", "tailstock plate")]
    m, joints = add_bars(m, joints, [p.name for p in plates])
    return m, joints + tabs(m, edges, len(plates) + len(head)), before


TABS, TAB_GAP = True, 1.0                     # a tab of the cross plate is folded against the back of every bar; the glue under it


def tabs(m, plates, first):
    """Glue between the cross plates and the bars that pass through their notches."""
    A, B, K, P = [], [], [], []
    for i, ((x0, x1), (z0, z1), t, _) in enumerate(bars()):
        own = np.unique(m.q[m.panel == first + i])
        y = on_sheet(0, M.Y_FACE - S.t - t - 1)[1]
        for k, p in plates:
            z = p.pts[0][2]
            if not (TABS and z0 < z < z1):
                continue
            n = np.unique(m.q[m.panel == k])
            n = n[(abs(m.x[n, 1] - y) < 0.1) & (m.x[n, 0] > x0 - 1.1) & (m.x[n, 0] < x1 + 1.1)]
            n = n[np.argsort(m.x[n, 0])]
            if len(n) > 1:
                w = np.gradient(m.x[n, 0])
                w[[0, -1]] /= 2
                A += list(n)
                B += [own[np.argmin(np.linalg.norm(m.x[own] - m.x[q], axis=1))] for q in n]
                K += list(GLUE_G * FLANGE / TAB_GAP * w)
    return shell.tie(len(m.x), m.x, A, B, K) if A else 0


OWN_SHAPES = 40                               # vibration shapes of the bed itself in the model: 40, 60 and 150 give the same chatter-free depth within 3 %


def glued_bed(h=14.0):
    m, joints, own = glued_mesh(h)
    return shell.condense(m, M.patches(), Q.feet(), joints=joints, own=own, modes=OWN_SHAPES)


class Glued(Q.Machine):
    def __init__(self):
        self.m, self.NAME, self.SUMMARY = S(), NAME, SUMMARY
        self.head_kg = shell.mass_kg(M.headstock())

    @cached_property
    def bed(self):                                       # half a minute, and pictures and cutting files do not need it
        return glued_bed()

    @property
    def bed_kg(self):
        return self.bed.mass_kg - self.head_kg

    def mass_structure_kg(self):
        return self.bed.mass_kg + M.FILL_KG + FLANGE_KG

    def shares(self, d=(1, 0, 0)):
        """Compliance at the tool owned by the bed and by the headstock plates, um/N, for a force pair along `d`."""
        m, tool, work, pt = self.build_model()
        u = m.solve(m.point_vector(tool, pt, d) - m.point_vector(work, pt, d))
        ix, b = m._index(), self.bed
        q = np.concatenate([u[ix[n]:ix[n] + 6] for n in b.names])
        e = 2e3 * shell.quad_energy(b.mesh, (b.H @ (b.K @ q)).reshape(-1, 6))
        names = [p.name for p in panels_with_boxes()[0]]
        out = {n: 0.0 for n in dict.fromkeys(names)}
        n = len(names)
        for k, v in zip(b.mesh.panel, e):
            key = names[k] if k < n else "head" if k < n + len(head_with_hole()[0]) else "bars"
            out[key] = out.get(key, 0.0) + float(v)
        glue = 2e3 * 0.5 * float(q @ b.K @ q) - sum(out.values())
        return {"bed": sum(out.values()) + glue - out["head"], "head": out["head"], "parts": {**out, "glue and feet": glue}}

    def cost(self):
        c = M.shared_cost()
        c.ops = [o for o in c.ops if o.process != "weld"]
        w, L = Q.lengths(S.path), Q.L
        c.laser("bed", "S235_sheet", int(S.t), w * L * 1e-6, 2 * (w + L) * 1e-3 + 1.5, 24, utilisation=0.9)
        c.op("bed", "2 folds", "brake", 20, 3.0)
        c.laser("cross plates", "S235_sheet", int(S.te), len(S.ribs) * 0.10, len(S.ribs) * 2.0, 8 * len(S.ribs), parts=len(S.ribs))
        c.laser("side walls", "S235_sheet", int(T_WALL), 2 * 0.27, 2 * 2.0, 16, parts=2)
        c.bends("cross plates and glue angles", 42)                      # counted in design/flat/flat.json
        c.bends("tabs on the bars", sum(z0 < z < z1 for z in S.ribs for _, (z0, z1), _, _ in bars()))
        c.mat("bar below the headstock", "cold_drawn_flat", 2.1)
        c.op("bar below the headstock", "saw to length, minutes assumed", "saw_drill", 0, 1.5)
        c.laser("floor", "S235_sheet", 2, 0.31 * L * 1e-3, 2.3, 24)
        c.bends("floor", 2)
        area = sum(Polygon(o).length * (b - a) + Polygon(o).area for o, (a, b) in MOTOR_BOX.values()) * 1e-6
        area += sum(bay_area(n) for n in BAY)
        c.laser("motor box and bays", "S235_sheet", BOX_T, area, 4.4, 18, parts=3)
        c.bends("motor box and bays", 23)                                # flat.json, without the doors
        c.op("bed", "blast or grind the bond areas, wipe", "assembly", 10, 8, status="awaiting trial")
        c.op("bed", "glue and rivet, face down on a flat plate; cure over night", "assembly", 15, 30, status="awaiting trial")
        c.bends("headstock", 4)                                          # flanges at the end plates; those at the bed are in the shared list
        c.op("headstock", "drill and tap 8 threads M5, minutes assumed", "saw_drill", 5, 5.0, status="awaiting trial")
        c.op("headstock", "glue and screw the four plates", "assembly", 5, 8, status="awaiting trial")
        c.mat("glue", "epoxy_structural", GLUE_KG)
        c.bought.append(("60 rivets, 16 screws", 6.0, "assumed"))
        c.bought.append(("thread bars 2 x 540 x 30 x 12, two pads", 9.0, "assumed"))
        c.op("bed", "align first rail with a dial gauge, second with the saddle; torque in three steps", "assembly", 5, 20, tolerance="0.02")
        M.mill_face(c)
        c.mat("rail shoulder", "cold_drawn_flat", 0.25)
        c.op("bed", "glue the shoulder strip before milling; mill its edge and top in the same clamping", "mill_small", 0, 3.0, "+Y", "master rail strip",
             "3 jacks + 4 toe clamps", "D16 end mill", "0.010")
        c.coat_m2 = COAT_M2
        c.one_time += [("bending trial and glue fixture", 200.0)]
        return c


GLUE_KG = 0.4                                    # the seams take 0.13 kg at GLUE_T; three times that for gaps, squeeze-out and mixing, assumed
# Painted after gluing, outside only: bed, floor and walls 1.20 m2, bays and motor box from the inside 0.50 (design/flat/flat.json), headstock 0.15,
# a twentieth more for edges. The faces towards the dry sand and the seams stay bare. Paint that cures without an oven: the glue would not stand 180 C
COAT_M2 = 1.95


_MC = Glued()
build_model, mass_structure_kg, cost = _MC.build_model, _MC.mass_structure_kg, _MC.cost

Z_RANGE = (M.Z_MIN, M.Z_MAX)                     # tool plane: scanner on the master ring; X motor 4 mm before the right wall (issue 73)
APRON = {"x": (78.0, 284.0), "z": (-M.BEAM_D - 105, -55.0), "t": 2.0, "lip": 34.0}     # z from the tool plane
HOOD = {"x": (110.0, 182.0), "y": M.Y_SAD + 11.0, "z": M.SAD_DZ[0]}             # the apron steps up over Z motor, coupling and bearing, all the way to the saddle
Z_SHIM = 3.0                                  # under BK15 and BF15 (centre height 28), so the axis clears the frame of the motor
Z_FLANGE = -80.0                              # front face of the Z motor
Z_PLATE, WING = (Z_FLANGE + 0.1, Z_FLANGE + 15.1), 39.0      # its plate, wider at the foot for two screws
Z_BRACKET = (-86.0, -58.0)                    # thread bar below it
Z_GUARD = {"x": (109.0, 183.0), "y": M.Y_FACE + 52.5, "z": (Z_PLATE[1], 18.5)}
GUARD_FOOT = 12.0
FENCE_X, FENCE_H, FENCE_FOOT = 66.0, 27.0, 10.0                 # upstand on the bed, passes 3 mm under the saddle
WEEP = (20.0, 90.0, 5.0)                      # slots at the foot of the fence, length, pitch and height: what drips from the apron lands behind it
RIM = 8.0                                     # edge turned up at the left end of the apron, or it drips on the rails that lie open there
BELLOWS_X, BELLOWS_Y = (72.0, 251.8), (-145.0, -87.0)     # its uphill side drips behind the strip beside the uphill rail (enclosure.RAIL_GUTTER)
FOLD = 8.0                                    # open to closed length of the bellows (assumed)
ROOF, ROOF_T, ROOF_Y = M.EAR[0] + 0.5, 2.0, M.Y_SAD + 45.5       # strips on the ears of the turret pad, over the X blocks; the bellows start at them

COVERS = [("apron, 2 mm sheet with one flange, assumed", 13.0), ("bellows 178 wide, 270 open, assumed", 28.0),
          ("two X bellows 128 wide, 121 and 120 open, assumed", 28.0), ("fence, X-rail lip and headstock lids, 2 mm, assumed", 11.0),
          ("hand lever and shoulder screw M6 for the foot of the scanner, assumed", 3.0)]


def shoulder_cost():
    """X rail seats and shoulder on the saddle, milled in one clamping; minutes assumed."""
    c = M.Cost()
    c.mat("saddle shoulder", "cold_drawn_flat", 0.08)
    n = holes.saddle(sys.modules[__name__])
    c.op("saddle", f"drill {len(n)} holes, sink {sum(h.sink is not None for h in n)}; 0.4 min each, assumed", "saw_drill", 10, 0.4 * len(n))
    c.op("saddle", "groove for the Z screw, 23 x 12.5 x 245, minutes assumed", "mill_small", 0, 6.0)
    c.op("saddle", "glue the shoulder strip, mill two X rail seats and the shoulder edge", "mill_small", 30, 12.0, "+Y", "Z block faces", "4 toe clamps",
         "D40 face mill, D16 end mill", "0.015")
    return c


def delta_cost_eur():
    return M.DELTA + COVERS + [("X rail seats and shoulder milled on the saddle", shoulder_cost().total(100))]


X_TIP = (M.X_BORE, M.X_BACK)                  # drills reach the axis at -32, the smallest thread bar needs -33.3; at the other end the X bellows is closed
BAR_L = 90.0                                  # holder_max.bar_out in params/turret.yaml: longest drill or boring bar in front of the disc
SWING = {"swing": ("scan", M.plane("scan")), "swing_master": ("master", M.plane("master"))}   # indexing at X_TIP[1]
SHELF_Y = M.Y_SAD + 49.5                      # under side of the 1.5 mm shelf, 2 mm above the lips; the cables roll 2 mm above it
MOTOR_X = 241.0                               # inner face of the plate behind the X rails
PLATE_FOOT, PLATE_FEET = 14.0, ((134.0, 161.0),)      # its folded foot beside BK12: how far it reaches, and where along the spindle; on the other side the saddle ends at X 250
# Mounting parts: sizes in params/bought_parts.yaml
ZS_Y, XS_Y = M.Y_FACE + M.ZS_H, M.Y_SAD + M.XS_H  # screw axes
X_MOTOR_DY = 41.0                             # axis of the X motor above the saddle
X_MOTOR_DZ = M.XS_DZ + math.sqrt(bought.belt_centres() ** 2 - (X_MOTOR_DY - M.XS_H) ** 2)      # beside the slide, belt 1:1; its length sets the distance
Z_NEAR, Z_FAR, X_BK = 17.0, 527.0, 244.0       # ends of BK15, BF15 and BK12 where the screw comes from
NUT_BLOCK = {"half": 42.0, "screw": 37.0}      # half width under the saddle and place of its two screws
ARM_T = 3.0                                   # sheet that carries the cable chain, between saddle and bracket
X_BRACKET = 252.0                             # foot of its bracket, beside the bellows
X_FLANGE = 274.0                              # front face of the X motor
SHOULDER = {"z": 3.5, "x": 3.0, "w": 12.0}    # height of the rail shoulders, HIWIN assembly manual table 12.9: HG20 3.5, HG15 3.0 mm
RAIL_BAR = BARS_X
TURNED = (109.0, -20.0)                       # cross plates whose flanges point to the headstock, away from the bay and from the thread bar of BK15 beside them


LID_X = math.sqrt(55.2**2 - M.HS_TOP ** 2)     # headstock lids reach the D110 cartridge


X_BELLOWS = M.FT_X[1] + M.EAR[0] + 0.5        # its fixed end from the turret axis


def apron_rim():
    """Outline of the strip at the left end of the apron, in X and Y."""
    (x0, x1), (h0, h1), y, hy, t = APRON["x"], HOOD["x"], M.Y_SAD, HOOD["y"], APRON["t"]
    up = [(x0, y + RIM), (h0 - RIM, y + RIM), (h0 - RIM, hy + RIM), (h1 + RIM, hy + RIM), (h1 + RIM, y + RIM), (x1, y + RIM)]
    return [(x0, y - t), *up, (x1, y - t), (h1 - t, y - t), (h1 - t, hy - t), (h0 + t, hy - t), (h0 + t, y - t)]


def bellows_room():
    """(open length, room when closed) of the bellows between saddle and bearing block, mm."""
    end = M.BED_Z[1] - 5
    return end - Z_RANGE[0] - M.SAD_DZ[1], end - Z_RANGE[1] - M.SAD_DZ[1]


def x_bellows_room():
    """The same for the bellows between the turret pad and the X motor. It starts at the ears of the pad and reaches over the ends of the blocks."""
    b = M.PARTS["turret"]["tip_r"] + X_BELLOWS
    return MOTOR_X - X_TIP[0] - b, MOTOR_X - X_TIP[1] - b


def folds(name, lo, hi, axis, n, depth=4.0):
    """Bellows as a hollow zigzag box along machine axis 0 (X) or 2 (Z), open towards the machine bed."""
    P = M.Part(name, kind="bought", color="#2b2b2b")
    p = (hi[axis] - lo[axis]) / n
    for i in range(n):
        d = 0 if i % 2 else depth
        a, b = list(lo), list(hi)
        a[axis], b[axis] = lo[axis] + i * p, lo[axis] + (i + 1) * p
        o = 2 - axis
        a[o], b[o], b[1] = a[o] + d, b[o] - d, b[1] - d
        P.box(a, b)
    a, b = list(lo), list(hi)
    a[axis], b[axis], a[1], b[1] = a[axis] - 1, b[axis] + 1, a[1] - 1, b[1] - 7
    a[2 - axis], b[2 - axis] = a[2 - axis] + depth + 2, b[2 - axis] - depth - 2
    P.box(a, b, op="cut")
    return (name, P, None, "cover")


# Which tool of the standard set stands at the work, by position; none = as it is after a scan
AT_WORK = {"cut": 1, "bore": 7, "tailstock": 1, "tailstock_near": 1, "chuck": 1, "drill": 5, "packed": 8}


LONG = ("scan_long", "scan_long_start")       # whole part in one go with the scanner pushed forward; the turret stands so that the drill passes beside the scanner


def turret(pose, xa, z0, lifted=False):
    """The finished turret (turret/) in the machine frame. Its part names get the prefix turret_, tools stay tool_1 to tool_8."""
    from turret import model as T
    if pose in LONG:
        from .scan_head import turn_for_scan
        steps = turn_for_scan([T.STATIONS.index(6) + 1])[0] - 1
    else:
        steps = T.STATIONS.index(AT_WORK[pose]) if pose in AT_WORK else 0
    parts = T.scene("lifted" if lifted else "clamped", steps, at=(xa, 0, z0), x_tip=xa - T.P["tip_r"])
    return [(n if n.startswith(("turret_", "tool_")) else f"turret_{n}", p, A, "turret") for n, p, A, _ in parts]


def block_screws(xa, z0):
    """(x, z) of the 16 M4 screws of the X blocks: threads 26 mm apart both ways (HGH15CA, HIWIN HG table 3.6)."""
    return [(xa + dx + a, z0 + dz + b) for dx in M.XB_X for dz in M.XB_Z for a in (-13, 13) for b in (-13, 13)]


def mounts(z0, xa):
    """Screws with nuts, support units and motors, spindle with its bearings, thread bars: as their makers ask."""
    out = []

    def add(name, color, group, kind="bought"):
        P = M.Part(name, kind=kind, color=color)
        out.append((name, P, None, group))
        return P
    zx, zs = (0, 0, 1), M.ZS_X
    # Z: motor, coupling and BK15 on a 3 mm shim beside the headstock, so the loaded part of the screw is short; BF15 on the same shim at the far end
    q, bk, up = bought.B["screws"]["z"], bought.B["supports"]["BK15"], (0, 1, 0)
    dn, face, shim = (0, 0, -1), Z_NEAR, M.Y_FACE + Z_SHIM                 # headstock end of the bearing block looks towards the motor
    sho = face + bk["stack"] - bk["l"]                             # shoulder of the screw against the sleeve
    far = Z_FAR + (20.0 - bought.B["bearings"]["6002ZZ"][2]) / 2      # against the ball bearing of BF15
    P = add("z_screw", "#d0d0d0", "screws")
    bought.screw(P, [zs, ZS_Y, sho], dn, up, q, far - sho)
    bought.support(add("z_float", "#7d868e", "screws"), [zs, shim, Z_FAR], zx, up, "BF15")
    bought.support(add("z_fixed", "#7d868e", "screws"), [zs, shim, face], dn, up, "BK15")
    bought.lock_nut(add("z_lock_nut", "#555c63", "screws"), [zs, ZS_Y, sho], dn, up, q, bk["stack"])
    for i, (lo, hi) in enumerate(((face - bk["l"], face), (Z_FAR, Z_FAR + 20))):
        add(f"z_shim{i}", "#8d959c", "screws", "machined").box([zs - 35, M.Y_FACE, lo], [zs + 35, shim, hi])
    f = z0 + 80
    bought.nut(add("z_nut", "#c7b26a", "screws"), [zs, ZS_Y, f - 10], zx, up, q)
    P = add("z_nut_block", M.BLUE, "saddle", "machined")
    w = NUT_BLOCK["half"]
    P.box([zs - w, M.Y_FACE + 6, f], [zs + w, M.Y_ZB, f + 14]), P.box([zs - 30, M.Y_ZB - 1, f], [zs + 30, M.Y_SAD, f + 14])
    P.cyl([zs, ZS_Y, f - 1], zx, 36.2, 16, op="cut")
    r = q["bolt_circle"] / math.sqrt(8)
    for i, j in ((-1, -1), (1, -1), (-1, 1), (1, 1)):              # four of the six screws of the nut; the middle two would leave the block
        P.cyl([zs + i * r, ZS_Y + j * r, f - 1], zx, holes.CORE["M6"], 16, op="cut")
    for s in (-1, 1):
        P.cyl([zs + s * NUT_BLOCK["screw"], M.Y_ZB - 16, z0 + 87.0], up, holes.CORE["M5"], 17, op="cut")
    # Z motor: IP67 (read), so it needs no box. Its plugs look to the front rail's side, away from the headstock
    fz, half = Z_FLANGE, bought.B["motor"]["frame"] / 2
    bought.motor(add("z_motor", "#222222", "motors"), [zs, ZS_Y, fz], zx, (1, 0, 0))
    # its plate: 15 mm steel standing on the bed. A bent foot would hide the two lower screws of the motor, which stand 6 mm over the bed
    P, (za, zb) = add("z_motor_plate", "#8d959c", "motors", "machined"), Z_PLATE
    P.box([zs - half, M.Y_FACE, za], [zs + half, ZS_Y + half, zb]), P.box([zs - WING, M.Y_FACE, za], [zs + WING, M.Y_FACE + 20, zb])
    P.cyl([zs, ZS_Y, za - 1], zx, 50, zb - za + 2, op="cut")
    r = bought.B["motor"]["hole_circle"] / math.sqrt(8)
    for i, j in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        P.cyl([zs + i * r, ZS_Y + j * r, za - 1], zx, holes.CORE["M5"], zb - za + 2, op="cut")
    for h in holes.bed(sys.modules[__name__]):
        if h.why == "Z motor plate":
            P.cyl([h.x, M.Y_FACE - 1, h.z], up, holes.PASS["M6"], 40, op="cut")
    end = sho - q["seat_l"] - q["drive_l"]                         # the end of the screw stands 1 mm inside the spider
    bought.coupling(add("z_coupling", "#b8bec5", "motors"), [zs, ZS_Y, end + 1 + bought.B["coupling"]["hub"]], dn, up, (q["drive_d"], bought.B["motor"]["shaft_d"]))
    P = add("z_guard", "#d08a3c", "cover", "machined")             # 1.5 mm sheet over coupling and bearing, sealed to the bed
    (gx0, gx1), gy, (ga, gb) = Z_GUARD["x"], Z_GUARD["y"], Z_GUARD["z"]
    P.box([gx0, M.Y_FACE, ga], [gx1, gy, gb]), P.box([gx0 + 1.5, M.Y_FACE - 1, ga - 1], [gx1 - 1.5, gy - 1.5, gb - 1.5], op="cut")
    P.cyl([zs, ZS_Y, gb - 2], zx, 22, 4, op="cut")
    P.box([gx0 - GUARD_FOOT, M.Y_FACE, ga + 5], [gx0 + 1, M.Y_FACE + 1.5, gb - 5])      # foot on its downhill side for two screws
    # X: ball bearing in a plate at the lower end, BK12 behind the rails, belt to the motor beside the slide
    zc, ex, q, bk = z0 + M.XS_DZ, (1, 0, 0), bought.B["screws"]["x"], bought.B["supports"]["BK12"]
    sho, far = X_BK - (bk["stack"] - bk["l"]), -13.0
    bought.screw(add("x_screw", "#d0d0d0", "screws"), [sho, XS_Y, zc], ex, up, q, sho - far)
    d, D, w = bought.B["bearings"]["6000ZZ"]
    P = add("x_float", "#7d868e", "screws", "machined")
    P.box([-24, M.Y_SAD, zc - 22], [far, M.Y_SAD + 41, zc + 22]), P.cyl([-25, XS_Y, zc], ex, D - 4, 13, op="cut"), P.cyl([far - w, XS_Y, zc], ex, D, w + 1, op="cut")
    for s in (-1, 1):
        P.cyl([-18.5, M.Y_SAD - 1, zc + s * 16.0], up, holes.CORE["M5"], 13, op="cut")
    P = add("x_float_bearing", "#8e8f60", "screws")
    P.cyl([far - w, XS_Y, zc], ex, D, w), P.cyl([far - w - 1, XS_Y, zc], ex, d, w + 2, op="cut")
    bought.support(add("x_fixed", "#7d868e", "screws"), [X_BK, M.Y_SAD, zc], ex, up, "BK12")
    bought.lock_nut(add("x_lock_nut", "#555c63", "screws"), [sho, XS_Y, zc], ex, up, q, bk["stack"])
    a = xa + M.FT_X[1]                                             # nut flange on the uphill end of the block under the turret foot
    bought.nut(add("x_nut", "#c7b26a", "screws"), [a + 10, XS_Y, zc], (-1, 0, 0), up, q)
    P = add("x_nut_block", "#6f93b8", "cross", "machined")
    P.box([a - 40, M.Y_SAD + 4, zc - 23], [a, M.Y_XB, zc + 23]), P.cyl([a - 41, XS_Y, zc], ex, 28.2, 42, op="cut")
    rn = q["bolt_circle"] / math.sqrt(8)
    for s in (-1, 1):                                              # the lower two of the six screws of the nut; cutting presses the flange onto the block
        P.cyl([a - 15, XS_Y - rn, zc + s * rn], ex, holes.CORE["M5"], 16, op="cut")
    for h in holes.nut_foot(sys.modules[__name__], xa):
        P.cyl([h.x, M.Y_XB - 12, z0 + h.z], up, holes.CORE["M4"], 13, op="cut")
    m, g = bought.B["motor"], bought.B["belt"]
    ym, zm, hub = M.Y_SAD + X_MOTOR_DY, z0 + X_MOTOR_DZ, sho + q["seat_l"] + 0.5       # the pulleys begin behind the thread of the lock nut
    P = add("x_screw_pulley", "#8e959c", "motors")
    bought.pulley(P, [hub, XS_Y, zc], ex, up, q["drive_d"])
    P2 = add("x_motor_pulley", "#8e959c", "motors")
    bought.pulley(P2, [hub, ym, zm], ex, up, m["shaft_d"])
    mid = hub + g["l"] - g["face"] / 2
    bought.belt_loop(add("x_belt", "#1b1e21", "motors"), [mid, XS_Y, zc], [mid, ym, zm], ex)
    bought.motor(add("x_motor", "#222222", "motors"), [X_FLANGE, ym, zm], ex, up, {**bought.B["motor"], **bought.B["motor_x"]})      # with brake: without current the slide would only be held by friction
    y = M.Y_SAD + ARM_T + 0.1
    P = add("x_motor_bracket", "#8d959c", "motors", "machined")    # 4 mm sheet with one bend, so its radius ends below the lower screws of the motor; slots along the slide tighten the belt
    P.box([X_FLANGE + 0.1, y, zm - half], [X_FLANGE + 4, ym + half, zm + half]), P.box([X_BRACKET, y, zm - half], [X_FLANGE + 1, y + 4, zm + half])
    P.cyl([X_FLANGE - 1, ym, zm], ex, 50, 9, op="cut")
    for i, j in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        P.cyl([X_FLANGE - 1, ym + i * r, zm + j * r], ex, 5.5, 9, op="cut")
    for s in (-1, 1):                                              # slots, 4 mm to either side
        x, z = X_BRACKET + 9.0, zm + s * 20.0
        P.box([x - 3.3, y - 1, z - 4], [x + 3.3, y + 7, z + 4], op="cut")
        for e in (-4, 4):
            P.cyl([x, y - 1, z + e], up, 6.6, 8, op="cut")
    # guides
    for i, x in enumerate(M.ZR_X):
        bought.rail(add(f"zrail{i}", M.STEEL_, "rails"), [x, M.Y_FACE, M.ZR_Z[0]], zx, up, bought.B["guides"]["20"], M.ZR_Z[1] - M.ZR_Z[0])
        for j, dz in enumerate(M.ZB_DZ):
            bought.block(add(f"zblock{i}{j}", M.ORANGE, "rails"), [x, M.Y_FACE, z0 + dz], zx, up, bought.B["guides"]["20"])
    for j, dz in enumerate(M.XB_Z):
        bought.rail(add(f"xrail{j}", M.STEEL_, "rails"), [M.XR_X[0], M.Y_SAD, z0 + dz], ex, up, bought.B["guides"]["15"], M.XR_X[1] - M.XR_X[0])
        for i, dx in enumerate(M.XB_X):
            bought.block(add(f"xblock{i}{j}", M.ORANGE, "rails"), [xa + dx, M.Y_SAD, z0 + dz], ex, up, bought.B["guides"]["15"])
    out += SP.turning_parts()
    bed = holes.bed(sys.modules[__name__])
    y, count = M.Y_FACE - S.t, {}
    for (x0, x1), (z0_, z1_), tb, why in bars():                   # those of the tailstock are drawn in tailstock/model.py
        if why == "tailstock bar":
            continue
        name = why.replace(" ", "_")
        i = count[name] = count.get(name, -1) + 1
        P = add(f"{name}{i}" if why != "head bar" else name, "#4d555c", "structure", "machined")
        P.box([x0, y - tb, z0_], [x1, y - GLUE_T, z1_]), holes.drill(P, [h for h in bed if x0 < h.x < x1 and z0_ < h.z < z1_], y - tb, y)
    # shoulders below the rails, so the weight of the slides rests against them
    x = M.ZR_X[0] - 10
    add("z_shoulder", "#e0c060", "rails", "machined").box([x - SHOULDER["w"], M.Y_FACE, M.ZR_Z[0]], [x, M.Y_FACE + SHOULDER["z"], M.ZR_Z[1]])
    zr = z0 + M.XB_Z[0] - 7.5
    add("x_shoulder", "#e0c060", "rails", "machined").box([M.XR_X[0], M.Y_SAD, zr - SHOULDER["w"]], [M.XR_X[1], M.Y_SAD + SHOULDER["x"], zr])
    return out


REPLACED = ("saddle", "z_screw", "x_screw", "z_motor", "x_motor", "cartridge", "spindle_shaft", "master_land", "chuck", "spindle_pulley_guard", "ts_sole", "ts_column", "ts_head", "ts_quill")
BOXED = ("zrail", "zblock", "xrail", "xblock")          # drawn as boxes in methods/machine.py, here as bought


def tailstock(pose):
    """The finished tailstock (tailstock/model.py): at the longest work, at the shortest, or parked with the quill drawn in."""
    from tailstock import model as K
    at = {"tailstock": M.TS_WORK[0], "tailstock_near": M.TS_NEAR}
    return K.scene(at[pose], K.P["quill"]["work_out"]) if pose in at else K.scene(K.P["travel"]["front"][1])


def scene(pose):
    """Swing positions: the disc lifted at the place where it turns; design/fit.py turns it."""
    lifted, shift = pose in SWING, M.SCAN_SHIFT if pose in LONG else 0.0
    pose = SWING[pose][0] if lifted else pose
    parts = [p for p in _MC.scene(pose) if p[3] != "turret"]
    z0 = M.plane(pose)
    xt = {"cut": 20.0, "bore": X_TIP[0], "packed": -32.0, "scan": X_TIP[1], "scan_end": X_TIP[1], "scan_long": X_TIP[1], "scan_long_start": X_TIP[1], "master": X_TIP[1], "tailstock": 20.0, "tailstock_near": 20.0, "drill": -32.0, "chuck": 20.0}[pose]
    xa = xt + M.PARTS["turret"]["tip_r"]
    (x0, x1), (a, b), t = APRON["x"], APRON["z"], APRON["t"]
    B, C = M._box, "#d08a3c"
    top = M.Y_SAD
    ap = [B("apron", (x0, top - t, z0 + a), (x1, top, z0 + b), C, 1, "cover"),
          B("apron_lip", (x0, top - APRON["lip"], z0 + a), (x0 + t, top - t, z0 + b), C, 1, "cover")]
    (h0, h1), hy, he = HOOD["x"], HOOD["y"], z0 + HOOD["z"]
    ap[0][1].box([h0, top - t, z0 + a], [h1, hy, he]), ap[0][1].box([h0 + t, top - t - 1, z0 + a - 1], [h1 - t, hy - t, he - t], op="cut")
    rim = M.Part("apron_rim", kind="machined", color=C)                                     # flat strip along its left end, up over the hood
    rim.prism([0, 0, z0 + a - t - 0.02], [1, 0, 0], [0, 1, 0], apron_rim(), t)
    ap.append((rim.name, rim, None, "cover"))
    ap[0][1].box([M.SAD_X[1] + 0.1, top - t, z0 + b - 0.01], [x1, top, z0 + 61.9]), ap[0][1].box([270.1, top - t, z0 + 61.8], [x1, top, z0 + X_MOTOR_DZ + 31])      # strip along the saddle: closes the way to the gutter
    parts = [p for p in parts if p[0] not in REPLACED + scan_head.REPLACED and not p[0].startswith(BOXED)] + scan_head.parts(M, z0 - M.BEAM_D, shift)
    sd = M.Part("saddle", kind="machined", color=M.BLUE)
    sd.box([M.SAD_X[0], M.Y_ZB, z0 + M.SAD_DZ[0]], [M.SAD_X[1], M.Y_SAD, z0 + M.SAD_DZ[1]])
    sd.box([M.SAD_X[1] - 1, M.Y_ZB, z0 + 62], [270, M.Y_SAD, z0 + M.SAD_DZ[1]])               # X bearing and motor
    sd.box([X_BRACKET, M.Y_ZB, z0 + M.SAD_DZ[1] - 1], [270, M.Y_SAD, z0 + X_MOTOR_DZ + 30])      # ear under the bracket of the X motor
    sd.box([M.ZS_X - 38, M.Y_ZB - 1, z0 + M.SAD_DZ[1] - 4], [M.ZS_X + 38, M.Y_SAD + 1, z0 + M.SAD_DZ[1] + 1], op="cut")     # passes over the end bearing of the screw
    sd.box([M.ZS_X - 21, M.Y_ZB - 1, z0 + 66], [M.ZS_X + 21, M.Y_SAD + 1, z0 + 130], op="cut")                 # window for the Z nut
    sd.box([M.ZS_X - 31, M.Y_ZB - 1, z0 + 66], [M.ZS_X + 31, M.Y_SAD + 1, z0 + 94.5], op="cut")   # its flange and block
    sd.box([M.ZS_X - 11.5, M.Y_ZB - 1, z0 + M.SAD_DZ[0] - 1], [M.ZS_X + 11.5, ZS_Y + 11.5, z0 + M.SAD_DZ[1] + 1], op="cut")
    holes.drill(sd, holes.saddle(sys.modules[__name__]), M.Y_ZB, M.Y_SAD, z0)
    for q in parts:                                                                             # cross plates make way for the bars
        if q[0] == "turret_foot":
            q[1].box([xa + M.FT_X[0] - 1, M.Y_XB - 1, z0 + M.XS_DZ - 15], [xa + M.FT_X[1] + 1, M.Y_SAD + 40, z0 + M.XS_DZ + 15], op="cut")
            for x, z in block_screws(xa, z0):                                          # sunk, so turret and lips lie flat on the pad
                q[1].cyl([x, M.Y_XB - 1, z], [0, 1, 0], 4.5, 30, op="cut"), q[1].cyl([x, M.Y_XB + 12, z], [0, 1, 0], 7.4, 20, op="cut")
            holes.drill(q[1], holes.nut_foot(sys.modules[__name__], xa), M.Y_XB, M.Y_XB + M.T_FOOT, z0)
            from turret.model import FOOT_BOLTS
            for x, z in FOOT_BOLTS:
                q[1].cyl([xa + x, M.Y_XB - 1, z0 + z], [0, 1, 0], 8.1, 30, op="cut")     # M8 thread for the turret, through; its screws end 2 mm before the X blocks
        if q[0] == "bed_sheet":
            holes.drill(q[1], holes.bed(sys.modules[__name__]), M.Y_FACE - S.t, M.Y_FACE)
        if q[0] == "headstock":
            head_flanges(q[1])
            SP.cut_headstock(q[1], (M.HS_Z[0] - M.HS_T / 2, M.HS_Z[0] + M.HS_T / 2))
        if q[0].startswith("rib"):
            z = float(q[0].split("_")[-1])
            for (x0, x1), (a_, b_), tb, _ in bars():
                if a_ - 1 < z < b_ + 1:                                                # open notch, 1 mm of glue below the bar, and a tab folded against it
                    y, w, s = M.Y_FACE - S.t - tb - TAB_GAP, S.te, -1 if z in TURNED else 1
                    q[1].box([x0 - 1, y, z - 5], [x1 + 1, M.Y_FACE, z + 5], op="cut")
                    lo, hi = sorted((z - s * w / 2, z + s * (FLANGE - w / 2)))
                    q[1].box([x0 + 1, y - w, lo], [x1 - 1, y, hi])
    foot = B("scan_foot", (HOOD["x"][1] + 1, top, z0 + a + shift), (scan_head.FOOT_X, top + 5, z0 + b + 40 + shift), "#8a5fb0", 1, "scanner")
    for x, z in scan_head.GUIDES:                                                              # slots: their ends are the two stops
        foot[1].box([x - 3.3, top - 1, z0 + z - M.SCAN_SHIFT + shift], [x + 3.3, top + 6, z0 + z + shift], op="cut")
        for e in (0, -M.SCAN_SHIFT):
            foot[1].cyl([x, top - 1, z0 + z + e + shift], [0, 1, 0], 6.6, 7, op="cut")
    fence = B("fence", (FENCE_X, M.Y_FACE, M.HS_Z[1] + 25), (FENCE_X + 1.5, M.Y_FACE + FENCE_H, M.BED_Z[1]), C, 1, "cover")
    for z in np.arange(M.BED_Z[1] - WEEP[0], M.HS_Z[1] + 45, -WEEP[1]):
        fence[1].box([FENCE_X - 1, M.Y_FACE - 1, z], [FENCE_X + 3, M.Y_FACE + WEEP[2], z + WEEP[0] + 1], op="cut")
    fence[1].box([FENCE_X - FENCE_FOOT, M.Y_FACE, M.HS_Z[1] + 25], [FENCE_X + 1, M.Y_FACE + 1.5, M.BED_Z[1]])          # glued to the bed
    be = folds("bellows", (BELLOWS_X[0], BELLOWS_Y[0], z0 + M.SAD_DZ[1]), (BELLOWS_X[1], BELLOWS_Y[1], M.BED_Z[1] - 0.3), 2, 8)
    xb = folds("x_bellows", (xa + X_BELLOWS, M.Y_SAD + SHOULDER["x"] + 0.5, z0 + 35), (MOTOR_X, ROOF_Y + ROOF_T, z0 + 163), 0, 8, 2.5)
    lids = [B(f"head_lid{i}", (a, M.HS_TOP - 2, M.HS_Z[0] + M.HS_T / 2), (b, M.HS_TOP, M.HS_Z[1] - M.HS_T / 2), C, 1, "cover") for i, (a, b) in enumerate(((-73.5, -LID_X), (LID_X, 73.5)))]
    p = xa + M.FT_X[0]
    roof = B("x_lip", (p - ROOF, ROOF_Y, z0 + M.FT_DZ[0]), (p, ROOF_Y + ROOF_T, z0 + M.FT_DZ[1]), C, 1, "cover")
    up = B("x_lip_up", (xa + M.FT_X[1], ROOF_Y, z0 + M.FT_DZ[0]), (xa + X_BELLOWS, ROOF_Y + ROOF_T, z0 + M.FT_DZ[1]), C, 1, "cover")
    plate = B("x_motor_plate", (MOTOR_X, M.Y_SAD, z0 + 34), (MOTOR_X + 2, SHELF_Y, z0 + 162), "#55606b")
    plate[1].cyl([MOTOR_X - 1, XS_Y, z0 + M.XS_DZ], [1, 0, 0], 24, 4, op="cut")             # X screw passes
    for a, b in PLATE_FEET:
        plate[1].box([MOTOR_X + 1, M.Y_SAD, z0 + a], [MOTOR_X + PLATE_FOOT, M.Y_SAD + 2, z0 + b])
    from turret.model import CB, P as TP
    shelf = B("cable_shelf", (CB["end"][0][0] - 14, SHELF_Y, z0 + 132), (MOTOR_X + 3.5, SHELF_Y + 1.5, z0 + 159), "#55606b")     # the two moving cables of the turret roll over it
    shelf[1].box([MOTOR_X + 2, SHELF_Y - 11, z0 + 132], [MOTOR_X + 3.5, SHELF_Y + 1.5, z0 + 159])       # folded down behind the motor plate
    clamp = B("cable_clamp", (CB["end"][0][0] - 12, SHELF_Y + 1.5, z0 + 132), (CB["end"][0][0], SHELF_Y + 13, z0 + 155), "#23272a", 1, "saddle")
    for _, y, z in CB["end"]:
        clamp[1].cyl([CB["end"][0][0] - 13, y, z0 + z], [1, 0, 0], TP["cables"]["od"] + 0.1, 14, op="cut")
    x, y, z = load("coolant")["loop"]["end"]
    clamp[1].cyl([x - 13, y, z0 + z], [1, 0, 0], load("coolant")["hose"]["od"] + 0.1, 14, op="cut")
    caps = M.Part("saddle_caps", kind="bought", color="#23272a")       # plastic caps on the sunk screws of the Z carriages, or each head holds 1 ml
    for h in holes.saddle(sys.modules[__name__]):
        if h.sink == "top":
            caps.cyl([h.x, M.Y_SAD - 2.5, z0 + h.z], [0, 1, 0], holes.SINK[h.thread] - 0.1, 2.4)
    screws = M.Part("x_block_screws", kind="bought", color="#23272a")
    for x, z in block_screws(xa, z0):
        screws.cyl([x, M.Y_XB, z], [0, 1, 0], 4, 13), screws.cyl([x, M.Y_XB + 12.05, z], [0, 1, 0], 7, 4)
    foot[1].box([187.9, top - 1, z0 - M.BEAM_D - 100.1 + shift], [194.1, top + 6, z0 - M.BEAM_D - 69.9 + shift], op="cut")  # slot for the post
    return parts + tailstock(pose) + mounts(z0, xa) + turret(pose, xa, z0, lifted) + [shelf, clamp, (caps.name, caps, None, "saddle"), (screws.name, screws, None, "cross"), up, plate, ("saddle", sd, None, "saddle"), foot, *ap, fence, be, xb, *lids, roof]


FIT_IGNORE = M.FIT_IGNORE + [("spindle_shaft", "scan_beam"), *[(f"bearing_front{q}", "scan_beam") for q in ("", "_cup", "_rollers", "_cage")], ("chuck_studs", "scan_beam"), ("chuck_nuts", "scan_beam"), ("chuck_jaws", "work"), ("x_belt", "x_motor_pulley"), ("x_belt", "x_screw_pulley"), ("x_motor", "x_motor_pulley"), ("x_screw", "x_screw_pulley"), ("z_coupling", "z_screw"), ("ts_centre", "work")]
CLAIMS = {
    "R10": {"ok": True, "value": f"D100 x 100 in the chuck, D40 x {M.WORK_L:g} to the centre; tool plane z {Z_RANGE[0]:g} to {Z_RANGE[1]:g}, tip X {X_TIP[0]:g} to {X_TIP[1]:g}: drills reach the axis", "evidence": "sketch"},
    "R11": {"ok": True, "value": f"8-station D146 disc; a full turn with the tip at X {X_TIP[1]:g} clears everything with tools up to {BAR_L:g} mm long", "evidence": "sketch"},
    "R12": {"ok": True, "value": f"beam {M.BEAM_D:g} mm ahead of the tool, parts up to {Z_RANGE[1] - M.BEAM_D - JAWS:g} mm out of the jaws; up to {Z_RANGE[1] - M.BEAM_D + M.SCAN_SHIFT - JAWS:g} mm once the scanner is pushed {M.SCAN_SHIFT:g} mm nearer to the tools by hand, whole part in one scan; the turret first turns so that the drill passes beside the scanner", "evidence": "sketch"},
    "R13": {"ok": True, "value": "all covers slope 45 deg to the open lower edge; 3D water check: everything runs into the chip drawer, 18 to 24 ml stay behind the covers; with the lid closed no drop or chip leaves the machine, mist not checked", "evidence": "sketch"},
    "R14": {"ok": True, "value": "Z rails and screw under apron, saddle and bellows behind a fence; X rails under a lip", "evidence": "sketch"},
    "R15": {"ok": True, "value": "closed sheet body", "evidence": "sketch"},
    "R16": {"ok": True, "value": "room kept free: a plate with a small milling spindle goes onto the four M8 threads of the turret foot; cutter axis 31 to 270 mm from the jaws; the head and a brake for the spindle are not designed", "evidence": "sketch"},
    "R17": {"ok": True, "value": "rails from one clamping; spindle and quill cast on a bar, can be recast", "evidence": "sketch"},
    "R18": {"ok": True, "value": "slides 250 mm on a dovetail rail, two hand levers, sprung thrust; parks clear of turret and scanner; that it comes back within 10 um after a move is not shown, it needs a trial (issue 122)", "evidence": "sketch"},
    "R20": {"ok": True, "value": "793 x 572 mm with the screen on the roof, on 800 x 600; foam under the feet keeps a 76 mm drop to 9 g; tips at 27 deg, tests not made; no room for foam at the ends", "evidence": "sketch"},
    "R21": {"ok": True, "value": "ships assembled and wired; at home: swing out the screen, fill sand and coolant", "evidence": "sketch"},
    "R22": {"ok": True, "value": "rubber on side walls, tub, hinge joint and bay doors, drip lip on the lid; leaks assumed", "evidence": "sketch"},
    "R23": {"ok": True, "value": "15.6 inch on a two-link arm at the right rear corner", "evidence": "sketch"},
}
