"""foldbox: slanted closed box of laser-cut, press-brake-bent S235 sheet with internal webs and
bulkheads (tab and slot), MAG stitch welded, sand filled. No machining of the frame: rail seats and
the spindle cradle are replicated after welding with steel-filled epoxy against one ground master.
All stiffness values are calculated from the kit springs plus the assumed local springs below."""
from __future__ import annotations

import math
import os

import numpy as np

from intuilathe.cost import Cost
from intuilathe.frame import Model, Section, rect
from intuilathe.params import k, load
from intuilathe import scene as S
from intuilathe.sclib import Part
from intuilathe.units import add_spindle_and_work, add_turret, add_block, feet, chuck_face_z

NAME = "foldbox"
SUMMARY = "Closed bent-sheet box, stitch welded, seats replicated in filled epoxy against one master; sand filled."
SLANT_DEG = 45.0

# ---- dimensions, mm (machine frame) ------------------------------------------------------
Y_SEAT = -153.0               # rail mounting plane (axis - turret/slide/rail stack)
GROUT = 4.0                   # nominal replication layer (covers weld distortion, assumed +-2)
Y_TOP = Y_SEAT - GROUT        # top face of the top skin
DEPTH = 100.0                 # box depth, outside
Y_BOT = Y_TOP - DEPTH
X0, X1 = -70.0, 320.0         # box width along X (slant direction)
Z0, Z1 = -175.0, 475.0        # box length
T_TOP, T_BOT, T_SIDE, T_WEB, T_BH = 3.0, 2.0, 2.0, 3.0, 2.0
BAR_W, BAR_T = 30.0, 8.0      # tapped bar behind the top skin under each rail (preload path)
X_RAILS = (110.0, 280.0)      # Z rails
X_TAIL = 35.0                 # tailstock rail
WEBS = (X_TAIL, *X_RAILS)     # one longitudinal web directly under each rail
BULKHEADS = (-141.0, -55.0, 140.0, 330.0)   # transverse diaphragms; first two under the headstock
PED_X = 62.0                  # headstock pedestal half width (side walls)
PED_Z = (-144.0, -50.0)       # pedestal outer z faces (scanner reaches back to z = -44)
T_CRADLE, T_PEDSIDE = 6.0, 4.0
T_WEDGE = 4.0
FLOOR_U = -290.0              # world height of the feet plane under the spindle axis
OPEN = bool(os.environ.get("FOLDBOX_OPEN"))   # comparison only: bottom skin removed

# local springs, N/um (hand calcs)
K_SEAT = 700.0   # web in plane under a block: E*t*b/h = 205e3*3*150/120 = 770; grout 4 mm (E 10 GPa assumed) 3700
K_FOOTY = 300.0  # pedestal wall foot on a bulkhead: E*t*b/h = 205e3*3*60/120 = 300
K_FOOTX = 250.0  # in-plane shear top skin/bulkhead (assumed)
K_FOOTZ = 250.0  # thrust: top skin in-plane, G*t*b/L = 79e3*3*~1 (assumed, same as K_FOOTX)
K_CRADLE = 600.0  # grouted cartridge under two straps, radial (assumed, interface dominated)

# kit bug workaround: PyYAML reads "1.0e5" (no exponent sign) as a string; coerce to float
for _e in load("components")["stiffness"].values():
    _e["k"] = float(_e["k"])

E_STEEL_RHO = 7850.0
ca, sa = math.cos(math.radians(SLANT_DEG)), math.sin(math.radians(SLANT_DEG))


def su(s, u):
    """world (depth-to-rear s, height u) -> machine (x, y)."""
    return (s * ca + u * sa, -s * sa + u * ca)


def s_u(x, y):
    return (x * ca - y * sa, x * sa + y * ca)


