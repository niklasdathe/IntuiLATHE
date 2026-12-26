"""Spindle, headstock inserts, encoder and spindle motor as makers' parts and our parts, body by body.

python3 -m design.spindle   prints the drive figures and writes design/spindle.json

All sizes come from params/spindle.yaml. The shaft goes in from the front; everything behind the front bearing goes on from the rear:
rear bearing, lock washer, nut, rear cover, toothed ring of the encoder, spacer, pulley, end ring with six screws. The end ring presses pulley, spacer and
encoder ring against the step of the shaft, so there is neither key nor thread on the tail.
"""
from __future__ import annotations

import json
import math

import numpy as np

from intuilathe.params import ROOT, load
from intuilathe.sclib import Part

P = load("spindle")
G, B, K, MO, EN = P["design"], P["bearing"], P["chuck"], P["motor"], P["encoder"]
BORE = 27.0
ZX = (0, 0, 1)
STEEL, GROUND, DARK, BRASS, ALU, BLACK = "#aeb4b9", "#c4c9cd", "#4d555c", "#c7a04a", "#b9c2c9", "#1b1e21"


def centre_distance(length, d1, d2):
    """Centre distance of an open belt on pitch diameters d1, d2, from its length: L = 2 C cos(a) + pi (d1 + d2)/2 + a (d2 - d1), sin(a) = (d2 - d1)/(2 C)."""
    c = (length - math.pi * (d1 + d2) / 2) / 2
    for _ in range(50):
        a = math.asin((d2 - d1) / (2 * c))
        c = (length - math.pi * (d1 + d2) / 2 - a * (d2 - d1)) / (2 * math.cos(a))
    return c


def _pitch(teeth, p):
    return teeth * p / math.pi


DB, PM, PS, EB = P["drive_belt"], P["drive_pulleys"]["motor"], P["drive_pulleys"]["spindle"], P["encoder_belt"]
C_DRIVE = centre_distance(DB["teeth"] * DB["pitch"], _pitch(PM["teeth"], 5), _pitch(PS["teeth"], 5))
MOTOR_X = -20.0
MOTOR_XY = (MOTOR_X, -round(math.sqrt(C_DRIVE ** 2 - MOTOR_X ** 2), 2))
MOTOR_SLIDE = (-0.5, 4.0)                     # along the line to the spindle: tighter, and slack to put the belt on
ENC_D = _pitch(EB["pulley_teeth"], EB["pitch"])
PRESSURE = {"front_z": G["bearing_back"]["front"] - (B["T"] - B["a"]), "rear_z": G["bearing_back"]["rear"] + (B["T"] - B["a"])}


def ring(name, od, bore, z, color, kind="machined", group="spindle", at=(0, 0)):
    q = Part(name, kind=kind, color=color)
    q.cyl([*at, z[0]], ZX, od, z[1] - z[0])
    if bore:
        q.cyl([*at, z[0] - 1], ZX, bore, z[1] - z[0] + 2, op="cut")
    return (name, q, None, group)


def polar(r, deg, at=(0, 0)):
    a = math.radians(deg)
    return at[0] + r * math.cos(a), at[1] + r * math.sin(a)


def screws(name, spots, z, up, d, length, head_d, head_h, group="spindle", sunk=False):
    """Screws along the spindle. z: outside of the head's seat (sunk: outside of the head); up = +1: the shank points to +z."""
    q = Part(name, kind="bought", color=BLACK)
    for x, y in spots:
        if sunk:
            q.cone([x, y, z], (0, 0, up), head_d, d, head_h), q.cyl([x, y, z + up * (head_h - 0.05)], (0, 0, up), d, length - head_h + 0.05)
        else:
            q.cyl([x, y, z - up * head_h], (0, 0, up), head_d, head_h), q.cyl([x, y, z - up * 0.05], (0, 0, up), d, length + 0.05)
    return (name, q, None, group)


