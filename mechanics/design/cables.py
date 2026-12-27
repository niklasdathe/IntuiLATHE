"""Every cable of the lathe with its route: python3 -m design.cables   writes cables.json, docs/cables-list.md

What each cable is stands in params/cables.yaml, which way it goes stands here in `guides`: a few points in the bench frame (h to the rear, u up, z along the
spindle). design/cable_router.py pulls all of them into place, clear of the solids and of each other and with the bend each cable asks for, and writes
cable_routes.json. Each run is then laid by SolidCraft as a route. Inside the chains the cables are counted (design/coolant.py), not drawn. Nothing is built or measured.
"""
from __future__ import annotations

import functools
import json
import math

import numpy as np

from intuilathe.params import ROOT, load

from . import concept as C, coolant as K, display as D, enclosure as E
from .scan_head import rounded

P = load("cables")
M, SP = C.M, E.SP
FLOOR_PIPE = {"z": 501.5, "od": 16.0, "wall": 1.0, "path": ((46.0, 57.0), (240.1, 191.9))}          # (h, u): for the pump, through the sand from behind the tank into the bay "power"; the moulded plug M8 of the pump's cable passes it
LID_PIPE = {"od": 16.0, "wall": 1.0, "bend": 24.0, "path": ((74.0, 149.6, 541.0), (288.0, 200.0, 541.0), (288.0, 200.0, 516.05))}          # (h, u, z): latch and sensor of the lid, from the slope beside the right wall through the last rib into the right end of the bay "power"; sealed at the slope
NOTCH = {"wide": 10.0, "u": 52.0}             # open slot with a rubber edge in the rear wall of the tank, over its weir: the lead of the pump lifts out with the pump
Z_PASS = (226.0, -113.0, 28.0)                # hole in the left wall for both cables of the Z motor, machine x and y, d: the plugs at the drives pass it
b = K.at


def bench(x, y, z):
    return (*K.on_face(x, y), z)


CHAIN_H = K.H0 + (K.CH["outer"][0] - K.CH["inner"][0]) / 2          # inner wall of both chains, h
IN_CHAIN = {"X motor": (13.6, -3.8), "X motor encoder": (13.6, 3.6), "scanner supply": (4.0, -3.4), "scanner data": (3.0, 4.6), "turret motor": (14.5, -4.0), "turret sensors": (14.0, 4.0)}      # (h, u) from inner wall and middle


