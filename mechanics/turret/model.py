"""The turret as solid bodies in SolidCraft, every part of it, in any phase of a tool change.

python3 -m turret.model [fit] [render]   checks all phases for overlaps, writes the renders
Turret frame: origin on the index axis in the tool plane, -x to the work, +y out of the bed, +z to the tailstock.
"""
from __future__ import annotations

import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from intuilathe import scene as S
from intuilathe.params import load
from intuilathe.sclib import Part, compose, mat, rotz

from tools import model as toolset

from . import calc

P = load("turret")
D, SL, C, SH, W, BT, HM, CB, OR = (P[k] for k in ("disc", "slot", "coupling", "shaft", "worm", "belt", "holder_max", "cables", "seal"))
HERE = Path(__file__).parent
ZX = (0, 0, 1)
STEEL, ALU, DARK, BRONZE, BLACK, GREEN, CREAM, RED, BLUE = ("#b8bec5", "#d9dde0", "#5b646c", "#c39a4a", "#23272a", "#68825b", "#dcd9cc", "#b3392f", "#3b6ea5")

BOX = 48.0                                     # half width of the housing
Z_H, Z_R, Z_FOOT = 46.0, 114.0, 130.0          # housing front, rear face of the bored part, end of the mounting rails
FOOT_BOLTS = [(x, z) for x in (-40.0, 40.0) for z in (60.0, 122.0)]
WHEEL = {"z": (71.0, 98.0), "od": 64.5, "hub": 40.0}
Y_W = W["a"]                                   # worm axis above the index axis
Y_M, Z_M = Y_W + BT["dy"], W["z"] + BT["dz"]   # motor axis
MOTOR_X = (-12.0, 36.0)
PULLEY_X = (-36.0, -26.0)
BORE = 68.0                                    # housing bore around the wheel
COVER = {"x": (-49.52, 41.0), "y": (48.0, 94.0), "z": (52.0, 143.0), "t": 1.5, "skirt": (14.0, 114.0), "lip": (48.0, 69.0)}      # covers the holes above the front foot bolts, the right one with a lip; the skirt closes the belt pocket
WIRE_BOX = {"x": (49.0, 68.5), "y": (22.0, 65.0), "z": (126.0, 160.0)}      # beside the housing, behind its rear face; glands in its +x wall
DOG_DEG, PIN_R = 24.0, 17.4


def part(name, color, kind="machined", opacity=1.0):
    return Part(name, kind=kind, color=color, opacity=opacity)


def ring(p, z0, z1, od, id_, at=(0, 0), op="join"):
    """Tube along z; the bore is cut once the outside stands."""
    p.cyl([*at, z0], ZX, od, z1 - z0, op=op)
    p.cyl([*at, z0 - 1], ZX, id_, z1 - z0 + 2, op="cut")


def polar(r, deg, z=0.0):
    a = math.radians(deg)
    return [r * math.cos(a), r * math.sin(a), z]


def station_axes(i):
    """Unit vectors of station i (0 is the outside tool at the work): outwards, and v with z x u = v."""
    a = math.pi + i * math.pi / 4
    u = np.array([math.cos(a), math.sin(a), 0.0])
    return u, np.array([-u[1], u[0], 0.0])


# ---- turning parts -------------------------------------------------------------------------------
def disc():
    d = part("turret_disc", STEEL)
    z0, z1 = D["z"]
    d.cyl([0, 0, z0], ZX, D["d"], z1 - z0)
    d.cyl([0, 0, z1 - 1], ZX, 2 * D["neck_r"][1], D["neck_z"] - z1 + 1)
    d.cyl([0, 0, D["pocket_z"]], ZX, 2 * D["neck_r"][0], 40, op="cut")           # pocket around the coupling
    d.cone([0, 0, D["neck_z"] - 1.2], ZX, 2 * D["neck_r"][0], 2 * D["neck_r"][0] + 1.0, 1.21, op="cut")          # leads the neck over the O-ring
    d.cyl([0, 0, z0 - 1], ZX, SH["head_d"] + 0.1, SH["head_z"] + 6 - z0 + 1, op="cut")
    d.cyl([0, 0, z0], ZX, SH["d"] + 0.02, 30, op="cut")
    f, zf = D["flat_r"], SL["floor_z"]
    for i in range(0, 8, 2):
        u, v = station_axes(i)
        d.prism(list(u * f - v * 60 + [0, 0, z0 - 1]), list(u), list(v), [(0, 0), (30, 0), (30, 120), (0, 120)], zf - z0 + 1, op="cut")     # only in front of the slot floor: behind it the rim backs the shank out to radius 72
        d.prism([0, 0, z0 - 1], list(u), list(v), [(SL["r_in"], -SL["h"]), (f + 1, -SL["h"]), (f + 1, 0), (SL["r_in"], 0)], zf - z0 + 1, op="cut")
        a, b = SL["wedge_r"]
        d.prism([0, 0, z0 - 1], list(u), list(v), [(a - .5, -1), (b + .5, -1), (b + .5, wedge_far(z0)), (a - .5, wedge_far(z0))], 13, op="cut")
        q0, q1 = SL["head_v"]
        d.prism([0, 0, z0 - 1], list(u), list(v), [(SL["head_r"], q0), (f + 1, q0), (f + 1, q1), (SL["head_r"], q1)], zf - z0 + 1, op="cut")
        d.hole(list(u * SL["screw_r"] + v * 6.5 + [0, 0, 20]), ZX, 6.0, 16)
    for i in range(1, 8, 2):
        u, v = station_axes(i)
        d.cyl(list(u * D["bore_r"] + [0, 0, z0 - 1]), ZX, D["bore_d"], z1 - z0 + 2, op="cut")
        for z in SET_Z:
            d.cyl(list(u * (D["bore_r"] + 5) + [0, 0, z]), u, 8.0, 20, op="cut")
    for q in RING_BOLTS:
        d.hole(polar(38, q, D["pocket_z"]), [0, 0, -1], 5.0, 9.0)
    return d