def belt(name, c1, d1, c2, d2, z, back, color=BLACK, group="drive"):
    """Closed belt around the outside diameters of two pulleys; teeth not drawn."""
    from shapely.geometry import Point
    q = Part(name, kind="bought", color=color)
    for op, t, e in (("join", back, 0), ("cut", 0.05, 1)):
        loop = Point(c1).buffer(d1 / 2 + t, 32).union(Point(c2).buffer(d2 / 2 + t, 32)).convex_hull
        q.prism([0, 0, z[0] - e], [1, 0, 0], [0, 1, 0], list(loop.exterior.coords)[:-1], z[1] - z[0] + 2 * e, op=op)
    return (name, q, None, group)


def toothed(q, at, da, z, teeth, pitch, deep):
    """Round grooves of the toothed profile, as cylinders on the outside circle."""
    for i in range(teeth):
        x, y = polar(da / 2 - deep + pitch * 0.305, 360 * i / teeth, at)
        q.cyl([x, y, z[0] - 1], ZX, pitch * 0.61, z[1] - z[0] + 2, op="cut")


# ---- bought parts ---------------------------------------------------------------------------------------------
CUP_ANGLE = 15.6                              # half angle of the outer ring's track, degrees (assumed, from e = 0.43 = 1.5 tan)


def bearing(name, back, up):
    """32012 X with rings, cage and rollers. back: z of the back face of the inner ring; up = +1 when it looks to the chuck."""
    ta = math.tan(math.radians(CUP_ANGLE))
    at = lambda s: back - up * s                                   # s: distance behind the back face
    seat, mid = B["T"] - B["C"], 11.8                               # front of the outer ring, middle of the rollers
    rr, rl, rw = 38.7, 13.4, 7.6                                    # roller: middle radius, length, mean diameter
    cone, cup, rol, cage = (Part(f"{name}{t}", kind="bought", color=c) for t, c in (("", BRASS), ("_cup", BRASS), ("_rollers", GROUND), ("_cage", "#8a6d2f")))
    ax = (0, 0, -up)
    cone.cyl([0, 0, at(0)], ax, B["d1"], 4.2)                       # guiding rib
    r1, r2 = rr - rw / 2 + (mid - 4.2) * ta * 0.75, rr - rw / 2 - (B["B"] - 3 - mid) * ta * 0.75
    cone.cone([0, 0, at(4.1)], ax, 2 * r1, 2 * r2, B["B"] - 3 - 4.1), cone.cyl([0, 0, at(B["B"] - 3.05)], ax, 2 * r2 + 2.2, 3.05)
    cone.cyl([0, 0, at(-1)], ax, B["d"], B["B"] + 2, op="cut")
    cup.cyl([0, 0, at(seat)], ax, B["D"], B["C"])
    o1, o2 = rr + rw / 2 + (mid - seat) * ta + 0.35, rr + rw / 2 - (B["T"] - mid) * ta + 0.35
    cup.cone([0, 0, at(seat - 0.01)], ax, 2 * o1, 2 * o2, B["C"] + 0.02, op="cut")
    cage.cone([0, 0, at(4.6)], ax, 2 * (rr + 1.9), 2 * (rr + 0.2), 1.0), cage.cone([0, 0, at(4.6)], ax, 2 * (rr + 1.6), 2 * (rr + 1.6 - 14.6 * ta), 14.6)
    cage.cone([0, 0, at(4.5)], ax, 2 * (rr - 0.2), 2 * (rr - 0.2 - 15 * ta), 15, op="cut")
    for i in range(24):
        x, y = polar(1, 15 * i)
        tilt = np.array([-x * ta * 0.87, -y * ta * 0.87, -up])
        tilt /= np.linalg.norm(tilt)
        c = np.array([x * rr, y * rr, at(mid)])
        rol.cone(list(c - tilt * rl / 2), list(tilt), rw + 0.35, rw - 0.35, rl)
        cage.cone(list(c - tilt * (rl / 2 + 0.2)), list(tilt), rw + 0.7, rw, rl + 0.4, op="cut")
    return [(q.name, q, None, "spindle") for q in (cone, cup, rol, cage)]


