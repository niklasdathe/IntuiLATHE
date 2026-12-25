"""Holes for the screws that hold the bought parts of both axes: one list for solids, cutting files, hole table and tests.

Hole: x, z of its axis (z from the tool plane on the saddle), thread, "tap" or "pass", side of the sunk head, depth of the head. Positions follow the
bought parts, so nothing here repeats a data sheet. Core and clearance diameters: ISO 965 / ISO 273 medium, heads ISO 4762 (all unverified)."""
from collections import namedtuple

from . import bought as K

CORE = {"M4": 3.3, "M5": 4.2, "M6": 5.0}
PASS = {"M4": 4.5, "M5": 5.5, "M6": 6.6}
SINK = {"M4": 8.0, "M5": 10.0, "M6": 11.0}
Hole = namedtuple("Hole", "x z thread kind why sink depth", defaults=(None, 0.0))


def _support(name, x, face, sign):
    """Screws of a bearing block. face: end where the screw comes from, sign: direction of its length."""
    q = K.B["supports"][name]
    return [(x + s * q["pitch"] / 2, face + sign * a) for a in q["holes"] for s in (-1, 1)]


def bed(C):
    """Threads through the bed face into the steel bars behind it, drilled and tapped in the clamping in which the face is milled."""
    M, g = C.M, K.B["guides"]["20"]
    out = [Hole(x, M.ZR_Z[0] + a, "M5", "tap", "Z rail") for x in M.ZR_X for a in K.rail_holes(g, M.ZR_Z[1] - M.ZR_Z[0])]
    out += [Hole(x, z, "M6", "tap", "BK15") for x, z in _support("BK15", M.ZS_X, C.Z_NEAR, -1)]
    out += [Hole(x, z, "M6", "tap", "BF15") for x, z in _support("BF15", M.ZS_X, C.Z_FAR, 1)]
    from tailstock.model import bed_holes
    out += [Hole(x, z, "M6", "pass", "tailstock rail") for x, z in bed_holes()]                     # their thread is in the bar only
    out += [Hole(s * HEAD_X, z, "M5", "tap", "headstock") for s in (-1, 1) for z in HEAD_Z]             # hold it while the glue cures
    return out + [Hole(M.ZS_X + s * 33.5, sum(C.Z_PLATE) / 2, "M6", "tap", "Z motor plate") for s in (-1, 1)]


def saddle(C):
    M, g, z = C.M, K.B["guides"]["15"], K.B["guides"]["20"]
    out = [Hole(M.XR_X[0] + a, dz, "M4", "tap", "X rail") for dz in M.XB_Z for a in K.rail_holes(g, M.XR_X[1] - M.XR_X[0])]
    out += [Hole(x + i * z["b"] / 2, dz + j * z["c"] / 2, "M5", "pass", "Z carriage", "top", 14.5) for x in M.ZR_X for dz in M.ZB_DZ for i in (-1, 1) for j in (-1, 1)]
    q = K.B["supports"]["BK12"]
    out += [Hole(C.X_BK + a, M.XS_DZ + s * q["pitch"] / 2, "M6", "tap", "BK12") for a in q["holes"] for s in (-1, 1)]
    out += [Hole(-18.5, M.XS_DZ + s * 16.0, "M5", "pass", "plate of the 6000 bearing", "bottom", 6.0) for s in (-1, 1)]
    from .scan_head import ARM_SCREWS, GUIDES
    out += [Hole(x, dz, "M6", "tap", "scanner foot") for x, dz in GUIDES] + [Hole(x, dz, "M4", "tap", "cable arm") for x, dz in ARM_SCREWS]
    out += [Hole(M.ZS_X + s * C.NUT_BLOCK["screw"], 87.0, "M5", "pass", "Z nut block", "top", 6.0) for s in (-1, 1)]
    return out + [Hole(C.X_BRACKET + 9.0, C.X_MOTOR_DZ + s * 20.0, "M6", "tap", "X motor bracket") for s in (-1, 1)]


HEAD_X, HEAD_Y, HEAD_Z = 59.5, (-125.0, -55.0), (-105.0, -61.0)       # in the middle of the flanges of the side plates; heights and places along the spindle


def headstock_ends():
    """(x, y) of the threads M5 in both end plates of the headstock; the screws come from inside, through the flanges of the side plates."""
    return [(s * HEAD_X, y) for s in (-1, 1) for y in HEAD_Y]


def nut_foot(C, xa):
    """Screws M4 from above through the turret foot into the block of the X nut. x is absolute."""
    a = xa + C.M.FT_X[1]
    return [Hole(a - d, C.M.XS_DZ + s * 19.0, "M4", "pass", "X nut block", "top", 4.6) for d in (34.0, 20.0) for s in (-1, 1)]


def drill(P, holes, y0, y1, z0=0.0):
    """Cuts the holes into a plate that lies between the heights y0 and y1."""
    for h in holes:
        P.cyl([h.x, y0 - 1, z0 + h.z], [0, 1, 0], (CORE if h.kind == "tap" else PASS)[h.thread], y1 - y0 + 2, op="cut")
        if h.sink:
            P.cyl([h.x, y1 - h.depth if h.sink == "top" else y0 - 1, z0 + h.z], [0, 1, 0], SINK[h.thread], h.depth + 1, op="cut")