def guides():
    """{name: [(frame, [(h, u, z), ...])]}: which way each cable goes. Frame "slide" moves along the spindle with the slide (z from its tool plane), "bed" stands still.

    Behind the back wall (h 335.3) and below the rear cover (h 360.4) lies one channel over the whole width: cables change from bay to bay there and are laid in from behind."""
    MX, MY = C.MOTOR_XY
    box, bed, slide = E.BOXES, {}, {}
    face = E.Z[0] - E.TW + C.FLANGE_IN                          # flange of the spindle motor
    cover = E.Z[0] - E.TW - 9.0                                 # behind the left cover
    # Bay "control": in through the air duct, above the 24 V supply, out through the corner of the carrier
    duct, over = (236.0, 146.0), [(262.0, 152.0, 22.0), (303.0, 150.0, 45.0)]
    leave = [(322.0, 152.0, 62.0), (346.0, 153.0, 86.0)]
    # Bay "axes": in at the left end of the channel, above the drives to the right and out into the channel again
    into_axes, high = [(347.0, 156.0, 108.0), (325.0, 172.0, 122.0), (303.0, 200.0, 129.0), (303.0, 256.0, 145.0)], [(303.0, 262.0, 200.0), (318.0, 263.0, 246.0), (346.0, 263.0, 270.0), (346.0, 263.0, 297.0)]
    # Low between the bays, below the drives
    low = [(347.0, 60.0, 100.0), (346.0, 38.0, 112.0), (320.0, 32.0, 136.0), (315.0, 30.0, 190.0), (320.0, 32.0, 246.0), (346.0, 36.0, 270.0), (346.0, 36.0, 297.0)]
    f = box["axis_drive_x"][1][1]
    x_side, z_side = box["axis_drive_x"][3][0] - 4.5, box["axis_drive_z"][3][1] + 4.5              # sides of the two drives where their cables come out of the hoods
    # Side by side before the edge of a drive, the lowest plug furthest out: (u, mm before the drive). All come from above
    U = {"mains": (52.0, 25.0), "motor": (86.0, 17.0), "encoder": (116.0, 9.0), "control": (172.0, 25.0)}
    at_x = lambda k: [(f + U[k][1], 205.0, x_side), (f + U[k][1], U[k][0], x_side)]
    at_z = lambda k: [(300.0, 250.0, z_side), (f + U[k][1], 205.0, z_side), (f + U[k][1], U[k][0], z_side)]
    r = box["spindle_drive"][3][1] + 14.0                       # beside the front of the spindle drive
    # Main board: cables leave its lower edge downwards, its right edge along the spindle, its upper edge upwards
    B = box["main_board"]
    plugs = B[1][0] + 9.0
    down, right, upper = (lambda z: (plugs, B[2][0] - 2.5, z)), (lambda u: (plugs, u, B[3][1] + 2.5)), (lambda z: (plugs, B[2][1] + 2.5, z))
    N = box["mains_board"]

    # Motors: Z motor behind the left cover into the motor box, spindle motor out of its plugs
    into_box = lambda x, y: [bench(x, y, cover), bench(x, y, E.Z[0] + 12), bench(x, y, -60.0), (*duct, -20.0), (*duct, 4.0)]
    zp, ze = bench(184.0, -119.5, -112.4), bench(184.0, -140.5, -142.3)
    around = lambda y, turn: [bench(188, y, turn), bench(Z_PASS[0], -113.0, turn), bench(Z_PASS[0], Z_PASS[1], E.Z[0] + 14), bench(Z_PASS[0], Z_PASS[1], cover)]
    bed["Z motor"] = [zp, *around(-110.0, -88.0), *into_box(MX + 132.0, MY - 8.0), *over, *leave, *into_axes, *at_z("motor")]
    bed["Z motor encoder"] = [ze, bench(185.0, -139.5, -130), bench(195.0, -131.5, -122), bench(212.0, -120.0, -122), bench(Z_PASS[0], Z_PASS[1], -140.0), bench(Z_PASS[0], Z_PASS[1], -168.0), bench(Z_PASS[0], Z_PASS[1], E.Z[0]), bench(Z_PASS[0], Z_PASS[1], cover), *into_box(MX + 136.0, MY + 4.0), *over, *leave, *into_axes, *at_z("encoder")]
    ex, ey = SP.G["encoder_at"]["xy"]
    bed["spindle encoder"] = [bench(ex + 20.3, ey, -127), bench(ex + 36, ey, -124), bench(ex + 46, ey - 14, -118), bench(ex + 44, ey - 30, -132), bench(ex + 44, ey - 30, -150), bench(ex + 44, ey - 30, cover), *into_box(MX + 140.0, MY + 12.0), *over, *leave, down(88.0)]
    bed["spindle motor"] = [bench(MX + 104.0, MY - 4, face + 88.0), bench(MX + 100.0, MY - 5, face + 104.0), (*duct, -20.0), (*duct, 4.0), *over, *leave, *into_axes, *high, (320.0, 262.0, 318.0), (292.0, 262.0, 345.0), (283.0, 262.0, 450.0), (283.0, 262.0, 480.0), (290.0, 246.0, r), (296.0, 190.0, r)]
    bed["spindle motor encoder"] = [bench(MX + 58.0, MY + 8, face + 146.0), (*duct, -20.0), (*duct, 4.0), *over, *leave, *low, (325.0, 38.0, 330.0), (320.0, 40.0, 440.0), (322.0, 44.0, 485.0), (300.0, 80.0, 505.0), (300.0, 104.0, 505.0)]
    # X motor, turret, scanner: over the slide into the chain, out of its fixed end and over the rear fold of the bed into the channel
    zm, end = C.X_MOTOR_DZ, K.CHAINS["left"]["slide"]
    for n, a in {"X motor": (C.X_FLANGE - 32.8, -17.4, zm), "X motor encoder": (C.X_FLANGE - 91.4, -17.4, zm - 14.0)}.items():
        h, u = CHAIN_H + IN_CHAIN[n][0], K.MID[1] + IN_CHAIN[n][1]
        slide[n] = [bench(*a), bench(a[0] + 12, a[1], a[2]), bench(262, -6, zm + 6), bench(292, -8, zm), bench(312, -28, zm - 6), bench(312, -32, end + 90), (h, u, end + 30), (h, u, end)]
        u -= K.MID[1] - K.MID[0]
        z = K.CHAINS["left"]["bed"]
        bed[n] = [(h, u, z), (h, u, z + 6), (314.0, 410.0, z + 24), (334.0, 412.0, z + 40), (353.0, 398.0, z + 48), (354.0, 370.0, z + 50), (354.0, 318.0, z + 52), (335.0, 285.0, z + 54), (306.0, 262.0, z + 30), (303.0, 262.0, 190.0), (303.0, 256.0, 145.0), *at_x("motor" if n == "X motor" else "encoder")]
    end = K.CHAINS["right"]["slide"]
    for i, n in enumerate(("turret motor", "turret sensors")):
        x, y, z = load("turret")["cables"]["end"][i]
        h, u = CHAIN_H + IN_CHAIN[n][0], K.MID[1] + IN_CHAIN[n][1]
        turn = [((145, -38, 136), (128, -34, 137), (118, -20, 139), (128, -6, 143), (150, -4, 152), (175, -3, 161), (215, -3, 163), (262, -3, 163), (280, -12, 150), (285, -20, 120), (290, -28, 90)),
                ((162, -36, 152), (153, -30, 153), (150, -20, 155), (158, -8, 158), (180, 5, 162), (215, 5, 163), (258, 4, 163), (274, -4, 150), (278, -12, 120), (282, -24, 90))][i]          # from the clamp back through the gap between the loops and the X motor
        slide[n] = [bench(x - 12.2, y, z), bench(x - 17, y, z), *(bench(*q) for q in turn), (250.0, 480.0 + 3 * i, 48.0), (h - 18, u, end - 38), (h, u, end - 22), (h, u, end)]
    # On the way to the main board: lanes one above the other over the bay "axes", each turning down to its plug before the lane below it ends
    z = K.CHAINS["right"]["bed"]
    for n, lane, goal in (("scanner supply", 366.0, 70.0), ("scanner data", 374.0, 54.0), ("turret motor", 382.0, 38.0), ("turret sensors", 390.0, 22.0)):
        h, u = CHAIN_H + IN_CHAIN[n][0], K.MID[0] + IN_CHAIN[n][1]
        bed[n] = [(h, u, z), (h, u, z - 6), (314.0, 410.0, z - 24), (334.0, 412.0, z - 40), (344.0, 400.0, z - 56), (343.0, lane, z - 90), (343.0, lane, 120.0), (346.0, lane - 4, goal + 14), (plugs, lane - 24, goal), upper(goal)]
    # From the main board to the drives and the mains board
    bed["control X"] = [right(200.0), (352.0, 206.0, 118.0), (354.0, 222.0, 142.0), (354.0, 222.0, 172.0), (351.0, 206.0, 189.0), (f + 25.0, 172.0, 190.0)]
    bed["control Z"] = [right(216.0), (352.0, 222.0, 125.0), (354.0, 230.0, 150.0), (354.0, 230.0, 215.0), (351.0, 212.0, z_side), (f + 25.0, 172.0, z_side)]
    bed["control spindle"] = [down(72.0), (354.0, 140.0, 76.0), (354.0, 100.0, 94.0), *low, (325.0, 38.0, 330.0), (322.0, 42.0, 440.0), (330.0, 48.0, 490.0), (326.0, 62.0, 505.0), (320.0, 82.0, 505.0)]
    bed["relays"] = [down(56.0), (354.0, 140.0, 62.0), (354.0, 100.0, 90.0), *low, (325.0, 36.0, 320.0), (312.0, 36.0, 350.0), (N[1][1] + 2.5, 36.0, 372.0)]
    # Mains
    bed["mains to the axis drives"] = [(N[1][1] + 2.5, 50.0, 404.0), (320.0, 52.0, 396.0), (340.0, 80.0, 360.0), (342.0, 200.0, 345.0), (346.0, 250.0, 320.0), *high[::-1], (303.0, 256.0, 145.0), *at_x("mains")]
    bed["mains to the 24 V supply"] = [(N[1][1] + 2.5, 50.0, 390.0), (320.0, 52.0, 380.0), (340.0, 80.0, 350.0), (342.0, 200.0, 335.0), (346.0, 250.0, 315.0), *high[::-1], *into_axes[::-1], *leave[::-1], (296.0, 140.0, 66.0), (288.0, 122.0, 66.0)]
    bed["supply 24 V"] = [(288.0, 100.0, 66.0), (296.0, 126.0, 66.0), (325.0, 146.0, 74.0), (345.0, 154.0, 84.0), down(102.0)]
    # Straight out of the rear cover to the right, around the corner of the machine to the screen; pump and lid out at the front
    for n, lane, goal in zip(("screen picture", "screen touch", "screen controls"), D.EXIT["u"], (None, 272.0, 286.0)):
        bed[n] = [(D.EXIT["h"], lane, D.EXIT["z"]), (D.EXIT["h"], lane, D.EXIT["z"] - 8.0), (346.0, lane, 480.0), *([(346.0, lane + 6.0, 130.0), (plugs, 340.0, 94.0), upper(88.0)] if goal is None else [(346.0, lane, 215.0), (346.0, goal + 20.0, 150.0), (plugs, goal, 122.0), right(goal)])]
    p0, p1 = ((*p, FLOOR_PIPE["z"]) for p in FLOOR_PIPE["path"])
    over_there = lambda u: [(316.0, 290.0, 490.0), (343.0, 300.0, 468.0), (347.0, u, 440.0), (347.0, u, 140.0)]
    bed["pump"] = [(-98.0, 51.0, 458.0), (-98.0, 56.0, 450.0), (-40.0, 56.0, 480.0), (14.0, 57.0, 501.5), p0, p1, (p1[0] + 9, p1[1] + 6, p1[2]), (272.0, 246.0, 500.0), (292.0, 285.0, 500.0), *over_there(318.0), right(309.0)]
    # Lid: one cable along the right wall, clear of bellows and slide, into its pipe
    bed["lid latch"] = [(-90.0, 126.5, 553.0), (-80.0, 126.5, 553.0), (0.0, 140.0, 550.0), (50.0, 144.0, 541.0), *LID_PIPE["path"], (288.0, 204.0, 506.0), (290.0, 236.0, 500.0), (296.0, 284.0, 500.0), *over_there(310.0), right(298.0)]
    bed["lid sensor"] = [(-160.0, 222.0, 549.0), (-140.0, 222.0, 545.0), (-70.0, 212.0, 550.0), (0.0, 170.0, 550.0), (28.0, 156.0, 546.0)]          # its own cable, to the coupling of the lid cable
    return {n: [*([("slide", slide[n])] if n in slide else []), ("bed", bed[n])] for n in P["cables"]}