def lock_nut():
    n, w, z = P["nut"], P["washer"], G["bearing_back"]["rear"]
    a = Part("lock_washer", kind="bought", color=GROUND)
    a.cyl([0, 0, z - w["t"]], ZX, w["od"] - 8, w["t"])
    for i in range(13):                                             # teeth outside, one is bent into a slot of the nut
        x, y = polar(1, 360 * i / 13)
        a.prism([0, 0, z - w["t"]], [x, y, 0], [-y, x, 0], [(w["od"] / 2 - 5, -3.5), (w["od"] / 2, -3.5), (w["od"] / 2, 3.5), (w["od"] / 2 - 5, 3.5)], w["t"])
    a.cyl([0, 0, z - w["t"] - 1], ZX, w["d"] + 0.3, w["t"] + 2, op="cut")
    a.box([-w["tab"] / 2, w["key_r"] + 0.2, z - w["t"]], [w["tab"] / 2, w["d"] / 2 + 2, z])
    b = Part("bearing_nut", kind="bought", color=DARK)
    b.cyl([0, 0, z - w["t"] - n["w"]], ZX, n["od"], n["w"]), b.cyl([0, 0, z - 20], ZX, n["thread"], 20, op="cut")
    for i in range(4):
        x, y = polar(1, 45 + 90 * i)
        s, h = n["slot"]
        b.prism([0, 0, z - w["t"] - n["w"] - 1], [x, y, 0], [-y, x, 0], [(n["od"] / 2 - h, -s / 2), (n["od"] / 2 + 1, -s / 2), (n["od"] / 2 + 1, s / 2), (n["od"] / 2 - h, s / 2)], n["w"] + 2, op="cut")
    return [(q.name, q, None, "spindle") for q in (a, b)]


STUDS = [polar(K["pcd"] / 2, 30 + 120 * i) for i in range(3)]


def jaw(part, i, r=20.5):
    """Jaw i of the chuck (0 to 2), added to `part`; r: radius that it holds."""
    x, y = polar(1, 90 + 120 * i)                                  # two steps; shape assumed, height read
    for r0, r1, z1 in ((r, r + 13.5, K["total"]), (r + 13.0, r + 27.5, K["total"] - 9)):
        part.prism([0, 0, K["body"] + 0.05], [x, y, 0], [-y, x, 0], [(r0, -7), (r1, -7), (r1, 7), (r0, 7)], z1 - K["body"] - 0.05)
    return part


def chuck():
    s = G["stud"]
    c = Part("chuck", kind="bought", color="#8b9299")
    c.cyl([0, 0, 0], ZX, K["d"], K["body"])
    c.cyl([0, 0, -1], ZX, K["register"] + 0.02, K["register_deep"] + 1, op="cut"), c.cyl([0, 0, -1], ZX, K["bore"], K["body"] + 2, op="cut")
    for x, y in STUDS:
        c.cyl([x, y, -1], ZX, K["thread"], s["z"][1] + 3, op="cut")
    for i in range(3):                                              # square holes of the key
        x, y = polar(1, 90 + 120 * i)
        c.cyl([x * 40, y * 40, 20], (x, y, 0), 13, 20, op="cut")
    j = Part("chuck_jaws", kind="bought", color=GROUND)
    for i in range(3):
        jaw(j, i)
    st, nu = Part("chuck_studs", kind="bought", color=GROUND), Part("chuck_nuts", kind="bought", color=DARK)
    f = G["flange"]["z"][0]
    for (x, y), i in zip(STUDS, range(3)):
        st.cyl([x, y, s["z"][0]], ZX, K["thread"], s["z"][1] - s["z"][0])
        a = math.radians(30 + 120 * i)
        nu.hexagon([x, y, f - s["nut_h"]], [math.cos(a + math.pi / 6), math.sin(a + math.pi / 6), 0], [-math.sin(a + math.pi / 6), math.cos(a + math.pi / 6), 0], s["nut_af"], s["nut_h"], op="join")
    for x, y in STUDS:
        nu.cyl([x, y, f - s["nut_h"] - 1], ZX, K["thread"], s["nut_h"] + 2, op="cut")
    return [(q.name, q, None, "spindle") for q in (c, j, st, nu)]


