"""monoplate: one hot-rolled S355 plate is the whole precision bed. Only two Z rail strips, one rail
shoulder, two tailstock strips and the tapped holes are machined (one face, one clamping). Behind it a
3 mm folded sheet box, stitch welded on BEFORE machining. Headstock and tailstock heights are not
machined: they are set on a test bar and cast in place with filled epoxy (replication)."""
from __future__ import annotations

import math

import numpy as np

from intuilathe import scene as S
from intuilathe.cost import Cost
from intuilathe.frame import STEEL, Model, Section, rect, tube
from intuilathe.params import k, load
from intuilathe.sclib import Part
from intuilathe.units import add_block, add_spindle_and_work, add_turret, feet

# kit workaround: PyYAML reads "1.0e5" as a string; same values, converted to float
for _v in load("components")["stiffness"].values():
    _v["k"] = float(_v["k"])

NAME = "Monoplate"
SUMMARY = "15 mm S355 plate, strip-milled on one face, welded sheet box behind, replicated head and tailstock"
SLANT_DEG = 45.0

# ---- dimensions (machine frame, mm) ---------------------------------------------------------
T_PLATE, T_BOX, BOX_D = 12.0, 2.0, 80.0
Y_FACE = -145.0                       # plate front face
Y_BACK = Y_FACE - T_PLATE
PL_X, PL_Z = (-90.0, 245.0), (0.0, 680.0)     # main plate
HD_X, HD_Z = (-75.0, 75.0), (-170.0, 0.0)     # headstock tongue of the same plate
BOX_X = (-80.0, 235.0)
WEBS_X = (-55.0, 55.0, 205.0)         # webs under both headstock foot edges and beside the Z rails
ZR_X = (65.0, 215.0)                  # Z rail centres
ZR_Z = (70.0, 670.0)
ZB_DZ = (80.0, 190.0)                # Z block centres relative to the tool plane z0
XB_Z = (62.0, 142.0)                   # X rail z positions relative to z0
XB_X = (-50.0, 50.0)                  # X block x positions relative to the turret axis
BEAM_D = 190.0                        # scanner beam this far headstock-side of the tool plane
SCAN_AZ = 60.0
# headstock cradles (8 mm laser plates welded to a box), cartridge cast into them
HS_HW, HS_Z = 58.0, (-158.0, -22.0)
HS_T = 8.0
EPOXY = 1.5
TS_Z, TS_HW = (285.0, 385.0), 36.0
RHO = 7850.0
# local plate bending, hand calc: point load in a clamped plate, w = P a^2/(16 pi D),
# D = E t^3/(12(1-nu^2)) = 205e3*15^3/10.92 = 6.34e7 Nmm; a = 75 (half web spacing, conservative,
# the webs are only 15 mm from the rails) -> k = 16 pi D / a^2 = 5.7e5 N/mm
D_PL = 205e3 * T_PLATE**3 / (12 * (1 - 0.3**2))
K_SEAT = 16 * math.pi * D_PL / 75.0**2
# headstock foot: its two long edges sit on the webs at x = +-55, so the foot couple goes into the webs
# in plane. One web in compression k = E t L / h = 205e3*3*136/80 = 1.0e6 N/mm; couple of two webs
# 110 apart: k_theta = k s^2/2 = 6.3e9 Nmm/rad; taken as 4e9 (assumed loss in welds and epoxy)
K_FOOT_ROT = 4e9
T_SADDLE = 21.0                       # fills the gap from the Z block tops (y -115) to -94


def _area_plate():
    return (PL_X[1] - PL_X[0]) * (PL_Z[1] - PL_Z[0]) + (HD_X[1] - HD_X[0]) * (HD_Z[1] - HD_Z[0])


