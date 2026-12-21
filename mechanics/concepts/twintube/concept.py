"""Concept 'twintube': two thick-wall square tubes along Z, laser-cut plates welded around
them, rails on flat bars replicated in epoxy against one reusable granite plate.

All dimensions below (mm, machine frame) drive the frame model, the CAD scene, mass and cost.
Variants for the iteration table: env TWINTUBE_VARIANT = rail_centre | no_webs | single250 |
flat120x60 | t8 | headstock12 | screw_on_end_plate
"""
from __future__ import annotations

import math
import os

import numpy as np

from intuilathe import units
from intuilathe.cost import Cost
from intuilathe.frame import STEEL, Model, rect, tube
from intuilathe.params import k, load
from intuilathe.scene import bought, scanner_parts, spindle_parts, turret_parts
from intuilathe.sclib import Part

# Kit workaround (see report): YAML 1.1 reads "1.0e5" as a string, so units.py fails. Same numbers, as floats.
for _e in load("components")["stiffness"].values():
    _e["k"] = float(_e["k"])

VAR = os.environ.get("TWINTUBE_VARIANT", "")
NAME = "Twin welded tubes, replicated rails, no machining"
SUMMARY = "2 x SHS 100x100x6 along Z in laser-cut plates (self-jigged, welded); rails replicated on a granite plate; spindle potted."
SLANT_DEG = 45.0

# ---- tubes (A = lower, under the axis; B = upper) ---------------------------------------
T_TOP = -160.0                                  # top face of the tubes
TUBE_T = 8.0 if VAR == "t8" else 6.0
TUBE_W, TUBE_H = (120.0, 60.0) if VAR == "flat120x60" else (100.0, 100.0)
TUBES = {"A": 40.0, "B": 240.0}                 # section centre x
if VAR == "flat120x60":
    TUBES = {"A": 30.0, "B": 240.0}
if VAR == "single250":                          # one RHS 250 x 150 x 6 replaces both (model comparison only)
    TUBE_W, TUBE_H, TUBES = 250.0, 150.0, {"A": 130.0}
TUBE_Z = (-140.0, 660.0)
TUBE_Y = T_TOP - TUBE_H / 2
# ---- rails ------------------------------------------------------------------------------
FLAT_T, EPOXY_T = 8.0, 1.0
RAIL_BASE = T_TOP + EPOXY_T + FLAT_T            # -149
XA, XB = (40.0, 240.0) if VAR == "rail_centre" else (70.0, 215.0)
if VAR == "rail_centre":
    XA = 60.0                                   # further towards -X the saddle meets the tailstock column
X_TAIL = 5.0
Z_RAIL = (60.0, 640.0)
TAIL_RAIL = (330.0, 640.0)
HGR20 = dict(rw=20.0, rh=17.5, bw=44.0, H=30.0, bl=77.0)
HGR15 = dict(rw=15.0, rh=15.0, bw=34.0, H=28.0, bl=61.0)
# ---- saddle / cross slide ------------------------------------------------------------------
SAD_Y = (RAIL_BASE + HGR20["H"], RAIL_BASE + HGR20["H"] + 16.0)      # -119 .. -103
CRS_Y = (SAD_Y[1] + HGR15["H"], SAD_Y[1] + HGR15["H"] + 20.0)        # -75 .. -55
SAD_X = (45.0, 340.0)
SAD_DZ = (20.0, 215.0)                          # relative to the tool tip plane z0
CRS_DZ = (42.0, 195.0)
ROWS = (60.0, 170.0)                            # X rails and Z blocks, relative to z0
X_SL = 135.0                                    # cross-slide centre at tool x = 20
XBLK = 45.0                                     # X blocks at X_SL +- XBLK
Z_SCREW = (140.0, -143.0)
SC_OFF = 185.0                                  # scanner beam behind the tool tip plane: tx clears the axial bars
# ---- headstock and plates -----------------------------------------------------------------
HS_Z = (-42.5, -127.5)                          # plate mid planes
HS_T = 12.0 if VAR == "headstock12" else 10.0
MID_Z, END_Z, BH_T = 300.0, 643.0, 6.0
WEB_X = (0.0, 70.0)
WEB_T = 6.0
# outline (x, y) of the headstock plates; the edge (-40,-245)-(120,-405) is the floor line x + y = -285
HS_POLY = [(-40, -245), (-59, -200), (-59, 10), (59, 10), (59, -25), (130, -145), (300, -148), (300, -270), (200, -275),
           (120, -405)]