SET_Z = (16.0, 30.0)
RING_BOLTS = (30, 60, 150, 210, 300, 330)      # clear of the rollers at 0, 120, 240 deg and of the wedges


def wedge_far(z):
    return SL["wedge_w"] + 0.5


def wedge(i):
    """Clamps the shank against the wall behind the cutting force; one screw along z."""
    u, v = station_axes(i)
    w = part(f"wedge_{i + 1}", DARK)
    a, b = SL["wedge_r"]
    w.prism([0, 0, 8.5], list(u), list(v), [(a, 0.1), (b, 0.1), (b, 13), (a, 13)], 10.5)
    w.cyl(list(u * SL["screw_r"] + v * 6.5 + [0, 0, 7]), ZX, 6.4, 20, op="cut")
    s = part(f"wedge_screw_{i + 1}", BLACK, "bought")
    s.cyl(list(u * SL["screw_r"] + v * 6.5 + [0, 0, 2.5]), ZX, 9, 6)
    s.cyl(list(u * SL["screw_r"] + v * 6.5 + [0, 0, 8]), ZX, 5.9, 24)
    s.hexagon(list(u * SL["screw_r"] + v * 6.5 + [0, 0, 2.4]), [1, 0, 0], [0, 1, 0], 5, 3)
    return [w, s]


def set_screws(i):
    u, _ = station_axes(i)
    out = []
    for k, z in enumerate(SET_Z):
        s = part(f"set_screw_{i + 1}{'ab'[k]}", BLACK, "bought")
        s.cyl(list(u * (D["bore_r"] + D["bore_d"] / 2) + [0, 0, z]), u, 7.9, 5.0)
        s.cyl(list(u * (D["bore_r"] + D["bore_d"] / 2 + 2.5) + [0, 0, z]), u, 4.0, 5.0, op="cut")
        out.append(s)
    return out


def roller_ring():
    """Hardened ring in the disc that carries the three rollers."""
    a, b = C["moving_z"]
    r = part("roller_ring", STEEL)
    ring(r, a, b, C["ring"]["od"] - 0.1, SH["d"] + 0.02)
    zc, (r0, r1) = roller_z(), C["roller_r"]
    for i in range(3):
        r.cyl(polar(r0 - .2, 120 * i, zc), polar(1, 120 * i), C["roller_d"], r1 - r0 + .4, op="cut")
    for q in RING_BOLTS:
        r.cyl(polar(38, q, a - 1), ZX, 5.5, 20, op="cut")
        r.cone(polar(38, q, b - 2.7), ZX, 5.5, 11.2, 2.8, op="cut")
    return r


def roller_z():
    """z of the roller axes when seated."""
    return C["face_z"] - (C["roller_d"] / 2 - calc.seat_depth())


def rollers():
    r0, r1 = C["roller_r"]
    out = []
    for i in range(3):
        p = part(f"roller_{i + 1}", RED, "bought")
        p.cyl(polar(r0, 120 * i, roller_z()), polar(1, 120 * i), C["roller_d"], r1 - r0)
        out.append(p)
    b = part("ring_bolts", BLACK, "bought")
    for q in RING_BOLTS:
        b.cone(polar(38, q, C["moving_z"][1] - 2.6), ZX, 5.0, 10.6, 2.5)
        b.cyl(polar(38, q, 16.2), ZX, 4.9, 14)
    return out + [b]