def bed_section():
    """Plate + back sheet + 4 walls (2 sides, 2 webs) as one beam along Z. local y = X, z = Y."""
    w = BOX_X[1] - BOX_X[0]
    parts = [(PL_X[1] - PL_X[0], T_PLATE, -T_PLATE / 2), (w, T_BOX, -T_PLATE - BOX_D + T_BOX / 2)]
    parts += [(T_BOX, BOX_D - T_BOX, -T_PLATE - (BOX_D - T_BOX) / 2)] * (2 + len(WEBS_X))
    A = sum(b * h for b, h, _ in parts)
    yc = sum(b * h * y for b, h, y in parts) / A
    Ix = sum(b * h**3 / 12 + b * h * (y - yc) ** 2 for b, h, y in parts)
    xs = [(PL_X[0] + PL_X[1]) / 2, (BOX_X[0] + BOX_X[1]) / 2, BOX_X[0], *WEBS_X, BOX_X[1]]
    xc = sum(b * h * x for (b, h, _), x in zip(parts, xs)) / A
    Iy = sum(h * b**3 / 12 + b * h * (x - xc) ** 2 for (b, h, _), x in zip(parts, xs))
    hm = BOX_D + T_PLATE / 2 - T_BOX / 2
    J = 4 * (w * hm) ** 2 / (w / T_PLATE + w / T_BOX + 2 * hm / T_BOX)
    sec = Section(A, Iy, Ix, J, parts[0][0] * T_PLATE * 0.8, 4 * T_BOX * BOX_D)
    return sec, xc, Y_FACE + yc


def build_model(z_from_jaws=40.0):
    m = Model()
    sec, xc, yc = bed_section()
    z0 = 84.0 + z_from_jaws
    zb = [z0 + d for d in ZB_DZ]
    zs = [z0 + 135]                                  # Z screw nut
    stations = sorted({-135.0, -35.0, -160.0, 20.0, 660.0, *zb, *zs})
    for z in stations:
        m.node(f"bed{z:g}", (xc, yc, z))
    for a, b in zip(stations, stations[1:]):
        m.beam(f"bed{a:g}", f"bed{b:g}", sec, group="bed", ref=(1, 0, 0))
    feet(m, f"bed{-160:g}", [(-70, yc - 80, -160), (220, yc - 80, -160)])
    feet(m, f"bed{660:g}", [(-70, yc - 80, 660), (220, yc - 80, 660)])

    # headstock: each bearing plane = one half of the welded cradle box, foot on the plate
    hs_sec = tube((HS_Z[1] - HS_Z[0]) / 2, 2 * HS_HW, HS_T)   # b along Z, h along X
    for tag, z in (("f", -35.0), ("r", -135.0)):
        m.node(f"foot_{tag}", (0, Y_FACE, z))
        m.node(f"seat_{tag}", (0, Y_FACE, z))
        m.node(f"hs_{tag}", (0, 0, z))
        m.rigid(f"seat_{tag}", f"bed{z:g}")
        m.spring(f"foot_{tag}", f"seat_{tag}", [1e6, 5e5, 1e6, K_FOOT_ROT / 2, K_FOOT_ROT / 2, K_FOOT_ROT / 2],
                 group="headstock foot")
        m.beam(f"foot_{tag}", f"hs_{tag}", hs_sec, group="headstock", ref=(0, 0, 1))
        m.node(f"cart_{tag}", (0, 0, z))
        # cast epoxy film 1.5 mm, E 6 GPa, half cylinder r55 x 30: E A/t = 2e7 N/mm, E r^2 A/(2t) = 3e10;
        # taken as 5e6 / 2e9 (assumed interface loss, straps preloaded)
        m.spring(f"cart_{tag}", f"hs_{tag}", [5e6] * 3 + [2e9] * 3, group="headstock epoxy")
    m.beam("cart_r", "cart_f", tube(90, 90, 20), group="headstock", ref=(0, 1, 0))
    contact_node, pt = add_spindle_and_work(m, "cart_f", "cart_r", work_d=40.0, z_from_jaws=z_from_jaws)

    # saddle on 4 Z blocks
    xa = 135.0
    m.node("sad", (140, -104.5, z0 + 135))
    for i, x in enumerate(ZR_X):
        for j, z in enumerate(zb):
            n = f"{i}{j}"
            m.node(f"zsad{n}", (x, -104.5, z))
            m.node(f"zrail{n}", (x, -127, z))
            m.node(f"zbed{n}", (x, -127, z))
            m.rigid(f"zbed{n}", f"bed{z:g}")
            m.spring(f"zrail{n}", f"zbed{n}", [1e6, K_SEAT, 1e6, 1e9, 1e9, 1e9], group="rail seats")
            add_block(m, f"zsad{n}", f"zrail{n}", (x, -127, z), k("rail_block_20"), (0, 0, 1), "z blocks")
            m.beam("sad", f"zsad{n}", rect(90, T_SADDLE), group="saddle", ref=(0, 0, 1) if x != 140 else (1, 0, 0))
    for i in range(2):          # saddle plate: edge strips across the X direction
        m.beam(f"zsad0{i}", f"zsad1{i}", rect(90, T_SADDLE), group="saddle", ref=(0, 0, 1))
    for i in range(2):
        m.beam(f"zsad{i}0", f"zsad{i}1", rect(90, T_SADDLE), group="saddle", ref=(1, 0, 0))
    m.node("zs_sad", (140, -125, z0 + 135))
    m.node("zs_bed", (140, -125, z0 + 135))
    m.rigid("zs_bed", f"bed{z0 + 135:g}")
    m.rigid("sad", "zs_sad", group="saddle")
    m.spring("zs_sad", "zs_bed", [0, 0, k("screw_axial_z")], group="z screw")

    # cross slide on 4 X blocks
    m.node("cs", (xa, -62, z0 + 100))
    for i, dx in enumerate(XB_X):
        for j, dz in enumerate(XB_Z):
            n = f"{i}{j}"
            p = (xa + dx, -82, z0 + dz)
            m.node(f"xcs{n}", (p[0], -62, p[2]))
            m.node(f"xsad{n}", (p[0], -104.5, p[2]))
            m.beam("sad", f"xsad{n}", rect(90, T_SADDLE), group="saddle", ref=(1, 0, 0) if abs(p[2] - z0 - 135) > 1 else (0, 0, 1))
            add_block(m, f"xcs{n}", f"xsad{n}", p, k("rail_block_15"), (1, 0, 0), "x blocks")
            m.beam("cs", f"xcs{n}", rect(80, 15), group="cross slide", ref=(1, 0, 0))
    m.node("xs_cs", (xa, -82, z0 + 100))
    m.node("xs_sad", (xa, -82, z0 + 100))
    m.rigid("cs", "xs_cs", group="cross slide")
    m.rigid("sad", "xs_sad", group="saddle")
    m.spring("xs_cs", "xs_sad", [k("screw_axial_x")], group="x screw")
    tip = add_turret(m, "cs", tuple(pt))
    m.mass("sad", 2.0, at=(330, -104.5, z0 + 50))            # X motor
    m.mass("sad", 2.6 + 1.5, at=(40, 60, z0 - BEAM_D))     # scanner + bridge
    m.mass(f"bed{660:g}", 2.0, at=(140, -125, 700))        # Z motor
    m.mass(f"bed{20:g}", 4.0, at=(0, -50, 330))            # tailstock
    return m, tip, contact_node, pt