END_POLY = [(-40, -245), (-25, -150), (305, -150), (305, -272), (200, -275), (120, -405)]
MID_POLY = [(-12, -160), (305, -160), (305, -265), (-12, -265)]   # below the flats
BORE_D = 111.0                                  # cartridge D110 potted
FLOOR = [(-40.0, -245.0), (120.0, -405.0)]


def _area(p):
    p = np.asarray(p, float)
    return 0.5 * abs(np.dot(p[:, 0], np.roll(p[:, 1], -1)) - np.dot(p[:, 1], np.roll(p[:, 0], -1)))


def _windows():
    return TUBE_W * TUBE_H * len(TUBES)


def plate_list():
    """(name, z mid, thickness, outline, net area mm2)"""
    bore = math.pi / 4 * BORE_D ** 2 * 0.75     # open cradle, about 3/4 of the circle is cut out of the outline
    return [("hs_front", HS_Z[0], HS_T, HS_POLY, _area(HS_POLY) - _windows() - bore),
            ("hs_rear", HS_Z[1], HS_T, HS_POLY, _area(HS_POLY) - _windows() - bore),
            ("bh_mid", MID_Z, BH_T, MID_POLY, _area(MID_POLY) - _windows() - 100 * 30),
            ("end_plate", END_Z, BH_T, END_POLY, _area(END_POLY) - _windows())]


def tube_sec():
    return tube(TUBE_W, TUBE_H, TUBE_T)


# ======================================= frame model ===========================================
# Local compliance of the rail seat, per block (hand calculation):
#  normal (y): top wall as a strip clamped between the side walls, span 94, t 6, effective length 150
#   (block 77 + spread through 10 mm flat and rail): delta/P = a^3 b^3 / (3 E I L^3), I = 150*6^3/12.
#   a = 17 (rail 17 from the wall mid plane): 610 N/um clamped; halved for wall rotation -> 300 N/um.
#   a = b = 47 (rail on the tube centre): 128 clamped -> 64 N/um.
#  lateral (x): section racking. Closed square frame, delta = F h^3/(24 E I), h 94, I = 200*6^3/12:
#   21 N/um; only about 1/4 of a top-face force is distortional (assumed), rest is beam shear/torsion -> 80 N/um.
#  Both scale with t^3. Epoxy 1 mm x 40 x 150 (E 5 GPa) is 30 000 N/um: neglected.
def seat_k(x_rail):
    tx = TUBES["A"] if (len(TUBES) == 1 or abs(x_rail - TUBES["A"]) < abs(x_rail - TUBES["B"])) else TUBES["B"]
    a = TUBE_W / 2 - TUBE_T / 2 - abs(x_rail - tx)
    span = TUBE_W - TUBE_T
    a = max(min(a, span / 2), 8.0)
    ky = 3 * 205e3 * (150 * TUBE_T ** 3 / 12) * span ** 3 / (a ** 3 * (span - a) ** 3) * 0.5
    kx = 80e3 * (TUBE_T / 6) ** 3 * (94 / (TUBE_H - TUBE_T)) ** 3
    return kx, ky