def lid_pipe():
    return rounded([(np.array(b(*q), float), r) for q, r in zip(LID_PIPE["path"], (0.0, LID_PIPE["bend"], 0.0))], 5)


def pipes():
    """The two pipes through the bed that only cables use: pump and lid."""
    return (K.pieces("cable_lid_pipe", lid_pipe(), LID_PIPE["od"], "#7d868e", "coolant")
            + K.pieces("cable_floor_pipe", np.array([b(*p, FLOOR_PIPE["z"]) for p in FLOOR_PIPE["path"]], float), FLOOR_PIPE["od"], "#7d868e", "coolant"))


EDGE = 1.0                                    # thickness of the rubber strip that is pushed onto the edges of the holes in the walls; open, so it goes on when the cables are through


def edge_strips():
    """Rubber on the edges of the two holes through which cables pass a bare sheet: spindle encoder and Z motor in the left wall."""
    out = []

    def strip(name, ring, z):
        from shapely.geometry import Polygon
        P = M.Part(name, kind="bought", color=E.BLACK)
        P.prism([0, 0, z[0]], [1, 0, 0], [0, 1, 0], [tuple(map(float, q)) for q in Polygon(ring).buffer(-0.05).exterior.coords[:-1]], z[1] - z[0])
        P.prism([0, 0, z[0] - 1], [1, 0, 0], [0, 1, 0], [tuple(map(float, q)) for q in Polygon(ring).buffer(-EDGE).exterior.coords[:-1]], z[1] - z[0] + 2, op="cut")
        out.append((name, P, None, "enclosure"))
    from shapely.geometry import Point
    left = (E.Z[0] - E.TW - 0.5, E.Z[0] + 0.5)
    strip("edge_strip_z_motor", list(Point(Z_PASS[:2]).buffer(Z_PASS[2] / 2, 24).exterior.coords), left)
    strip("edge_strip_encoder", list(Point(44, SP.G["encoder_at"]["xy"][1] - 30).buffer(4.5, 16).exterior.coords), left)
    return out


