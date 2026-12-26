"""The machine every bed is tried on: same headstock, slides, turret, tailstock and scanner, so only the
bed differs. Frame model with the bed as a condensed shell (intuilathe.shell), scene and shared cost.
"""
from __future__ import annotations

import importlib.util
import math
import sys

import numpy as np

from intuilathe import scene as S
from intuilathe.cost import Cost
from intuilathe.frame import Model, rect, tube
from intuilathe.params import k, load as params
from intuilathe.sclib import Part
from intuilathe.shell import Bed, Panel, rect_panel
from intuilathe.units import add_block, add_spindle_and_work, add_turret, chuck_face_z

SLANT_DEG = 45.0

PARTS = {
    "spindle": {"shaft_d": 60, "bore_d": 27, "front_z": -28, "rear_z": -138, "housing_d": 110, "mass": 11.0},
    "turret": {"disc_d": 146, "disc_t": 30, "tip_r": 90, "bar_r": 58, "body": [96, 96, 120], "mass": 10.0},
    "stiffness": {
        # SFU2005: nut 196 (0.8 x 245, read), core D17.1 x 150 mm 314, end bearing pair 250 (assumed), in series
        "screw_axial_x": {"k": 81},
        # same with 350 mm of core (135)
        "screw_axial_z": {"k": 61},
        "rail_block_20": {"k": 460},      # read, Hiwin HGH20CA, medium preload ZA
        "rail_block_15": {"k": 365},      # read, Hiwin HGH15CA, ZA
    },
}

# ---- shared dimensions (machine frame, mm) ----------------------------------------------------
Y_FACE = -146.0                       # bed face: 30 block, 20 saddle, 28 X block, 20 pad, 48 half turret
FACE_X, BED_Z = (-85.0, 235.0), (-150.0, 540.0)
T_SADDLE, T_FOOT = 20.0, 20.0
Y_ZB = Y_FACE + 30.0
Y_SAD = Y_ZB + T_SADDLE
Y_XB = Y_SAD + 28.0
ZR_X, ZR_Z = (62.0, 212.0), (25.0, 525.0)
ZB_DZ = (-15.0, 150.0)
XB_X, XB_Z = (-45.0, 45.0), (55.0, 141.0)     # X block centres from the turret axis / the tool plane
SAD_X, SAD_DZ, XR_X = (-24.0, 242.0), (-55.0, 190.0), (-24.0, 238.0)
FT_X, FT_DZ = (-48.0, 48.0), (38.0, 160.0)
EAR = (0.0, 0.0)                      # plate over the outer screws of the X blocks: how far beyond the foot along X, and its thickness
BLOCK_20, BLOCK_15 = 77.5, 61.4       # length of HGH20CA and HGH15CA; the threads of HGH15CA are 26 x 26 apart (read, HIWIN HG table 3.6)
XS_DZ, ZS_X = 98.0, 137.0
ZS_H, XS_H = 18.0, 14.0               # screw axes above bed face and saddle
BEAM_D, SCAN_AZ = 90.0, 90.0          # scanner beam ahead of the tool plane, arms back beside the headstock
SCAN_SHIFT = 0.0                      # how far the scanner can be pushed towards the tools
BRIDGE_Y = 66.0                       # under side of the scanner bridge, on top of the receiver
HS_X, HS_Z, HS_TOP = 71.0, (-138.0, -28.0), -25.0      # headstock box mid-lines, plates under the bearings
HS_T, HS_TS, HS_R = 10.0, 5.0, 56.5   # end plates, side plates, notch radius around the D110 cartridge
TS_Z, TS_HW = (400.0, 500.0), 36.0    # tailstock parked
RHO = 7850.0
K_BOLTED = 1e6                        # bolted, grouted joint, N/mm per patch and axis (assumed)
X_BACK = 75.0                         # tool tip radius when the turret is out of the way
Z_END = 0.0                           # the Z bearing and everything beyond moves by this
JAWS = chuck_face_z()                # front of the jaws
TS_WORK, TS_TOOL, TS_NEAR = (JAWS + 203.0, JAWS + 303.0), JAWS + 146.0, 190.0      # tailstock and tool plane with the longest work; tailstock at its nearest
TS_MASS = 7.8                                # kg, tailstock/model.py: 5.8 moving, 2.0 rail, pads and screws
WORK_L = 160.0
X_BORE = -27.0                               # inner end of the X travel, tip of an outside tool
Z_MAX = None                          # furthest tool plane, where a design names it
Z_MIN = 0.0                           # nearest tool plane, where the machine can not reach the jaws
Z0, X_TIP = JAWS + 40.0, 20.0               # tool plane and tip radius of the scoring pose
Z_SUPPORT = None                      # screw bearing on the bed: (its middle, patch from, to); None = at the far end
Z_MOTOR_Z = None                      # middle of the Z motor
globals().update(globals().get("OVERRIDE", {}))      # set by variant() before this file runs
Z_SUPPORT = Z_SUPPORT or (517 + Z_END, 490 + Z_END, 540 + Z_END)
Z_MOTOR_Z = 590 + Z_END if Z_MOTOR_Z is None else Z_MOTOR_Z
FACE_BREAKS = sorted({FACE_X[0], -HS_X, HS_X, *(x + d for x in ZR_X for d in (-10, 10)), ZS_X - 25, ZS_X + 25, FACE_X[1]})

