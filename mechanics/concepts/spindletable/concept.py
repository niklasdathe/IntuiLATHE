"""Concept `spindletable`: cylindrical-grinder layout. Headstock and tailstock ride on one Z table,
the turret has only an X slide on a column fixed to the frame, the scanner is bolted to the frame.

Coordinates: kit machine frame, origin at the nose flange, i.e. it travels WITH the table. So table parts are
fixed in z; frame parts are written for the cut pose (ZT = tool tip z in table coordinates = ZT_CUT) and shifted
by (zt - ZT_CUT) in other poses. The blocks of the Z guides are fixed on the frame and the rails hang under the
table (inverted), so the frame needs four small block pads instead of long rail seats.
"""
from __future__ import annotations

import math

import numpy as np

from intuilathe import units as _units
from intuilathe.cost import Cost
from intuilathe.frame import ALU, STEEL, Model, rect, tube
from intuilathe.params import k, load
from intuilathe.scene import bought, scanner_parts, spindle_parts, turret_parts
from intuilathe.sclib import Part
from intuilathe.units import add_block, add_spindle_and_work, add_turret, feet

# Kit bug workaround (this process only): PyYAML reads "1.0e5" / "6.0e4" in components.yaml as strings.
_units.k = lambda name: float(load("components")["stiffness"][name]["k"]) * 1e3

NAME = "Spindle-and-tailstock Z table, fixed X column, stationary scanner"
SUMMARY = ("Grinder-style: 15 mm steel table carries headstock, motor and tailstock over four frame-fixed HGH20 "
           "blocks; turret on X only on a short welded column; scanner bolted to the frame 190 mm behind the cut; "
           "one machined face (table underside), everything else replicated in epoxy.")
SLANT_DEG = 45.0

# -- dimensions, mm ---------------------------------------------------------------------------
ZT_CUT = 124.0                      # tool tip z in the cut pose (40 mm from the jaws)
D_SCAN = 190.0                      # tool tip z minus scanner beam z (fixed by frame); tx clears the turret
BEAM_MASTER, BEAM_WORK_END = -8.0, 244.0
ZT_MIN, ZT_MAX = 84.0, BEAM_WORK_END + D_SCAN
TRAVEL = ZT_MAX - ZT_MIN            # 350 mm
SCAN_AZ, SCAN_FLIP = 90.0, False    # rx on -X (front), tx on +X (rear/up); both above the chip fall line
TAB_Y = (-170.0, -110.0)            # RHS 160 x 60 table: underside / top (axis height 110 over the table)
T_TAB = 6.0                         # RHS wall (one face skimmed about 1 mm for the rail seats)
TAB_X = (-80.0, 80.0)
TAB_Z = (-150.0, 545.0)
RAIL_X = (-55.0, 55.0)
BLK_DZ = (-130.0, 70.0)             # Z block stations relative to the tool tip (frame fixed)
BLK_H = 30.0                        # HGH20 assembly height
GROUT = 3.0
BED_X = (-85.0, 320.0)
BED_Y = (TAB_Y[0] - BLK_H - GROUT - 70.0, TAB_Y[0] - BLK_H - GROUT)
BED_Z = (-50.0, 330.0)              # cut-pose frame coordinates
T_BED, T_TOP = 3.0, 4.0             # wall / top plate
COL_X = (105.0, 385.0)
COL_Y = (BED_Y[1], -103.0)
COL_Z = (150.0, 310.0)
T_COL = 4.0
XBLK_X = (125.0, 225.0)             # X blocks fixed on the column
XBLK_Z = (190.0, 270.0)
SLIDE_X = (100.0, 270.0)
SLIDE_Y = (-75.0, -55.0)
SLIDE_Z = (172.0, 288.0)
TS_Z = (268.0, 390.0)               # tailstock body (bought quill in a clamp block)
MOTOR_XY, MOTOR_D, MOTOR_Z = (185.0, -75.0), 110.0, (-170.0, 30.0)
OUT_Z = (-190.0, 480.0)             # outrigger tubes: feet and Z screw bearings
FOOT_X = (-200.0, 380.0)
Z_BLK = [ZT_CUT + d for d in BLK_DZ]


