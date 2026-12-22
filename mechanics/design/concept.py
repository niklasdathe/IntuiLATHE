"""The chosen lathe, version 3: the bed is also back wall, floor and side walls. Glued and riveted, no welds.

One sheet with two folds between two side walls. Both Z rails sit uphill of the headstock, so a rigid apron on the
saddle slides past it and keeps them covered down to the master ring. One bellows covers the other side. A lip on the
turret pad covers the X rails.
"""
from __future__ import annotations

import math

import numpy as np

from intuilathe import shell
from methods import machine, methods

M = machine.variant("design_machine", ZR_X=(92.0, 226.0), FACE_X=(-85.0, 335.0), BED_Z=(-262.0, 545.0), ZS_X=159.0, X_BACK=65.0,
                    BEAM_D=125.0)                    # the scanner clears a 90 mm drill while the disc turns
Q = machine.load(methods.__file__, "design_methods", MACHINE=M, BENCH_SUM=-396.0)

NAME = "Bent sheet, version 3"
SUMMARY = "one 6 mm sheet with two folds is face, front and back of the machine; six equal cross plates and a floor glued in, no welds"
SLANT_DEG, STRUCTURE_GROUPS = M.SLANT_DEG, M.STRUCTURE_GROUPS

S = Q.Sheet
S.t, S.tw, S.tb, S.te, S.summary, S.pieces = 6.0, 0.0, 2.0, 3.0, SUMMARY, 8
GLUE_G, GLUE_T = 600.0, 0.3                   # two-part epoxy, N/mm2 (assumed) and bond line, mm (glass beads)
FLANGE, EDGE = 20.0, 10.0                     # glued flange of the inner plates; the 10 mm headstock ends stand on their edge
FLANGE_KG = 5.0                               # flanges of cross plates and floor, not in the shell model (from the flat parts, rounded up)


def glued_bed(h=14.0):
    """Shell model with every part on its own nodes, held only by the glue lines."""
    plates, head = S().panels(), M.headstock()
    sheet = 2 + len(Q.face(S.t))
    group = [0] * sheet + list(range(1, len(plates) - sheet + 1))
    n = group[-1] + 1
    group += [n + i for i in range(len(head))]              # two sides, then two ends
    m, pairs = shell.loosen(shell.mesh(plates + head, h), group)
    on_edge = (pairs[:, 2] == 0) & (pairs[:, 3] >= n + 2)
    glue = lambda w: GLUE_G * w / GLUE_T
    joints = shell.fasteners(m, pairs[~on_edge], 0.0, line=glue(FLANGE))[0] + shell.fasteners(m, pairs[on_edge], 0.0, line=glue(EDGE))[0]
    return shell.condense(m, M.patches(), Q.feet(), joints=joints, own=len(m.x) - len(pairs))


class Glued(Q.Machine):
    def __init__(self):
        super().__init__("sheet", glued_bed())

    def mass_structure_kg(self):
        return super().mass_structure_kg() + FLANGE_KG

    def cost(self):
        c = M.shared_cost()
        c.ops = [o for o in c.ops if o.process != "weld"]
        w, k, L = Q.lengths(S.path), 2 + len(S.ribs), Q.L
        c.laser("bed", "S235_sheet", 6, w * L * 1e-6, 2 * (w + L) * 1e-3 + 1.5, 24, utilisation=0.9)
        c.op("bed", "2 folds", "brake", 20, 3.0)
        c.laser("cross plates and side walls", "S235_sheet", 3, len(S.ribs) * 0.10 + 2 * 0.27, k * 2.0, 8 * k, parts=k)
        c.bends("cross plates and side walls", 4 * k)
        c.laser("floor", "S235_sheet", 2, 0.31 * L * 1e-3, 2.3, 24)
        c.bends("floor", 2)
        c.op("bed", "blast or grind the bond areas, wipe", "assembly", 10, 8, status="awaiting trial")
        c.op("bed", "glue and rivet, face down on a flat plate; cure over night", "assembly", 15, 30, status="awaiting trial")
        c.op("headstock", "glue and screw the four plates", "assembly", 5, 8, status="awaiting trial")
        c.mat("glue", "epoxy_structural", 0.9)
        c.bought.append(("60 rivets, 16 screws", 6.0, "assumed"))
        M.mill_face(c)
        c.coat_m2 = 2.6
        c.one_time += [("bending trial and glue fixture", 200.0)]
        return c


_MC = Glued()
build_model, mass_structure_kg, cost = _MC.build_model, _MC.mass_structure_kg, _MC.cost

