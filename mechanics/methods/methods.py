"""Ways to build the slant bed, each on the same machine (methods.machine).

A method = shell panels for the simulation, solids for the pictures, operations for the cost.
All beds stand on the bench on the same four feet and give the same mounting face.
  python3 -m methods.methods [id ...]      scores into methods/<id>/result.json
  python3 -m methods.methods --scene [id ...]   fit check and pictures
  python3 -m methods.methods --poses            the bent-sheet lathe boring, scanning, at the master ring and with the tailstock
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache

import numpy as np
from shapely.geometry import LineString, Polygon
from shapely.ops import unary_union

from intuilathe import shell
from intuilathe.params import ROOT, using
from intuilathe.scorecard import score
from intuilathe.sclib import Part, mat
from intuilathe.shell import ALU, STEEL, UHPC, Panel, rect_panel

from . import machine

M = globals().get("MACHINE", machine)             # a design passes its own variant of the machine

Y0, (X0, X1), (ZA, ZB) = M.Y_FACE, M.FACE_X, M.BED_Z
BENCH = globals().get("BENCH_SUM", -332.0)                                  # x + y of the bench plane at 45 deg
A, B = (X0, Y0), (X1, Y0)                       # lower and upper edge of the mounting face
DROP = lambda p: (p[0] + (BENCH - sum(p)) / 2, p[1] + (BENCH - sum(p)) / 2)   # straight down to the bench
C, D = DROP(B), DROP(A)                         # rear and front bench corners
L = ZB - ZA
FEET = [((c[0], c[1], z), c, z) for c in (C, D) for z in (ZA, ZB)]


def lengths(pts):
    return sum(float(np.hypot(*np.subtract(b, a))) for a, b in zip(pts, pts[1:]))


def wall(path, t, mat=STEEL, z=(ZA, ZB)):
    """Panels of a cross-section path in (x, y), swept along Z."""
    return [rect_panel((*a, z[0]), (b[0] - a[0], b[1] - a[1], 0), (0, 0, z[1] - z[0]), t, mat) for a, b in zip(path, path[1:])]


def face(t, mat=STEEL, x=(X0, X1), z=(ZA, ZB)):
    """Mounting face, split where rails and headstock walls sit."""
    v = sorted({x[0], x[1], *(q for q in M.FACE_BREAKS if x[0] < q < x[1])})
    return [rect_panel((a, Y0, z[0]), (b - a, 0, 0), (0, 0, z[1] - z[0]), t, mat) for a, b in zip(v, v[1:])]


def cross(pts, z, t, mat=STEEL):
    return Panel([(*p, z) for p in pts], t, mat)


def sweep(name, paths, color, z=(ZA, ZB), inside=-1):
    """Solid of swept walls [(path, t)] with rounded folds, drawn inside the mid-line of the face."""
    s = unary_union([LineString(p).buffer(t / 2, cap_style="flat", join_style="round") for p, t in paths]).simplify(0.05)
    top = max(t for p, t in paths if any(abs(q[1] - Y0) < 1e-6 for q in p)) / 2 if any(abs(q[1] - Y0) < 1e-6 for p, _ in paths for q in p) else 0
    P = Part(name, kind="machined", color=color)
    for g in getattr(s, "geoms", [s]):
        P.prism([0, -top, z[0]], [1, 0, 0], [0, 1, 0], [tuple(c) for c in g.exterior.coords[:-1]], z[1] - z[0])
        for h in g.interiors:
            P.prism([0, -top, z[0] - 1], [1, 0, 0], [0, 1, 0], [tuple(c) for c in h.coords[:-1]], z[1] - z[0] + 2, op="cut")
    return (name, P, None, "structure")


def slab(name, pts, z, t, color):
    P = Part(name, kind="machined", color=color)
    P.prism([0, 0, z], [1, 0, 0], [0, 1, 0], pts, t)
    return (name, P, None, "structure")


LEG = [(A[0], A[1] - 1), (B[0], B[1] - 1), C, D]
DARK, STEELC, ALUC, CONC, SAND = "#3c4650", "#6b7785", "#a9b4be", "#a39f94", "#d9c27a"


class Method:
    id = name = summary = ""
    sand = True                                  # has a closed cavity for the sand
    ts = (6.0,)

    def panels(self): ...
    def solids(self): ...
    def cost(self, c, kg): ...
    pieces = 1                                   # made pieces of the bed

class Sheet(Method):
    """Only two folds, so a press brake can make it: the closed four-fold profile can not (methods/bending.py)."""
    id, name = "sheet", "One bent sheet"
    summary = "one 5 mm sheet with two folds is face, front and rear leg; thin web, base and six cross plates slot in from below"
    pieces = 9
    t, tw, tb, te = 5.0, 3.0, 2.0, 3.0           # folded sheet, web, base, cross plates
    ribs = (*M.HS_Z, 109.0, 274.0)               # under the headstock plates and the Z blocks
    path = [D, A, B, C]
    web = [(M.ZR_X[0], Y0), C]                        # from under the inner rail to the rear bench corner

    def panels(self):
        p = wall(self.path[:2], self.t) + face(self.t) + wall(self.path[2:], self.t)
        p += wall(self.web, self.tw) if self.tw else []
        p += wall([C, D], self.tb) if self.tb else []
        return p + [cross([A, B, C, D], z, self.te) for z in (ZA, ZB, *self.ribs)]

    def solids(self):
        out = [sweep("bed_sheet", [(self.path, self.t)], STEELC)]
        inner = Polygon([A, B, C, D]).difference(LineString([*self.path, D]).buffer(self.t / 2 + 0.2))
        dy = -self.t / 2                         # the solids lie below the mounting face
        lower = lambda g: [(x, y + dy) for x, y in g.simplify(0.05).exterior.coords[:-1]]
        if self.tw:
            strip = LineString(self.web).buffer(self.tw / 2, cap_style="flat").intersection(inner)
            out.append(slab("web", lower(strip), ZA, L, "#8b7765"))
            inner = inner.difference(LineString(self.web).buffer(self.tw / 2 + 0.2))
        if self.tb:
            out.append(slab("base", lower(LineString([C, D]).buffer(self.tb / 2, cap_style="flat")
                                          .difference(LineString(self.path).buffer(self.t / 2 + 0.2))), ZA, L, "#5b6066"))
        for g in getattr(inner, "geoms", [inner]):   # cross plates, drawn as one half each side of the web
            if g.area > 1000:
                out += [slab(f"rib{g.centroid.x:.0f}_{z:g}", lower(g), z - self.te / 2, self.te, "#8b7765") for z in self.ribs]
        return out + [slab(f"end{i}", LEG, z, self.te, DARK) for i, z in enumerate((ZA - self.te, ZB))]

    def cost(self, c, kg):
        w, k = lengths(self.path), 2 + len(self.ribs)
        c.laser("bed", "S235_sheet", int(self.t), w * L * 1e-6, 2 * (w + L) * 1e-3 + 1.5, 30, utilisation=0.9)
        c.op("bed", "2 folds", "brake", 20, 3.0)
        c.laser("cross plates", "S235_sheet", int(self.te), k * 0.055, k * 1.2, 5 * k, parts=k)
        c.weld("bed", 0.3 * k, 4.0 + k)              # tabs of the cross plates; tabs and slots locate everything
        if self.tw:
            c.laser("web", "S235_sheet", int(self.tw), lengths(self.web) * L * 1e-6, 2.6, 12)
            c.weld("bed", 0.6, 1.5, setup_min=0)     # plug welds to the face, stitches at the rear corner
        if self.tb:
            c.laser("base", "S235_sheet", int(self.tb), 0.226 * L * 1e-3, 1.9, 6)
            c.weld("bed", 0.6, 1.5, setup_min=0)
        M.mill_face(c)
        c.coat_m2 = 1.2
        c.one_time += [("bending trial and weld jig", 100.0)]


class SheetSimple(Sheet):
    id, name = "sheet_open", "One bent sheet, no web"
    summary = "the bent sheet in 8 mm with two end plates, nothing under the face"
    t, tw, tb, ribs, pieces = 8.0, 0.0, 0.0, (), 3


def legs(t=6.0, mat=STEEL):
    """Two end plates that are also the legs, for beds that are only a beam."""
    return [cross([A, B, C, D], z, t, mat) for z in (ZA, ZB)]


def leg_solids(t=6.0, color=DARK):
    return [slab(f"end{i}", LEG, z, t, color) for i, z in enumerate((ZA - t, ZB))]


def leg_cost(c, t=6):
    c.laser("end plates", "S235_sheet", t, 2 * 0.055, 2.2, 14, parts=2)


def boxes(x0, x1, h, t, mat=STEEL, webs=(), z=(ZA, ZB)):
    """A tube along Z whose top wall is the mounting face."""
    side = [rect_panel((x, Y0 - h, z[0]), (0, h, 0), (0, 0, z[1] - z[0]), t, mat) for x in (x0, *webs, x1)]
    return face(t, mat, (x0, x1), z) + side + [rect_panel((x0, Y0 - h, z[0]), (x1 - x0, 0, 0), (0, 0, z[1] - z[0]), t, mat)]


def tube_solid(name, x0, x1, h, t, color, webs=(), z=(ZA, ZB)):
    P = Part(name, kind="machined", color=color)
    P.box([x0, Y0 - h, z[0]], [x1, Y0, z[1]])
    v = [x0, *webs, x1]
    for i, (a, b) in enumerate(zip(v, v[1:])):
        P.box([a + (t if i == 0 else t / 2), Y0 - h + t, z[0] - 1], [b - (t if i == len(v) - 2 else t / 2), Y0 - t, z[1] + 1], op="cut")
    return (name, P, None, "structure")


class Extrusion(Method):
    id, name = "extrusion", "Aluminium profiles"
    summary = "two 160 x 80 extrusions side by side, bolted between two steel end plates"
    pieces = 7
    t, h = 6.0, 80.0           # equal-stiffness box of the slotted profile (item 160x80: Ix 361, Iy 1228 cm4, read)
    halves = ((X0, 75.0), (75.0, X1))

    def panels(self):
        return [q for a, b in self.halves for q in boxes(a, b - 0.5 * (b < X1), self.h, self.t, ALU, ((a + b) / 2,))] + legs() + \
               [rect_panel((X0, Y0 - self.h, z), (X1 - X0, 0, 0), (0, 0, 60), 10.0) for z in (60.0, 300.0)] + \
               [rect_panel((X0, Y0 - self.h, -148.0), (X1 - X0, 0, 0), (0, 0, 130), 10.0)]

    def solids(self):
        out = [tube_solid(f"profile{i}", a, b, self.h, self.t, ALUC, ((a + b) / 2,)) for i, (a, b) in enumerate(self.halves)]
        for i, (z, w) in enumerate(((-148, 130), (60, 60), (300, 60))):
            P = Part(f"tie{i}", kind="machined", color=DARK)
            P.box([X0, Y0 - self.h - 10, z], [X1, Y0 - self.h, z + w])
            out.append((P.name, P, None, "structure"))
        return out + leg_solids()

    def cost(self, c, kg):
        # 60.78 EUR/m read (motedis, 80x160 light, excl. VAT)
        c.bought.append(("2 x 0.70 m profile 160 x 80", 2 * 0.70 * 60.78, "read"))
        c.bought.append(("cut both ends square, 16 end taps, slot nuts, screws", 22.0, "assumed"))
        leg_cost(c)
        c.laser("ties", "S235_sheet", 10, 0.080, 2.5, 30, parts=3)
        c.op("bed", "bolt profiles, ties and end plates together", "assembly", 5, 15)
        M.mill_face(c, 8.0, 7.0)
        c.coat_m2 = 0.12


class Pipes(Method):
    id, name = "pipes", "Welded tube frame"
    summary = "three 60 x 80 x 5 tubes along the bed, four rows across, two end plates, welded"
    pieces = 13
    t, h = 5.0, 80.0
    long = ((X0, -25.0), (32.0, 92.0), (175.0, X1))
    across = ((-150.0, -90.0), (-70.0, -10.0), (240.0, 300.0), (480.0, 540.0))
    sand = True

    def panels(self):
        out = [q for a, b in self.long for q in boxes(a, b, self.h, self.t)]
        for (_, a), (b, _) in zip(self.long, self.long[1:]):
            for z in self.across:
                out += face(self.t, STEEL, (a, b), z) + [rect_panel((a, Y0 - self.h, z[0]), (b - a, 0, 0), (0, 0, 60), self.t)]
                out += [rect_panel((a, Y0 - self.h, q), (b - a, 0, 0), (0, self.h, 0), self.t) for q in z]
        return out + legs()

    def solids(self):
        out = [tube_solid(f"tube{i}", a, b, self.h, self.t, STEELC) for i, (a, b) in enumerate(self.long)]
        for i, ((_, a), (b, _)) in enumerate(zip(self.long, self.long[1:])):
            for j, z in enumerate(self.across):
                P = Part(f"cross{i}{j}", kind="machined", color="#8b7765")
                P.box([a, Y0 - self.h, z[0]], [b, Y0, z[1]])
                P.box([a - 1, Y0 - self.h + self.t, z[0] + self.t], [b + 1, Y0 - self.t, z[1] - self.t], op="cut")
                out.append((P.name, P, None, "structure"))
        return out + leg_solids()

    def cost(self, c, kg):
        c.mat("bed", "steel_tube", (kg - 5.2) * 1.08)
        c.op("bed", "saw 3 long and 8 short tubes", "saw_drill", 10, 14)
        leg_cost(c)
        c.weld("bed", 8 * 2 * 0.28 + 1.2, 26.0, setup_min=30)
        c.op("bed", "straighten after welding", "assembly", 5, 10)
        M.mill_face(c, 13.0)
        c.coat_m2 = 1.5
        c.one_time += [("weld jig", 200.0)]


class Tube(Method):
    id, name = "tube", "One square tube"
    summary = "one sawn 300 x 100 x 6.3 tube between two end plates, one bonded rib strip under the inner rail"
    pieces = 4
    t, h, x = 6.3, 100.0, (-80.0, 220.0)

    def panels(self):
        a, b = self.x
        e = [cross([(a, Y0), (b, Y0), C, D], z, 6.0) for z in (ZA, ZB)]
        rib = [rect_panel((62.0, Y0 - self.h, ZA), (0, self.h, 0), (0, 0, L), 5.0)]
        return boxes(a, b, self.h, self.t) + rib + e

    def solids(self):
        a, b = self.x
        rib = Part("rib", kind="machined", color="#8b7765")
        rib.box([59.5, Y0 - self.h + self.t, ZA], [64.5, Y0 - self.t, ZB])
        return [tube_solid("tube", a, b, self.h, self.t, STEELC), ("rib", rib, None, "structure")] + \
               [slab(f"end{i}", [(a, Y0 - 1), (b, Y0 - 1), C, D], z, 6.0, DARK) for i, z in enumerate((ZA - 6, ZB))]

    def cost(self, c, kg):
        c.mat("bed", "steel_tube", (kg - 7.8) * 1.07)
        c.op("bed", "saw to length", "saw_drill", 5, 4)
        c.laser("rib", "S235_sheet", 5, 0.0621, 1.6, 2)
        c.op("bed", "press the rib in, plug weld through laser or drilled holes", "weld", 10, 6)
        leg_cost(c)
        c.weld("bed", 0.5, 4.0)
        M.mill_face(c)
        c.coat_m2 = 0.9


class Plate(Method):
    id, name = "plate", "Bare plate"
    summary = "one 20 mm plate bolted to two end plates, nothing else"
    pieces, sand, t = 3, False, 20.0

    def panels(self):
        return face(self.t) + legs()

    def solids(self):
        P = Part("plate", kind="machined", color=STEELC)
        P.box([X0, Y0 - self.t, ZA], [X1, Y0, ZB])
        pts = [(A[0], A[1] - self.t), (B[0], B[1] - self.t), C, D]
        return [("plate", P, None, "structure")] + [slab(f"end{i}", pts, z, 6.0, DARK) for i, z in enumerate((ZA, ZB - 6))]

    def cost(self, c, kg):
        c.laser("bed", "S355_plate", 20, 0.32 * L * 1e-3, 2.05, 45, utilisation=0.9)
        leg_cost(c)
        c.op("bed", "drill end faces, bolt legs", "saw_drill", 5, 10)
        M.mill_face(c)
        c.coat_m2 = 0.5


class Box(Method):
    id, name = "box", "Welded box"
    summary = "12 mm plate with a folded 2 mm box, three webs and four cross ribs behind it, two end plates"
    pieces, t, h = 11, 12.0, 100.0
    webs = (-68.0, 68.0, 212.0)
    ribs = (-83.0, -18.0, 109.0, 274.0)

    def panels(self):
        s = [rect_panel((x, Y0 - self.h, ZA), (0, self.h, 0), (0, 0, L), 2.0) for x in (X0 + 5, *self.webs, X1 - 5)]
        return face(self.t) + s + [rect_panel((X0 + 5, Y0 - self.h, ZA), (X1 - X0 - 10, 0, 0), (0, 0, L), 2.0)] + legs() + \
               [rect_panel((X0 + 5, Y0 - self.h, z), (X1 - X0 - 10, 0, 0), (0, self.h, 0), 3.0) for z in self.ribs]

    def solids(self):
        P = Part("plate", kind="machined", color=STEELC)
        P.box([X0, Y0 - self.t, ZA], [X1, Y0, ZB])
        bx = Part("box", kind="machined", color="#8b7765")
        bx.box([X0 + 4, Y0 - self.h, ZA], [X1 - 4, Y0 - self.t, ZB])
        v = [X0 + 5, *self.webs, X1 - 5]
        for a, b in zip(v, v[1:]):
            bx.box([a + 1, Y0 - self.h + 2, ZA - 1], [b - 1, Y0 - self.t + 1, ZB + 1], op="cut")
        return [("plate", P, None, "structure"), ("box", bx, None, "structure")] + leg_solids()

    def cost(self, c, kg):
        c.laser("bed", "S355_plate", 12, 0.32 * L * 1e-3, 2.05, 45, utilisation=0.9)
        c.laser("box", "S235_sheet", 2, (0.31 + 5 * 0.1) * L * 1e-3, 6.0, 20, parts=4)
        c.laser("ribs", "S235_sheet", 3, 4 * 0.031, 3.6, 16, parts=4)
        c.bends("box", 5)
        leg_cost(c)
        c.weld("bed", 2.6, 20.0, setup_min=30)
        M.mill_face(c)
        c.coat_m2 = 1.3
        c.one_time += [("weld jig", 100.0)]


class Concrete(Method):
    id, name = "concrete", "Cast concrete"
    summary = "55 mm slab with two 35 mm end walls in ultra-high-performance concrete, steel strips cast in"
    pieces, sand, t, te = 1, False, 55.0, 35.0

    def panels(self):
        return face(self.t, UHPC) + legs(self.te, UHPC)

    def solids(self):
        P = Part("bed_cast", kind="machined", color=CONC)
        P.box([X0, Y0 - self.t, ZA], [X1, Y0, ZB])
        for z in (ZA, ZB - self.te):
            P.prism([0, 0, z], [1, 0, 0], [0, 1, 0], [(A[0], A[1] - 1), (B[0], B[1] - 1), C, D], self.te)
        return [("bed_cast", P, None, "structure")]

    def cost(self, c, kg):
        c.mat("bed", "uhpc", kg)
        c.op("bed", "clean and oil mould, set strips and inserts, mix, pour, vibrate, demould", "cast", 20, 50)
        c.bought.append(("4 ground seat strips and 40 threaded inserts", 34.0, "assumed"))
        c.op("bed", "grout strips flush against the master plate", "assembly", 10, 15, tolerance="0.015")
        c.one_time += [("steel mould", 2500.0), ("master plate for the strips", 900.0), ("mix and shrinkage trials", 800.0)]


class CastAlu(Method):
    id, name = "cast_alu", "Cast aluminium"
    summary = "open-bottom sand casting: 12 mm face, 8 mm walls, two long and four cross ribs"
    pieces, sand, t, tw = 1, False, 12.0, 8.0
    ribs_x = (-68.0, 62.0)
    ribs_z = (-83.0, -18.0, 109.0, 274.0)
    dr = 160.0

    def inner(self):
        """Cross rib outline: the part of the end wall within `dr` below the face."""
        def on(p):
            s = min(self.dr / 1.0, p[1] - DROP(p)[1])
            return (p[0] - s, p[1] - s)
        return [A, B, on(B), on(A)]

    def panels(self):
        w = self.tw
        out = face(self.t, ALU) + wall([A, D], w, ALU) + wall([B, C], w, ALU) + [cross([A, B, C, D], z, w, ALU) for z in (ZA, ZB)]
        out += [rect_panel((x, Y0 - 90, ZA), (0, 90, 0), (0, 0, L), w, ALU) for x in self.ribs_x]
        return out + [cross(self.inner(), z, w, ALU) for z in self.ribs_z]

    def solids(self):
        w = self.tw
        out = [sweep("bed_cast", [([D, A, B, C], w), ([A, B], self.t), *(([(x, Y0), (x, Y0 - 90)], w) for x in self.ribs_x)], ALUC)]
        low = [(p[0], p[1] - (k < 2)) for k, p in enumerate(self.inner())]
        for z, p in ((ZA + w / 2, LEG), (ZB - w / 2, LEG), *((z, low) for z in self.ribs_z)):
            out[0][1].prism([0, 0, z - w / 2], [1, 0, 0], [0, 1, 0], p, w)
        return out

    def cost(self, c, kg):
        # read: 10 kg and heavier castings 100 to 500 USD a piece, patterns 1000 to 5000 USD; EUR 9/kg taken
        c.bought.append((f"sand casting, {kg:.0f} kg, T6", kg * 9.0, "assumed"))
        c.op("bed", "fettle, check for porosity", "assembly", 5, 12)
        M.mill_face(c, 8.0, 7.0, setup=50)
        c.one_time += [("pattern and core boxes", 3500.0)]


METHODS = {c.id: c for c in (Sheet, SheetSimple, Extrusion, Pipes, Tube, Plate, Box, Concrete, CastAlu)}


@lru_cache(maxsize=None)
def bed(mid: str, h=14.0):
    m = shell.mesh(METHODS[mid]().panels() + M.headstock(), h)
    return shell.condense(m, M.patches(), feet())


def feet():
    return [(at, (lambda c, z: lambda x: (np.hypot(x[:, 0] - c[0], x[:, 1] - c[1]) < 45) & (abs(x[:, 2] - z) < 45))(c, z)) for at, c, z in FEET]


class Machine:
    """Scorecard interface of one method."""
    SLANT_DEG, STRUCTURE_GROUPS, FIT_IGNORE = M.SLANT_DEG, M.STRUCTURE_GROUPS, M.FIT_IGNORE

    def __init__(self, mid, shell_model=None):
        self.m, self.bed = METHODS[mid](), shell_model or bed(mid)
        self.head_kg = shell.mass_kg(M.headstock())
        self.bed_kg = self.bed.mass_kg - self.head_kg
        self.NAME, self.SUMMARY = self.m.name, self.m.summary
        sand = {"ok": self.m.sand, "value": "closed cavity" if self.m.sand else "no closed cavity", "evidence": "sketch"}
        self.CLAIMS = {"R15": sand}

    def build_model(self, z_from_jaws=40.0):
        with using(M.PARTS):
            return M.model(self.bed, z_from_jaws)

    def shell_motion(self, load=1.0):
        """Shell node motions (n, 6) and motion of the whole body, for a radial load pair at the tool, N."""
        m, tool, work, pt = self.build_model()
        u = m.solve((m.point_vector(tool, pt, (1, 0, 0)) - m.point_vector(work, pt, (1, 0, 0))) * load)
        ix, b = m._index(), self.bed
        ui = np.concatenate([u[ix[n]:ix[n] + 6] for n in b.names])
        return (b.H @ (b.K @ ui)).reshape(-1, 6), ui[-6:]

    def shares(self):
        """Radial compliance at the tool owned by the bed and by the headstock plates, um/N."""
        u = self.shell_motion()[0]
        e = 2e3 * shell.quad_energy(self.bed.mesh, u)
        head = self.bed.mesh.panel >= len(self.m.panels())
        return {"bed": float(e[~head].sum()), "head": float(e[head].sum())}

    def mass_structure_kg(self):
        return self.bed.mass_kg + M.FILL_KG + 1.7

    def cost(self):
        c = M.shared_cost()
        self.m.cost(c, self.bed_kg)
        return c

    def delta_cost_eur(self):
        return M.DELTA

    def scene(self, pose):
        with using(M.PARTS):
            return self.m.solids() + M.moving_parts(pose)


def evaluate(mid):
    mc = Machine(mid)
    r = score(mc, mid)
    s = mc.shares()
    r["bed_share"], r["head_share"] = round(s["bed"], 5), round(s["head"], 5)
    r["bed_kg"], r["pieces"] = round(mc.bed_kg, 2), mc.m.pieces
    return r


def draw_pose(pose):
    """The bent-sheet lathe in another position: fit check and picture."""
    from intuilathe.scene import interference, render
    mc = Machine("sheet")
    parts = mc.scene(pose)
    print("sheet", pose, "overlaps:", interference(parts, mc.SLANT_DEG, f"m_{pose}", mc.FIT_IGNORE) or "none", flush=True)
    render(parts, mc.SLANT_DEG, f"m_{pose}", ROOT / "methods" / "sheet" / f"{pose}.png")


def draw(mid):
    from intuilathe.scene import interference, render
    mc, d = Machine(mid), ROOT / "methods" / mid
    d.mkdir(exist_ok=True)
    parts = mc.scene("cut")
    print(mid, "overlaps:", interference(parts, mc.SLANT_DEG, f"m_{mid}", mc.FIT_IGNORE) or "none", flush=True)
    render(parts, mc.SLANT_DEG, f"m_{mid}", d / "machine.png")
    render(mc.m.solids(), mc.SLANT_DEG, f"b_{mid}", d / "bed.png", "bed")
    if mid == "sheet":
        render(mc.m.solids(), mc.SLANT_DEG, "b_inside", d / "inside.png", "inside", hide=("end1",))
        far = {"web": (-130, -130, 0), "rib": (-130, -130, 0), "base": (-240, -240, 0), "end0": (0, 0, -130), "end1": (0, 0, 130)}
        apart = [(n, P, mat(np.eye(3), next((v for k, v in far.items() if n.startswith(k)), (0, 0, 0))), g) for n, P, _, g in mc.m.solids()]
        render(apart, mc.SLANT_DEG, "b_apart", d / "apart.png", "apart")


def main(argv):
    ids = [a for a in argv if not a.startswith("-")] or list(METHODS)
    if "--poses" in argv:
        with ProcessPoolExecutor(3) as ex:
            list(ex.map(draw_pose, ("bore", "scan", "master", "tailstock")))
        return
    if "--scene" in argv:
        with ProcessPoolExecutor(3) as ex:
            list(ex.map(draw, ids))
        return
    with ProcessPoolExecutor(3) as ex:
        results = list(ex.map(evaluate, ids))
    shared = M.shared_cost()
    for mid, r in zip(ids, results):
        r["bed_cost"] = {str(n): round(r["metrics"][f"cost_{n}"] - shared.total(n), 1) for n in (1, 10, 100, 1000)}
        d = ROOT / "methods" / mid
        d.mkdir(exist_ok=True)
        (d / "result.json").write_text(json.dumps(r, indent=1) + "\n")
        v = r["metrics"]
        print(f"{mid:11s} k {v['k_xx']:5.2f} {v['k_yy']:5.2f} {v['k_zz']:5.2f}  own {v['c_xx_structure']:.4f} bed {r['bed_share']:.4f} head {r['head_share']:.4f} "
              f"blim {v['b_lim']:.2f} f1 {v['f1']:.0f}/{v['f1_cut']:.0f}  bed {r['bed_kg']:5.1f} kg all {v['mass_structure']:5.1f}  "
              f"bed EUR {list(r['bed_cost'].values())}")


if __name__ == "__main__":
    main(sys.argv[1:])