def plates():
    """(name, lo, hi) of every axis-aligned steel plate: single source of CAD, mass and cost."""
    yi_t, yi_b = Y_TOP - T_TOP, Y_BOT + T_BOT
    p = [("skin_top", (X0, yi_t, Z0), (X1, Y_TOP, Z1)),
         ("side_lo", (X0, yi_b, Z0), (X0 + T_SIDE, yi_t, Z1)),
         ("side_hi", (X1 - T_SIDE, yi_b, Z0), (X1, yi_t, Z1))]
    if not OPEN:
        p.append(("skin_bot", (X0, Y_BOT, Z0), (X1, yi_b, Z1)))
    xs = [X0 + T_SIDE] + [v for x in WEBS for v in (x - BAR_W / 2, x + BAR_W / 2)] + [X1 - T_SIDE]
    for i, z in enumerate((Z0 + T_BH / 2, *BULKHEADS, Z1 - T_BH / 2)):
        for j in range(0, len(xs), 2):  # bulkhead pieces between the webs (CAD); one laser part slotted over the webs
            hi_y = yi_t
            p.append((f"bulk{i}_{j // 2}", (xs[j], yi_b, z - T_BH / 2), (xs[j + 1], hi_y, z + T_BH / 2)))
    for i, x in enumerate(WEBS):
        p.append((f"web{i}", (x - T_WEB / 2, yi_b, Z0), (x + T_WEB / 2, yi_t - BAR_T, Z1)))
    return p


def bars():
    return [(f"bar{i}", (x - BAR_W / 2, Y_TOP - T_TOP - BAR_T, max(Z0, -40) if x != X_TAIL else 180.0),
             (x + BAR_W / 2, Y_TOP - T_TOP, Z1 - T_BH)) for i, x in enumerate(WEBS)]


def vol(lo, hi):
    return float(np.prod(np.array(hi) - np.array(lo)))


def plate_kg():
    kg = {n: vol(lo, hi) * 1e-9 * E_STEEL_RHO for n, lo, hi in plates() + bars()}
    # bars and webs replace bulkhead material where they pass (notches): neglected, conservative
    return kg


def cradle_area_m2():
    """One cradle plate: 150 wide x (Y_TOP..0) minus the semicircle R58."""
    return (150 * -Y_TOP - math.pi * 58**2 / 2) * 1e-6


def pedestal_kg():
    return (2 * cradle_area_m2() * T_CRADLE + 2 * (-30 - Y_TOP) * (PED_Z[1] - PED_Z[0] - 2 * T_CRADLE) * T_PEDSIDE * 1e-6 + 0) * 7.85


def wedge_poly():
    a, b = s_u(X0, Y_BOT), s_u(X1, Y_BOT)
    return [(X0, Y_BOT), (X1, Y_BOT), su(b[0] + WEDGE_SPREAD, FLOOR_U), su(a[0] - WEDGE_SPREAD, FLOOR_U)]


def wedge_area_m2():
    p = np.array(wedge_poly())
    x, y = p[:, 0], p[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(y, 1)) - np.dot(y, np.roll(x, 1))) * 1e-6


WEDGE_Z = (-60.0, 360.0)
WEDGE_SPREAD = 80.0  # feet moved out past the box corners (rocking mode)
WEDGE_OPEN = 0.5  # fraction of the wedge plate left after the lightening window


def wedge_kg():
    return 2 * wedge_area_m2() * WEDGE_OPEN * T_WEDGE * 7.85


def grout_volume_cm3():
    rails = 2 * 560 * 24 + 1 * 260 * 24
    return (rails * GROUT + 2 * 182 * 40 * 3) / 1000


def mass_structure_kg():
    return sum(plate_kg().values()) + pedestal_kg() + wedge_kg() + grout_volume_cm3() * 2.5e-3 + 1.2  # straps, feet, screws


# ---- model -------------------------------------------------------------------------------
def box_section() -> Section:
    """Section of the box about its centroid: local y = machine X, local z = machine Y."""
    W, H = X1 - X0, DEPTH
    rects = []  # (x centre rel, y centre rel, bx, hy)
    xc, yc = (X0 + X1) / 2, (Y_TOP + Y_BOT) / 2
    for n, lo, hi in plates() + bars():
        if n.startswith("bulk"):
            continue
        rects.append(((lo[0] + hi[0]) / 2 - xc, (lo[1] + hi[1]) / 2 - yc, hi[0] - lo[0], hi[1] - lo[1]))
    A = sum(b * h for _, _, b, h in rects)
    ybar = sum(b * h * y for _, y, b, h in rects) / A
    xbar = sum(b * h * x for x, _, b, h in rects) / A
    Iy = sum(b * h**3 / 12 + b * h * (y - ybar) ** 2 for _, y, b, h in rects)   # bending in Y
    Iz = sum(h * b**3 / 12 + b * h * (x - xbar) ** 2 for x, _, b, h in rects)   # bending in X
    wm, hm = W - T_SIDE, H - (T_TOP + T_BOT) / 2
    if OPEN:
        J = sum(max(b, h) * min(b, h) ** 3 / 3 for _, _, b, h in rects)
    else:
        J = 4 * (wm * hm) ** 2 / (wm / T_TOP + wm / T_BOT + 2 * hm / T_SIDE)
    Ay = W * (T_TOP + (0 if OPEN else T_BOT))
    Az = DEPTH * (2 * T_SIDE + 3 * T_WEB)
    return Section(A, Iy, Iz, J, Ay, Az)


