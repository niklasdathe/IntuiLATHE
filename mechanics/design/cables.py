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
SCREEN_PIPE = {"z": 502.0, "od": 22.0, "wall": 1.0, "h": 318.0}          # from the back of the bed face into the bay "power"
FLOOR_PIPE = {"z": 501.5, "od": 12.0, "wall": 1.0, "path": ((46.0, 57.0), (240.4, 192.1))}          # (h, u): for the pump, through the sand from behind the tank into the bay "power"
LID_PIPE = {"od": 16.0, "wall": 1.0, "bend": 24.0, "path": ((74.0, 149.6, 541.0), (288.0, 200.0, 541.0), (288.0, 200.0, 516.05))}          # (h, u, z): latch and sensor of the lid, from the slope beside the right wall through the last rib into the right end of the bay "power"; sealed at the slope
NOTCH = {"wide": 10.0, "u": 52.0}             # open slot with a rubber edge in the rear wall of the tank, over its weir: the lead of the pump lifts out with the pump
Z_PASS = (226.0, -113.0, 28.0)                # hole in the left wall for both cables of the Z motor, machine x and y, d: the plugs at the drives pass it
b = K.at


def bench(x, y, z):
    return (*K.on_face(x, y), z)


def link(left, what):
    """The two ends of a pipe between two bays, a little inside each bay: from left to right."""
    (right, (h, u, _)) = next((r, q) for (a, r, w), q in C.LINKS.items() if a == left and w == what)
    return [(h, u, C.BAY[left][1][1] - 6), (h, u, C.BAY[right][1][0] + 6)]


def chain_pipe(side):
    """Middle line of the pipe from below a chain into the bay "axes"."""
    f, z = (K.HOLE_X - M.Y_FACE) / E.R2, K.CABLE_PIPE["z"][0 if side == "left" else 1]
    g, k = f + (2 * M.Y_FACE - E.Q.BENCH) / E.R2, K.CABLE_PIPE["h"] - f
    return [(f - 12, g + 12, z), (f + k, g - k, z), (f + k, C.BAY["axes"][0][1], z)]


def screen_pipe():
    f, z = (K.HOLE_X - M.Y_FACE) / E.R2, SCREEN_PIPE["z"]
    g, k = f + (2 * M.Y_FACE - E.Q.BENCH) / E.R2, SCREEN_PIPE["h"] - f
    return [(f - 10, g + 10, z), (f + k, g - k, z), (f + k, C.BAY["power"][0][1] + 0.05, z)]


CHAIN_H = K.H0 + (K.CH["outer"][0] - K.CH["inner"][0]) / 2          # inner wall of both chains, h
IN_CHAIN = {"X motor": (13.6, -3.8), "X motor encoder": (13.6, 3.6), "scanner supply": (4.0, -3.4), "scanner data": (3.0, 4.6), "turret motor": (14.5, -4.0), "turret sensors": (14.0, 4.0)}      # (h, u) from inner wall and middle