STRUCTURE_GROUPS = {"bed", "headstock", "headstock foot", "headstock epoxy", "rail seats", "saddle"}


def masses():
    """Stationary structure, kg, from the dimensions above."""
    r = RHO * 1e-9
    w, L = BOX_X[1] - BOX_X[0], PL_Z[1] - PL_Z[0]
    plate = _area_plate() * T_PLATE * r
    box = (w * (L + 140) + 4 * BOX_D * L + 2 * w * BOX_D + 2 * 150 * BOX_D) * T_BOX * r
    hs = (2 * (2 * HS_HW * 130 - math.pi * 56.5**2 / 2) * HS_T + 2 * (HS_Z[1] - HS_Z[0]) * 85 * HS_T
          + (HS_Z[1] - HS_Z[0]) * 2 * HS_HW * HS_T * 0.3) * r
    return {"plate": plate, "box": box, "headstock cradle": hs, "straps, feet, plugs": 1.5, "epoxy": 0.4}


def mass_structure_kg():
    return sum(masses().values())


def cost():
    c = Cost()
    ms = masses()
    w = BOX_X[1] - BOX_X[0]
    c.laser("plate", "S355_plate", int(T_PLATE), _area_plate() * 1e-6, 2.6, 45, utilisation=0.85)
    c.laser("box", "S235_sheet", int(T_BOX), ms["box"] / (T_BOX * 1e-3 * RHO), 9.0, 30, parts=4)
    c.bends("box", 8)
    c.laser("headstock cradle", "S235_sheet", 8, ms["headstock cradle"] / (8e-3 * RHO), 2.8, 10, parts=5)
    c.weld("headstock cradle", 0.6, 7.0, setup_min=15)
    c.weld("bed (box stitched to plate, before machining)", 1.4, 8.0)
    # one clamping on a 600 x 400 mill: 3 support points + jacks, then clamp without pulling the bow flat
    mc = dict(process="mill_small", direction="+Y", datum="master rail strip", fixture="3 jacks + 4 toe clamps")
    c.op("plate", "load, shim at jacks, probe high/low points, unload", setup_min=40, run_min=8, **mc)
    c.op("plate", "2 rail strips 24 x 510 + 1 shoulder, 2 tailstock strips x 300: rough + finish", setup_min=0,
         run_min=14, tool="D40 face mill, D12 shoulder", tolerance="flat/straight 0.015", **mc)
    c.op("plate", "spot, drill, tap 30 x M5/M6/M8 (rails, screw ends, tailstock clamp)", setup_min=0, run_min=14, **mc)
    c.op("plate", "deburr, stone strips, oil", "assembly", 0, 5)
    c.op("headstock", "set cartridge over test bar (jacks), dam, pour epoxy, strap, release", "assembly", 10, 25,
         tolerance="0.010/100 to Z", inspect="indicator on saddle")
    c.op("tailstock seat", "pot quill housing on alignment bar", "assembly", 5, 10)
    c.op("bed", "feet, fill/drain plugs, seam seal", "assembly", 5, 8)
    c.op("bed", "strip straightness/flatness, record", "inspect", 10, 8)
    c.coat_m2 = 0.75
    c.material.append(("epoxy (filled casting resin, both mounts)", "epoxy_grout", 0.4))
    c.bought += [("jack grub screws, strap bolts, plugs, rubber feet", 7.0, "assumed")]
    c.one_time += [("mill program + 3-point fixture plate", 250.0), ("test bar D25 x 300 and pour dams", 120.0),
                   ("weld jig", 100.0)]
    return c