def build_model(z_from_jaws=40.0):
    m = Model()
    z0 = units.chuck_face_z() + z_from_jaws      # tool tip plane
    rows = [z0 + r for r in ROWS]
    tz = sorted({TUBE_Z[0], HS_Z[1], HS_Z[0], MID_Z, END_Z, TUBE_Z[1], *rows})
    for t, x in TUBES.items():
        for i, z in enumerate(tz):
            m.node(f"{t}{i}", (x, TUBE_Y, z))
        for i in range(len(tz) - 1):
            m.beam(f"{t}{i}", f"{t}{i + 1}", tube_sec(), group="tubes", ref=(1, 0, 0))
    at = lambda t, z: f"{t if len(TUBES) > 1 else 'A'}{tz.index(z)}"
    xmid = sum(TUBES.values()) / len(TUBES)
    # transverse plates tie the tubes (mid and end): in-plane height x thickness in z
    for z, nm in ((MID_Z, "mid"), (END_Z, "end")):
        m.node(f"bh_{nm}", (xmid, TUBE_Y, z))
        for t in TUBES:
            if np.linalg.norm(m.nodes[at(t, z)] - m.nodes[f"bh_{nm}"]) > 1:
                m.beam(at(t, z), f"bh_{nm}", rect(TUBE_H, BH_T), group="bulkheads", ref=(0, 1, 0))
            else:
                m.rigid(at(t, z), f"bh_{nm}")
    # headstock: two plates in x-y, two y-z webs, the cartridge housing between them
    for nm, z in (("f", HS_Z[0]), ("r", HS_Z[1])):
        m.node(f"hs_{nm}", (0, 0, z))
        m.node(f"seat_{nm}", (0, 0, -35.0 if nm == "f" else -135.0))
        # plate ligament + potting: ring of t-thick plate around the housing, in plane (assumed 600 N/um);
        # out of plane, 4 ring segments of 60 x t over 25 mm: 4*3EI/L^3 = 4*3*205e3*(60*t^3/12)/25^3
        kz = 4 * 3 * 205e3 * (60 * HS_T ** 3 / 12) / 25 ** 3
        m.spring(f"seat_{nm}", f"hs_{nm}", [600e3, 600e3, kz, 5e8, 5e8, 5e8], group="headstock seat")
        m.beam(at("A", z), f"hs_{nm}", rect(150, HS_T), group="headstock plates", ref=(1, 0, 0))
        if len(TUBES) > 1:
            m.beam(at("B", z), f"hs_{nm}", rect(80, HS_T), group="headstock plates", ref=(0.6, -0.8, 0))
            m.beam(at("A", z), at("B", z), rect(TUBE_H, HS_T), group="headstock plates", ref=(0, 1, 0))
    m.beam("hs_r", "hs_f", tube(100, 100, 12), group="headstock plates", ref=(0, 1, 0))   # steel housing D110
    if VAR != "no_webs":
        for x in WEB_X:                          # webs as their two shear diagonals (6 x 40)
            for a, b, za, zb in (("r", "f", HS_Z[1], HS_Z[0]), ("f", "r", HS_Z[0], HS_Z[1])):
                m.beam(at("A", za), f"hs_{b}", rect(40, WEB_T), group="headstock webs", ref=(0, 0, 1),
                       p1=(x, T_TOP, za), p2=(x, -55, zb))
    wk, pt = units.add_spindle_and_work(m, "seat_f", "seat_r", z_from_jaws=z_from_jaws)

    # -- saddle: grid of plate strips, 16 thick ----------------------------------------------
    xs = [XA, X_SL - XBLK, X_SL + XBLK, XB]
    ys = sum(SAD_Y) / 2
    for i, x in enumerate(xs):
        for j, z in enumerate(rows):
            m.node(f"s{i}{j}", (x, ys, z))
    for j in (0, 1):
        for i in range(3):
            m.beam(f"s{i}{j}", f"s{i + 1}{j}", rect(70, 16), group="saddle", ref=(0, 0, 1))
    for i in range(4):
        m.beam(f"s{i}0", f"s{i}1", rect(60, 16), group="saddle", ref=(1, 0, 0))
    # -- Z blocks and rail seats --------------------------------------------------------------
    for i, x, t in ((0, XA, "A"), (3, XB, "B")):
        kx, ky = seat_k(x)
        for j, z in enumerate(rows):
            m.node(f"rs{t}{j}", (x, RAIL_BASE, z))
            m.spring(f"rs{t}{j}", at(t, z), [kx, ky, 2000e3, 2e8, 2e8, 2e8], at=(x, RAIL_BASE, z), group="rail seat wall")
            units.add_block(m, f"s{i}{j}", f"rs{t}{j}", (x, RAIL_BASE + 15, z), k("rail_block_20") * 1e3, (0, 0, 1),
                            "Z blocks")
    # Z screw: nut hangs from the saddle into the tube gap, fixed bearing on the end plate
    m.node("zfix", (Z_SCREW[0], Z_SCREW[1], END_Z))
    # Z screw fixed bearing: 10 mm block carried by two x-z gussets welded along the inner tube walls, so the
    # thrust goes into the walls as in-plane shear (not through the 6 mm end plate). Hand value: two 6 mm
    # gussets 40 x 60, shear G t h / L = 79e3*6*60/40 = 700 kN/mm each; wall local give assumed -> 150 N/um total.
    if VAR == "screw_on_end_plate":
        m.rigid("zfix", "bh_end")
    else:
        for t in TUBES:
            m.spring("zfix", at(t, END_Z), [20e3, 20e3, 75e3, 1e8, 1e8, 1e8], group="screw bearing gussets")
    m.spring("s10", "zfix", [0, 0, k("screw_axial_z") * 1e3], at=(Z_SCREW[0], Z_SCREW[1], z0 + 115), group="Z screw")
    # -- cross slide -------------------------------------------------------------------------
    yc = sum(CRS_Y) / 2
    m.node("cs", (X_SL, yc, z0 + 115))
    for i, x in enumerate((X_SL - XBLK, X_SL + XBLK)):
        for j, z in enumerate(rows):
            m.node(f"c{i}{j}", (x, yc, z))
            m.beam("cs", f"c{i}{j}", rect(60, 20), group="cross slide", ref=(0, 1, 0))
            units.add_block(m, f"c{i}{j}", f"s{i + 1}{j}", (x, SAD_Y[1] + 14, z), k("rail_block_15") * 1e3, (1, 0, 0),
                            "X blocks")
    for i in (0, 1):
        m.beam(f"c{i}0", f"c{i}1", rect(60, 20), group="cross slide", ref=(1, 0, 0))
    m.spring("cs", "s10", [k("screw_axial_x") * 1e3], at=(X_SL, SAD_Y[1] + 14, z0 + 115), group="X screw")
    tip = units.add_turret(m, "cs", pt)
    # -- lumped masses -------------------------------------------------------------------------
    m.node("m_x", (SAD_X[1] + 30, ys + 20, z0 + 115))
    m.rigid("m_x", "s31")
    m.mass("m_x", 2.0, size=(60, 60, 100))
    m.node("m_scan", (-20, -60, z0 - 100))
    m.rigid("m_scan", "s00")
    m.mass("m_scan", 2.6, size=(250, 80, 180))
    m.mass("zfix", 2.0)
    m.mass("cs", 1.0)
    m.mass("s10", 1.5)
    m.mass("s21", 1.5)
    m.mass(at("B", HS_Z[1]), 7.0, at=(240, -130, -100))      # spindle motor on the upper tube
    for z in (HS_Z[1], END_Z):
        units.feet(m, at("A", z), [(x, y, z) for x, y in FLOOR])
    return m, tip, wk, pt


