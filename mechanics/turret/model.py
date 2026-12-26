"""The turret as solid bodies in SolidCraft, every part of it, in any phase of a tool change.

python3 -m turret.model [fit] [play] [mass] [render]   checks all phases for overlaps, that parts under load meet, weighs, writes the renders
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
B = load("turret_parts")                       # exact types and sizes of the bought parts
D, SL, C, SH, W, BT, HM, CB, OR = (P[k] for k in ("disc", "slot", "coupling", "shaft", "worm", "belt", "holder_max", "cables", "seal"))
HERE = Path(__file__).parent
ZX = (0, 0, 1)
STEEL, ALU, DARK, BRONZE, BLACK, GREEN, CREAM, RED, BLUE = ("#b8bec5", "#d9dde0", "#5b646c", "#c39a4a", "#23272a", "#68825b", "#dcd9cc", "#b3392f", "#3b6ea5")

BOX = 48.0                                     # half width of the housing
Z_H, Z_R, Z_FOOT = 46.0, 114.0, 130.0          # housing front, rear face of the bored part, end of the mounting rails
FOOT_BOLTS = [(x, z) for x in (-40.0, 40.0) for z in (60.0, 122.0)]
WHEEL = {"z": (71.0, 98.0), "od": B["worm_wheel"]["od"], "hub": 40.0}
Y_W = W["a"]                                   # worm axis above the index axis
Y_M, Z_M = Y_W + BT["dy"], W["z"] + BT["dz"]   # motor axis
MOTOR_X = (-22.0, -22.0 + B["motor"]["length"])
BELT_X = -40.7                                 # middle of the belt
WORM_X = -17.0                                 # left end of the worm's thread; hub to the right
WORM_END = 35.0                                # open end of the worm housing
BORE = 68.0                                    # housing bore around the wheel
COVER = {"x": (-49.52, 41.0), "y": (48.0, 94.0), "z": (52.0, 144.0), "t": 1.5, "skirt": (14.0, 114.0), "lip": (48.0, 69.0)}      # covers the holes above the front foot bolts, the right one with a lip; the skirt closes the belt pocket
WIRE_BOX = {"x": (49.0, 68.5), "y": (22.0, 65.0), "z": (126.0, 160.0)}      # beside the housing, behind its rear face; glands in its +x wall
DOG_DEG, PIN_R, DOG_R = 24.0, 17.4, 25.0      # the dog passes inside the lugs of the snap ring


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
    w, l, e = SL["wall_r"], SL["lug_r"], SL["lug_v"]
    for i in range(0, 8, 2):                                                       # a lug behind the shank backs it out to lug_r; the blade needs the room for parting
        u, v = station_axes(i)
        if i not in SL["deep"]:
            d.prism([0, 0, zf], list(u), list(v), [(f, e), (l, e), (l, 0), (f, 0)], SL["lug_z"] - zf)
            d.cyl(list(u * SL["quill_at"] + [0, 0, zf]), ZX, SL["quill_d"], SL["lug_z"] - zf + 1, op="cut")          # the quill of the tailstock passes here
    for i in range(0, 8, 2):
        u, v = station_axes(i)
        d.prism([0, 0, z0 - 1], list(u), list(v), [(f, -60), (l + 5, -60), (l + 5, 60), (f, 60)], zf - z0 + 1, op="cut")     # only in front of the slot floor
        if i not in SL["deep"]:                                                    # wall beside the shank; not in the slot for heads that are deeper than their shank
            d.prism([0, 0, z0], list(u), list(v), [(f - 1, e), (w, e), (w, -SL["h"]), (f - 1, -SL["h"])], zf - z0 + .1)
        d.prism([0, 0, z0 - 1], list(u), list(v), [(SL["r_in"], -SL["h"]), (f + 1, -SL["h"]), (f + 1, 0), (SL["r_in"], 0)], zf - z0 + 1, op="cut")
        a, b = SL["wedge_r"]
        d.prism([0, 0, z0 - 1], list(u), list(v), [(a - .5, -1), (b + .5, -1), (b + .5, wedge_far(z0)), (a - .5, wedge_far(z0))], 13, op="cut")
        q0, q1 = SL["head_v"] if i in SL["deep"] else (-SL["h"], SL["head_v"][1])
        d.prism([0, 0, z0 - 1], list(u), list(v), [(SL["head_r"], q0), (f + 1, q0), (f + 1, q1), (SL["head_r"], q1)], zf - z0 + 1, op="cut")
        d.hole(list(u * SL["screw_r"] + v * 6.5 + [0, 0, 20]), ZX, 6.0, 16)
    for i in range(1, 8, 2):
        u, v = station_axes(i)
        d.cyl(list(u * D["bore_r"] + [0, 0, z0 - 1]), ZX, D["bore_d"], z1 - z0 + 2, op="cut")
        for z in SET_Z:
            d.cyl(list(u * (D["bore_r"] + 5) + [0, 0, z]), u, 8.0, 20, op="cut")
    for q in RING_BOLTS:
        d.hole(polar(38, q, D["pocket_z"]), [0, 0, -1], 5.0, 9.0)
    for q in SHAFT_BOLTS:
        d.cyl(polar(20, q, SH["head_z"]), ZX, 4.5, 12, op="cut")
    return d


SET_Z = (16.0, 30.0)
SHAFT_BOLTS = (45, 135, 225, 315)              # 4 x M4 x 14 countersunk: shaft head, through the disc, into the roller ring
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
    for q in SHAFT_BOLTS:
        r.cyl(polar(20, q, a - 1), ZX, 4.0, 12, op="cut")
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
    c = part("shaft_screws", BLACK, "bought")
    for q in SHAFT_BOLTS:
        c.cone(polar(20, q, SH["head_z"] + .3), ZX, 8.4, 3.9, 2.3), c.cyl(polar(20, q, SH["head_z"] + 2.5), ZX, 3.9, 11.8)
    return out + [b, c]


def shaft():
    s = part("shaft", STEEL)
    z = SH["head_z"]
    s.cyl([0, 0, z], ZX, SH["head_d"], 6)
    s.cyl([0, 0, z + 5], ZX, SH["d"], 70 - z - 5)
    s.cyl([0, 0, 69], ZX, SH["thread"]["d"], 32)
    s.cyl([0, 0, 100], ZX, 16, SH["end_z"] - 100)
    for q in SHAFT_BOLTS:
        s.cyl(polar(20, q, z - 1), ZX, 4.5, 10, op="cut"), s.cone(polar(20, q, z), ZX, 9.4, 4.4, 2.5, op="cut")
    s.cyl([0, -20, DOG_PIN_Z], [0, 1, 0], 3, 40, op="cut")
    a, b = DETENT_Z
    for k in range(8):                                     # flutes for the ball plungers, long enough for the lift
        d = SH["d"] / 2 + 1 - FLUTE_R
        s.prism(polar(FLUTE_R, 45 * k, a - 3), polar(1, 45 * k), polar(1, 45 * k + 90), [(0, 0), (d, d), (d, -d)], b - a + P["lift"] + 6, op="cut")
    return s


DETENT_Z = (56.4, 58.4)
DOG_PIN_Z = 104.2
PLATE_T = 1.5                                  # sheet of the motor plate
PLATE_SCREWS = ((-16.0, 102.5), (-16.0, 110.0), (20.0, 102.5), (20.0, 110.0))
PLUNGER_R = SH["d"] / 2 + .2                   # front face of the ball plungers
BALL_R = PLUNGER_R - B["plunger"]["stroke"] + B["plunger"]["ball"] / 2 + P["detent"]["press"]      # centre of the ball in a flute, pushed back by `press`
FLUTE_R = BALL_R - B["plunger"]["ball"] / math.sqrt(2)                                             # bottom of the 90 deg flute it lies in


def dog():
    """Driver on the shaft end: the pin of the worm wheel meets it when the disc is lifted, then the disc turns."""
    d = part("dog", DARK)
    ring(d, 101.2, 107.2, 28, 16)
    a = math.radians(DOG_DEG / 2)
    pts = [(12 * math.cos(q), 12 * math.sin(q)) for q in (-a, a)] + [(DOG_R * math.cos(q), DOG_R * math.sin(q)) for q in (a, -a)]
    d.prism([0, 0, 101.2], [1, 0, 0], [0, 1, 0], pts, 6)
    d.cyl([0, -20, DOG_PIN_Z], [0, 1, 0], 3, 40, op="cut")
    p = part("dog_pin", DARK, "bought")                                                    # spring pin 3 x 26 through dog and shaft
    p.cyl([0, -13, DOG_PIN_Z], [0, 1, 0], 2.98, 26)
    m = part("magnet", RED, "bought")
    m.cyl(polar(20, 0, 107.2), ZX, 8, 3)
    return [d, m, p]


# ---- worm wheel: turns, does not move along z -----------------------------------------------------
def wheel(ring=True):
    """Bronze hub with the bought wheel pressed on; `ring` False: the hub alone, for its drawing."""
    w = part("worm_wheel" if ring else "wheel_hub", BRONZE)
    z0, z1 = WHEEL["z"]
    zc = W["z"]
    w.cyl([0, 0, z0], ZX, WHEEL["hub"], z1 - z0)
    face = B["worm_wheel"]["face"]
    if ring:
        w.cyl([0, 0, zc - face / 2], ZX, WHEEL["od"], face)
    n, r = W["z2"], WHEEL["od"] / 2
    for k in range(n if ring else 0):                      # tooth spaces, straight; the real wheel is hobbed
        c = polar(r - 1.2, 360 / n * (k + .5))
        w.cyl([c[0], c[1], zc - face / 2 - 1], ZX, 2.6, face + 2, op="cut")
    w.cyl([0, 0, z0], ZX, FLANGE_D, zc - face / 2 - z0)                    # flange: carries the clamp force into the thrust bearing, and the wheel is pressed against it from behind
    w.cyl([0, 0, 66.6], ZX, WHEEL["hub"], 5)                    # carries the thrust bearing
    w.cyl([0, 0, 65], ZX, SH["d"] + 1, 5.2, op="cut")
    w.cyl([0, 0, 60], ZX, SH["thread"]["d"] + 0.05, z1 - 58, op="cut")      # last, so that it goes through everything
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
    T = B["thrust"]
    z = 71 - T["cage"] - 2 * T["washer"] + .01                                             # the spring sits 0.01 deeper than drawn
    for name, a_, b_ in (("thrust_washer_1", 0, T["washer"]), ("thrust_bearing", T["washer"], T["washer"] + T["cage"]), ("thrust_washer_2", T["washer"] + T["cage"], T["cage"] + 2 * T["washer"])):
        ring(t := part(name, DARK if name == "thrust_bearing" else STEEL, "bought"), z + a_ + .005, z + b_ - .015, T["D"], T["d"] + .02)
        out.append(t)
    Q = B["bearing"]
    b = part("wheel_spacer", STEEL)                                                         # between wheel and bearing, takes the push while the disc is lifted
    e = W["z"] + B["worm_wheel"]["face"] / 2
    ring(b, e, BEARING_Z, 45, 40.02)
    out.append(b)
    b = part("bearing_61808", DARK, "bought")
    ring(b, BEARING_Z, BEARING_Z + Q["B"], Q["D"], Q["d"] + .02)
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
        r.prism(polar(C["roller_r"][0] - 2, q, z0), t, ZX, [(-w - .5, -.5), (w + .5, -.5), (0, h)], 25, op="cut")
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
    h.box([POCKET_X, b - 1, 64], [WORM_END, Y_W + 19, 98.6])                              # worm housing
    h.box([26.5, b - 1, 63.5], [WORM_END, Y_W + 19, 101])                                 # its open end, thicker around the groove of the ring
    h.cyl([0, 0, Z_H - 1], ZX, C["ring"]["od"], C["ring"]["z1"] - Z_H + 1, op="cut")        # spigot of the grooved ring, which stands on its floor
    h.cyl([0, 0, Z_H], ZX, SH["d"] + 0.4, 40, op="cut")
    h.cyl([0, 0, 61.6], ZX, BORE, 60, op="cut")
    h.cyl([0, 0, SNAP_Z], ZX, B["ring_housing"]["groove"], B["ring_housing"]["m"], op="cut")
    q, g, ex, at = B["worm_bearings"], B["ring_worm"], [1, 0, 0], lambda x: [x, Y_W, W["z"]]
    xb = worm_x()
    h.cyl(at(WORM_X - B["worm_washers"]["B"]), ex, g["bore"], 60, op="cut")                 # worm; goes in from the open end
    h.cyl(at(xb["left"]), ex, q["D"] + .02, 60, op="cut")                                 # seat of the left bearing
    h.cyl(at(POCKET_X - 1), ex, 17, 20, op="cut")
    h.cyl(at(xb["ring"]), ex, g["groove"], g["m"], op="cut")
    h.box([-48.5, 25, 57], [POCKET_X, 70, 116], op="cut")                                # belt pulley with its hub
    h.box([-48.5, 17, 57], [-33.4, 70, 116], op="cut")                                    # the belt around it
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
    for x, z in PLATE_SCREWS:
        h.hole([x, b, z], [0, -1, 0], 3.0, 8)
        h.cone([x, b - .4, z], [0, 1, 0], 3.2, 4.2, .45, op="cut")
    return h


POCKET_X = -28.5                               # floor of the belt pocket
FLANGE_D = 56.0                                # flange of the wheel hub; passes 1.8 mm under the worm
SNAP_Z, BEARING_Z, REAR_T = 98.2, 89.5, 1.5                     # groove of the snap ring; sheet of the rear cover


def worm_x():
    """x of the parts on the worm shaft, one against the other from the left bearing on."""
    a, w, q = B["worm"], B["worm_washers"]["B"], B["worm_bearings"]["B"]
    hub = WORM_X + a["face"] + a["hub"][1]
    return {"left": WORM_X - w - q, "washer_1": WORM_X - w, "hub": WORM_X + a["face"], "washer_2": hub, "right": hub + w, "ring": hub + w + q + CARRIER_LIP}


CARRIER_LIP, BOARD_T = 1.5, 1.6
REAR_BOLTS = ((46.0, 45), (46.0, 135), (46.0, 225), (46.0, 315))


def bearing_seat():
    n = part("bearing_seat", STEEL)
    ring(n, BEARING_Z, SNAP_Z, BORE - .05, 47)                                              # its lip behind the bearing takes the push while the disc is lifted
    n.cyl([0, 0, BEARING_Z - 1], ZX, B["bearing"]["D"] + .02, B["bearing"]["B"] + 1, op="cut")
    n.box([-40, 30.5, 85], [40, 40, 99], op="cut")                                          # clear of the worm
    return n


def fixed_small():
    out = []
    b = part("groove_ring_bolts", BLACK, "bought")
    for q in (22.5, 112.5, 202.5, 292.5):
        b.cyl(polar(24, q, C["face_z"] + 1), ZX, 8.5, 5), b.cyl(polar(24, q, C["face_z"] + 5.5), ZX, 4.1, 21)
    out.append(b)
    b = part("bush", BRONZE, "bought")
    ring(b, 33, 33 + B["bush"]["B"], C["ring"]["id"] - .02, SH["d"] + .02)
    out.append(b)
    for k, s in enumerate((-1, 1)):
        d = part(f"ball_plunger_{k + 1}", DARK, "bought")
        q = B["plunger"]
        d.cyl([s * PLUNGER_R, 0, 57.4], [s, 0, 0], q["d"] - .1, q["length"])
        d.sphere([s * BALL_R, 0, 57.4], q["ball"] / 2)
        d.cyl([s * (PLUNGER_R + q["length"] - 4), 0, 57.4], [s, 0, 0], 4, 5, op="cut")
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
    c.box([-BOX - 1, BOX - 4, za - 1], [-33, BOX + 1, za + 7], op="cut")                    # the belt passes this corner, inside the motor cover
    for q in REAR_BOLTS[:2]:
        c.cyl(polar(*q, Z_R + 5), ZX, 4.5, 20, op="cut")
    for x, z in FOOT_BOLTS:
        if z > Z_R:                                                                       # open slots: the cover slides over the bolt heads from behind, after the turret is screwed down
            c.box([x - 7.6, y0 - 1, za - 1], [x + 7.6, y0 + 7, z + 7.6], op="cut")
    out.append(c)
    for k, q in enumerate(REAR_BOLTS[:2]):
        ring(e := part(f"cover_spacer_{k + 1}", ALU, "bought"), za + BOARD_T + .02, zb - t - .02, 7, 4.3, polar(*q)[:2])
        out.append(e)
    out.append(bearing_seat())
    q = B["ring_housing"]
    w = part("snap_ring", DARK, "bought")                                                   # its lugs leave a circle of `clear`; the dog passes inside
    ring(w, SNAP_Z + .1, SNAP_Z + .1 + q["s"], q["groove"] - .1, q["groove"] - 2 * q["b"])
    for k in (-1, 1):
        w.box(*np.sort([[k * 4.0, -q["groove"] / 2 + q["b"] + .5, SNAP_Z + .1], [k * 11.0, -math.sqrt((q["clear"] / 2 + .3) ** 2 - 16), SNAP_Z + .1 + q["s"]]], axis=0).tolist())
    w.cyl([0, 0, SNAP_Z - 1], ZX, q["clear"] + .1, 5, op="cut")
    w.box([-4, -40, SNAP_Z - 1], [4, -20, SNAP_Z + 4], op="cut")
    out.append(w)
    p = part("station_board", "#1f6b3a", "bought")                                          # lies on the rear face, held by two ears under the spacers of the cover
    p.cyl([0, 0, Z_R + .02], ZX, 74, BOARD_T)
    for q in REAR_BOLTS[:2]:
        p.prism([0, 0, Z_R + .02], polar(1, q[1]), polar(1, q[1] + 90), [(30, -6), (51, -6), (51, 6), (30, 6)], BOARD_T)
        p.cyl(polar(*q, Z_R - 1), ZX, 4.5, 5, op="cut")
    p.cyl([0, 0, Z_R - 1], ZX, 24, 5, op="cut")
    p.box([-40, -40, Z_R - 1], [40, -30, Z_R + 3], op="cut")                                 # inside the cover, clear of the mounting rails
    for k in range(8):
        p.box(np.array(polar(20, 45 * k, 113.2)) - [2, 1.5, 0], np.array(polar(20, 45 * k, Z_R + .1)) + [2, 1.5, 0])
    out.append(p)
    return out


def pulley(name, q, y, z, x0, bore):
    """HTD 3M pulley: toothed rim from x0 on, hub towards +x, flanges at both ends of the rim if the type has them."""
    ex = (1, 0, 0)
    g = part(name, ALU, "bought")
    fl = 1.0 if "flange" in q else 0.0
    end = x0 - fl + q["length"] - q.get("cut_hub", 0.0)
    g.cyl([x0, y, z], ex, q["od"], q["rim"])
    n = q["teeth"]
    for k in range(n):
        c = 2 * math.pi * k / n
        g.cyl([x0 - 1, y + math.cos(c) * q["od"] / 2, z + math.sin(c) * q["od"] / 2], ex, 1.8, q["rim"] + 2, op="cut")
    g.cyl([x0 + q["rim"] - .01, y, z], ex, q["hub"], end - x0 - q["rim"] + .01)
    if fl:
        g.cyl([x0 - fl, y, z], ex, q["flange"], fl), g.cyl([x0 + q["rim"], y, z], ex, q["flange"], fl)
    g.cyl([x0 - 3, y, z], ex, bore + .02, 40, op="cut")
    return g


def worm_and_motor():
    ex = (1, 0, 0)
    zc = W["z"]
    out = []
    at = lambda x: [x, Y_W, zc]
    X, A, q = worm_x(), B["worm"], B["worm_bearings"]
    w = part("worm", STEEL, "bought")
    w.cyl(at(WORM_X), ex, A["od"], A["face"]), w.cyl(at(X["hub"] - .01), ex, A["hub"][0], A["hub"][1])
    w.cyl(at(WORM_X - 1), ex, A["bore"] + .02, 60, op="cut")
    w.cyl([X["hub"] + 5, Y_W - 15, zc], [0, 1, 0], 3, 30, op="cut")
    out.append(w)
    w = part("worm_shaft", STEEL)                                                         # ground bar 8 h6, cut to length, one cross hole
    w.cyl(at(BELT_X - 6.5), ex, A["bore"], X["right"] + q["B"] - BELT_X + 6.5)
    w.cyl([X["hub"] + 5, Y_W - 15, zc], [0, 1, 0], 3, 30, op="cut")
    out.append(w)
    w = part("worm_pin", DARK, "bought")                                                  # 3 x 20
    w.cyl([X["hub"] + 5, Y_W - 9.7, zc], [0, 1, 0], 2.98, 19.4)
    out.append(w)
    for k, x in enumerate((X["left"], X["right"])):
        b = part(f"worm_bearing_{k + 1}", DARK, "bought")
        b.cyl(at(x), ex, q["D"], q["B"]), b.cyl(at(x - 1), ex, q["d"] + .02, 12, op="cut")
        out.append(b)
        v = B["worm_washers"]
        b = part(f"worm_washer_{k + 1}", STEEL, "bought")
        b.cyl(at(X[f"washer_{k + 1}"]), ex, v["D"], v["B"]), b.cyl(at(x - 20), ex, v["d"] + .02, 40, op="cut")
        out.append(b)
    g = B["ring_worm"]
    b = part("worm_carrier", ALU)                                                         # holds the right bearing; the worm goes in through its hole
    b.cyl(at(X["right"] + .5), ex, g["bore"] - .02, q["B"] + CARRIER_LIP - .5)
    b.cyl(at(X["right"] - 1), ex, q["D"] + .02, q["B"] + 1, op="cut"), b.cyl(at(X["right"]), ex, 17, 20, op="cut")
    out.append(b)
    b = part("worm_ring", DARK, "bought")
    b.cyl(at(X["ring"] + .05), ex, g["groove"] - .1, g["s"]), b.cyl(at(X["ring"] - 1), ex, 24.5, 5, op="cut")
    out.append(b)
    big, small = B["pulley_worm"], B["pulley_motor"]
    a = BELT_X - BT["b"] / 2
    out.append(pulley("pulley_worm", big, Y_W, zc, BELT_X - big["rim"] / 2, A["bore"]))
    out.append(pulley("pulley_motor", small, Y_M, Z_M, BELT_X - small["rim"] / 2, B["motor"]["shaft"][0]))
    dia = lambda z: BT["pitch"] * z / math.pi - 0.76                                      # outside of an HTD 3M pulley
    b = part("timing_belt", BLACK, "bought")
    r1, r2 = dia(BT["z1"]) / 2 + .04, dia(BT["z2"]) / 2 + .04
    m_, w_ = np.array([Y_M, Z_M]), np.array([Y_W, zc])
    loop = lambda o: belt_loop(m_, r1 + o, w_, r2 + o)
    b.prism([a, 0, 0], [0, 1, 0], [0, 0, 1], loop(1.7), BT["b"])
    b.prism([a - 1, 0, 0], [0, 1, 0], [0, 0, 1], loop(0.0), BT["b"] + 2, op="cut")
    out.append(b)
    q = B["motor"]
    x0, x1 = MOTOR_X
    r_, h_ = q["frame"] / 2, q["holes"] / 2
    m = part("turret_motor", BLACK, "bought")
    m.box([x0, Y_M - r_, Z_M - r_], [x1, Y_M + r_, Z_M + r_])
    m.cyl([x0 - q["pilot"][1], Y_M, Z_M], ex, q["pilot"][0], q["pilot"][1] + 1), m.cyl([x0 - q["shaft"][1], Y_M, Z_M], ex, q["shaft"][0], q["shaft"][1] + 1)
    m.box([x0 - q["shaft"][1] - 1, Y_M + q["flat"][0] - q["shaft"][0] / 2, Z_M - 4], [x0 - q["shaft"][1] + q["flat"][1], Y_M + 5, Z_M + 4], op="cut")
    holes = [(Y_M + i * h_, Z_M + k * h_) for i in (-1, 1) for k in (-1, 1)]
    for y, z in holes:
        m.cyl([x0 - 1, y, z], ex, 3.02, 5.5, op="cut")
    out.append(m)
    t = PLATE_T                                                                           # folded sheet; its slots along z tension the belt
    c = part("motor_plate", STEEL, "sheet")
    c.box([x0 - .02 - t, BOX + .02, Z_M - r_], [x0 - .02, Y_M + r_, Z_M + r_])
    c.box([x0 - .02 - t, BOX + .02, Z_M - r_], [x1, BOX + .02 + t, Z_R - 1])
    c.box([x0 - 3, BOX - 1, Z_R - 1], [x0 + 1, BOX + 2, Z_M + 30], op="cut")                 # over the floor of the cover
    for s in (-1, 0, 1):
        c.cyl([x0 - 5, Y_M, Z_M + s], ex, 22.4, 10, op="cut")
        for y, z in holes:
            c.cyl([x0 - 5, y, z + s], ex, 3.4, 10, op="cut")
    b = part("motor_screws", BLACK, "bought")                                              # 4 x M3 x 5
    for y, z in holes:
        b.cyl([x0 - .04 - t - 3, y, z], ex, 5.5, 3), b.cyl([x0 - .05 - t, y, z], ex, 2.98, 5)
    d = part("plate_screws", BLACK, "bought")                                              # 4 x M3 x 8 countersunk, under the motor
    for x, z in PLATE_SCREWS:
        c.cone([x, BOX - .25, z], [0, 1, 0], 2.95, 6.45, 1.8, op="cut")
        d.cyl([x, BOX - 6.6, z], [0, 1, 0], 2.9, 6.5), d.cone([x, BOX - .2, z], [0, 1, 0], 2.9, 6.0, 1.6)
    out += [c, b, d]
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


OUTSIDE = ("turning", "parting", "threading", "stop")
STATIONS = toolset.spec()["stations"]


def station(t):
    """Index of the station of a tool or swap part; one that replaces none stands in the free place."""
    n = toolset.tool(t)["t"]
    return STATIONS.index(n if n in STATIONS else None)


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
        if swap and k == station(swap):
            t = swap
        if t is None:
            continue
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


WHOLE = ("shaft", "worm", "motor_", "plate_", "turret_motor", "pulley", "timing", "roller_1", "ball_", "cable", "tool", "insert", "wedge", "set_", "foot_", "dog", "magnet", "sleeve")


def cut_open(parts):
    """The half of housing, disc and rings towards the work taken away; shafts and screws stay whole."""
    out = []
    for n, p, M, g in parts:
        if n.startswith(("tool_1", "tool_2", "set_screw_2", "wedge_1", "wedge_screw_1", "turret_cover", "roller_2", "roller_3", "cover_spacer")):
            continue
        if n == "worm_wheel" or not n.startswith(WHOLE):
            R = np.asarray(M)[:, :3].T
            p.prism([0, 0, -20], list(R @ [1, 0, 0]), list(R @ [0, 1, 0]), [(-120, -120), (-.01, -120), (-.01, 120), (-120, 120)], 300, op="cut")
        out.append((n, p, M, g))
    return out


# distance along z from the assembled place, for the picture of the parts one behind the other
APART = [(("tool", "insert", "sleeve"), -230), (("wedge", "set_"), -170), (("shaft",), -330), (("turret_disc",), -105), (("roller_ring", "ring_bolts", "roller_1", "roller_2", "roller_3"), -40),
         (("groove_ring", "o_ring"), 10), (("bush",), 30), (("ball_",), 75), (("turret_body", "foot_"), 75), (("disc_spring",), 165), (("thrust",), 185), (("worm_wheel",), 215), (("wheel_spacer",), 240), (("bearing_61808",), 250),
         (("bearing_seat", "snap"), 275), (("dog", "magnet"), 300), (("station",), 330), (("rear_cover", "cover_sp"), 345)]


def apart(parts):
    out = []
    for n, p, M, g in parts:
        if n.startswith(("cable", "turret_cover")):
            continue
        dz = next((d for k, d in APART if n.startswith(k)), 75)
        dy = 95 if n == "worm" or n.startswith(("worm_bearing", "worm_washer", "worm_shaft", "worm_pin", "worm_carrier", "worm_ring", "pulley", "timing", "turret_motor", "motor_", "plate_")) else 0
        out.append((n, p, compose(mat(None, (0, dy, dz)), M), g))
    return out


CAMS = {"front": dict(target=[40, 0, 0], yaw=0.75, pitch=0.3, distance=330, fov=0),
        "back": dict(target=[80, 0, 0], yaw=-0.9, pitch=0.3, distance=380, fov=0),
        "cut": dict(target=[52, 0, 12], yaw=0.3, pitch=0.2, distance=290, fov=0),
        "drive": dict(target=[82, 0, 42], yaw=-1.5708, pitch=0.0, distance=105, fov=0),
        "apart": dict(target=[60, 0, 30], yaw=0.5, pitch=0.35, distance=800, fov=0)}


def picture(name, parts, cam, slant=45.0, w=1600, h=1100, folder=HERE):
    from intuilathe.sclib import snapshot
    S.OUT.mkdir(exist_ok=True)
    f = S.OUT / f"turret_{name}.json"
    f.write_text(json.dumps({"commands": S.scene_cmds(parts, slant)}))
    return snapshot(str(f), str(folder / f"{name}.png"), w, h, camera=CAMS[cam] if isinstance(cam, str) else cam)


def drive_cut():
    """The worm shaft cut open along its axis, seen from behind: everything with z above the axis taken away."""
    out = []
    for n, p, M, g in scene():
        if n.startswith(("cable", "tool", "insert", "sleeve", "wedge", "set_", "foot_", "disc", "shaft", "dog", "magnet", "turret_motor", "motor_", "plate_", "pulley_motor", "station", "rear", "cover_s", "snap", "bearing", "ball", "wheel_spacer")):
            continue
        if not n.startswith(("turret_disc", "roller", "ring_bolts", "groove", "o_ring", "bush", "thrust", "worm_shaft", "worm_pin")):
            R = np.asarray(M)[:, :3].T
            p.prism(list(R @ [0, 0, W["z"]]), list(R @ [1, 0, 0]), list(R @ [0, 1, 0]), [(-150, -150), (150, -150), (150, 150), (-150, 150)], 100, op="cut")
        out.append((n, p, M, g))
    return out


INSIDE = ("turret_body", "turret_cover", "rear_cover", "cover_spacer", "cable", "foot_")


def pictures(only=()):
    jobs = {"turret": lambda: picture("turret", scene(), "front"), "turret_back": lambda: picture("turret_back", scene(), "back"),
            "inside": lambda: picture("inside", [q for q in scene() if not q[0].startswith(INSIDE)], "front"),
            "section": lambda: picture("section", cut_open(scene()), "cut", 0.0), "section_lifted": lambda: picture("section_lifted", cut_open(scene("lifted")), "cut", 0.0),
            "drive": lambda: picture("drive", drive_cut(), "drive", 0.0),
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


def exact(phase="locked"):
    """Unintended overlaps of one phase from the exact solids, no mesh in between: the second opinion on fit(). Needs solidcraft-cli 0.72; about a minute."""
    from intuilathe.sclib import emit, run_script
    cmds = [c for n, p, A, _ in scene(phase) for c in emit(p, n, A)]
    r = run_script([*cmds, {"command": "inspect.interference", "params": {}}], str(S.OUT / f"exact_{phase}.json"), results=True)
    r = (r["results"] if isinstance(r, dict) else r)[-1]
    if r["pairs_not_checked"] or r["truncated"] or r["budget_exceeded"]:
        raise RuntimeError(f"{phase}: {r['pairs_not_checked']} pairs not checked")
    one_tool = lambda a, b: a.startswith("tool_") and a.split("_")[:2] == b.split("_")[:2]
    return [(i["a"], i["b"], round(i["volume_mm3"], 3)) for i in r["interferences"] if frozenset((i["a"], i["b"])) not in MEANT and not one_tool(i["a"], i["b"])]


X_, Y_ = (1, 0, 0), (0, 1, 0)
NEG = lambda d: tuple(-q for q in d)
# what carries a force: part, the way it is pushed, and what it has to meet
LOAD_PATH = [("shaft", ZX, "turret_disc"), ("turret_disc", ZX, "roller_ring"), ("roller_ring", ZX, "roller_1"), ("roller_1", ZX, "groove_ring"), ("groove_ring", ZX, "turret_body"), ("bush", ZX, "turret_body"),
             ("groove_ring_bolts", ZX, "groove_ring"), ("disc_spring", NEG(ZX), "turret_body"), ("thrust_washer_1", NEG(ZX), "disc_spring"), ("thrust_bearing", NEG(ZX), "thrust_washer_1"),
             ("thrust_washer_2", NEG(ZX), "thrust_bearing"), ("worm_wheel", NEG(ZX), "thrust_washer_2"),
             ("worm_wheel", ZX, "wheel_spacer"), ("wheel_spacer", ZX, "bearing_61808"), ("bearing_61808", ZX, "bearing_seat"), ("bearing_seat", ZX, "snap_ring"), ("snap_ring", ZX, "turret_body"),
             ("worm", NEG(X_), "worm_washer_1"), ("worm_washer_1", NEG(X_), "worm_bearing_1"), ("worm_bearing_1", NEG(X_), "turret_body"), ("worm", X_, "worm_washer_2"), ("worm_washer_2", X_, "worm_bearing_2"),
             ("worm_bearing_2", X_, "worm_carrier"), ("worm_carrier", X_, "worm_ring"), ("worm_ring", X_, "turret_body"),
             ("turret_motor", NEG(X_), "motor_plate"), ("motor_screws", X_, "motor_plate"), ("motor_plate", NEG(Y_), "turret_body"), ("plate_screws", NEG(Y_), "motor_plate"), ("foot_bolts", NEG(Y_), "turret_body"),
             ("station_board", NEG(ZX), "turret_body"), ("cover_spacer_1", NEG(ZX), "station_board"), ("rear_cover", NEG(ZX), "cover_spacer_1"), ("turret_cover", NEG(Y_), "turret_body")]


def play():
    """[(part, neighbour, mm)]: how far each part of LOAD_PATH moves before it meets the next one while clamped; None if it never does within 1 mm."""
    from .meshfit import meshes
    parts = scene()
    solids = meshes(parts)
    at = {n: solids[n].transform(np.asarray(A)) for n, _, A, _ in parts}
    out = []
    for a, d, b in LOAD_PATH:
        v0 = (at[a] ^ at[b]).volume()
        hit = next((t for t in (.02, .05, .1, .2, .3, .5, 1.0) if (at[a].translate([t * q for q in d]) ^ at[b]).volume() > v0 + .3), None)
        out.append((a, b, hit))
    return out


def masses():
    """kg by group from the volumes. Aluminium: housing, belt wheels. Bronze: worm wheel, bush. Motor as in the params."""
    from .meshfit import meshes
    parts = scene()
    vol = {n: s.volume() for n, s in meshes(parts).items()}
    out = {"disc side": 0.0, "body side": 0.0, "tools": 0.0}
    for n, _, _, g in parts:
        rho = 2.70 if n in ("turret_body", "pulley_worm", "pulley_motor", "worm_carrier") or n.startswith("cover_spacer") else 8.8 if n in ("worm_wheel", "bush") else \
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
    if "exact" in sys.argv:
        for ph in ("locked", "turning"):
            print(f"{ph:9s} exact overlaps: {exact(ph) or 'none'}")
    if "play" in sys.argv:
        rows = play()
        for a, b, t in rows:
            print(f"{a:18s} meets {b:16s} after {t} mm" if t else f"{a:18s} NEVER meets {b}")
        (HERE / "play.json").write_text(json.dumps(rows, indent=0).replace(",\n", ", ").replace("], [", "],\n[") + "\n")
    if "render" in sys.argv:
        pictures([a for a in sys.argv[1:] if a not in ("fit", "exact", "render", "mass", "play")])