def shaft():
    s = part("shaft", STEEL)
    z = SH["head_z"]
    s.cyl([0, 0, z], ZX, SH["head_d"], 6)
    s.cyl([0, 0, z + 5], ZX, SH["d"], 70 - z - 5)
    s.cyl([0, 0, 69], ZX, SH["thread"]["d"], 32)
    s.cyl([0, 0, 100], ZX, 16, SH["end_z"] - 100)
    a, b = DETENT_Z
    for k in range(8):                                     # flutes for the ball plungers, long enough for the lift
        c = polar(SH["d"] / 2 + 1.2, 45 * k)
        s.cyl([c[0], c[1], a - 3], ZX, 6, b - a + P["lift"] + 6, op="cut")
    return s


DETENT_Z = (56.4, 58.4)


def dog():
    """Driver on the shaft end: the pin of the worm wheel meets it when the disc is lifted, then the disc turns."""
    d = part("dog", DARK)
    ring(d, 101.2, 107.2, 28, 16)
    a = math.radians(DOG_DEG / 2)
    pts = [(12 * math.cos(q), 12 * math.sin(q)) for q in (-a, a)] + [(27 * math.cos(q), 27 * math.sin(q)) for q in (a, -a)]
    d.prism([0, 0, 101.2], [1, 0, 0], [0, 1, 0], pts, 6)
    m = part("magnet", RED, "bought")
    m.cyl(polar(20, 0, 107.2), ZX, 8, 3)
    return [d, m]


# ---- worm wheel: turns, does not move along z -----------------------------------------------------
def wheel():
    w = part("worm_wheel", BRONZE)
    z0, z1 = WHEEL["z"]
    zc = W["z"]
    w.cyl([0, 0, z0], ZX, WHEEL["hub"], z1 - z0)
    w.cyl([0, 0, zc - 8], ZX, WHEEL["od"], 16)
    n, r = W["z2"], WHEEL["od"] / 2
    for k in range(n):                                     # tooth spaces, straight; the real wheel is hobbed
        c = polar(r - 1.2, 360 / n * (k + .5))
        w.cyl([c[0], c[1], zc - 9], ZX, 2.6, 18, op="cut")
    w.cyl([0, 0, z0 - 1], ZX, SH["thread"]["d"] + 0.05, z1 - z0 + 2, op="cut")
    w.cyl([0, 0, 66.6], ZX, WHEEL["hub"], 5)                    # carries the thrust bearing
    w.cyl([0, 0, 65], ZX, SH["d"] + 1, 5.2, op="cut")
    w.cyl(polar(PIN_R, 0, z1 - 10), ZX, 5, 19)            # driving pin, meets the dog
    return w


def bearings():
    """Needle thrust bearing and disc spring in front of the wheel carry the clamp force; a thin ball bearing behind centres it."""
    out = []
    S_ = P["spring"]
    a = part("disc_spring", BLUE, "bought")
    s = calc.spring_travel()
    h = S_["l0"] - s
    z = 61.6
    a.revolve([0, 0, 0], [1, 0, 0], [0, 0, 1], [("line", [(S_["di"] / 2 + 2.6, z + h - 3), (S_["de"] / 2, z), (S_["de"] / 2, z + 3), (S_["di"] / 2 + 2.6, z + h), (S_["di"] / 2 + 2.6, z + h - 3)])], [0, 0, 0], [0, 0, 1])
    out.append(a)
    t = part("thrust_bearing", DARK, "bought")
    ring(t, z + h + .02, 70.98, 60, 40.02)
    out.append(t)
    b = part("bearing_61808", DARK, "bought")
    ring(b, 91, 98, 52, 40.02)
    out.append(b)
    return out


# ---- fixed parts -------------------------------------------------------------------------------------
def groove_ring():
    """24 V grooves, milled with a 90 deg cutter in one clamping, nitrided. Only repeatability matters."""
    r = part("groove_ring", STEEL)
    z0, R = C["face_z"], C["ring"]
    r.cyl([0, 0, z0], ZX, R["od"], R["z1"] - z0)
    r.cyl([0, 0, z0 - 1], ZX, R["id"], R["z1"] - z0 + 2, op="cut")
    w = C["groove_w"] / 2
    h = w * math.tan(math.radians(C["flank_deg"]))
    for k in range(C["grooves"]):
        q = 360 / C["grooves"] * k
        u, t = polar(1, q), polar(1, q + 90)
        r.prism(polar(31.0, q, z0), t, ZX, [(-w - .5, -.5), (w + .5, -.5), (0, h)], 20, op="cut")
    for q in (22.5, 112.5, 202.5, 292.5):
        r.cyl(polar(24, q, z0 - 1), ZX, 5.5, 40, op="cut")
        r.cyl(polar(24, q, z0 - 1), ZX, 9.5, 7, op="cut")
    r.revolve([0, 0, 0], [1, 0, 0], [0, 0, 1], [("line", seal_box(1.0))], [0, 0, 0], [0, 0, 1], op="cut")
    return r