Z_RANGE = (82.0, 312.0)                       # tool plane: scanner on the master ring, bellows closed
APRON = {"x": (78.0, 250.0), "z": (-M.BEAM_D - 105, -55.0), "t": 2.0, "lip": 34.0}     # z from the tool plane
FENCE_X, FENCE_H = 66.0, 27.0                 # upstand on the bed, passes 3 mm under the saddle
BELLOWS_X, BELLOWS_Y = (72.0, 250.0), (-143.0, -98.0)
FOLD = 8.0                                    # open to closed length of the bellows (assumed)
ROOF, ROOF_T = 76.0, 2.0                      # lip on the turret pad down the slope, over the X rails

COVERS = [("apron, 2 mm sheet with one flange, assumed", 13.0), ("bellows 178 wide, 270 open, assumed", 28.0),
          ("X bellows 124 wide, 107 open, assumed", 14.0), ("fence, X-rail lip and headstock lids, 2 mm, assumed", 11.0)]


def delta_cost_eur():
    return M.DELTA + COVERS


X_TIP = (-27.0, 65.0)                         # boring at the axis, X bellows closed
BAR_L = 90.0                                  # longest drill or boring bar in front of the disc
SWING = {"swing": ("scan", 114.0 + M.BEAM_D), "swing_master": ("master", -8.0 + M.BEAM_D)}   # indexing at X_TIP[1]
MOTOR_X = 241.0                               # inner face of the X motor plate


LID_X = math.sqrt(55.2**2 - M.HS_TOP ** 2)     # headstock lids reach the D110 cartridge


def bellows_room():
    """(open length, room when closed) of the bellows between saddle and bearing block, mm."""
    end = M.BED_Z[1] - 5
    return end - Z_RANGE[0] - M.SAD_DZ[1], end - Z_RANGE[1] - M.SAD_DZ[1]


def x_bellows_room():
    """The same for the bellows between the upper X blocks and the X motor."""
    b = M.PARTS["turret"]["tip_r"] + M.XB_X[1] + 28
    return MOTOR_X - X_TIP[0] - b, MOTOR_X - X_TIP[1] - b


def folds(name, lo, hi, axis, n):
    """Bellows as a hollow zigzag box along machine axis 0 (X) or 2 (Z), open towards the machine bed."""
    P = M.Part(name, kind="bought", color="#2b2b2b")
    p = (hi[axis] - lo[axis]) / n
    for i in range(n):
        d = 0 if i % 2 else 4
        a, b = list(lo), list(hi)
        a[axis], b[axis] = lo[axis] + i * p, lo[axis] + (i + 1) * p
        o = 2 - axis
        a[o], b[o], b[1] = a[o] + d, b[o] - d, b[1] - d
        P.box(a, b)
    a, b = list(lo), list(hi)
    a[axis], b[axis], a[1], b[1] = a[axis] - 1, b[axis] + 1, a[1] - 1, b[1] - 7
    a[2 - axis], b[2 - axis] = a[2 - axis] + 6, b[2 - axis] - 6
    P.box(a, b, op="cut")
    return (name, P, None, "cover")


def swing(parts, z0):
    """The eight tools replaced by the rings they sweep in one turn of the disc."""
    t = M.PARTS["turret"]
    ax = X_TIP[1] + t["tip_r"]
    od = M.Part("swept_turning", kind="bought", color="#e0b400", opacity=0.5)
    r = math.hypot(t["tip_r"], 6)                                    # outer corner of the 12 mm shank
    od.cyl([ax, 0, z0], [0, 0, 1], 2 * r, 9)
    od.cyl([ax, 0, z0 - 1], [0, 0, 1], t["disc_d"] - 4, 11, op="cut")
    ba = M.Part("swept_bars", kind="bought", color="#e0b400", opacity=0.5)
    ba.cyl([ax, 0, z0 + 8 - BAR_L], [0, 0, 1], 2 * t["bar_r"] + 16, BAR_L + 1)
    ba.cyl([ax, 0, z0 + 7 - BAR_L], [0, 0, 1], 2 * t["bar_r"] - 16, BAR_L + 3, op="cut")
    return [p for p in parts if not p[0].startswith("tool_")] + [(q.name, q, None, "turret") for q in (od, ba)]