def _build(z_from_jaws=40.0):
    m = Model()
    yt = sum(TAB_Y) / 2
    xt = sum(TAB_X) / 2
    w, t = TAB_X[1] - TAB_X[0], TAB_Y[1] - TAB_Y[0]
    # table: beam nodes along z
    zs = sorted({TAB_Z[0], -85.0, Z_BLK[0], ZT_CUT, Z_BLK[1], 330.0, TAB_Z[1]})
    tn = {z: m.node(f"t{i}", (xt, yt, z)) for i, z in enumerate(zs)}
    for a, b in zip(zs, zs[1:]):
        m.beam(tn[a], tn[b], tube(w, t, T_TAB), group="table", ref=(1, 0, 0))
    # headstock mount: welded box pedestal + clamp saddle for the bought d110 cartridge
    m.node("hs_top", (0, -55, -85))
    m.node("hs_brg", (0, -55, -85.0 + 1e-3))
    # Pedestal walls stand over the two table side walls and are welded to them before the underside is skimmed.
    # Hand calc, wall compression through the 60 mm tube: E A / h = 205e3 * (130 * 8) / 60 = 3.6e6 N/mm per wall;
    # pitch (about x) k_theta = E I / h = 205e3 * (2 * 8 * 130^3 / 12) / 60 = 1.0e10; yaw/roll = 2 (E A / h) 77^2
    # = 4e10. Used at half or less: 1e6 N/mm, (5e9, 1.6e10, 1.6e10).
    m.node("hs_foot", (0, TAB_Y[1], -85.0))
    m.rigid(tn[-85.0], "hs_foot")
    m.node("hs_base", (0, TAB_Y[1], -85.0))
    m.spring("hs_base", "hs_foot", [1e6] * 3 + [5e9, 1.6e10, 1.6e10], group="headstock joint")
    m.beam("hs_base", "hs_top", tube(160, 130, 8), group="headstock mount", ref=(1, 0, 0))
    # bought cartridge clamped and grouted in the V saddle, 80 x 130 contact, 2 mm epoxy: E A / t = 3.6e7,
    # derated 10x for the interfaces -> 3.6e6 N/mm, k_theta = k L^2 / 12 = 5e9; used 2e6 and 3e9.
    m.spring("hs_brg", "hs_top", [2e6] * 3 + [3e9] * 3, at=(0, -55, -85), group="headstock joint")
    work, pt = add_spindle_and_work(m, "hs_brg", "hs_brg", z_from_jaws=z_from_jaws)
    # tailstock (bought) and motor: mass on the table
    m.mass(tn[330.0], 6.0, at=(0, -30, 330), size=(100, 130, 120))
    m.mass(tn[-85.0], 6.0, at=(MOTOR_XY[0], MOTOR_XY[1], sum(MOTOR_Z) / 2), size=(MOTOR_D, MOTOR_D, 200))
    m.mass(tn[-85.0], 0.01)
    for n, kg in (("hs_foot", 0.3), ("hs_base", 0.3), ("hs_brg", 1.0)):
        m.mass(n, kg, size=(100, 60, 130))
    # ---- frame ----
    bw, bh = BED_X[1] - BED_X[0], BED_Y[1] - BED_Y[0]
    bx, by = sum(BED_X) / 2, sum(BED_Y) / 2
    bz = sorted({BED_Z[0], Z_BLK[0], ZT_CUT, Z_BLK[1], 230.0, BED_Z[1]})
    bn = {z: m.node(f"b{i}", (bx, by, z)) for i, z in enumerate(bz)}
    for a, b in zip(bz, bz[1:]):
        m.beam(bn[a], bn[b], tube(bw, bh, T_BED), group="bed", ref=(1, 0, 0))
    # Z blocks: series of HGH20 (232) and the 6 mm bed top with a web directly under each block
    # (strip between stiffeners, L = 40, b = 77: k = 192 E I / L^3 = 850 N/um) -> 182 N/um
    kb = 1 / (1 / k("rail_block_20") + 1 / 8.5e5)
    for z in Z_BLK:
        for x in RAIL_X:
            add_block(m, tn[z], bn[z], (x, TAB_Y[0] - BLK_H / 2, z), kb, (0, 0, 1), "z blocks")
    # Z screw: nut under the table, bearings on the frame
    m.spring(tn[ZT_CUT], bn[ZT_CUT], [0, 0, k("screw_axial_z")], at=(15, TAB_Y[0] - 20, ZT_CUT), group="z screw")
    # column: short welded box on the bed
    zc, xc = sum(COL_Z) / 2, sum(COL_X) / 2
    m.node("col_base", (xc, COL_Y[0], zc))
    m.node("col_top", (xc, COL_Y[1], zc))
    m.spring("col_base", bn[230.0], [2e6] * 3 + [1e10] * 3, group="column joint")
    # column walls pass through the bed top and weld to the floor as ribs: E I / h of that box is about 1e11;
    # used 1e10 and 2e6 (derated for the bed-top weld and plate, assumed)
    m.beam("col_base", "col_top", tube(COL_X[1] - COL_X[0], COL_Z[1] - COL_Z[0], T_COL), group="column",
           ref=(1, 0, 0))
    # cross slide, X blocks (HGH15 in series with the column seat plate, 850) and X screw
    sy = sum(SLIDE_Y) / 2
    m.node("xs", (175, sy, sum(XBLK_Z) / 2))
    kx = 1 / (1 / k("rail_block_15") + 1 / 8.5e5)
    for x in XBLK_X:
        for z in XBLK_Z:
            add_block(m, "xs", "col_top", (x, SLIDE_Y[0] - 12, z), kx, (1, 0, 0), "x blocks")
    m.spring("xs", "col_top", [k("screw_axial_x"), 0, 0], at=(175, -90, zc), group="x screw")
    # turret on the slide through a bolted joint: 4 x M10 on 110 x 120, plate 20 mm (assumed 8e8 N mm/rad)
    m.node("tseat", (135, SLIDE_Y[1], 224))
    m.spring("tseat", "xs", [8e5] * 3 + [8e8] * 3, group="turret joint")
    add_turret(m, "tseat", pt)
    m.mass("xs", 5.0, size=(170, 20, 116))       # cross-slide plate and X nut
    m.mass("tseat", 0.3, size=(110, 20, 110))
    m.mass("col_base", 1.0, size=(200, 40, 160))
    m.mass(bn[BED_Z[0]], 2.0)                     # Z motor
    m.mass("col_top", 2.0, at=(400, -90, zc))     # X motor
    m.mass("col_top", load("components")["scanner"]["mass"], at=(0, -60, ZT_CUT - D_SCAN + 40))
    # six levelling feet (the machine is over 1 m long): outrigger ends and two cross stubs at the middle, spread
    # to FOOT_X. Adding the middle pair and the spread is needed for f1; the mode is the whole machine on its feet.
    for z, zf in ((BED_Z[0], OUT_Z[0]), (ZT_CUT, ZT_CUT), (BED_Z[1], OUT_Z[1])):
        feet(m, bn[z], [(FOOT_X[0], BED_Y[0], zf), (FOOT_X[1], BED_Y[0], zf)])
    return m, "tip", work, pt