# ---- our parts ------------------------------------------------------------------------------------------------
def shaft():
    f, t, z = G["flange"], G["tail"], G["bearing_back"]
    s = Part("spindle_shaft", kind="machined", color=GROUND)
    s.cyl([0, 0, f["z"][0]], ZX, f["d"], f["z"][1] - f["z"][0]), s.cyl([0, 0, -0.5], ZX, f["register"][0], f["register"][1] + 0.5)
    s.cyl([0, 0, z["front"]], ZX, G["shoulder"], f["z"][0] - z["front"] + 0.5)
    s.cyl([0, 0, z["front"] - B["B"]], ZX, B["d"], B["B"] + 0.5)
    s.cyl([0, 0, z["rear"] + B["B"] + 1], ZX, 59.5, z["front"] - z["rear"] - 2 * B["B"])
    s.cyl([0, 0, -162.4], ZX, B["d"], z["rear"] + B["B"] + 1.5 + 162.4)                              # bearing seat and thread M60 x 2
    s.cyl([0, 0, t["z"][1]], ZX, t["relief"], 4), s.cyl([0, 0, t["z"][0]], ZX, t["d"], t["z"][1] - t["z"][0] + 0.5)
    s.cyl([0, 0, t["z"][0] - 1], ZX, BORE, 230, op="cut")
    w = P["washer"]
    s.box([-w["tab"] / 2 - 0.1, w["key_r"], -163.4], [w["tab"] / 2 + 0.1, 31, z["rear"]], op="cut")  # groove for the tab of the washer
    for x, y in STUDS:
        s.cyl([x, y, f["z"][0] - 1], ZX, G["stud"]["hole"], 14, op="cut")
    e = G["end_ring"]
    for i in range(e["screws"]):
        s.cyl([*polar(e["pcd"] / 2, 60 * i), t["z"][0] - 1], ZX, 4, 12, op="cut")
    return (s.name, s, None, "spindle")


def cartridge():
    c, z = G["cartridge"], G["bearing_back"]
    q = Part("cartridge", kind="machined", color="#8fa3b5")
    q.cyl([0, 0, c["z"][0]], ZX, c["od"], c["z"][1] - c["z"][0]), q.cyl([0, 0, c["z"][0] - 1], ZX, c["land"], 200, op="cut")
    q.cyl([0, 0, z["front"] - B["T"]], ZX, c["seat"] + 0.01, 40, op="cut"), q.cyl([0, 0, -190], ZX, c["seat"] + 0.01, 190 + z["rear"] + B["T"], op="cut")
    for x, y in COVER_SCREWS:
        q.cyl([x, y, c["z"][0] - 1], ZX, 4, 12, op="cut")
    gd, gw = G["circlip"]["groove"]
    q.cyl([0, 0, G["front_cover"]["rim"][1]], ZX, gd, gw, op="cut")
    return (q.name, q, None, "headstock")


COVER_SCREWS = [polar(51.25, 45 + 90 * i) for i in range(4)]