def cut(parts):
    """Openings for the cables in bed, bay, wall, and tank."""
    (h0, u0), (h1, u1) = FLOOR_PIPE["path"]
    slope = (np.array(b(h1, u1, 0)) - np.array(b(h0, u0, 0))) / math.dist((h0, u0), (h1, u1))
    f = FLOOR_PIPE
    for n, p, *_ in parts:
        if n == "bed_sheet":
            p.cyl(list(np.array(b(h0, u0, f["z"])) - 6 * slope), list(slope), f["od"] + 0.2, 20, op="cut")
            g0, g1 = np.array(b(*LID_PIPE["path"][0])), np.array(b(*LID_PIPE["path"][1]))
            p.cyl(list(g0), list((g1 - g0) / np.linalg.norm(g1 - g0)), LID_PIPE["od"] + 0.2, 45, op="cut")
        elif n == "rib51_530":
            path = lid_pipe()                                     # the bend of the pipe goes through it
            for q0, q1 in zip(path, path[1:]):
                if min(q0[2], q1[2]) < 536 and max(q0[2], q1[2]) > 524:
                    v = (q1 - q0) / np.linalg.norm(q1 - q0)
                    p.cyl(list(q0 - 1.5 * v), list(v), LID_PIPE["od"] + 2.0, float(np.linalg.norm(q1 - q0)) + 3, op="cut")
        elif n == "bay_power":
            p.cyl(b(*LID_PIPE["path"][2][:2], C.BAY["power"][1][1] - 5), [0, 0, 1], LID_PIPE["od"] - 2 * LID_PIPE["wall"], 10, op="cut")
            p.cyl(list(np.array(b(h1, u1, f["z"])) - 4 * slope), list(slope), f["od"] - 2 * f["wall"], 20, op="cut")
        elif n == "wall_left":
            p.cyl([*Z_PASS[:2], E.Z[0] - E.TW - 1], [0, 0, 1], Z_PASS[2], E.TW + 2, op="cut")
        elif n == "tank":
            E.poly(p, E.quad((E.TUB["h"][1] - E.T - 2, E.TUB["h"][1] + 2), (NOTCH["u"], E.TUB["u"][1] + 2)), (f["z"] - NOTCH["wide"] / 2, f["z"] + NOTCH["wide"] / 2), "cut")