build_model = _build

STRUCTURE_GROUPS = {"table", "headstock mount", "headstock joint", "bed", "column", "column joint", "turret joint"}


# -- mass and cost ----------------------------------------------------------------------------
def _box_area(w, h, l, ribs):
    """m2 of plate for a closed box w x h x l plus `ribs` diaphragms (ends included)."""
    return (2 * (w + h) * l + ribs * w * h) * 1e-6


def plates():
    """name: (thickness mm, area m2, cut length m, pierces, parts)."""
    bw, bh, bl = BED_X[1] - BED_X[0], BED_Y[1] - BED_Y[0], BED_Z[1] - BED_Z[0]
    cw, ch, cl = COL_X[1] - COL_X[0], COL_Y[1] - COL_Y[0], COL_Z[1] - COL_Z[0]
    return {
        "bed skin and ribs": (3, _box_area(bw, bh, bl, 4) - bw * bl * 1e-6, 11.0, 24, 9),
        "bed top": (4, bw * bl * 1e-6, 2.6, 20, 1),
        "seat webs": (4, 0.04, 2.0, 8, 8),
        "column box": (4, _box_area(cw, ch, cl, 4), 6.0, 24, 8),
        "headstock mount": (8, 2 * 0.13 * 0.075 + 2 * 0.16 * 0.11, 2.4, 12, 6),
    }