STRUCTURE_GROUPS = ({"bulkheads"} if len(TUBES) > 1 else set()) | ({"screw bearing gussets"} if VAR != "screw_on_end_plate" else set()) | {"tubes", "headstock plates", "headstock seat", "saddle", "cross slide",
                    "rail seat wall"} | ({"headstock webs"} if VAR != "no_webs" else set())


# ======================================= mass and cost ===========================================
def _tube_kg_per_m():
    return tube_sec().A * 7850e-6 * 0.97        # corner radii about -3 % (EN 10219 section tables, unverified)


def _masses():
    L = (TUBE_Z[1] - TUBE_Z[0]) / 1000
    d = {"tubes": len(TUBES) * L * _tube_kg_per_m()}
    for n, _, t, _, a in plate_list():
        d[n] = a * t * 7850e-9
    d["webs"] = 2 * 75 * 120 * WEB_T * 7850e-9
    d["flats"] = (2 * (Z_RAIL[1] - Z_RAIL[0]) * 40 + (TAIL_RAIL[1] - TAIL_RAIL[0]) * 30) * FLAT_T * 7850e-9
    d["caps"] = 2 * len(TUBES) * TUBE_W * TUBE_H * 3 * 7850e-9
    d["motor_and_screw_brackets"] = 1.2
    return d