def seal_box(over=0.0, gap=0.0):
    """(r, z) outline of the O-ring's groove in the grooved ring, up to the bore of the neck; `over`: past the outside of the ring."""
    a, b = OR["groove"]
    r0, r1 = D["neck_r"][0] - OR["gland"], D["neck_r"][0]
    r1 = C["ring"]["od"] / 2 + over if over else r1
    return [(r0 + gap, a + gap), (r1 - gap, a + gap), (r1 - gap, b - gap), (r0 + gap, b - gap), (r0 + gap, a + gap)]


def seals():
    """O-ring behind the disc, drawn as the space it fills when squeezed."""
    o = part("o_ring", BLACK, "bought")
    o.revolve([0, 0, 0], [1, 0, 0], [0, 0, 1], [("line", seal_box(gap=.02))], [0, 0, 0], [0, 0, 1])
    return [o]


def housing(opacity=1.0):
    h = part("turret_body", GREEN, opacity=opacity)
    b, zf = BOX, Z_FOOT
    h.box([-b, -b, Z_H], [b, b, Z_R])
    h.box([-b, -b, Z_R - 1], [b, -b + 16, zf])                                         # mounting rails behind
    h.box([-24, b - 1, 66], [29, Y_W + 19, 98])                                         # worm housing
    h.cyl([0, 0, Z_H - 1], ZX, C["ring"]["od"], 9, op="cut")                            # spigot of the grooved ring
    h.cyl([0, 0, Z_H], ZX, SH["d"] + 0.4, 40, op="cut")
    h.cyl([0, 0, 61.6], ZX, BORE, 60, op="cut")
    h.cyl([0, 0, 98.22], ZX, BORE + SNAP_D + .1, SNAP_D + .06, op="cut")                 # groove of the snap ring
    h.cyl([-22, Y_W, W["z"]], [1, 0, 0], 30, 41, op="cut")                              # worm
    h.box([-48.5, 18, 58.8], [-24, 70, 116], op="cut")                                 # belt pulley
    h.cyl([-31, Y_W, W["z"]], [1, 0, 0], 19.02, 70, op="cut")                           # its bearings 626
    for x, z in FOOT_BOLTS:
        h.cyl([x, -b - 1, z], [0, 1, 0], 9, 2 * b + 20, op="cut")
        h.cyl([x, -b + 14, z], [0, 1, 0], 14, 2 * b, op="cut")
    for s in (-1, 1):                                                                    # ball plungers from both sides
        h.cyl([s * 14, 0, 57.4], [s, 0, 0], 8, 40, op="cut")
    for q in (22.5, 112.5, 202.5, 292.5):
        h.hole(polar(24, q, 53), ZX, 4.2, 7)
    for q in REAR_BOLTS:
        h.hole(polar(*q, Z_R), [0, 0, -1], 4.2, 12)
    h.cyl([44, 20, Z_R - 14], [0, 0, 1], 5, 20, op="cut")
    return h


SNAP_D, REAR_T = 2.5, 1.5                       # wire of the round snap ring for a 68 mm bore; sheet of the rear cover
REAR_BOLTS = ((46.0, 45), (46.0, 135), (46.0, 225), (46.0, 315))