def guides():
    """{name: [(frame, [(h, u, z), ...])]}: which way each cable goes. Frame "slide" moves along the spindle with the slide (z from its tool plane), "bed" stands still."""
    MX, MY = C.MOTOR_XY
    box, bed, slide = E.BOXES, {}, {}
    face = E.Z[0] - E.TW + C.FLANGE_IN                          # flange of the spindle motor
    cover = E.Z[0] - E.TW - 9.0                                 # behind the left cover
    # Bay "control": in through the air duct, beside controller and interface board to the right end
    duct, over = (236.0, 146.0), [(262.0, 152.0, 22.0), (303.0, 148.0, 40.0)]
    signals, power = link("control", "signals"), link("control", "power")
    low, high = link("axes", "signals"), link("axes", "power")
    floor = link("control", "floor")                            # in one line with `low`: what goes on to the bay "power", or up to the front of a drive, runs straight below the drives
    to_signals, to_power = [*over, (303.0, 125.0, 50.0), *signals], [*over, *power]
    # Bay "axes": the shaft at its left end, below the drives to the right, or above them
    below, above = [(305.0, 60.0, 128.0), (305.0, 30.0, 140.0), (305.0, 30.0, 250.0), *low], [(303.0, 170.0, 128.0), (303.0, 262.0, 140.0), (290.0, 266.0, 240.0), *high]
    f = box["axis_drive_x"][1][1]
    x_side, z_side = box["axis_drive_x"][3][0] - 4.5, box["axis_drive_z"][3][1] + 4.5              # sides of the two drives where their cables come out of the hoods
    # Side by side before the edge of a drive, the lowest plug furthest out: (u, mm before the drive). Three cables come from above, the control cable from below.
    U = {"mains": (52.0, 25.0), "motor": (86.0, 17.0), "encoder": (116.0, 9.0), "control": (172.0, 25.0)}
    at_x = lambda k: [(f + U[k][1], 205.0, x_side), (f + U[k][1], U[k][0], x_side)]
    at_z = lambda k: [(300.0, 250.0, z_side), (f + U[k][1], 205.0, z_side), (f + U[k][1], U[k][0], z_side)]
    up_to = lambda z: [(325.0, 40.0, z - 75.0), (f + U["control"][1], 40.0, z - 42.0), (f + U["control"][1], 40.0, z), (f + U["control"][1], 80.0, z), (f + U["control"][1], U["control"][0], z)]
    front = [(327.0, 36.0, 392.0), (327.0, 36.0, 440.0)]        # before the contactors
    r = box["spindle_drive"][3][1] + 14.0                       # beside the front of the spindle drive

    # Plugs of the interface board along its right edge, in two rows; and the way from the pipe around it down to the controller
    I = box["interface_board"]
    plug = lambda row, u: [(I[1][0] + (16.5 if row else 5.5), u, I[3][1] + 3.5)]
    mouth = lambda h, u: [(h, u, 78.0)]                         # here the sheath ends, right before the pipe along the floor; the bare wires go on along the edge of the board to its plugs
    down_to = lambda h, z: [(300.0, 143.0, 70.0), (278.0, 145.0, 48.0), (h, 142.0, z), (h, box["controller"][2][1] + 4.0, z)]
    # Driver of the turret: its terminals look at the door
    T = box["turret_drive"]
    driver = lambda u: [(T[1][1] + 22.0, u, 253.5), (T[1][1] + 5.0, u, 253.5)]

    # Motors: Z motor behind the left cover into the motor box, spindle motor out of its plugs
    into_box = lambda x, y: [bench(x, y, cover), bench(x, y, E.Z[0] + 12), bench(x, y, -60.0), (*duct, -20.0), (*duct, 4.0)]
    zp, ze = bench(184.0, -119.5, -112.4), bench(184.0, -140.5, -142.3)
    around = lambda y, turn: [bench(188, y, turn), bench(Z_PASS[0], -113.0, turn), bench(Z_PASS[0], Z_PASS[1], E.Z[0] + 14), bench(Z_PASS[0], Z_PASS[1], cover)]
    bed["Z motor"] = [zp, *around(-110.0, -88.0), *into_box(MX + 132.0, MY - 8.0), *to_power, (303.0, 170.0, 128.0), (303.0, 256.0, 150.0), *at_z("motor")]
    bed["Z motor encoder"] = [ze, bench(185.0, -139.5, -130), bench(195.0, -131.5, -122), bench(212.0, -120.0, -122), bench(Z_PASS[0], Z_PASS[1], -140.0), bench(Z_PASS[0], Z_PASS[1], -168.0), bench(Z_PASS[0], Z_PASS[1], E.Z[0]), bench(Z_PASS[0], Z_PASS[1], cover), *into_box(MX + 136.0, MY + 4.0), *to_signals, (303.0, 170.0, 128.0), (303.0, 256.0, 160.0), *at_z("encoder")]
    ex, ey = SP.G["encoder_at"]["xy"]
    bed["spindle encoder"] = [bench(ex + 20.3, ey, -127), bench(ex + 36, ey, -124), bench(ex + 46, ey - 14, -118), bench(ex + 44, ey - 30, -132), bench(ex + 44, ey - 30, -150), bench(ex + 44, ey - 30, cover), *into_box(MX + 140.0, MY + 12.0), *over, (329.0, 110.0, 40.0), (332.0, 84.0, 34.0), (332.0, 71.0, 34.0)]
    bed["spindle motor"] = [bench(MX + 104.0, MY - 4, face + 88.0), bench(MX + 100.0, MY - 5, face + 104.0), (*duct, -20.0), (*duct, 4.0), *to_power, *above, (296.0, 262.0, 470.0), (296.0, 250.0, r), (296.0, 190.0, r)]
    bed["spindle motor encoder"] = [bench(MX + 58.0, MY + 8, face + 146.0), (*duct, -20.0), (*duct, 4.0), *to_signals, *below, *front, (328.0, 40.0, 500.0), (300.0, 90.0, 505.0), (300.0, 104.0, 505.0)]
    # X motor, turret, scanner: over the slide into the chain, out of its fixed end into the bay "axes"
    zm, rear, end = C.X_MOTOR_DZ, E.BOXES["axis_drive_x"], K.CHAINS["left"]["slide"]
    for n, a in {"X motor": (C.X_FLANGE - 32.8, -17.4, zm), "X motor encoder": (C.X_FLANGE - 91.4, -17.4, zm - 14.0)}.items():
        h, u = CHAIN_H + IN_CHAIN[n][0], K.MID[1] + IN_CHAIN[n][1]
        slide[n] = [bench(*a), bench(a[0] + 12, a[1], a[2]), bench(262, -6, zm + 6), bench(292, -8, zm), bench(312, -28, zm - 6), bench(312, -32, end + 90), (h, u, end + 30), (h, u, end)]
        way = chain_pipe("left")
        u -= K.MID[1] - K.MID[0]
        bed[n] = [(h, u, K.CHAINS["left"]["bed"]), (h, u, K.CHAINS["left"]["bed"] + 6), *way, (316.0, 280.0, 226.0), (303.0, 262.0, 200.0), (303.0, 256.0, 140.0), *at_x("motor" if n == "X motor" else "encoder")]
    end = K.CHAINS["right"]["slide"]
    for i, n in enumerate(("turret motor", "turret sensors")):
        x, y, z = load("turret")["cables"]["end"][i]
        h, u = CHAIN_H + IN_CHAIN[n][0], K.MID[1] + IN_CHAIN[n][1]
        turn = [((145, -38, 136), (128, -34, 137), (118, -20, 139), (128, -6, 143), (150, -4, 152), (175, -3, 161), (215, -3, 163), (262, -3, 163), (280, -12, 150), (285, -20, 120), (290, -28, 90)),
                ((162, -36, 152), (153, -30, 153), (150, -20, 155), (158, -8, 158), (180, 5, 162), (215, 5, 163), (258, 4, 163), (274, -4, 150), (278, -12, 120), (282, -24, 90))][i]          # from the clamp back through the gap between the loops and the X motor
        slide[n] = [bench(x - 12.2, y, z), bench(x - 17, y, z), *(bench(*q) for q in turn), (250.0, 480.0 + 3 * i, 48.0), (h - 18, u, end - 38), (h, u, end - 22), (h, u, end)]
    fall = [(312.0, 270.0, 256.0), (312.0, 100.0, 256.0), (312.0, 40.0, 256.0), (308.0, 40.0, 205.0), floor[1]]          # beside the drives to the floor and below them to the bay "control"
    behind = lambda h, z: [(291.0, 50.0, 62.0), (291.0, 100.0, 60.0), (288.0, 140.0, 48.0), (h + 30.0, 141.0, z), (h, 141.0, z)]          # behind the interface board up to the controller
    for n, goal in {"scanner supply": [*fall, *mouth(315.0, 47.0)[::-1]], "scanner data": [*fall, floor[0], *behind(250.0, 40.0)],
                    "turret sensors": [*fall, *mouth(296.5, 47.0)[::-1]], "turret motor": [(296.0, 230.0, 253.0), *driver(140.0)]}.items():
        h, u = CHAIN_H + IN_CHAIN[n][0], K.MID[0] + IN_CHAIN[n][1]
        bed[n] = [(h, u, K.CHAINS["right"]["bed"]), (h, u, K.CHAINS["right"]["bed"] - 6), *chain_pipe("right"), *goal]
    # From the interface board
    bed["control X"] = [*mouth(305.5, 50.0), *floor[1:], *up_to(190.0)]
    bed["control Z"] = [*mouth(305.5, 42.0), *floor[1:], *up_to(z_side)]
    bed["control spindle"] = [*mouth(305.5, 34.0), *floor[1:], *low, *front, (328.0, 40.0, 500.0), (320.0, 70.0, 505.0), (320.0, 82.0, 505.0)]
    bed["turret driver signals"] = [*mouth(297.5, 31.0), *floor[1:], (298.0, 34.0, 225.0), *driver(60.0)]
    bed["turret driver supply"] = [(286.0, 90.0, 70.0), (289.0, 122.0, 74.0), *power, (303.0, 170.0, 128.0), (303.0, 256.0, 140.0), (303.0, 262.0, 200.0), (303.0, 200.0, 246.0), *driver(100.0)]
    # Mains
    bed["mains to the axis drives"] = [(331.0, 58.0, 428.0), (336.0, 80.0, 428.0), (336.0, 235.0, 428.0), (300.0, 262.0, 385.0), *high[::-1], (303.0, 262.0, 200.0), (303.0, 256.0, 140.0), *at_x("mains")]
    bed["mains to the 24 V supply"] = [(312.0, 244.0, 345.0), (300.0, 256.0, 330.0), *high[::-1], (303.0, 262.0, 200.0), (303.0, 256.0, 140.0), (303.0, 170.0, 128.0), *power[::-1], (292.0, 138.0, 66.0), (286.0, 120.0, 66.0)]
    # Contactors, small supply
    bed["contactor coils"] = [*mouth(313.5, 38.0), *floor[1:], *low, (323.0, 40.0, 392.0), (323.0, 40.0, 440.0)]
    bed["supply 5 V"] = [(269.0, 196.0, 252.0), (284.0, 205.0, 252.0), (300.0, 230.0, 236.0), (303.0, 244.0, 200.0), (303.0, 244.0, 140.0), (303.0, 170.0, 128.0), *signals[::-1], *down_to(225.0, 24.0)]
    # Past slide and chain through a slot in the right wall onto the bracket of the screen; out at the front to pump and lid
    for i, (n, goal) in enumerate({"screen supply": [(300.0, 262.0, 440.0), *high[::-1], (303.0, 262.0, 200.0), (303.0, 256.0, 140.0), (303.0, 170.0, 128.0), *power[::-1], (292.0, 138.0, 66.0), (286.0, 100.0, 66.0)],
                                   "screen network": [(336.0, 240.0, 500.0), (327.0, 90.0, 499.0), (327.0, 36.0, 499.0), *front[::-1], *low[::-1], *floor[::-1], *behind(238.0, 32.0)],
                                   "screen controls": [(336.0, 240.0, 500.0), (327.0, 90.0, 499.0), (327.0, 36.0, 499.0), *front[::-1], *low[::-1], *floor[:0:-1], *mouth(312.0, 30.0)[::-1]]}.items()):
        bed[n] = [(D.BRACKET["slot"][0], D.BRACKET["slot"][1] + D.ROW[i], D.SIDE - 0.5), (284.0, D.BRACKET["slot"][1] + D.ROW[i], 545.0), (284.0, 398.0 + 5 * i, 528.0), *screen_pipe(), (322.0, 280.0, 503.0), *goal]
    p0, p1 = ((*p, FLOOR_PIPE["z"]) for p in FLOOR_PIPE["path"])
    bed["pump"] = [(-98.0, 51.0, 458.0), (-98.0, 56.0, 450.0), (-40.0, 56.0, 480.0), (14.0, 57.0, 501.5), p0, p1, (p1[0] + 9, p1[1] + 6, p1[2]), (285.0, 246.0, 500.0), (300.0, 262.0, 440.0), *high[::-1], (303.0, 262.0, 200.0), (303.0, 256.0, 140.0), (303.0, 170.0, 128.0),
                   *power[::-1], *plug(1, 130.0)[::-1]]
    # Lid: one cable along the right wall, clear of bellows and slide, into its pipe
    down = [*LID_PIPE["path"], (288.0, 200.0, 508.0), (300.0, 197.0, 494.0), (329.0, 170.0, 499.0), (327.0, 90.0, 499.0), (327.0, 36.0, 499.0), *front[::-1], *low[::-1]]
    bed["lid latch"] = [(-90.0, 126.5, 553.0), (-80.0, 126.5, 553.0), (0.0, 140.0, 550.0), (50.0, 144.0, 541.0), *down, *floor[:0:-1], *mouth(304.5, 27.0)[::-1]]
    bed["lid sensor"] = [(-160.0, 222.0, 549.0), (-140.0, 222.0, 545.0), (-70.0, 212.0, 550.0), (0.0, 170.0, 550.0), (28.0, 156.0, 546.0)]          # its own cable, to the coupling of the lid cable
    return {n: [*([("slide", slide[n])] if n in slide else []), ("bed", bed[n])] for n in P["cables"]}