def delta_cost_eur():
    return [("saddle + cross slide, 16/15 mm plate with one-side milling, assumed", 70.0),
            ("scanner bridge: bent 4 mm sheet, assumed", 18.0),
            ("tailstock riser body and sole (cold drawn flat), assumed", 30.0),
            ("Z rails 600 long as in components.yaml; no extra", 0.0)]


CLAIMS = {
    "R10": {"ok": True, "value": "D100x100 chuck; D40x160 to the centre; Z tool plane 84..434; X tip -5..150", "evidence": "sketch"},
    "R11": {"ok": True, "value": "shared 8-station disc, not swept", "evidence": "open"},
    "R12": {"ok": True, "value": "azimuth 60, beam 190 mm ahead of the tool; master land at z -8; bridge over the work; CAD poses cut/scan/master", "evidence": "sketch"},
    "R13": {"ok": True, "value": "plate at 45 deg, nothing upward-facing below the axis but tailstock strips; chips to tray under lower edge", "evidence": "sketch"},
    "R14": {"ok": True, "value": "Z rails and screw uphill of the axis behind one sheet cover; tailstock strips are wet (no rail there)", "evidence": "sketch"},
    "R15": {"ok": True, "value": "closed box behind the plate, about 14 L = 22 kg sand", "evidence": "calculated"},
    "R16": {"ok": True, "value": "cross slide top/back reserved", "evidence": "sketch"},
    "R17": {"ok": True, "value": "rails from one clamping; spindle and quill cast to a test bar, can be chipped out and recast", "evidence": "sketch"},
    "R18": {"ok": True, "value": "manual quill on 2 strips against a milled shoulder; reclamp 10 um untested", "evidence": "open"},
}

_M, _T = "#7b8794", "#4f6d8a"


def _box(name, lo, hi, color=_M, opacity=1.0, group="structure"):
    p = Part(name, kind="machined", color=color, opacity=opacity)
    p.box(list(lo), list(hi))
    return (name, p, None, group)