def build_model(z_from_jaws=40.0, z0=None, xt=20.0):
    m = Model()
    xc, yc = (X0 + X1) / 2, (Y_TOP + Y_BOT) / 2
    zc = chuck_face_z() + z_from_jaws          # tool z
    zs = (zc + 52, zc + 130)                   # Z block centres
    zbed = sorted({Z0 + 20, *PED_Z, -55.0, *zs, zc + 91, 140.0, 330.0, Z1 - 30})
    bed = {}
    for z in zbed:
        bed[z] = m.node(f"bed{z:.0f}", (xc, yc, z))
    sec = box_section()
    for a, b in zip(zbed, zbed[1:]):
        m.beam(bed[a], bed[b], sec, group="box", ref=(1, 0, 0))
    # headstock: feet of the pedestal on the two bulkheads, pedestal as a welded tube, grouted cradle
    zpm = (PED_Z[0] + PED_Z[1]) / 2
    m.node("ped_base", (0, Y_TOP, zpm))
    m.node("ped_top", (0, -55, zpm))
    for z in (PED_Z[0] + T_CRADLE / 2, PED_Z[1] - T_CRADLE / 2):
        zb = PED_Z[0] if z < zpm else PED_Z[1]
        for x in (-PED_X, PED_X):
            m.spring("ped_base", bed[zb], [K_FOOTX * 1e3, K_FOOTY * 1e3, K_FOOTZ * 1e3], at=(x, Y_TOP, z), group="headstock foot")
    ix = (PED_Z[1] - PED_Z[0])
    ped = _tube(2 * PED_X, ix, T_CRADLE, T_PEDSIDE)
    m.beam("ped_base", "ped_top", ped, group="pedestal", ref=(1, 0, 0))
    for n, z in (("hf", -50.0), ("hr", -130.0)):
        m.node(n, (0, 0, z))
        m.node(n + "c", (0, 0, z))
        m.rigid("ped_top", n + "c")
        m.spring(n, n + "c", [K_CRADLE * 1e3, K_CRADLE * 1e3, K_CRADLE * 0.25e3, 1e8, 1e8, 1e9], group="cradle joint")
    cart = rect(80, 80)  # d110/d50 cartridge, taken as an 80 square bar (less than the real tube)
    m.beam("hr", "hf", cart, group="cartridge", ref=(0, 1, 0))
    work, pt = add_spindle_and_work(m, "hf", "hr", z_from_jaws=z_from_jaws)
    # saddle (steel plate 20 mm) and cross slide
    t = load("components")["turret"]
    z0 = zc if z0 is None else z0
    ax = xt + t["tip_r"]
    zsm = zc + 91
    xs_nodes = sorted({X_RAILS[0], ax - 48, ax, 195.0, ax + 48, X_RAILS[1]})
    sad = {x: m.node(f"sad{x:.0f}", (x, -113, zsm)) for x in xs_nodes}
    for a, b in zip(xs_nodes, xs_nodes[1:]):
        m.beam(sad[a], sad[b], rect(160, 20), group="saddle", ref=(0, 0, 1))
    kz = 1 / (1 / k("rail_block_20") + 1 / (K_SEAT * 1e3))   # k() is already N/mm
    for x in X_RAILS:
        for z in zs:
            add_block(m, sad[x], bed[z], (x, -135, z), kz, (0, 0, 1), "Z blocks + seat")
    m.spring(sad[195.0], bed[zsm], [0, 0, k("screw_axial_z")], at=(195, -138, zsm), group="screw z")
    m.node("xs", (ax, -65, zc + 100))
    for x in (ax - 48, ax + 48):
        for z in (zc + 62, zc + 150):
            add_block(m, "xs", sad[x], (x, -89, z), k("rail_block_15"), (1, 0, 0), "X blocks")
    m.spring("xs", sad[ax], [k("screw_axial_x"), 0, 0], at=(ax, -89, zc + 100), group="screw x")
    m.node("xs_top", (ax, -55, zc + 100))
    # 20 mm plate: out of plane (ky, rx, rz) soft, in plane (kx, kz, ry) stiff; assumed hand values
    m.spring("xs", "xs_top", [5e6, 1.5e6, 5e6, 5e8, 5e9, 5e8], at=(ax, -60, zc + 100), group="cross slide plate")
    add_turret(m, "xs_top", pt)
    m.mass(sad[195.0], 7.0, size=(260, 20, 160))     # saddle plate + blocks
    m.mass("xs", 4.0, size=(160, 20, 130))
    m.mass(sad[X_RAILS[0]], load("components")["scanner"]["mass"], at=(0, 0, zc + 40))
    m.mass(sad[X_RAILS[1]], 2.0)                                   # X motor
    m.mass(bed[zbed[-1]], 2.0, at=(195, -135, Z1 + 40))            # Z motor
    m.mass(bed[PED_Z[1]], 2.0, at=(135, -105, -110))               # spindle motor (kit says ~2 kg)
    # structure mass lumped along the bed (the beam carries its own steel)
    extra = mass_structure_kg() - sum(plate_kg().values()) + sum(v for n, v in plate_kg().items() if n.startswith("bulk"))
    for z in zbed:
        m.mass(bed[z], extra / len(zbed), size=(300, 150, 0))
    pts = []
    for z, b in ((WEDGE_Z[0], bed[zbed[0]]), (WEDGE_Z[1], bed[zbed[-1]])):
        for x, y in wedge_poly()[2:]:
            feet(m, b, [(x, y, z)])
    return m, "tip", work, pt