STRUCTURE_GROUPS = {"bed", "headstock epoxy", "rail seats", "saddle"}       # "bed" is bed plus headstock plates


def head_outline():
    """Headstock end plate in (x, y): open notch for the cartridge at the top."""
    a0 = math.asin(HS_TOP / HS_R)
    arc = [(HS_R * math.cos(a0 - i * (math.pi + 2 * a0) / 12), HS_R * math.sin(a0 - i * (math.pi + 2 * a0) / 12)) for i in range(13)]
    return [(HS_X, Y_FACE), (HS_X, HS_TOP), *arc, (-HS_X, HS_TOP), (-HS_X, Y_FACE)]


def headstock():
    """Four plates in a box: an open tube racks like a parallelogram (issue 10)."""
    sides = [rect_panel((x, Y_FACE, HS_Z[0]), (0, HS_TOP - 5 - Y_FACE, 0), (0, 0, HS_Z[1] - HS_Z[0]), HS_TS, name="head") for x in (-HS_X, HS_X)]
    return sides + [Panel([(x, y, z) for x, y in head_outline()], HS_T, name="head") for z in HS_Z]


def load(file, name, **preset):
    """Runs a module file a second time with some names set beforehand."""
    spec = importlib.util.spec_from_file_location(name, file, submodule_search_locations=None)
    mod = importlib.util.module_from_spec(spec)
    mod.__package__ = "methods"
    vars(mod).update(preset)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def variant(name, **dims):
    """This machine with other base dimensions, e.g. ZR_X or FACE_X; the comparison keeps its own."""
    return load(__file__, name, OVERRIDE=dims)


def patches():
    """Where the machine bolts to the bed: name -> (point, selector on the bed face)."""
    def on(x_ranges, z0, z1):
        return lambda x: (abs(x[:, 1] - Y_FACE) < 1) & (x[:, 2] > z0 - .1) & (x[:, 2] < z1 + .1) & \
            sum((x[:, 0] > a - .1) & (x[:, 0] < b + .1) for a, b in x_ranges).astype(bool)
    def notch(z):
        return lambda x: (abs(x[:, 2] - z) < 1) & (np.hypot(x[:, 0], x[:, 1]) < HS_R + 1)
    p = {f"cart_seat_{t}": ((0, 0, z), notch(z)) for t, z in zip("rf", HS_Z)}
    for i, x in enumerate(ZR_X):
        for j, dz in enumerate(ZB_DZ):
            p[f"seat{i}{j}"] = ((x, Y_FACE, Z0 + dz), on(((x - 10, x + 10),), Z0 + dz - 40, Z0 + dz + 40))
    p["z_bearing"] = ((ZS_X, Y_FACE, Z_SUPPORT[0]), on(((ZS_X - 25, ZS_X + 25),), *Z_SUPPORT[1:]))
    p["ts_seat"] = ((-53, Y_FACE, sum(TS_Z) / 2), on(((-85, -26),), *TS_Z))
    return p