def fixed_small():
    out = []
    b = part("groove_ring_bolts", BLACK, "bought")
    for q in (22.5, 112.5, 202.5, 292.5):
        b.cyl(polar(24, q, C["face_z"] + 1), ZX, 8.5, 5), b.cyl(polar(24, q, C["face_z"] + 5.5), ZX, 4.1, 21)
    out.append(b)
    b = part("bush", BRONZE, "bought")
    ring(b, 34, 52, C["ring"]["id"] - .02, SH["d"] + .02)
    out.append(b)
    for k, s in enumerate((-1, 1)):
        d = part(f"ball_plunger_{k + 1}", DARK, "bought")
        r = SH["d"] / 2
        d.cyl([s * (r + 1.2), 0, 57.4], [s, 0, 0], 7.9, 20)
        d.sphere([s * (r + 1.2), 0, 57.4], 2.95)
        d.cyl([s * (r + 19), 0, 57.4], [s, 0, 0], 4, 5, op="cut")
        out.append(d)
    b = part("foot_bolts", BLACK, "bought")
    for x, z in FOOT_BOLTS:
        b.cyl([x, -BOX - 18, z], [0, 1, 0], 8, 34), b.cyl([x, -BOX + 14.05, z], [0, 1, 0], 13, 8)
        b.hexagon([x, -BOX + 24, z], [1, 0, 0], [0, 0, -1], 6, 3)
    out.append(b)
    # rear cover: a folded sheet pan on two spacers. It only keeps chips out and carries the station board
    c = part("rear_cover", CREAM, "sheet")
    (y0, y1), (za, zb), t = (-BOX + 16.2, BOX), (Z_R + .02, Z_R + 14), REAR_T
    c.box([-BOX, y0, za], [BOX, y1, zb])
    c.box([-BOX + t, y0 + t, za - 1], [BOX - t, y1 - t, zb - t], op="cut")
    c.cyl([10, 22, 119.5], [0, 1, 0], 7, 40, op="cut")                                    # wires of the station board go up into the motor cover
    for q in REAR_BOLTS[:2]:
        c.cyl(polar(*q, Z_R + 5), ZX, 4.5, 20, op="cut")
    for x, z in FOOT_BOLTS:
        if z > Z_R:                                                                       # open slots: the cover slides over the bolt heads from behind, after the turret is screwed down
            c.box([x - 7.6, y0 - 1, za - 1], [x + 7.6, y0 + 7, z + 7.6], op="cut")
    out.append(c)
    for k, q in enumerate(REAR_BOLTS[:2]):
        ring(e := part(f"cover_spacer_{k + 1}", ALU, "bought"), za, zb - t - .02, 7, 4.3, polar(*q)[:2])
        out.append(e)
    n = part("bearing_seat", STEEL)
    ring(n, 91, 98.2, BORE - .05, 52.02)
    n.box([-40, 30.5, 90], [40, 40, 99], op="cut")                                          # clear of the worm
    out.append(n)
    w = part("snap_ring", DARK, "bought")                                                   # round wire, no lugs: the dog passes inside it
    ring(w, 98.25, 98.25 + SNAP_D, BORE + SNAP_D, BORE - SNAP_D)
    out.append(w)
    p = part("station_board", "#1f6b3a", "bought")
    ring(p, 114.5, 116.1, 56, 24)
    for k in range(8):
        p.box(np.array(polar(20, 45 * k, 113.2)) - [2, 1.5, 0], np.array(polar(20, 45 * k, 114.6)) + [2, 1.5, 0])
    out.append(p)
    return out


def worm_and_motor():
    ex = (1, 0, 0)
    zc = W["z"]
    out = []
    w = part("worm", STEEL)
    w.cyl([-18, Y_W, zc], ex, W["d1"] + 3, 36)
    w.cyl([-40, Y_W, zc], ex, 6, 65)
    out.append(w)
    for k, x in enumerate((-22.0, 19.0)):
        b = part(f"worm_bearing_{k + 1}", DARK, "bought")
        b.cyl([x, Y_W, zc], ex, 19, 6 if k else 4), b.cyl([x - 1, Y_W, zc], ex, 6.02, 8, op="cut")
        out.append(b)
    a, b_ = PULLEY_X
    dia = lambda z: BT["pitch"] * z / math.pi - 0.76                                      # outside of an HTD 3M pulley
    for name, z, y, x, bore, col in (("pulley_worm", BT["z2"], Y_W, zc, 6.02, ALU), ("pulley_motor", BT["z1"], Y_M, Z_M, 5.02, STEEL)):
        g = part(name, col)
        g.cyl([a, y, x], ex, dia(z), b_ - a)
        for k in range(z):
            q = 2 * math.pi * k / z
            g.cyl([a - 1, y + math.cos(q) * dia(z) / 2, x + math.sin(q) * dia(z) / 2], ex, 1.8, b_ - a + 2, op="cut")
        g.cyl([a - 1, y, x], ex, bore, 20, op="cut")
        out.append(g)
    b = part("timing_belt", BLACK, "bought")
    r1, r2 = dia(BT["z1"]) / 2 + .02, dia(BT["z2"]) / 2 + .02
    A, B = np.array([Y_M, Z_M]), np.array([Y_W, zc])
    loop = lambda o: belt_loop(A, r1 + o, B, r2 + o)
    b.prism([a + .5, 0, 0], [0, 1, 0], [0, 0, 1], loop(1.7), BT["b"])
    b.prism([a - .5, 0, 0], [0, 1, 0], [0, 0, 1], loop(0.0), BT["b"] + 2, op="cut")
    out.append(b)
    m = part("turret_motor", BLACK, "bought")
    x0, x1 = MOTOR_X
    m.box([x0, Y_M - 21, Z_M - 21], [x1, Y_M + 21, Z_M + 21])
    m.cyl([x0 - 2, Y_M, Z_M], ex, 22, 3), m.cyl([x0 - 24, Y_M, Z_M], ex, 5, 25)
    out.append(m)
    q = part("motor_plate", STEEL)                          # folded 3 mm sheet, slotted to tension the belt
    q.box([x0 - 3.05, BOX + 1.85, Z_M - 21], [x0 - .05, Y_M + 21, Z_M + 21])
    q.box([x0 - 3.05, BOX + .02, Z_M - 21], [x1, BOX + 1.9, Z_R - 1])
    q.cyl([x0 - 5, Y_M, Z_M], ex, 22.4, 10, op="cut")
    out.append(q)
    return out