def _tube(bx, hz, t_end, t_side):
    """Pedestal cross section (normal to Y): local y = X (width bx), local z = Z (length hz)."""
    from intuilathe.frame import tube
    return tube(bx, hz, t_end, t_side)


STRUCTURE_GROUPS = {"box", "headstock foot", "pedestal", "cradle joint", "saddle", "cross slide plate"}


# ---- cost --------------------------------------------------------------------------------
def cost() -> Cost:
    c = Cost()
    kg = plate_kg()
    by_t = {}
    cut = pierce = 0.0
    npl = 0
    for n, lo, hi in plates() + bars():
        d = sorted(np.array(hi) - np.array(lo))
        t = d[0]
        if n.startswith("bulk"):
            key = "bulk"
        else:
            key = n
        by_t.setdefault(int(round(t)), [0.0, 0.0])
        by_t[int(round(t))][0] += d[1] * d[2] * 1e-6
        by_t[int(round(t))][1] += 2 * (d[1] + d[2]) * 1.3 * 1e-3    # +30 % for tabs, slots, windows
    by_t.setdefault(6, [0.0, 0.0])
    by_t[6][0] += 2 * 150 * -Y_TOP * 1e-6
    by_t[6][1] += 2 * 0.95
    by_t.setdefault(4, [0.0, 0.0])
    by_t[4][0] += 2 * wedge_area_m2() + 2 * 0.094 * 0.127
    by_t[4][1] += 2 * 2.8 + 2 * 0.5
    pierces = {3: 90, 8: 50, 6: 6, 4: 12}
    for t, (a, ln) in sorted(by_t.items()):
        c.laser(f"sheet {t} mm", "S355_plate" if t == 8 else "S235_sheet", t, a, ln, pierces.get(t, 20), parts=6 if t == 3 else 3,
                setup_min=10)
    c.bends("skins (top+sides U blank, bottom flanges)", 4, setup_min=15)
    c.bends("bulkhead flanges, pedestal, wedges", 12, setup_min=20)
    c.op("rail bars", "tap 27 x M5 in laser-cut pilot holes (tapping arm)", "saw_drill", 10, 10)
    c.weld("box", 2.4, fit_min=20)          # tab and slot self-jigging; stitches 25/150, no welds needed for alignment
    c.weld("pedestal, wedges", 0.8, fit_min=8)
    c.op("box", "grind proud tabs on top face, deburr", "assembly", 0, 10)
    c.op("box", "seal seams and sand ports (sealant bead)", "assembly", 0, 10)
    c.op("seats", "abrade, degrease, chase threads, dam tape", "assembly", 0, 15)
    c.op("master", "clean, release agent, hang 3 rails on master, check with indicator", "assembly", 15, 20)
    c.op("seats", "set box on 3 jacks, apply paste, lower master and spindle, gauge gap", "assembly", 0, 25)
    c.op("seats", "lift master after 24 h, trim flash, torque rail bolts, straps", "assembly", 0, 15)
    c.op("seats", "inspect rail straightness/twist and spindle-Z with test bar", "inspect", 10, 20)
    c.op("sand", "fill and close (dry sand, at site or end of line)", "assembly", 0, 8)
    c.mat("replication paste", "epoxy_grout", grout_volume_cm3() * 2.5e-3 * 1.3)
    c.bought += [("replication paste premium over kit grout price (steel filled, ~EUR 40/kg)",
                  grout_volume_cm3() * 2.5e-3 * 1.3 * 31, "assumed"),
                 ("release agent, dam tape, sealant", 4.0, "assumed"),
                 ("2 headstock straps, 4 M8", 6.0, "assumed"),
                 ("4 levelling feet", 8.0, "assumed"),
                 ("sand 50 kg", 6.0, "assumed")]
    c.one_time += [("master plate 620x260x25 S355, stress relieved, ground 2 faces, drilled", 420.0),
                   ("ground straight edge + spindle test bar + V datum blocks", 330.0),
                   ("master proving (CMM or granite plate check)", 100.0),
                   ("laser/brake programs, drawings, welding sequence trial", 180.0)]
    c.coat_m2 = 2 * (X1 - X0) * (Z1 - Z0) * 1e-6 + 2 * DEPTH * (Z1 - Z0) * 1e-6 + 0.35
    return c