def mass_structure_kg():
    return sum(_masses().values()) + 0.4        # epoxy, feet, screws


def cost():
    c = Cost()
    M = _masses()
    L = (TUBE_Z[1] - TUBE_Z[0]) / 1000
    c.mat("tubes (6 m bar, 5 % offcut)", "steel_tube", M["tubes"] * 1.05)
    c.op("tubes", "saw to length, deburr, drain/fill holes", "saw_drill", 10, 6 * len(TUBES))
    for n, _, t, poly, a in plate_list():
        p = np.asarray(poly, float)
        per = float(np.linalg.norm(p - np.roll(p, -1, 0), axis=1).sum()) / 1000
        cut = per + len(TUBES) * 2 * (TUBE_W + TUBE_H) / 1000 + (0.35 if n.startswith("hs") else 0)
        bbox = np.prod(p.max(0) - p.min(0)) * 1e-6
        # sheet charged on the true outline plus windows (nesting 70 %)
        c.laser(n, "S355_plate" if t >= 12 else "S235_sheet", int(t), min(bbox, _area(poly) * 1e-6), cut, 4,
                utilisation=0.7)
    c.laser("webs+brackets", "S235_sheet", 6, 0.05, 2.0, 12, parts=6)
    c.laser("end caps", "S235_sheet", 3, len(TUBES) * 0.022, 1.0 * len(TUBES), 8, parts=4)
    c.op("plates", "deslag, deburr", "saw_drill", 5, 14)
    c.mat("flats cold drawn 40x8, 30x8", "cold_drawn_flat", M["flats"] * 1.05)
    c.op("flats", "cut, drill M5/M4 using the rail as template, tap (31 holes), degrease", "saw_drill", 15, 30)
    # tab-and-slot: tubes pass through the plate windows, webs tab into both headstock plates
    c.weld("frame", 1.9 if len(TUBES) > 1 else 1.5, fit_min=30)
    c.op("frame", "dress, degrease, mask seats", "assembly", 0, 15)
    c.coat_m2 = len(TUBES) * 2 * (TUBE_W + TUBE_H) / 1000 * L + sum(2 * a for *_, a in plate_list()) * 1e-6
    c.op("rails", "screw 3 rails to flats, set head-down on granite plate against ground spacers", "assembly", 20, 25)
    c.op("rails", "abrade, mix and apply epoxy, lower frame onto stops, clamp; later lift off", "assembly", 10, 35)
    c.op("rails", "straightness / coplanarity / parallelism record", "inspect", 10, 20)
    c.op("headstock", "cradle cartridge on jack screws, indicate test bar from saddle, dam and pot", "assembly", 15, 45)
    c.op("headstock", "check spindle to Z over 100 mm after cure", "inspect", 0, 10)
    c.op("seal", "bond end caps, fit fill and drain plugs, leak check", "assembly", 5, 15)
    c.bought += [("epoxy 0.6 kg + release agent", 12.0, "assumed"), ("4 levelling feet", 10.0, "assumed"),
                 ("fill/drain plugs, sealant", 6.0, "assumed"), ("rail, jack and foot screws", 6.0, "assumed")]
    c.one_time += [("granite surface plate 630x400 DIN 876 grade 0 (reused)", 280.0),
                   ("ground spacers, test bar share", 60.0), ("weld stops and lifting jig, laser cut", 60.0),
                   ("laser and weld programs", 50.0)]
    return c


def delta_cost_eur():
    return [("saddle 16 mm + cross slide 20 mm laser plates, tapped, rails replicated on the same plate (assumed)", 95.0),
            ("third rail HGR15 340 + 2 blocks as tailstock way (assumed)", 30.0),
            ("telescopic/bellows cover for the lower Z rail and screw (assumed)", 40.0),
            ("scanner L-bracket 12 mm (assumed)", 10.0)]