OUTRIGGER_KG = 2 * (OUT_Z[1] - OUT_Z[0]) * 1e-3 * 2.3     # 40 x 40 x 2 tube, 2.3 kg/m
TABLE_KG = 2 * (TAB_X[1] - TAB_X[0] + TAB_Y[1] - TAB_Y[0] - 2 * T_TAB) * T_TAB * (TAB_Z[1] - TAB_Z[0]) * 7.85e-6
SMALL_KG = 3.0                                              # tabs, pads, screw brackets, scanner brackets, grout


def mass_structure_kg():
    return sum(a * t * 7.85 for t, a, *_ in plates().values()) + TABLE_KG + OUTRIGGER_KG + SMALL_KG


def cost():
    c = Cost()
    for name, (t, a, cut, pierces, n) in plates().items():
        c.laser(name, "S235_sheet", t, a, cut, pierces, parts=n)
    c.mat("table RHS 160x60x6", "steel_tube", TABLE_KG * 1.08)
    c.op("table", "saw RHS to length, deburr, weld end caps", "saw_drill", 8, 10)
    c.mat("outriggers 40x40x2", "steel_tube", OUTRIGGER_KG)
    c.mat("brackets, pads, foot cross stubs", "S235_sheet", 2.2)
    c.mat("replication epoxy", "epoxy_grout", 0.6)
    c.op("outriggers", "saw and deburr", "saw_drill", 8, 5)
    c.op("table", "deburr, stress-free check, flatness sort", "assembly", 5, 10, inspect="straightedge 0.3 mm")
    c.op("table", "skim two rail-seat strips and one shoulder on the RHS underside, drill/tap rail holes, two "
         "clamp positions", "mill_large", 45, 35, direction="-Y", datum="shoulder", fixture="strap on parallels, "
         "unstressed (shim under high spots)", tool="D63 face mill, D16 end mill, drill, tap",
         tolerance="seats coplanar 0.02/400, shoulder straight 0.015", inspect="straightedge + indicator")
    c.op("headstock and tailstock holes", "drill/tap table top (through holes, from the -Y setup)", "saw_drill", 0, 8)
    c.op("bed", "tack and weld tab-and-slot box", "weld", 25, 2.2 / 0.25 + 12, fixture="slot-and-tab, flat table")
    c.op("column", "weld box to bed", "weld", 10, 1.0 / 0.25 + 8)
    c.op("headstock mount", "weld", "weld", 10, 0.5 / 0.25 + 6)
    c.op("outriggers", "weld to bed", "weld", 5, 0.4 / 0.25 + 4)
    c.op("frame", "grind weld spatter, deburr, mask pads, drill holes to template", "assembly", 10, 30)
    c.op("frame", "seal weld check, sand plugs", "assembly", 0, 8)
    c.op("Z block pads", "bolt blocks to table rails, lower table onto grout on 4 pads, cure, torque", "assembly",
         15, 30, datum="table rails", fixture="4 levelling screws, table is the master", inspect="slide force, "
         "indicator on table travel")
    c.op("X block pads", "blocks on slide rails, set square to Z with indicator, grout, torque", "assembly", 10, 30,
         fixture="3 jack screws + granite square on table", tolerance="X/Z 90 deg within 10 um/100")
    c.op("headstock", "align test bar to Z travel with indicator fixed on turret seat, grout", "assembly", 10, 35,
         fixture="4 push screws + test bar", tolerance="10 um/100 mm")
    c.op("tailstock rail", "replicate rail strip to headstock axis", "assembly", 5, 20, fixture="bar between centres")
    c.op("inspection", "travel straightness, pitch/yaw, alignment record", "inspect", 10, 25)
    c.op("table skirts and lip", "fit wiper skirts, seal bead", "assembly", 5, 12)
    c.coat_m2 = 1.3
    c.bought += [("M5-M10 fasteners, levelling screws, plugs", 12.0, "assumed")]
    c.one_time += [("CNC program + table clamps", 120.0), ("grout dams, jacks, weld template", 180.0),
                   ("test bar, shared alignment jig", 90.0)]
    return c