def delta_cost_eur():
    return [("third rail 260 mm + 2 blocks + manual rail clamp for the tailstock (assumed)", 45.0),
            ("saddle and cross slide plates, faces milled (assumed, not part of the frame)", 90.0),
            ("way roof sheet over Z rails (assumed)", 12.0),
            ("scanner C bracket, 8 mm laser cut (assumed)", 10.0)]


CLAIMS = {
    "R10": {"ok": True, "value": "D100x100 chuck, D40x160 centre, X tip -10..120, Z tool 0..230", "evidence": "sketch"},
    "R11": {"ok": True, "value": "kit 8-station turret; swept volume not checked", "evidence": "open"},
    "R12": {"ok": True, "value": "scan/master/cut poses overlap-free; beam at z=-8 reads D96 land; continuous travel not swept", "evidence": "sketch"},
    "R13": {"ok": True, "value": "45 deg skin, chips leave over lower edge into tray; tail rail and seat edge are ledges", "evidence": "open"},
    "R14": {"ok": False, "value": "Z rails can be roofed; tailstock rail sits in the chip fall", "evidence": "open"},
    "R15": {"ok": True, "value": "~29 L cells between webs/bulkheads, fill ports upper end, drain lower", "evidence": "sketch"},
    "R16": {"ok": True, "value": "cross slide pad reserved, not modelled", "evidence": "open"},
    "R17": {"ok": True, "value": "set by master; correct by re-replicating a seat (4 h work + 24 h cure) or shimming rail", "evidence": "open"},
    "R18": {"ok": True, "value": "tailstock on own replicated rail at x=35; reclamp repeat not tested", "evidence": "open"},
}


# ---- scene -------------------------------------------------------------------------------
def _box(name, lo, hi, color="#7d8a96", opacity=1.0, kind="machined"):
    p = Part(name, kind=kind, color=color, opacity=opacity)
    p.box(lo, hi)
    return (name, p, None)


def _prism_xy(name, pts, za, zb, color, opacity=1.0, group="structure"):
    p = Part(name, kind="machined", color=color, opacity=opacity)
    p.prism([0, 0, za], [1, 0, 0], [0, 1, 0], [tuple(map(float, q)) for q in pts], zb - za)
    return (name, p, None, group)


POSES = {"cut": (124.0, 20.0), "scan": (124.0, 120.0), "master": (2.0, 120.0), "tailstock": (230.0, 120.0)}