CLAIMS = {
    "R10": {"ok": True, "value": "D100x100 chuck, D40x160 centre at z 244; X tip -10..100; Z tip 84..429 (345) on 580 rails", "evidence": "sketch"},
    "R11": {"ok": True, "value": "common 8-station disc; swept volume of the other stations not checked", "evidence": "open"},
    "R12": {"ok": True, "value": "azimuth 90: rx on -X, tx on +X, beam 185 mm behind the tool; master D96 flange at z -12..-4; exact overlap check in cut, scan, master, end poses", "evidence": "sketch"},
    "R13": {"ok": True, "value": "chips fall towards -X/-Y past the lower tube into a level tray; 45 deg faces; plate windows welded shut", "evidence": "sketch"},
    "R14": {"ok": True, "value": "rails and Z screw at x>=45 behind one telescopic cover (not modelled)", "evidence": "sketch"},
    "R15": {"ok": True, "value": "2 closed tubes, 12.4 L, about 20 kg dry sand, plug top and bottom", "evidence": "calculated"},
    "R16": {"ok": True, "value": "cross slide pads free on +X of the turret; not checked", "evidence": "open"},
    "R17": {"ok": True, "value": "rails copy a grade 0 plate; spindle jacked and potted to the test bar; re-do by heat release of epoxy", "evidence": "sketch"},
    "R18": {"ok": True, "value": "own replicated HGR15 way at x=5, column |x|<=40; reclamp 10 um untested", "evidence": "open"},
}


# ============================================ scene =============================================
def _P(name, color, kind="machined", opacity=1.0):
    return Part(name, kind=kind, color=color, opacity=opacity, material="steel")


def _xy_prism(P, poly, z, t, op="join"):
    P.prism([0, 0, z - t / 2], [1, 0, 0], [0, 1, 0], [(float(x), float(y)) for x, y in poly], t, op=op)


def _uv(u0, u1, v0, v1):
    """World-level rectangle (u horizontal to the rear, v up) as machine x, y points."""
    a = math.radians(SLANT_DEG)
    return [(u * math.cos(a) + v * math.sin(a), -u * math.sin(a) + v * math.cos(a))
            for u, v in ((u0, v0), (u1, v0), (u1, v1), (u0, v1))]