def belt_loop(A, ra, B, rb, n=24):
    """Outline of a belt around two circles: convex hull of both, as points."""
    d = B - A
    L = np.linalg.norm(d)
    base, g = math.atan2(d[1], d[0]), math.acos((ra - rb) / L)
    arc = lambda c, r, q0, q1: [tuple(c + r / math.cos((q1 - q0) / n / 2) * np.array([math.cos(q), math.sin(q)])) for q in np.linspace(q0, q1, n + 1)]
    return arc(A, ra, base + g, base + 2 * math.pi - g) + arc(B, rb, base - g, base + g)


def cover(opacity=1.0):
    c = part("turret_cover", GREEN, opacity=opacity)
    (x0, x1), (y0, y1), (z0, z1), t = COVER["x"], COVER["y"], COVER["z"], COVER["t"]
    c.box([x0, y0 + .02, z0], [x1, y1, z1])
    c.box([x0 + t, y0 - 1, z0 + t], [x1 - t, y1 - t, z1 - t], op="cut")
    c.box([x1 - t, y0 + .02, z0], [COVER["lip"][0], y0 + .02 + t, COVER["lip"][1]])
    c.box([x0, COVER["skirt"][0], z0], [x0 + t, y0 + 1, COVER["skirt"][1]])                 # beside the belt pocket of the housing
    c.box([x0 + t, y0 + .02, Z_R + 14.2], [x1 - t, y0 + t, z1 - t])                        # floor behind the housing
    (xa, xb), (ya, yb), (za, zb) = WIRE_BOX["x"], WIRE_BOX["y"], WIRE_BOX["z"]
    c.box([xa, ya, za], [xb, yb, zb])
    c.box([x1 - 1, y0 + 2, za], [xa + 1, yb, z1])                                           # neck to the motor cover
    c.box([x1 - 2 - t, y0 + 2 + t, za + t], [xa + t + 1, yb - t, z1 - t], op="cut")
    c.box([xa + t, ya + t, za + t], [xb - t, yb - t, zb - t], op="cut")
    for q in CB["start"]:
        c.cyl([xb - 3, q[1], q[2]], [1, 0, 0], 12, 4, op="cut")
    return c


def cable(name, color, k, x_tip):
    """A cable as SolidCraft lays it: fixed length, held along the gland axis at one end and in the clamp at the other. x_tip: X of the tool tip."""
    c = part(name, color, "bought")
    a, b = CB["start"][k], list(CB["end"][k])
    b[0] -= x_tip + P["tip_r"]
    hold = [{"occurrence": 0, "point": a, "direction": [1, 0, 0]}, {"occurrence": 0, "point": b, "direction": [-1, 0, 0]}]
    c.raw("route.create", {"name": "@BODY@_route", "od": CB["od"], "cut_length": CB["len"], "anchors": hold})
    c.raw("route.body", {"route": "@BODY@_route", "body_name": "@BODY@"})
    return c


def cables(x_tip=CB["tip_x"][1]):
    out = [cable("cable_motor", "#d8761c", 0, x_tip), cable("cable_sensor", "#4a7fc1", 1, x_tip)]
    for name, (_, y, z) in zip(("cable_gland_motor", "cable_gland_sensor"), CB["start"]):
        g = part(name, BLACK, "bought")
        ex, x = (1, 0, 0), WIRE_BOX["x"][1]
        g.cyl([x + .02, y, z], ex, 14.5, 5), g.cyl([x + 4.9, y, z], ex, 13.5, 7), g.cyl([x - 5, y, z], ex, 11.9, 6), g.cyl([x - 6, y, z], ex, 6.2, 40, op="cut")
        out.append(g)
    return out


# ---- the standard tool set (params/tools.yaml, tools/model.py) --------------------------------------------
def tip(t):
    """(radius from the index axis, z) of the cutting corner of tool t in its station."""
    q = toolset.tool(t)
    if q["kind"] in OUTSIDE:
        return P["tip_r"], SL["floor_z"] - q["f"]
    h = toolset.spec()["holding"]
    front = h["chuck"]["nose_l"] if q["kind"] == "drill" else h["sleeve"]["collar_l"]      # what stands between disc face and `out`
    return D["bore_r"] - q.get("f", 0.0), D["z"][0] - front - q["out"]


OUTSIDE = ("turning", "parting", "threading")
STATIONS = toolset.spec()["stations"]