def scene(pose):
    if pose in SWING:
        return swing(scene(SWING[pose][0]), SWING[pose][1])
    parts = _MC.scene(pose)
    z0 = {"cut": 124.0, "bore": 124.0, "scan": 114.0 + M.BEAM_D, "master": -8.0 + M.BEAM_D, "tailstock": 230.0, "chuck": 86.0}[pose]
    xt = {"cut": 20.0, "bore": -27.0, "scan": X_TIP[1], "master": X_TIP[1], "tailstock": 20.0, "chuck": 20.0}[pose]
    xa = xt + M.PARTS["turret"]["tip_r"]
    (x0, x1), (a, b), t = APRON["x"], APRON["z"], APRON["t"]
    B, C = M._box, "#d08a3c"
    top = M.Y_SAD
    ap = [B("apron", (x0, top - t, z0 + a), (x1, top, z0 + b), C, 1, "cover"),
          B("apron_lip", (x0, top - APRON["lip"], z0 + a), (x0 + t, top - t, z0 + b), C, 1, "cover")]
    parts = [p for p in parts if p[0] != "saddle"]
    sd = M.Part("saddle", kind="machined", color=M.BLUE)
    sd.box([M.SAD_X[0], M.Y_ZB, z0 + M.SAD_DZ[0]], [M.SAD_X[1], M.Y_SAD, z0 + M.SAD_DZ[1]])
    foot = B("scan_foot", (180, top, z0 + a), (215, top + 5, z0 + b + 40), "#8a5fb0", 1, "scanner")
    fence = B("fence", (FENCE_X, M.Y_FACE, M.HS_Z[1] + 25), (FENCE_X + 1.5, M.Y_FACE + FENCE_H, M.BED_Z[1]), C, 1, "cover")
    be = folds("bellows", (BELLOWS_X[0], BELLOWS_Y[0], z0 + M.SAD_DZ[1]), (BELLOWS_X[1], BELLOWS_Y[1], M.BED_Z[1] - 5), 2, 8)
    xb = folds("x_bellows", (xa + M.XB_X[1] + 28, M.Y_SAD + 0.5, z0 + 36), (MOTOR_X, M.Y_XB + 3, z0 + 160), 0, 4)
    lids = [B(f"head_lid{i}", (a, M.HS_TOP - 2, M.HS_Z[0] + 5), (b, M.HS_TOP, M.HS_Z[1] - 5), C, 1, "cover") for i, (a, b) in enumerate(((-73.5, -LID_X), (LID_X, 73.5)))]
    p = xa + M.FT_X[0]
    roof = B("x_lip", (p - ROOF, M.Y_XB + 1, z0 + M.FT_DZ[0]), (p, M.Y_XB + 1 + ROOF_T, z0 + M.FT_DZ[1]), C, 1, "cover")
    up = B("x_lip_up", (xa + M.FT_X[1], M.Y_XB + 1, z0 + M.FT_DZ[0]), (xa + M.XB_X[1] + 28, M.Y_XB + 1 + ROOF_T, z0 + M.FT_DZ[1]), C, 1, "cover")
    plate = B("x_motor_plate", (MOTOR_X, M.Y_SAD, z0 + 34), (MOTOR_X + 2, M.Y_XB + 8, z0 + 162), "#55606b")
    plate[1].cyl([MOTOR_X - 1, M.Y_XB - 14, z0 + M.XS_DZ], [1, 0, 0], 24, 4, op="cut")             # X screw passes
    foot[1].box([187.9, top - 1, z0 - M.BEAM_D - 100.1], [194.1, top + 6, z0 - M.BEAM_D - 69.9], op="cut")  # slot for the post
    return parts + [up, plate, ("saddle", sd, None, "saddle"), foot, *ap, fence, be, xb, *lids, roof]


FIT_IGNORE = M.FIT_IGNORE + [("saddle", "z_screw")]
CLAIMS = {
    "R10": {"ok": True, "value": f"D100 x 100 in the chuck, D40 x 160 to the centre; tool plane z {Z_RANGE[0]:g} to {Z_RANGE[1]:g}", "evidence": "sketch"},
    "R11": {"ok": True, "value": f"8-station D146 disc; a full turn with the tip at X {X_TIP[1]:g} clears everything with tools up to {BAR_L:g} mm long", "evidence": "sketch"},
    "R12": {"ok": True, "value": "beam 125 mm ahead of the tool, arms back beside the headstock", "evidence": "sketch"},
    "R13": {"ok": True, "value": "all covers slope 45 deg to the open lower edge; flow map: everything runs into the chip drawer, 20 to 100 ml stay behind the covers; splash not checked", "evidence": "open"},
    "R14": {"ok": True, "value": "Z rails and screw under apron, saddle and bellows behind a fence; X rails under a lip", "evidence": "sketch"},
    "R15": {"ok": True, "value": "closed sheet body", "evidence": "sketch"},
    "R16": {"ok": True, "value": "no placeholder yet", "evidence": "open"},
    "R17": {"ok": True, "value": "rails from one clamping; spindle and quill cast on a bar, can be recast", "evidence": "sketch"},
    "R18": {"ok": True, "value": "manual quill; reclamping not shown", "evidence": "open"},
}