def model(bed: Bed, z_from_jaws=40.0):
    """Frame model of the whole machine on a condensed bed: (Model, tool node, work node, point)."""
    if z_from_jaws != 40.0:
        raise ValueError("the bed is condensed for the tool 40 mm from the jaws")
    m = Model()
    z0, xa = Z0, X_TIP + PARTS["turret"]["tip_r"]
    zb = [z0 + d for d in ZB_DZ]
    for n in bed.names:
        m.node(n, bed.at[n])
    m.superelement(bed.names, bed.K)
    if bed.inner:
        m.own_shapes(bed.names, *bed.inner[:2])
    else:
        m.mass("cg", bed.mass_kg, size=(300, 200, 690))

    for tag, z in (("f", PARTS["spindle"]["front_z"]), ("r", PARTS["spindle"]["rear_z"])):
        m.node(f"cart_{tag}", (0, 0, z))
        # resin bond of 55 mm radius, 3e6 N/mm per bearing (assumed); in roll that is 3e6 x 55^2
        m.spring(f"cart_{tag}", f"cart_seat_{tag}", [3e6] * 3 + [1e9, 1e9, 9e9], group="headstock epoxy")
    m.beam("cart_r", "cart_f", tube(100, 100, 8), group="headstock", ref=(0, 1, 0))
    work, pt = add_spindle_and_work(m, "cart_f", "cart_r", work_d=40.0, z_from_jaws=z_from_jaws)

    ys = (Y_ZB + Y_SAD) / 2
    xs = sorted({*ZR_X, *(xa + d for d in XB_X), SAD_X[1] - 10})
    zs = sorted({*zb, *(z0 + d for d in XB_Z), z0 + XS_DZ})
    for x in xs:
        for z in zs:
            m.node(f"s{x:g}_{z:g}", (x, ys, z))

    def strip(v, i, lo, hi):
        a = lo if i == 0 else (v[i - 1] + v[i]) / 2
        b = hi if i == len(v) - 1 else (v[i] + v[i + 1]) / 2
        return b - a

    for j, z in enumerate(zs):
        for a, b in zip(xs, xs[1:]):
            m.beam(f"s{a:g}_{z:g}", f"s{b:g}_{z:g}", rect(strip(zs, j, z0 + SAD_DZ[0], z0 + SAD_DZ[1]), T_SADDLE), group="saddle", ref=(0, 0, 1))
    for i, x in enumerate(xs):
        for a, b in zip(zs, zs[1:]):
            m.beam(f"s{x:g}_{a:g}", f"s{x:g}_{b:g}", rect(strip(xs, i, *SAD_X), T_SADDLE), group="saddle", ref=(1, 0, 0))
    for i, x in enumerate(ZR_X):
        for j, z in enumerate(zb):
            p = (x, Y_FACE + 18, z)
            m.node(f"rail{i}{j}", p)
            m.spring(f"rail{i}{j}", f"seat{i}{j}", [K_BOLTED] * 3 + [1e9] * 3, at=(x, Y_FACE, z), group="rail seats")
            add_block(m, f"s{x:g}_{z:g}", f"rail{i}{j}", p, k("rail_block_20"), (0, 0, 1), "z blocks")
    near = min(xs, key=lambda x: abs(x - ZS_X))
    m.spring(f"s{near:g}_{z0 + XB_Z[0]:g}", "z_bearing", [0, 0, k("screw_axial_z")], at=(ZS_X, Y_FACE + ZS_H, z0 + XB_Z[0]), group="z screw")

    yc = Y_XB + T_FOOT / 2
    m.node("cs", (xa, yc, z0 + XS_DZ))
    for dx in XB_X:
        for dz in XB_Z:
            p, n = (xa + dx, yc, z0 + dz), f"x{dx:g}_{dz:g}"
            m.node(n, p)
            add_block(m, n, f"s{p[0]:g}_{p[2]:g}", (p[0], Y_XB - 14, p[2]), k("rail_block_15"), (1, 0, 0), "x blocks")
            m.rigid("cs", n)
    far = f"s{max(xs):g}_{z0 + XS_DZ:g}"
    m.spring("cs", far, [k("screw_axial_x")], at=(xa, Y_SAD + XS_H, z0 + XS_DZ), group="x screw")
    tip = add_turret(m, "cs", tuple(pt))
    m.mass(far, 2.0, at=(XR_X[1] + 40, Y_XB - 10, z0 + XS_DZ))                    # X motor
    m.mass(f"s{xs[0]:g}_{zs[0]:g}", params("components")["scanner"]["mass"] + 1.0, at=(40, 60, z0 - BEAM_D - 60))     # scanner and bridge
    m.mass("z_bearing", 2.0, at=(ZS_X, Y_FACE + ZS_H, Z_MOTOR_Z))                         # Z motor
    m.mass("ts_seat", TS_MASS, at=(-30, -70, sum(TS_Z) / 2))                      # tailstock, parked, with its rail
    return m, tip, work, pt