def lid_pipe():
    return rounded([(np.array(b(*q), float), r) for q, r in zip(LID_PIPE["path"], (0.0, LID_PIPE["bend"], 0.0))], 5)


def pipes():
    """The pipes through the bed that only cables use."""
    out, s, f = [], SCREEN_PIPE, FLOOR_PIPE
    path = [(at_, r) for at_, r in zip(screen_pipe(), (0.0, 30.0, 0.0))]
    out += K.pieces("cable_screen_pipe", rounded([[b(*p), r] for p, r in path], 5), s["od"], "#7d868e", "coolant")
    out += K.pieces("cable_lid_pipe", lid_pipe(), LID_PIPE["od"], "#7d868e", "coolant")
    return out + K.pieces("cable_floor_pipe", np.array([b(*p, f["z"]) for p in f["path"]], float), f["od"], "#7d868e", "coolant")


EDGE = 1.0                                    # thickness of the rubber strip that is pushed onto the edges of the holes in the walls; open, so it goes on when the cables are through


def edge_strips():
    """Rubber on the edges of the three holes through which cables pass a bare sheet: the screen's slot, spindle encoder and Z motor in the left wall."""
    out = []

    def strip(name, ring, z):
        from shapely.geometry import Polygon
        P = M.Part(name, kind="bought", color=E.BLACK)
        P.prism([0, 0, z[0]], [1, 0, 0], [0, 1, 0], [tuple(map(float, q)) for q in Polygon(ring).buffer(-0.05).exterior.coords[:-1]], z[1] - z[0])
        P.prism([0, 0, z[0] - 1], [1, 0, 0], [0, 1, 0], [tuple(map(float, q)) for q in Polygon(ring).buffer(-EDGE).exterior.coords[:-1]], z[1] - z[0] + 2, op="cut")
        out.append((name, P, None, "enclosure"))
    from shapely.geometry import Point
    strip("edge_strip_screen", [E.xy(*q) for q in D.slot()], (E.Z[1] - 0.5, D.SIDE))
    left = (E.Z[0] - E.TW - 0.5, E.Z[0] + 0.5)
    strip("edge_strip_z_motor", list(Point(Z_PASS[:2]).buffer(Z_PASS[2] / 2, 24).exterior.coords), left)
    strip("edge_strip_encoder", list(Point(44, SP.G["encoder_at"]["xy"][1] - 30).buffer(4.5, 16).exterior.coords), left)
    return out