def scene(pose):
    z0, xt = POSES[pose]
    beam = z0 - 10
    t = load("components")["turret"]
    ax = xt + t["tip_r"]
    out = []
    for n, lo, hi in plates() + bars():
        col = "#5f7183" if n.startswith("skin") or n.startswith("side") else "#93a1ad"
        out.append((*_box(n, lo, hi, col), "structure"))
    # sand cells
    zs = [Z0 + T_BH, *[v for z in BULKHEADS for v in (z - T_BH / 2, z + T_BH / 2)], Z1 - T_BH]
    xs = [X0 + T_SIDE, *[v for x in WEBS for v in (x - BAR_W / 2, x + BAR_W / 2)], X1 - T_SIDE]
    for i in range(0, len(zs), 2):
        for j in range(0, len(xs), 2):
            out.append((*_box(f"sand{i}_{j}", (xs[j], Y_BOT + T_BOT, zs[i]), (xs[j + 1], Y_TOP - T_TOP - 1, zs[i + 1]),
                              "#c8b47a", 0.35), "sand"))
    # pedestal: two cradle plates with R58 cut, two side walls, cartridge, straps
    a = np.linspace(math.pi, 2 * math.pi, 17)
    cradle = [(-75, Y_TOP), (75, Y_TOP), (75, 0)] + [(58 * math.cos(q), 58 * math.sin(q)) for q in a[::-1]] + [(-75, 0)]
    for i, za in enumerate((PED_Z[0], PED_Z[1] - T_CRADLE)):
        out.append(_prism_xy(f"cradle{i}", cradle, za, za + T_CRADLE, "#4d6070"))
    for i, x in enumerate((-PED_X - T_PEDSIDE / 2, PED_X - T_PEDSIDE / 2)):
        out.append((*_box(f"pedside{i}", (x, Y_TOP, PED_Z[0] + T_CRADLE), (x + T_PEDSIDE, -40, PED_Z[1] - T_CRADLE), "#4d6070"), "structure"))
    cart = Part("cartridge", kind="bought", color="#b0b6bd")
    cart.cyl([0, 0, -150], [0, 0, 1], 110, 134)
    cart.cyl([0, 0, -151], [0, 0, 1], 50, 136, op="cut")
    out.append(("cartridge", cart, None, "spindle"))
    fl = Part("land_D96", kind="bought", color="#d94f4f")
    fl.cyl([0, 0, -12], [0, 0, 1], 96, 8)
    out.append(("land_D96", fl, None, "spindle"))
    for i, za in enumerate((PED_Z[0], PED_Z[1] - 15)):
        arc = [(62 * math.cos(q), 62 * math.sin(q)) for q in np.linspace(0, math.pi, 17)]
        inner = [(56 * math.cos(q), 56 * math.sin(q)) for q in np.linspace(math.pi, 0, 17)]
        out.append(_prism_xy(f"strap{i}", arc + inner, za, za + 15 if i else za + T_CRADLE, "#333333"))
    # wedge legs
    poly = wedge_poly()
    c0 = np.mean(poly, axis=0)
    for i, z in enumerate(WEDGE_Z):
        nm, p, M, g = _prism_xy(f"wedge{i}", poly, z, z + T_WEDGE, "#4d6070")
        win = [tuple(map(float, c0 + 0.65 * (np.array(q) - c0))) for q in poly]
        p.prism([0, 0, z - 1], [1, 0, 0], [0, 1, 0], win, T_WEDGE + 2, op="cut")
        out.append((nm, p, M, g))
    # rails, grout, blocks
    for i, x in enumerate(WEBS):
        za, zb, w = (-30.0, 470.0, 20.0) if x != X_TAIL else (200.0, 440.0, 20.0)
        out.append((*_box(f"grout{i}", (x - 12, Y_TOP, za), (x + 12, Y_SEAT, zb), "#c46a2d"), "structure"))
        out.append((*_box(f"rail{i}", (x - w / 2, Y_SEAT, za), (x + w / 2, Y_SEAT + 17.5, zb), "#d9dde1", kind="bought"), "rails"))
    for x in X_RAILS:
        for j, z in enumerate((z0 + 52, z0 + 130)):
            out.append((*_box(f"zblk{x:.0f}_{j}", (x - 22, -135.5, z - 37), (x + 22, -123, z + 37), "#c0392b"), "rails"))
    out.append((*_box("saddle", (78, -123, z0 + 12), (338, -103, z0 + 170), "#3f7f5f"), "saddle"))
    for j, z in enumerate((z0 + 62, z0 + 150)):
        out.append((*_box(f"xrail{j}", (84, -103, z - 7.5), (336, -88, z + 7.5), "#d9dde1"), "rails"))
        for i, x in enumerate((ax - 48, ax + 48)):
            out.append((*_box(f"xblk{i}{j}", (x - 30, -88, z - 17), (x + 30, -75, z + 17), "#c0392b"), "rails"))
    out.append((*_box("crossslide", (ax - 80, -75, z0 + 42), (ax + 80, -55, z0 + 170), "#4a9a72"), "saddle"))
    for nm, base, d, h in (("zscrew", (195, -138, -10), 16, 480), ("xscrew", (90, -89, z0 + 100), 14, 250)):
        p = Part(nm, kind="bought", color="#b9bec4")
        p.cyl(list(base), [0, 0, 1] if nm == "zscrew" else [1, 0, 0], d, h)
        out.append((nm, p, None, "rails"))
    out.append((*_box("znut", (180, -150, z0 + 80), (210, -123, z0 + 110), "#555555"), "rails"))
    out.append((*_box("zmotor", (165, -152, Z1 + 1), (225, -92, Z1 + 85), "#222831"), "motor"))
    out.append((*_box("xmotor", (341, -120, z0 + 70), (420, -60, z0 + 130), "#222831"), "motor"))
    out.append((*_box("spindle_motor", (90, -150, -190), (180, -60, -52), "#222831"), "motor"))
    # tailstock (parked / in use at D40 x 160)
    ts = Part("tailstock", kind="bought", color="#7a5c99")
    ts.cyl([0, 0, 265], [0, 0, 1], 70, 95)
    ts.box((12, -105, 270), (50, -28, 355))
    ts.box((4, -123, 262), (68, -105, 362))
    ts.cyl([0, 0, 240], [0, 0, 1], 36, 26)
    ts.cone([0, 0, 222], [0, 0, 1], 2, 24, 18.5)
    out.append(("tailstock", ts, None, "tailstock"))
    out.append((*_box("tsblock", (13, -135.5, 270), (57, -123, 355), "#c0392b"), "rails"))
    # scanner and its C bracket round the free -X side
    out += S.scanner_parts(beam, 150, flip=True)

    def pol(r, deg):
        return (r * math.cos(math.radians(deg)), r * math.sin(math.radians(deg)))
    # rx at 60 deg, tx at 240 deg from +X; r direction (150 deg) carries the offset
    def mod(p, r):
        return tuple(np.array(pol(p, 60)) + np.array(pol(r, 150)))
    A, B = mod(130, 66), mod(-120, 66)
    cpts = [A, pol(175, 120), pol(175, 180), B, mod(-90, 66), pol(152, 180), pol(152, 120), mod(100, 66)]
    out.append(_prism_xy("scan_bracket", cpts, z0 + 14, z0 + 26, "#20455f", group="scanner"))
    link = [(-46, -122), (77, -122), (77, -106), (-37, -106)]
    out.append(_prism_xy("scan_link", link, z0 + 26, z0 + 31, "#20455f", group="scanner"))
    out += S.spindle_parts() + S.turret_parts((xt, 0, z0))
    # chip tray and enclosure (outline)
    def su_prism(name, pts, za, zb, color, op, group):
        return _prism_xy(name, [su(s, u) for s, u in pts], za, zb, color, op, group)
    out.append(su_prism("tray", [(-215, -262), (50, -262), (50, -259), (-215, -259)], -200, 500, "#888888", 0.8, "enclosure"))
    for nm, pts, za, zb in (("enc_front", [(-252, -290), (-250, -290), (-250, 340), (-252, 340)], -225, 580),
                            ("enc_rear", [(490, -290), (492, -290), (492, 340), (490, 340)], -225, 580),
                            ("enc_top", [(-250, 338), (490, 338), (490, 340), (-250, 340)], -225, 580),
                            ("enc_left", [(-250, -290), (470, -290), (490, 338), (-250, 338)], -227, -225),
                            ("enc_right", [(-250, -290), (470, -290), (490, 338), (-250, 338)], 580, 582)):
        out.append(su_prism(nm, pts, za, zb, "#99bbdd", 0.12, "enclosure"))
    return out


FIT_IGNORE = [("zscrew", "znut"),                 # ball nut wraps the screw
              ("scan_beam", "work"), ("scan_beam", "land_D96"), ("scan_beam", "spindle_shaft")]  # light beam crosses the part it reads