def delta_cost_eur():
    return [("cross-slide plate, laser + drilled, rail face replicated (assumed)", 30.0),
            ("Z saddle plate and its machining: not needed here (not added; saddle concepts must add theirs)", 0.0),
            ("Z rails 700 instead of 600 and tailstock rail strip (assumed)", 30.0),
            ("Z screw 600 long instead of about 450 (assumed)", 15.0),
            ("cable chain and high-flex spindle motor/encoder cables to the moving table (assumed)", 45.0),
            ("scanner: no cable chain (assumed)", -15.0),
            ("about 350 mm longer enclosure, tray and bench (assumed)", 60.0),
            ("spindle motor bracket on table (assumed)", 10.0),
            ("scanner splash hood / shutter for rx (assumed)", 20.0)]


CLAIMS = {
    "R10": {"ok": True, "value": "D100x100 and D40x160+centre inside 350 mm table travel; D100 swing over table "
            "(axis 110 mm above it); X travel 110", "evidence": "sketch"},
    "R11": {"ok": True, "value": "8-station disc on X slide behind the disc; slide starts 8 mm past the disc; "
            "cut/scan/master poses overlap-free, index swept volume not checked", "evidence": "sketch"},
    "R12": {"ok": True, "value": "PURPOSE met, WORDING not: scanner is on the frame, not 'on the Z saddle'; table "
            "travel takes the beam from the D96 land (z=-8) to z=244; modules clear turret, HS, TS in scan/master "
            "poses. rx sits beside the cut and needs a hood", "evidence": "sketch"},
    "R13": {"ok": True, "value": "45 deg faces; chips fall past the table lower edge (only 10 mm margin) into the tray; "
            "tailstock/headstock bases are obstacles on the table", "evidence": "sketch"},
    "R14": {"ok": True, "value": "Z rails, blocks, screw face down under the table, which is the roof, plus end/side "
            "skirts; X guides need their own bellows. Not one single continuous barrier", "evidence": "sketch"},
    "R15": {"ok": True, "value": "closed bed box about 9 L, plugs at both ends", "evidence": "sketch"},
    "R16": {"ok": True, "value": "milling pad on the slide +Z end behind turret body", "evidence": "open"},
    "R17": {"ok": True, "value": "table is the master for the block pads; headstock jacked to its own travel then "
            "grouted; repeatable by breaking out grout", "evidence": "sketch"},
    "R18": {"ok": True, "value": "quill tailstock on a rail strip on the table, parks at z 390-545; reclamp 10 um "
            "not shown", "evidence": "open"},
}


# -- scene ------------------------------------------------------------------------------------
def _p(name, color, boxes=(), opacity=1.0, kind="machined"):
    p = Part(name, kind=kind, color=color, opacity=opacity, material="steel")
    for lo, hi, *op in boxes:
        p.box(lo, hi, op=op[0] if op else "join")
    return p