def cut(parts):
    """Openings for the cables in bed, bay, wall, and tank."""
    up, along = np.array(b(0, 1, 0)) - np.array(b(0, 0, 0)), np.array(b(1, 0, 0)) - np.array(b(0, 0, 0))
    (h0, u0), (h1, u1) = FLOOR_PIPE["path"]
    slope = (np.array(b(h1, u1, 0)) - np.array(b(h0, u0, 0))) / math.dist((h0, u0), (h1, u1))
    s, f = SCREEN_PIPE, FLOOR_PIPE
    for n, p, *_ in parts:
        if n == "bed_sheet":
            p.cyl([K.HOLE_X, M.Y_FACE - 8, s["z"]], [0, 1, 0], s["od"] + 0.2, 10, op="cut")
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
            p.cyl(b(s["h"], C.BAY["power"][0][1] - 10, s["z"]), list(up), s["od"] - 2 * s["wall"], 20, op="cut")
            p.cyl(list(np.array(b(h1, u1, f["z"])) - 4 * slope), list(slope), f["od"] - 2 * f["wall"], 20, op="cut")
        elif n == "gutter":                                       # sealed around the pipe
            k = screen_pipe()
            g0, g1 = np.array(b(*k[0])), np.array(b(*k[1]))
            p.cyl(list(g0), list((g1 - g0) / np.linalg.norm(g1 - g0)), s["od"] + 0.4, float(np.linalg.norm(g1 - g0)), op="cut")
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
STRAPS = {"floor 1": (2, 240.0, ((150, 0), (330, 46))), "floor 2": (2, 330.0, ((200, 0), (360, 60))), "floor 3": (2, 385.0, ((200, 0), (360, 60))), "floor 4": (2, 460.0, ((200, 0), (360, 60))),
          "right 1": (1, 130.0, ((320, 480), (360, 516))), "right 2": (1, 200.0, ((320, 480), (360, 516))), "drives right 1": (1, 120.0, ((275, 240), (325, 268))),
          "drives right 2": (1, 190.0, ((275, 240), (325, 268))), "drives left": (1, 218.0, ((275, 114), (322, 151))), "front of X drive": (1, 160.0, ((325, 114), (360, 145))),
          "top 1": (2, 201.0, ((270, 214), (325, 290))), "top 2": (2, 318.0, ((260, 240), (330, 290))), "top 3": (2, 400.0, ((260, 240), (330, 290))), "top 4": (2, 455.0, ((260, 240), (330, 290)))}