ROUTES = ROOT / "design" / "cable_routes.json"


@functools.cache
def _laid():
    return json.loads(ROUTES.read_text()) if ROUTES.exists() else {}


def laid(z0):
    """{name: [run]}, a run is [(point in the machine frame, bend radius)], slide at z0."""
    return {n: [[(np.array(b(h, u, z + (z0 if frame == "slide" else 0.0)), float), r) for h, u, z, r in run] for frame, run in runs] for n, runs in _laid().items()}


def bend(name):
    """Smallest bend in mm that the cable takes where it lies still."""
    k = P["kinds"][P["cables"][name]["kind"]]
    return k.get("bend", k.get("times_d", P["fixed_bend"]["times_d"]) * k["d"])


def fitted(path, want):
    """[(point, radius)]: the wanted bend, or what fits when each corner may use half of its shorter leg, all of it at an end."""
    def straight(p, q, r):
        return (p - q) @ (r - q) / np.linalg.norm(p - q) / np.linalg.norm(r - q) < -0.99999
    path = list(path)
    while (k := next((i for i in range(1, len(path) - 1) if straight(*path[i - 1:i + 2])), 0)):
        path.pop(k)
    out = [(path[0], 0.0)]
    n = len(path)
    for i in range(1, n - 1):
        a, c = path[i - 1] - path[i], path[i + 1] - path[i]
        la, lc = np.linalg.norm(a), np.linalg.norm(c)
        cosine = float(np.clip(a @ c / la / lc, -1, 1))
        half = math.acos(cosine) / 2
        room = min(la * (1.0 if i == 1 else 0.5), lc * (1.0 if i == n - 2 else 0.5)) - 0.05
        out.append((path[i], round(min(want, room * math.tan(half)), 3)))
    return out + [(path[-1], 0.0)]