FILL_KG = 2.0                         # resin around the cartridge


def shared_cost() -> Cost:
    """Headstock, casting to the test bar and final checks: the same for every bed. The saddle is a moving
    axis, which the owner's brief keeps out of the structure cost; it is in slide_cost."""
    c = Cost()
    c.laser("headstock", "S235_sheet", int(HS_T), 0.034, 1.4, 6, parts=2)
    c.laser("headstock", "S235_sheet", int(HS_TS), 0.033, 1.1, 12, parts=2)
    c.bends("headstock", 2)                       # foot flanges of the side plates
    c.weld("headstock", 0.45, 5.0, setup_min=10)
    c.op("headstock", "cartridge and test bar on jacks, pour fill, strap, bolt down", "assembly", 10, 25, tolerance="0.010/100 to Z")
    c.op("tailstock seat", "cast quill housing on the test bar", "assembly", 5, 10)
    c.op("bed", "strip straightness and flatness, record", "inspect", 10, 8)
    c.mat("epoxy", "epoxy_grout", 1.2)
    c.bought.append(("jack screws, strap, bolts, rubber feet", 12.0, "assumed"))
    c.one_time += [("test bar and dams", 150.0)]
    return c


def slide_cost() -> Cost:
    c = Cost()
    c.laser("saddle", "S355_plate", int(T_SADDLE), (SAD_X[1] - SAD_X[0]) * (SAD_DZ[1] - SAD_DZ[0]) * 1e-6 + 35 * 140e-6, 1.7, 40, utilisation=0.85)
    c.laser("turret pad", "S355_plate", int(T_FOOT), (FT_X[1] - FT_X[0] + 2 * EAR[0]) * 122e-6, 0.6 + EAR[0] * 8e-3, 9, utilisation=0.85)
    if EAR[0]:
        c.op("turret pad", "mill four ears to the height under the lips, minutes assumed", "mill_small", 10, 4.0)
    c.op("saddle", "tap the laser pilot holes, tapping arm", "saw_drill", 5, 8, status="awaiting trial")
    c.op("saddle", "rails bedded in epoxy on a glass plate", "assembly", 10, 20, tolerance="0.02")
    return c


def mill_face(c: Cost, minutes=10.0, holes=8.0, setup=40.0):
    """Rail strips, headstock and tailstock pads and their holes in one clamping, from +Y."""
    mc = {"process": "mill_small", "direction": "+Y", "datum": "master rail strip", "fixture": "3 jacks + 4 toe clamps"}
    c.op("bed", "load, shim, probe, unload", setup_min=setup, run_min=7, **mc)
    c.op("bed", "2 rail strips 22 x 500 + shoulder, headstock and tailstock strips", setup_min=0, run_min=minutes, tool="D40 face mill",
         tolerance="0.015", **mc)
    c.op("bed", "drill and tap, same clamping", setup_min=0, run_min=holes, tool="drill, thread mill", **mc)
    c.op("bed", "deburr, stone strips, oil", "assembly", 0, 5)
    c.one_time += [("mill program and 3-point fixture", 200.0)]


DELTA = [("saddle and turret pad, batch 100", slide_cost().total(100)), ("scanner bridge, flat laser-cut 4 mm and post, assumed", 12.0), ("tailstock riser and sole, assumed", 30.0),
         ("SFU2005 screws and angular-contact end bearings, assumed", 45.0),
         ("D60 instead of D50 shaft, assumed", 12.0)]

GREY, BLUE, GREEN, STEEL_, ORANGE = "#6b7785", "#4f6d8a", "#557a55", "#b8bec5", "#c96a2b"


def _box(name, lo, hi, color=GREY, opacity=1.0, group="structure"):
    p = Part(name, kind="machined", color=color, opacity=opacity)
    p.box(list(lo), list(hi))
    return (name, p, None, group)