def covers():
    c, f, r = G["cartridge"], G["front_cover"], G["rear_cover"]
    z0, z1 = f["z"]
    (rim, zr), (cav, zi) = f["rim"], f["inside"]
    a = Part("front_cover", kind="machined", color=ALU)              # labyrinth: 0.25 mm gap, two grooves, drain at the lowest point (the machine leans 45 deg)
    a.cyl([0, 0, z0], ZX, rim, zr - z0), a.cyl([0, 0, zr - 0.5], ZX, f["hub"], z1 - zr + 0.5)
    a.cyl([0, 0, z0 - 1], ZX, cav, zi - z0 + 1, op="cut"), a.cyl([0, 0, z0 - 1], ZX, G["shoulder"] + 2 * f["gap"], 12, op="cut")
    for q in (1.0, 2.8):
        a.cyl([0, 0, zi + q], ZX, G["shoulder"] + 3, 1.2, op="cut")
    d = np.array([-1.0, -1.0, 0]) / math.sqrt(2)                     # straight down in the leaning machine
    a.prism([0, 0, zi + 1], list(d), [-d[1], d[0], 0], [(33, -2), (36.5, -2), (36.5, 2), (33, 2)], 6, op="cut")
    k = G["circlip"]
    cl = Part("cover_circlip", kind="bought", color=DARK)
    cl.cyl([0, 0, zr + 0.05], ZX, k["od"] - 0.1, k["t"]), cl.cyl([0, 0, zr - 1], ZX, k["id"], 6, op="cut"), cl.box([-8, 30, zr - 1], [8, 60, zr + 5], op="cut")
    b = Part("rear_cover", kind="machined", color=ALU)               # pot over the nut
    b.cyl([0, 0, r["z"][0]], ZX, c["od"], r["z"][1] - r["z"][0]), b.cyl([0, 0, r["z"][0] + r["wall"]], ZX, r["inside"], 30, op="cut"), b.cyl([0, 0, r["z"][0] - 1], ZX, r["bore"], 30, op="cut")
    for x, y in COVER_SCREWS:
        z = r["z"][0]
        b.cyl([x, y, z - 1], ZX, 4.5, 30, op="cut"), b.cone([x, y, z - 0.01], ZX, 8.1, 4.4, 2.4, op="cut")
    return [(a.name, a, None, "headstock"), (cl.name, cl, None, "headstock"), (b.name, b, None, "headstock"),
            screws("rear_cover_screws", COVER_SCREWS, r["z"][0], 1, 4, 25, 8, 2.3, "headstock", True)]


def tail():
    """What sits on the tail of the shaft: encoder ring, spacer, pulley, end ring."""
    t, e, (p0, p1), er = G["tail"], G["end_ring"], G["pulley_z"], G["encoder_ring"]["z"]
    da = ENC_D - 2 * EB["line"]
    n1 = ring("encoder_ring", da, t["d"] + 0.02, er, ALU, group="drive")
    toothed(n1[1], (0, 0), da, er, EB["pulley_teeth"], EB["pitch"], 0.75)
    n2 = ring("tail_spacer", G["spacer"]["od"], t["d"] + 0.02, (p1, er[0]), STEEL, group="drive")
    n3 = ring("pulley_spindle", PS["da"], t["d"] + 0.02, (p0, p1), "#5d666e", group="drive")
    toothed(n3[1], (0, 0), PS["da"], (p0, p1), PS["teeth"], DB["pitch"], DB["groove"])
    d, deep = e["recess"]
    n3[1].cyl([0, 0, p0 - 1], ZX, d, deep + 1, op="cut")
    z = p0 + deep - e["t"]
    n4 = ring("end_ring", e["od"], e["id"], (z, z + e["t"]), STEEL, group="drive")
    spots = [polar(e["pcd"] / 2, 60 * i) for i in range(e["screws"])]
    for x, y in spots:
        n4[1].cyl([x, y, z - 1], ZX, 4.5, 8, op="cut"), n4[1].cone([x, y, z - 0.01], ZX, 8.1, 4.4, 2.4, op="cut")
    return [n1, n2, n3, n4, screws("end_ring_screws", spots, z, 1, 4, 12, 8, 2.3, "drive", True)]


def key_cut(q, at, z):
    """Keyway 8 x 7 in a bore of 24 (DIN 6885: 3.3 deep in the hub)."""
    q.box([at[0] - 4.02, at[1], z[0] - 1], [at[0] + 4.02, at[1] + MO["shaft_d"] / 2 + 3.3, z[1] + 1], op="cut")