def scene(pose):
    zt = {"cut": ZT_CUT, "scan": 84 + 30 + D_SCAN, "master": BEAM_MASTER + D_SCAN, "tailstock": ZT_CUT,
          "zmin": ZT_MIN, "zmax": ZT_MAX}[pose]
    tipx = 20.0 if pose == "cut" else 20.0 + 110.0
    dz = zt - ZT_CUT                                  # frame offset seen from the table
    out = spindle_parts(work=(40, 160 if pose == "tailstock" else 60))
    land = bought("master_land", "#e8e8f0")
    land.cyl([0, 0, -12], [0, 0, 1], 96, 8)
    land.cyl([0, 0, -12], [0, 0, 1], 50, 8, op="cut")
    out.append(("master_land", land, None, "spindle"))
    hsg = bought("spindle_housing", "#9aa3ad")
    hsg.cyl([0, 0, -150], [0, 0, 1], 110, 135)
    hsg.cyl([0, 0, -150], [0, 0, 1], 50, 135, op="cut")
    mount = _p("headstock_mount", "#4a6fa5", [((-80, TAB_Y[1], -150), (80, -20, -20))])
    mount.box((-80, -60, -151), (-57, -19, -19), op="cut")
    mount.box((57, -60, -151), (80, -19, -19), op="cut")
    mount.cyl([0, 0, -151], [0, 0, 1], 110, 135, op="cut")
    table = _p("table", "#7c8a99", [((TAB_X[0], TAB_Y[0], TAB_Z[0]), (TAB_X[1], TAB_Y[1], TAB_Z[1])),
                                    ((TAB_X[0] + 6, TAB_Y[0] + 6, TAB_Z[0]), (TAB_X[1] - 6, TAB_Y[1] - 6, TAB_Z[1]), "cut")])
    ts = _p("tailstock", "#8a6fb0", [((-45, TAB_Y[1] + 12, TS_Z[0]), (45, 35, TS_Z[1]))], kind="bought")
    ts.cyl([0, 0, 244], [0, 0, 1], 30, TS_Z[0] - 244)
    tsr = _p("tailstock_rail", "#c9c9c9", [((-8, TAB_Y[1], 210), (8, TAB_Y[1] + 12, TAB_Z[1]))], kind="bought")
    motor = bought("spindle_motor", "#333a44")
    motor.cyl([*MOTOR_XY, MOTOR_Z[0]], [0, 0, 1], MOTOR_D, MOTOR_Z[1] - MOTOR_Z[0])
    brk = _p("motor_bracket", "#4a6fa5", [((TAB_X[1], TAB_Y[1] - 10, -148), (MOTOR_XY[0], TAB_Y[1], -140)),
                                          ((MOTOR_XY[0] - 50, TAB_Y[1] - 10, -148), (MOTOR_XY[0] + 50, -20, -140))])
    brk.cyl([*MOTOR_XY, -149], [0, 0, 1], MOTOR_D, 10, op="cut")
    out += [("spindle_housing", hsg, None, "headstock"), ("headstock_mount", mount, None, "headstock"),
            ("table", table, None, "table"), ("tailstock", ts, None, "tailstock"),
            ("tailstock_rail", tsr, None, "tailstock"), ("spindle_motor", motor, None, "motor"),
            ("motor_bracket", brk, None, "motor")]
    for i, x in enumerate(RAIL_X):
        r = _p(f"z_rail_{i}", "#c9c9c9", [((x - 10, TAB_Y[0] - 17.5, TAB_Z[0]), (x + 10, TAB_Y[0], TAB_Z[1]))],
               kind="bought")
        out.append((r.name, r, None, "rails"))
        for j, z in enumerate(Z_BLK):
            b = _p(f"z_block_{i}{j}", "#2c2c2c", [((x - 22, TAB_Y[0] - BLK_H, z + dz - 38),
                                                   (x + 22, TAB_Y[0] - 5, z + dz + 38))], kind="bought")
            b.box((x - 10, TAB_Y[0] - 17.5, z + dz - 39), (x + 10, TAB_Y[0], z + dz + 39), op="cut")
            out.append((b.name, b, None, "rails"))
    zs = _p("z_screw", "#d0d0d0", [], kind="bought")
    zs.cyl([15, TAB_Y[0] - 21, OUT_Z[0] + dz + 70], [0, 0, 1], 16, 540)
    nut = _p("z_nut", "#888888", [((-3, TAB_Y[0] - 33, zt - 25), (33, TAB_Y[0], zt + 25))], kind="bought")
    nut.cyl([15, TAB_Y[0] - 21, zt - 26], [0, 0, 1], 16, 52, op="cut")
    zm = _p("z_motor", "#333a44", [((-10, TAB_Y[0] - 33, OUT_Z[0] + dz), (40, TAB_Y[0] - 9, OUT_Z[0] + dz + 70))], kind="bought")
    out += [("z_screw", zs, None, "rails"), ("z_nut", nut, None, "rails"), ("z_motor", zm, None, "motor")]
    # frame (stationary in reality; offset dz in table coordinates)
    bed = _p("bed", "#556070", [((BED_X[0], BED_Y[0], BED_Z[0] + dz), (BED_X[1], BED_Y[1], BED_Z[1] + dz))])
    bed.box((BED_X[0] + 4, BED_Y[0] + 4, BED_Z[0] + dz + 4), (BED_X[1] - 4, BED_Y[1] - 6, BED_Z[1] + dz - 4), op="cut")
    sand = _p("sand", "#d8c27a", [((BED_X[0] + 5, BED_Y[0] + 5, BED_Z[0] + dz + 5),
                                   (BED_X[1] - 5, BED_Y[1] - 20, BED_Z[1] + dz - 5))], opacity=0.5)
    col = _p("column", "#667388", [((COL_X[0], COL_Y[0], COL_Z[0] + dz), (COL_X[1], COL_Y[1], COL_Z[1] + dz))])
    col.box((COL_X[0] + 6, COL_Y[0], COL_Z[0] + dz + 6), (COL_X[1] - 6, COL_Y[1] - 6, COL_Z[1] + dz - 6), op="cut")
    out += [("bed", bed, None, "frame"), ("sand", sand, None, "sand"), ("column", col, None, "frame")]
    for i, x in enumerate((BED_X[0] + 10, BED_X[1] - 50)):
        o = _p(f"outrigger_{i}", "#556070", [((x, BED_Y[0] - 40, OUT_Z[0] + dz), (x + 40, BED_Y[0], OUT_Z[1] + dz))])
        out.append((o.name, o, None, "frame"))
    stubs = _p("foot_stubs", "#556070", [((FOOT_X[0], BED_Y[0] - 40, ZT_CUT + dz - 20), (BED_X[0] + 10, BED_Y[0], ZT_CUT + dz + 20)),
                                        ((BED_X[1] - 10, BED_Y[0] - 40, ZT_CUT + dz - 20), (FOOT_X[1], BED_Y[0], ZT_CUT + dz + 20))])
    out.append(("foot_stubs", stubs, None, "frame"))
    # cross slide, X guides, turret
    sh = tipx - 20.0
    slide = _p("cross_slide", "#8899aa", [((SLIDE_X[0] + sh, SLIDE_Y[0], SLIDE_Z[0] + dz),
                                          (SLIDE_X[1] + sh, SLIDE_Y[1], SLIDE_Z[1] + dz))])
    out.append(("cross_slide", slide, None, "slide"))
    for j, z in enumerate(XBLK_Z):
        r = _p(f"x_rail_{j}", "#c9c9c9", [((110, -103, z + dz - 7.5), (380, -88, z + dz + 7.5))], kind="bought")
        out.append((r.name, r, None, "rails"))
        for i, x in enumerate(XBLK_X):
            b = _p(f"x_block_{i}{j}", "#2c2c2c", [((x + sh - 30, -99, z + dz - 17), (x + sh + 30, SLIDE_Y[0], z + dz + 17))],
                   kind="bought")
            b.box((x + sh - 31, -103, z + dz - 7.5), (x + sh + 31, -88, z + dz + 7.5), op="cut")
            out.append((b.name, b, None, "rails"))
    xm = _p("x_motor", "#333a44", [((385, -103, 200 + dz), (445, -43, 260 + dz))], kind="bought")
    out.append(("x_motor", xm, None, "motor"))
    out += turret_parts((tipx, 0, zt), body_side=+1)
    beam_z = zt - D_SCAN
    out += [x for x in scanner_parts(beam_z, SCAN_AZ, SCAN_FLIP) if not (pose == "cut" and x[0] == "scan_beam")]
    # brackets from the modules down to the frame (bed front / column side)
    br = _p("scan_bracket_rx", "#2f6db3", [((-168, BED_Y[0], beam_z + 30), (-156, -21, beam_z + 70)),
                                          ((-168, BED_Y[0] - 12, beam_z + 30), (BED_X[0], BED_Y[0], ZT_CUT + dz - 40))])
    bt = _p("scan_bracket_tx", "#2a8f6a", [((100, BED_Y[1], beam_z + 20), (112, -21, beam_z + 60)),
                                          ((100, BED_Y[1], beam_z + 20), (112, BED_Y[1] + 12, BED_Z[0] + dz + 10))])
    out += [("scan_bracket_rx", br, None, "scanner"), ("scan_bracket_tx", bt, None, "scanner")]
    tray = _p("chip_tray", "#999999", [((-320, -390, -150 + dz), (-205, -382, 420 + dz))], kind="bought")
    enc = _p("enclosure", "#88bbee", [((-340, -400, -560 + dz), (480, 180, 610 + dz))], opacity=0.12, kind="bought")
    enc.box((-337, -397, -557 + dz), (477, 177, 607 + dz), op="cut")
    out += [("chip_tray", tray, None, "tray"), ("enclosure", enc, None, "enclosure")]
    return out


# touching / bolted / deliberately simplified pairs
FIT_IGNORE = [("scan_beam", "work"), ("scan_beam", "chuck"), ("scan_beam", "master_land"), ("scan_beam", "tailstock"),
              ("sand", "bed"), ("spindle_shaft", "scan_beam"), ("spindle_housing", "scan_beam"),
               ("spindle_shaft", "master_land"),   # land is the flange of the spindle nose
              ("spindle_shaft", "spindle_housing")]