PACK = 0.6                                    # part of the round around them that loose cables fill (assumed, 7 equal ones in a ring fill 0.78)
STRAP = {"wide": 10.0, "thick": 1.4, "eur": 0.2, "tag": "class of 10 mm hook and loop cable tape, thickness and price assumed"}


PAD = 0.1                                     # gap for the pad under a battery box, pressed flat
BOX_Z = (264.0, 260.0)                        # (h, u) of the corner of the battery box of Z on the left wall, beside its cable


def conduits():
    """{(left bay, right bay, what): (bore, {cable: d})}: the pipes between the bays and what lies in them."""
    out = {}
    for (left, right, what), (h, u, d) in C.LINKS.items():
        z, inside = (C.BAY[left][1][1] + C.BAY[right][1][0]) / 2, {}
        for n, runs in _laid().items():
            for frame, run in runs:
                p = np.array([q[:3] for q in run])
                for a, c in zip(p, p[1:]):
                    if frame == "bed" and (a[2] - z) * (c[2] - z) <= 0 and a[2] != c[2]:
                        q = a + (c - a) * (z - a[2]) / (c[2] - a[2])
                        if math.dist(q[:2], (h, u)) < d / 2:
                            inside[n] = P["kinds"][P["cables"][n]["kind"]]["d"]
        out[left, right, what] = d - 4, inside
    return out