def motor(face):
    """Motor, its plate, pulley and belt. face: z of the front of the flange."""
    mx, my = at = MOTOR_XY
    h, zb = MO["flange"] / 2, face + MO["flange_t"]
    P_ = Part("spindle_motor", kind="bought", color="#24282c")
    P_.box([mx - h, my - h, face], [mx + h, my + h, face + 107.0]), P_.box([mx - 45, my - 45, face + 106], [mx + 45, my + 45, face + MO["length"]])
    holes = [polar(MO["pcd"] / 2, 45 + 90 * i, at) for i in range(4)]
    for x, y in holes:
        sx, sy = np.sign(x - mx), np.sign(y - my)
        P_.box([min(x - sx * 8, x + sx * 12), min(y - sy * 8, y + sy * 12), zb], [max(x - sx * 8, x + sx * 12), max(y - sy * 8, y + sy * 12), face + 108], op="cut")
        P_.cyl([x, y, face - 1], ZX, MO["hole"], 20, op="cut")
    P_.cyl([mx, my, face - 3], ZX, MO["pilot"], 4), P_.cyl([mx, my, face - MO["shaft_l"]], ZX, MO["shaft_d"], MO["shaft_l"] - 1)
    P_.box([mx - 4, my + 6, face - MO["shaft_l"] + 3], [mx + 4, my + 15, face - MO["shaft_l"] + 35])          # key 8 x 7
    P_.cyl([mx, my, face - MO["shaft_l"] - 1], ZX, 6.8, 17, op="cut")
    P_.cyl([mx + 48, my, face + MO["plug_z"]], [1, 0, 0], 32, MO["plug_x"] - 48)
    u = np.array([-mx, -my]) / math.hypot(mx, my)                    # towards the spindle
    F = Part("motor_plate", kind="machined", color=STEEL)            # on four lugs glued to the box
    F.prism([0, 0, face - 8], [1, 0, 0], [0, 1, 0], [(mx - 55.5, my - 42.5), (mx - 42.5, my - 55.5), (mx + 55.5, my - 55.5), (mx + 55.5, my + 55.5), (mx - 55.5, my + 55.5)], 7.95)
    a, b = (np.array([*(np.array(at) + u * s), face - 9]) for s in MOTOR_SLIDE)
    v = np.array([-u[1], u[0]])

    def long_hole(c, d):
        p, q = c + a - [*at, 0], c + b - [*at, 0]
        F.cyl(list(p), ZX, d, 10, op="cut"), F.cyl(list(q), ZX, d, 10, op="cut")
        F.prism(list(p), [*u, 0], [*v, 0], [(0, -d / 2), (math.dist(p, q), -d / 2), (math.dist(p, q), d / 2), (0, d / 2)], 10, op="cut")
    long_hole(np.array([mx, my, 0]), MO["pilot"] + 0.1)
    for x, y in holes:
        long_hole(np.array([x, y, 0]), 9.0)
    nuts = Part("motor_nuts", kind="bought", color=DARK)
    for x, y in holes:
        nuts.hexagon([x, y, zb], [1, 0, 0], [0, 1, 0], 13, 6.8, op="join")
    for x, y in holes:
        nuts.cyl([x, y, zb - 1], ZX, 8, 9, op="cut")
    z1 = face - MO["shaft_l"]
    W = Part("pulley_motor", kind="bought", color="#5d666e")
    W.cyl([mx, my, z1], ZX, PM["da"], PM["w"])
    toothed(W, at, PM["da"], (z1, z1 + PM["w"]), PM["teeth"], DB["pitch"], DB["groove"])
    W.cyl([mx, my, z1], ZX, PM["flange"], 1.5), W.cyl([mx, my, z1 + PM["w"] - 1.5], ZX, PM["flange"], 1.5), W.cyl([mx, my, z1 + PM["w"] - 0.5], ZX, PM["hub"], PM["l"] - PM["w"] + 0.5)
    W.cyl([mx, my, z1 - 1], ZX, MO["shaft_d"] + 0.02, 40, op="cut"), key_cut(W, at, (z1, z1 + PM["l"]))
    zs = z1 + (PM["w"] + PM["l"]) / 2
    for d in ((0, 1, 0), (1, 0, 0)):                                 # two set screws M5, one on the key
        W.cyl([mx, my, zs], d, 5, 30, op="cut")
    zb0 = (G["pulley_z"][0] + G["pulley_z"][1] - DB["w"]) / 2
    return [belt("spindle_belt", (0, 0), PS["da"], at, PM["da"], (zb0, zb0 + DB["w"]), DB["back"]), (W.name, W, None, "drive"), (F.name, F, None, "drive"), (P_.name, P_, None, "drive"),
            screws("motor_screws", holes, face - 8, 1, 8, 25, 13, 8, "drive"), (nuts.name, nuts, None, "drive")]