def split(run, most=60):
    """SolidCraft takes 64 corners a route: a longer run becomes several, cut in the middle of a straight."""
    out = []
    while len(run) > most:
        mid = ((run[most - 2][0] + run[most - 1][0]) / 2, 0.0)
        out.append([*run[:most - 1], mid])
        run = [mid, *run[most - 1:]]
    return [*out, run]


def bodies(z0):
    """SolidCraft routes, one or more a run."""
    out = []
    for n, runs in laid(z0).items():
        c = P["cables"][n]
        color = P["colours"]["power" if c["group"] == "power" else "signal"]
        for i, run in enumerate(q for r in runs for q in split(r)):
            q = M.Part(f"cable_{n.replace(' ', '_').lower()}.{i}", kind="bought", color=color)
            q.raw("route.create", {"name": "@BODY@_route", "od": P["kinds"][c["kind"]]["d"] - 0.1,
                                   "anchors": [{"occurrence": 0, "point": [round(float(v), 4) for v in p], **({"round": True, "radius": r} if r else {})} for p, r in run]})
            q.raw("route.body", {"route": "@BODY@_route", "body_name": "@BODY@"})
            out.append((q.name, q, None, "cable"))
    return out


# Straps of hook and loop tape that hold the bundles and open by hand: name: (across which axis of the bench frame, at which mm, box of the bench frame that holds the bundle)
STRAPS = {"floor 1": (2, 160.0, ((290, 15), (345, 46))), "floor 2": (2, 235.0, ((290, 15), (345, 46))), "floor 3": (2, 335.0, ((300, 15), (345, 60))), "floor 4": (2, 430.0, ((300, 15), (345, 60))),
          "drives top": (2, 200.0, ((280, 236), (334, 282))), "between bays": (2, 283.0, ((334, 245), (360, 282))),
          "chain cables 1": (2, 203.5, ((334, 360), (361, 395))), "chain cables 2": (2, 110.0, ((334, 355), (361, 395))),
          "long lane 1": (2, 300.0, ((334, 303), (361, 350))), "long lane 2": (2, 400.0, ((334, 303), (361, 350))), "screen": (2, 500.0, ((334, 322), (361, 350)))}
STRAP = {"wide": 10.0, "thick": 1.4, "eur": 0.2, "tag": "class of 10 mm hook and loop cable tape, thickness and price assumed"}