def plane(pose):
    """Tool plane in the poses of the pictures and overlap checks."""
    return {"cut": Z0, "bore": Z0, "packed": Z0, "scan": JAWS + 30.0 + BEAM_D, "scan_end": Z_MAX, "scan_long": Z_MAX, "scan_long_start": JAWS + BEAM_D - SCAN_SHIFT, "master": -8.0 + BEAM_D, "tailstock": TS_TOOL, "tailstock_near": TS_NEAR + TS_TOOL - TS_WORK[0], "drill": TS_TOOL + 19.0,
            "chuck": max(JAWS + 2.0, Z_MIN)}[pose]


def moving_parts(pose):
    """Everything except the bed."""
    z0 = plane(pose)
    xt = {"cut": 20.0, "bore": X_BORE, "packed": -32.0, "scan": X_BACK, "scan_end": X_BACK, "scan_long": X_BACK, "scan_long_start": X_BACK, "master": X_BACK, "tailstock": 20.0, "tailstock_near": 20.0, "drill": -32.0, "chuck": 20.0}[pose]
    xa = xt + PARTS["turret"]["tip_r"]
    tsz = {"tailstock": TS_WORK, "tailstock_near": (TS_NEAR, TS_NEAR + 100.0)}.get(pose, TS_Z)
    out = []
    hs = Part("headstock", kind="machined", color=GREEN)
    o, h = HS_X + HS_TS / 2, HS_T / 2
    pts = [(math.copysign(o, x) if abs(x) == HS_X else x, y) for x, y in head_outline()]
    for z in HS_Z:
        hs.prism([0, 0, z - h], [1, 0, 0], [0, 1, 0], pts, HS_T)
    for x in (-o, HS_X - HS_TS / 2):
        hs.box([x, Y_FACE, HS_Z[0] + h - 1], [x + HS_TS, HS_TOP - 5, HS_Z[1] - h + 1])
    out.append(("headstock", hs, None, "headstock"))
    ca = Part("cartridge", kind="bought", color="#9aa3ad")
    ca.cyl([0, 0, -148], [0, 0, 1], 110, 128)
    ca.cyl([0, 0, -150], [0, 0, 1], 60.2, 132, op="cut")
    out.append(("cartridge", ca, None, "headstock"))
    out += S.spindle_parts(work=(90, 30) if pose == "bore" else (40, WORK_L - (TS_WORK[0] - TS_NEAR if pose == "tailstock_near" else 0)))
    if pose == "bore":
        out[-1][1].cyl([0, 0, 72], [0, 0, 1], 40, 60, op="cut")       # ring blank, D40 already open
    ld = Part("master_land", kind="bought", color="#ffcc00")
    ld.cyl([0, 0, -12], [0, 0, 1], 96, 8)
    out.append(("master_land", ld, None, "spindle"))
    for i, x in enumerate(ZR_X):
        out.append(_box(f"zrail{i}", (x - 10, Y_FACE, ZR_Z[0]), (x + 10, Y_FACE + 17.5, ZR_Z[1]), STEEL_, 1, "rails"))
        for j, dz in enumerate(ZB_DZ):
            b = Part(f"zblock{i}{j}", kind="bought", color=ORANGE)
            b.box([x - 22, Y_FACE + 5, z0 + dz - BLOCK_20 / 2], [x + 22, Y_ZB, z0 + dz + BLOCK_20 / 2])
            b.box([x - 10.1, Y_FACE, z0 + dz - 40], [x + 10.1, Y_FACE + 17.6, z0 + dz + 40], op="cut")
            out.append((b.name, b, None, "rails"))
    sd = Part("saddle", kind="machined", color=BLUE)
    sd.box([SAD_X[0], Y_ZB, z0 + SAD_DZ[0]], [SAD_X[1], Y_SAD, z0 + SAD_DZ[1]])
    sd.box([180, Y_ZB, z0 - BEAM_D - 100], [215, Y_SAD, z0 + SAD_DZ[0] + 1])      # tongue to the scanner post
    out.append(("saddle", sd, None, "saddle"))
    for j, dz in enumerate(XB_Z):
        out.append(_box(f"xrail{j}", (XR_X[0], Y_SAD, z0 + dz - 7.5), (XR_X[1], Y_SAD + 13, z0 + dz + 7.5), STEEL_, 1, "rails"))
        for i, dx in enumerate(XB_X):
            b = Part(f"xblock{i}{j}", kind="bought", color=ORANGE)
            b.box([xa + dx - BLOCK_15 / 2, Y_SAD + 4, z0 + dz - 17], [xa + dx + BLOCK_15 / 2, Y_XB, z0 + dz + 17])
            b.box([xa + dx - 32, Y_SAD, z0 + dz - 7.6], [xa + dx + 32, Y_SAD + 13.1, z0 + dz + 7.6], op="cut")
            out.append((b.name, b, None, "rails"))
    out.append(_box("turret_foot", (xa + FT_X[0], Y_XB, z0 + FT_DZ[0]), (xa + FT_X[1], Y_XB + T_FOOT, z0 + FT_DZ[1]), "#6f93b8", 1, "cross"))
    if EAR[0]:
        for dz in XB_Z:
            out[-1][1].box([xa + FT_X[0] - EAR[0], Y_XB, z0 + dz - 17], [xa + FT_X[1] + EAR[0], Y_XB + EAR[1], z0 + dz + 17])
    out.append(_box("z_screw", (ZS_X - 8, Y_FACE + 9, 30), (ZS_X + 8, Y_FACE + 25, 530), "#d0d0d0", 1, "screws"))
    out.append(_box("x_screw", (XR_X[0], Y_XB - 22, z0 + XS_DZ - 8), (XR_X[1] + 5, Y_XB - 6, z0 + XS_DZ + 8), "#d0d0d0", 1, "screws"))
    out.append(_box("z_motor", (ZS_X - 30, Y_FACE + 1, 550), (ZS_X + 30, Y_FACE + 61, 630), "#222222", 1, "motors"))
    out.append(_box("x_motor", (XR_X[1] + 5, Y_XB - 44, z0 + XS_DZ - 30), (XR_X[1] + 85, Y_XB + 16, z0 + XS_DZ + 30), "#222222", 1, "motors"))
    out.append(_box("spindle_pulley_guard", (-45, -45, -215), (45, 45, -184), "#444444", 1, "motors"))
    out += S.turret_parts((xt, 0, z0), index=1 if pose == "bore" else 0)
    out.append(_box("ts_sole", (-80, Y_FACE, tsz[0]), (-26, Y_FACE + 15, tsz[1]), GREEN, 1, "tailstock"))
    out.append(_box("ts_column", (-78, Y_FACE + 15, tsz[0] + 10), (-28, -26, tsz[1] - 10), GREEN, 1, "tailstock"))
    q = Part("ts_head", kind="machined", color=GREEN)
    q.box([-78, -26, tsz[0]], [TS_HW, 10, tsz[1]])
    q.cyl([0, 0, tsz[0] - 1], [0, 0, 1], 35.2, tsz[1] - tsz[0] + 2, op="cut")
    out.append(("ts_head", q, None, "tailstock"))
    ce = Part("ts_quill", kind="bought", color=STEEL_)
    ts = params("components")["tailstock"]
    q0 = tsz[0] - 23                              # front of the quill; the 60 deg point stands 4 mm in the work
    ce.cyl([0, 0, q0], [0, 0, 1], ts["quill_d"], 123)
    ce.cyl([0, 0, q0 - ts["centre_out"] + 8], [0, 0, 1], 14, ts["centre_out"] - 7)
    ce.cone([0, 0, q0 - ts["centre_out"] - 4], [0, 0, 1], 0.2, 14, 12)
    out.append(("ts_quill", ce, None, "tailstock"))
    out += S.scanner_parts(z0 - BEAM_D, SCAN_AZ, arms=-1)
    zp = z0 - BEAM_D - 100
    br = Part("scan_bridge", kind="machined", color="#8a5fb0")
    br.box([188, Y_SAD, zp], [194, BRIDGE_Y + 6, zp + 30])
    br.box([-170, BRIDGE_Y, zp], [194, BRIDGE_Y + 6, zp + 30])
    out.append(("scan_bridge", br, None, "scanner"))
    return out


FIT_IGNORE = [
    ("spindle_shaft", "cartridge"), ("spindle_shaft", "spindle_pulley_guard"),
    ("chuck", "work"), ("ts_quill", "work"), ("master_land", "spindle_shaft"),
    ("z_screw", "z_motor"), ("x_screw", "x_motor"),
    *[(a, "scan_beam") for a in ("cartridge", "work", "spindle_shaft", "master_land", "chuck")],
]