def tool_place(t, station):
    """Matrix from the tool frame of params/tools.yaml to the turret. station 0 is at the work."""
    u, v = station_axes(station)
    r, z = tip(t)
    if toolset.tool(t)["kind"] in OUTSIDE:
        R = np.column_stack([[0, 0, 1], u, v])
    else:
        R = np.column_stack([u, [0, 0, -1], v])
    return mat(R, u * r + np.array([0, 0, z]))


def standard_tools(swap=None):
    """[(name, part, matrix)] of the whole set; tool_1 .. tool_8 are the holders by station, free stations left out. swap: id of a swap part, in the place of its tool."""
    out = []
    for k, t in enumerate(STATIONS):
        if t is None:
            continue
        if swap and toolset.tool(swap)["t"] == t:
            t = swap
        for n, p in toolset.tool_parts(t):
            out.append((f"tool_{k + 1}" if n in ("Holder", "Drill") else f"tool_{k + 1}_{n.lower()}", p, tool_place(t, k)))
    return out


# ---- the tool change --------------------------------------------------------------------------------------
def state(phase, steps=1):
    """(lift of the disc, turn of the disc, turn of the worm wheel against the housing), mm and deg.
    Thread and dog tie them together: d(lift) = (wheel - disc) x pitch / 360."""
    p = SH["thread"]["p"]
    s = calc.spring_travel()
    free = (P["lift"] + s) / p * 360
    t = steps * 45.0
    return {"locked": (0.0, 0.0, 0.0), "loose": (0.0, 0.0, s / p * 360), "lifted": (P["lift"], 0.0, free),
            "turning": (P["lift"], t / 2 if steps > 1 else 22.5, free + (t / 2 if steps > 1 else 22.5)), "turned": (P["lift"], t, free + t),
            "lowered": (0.0, t, s / p * 360 + t), "clamped": (0.0, t, t)}[phase]


PHASES = ("locked", "loose", "lifted", "turning", "turned", "lowered", "clamped")


def dog_gap():
    """Angle the wheel may turn against the shaft between both sides of the dog."""
    return 360 - DOG_DEG - math.degrees(2 * math.asin(2.5 / PIN_R))


def groups(opacity=1.0, x_tip=CB["tip_x"][1]):
    turning = [disc(), roller_ring(), *rollers(), shaft(), *dog()]
    for i in (0, 2, 4, 6):
        turning += wedge(i)
    for i in (1, 3, 5, 7):
        turning += set_screws(i)
    fixed = [groove_ring(), housing(opacity), *fixed_small(), *seals(), *bearings(), *worm_and_motor(), cover(opacity), *cables(x_tip)]
    return turning, [wheel()], fixed


def scene(phase="locked", steps=1, opacity=1.0, at=(0, 0, 0), x_tip=CB["tip_x"][1]):
    """List of (name, part, matrix, group) for intuilathe.scene."""
    lift, turn, wh = state(phase, steps)
    turning, wheels, fixed = groups(opacity, x_tip)
    o = mat(None, at)
    # the disc turns so that station 2 follows station 1 at the work: negative about +z
    T = compose(o, mat(rotz(-turn), (0, 0, -lift)))
    lock = state("lifted")[2] + DOG_DEG / 2 + math.degrees(math.asin(2.5 / PIN_R)) + 0.2      # the pin meets the dog when the disc is up
    Wm = compose(o, mat(rotz(lock - wh)))
    return ([(p.name, p, T, "turning") for p in turning] + [(n, p, compose(T, A), "turning") for n, p, A in standard_tools()] + [(p.name, p, Wm, "wheel") for p in wheels] + [(p.name, p, o, "fixed") for p in fixed])


WHOLE = ("shaft", "worm", "turret_motor", "pulley", "timing", "roller_1", "ball_", "cable", "tool", "insert", "wedge", "set_", "foot_", "dog", "magnet", "sleeve")


def cut_open(parts):
    """The half of housing, disc and rings towards the work taken away; shafts and screws stay whole."""
    out = []
    for n, p, M, g in parts:
        if n.startswith(("tool_1", "tool_2", "set_screw_2", "wedge_1", "wedge_screw_1", "turret_cover", "roller_2", "roller_3", "cover_spacer")):
            continue
        if not n.startswith(WHOLE):
            R = np.asarray(M)[:, :3].T
            p.prism([0, 0, -20], list(R @ [1, 0, 0]), list(R @ [0, 1, 0]), [(-120, -120), (-.01, -120), (-.01, 120), (-120, 120)], 300, op="cut")
        out.append((n, p, M, g))
    return out