PAD = 0.1                                     # gap for the pad under a battery box, pressed flat
BOX_Z = (264.0, 260.0)                        # (h, u) of the corner of the battery box of Z on the left wall, beside its cable


def strapped(name):
    """(cables in a strap, outline of the bundle in the two other axes)"""
    from shapely.geometry import MultiPoint, Point
    from shapely.ops import unary_union
    axis, at_, (lo, hi) = STRAPS[name]
    other, names, discs = [k for k in range(3) if k != axis], [], []
    for n, runs in _laid().items():
        for frame, run in runs:
            if frame != "bed":
                continue
            line = np.array(rounded([(np.array(q[:3]), q[3]) for q in run]))
            fine = np.concatenate([a + np.linspace(0, 1, max(2, int(np.linalg.norm(c - a)) + 1))[:, None] * (c - a) for a, c in zip(line, line[1:])])
            near = fine[np.abs(fine[:, axis] - at_) <= STRAP["wide"] / 2 + 0.5][:, other]
            near = near[((near >= lo) & (near <= hi)).all(1)]
            if len(near):
                names.append(n)
                discs.append(MultiPoint(near).buffer(P["kinds"][P["cables"][n]["kind"]]["d"] / 2 + 0.15))
    return names, unary_union(discs).convex_hull


def battery_boxes(z0):
    """Battery boxes of the axis encoders, each at the motor's end of its cable, on a pad of hook and loop tape: the one of X under the shelf that carries the end of
    the left chain, the one of Z on the left wall behind the left cover. So neither the chain nor the pipes need wires for the battery."""
    l, w, t = P["battery_boxes"]["size"]
    (za, zb), low = K.END_Z["left"], K.MID[1] - K.CH["outer"][1] / 2 - 0.1
    start, top, wall = z0 + za + 8.0, low - 2.0 - PAD, E.Z[0] - E.TW - PAD
    return [E.body("battery_box_x", "#e0b93a", [(E.quad((288.0, 288.0 + t), (top - w, top)), (start, start + l))], group="cover"),
            E.body("battery_box_z", "#e0b93a", [(E.quad((BOX_Z[0], BOX_Z[0] + w), (BOX_Z[1], BOX_Z[1] + l)), (wall - t, wall))], group="cover")]


def straps():
    out = []
    for n, (axis, at_, _) in STRAPS.items():
        _, hull = strapped(n)
        p = M.Part(f"strap_{n.replace(' ', '_').lower()}", kind="bought", color="#1c1f22")
        a = at_ - STRAP["wide"] / 2
        corners = lambda grow: [q for q in hull.buffer(grow, quad_segs=2).simplify(0.05).exterior.coords[:-1]]
        for grow, extra, op in ((STRAP["thick"], 0.0, None), (0.0, 1.0, "cut")):
            if axis == 2:
                o, e1, e2 = b(0, 0, a - extra), np.array(b(1, 0, 0)) - np.array(b(0, 0, 0)), np.array(b(0, 1, 0)) - np.array(b(0, 0, 0))
                ring = corners(grow)
            else:                                                  # across u: outline in (h, z)
                o, e1, e2 = b(0, a - extra, 0), np.array([0.0, 0.0, 1.0]), np.array(b(1, 0, 0)) - np.array(b(0, 0, 0))
                ring = [(z, h) for h, z in corners(grow)]
            p.prism(list(map(float, o)), list(map(float, e1)), list(map(float, e2)), [(float(x), float(y)) for x, y in ring], STRAP["wide"] + 2 * extra, **({"op": op} if op else {}))
        out.append((p.name, p, None, "cable"))
    return out


def lengths(z0=114.5):
    """{name: m along its route, the part in the chain included}"""
    out = {}
    for n, runs in laid(z0).items():
        s = sum(K.length(rounded(r)) for r in runs)
        side, head = P["cables"][n].get("chain"), {"scanner supply": "scan_cable_chain", "scanner data": "scan_cable_usb"}.get(n)
        s += K.length(rounded(load("scanner_head")["cables"][head]["path"])) if head else 0.0
        out[n] = (s + (K.chain_len(side) if side else 0.0)) * 1e-3
    return out