def scene(pose):
    z_tip = {"cut": 124.0, "scan": units.chuck_face_z() + 30 + SC_OFF, "master": -8.0 + SC_OFF, "tailstock": 244.0}[pose]
    x_tip = 20.0 if pose in ("cut", "tailstock") else 100.0
    out = []

    def add(P, group):
        out.append((P.name, P, None, group))

    z0, z1 = TUBE_Z
    for t, x in TUBES.items():
        P = _P(f"tube_{t}", "#4d6a86")
        P.box([x - TUBE_W / 2, T_TOP - TUBE_H, z0], [x + TUBE_W / 2, T_TOP, z1])
        P.box([x - TUBE_W / 2 + TUBE_T, T_TOP - TUBE_H + TUBE_T, z0 - 1],
              [x + TUBE_W / 2 - TUBE_T, T_TOP - TUBE_T, z1 + 1], op="cut")
        add(P, "structure")
        S = _P(f"sand_{t}", "#d9c48c", opacity=0.6)
        S.box([x - TUBE_W / 2 + TUBE_T, T_TOP - TUBE_H + TUBE_T, z0], [x + TUBE_W / 2 - TUBE_T, T_TOP - TUBE_T, z1])
        add(S, "sand")
        for nm, za, zb in (("lo", z0 - 3, z0), ("hi", z1, z1 + 3)):
            C = _P(f"cap_{t}_{nm}", "#33485c")
            C.box([x - TUBE_W / 2, T_TOP - TUBE_H, za], [x + TUBE_W / 2, T_TOP, zb])
            add(C, "structure")
    for n, z, t, poly, _ in plate_list():
        P = _P(n, "#5f7f9e")
        _xy_prism(P, poly, z, t)
        for x in TUBES.values():
            P.box([x - TUBE_W / 2, T_TOP - TUBE_H, z - t], [x + TUBE_W / 2, T_TOP, z + t], op="cut")
        if n.startswith("hs"):
            P.cyl([0, 0, z - t], [0, 0, 1], BORE_D, 2 * t, op="cut")
        if n in ("bh_mid", "end_plate"):
            P.box([105, -185 if n == "bh_mid" else Z_SCREW[1] - 9, z - t], [180, -140 if n == "bh_mid" else Z_SCREW[1] + 9, z + t], op="cut")
        add(P, "structure")
    for i, x in enumerate(WEB_X):
        W = _P(f"web_{i}", "#5f7f9e")
        W.box([x - 3, T_TOP, HS_Z[1] + HS_T / 2], [x + 3, -57, HS_Z[0] - HS_T / 2])
        add(W, "structure")
    H = bought("spindle_housing", "#77828c")
    H.cyl([0, 0, -135], [0, 0, 1], 110, 115)
    H.cyl([0, 0, -136], [0, 0, 1], 50, 117, op="cut")
    add(H, "spindle")
    out += spindle_parts()
    Ld = bought("master_land", "#e6e6e6")
    Ld.cyl([0, 0, -12], [0, 0, 1], 96, 8)
    add(Ld, "spindle")

    def rail(nm, x, ybase, zs, g):
        R = bought(nm, "#c9ced3")
        R.box([x - g["rw"] / 2, ybase, zs[0]], [x + g["rw"] / 2, ybase + g["rh"], zs[1]])
        add(R, "rails")

    def block(nm, x, ybase, z, g):
        B = bought(nm, "#2f343a")
        B.box([x - g["bw"] / 2, ybase + 4.6, z - g["bl"] / 2], [x + g["bw"] / 2, ybase + g["H"], z + g["bl"] / 2])
        B.box([x - g["rw"] / 2, ybase, z - g["bl"]], [x + g["rw"] / 2, ybase + g["rh"], z + g["bl"]], op="cut")
        add(B, "rails")

    for nm, x, zs, g, w in (("A", XA, Z_RAIL, HGR20, 40), ("B", XB, Z_RAIL, HGR20, 40), ("T", X_TAIL, TAIL_RAIL, HGR15, 30)):
        F = _P(f"flat_{nm}", "#9aa3ab")
        F.box([x - w / 2, T_TOP + EPOXY_T, zs[0]], [x + w / 2, RAIL_BASE, zs[1]])
        add(F, "structure")
        rail(f"rail_{nm}", x, RAIL_BASE, zs, g)
    for t, x in (("A", XA), ("B", XB)):
        for j, r in enumerate(ROWS):
            block(f"zblk_{t}{j}", x, RAIL_BASE, z_tip + r, HGR20)
    # saddle and X axis
    S = _P("saddle", "#8c9bab")
    S.box([SAD_X[0], SAD_Y[0], z_tip + SAD_DZ[0]], [SAD_X[1], SAD_Y[1], z_tip + SAD_DZ[1]])
    add(S, "saddle")
    xs = X_SL + (x_tip - 20)
    for j, r in enumerate(ROWS):
        R = bought(f"xrail_{j}", "#c9ced3")
        R.box([SAD_X[0], SAD_Y[1], z_tip + r - 7.5], [SAD_X[1] - 5, SAD_Y[1] + 15, z_tip + r + 7.5])
        add(R, "rails")
        for i, dx in enumerate((-XBLK, XBLK)):
            B = bought(f"xblk_{i}{j}", "#2f343a")
            B.box([xs + dx - 30, SAD_Y[1] + 4.6, z_tip + r - 17], [xs + dx + 30, CRS_Y[0], z_tip + r + 17])
            B.box([xs + dx - 40, SAD_Y[1], z_tip + r - 7.5], [xs + dx + 40, SAD_Y[1] + 15, z_tip + r + 7.5], op="cut")
            add(B, "rails")
    C = _P("cross_slide", "#a9b6c4")
    C.box([xs - 80, CRS_Y[0], z_tip + CRS_DZ[0]], [xs + 80, CRS_Y[1], z_tip + CRS_DZ[1]])
    add(C, "cross")
    Sx = bought("x_screw", "#d0d4d8")
    Sx.cyl([SAD_X[0] + 10, SAD_Y[1] + 14, z_tip + 115], [1, 0, 0], 16, SAD_X[1] - SAD_X[0] - 10)
    add(Sx, "screws")
    Mx = bought("x_motor", "#222222")
    Mx.box([SAD_X[1], SAD_Y[0], z_tip + 85], [SAD_X[1] + 70, SAD_Y[0] + 57, z_tip + 145])
    add(Mx, "motors")
    Sz = bought("z_screw", "#d0d4d8")
    Sz.cyl([Z_SCREW[0], Z_SCREW[1], 50], [0, 0, 1], 16, END_Z + 20 - 50)
    add(Sz, "screws")
    N = bought("z_nut_bracket", "#666e76")
    N.box([Z_SCREW[0] - 22, Z_SCREW[1] - 14, z_tip + 90], [Z_SCREW[0] + 22, SAD_Y[0], z_tip + 140])
    N.cyl([Z_SCREW[0], Z_SCREW[1], z_tip + 80], [0, 0, 1], 16.2, 70, op="cut")
    add(N, "screws")
    Mz = bought("z_motor", "#222222")
    Mz.box([Z_SCREW[0] - 28, Z_SCREW[1] - 28, END_Z + 22], [Z_SCREW[0] + 28, Z_SCREW[1] + 28, END_Z + 110])
    add(Mz, "motors")
    Ms = bought("spindle_motor", "#222222")
    Ms.box([180, -130, -275], [290, -20, -140])
    add(Ms, "motors")
    # tailstock
    block_z = (378.0, 442.0)
    for i, z in enumerate(block_z):
        block(f"tblk_{i}", X_TAIL, RAIL_BASE, z, HGR15)
    T = bought("tailstock", "#7d8791")
    T.box([-30, RAIL_BASE + 28, 345], [40, -105, 470])
    T.box([-25, -106, 345], [25, 0, 465])
    T.cyl([0, 0, 306], [0, 0, 1], 60, 150)
    T.cyl([0, 0, 260], [0, 0, 1], 28, 50)
    T.cone([0, 0, 244], [0, 0, 1], 1, 24, 17)
    add(T, "tailstock")
    # turret
    out += turret_parts((x_tip, 0.0, z_tip))
    # scanner and bracket
    bz = z_tip - SC_OFF
    out += scanner_parts(bz, 90)
    Br = _P("scan_bracket", "#c46a2a")
    arm = (z_tip - 125, z_tip - 90)             # crosses under the part; clear of headstock plate and tailstock
    y0, y1 = SAD_Y[1], SAD_Y[1] + 7.5           # below the turret disc (y = -95)
    Br.box([-160, y0, arm[0]], [130, y1, arm[1]])
    Br.box([45, y0, arm[0]], [92, y1, z_tip + 40])      # x <= 92 clears radial tools over the whole X travel
    Br.box([-150, y1 - 1, arm[0]], [-80, -21, arm[1]])
    Br.box([75, y1 - 1, arm[0]], [125, -21, arm[1]])
    add(Br, "saddle")
    # chip tray (level) and sheet enclosure outline
    Tr = _P("chip_tray", "#b0742f")
    _xy_prism(Tr, _uv(-170, 130, -200, -150), 285, 630)
    _xy_prism(Tr, _uv(-167, 127, -197, -140), 285, 624, op="cut")
    add(Tr, "tray")
    E = _P("enclosure", "#9fd0ff", opacity=0.12)
    _xy_prism(E, _uv(-240, 450, -215, 330), 240, 1040)
    _xy_prism(E, _uv(-238, 448, -213, 328), 240, 1036, op="cut")
    add(E, "enclosure")
    return out


FIT_IGNORE = (
    # sand fills the tubes; cap/sand share faces only
    # screws run through their nuts, saddle and blocks (nut pocket not modelled)
    ("x_screw", "saddle"), ("x_screw", "cross_slide"), ("x_screw", "x_motor"), ("x_screw", "xblk_00"), ("x_screw", "xblk_01"),
    ("z_screw", "z_motor"),
    # the light sheet ends on its target; in the cutting poses the scanner is off and the sheet meets the headstock
    ("scan_beam", "work"), ("scan_beam", "spindle_shaft"), ("scan_beam", "master_land"), ("scan_beam", "spindle_housing"),
    ("scan_beam", "hs_front"), ("scan_beam", "hs_rear"), ("scan_beam", "chuck"), ("scan_beam", "web_0"), ("scan_beam", "web_1"),
)