# distance along z from the assembled place, for the picture of the parts one behind the other
APART = [(("tool", "insert", "sleeve"), -230), (("wedge", "set_"), -170), (("shaft",), -330), (("turret_disc",), -105), (("roller_ring", "ring_bolts", "roller_1", "roller_2", "roller_3"), -40),
         (("groove_ring", "o_ring"), 10), (("bush",), 30), (("ball_",), 75), (("turret_body", "foot_"), 75), (("disc_spring",), 165), (("thrust",), 185), (("worm_wheel",), 215), (("bearing_61808",), 250),
         (("bearing_seat", "snap"), 275), (("dog", "magnet"), 300), (("station",), 330), (("rear_cover", "cover_sp"), 345)]


def apart(parts):
    out = []
    for n, p, M, g in parts:
        if n.startswith(("cable", "turret_cover")):
            continue
        dz = next((d for k, d in APART if n.startswith(k)), 75)
        dy = 95 if n.startswith(("worm_b", "pulley", "timing", "turret_motor", "motor_plate")) or n == "worm" else 0
        out.append((n, p, compose(mat(None, (0, dy, dz)), M), g))
    return out


CAMS = {"front": dict(target=[40, 0, 0], yaw=0.75, pitch=0.3, distance=330, fov=0),
        "back": dict(target=[80, 0, 0], yaw=-0.9, pitch=0.3, distance=380, fov=0),
        "cut": dict(target=[52, 0, 12], yaw=0.3, pitch=0.2, distance=290, fov=0),
        "apart": dict(target=[60, 0, 30], yaw=0.5, pitch=0.35, distance=800, fov=0)}


def picture(name, parts, cam, slant=45.0, w=1600, h=1100, folder=HERE):
    from intuilathe.sclib import snapshot
    S.OUT.mkdir(exist_ok=True)
    f = S.OUT / f"turret_{name}.json"
    f.write_text(json.dumps({"commands": S.scene_cmds(parts, slant)}))
    return snapshot(str(f), str(folder / f"{name}.png"), w, h, camera=CAMS[cam] if isinstance(cam, str) else cam)


INSIDE = ("turret_body", "turret_cover", "rear_cover", "cover_spacer", "cable", "foot_")


def pictures(only=()):
    jobs = {"turret": lambda: picture("turret", scene(), "front"), "turret_back": lambda: picture("turret_back", scene(), "back"),
            "inside": lambda: picture("inside", [q for q in scene() if not q[0].startswith(INSIDE)], "front"),
            "section": lambda: picture("section", cut_open(scene()), "cut", 0.0), "section_lifted": lambda: picture("section_lifted", cut_open(scene("lifted")), "cut", 0.0),
            "apart": lambda: picture("apart", apart(scene()), "apart", 0.0, 2200, 1000)}
    with ThreadPoolExecutor(3) as ex:
        list(ex.map(lambda k: jobs[k](), only or jobs))


# contacts that are meant to be: threads, tooth meshes, and the ball that its spring pushes back while the disc turns
MEANT = {frozenset(q) for q in (("shaft", "worm_wheel"), ("worm", "worm_wheel"), ("shaft", "ball_plunger_1"), ("shaft", "ball_plunger_2"))}


def fit():
    """Every phase of a tool change: {phase: unintended overlaps}."""
    from .meshfit import meshes, overlaps
    solids = meshes(scene())
    one_tool = lambda a, b: a.startswith("tool_") and a.split("_")[:2] == b.split("_")[:2]      # inside a tool: checked by tools/
    return {ph: [b for b in overlaps(scene(ph), solids) if frozenset(b[:2]) not in MEANT and not one_tool(*b[:2])] for ph in PHASES}


def masses():
    """kg by group from the volumes. Aluminium: housing, belt wheels. Bronze: worm wheel, bush. Motor as in the params."""
    from .meshfit import meshes
    parts = scene()
    vol = {n: s.volume() for n, s in meshes(parts).items()}
    out = {"disc side": 0.0, "body side": 0.0, "tools": 0.0}
    for n, _, _, g in parts:
        rho = 2.70 if n in ("turret_body", "pulley_worm", "pulley_motor") or n.startswith("cover_spacer") else 8.8 if n in ("worm_wheel", "bush") else \
            1.5 if n.startswith(("cable", "timing", "station_board")) else 7.85
        kg = P["motor"]["mass"] if n == "turret_motor" else vol[n] * rho * 1e-6
        out["tools" if n.startswith("tool_") else "disc side" if g == "turning" else "body side"] += kg
    return {k: round(v, 2) for k, v in out.items()} | {"total": round(sum(out.values()), 2)}


if __name__ == "__main__":
    if "mass" in sys.argv:
        kg = masses()
        print(kg)
        (HERE / "mass.json").write_text(json.dumps(kg) + "\n")
    if "fit" in sys.argv:
        for ph, bad in fit().items():
            print(f"{ph:9s} overlaps: {bad or 'none'}")
    if "render" in sys.argv:
        pictures([a for a in sys.argv[1:] if a not in ("fit", "render", "mass")])