ENC_CABLE = [((19, 0, -125), 0), ((44, 0, -125), 15), ((44, -30, -125), 15), ((44, -30, None), 15)]        # from the encoder axis


def encoder(left_wall, conduit):
    """Encoder with bracket, belt and cable. left_wall: (outside, inside) z; conduit: (x, y) of the cable tube the plug end goes to."""
    e = G["encoder_at"]
    (x, y), f = e["xy"], e["face"]
    q = Part("encoder", kind="bought", color="#3a3f47")
    q.cyl([x, y, f], ZX, EN["body_d"], EN["body_l"]), q.cyl([x, y, f - EN["boss"][1]], ZX, EN["boss"][0], EN["boss"][1] + 1)
    q.cyl([x, y, f - EN["boss"][1] - EN["shaft_l"]], ZX, EN["shaft_d"], EN["shaft_l"] + 1)
    spots = [polar(EN["screw_pcd"] / 2, 90 + 120 * i, (x, y)) for i in range(EN["screws"])]
    for a, b in spots:
        q.cyl([a, b, f - 1], ZX, 3, EN["screw_deep"] + 1, op="cut")
    t = e["plate"]
    br = Part("encoder_plate", kind="machined", color=ALU)
    br.box([x - e["plate_x"], e["plate_y"][0], f - t], [x + e["plate_x"], e["plate_y"][1], f]), br.cyl([x, y, f - t - 1], ZX, EN["boss"][0] + 0.1, t + 2, op="cut")
    for a, b in spots:
        br.cyl([a, b, f - t - 1], ZX, 3.4, t + 2, op="cut"), br.cyl([a, b, f - t - 1], ZX, 6.2, 4, op="cut")
    long = [(x + s * e["screw_x"], y) for s in (-1, 1)]
    for a, b in long:                                               # slots: +-2 mm to set the belt
        br.cyl([a, b - 2, f - t - 1], ZX, 5.5, t + 2, op="cut"), br.cyl([a, b + 2, f - t - 1], ZX, 5.5, t + 2, op="cut"), br.box([a - 2.75, b - 2, f - t - 1], [a + 2.75, b + 2, f + 1], op="cut")
    back = -148.0
    sp = Part("encoder_spacers", kind="machined", color=STEEL)
    for a, b in long:
        sp.cyl([a, b, f], ZX, 10, back - f)
    for a, b in long:
        sp.cyl([a, b, f - 1], ZX, 5.5, back - f + 2, op="cut")
    da, zc = ENC_D - 2 * EB["line"], sum(G["encoder_ring"]["z"]) / 2
    w = Part("encoder_pulley", kind="bought", color=ALU)
    w.cyl([x, y, zc - 3.5], ZX, da, 7)
    toothed(w, (x, y), da, (zc - 3.5, zc + 3.5), EB["pulley_teeth"], EB["pitch"], 0.75)
    w.cyl([x, y, zc - 5], ZX, da + 4.8, 1.5), w.cyl([x, y, zc + 3.5], ZX, da + 4.8, 1.5), w.cyl([x, y, zc - 11.5], ZX, 25, 7)
    w.cyl([x, y, zc - 20], ZX, EN["shaft_d"] + 0.02, 40, op="cut"), w.cyl([x, y, zc - 8.5], [0, 1, 0], 3, 20, op="cut")
    m3 = screws("encoder_screws", spots, f - t + 3, 1, 3, 8, 5.5, 3, "drive")
    for a, b in long:
        m3[1].cyl([a, b, f - t - 5], ZX, 8.5, 5), m3[1].cyl([a, b, f - t - 0.05], ZX, 5, t + back - f + 10)
    cable = Part("encoder_cable", kind="bought", color=BLACK)
    zo = left_wall[0] - 8.0
    pts = [np.array([x + p[0], y + p[1], zo if p[2] is None else p[2]], float) for p, _ in ENC_CABLE] + [np.array([*conduit, zo]), np.array([*conduit, left_wall[1] + 20])]
    for a, b in zip(pts, pts[1:]):                                   # corners drawn sharp, to be laid with 15 mm radius
        d = b - a
        cable.cyl(list(a), list(d), EN["cable_d"], float(np.linalg.norm(d)) + EN["cable_d"] / 2)
    return [(q.name, q, None, "drive"), (br.name, br, None, "drive"), (sp.name, sp, None, "drive"), (w.name, w, None, "drive"), m3, (cable.name, cable, None, "drive"),
            belt("encoder_belt", (0, 0), da, (x, y), da, (zc - EB["w"] / 2, zc + EB["w"] / 2), EB["back"])]