def room_beside(name, bore, inside):
    """Width that is free in a pipe for a new cable while the others stay in it, mm: the others drawn together to one round bundle."""
    return bore - math.sqrt(sum(d * d for n, d in inside.items() if n != name) / PACK)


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
    pipes_of = {n: [f"{a} to {b_}, {w}" for (a, b_, w), (_, inside) in conduits().items() if n in inside] for n in P["cables"]}
    straps_of = {n: [k for k in STRAPS if n in strapped(k)[0]] for n in P["cables"]}
    care = "".join(f"| {n} | {q['open']} | {q['end']} | {'; '.join(pipes_of[n]) or 'none'} | {', '.join(straps_of[n]) or 'none'} |\n" for n, q in P["service"].items())
    full = "".join(f"| {a} to {b_}, {w} | {bore:.0f} | {len(q)} | {100 * sum(d * d for d in q.values()) / bore**2:.0f} % | {min(room_beside(n, bore, q) for n in q):.0f} |\n" for (a, b_, w), (bore, q) in conduits().items())
    short = "".join(f"- {w['what']}: {w['m']} m\n" for w in P["short"])
    (ROOT / "docs" / "cables-list.md").write_text(f"# List of cables\n\nWritten by `python3 -m design.cables` from [`params/cables.yaml`](../params/cables.yaml) and the routes in the model; explained in [cables.md](cables.md).\n"
                                                  f"Lengths are calculated and include the part in the chain. Cables of the motor kits are 3 m long and stay so, rolled up in the bay.\n\n{head}{body}\n## Replacing a cable\n\nSteps: [cables.md](cables.md).\n\n| Cable | Open | End that is drawn through | Pipes between the bays | Straps |\n|---|---|---|---|---|\n{care}"
                                                  f"\n| Pipe | Bore mm | Cables | Filled | Free for a new cable beside the others mm |\n|---|---|---|---|---|\n{full}\nShort wires inside one bay, not drawn:\n\n{short}")
    for r in rows:
        print(f"{r['cable']:26s} {r['m']:5.2f} m  bend {r['bend_given']:5.1f} of {r['bend_needed']:4.1f}")
    print({k: round(v, 1) for k, v in cost().items()}, f"{need:.0f} of {give:.0f} W at 24 V")


if __name__ == "__main__":
    main()