SPARE = 0.3                                   # m that each cable is cut longer than its route: ends in the boxes and to the terminals (assumed)


def cost():
    """{what: EUR at 100 pieces without VAT}: every cable that does not come with a kit or the scanner, the short wires, and the parts at the ends."""
    long = lengths()
    out = {"cables": sum(P["kinds"][c["kind"]].get("eur_m", 0.0) * (long[n] + SPARE) for n, c in P["cables"].items())}
    out["straps"] = STRAP["eur"] * len(STRAPS)
    out["short wires"] = sum(w["eur"] for w in P["short"])
    return out | {n: v["eur"] for n, v in P["parts_eur"].items()}


def low_voltage():
    """(W at the most that runs together from the 24 V supply, W it gives). What stands while the others run is left out."""
    w = P["low_voltage"]
    always = sum(v["w"] for v in w.values() if "runs" not in v)
    turret = always - w["pump"]["w"] + w["turret motor"]["w"]
    latch = always + w["lid latch"]["w"]
    return max(always, turret, latch), P["boxes"]["power_supply"]["watt"]


def table():
    """One row a cable: what the list shows."""
    long, runs = lengths(), laid(114.5)
    out = []
    for n, c in P["cables"].items():
        k = P["kinds"][c["kind"]]
        got = min(r for run in runs[n] for _, r in run[1:-1])
        out.append({"cable": n, "from": ", ".join(c["from"]), "to": ", ".join(c["to"]), "wires": k["cores"], "d": k["d"], "chain": c.get("chain", ""), "m": round(long[n], 2),
                    "cut_m": round(max(c.get("kit", 0.0), long[n] + SPARE), 1), "bend_needed": round(bend(n), 1), "bend_given": round(got, 1)})
    return out


def main():
    rows, (need, give) = table(), low_voltage()
    (ROOT / "design" / "cables.json").write_text(json.dumps({"cables": rows, "eur": {k: round(v, 2) for k, v in cost().items()}, "24_V_W": {"needed": round(need, 1), "supply": give}}, indent=1) + "\n")
    head = "| Cable | From | To | Wires | d mm | Along its way m | Cut to m | Bend needed / given mm |\n|---|---|---|---|---|---|---|---|\n"
    body = "".join(f"| {r['cable']}{' (chain)' if r['chain'] else ''} | {r['from']} | {r['to']} | {r['wires']} | {r['d']} | {r['m']:.2f} | {r['cut_m']:.1f} | {r['bend_needed']:.0f} / {r['bend_given']:.0f} |\n" for r in rows)
    straps_of = {n: [k for k in STRAPS if n in strapped(k)[0]] for n in P["cables"]}
    care = "".join(f"| {n} | {q['open']} | {q['end']} | {', '.join(straps_of[n]) or 'none'} |\n" for n, q in P["service"].items())
    short = "".join(f"- {w['what']}: {w['m']} m\n" for w in P["short"])
    (ROOT / "docs" / "cables-list.md").write_text(f"# List of cables\n\nWritten by `python3 -m design.cables` from [`params/cables.yaml`](../params/cables.yaml) and the routes in the model; explained in [cables.md](cables.md).\n"
                                                  f"Lengths are calculated and include the part in the chain. Cables of the motor kits are 3 m long and stay so, rolled up in the bay.\n\n{head}{body}\n## Replacing a cable\n\nSteps: [cables.md](cables.md).\n\n| Cable | Open | How it goes in | Straps |\n|---|---|---|---|\n{care}"
                                                  f"\nShort wires inside one bay, not drawn:\n\n{short}")
    for r in rows:
        print(f"{r['cable']:26s} {r['m']:5.2f} m  bend {r['bend_given']:5.1f} of {r['bend_needed']:4.1f}")
    print({k: round(v, 1) for k, v in cost().items()}, f"{need:.0f} of {give:.0f} W at 24 V")


if __name__ == "__main__":
    main()