HOLE = {"d": 44.0, "slot_w": 10.0}            # in the rear plate of the headstock: the encoder looks through it


def cut_headstock(q, z):
    """Openings in the rear plate, z: (from, to)."""
    x, y = G["encoder_at"]["xy"]
    q.cyl([x, y, z[0] - 1], ZX, HOLE["d"], z[1] - z[0] + 2, op="cut")
    q.cyl([x + 44, y - 30, z[0] - 1], ZX, 9, z[1] - z[0] + 2, op="cut")                                      # cable
    for s in (-1, 1):
        q.cyl([x + s * G["encoder_at"]["screw_x"], y, z[0] - 1], ZX, 5, 13, op="cut")


# pairs that share space on purpose: threads, press seats and rollers drawn without clearance
TOUCH = [("chuck_studs", "chuck"), ("end_ring_screws", "spindle_shaft"), ("rear_cover_screws", "cartridge"), ("encoder_screws", "encoder"), ("encoder_screws", "headstock"),
         ("encoder_cable", "encoder"), ("encoder_cable", "conduit")]


def turning_parts():
    """Bodies in the headstock and on the nose. Those on the tail and the motor come with the drive."""
    z = G["bearing_back"]
    return [shaft(), cartridge(), *covers(), *bearing("bearing_front", z["front"], 1), *bearing("bearing_rear", z["rear"], -1), *lock_nut(), *chuck()]


def report():
    from design.flat import solid
    rho = {"alu": 2700e-9, "steel": 7850e-9}
    d = load("components")["spindle_drive"]
    rpm = d["spindle_rpm"]
    kg = lambda q, m="steel": solid(q[1]).volume() * rho[m]
    shaft_kg = kg(shaft())
    r = {"centre_distance_710": round(C_DRIVE, 2), "motor_xy": MOTOR_XY, "shaft_kg": round(shaft_kg, 2), "cartridge_kg": round(kg(cartridge()), 2),
         "bearing_span_effective": round(PRESSURE["front_z"] - PRESSURE["rear_z"], 1), "bearing_rpm_share": round(rpm / B["ref_rpm"], 2),
         "encoder_khz_at_top": round(EN["ppr"] * rpm / 60000, 1), "encoder_counts": 4 * EN["ppr"], "encoder_shaft_load_n_at_15_per_branch": 30,
         "end_ring_clamp_kn": round(clamp()[0] / 1000, 1), "end_ring_torque_nm": round(clamp()[1], 1), "peak_torque_at_spindle_nm": round(14.34 * PS["teeth"] / PM["teeth"], 1),
         "belt_power_reserve": round(DB["kw_32t_2850"] / 1.5, 2), "static_shaft_load_n": 2 * DB["min_branch_n"]}
    return r


def clamp(mu=0.12):
    """(N, Nm): six M4 of class 8.8 at 70 % of the proof load (A 8.78 mm2, 600 N/mm2) and the torque that friction of the pulley against the spacer holds, mean radius of the D54/D45 face."""
    f = G["end_ring"]["screws"] * 0.7 * 8.78 * 600
    return f, mu * f * (G["spacer"]["od"] + G["tail"]["d"]) / 4 / 1000


if __name__ == "__main__":
    r = report()
    (ROOT / "design" / "spindle.json").write_text(json.dumps(r, indent=1) + "\n")
    print(json.dumps(r, indent=1))