def scene(pose):
    zc = {"cut": 124.0, "scan": 114.0 + BEAM_D, "master": -8.0 + BEAM_D, "tailstock": 244.0}[pose]
    z0 = zc
    xt = {"cut": 20.0, "scan": 150.0, "master": 150.0, "tailstock": 20.0}[pose]
    xa = xt + 115
    out = []
    pl = Part("plate", kind="machined", color="#6b7785")
    pl.box([PL_X[0], Y_BACK, PL_Z[0]], [PL_X[1], Y_FACE, PL_Z[1]])
    pl.box([HD_X[0], Y_BACK, HD_Z[0]], [HD_X[1], Y_FACE, HD_Z[1]])
    out.append(("plate", pl, None, "structure"))
    yb = Y_BACK - BOX_D
    bx = Part("box", kind="machined", color="#8b7765")
    bx.box([BOX_X[0], yb, -150], [BOX_X[1], Y_BACK, 670])
    bx.box([BOX_X[0] + 2, yb + 2, -148], [BOX_X[1] - 2, Y_BACK + 1, 668], op="cut")
    for x in WEBS_X:
        bx.box([x - 1.0, yb + 2, -148], [x + 1.0, Y_BACK, 668])
    out.append(("box", bx, None, "structure"))
    out.append(_box("sand", (BOX_X[0] + 4, yb + 4, -146), (WEBS_X[0] - 2, Y_BACK - 8, 666), "#d9c27a", 0.6, "sand"))
    for i, (xx, zz) in enumerate(((-75, -150), (195, -150), (-75, 630), (195, 630))):
        out.append(_box(f"foot{i}", (xx, yb - 30, zz), (xx + 35, yb, zz + 35), "#333333"))
    hs = Part("headstock", kind="machined", color="#557a55")
    yf = Y_FACE + EPOXY
    hs.prism([0, 0, HS_Z[0]], [1, 0, 0], [0, 1, 0],
             [(-HS_HW, yf), (HS_HW, yf), (HS_HW, -77), (31, -33), (-31, -33), (-HS_HW, -77)], HS_Z[1] - HS_Z[0])
    hs.cyl([0, 0, HS_Z[0] - 2], [0, 0, 1], 110 + 2 * EPOXY, HS_Z[1] - HS_Z[0] + 4, op="cut")
    hs.box([-HS_HW + HS_T, yf + HS_T, HS_Z[0] + HS_T], [HS_HW - HS_T, -66, HS_Z[1] - HS_T], op="cut")
    out.append(("headstock", hs, None, "headstock"))
    cart = Part("cartridge", kind="bought", color="#9aa3ad")
    cart.cyl([0, 0, -150], [0, 0, 1], 110, 128)
    cart.cyl([0, 0, -152], [0, 0, 1], 50.2, 132, op="cut")
    out.append(("cartridge", cart, None, "headstock"))
    out += S.spindle_parts(work=(40, 160))
    land = Part("master_land", kind="bought", color="#ffcc00")
    land.cyl([0, 0, -12], [0, 0, 1], 96, 8)
    out.append(("master_land", land, None, "spindle"))
    for i, x in enumerate(ZR_X):
        out.append(_box(f"zrail{i}", (x - 10, Y_FACE, ZR_Z[0]), (x + 10, Y_FACE + 17.5, ZR_Z[1]), "#b8bec5", 1, "rails"))
        for j, dz in enumerate(ZB_DZ):
            b = Part(f"zblock{i}{j}", kind="bought", color="#c96a2b")
            b.box([x - 22, Y_FACE + 5, z0 + dz - 38], [x + 22, -115, z0 + dz + 38])
            b.box([x - 10.1, Y_FACE, z0 + dz - 40], [x + 10.1, Y_FACE + 17.6, z0 + dz + 40], op="cut")
            out.append((b.name, b, None, "rails"))
    sad = Part("saddle", kind="machined", color=_T)
    sad.box([40, -115, z0 + 42], [345, -94, z0 + 230])
    sad.box([150, -120, z0 + 42], [185, -114, z0 + 70])                      # step down to the tongue
    sad.box([150, -140, z0 - 195], [185, -119.5, z0 + 70])                   # tongue under the turret sweep
    out.append(("saddle", sad, None, "saddle"))
    for j, dz in enumerate(XB_Z):
        out.append(_box(f"xrail{j}", (42, -94, z0 + dz - 7.5), (343, -81, z0 + dz + 7.5), "#b8bec5", 1, "rails"))
        for i, dx in enumerate(XB_X):
            b = Part(f"xblock{i}{j}", kind="bought", color="#c96a2b")
            b.box([xa + dx - 28, -90, z0 + dz - 17], [xa + dx + 28, -70, z0 + dz + 17])
            b.box([xa + dx - 30, -94, z0 + dz - 7.6], [xa + dx + 30, -80.9, z0 + dz + 7.6], op="cut")
            out.append((b.name, b, None, "rails"))
    out.append(_box("cross_slide", (xa - 75, -70, z0 + 42), (xa + 75, -55, z0 + 180), "#6f93b8", 1, "cross"))
    zscrew = Part("z_screw", kind="bought", color="#d0d0d0")
    zscrew.cyl([140, -127, 80], [0, 0, 1], 16, 610)
    out.append(("z_screw", zscrew, None, "screws"))
    out.append(_box("z_motor", (112, -144.5, 690), (168, -88, 770), "#222222", 1, "motors"))
    out.append(_box("x_motor", (345, -94, z0 + 75), (415, -38, z0 + 131), "#222222", 1, "motors"))
    out.append(_box("spindle_pulley_guard", (-45, -45, -215), (45, 45, -181), "#444444", 1, "motors"))
    out += S.turret_parts((xt, 0, z0))
    # tailstock: welded riser on a sole, quill cast into the top
    tz = TS_Z
    out.append(_box("ts_sole", (-TS_HW, Y_FACE, tz[0]), (TS_HW, Y_FACE + 15, tz[1]), "#557a55", 1, "tailstock"))
    out.append(_box("ts_column", (-25, Y_FACE + 15, tz[0] + 10), (25, -26, tz[1] - 10), "#557a55", 1, "tailstock"))
    q = Part("ts_head", kind="machined", color="#557a55")
    q.box([-TS_HW, -26, tz[0]], [TS_HW, 10, tz[1]])
    q.cyl([0, 0, tz[0] - 1], [0, 0, 1], 35.2, tz[1] - tz[0] + 2, op="cut")
    out.append(("ts_head", q, None, "tailstock"))
    cen = Part("ts_quill", kind="bought", color="#b8bec5")
    cen.cyl([0, 0, 262], [0, 0, 1], 35, 123)
    cen.cone([0, 0, 244], [0, 0, 1], 0.5, 18, 18)
    out.append(("ts_quill", cen, None, "tailstock"))
    bz = z0 - BEAM_D
    out += S.scanner_parts(bz, SCAN_AZ)
    br = Part("scan_bridge", kind="machined", color="#8a5fb0")
    br.box([170, -119.5, z0 - 195], [182, 160, z0 - 162])
    br.box([-110, 150, z0 - 195], [182, 160, z0 - 162])
    out.append(("scan_bridge", br, None, "scanner"))
    out.append(_box("tray", (-260, yb - 90, -150), (-130, yb - 86, 680), "#777777", 0.8, "tray"))
    for n, lo, hi in (("encl_back", (-270, yb - 95, -225), (420, yb - 93, 800)),
                      ("encl_end_l", (-270, yb - 92, -225), (420, 190, -223)),
                      ("encl_end_r", (-270, yb - 92, 798), (420, 190, 800)),
                      ("encl_front", (-270, 190, -225), (420, 192, 800))):
        out.append(_box(n, lo, hi, "#88ccee", 0.12, "enclosure"))
    return out


FIT_IGNORE = [
    ("spindle_shaft", "cartridge"),     # bearings inside the cartridge, simplified
    ("spindle_shaft", "spindle_pulley_guard"),
    ("chuck", "work"),                  # clamped
    ("master_land", "spindle_shaft"),   # one part with the shaft nose
    ("z_screw", "z_motor"),             # coupling
    ("ts_quill", "work"),               # centre in the centre hole
    ("x_motor", "saddle"),              # bolted flange
    ("cartridge", "scan_beam"), ("work", "scan_beam"), ("spindle_shaft", "scan_beam"), ("master_land", "scan_beam"),   # light
]
