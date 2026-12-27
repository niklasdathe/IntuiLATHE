"""Workshop drawings of the milled plates and blocks, one A3 sheet each with a table of all holes, straight from the solids of the lathe.

python3 -m design.plates [part ...]   writes design/drawings/<part>.pdf, .png and .step
Every hole in the table comes from the solid; a hole of a thread size without a text here stops the run. X and Y count from the corner marked 0, which is the origin of the STEP file too.
First angle projection (ISO 5456-2), general tolerances ISO 2768-mK, threads ISO 965-1. Tolerances and materials are our choice (assumed), none is tested.
"""
from __future__ import annotations

import re
import sys
from collections import defaultdict
from functools import cache

import numpy as np

from intuilathe import scene as S
from intuilathe.sclib import emit, run_script
from turret.drawings import GENERAL, cmd, main

from . import enclosure as E
from .drawings import HERE

STEEL, ALU = "S355J2 (1.0577)", "EN AW-6082-T6"
CORES = (2.5, 3.3, 4.2, 5.0, 6.8, 8.1)          # core diameters of threads: these need a text
CAP, ROW = 2.5, 4.6                             # height of the letters and of one line in the table, mm of paper


@cache
def solids():
    return {n: p for n, p, *_ in E.scene("cut")}


def cylinders(p):
    """(base, axis, diameter, length) of every round cut of a part."""
    q = [c["params"] for c in p.cmds if c["command"] == "solid.cylinder" and c["params"]["operation"] == "cut"]
    return [(np.array(c["base"], float), np.array(c["axis"], float), float(c["diameter"]), float(c["height"])) for c in q]


def grids(points):
    """Splits points into full grids: [(xs, ys)], each x with each y."""
    by = defaultdict(set)
    for x, y in points:
        by[round(y, 1)].add(round(x, 1))
    rows = defaultdict(list)
    for y, xs in by.items():
        rows[tuple(sorted(xs))].append(y)
    return [(xs, sorted(ys)) for xs, ys in sorted(rows.items())]


class Plate:
    """frame: machine axes along X and Y of the sheet and towards the reader; box: lowest and highest corner in these axes, in machine coordinates."""

    def __init__(self, name, title, frame, material=STEEL, scale=.5, at=(120, 185), side="right", say=None, side_say=None, x=(), y=(), depth=(), notes=(), finish="", body=None, slanted=0):
        self.name, self.title, self.material, self.k, self.at, self.side, self.finish = name, title, material, scale, at, side, finish
        self.say, self.side_say, self.x, self.y, self.depth, self.notes = say or {}, side_say or {}, x, y, depth, notes
        self.body, self.slanted = body or solids()[name], slanted                # slanted: holes along no edge, told in the notes
        self.R = np.array([[{"X": 0, "Y": 1, "Z": 2}[a] == i for i in range(3)] for a in frame], float)
        assert np.linalg.det(self.R) > 0, "left-handed frame"
        self.lo, self.hi = self._box()
        self.size = self.hi - self.lo

    def _box(self):
        lo, hi, org = [], [], None
        for c in self.body.cmds:
            q = c["params"]
            if c["command"] == "solid.box" and q["operation"] in ("new", "join"):
                m, h = np.array(q["center"], float), np.array([q["length"], q["width"], q["height"]], float) / 2
                lo.append(m - h), hi.append(m + h)
            elif c["command"] == "sketch.create":
                org = np.array(q["plane"]["origin"], float)
            elif c["command"] == "sketch.line":
                pts = np.array(q["points"], float)
            elif c["command"] == "solid.extrude" and q["operation"] == "new":          # sketch in the X-Y plane
                lo.append(org + [*pts.min(0), 0]), hi.append(org + [*pts.max(0), q["distance"]])
        a, b = self.R @ np.min(lo, 0), self.R @ np.max(hi, 0)
        return np.minimum(a, b), np.maximum(a, b)

    def holes(self):
        """{"main" or "side": {key: [(x, y)]}}: key such as "5.5+10 top 14.5": diameters, each with side and depth unless it goes through."""
        stacks = {"main": defaultdict(list), "side": defaultdict(list)}
        slant = 0
        flat = {"right": 0, "left": 0, "below": 1}[self.side]
        for base, axis, d, h in cylinders(self.body):
            p, u = self.R @ base - self.lo, self.R @ axis
            i = int(np.argmax(abs(u)))
            if abs(u[i]) < .99:
                slant += 1
                continue
            a, b = sorted((p[i], p[i] + u[i] * h))
            view = "main" if i == 2 else "side" if i == flat else None
            assert view, f"{self.name}: hole Ø{d} along an axis that no view shows"
            low, high = a < .01, b > self.size[i] - .01
            how = "" if low and high else f" top {self.size[i] - a:.1f}" if high else f" bottom {b:.1f}" if low else f" inside {a:.1f}-{b:.1f}"
            stacks[view][tuple(round(float(q), 2) for j, q in enumerate(p) if j != i)].append((d, how))
        assert slant == self.slanted, f"{self.name}: {slant} slanted holes, the sheet tells of {self.slanted}"
        out = {}
        for view, s in stacks.items():
            g = defaultdict(list)
            for p, q in s.items():
                g["+".join(f"{d:g}{h}" for d, h in sorted(q))].append(p)
            out[view] = dict(g)
        return out

    def table(self):
        """[(letter, view, text, [(x, y)])]"""
        rows = []
        for view, said in (("main", self.say), ("side", self.side_say)):
            found = self.holes()[view]
            assert set(said) <= set(found), (self.name, view, set(said) - set(found))
            for key in sorted(found, key=lambda k: (-len(found[k]), k)):
                text, pts = said.get(key), found[key]
                if text is None:
                    assert not set("+ ") & set(key) and float(key) not in CORES, f"{self.name}, {view}: say what hole {key} is"
                    text = f"Ø{key} through"
                if text.startswith("slot"):                              # two round ends, one row
                    pts = [tuple(np.mean([p, q], 0)) for i, p in enumerate(pts) for q in pts[i + 1:] if np.hypot(*np.subtract(p, q)) < 9]
                rows.append((chr(65 + len(rows) + (len(rows) > 7)), view, text, pts))      # no letter I
        return rows

    def _paper(self, view, x, y):
        """Place on paper, from the middle of its view, of a point of the plate in the axes of that view."""
        (u, v, w), k = self.size, self.k
        if view == "main":
            return [(x - u / 2) * k, (y - v / 2) * k]
        if self.side == "below":                                          # x along X, y is the depth
            return [(x - u / 2) * k, -(y - w / 2) * k]
        return [(y - w / 2) * k * (1 if self.side == "right" else -1), (x - v / 2) * k]

    def build(self, name=None, folder=HERE, number=None):
        folder.mkdir(exist_ok=True)
        tmp = S.OUT / f"drawing_{self.name}"
        tmp.mkdir(parents=True, exist_ok=True)
        move = np.c_[self.R, -self.lo]
        step = lambda n, cmds, load=None: run_script(cmds, str(tmp / f"{n}.json"), results=True, save=str(tmp / f"{n}.sc"), extra=["--in", str(tmp / f"{load}.sc")] if load else [])
        run_script(emit(self.body, self.name, move), str(tmp / "s.json"), outs=[str(folder / f"{self.name}.step")])
        (u, v, w), k, (cx, cy) = self.size, self.k, self.at
        gap = 24
        place = {"right": (cx + (u + w) / 2 * k + gap, cy), "left": (cx - (u + w) / 2 * k - gap, cy), "below": (cx, cy - (v + w) / 2 * k - gap)}[self.side]
        r = step("a", emit(self.body, self.name, move) + [
            cmd("drawing.create", name=self.name, template="iso-a3-part", projection="first"),
            cmd("drawing.view.base", sheet="Sheet 1", view="top", scale=f"{k:g}:1" if k >= 1 else f"1:{1 / k:g}", position_mm=[cx, cy])])
        doc, base = r[-2]["id"], r[-1]["view"]
        opened = cmd("drawing.open", drawing=doc, reply="short")
        r = step("b", [opened, cmd("drawing.view.projected", parent=base, side=self.side, place={"at": list(place)}),
                       cmd("drawing.view.projected", parent=base, side="above_right", place={"at": [372, 245]})], "a")
        side = r[1]["view"]
        views, ops = {"main": base, "side": side}, [cmd("drawing.view.edit", view=r[2]["view"], set={"scale": "1:5" if k < 1 else "1:2" if k == 1 else "1:1"})]
        dim = lambda view, kind, **p: ops.append(cmd("drawing.dimension.add", view=views[view], kind=kind, decimals=1, **p))
        for pts, way in ((self.x, "horizontal"), (self.y, "vertical")):
            if not pts:
                dim("main", {"overall": {"body": self.name, "direction": way}}, line_through_mm=[cx, cy + v * k / 2 + 10] if way == "horizontal" else [cx - u * k / 2 - 10, cy])
        for pts, way in ((self.x, "horizontal"), (self.y, "vertical")):
            if pts:
                o, *t = pts
                dim("main", {"ordinate": {"origin": {"point": list(map(float, o))}, "targets": [{"point": list(map(float, q))} for q in t], "direction": way}}, offset_mm=-10 if way == "horizontal" else 8)
        for i, (a, b, tol) in enumerate(self.depth):
            line = [place[0] + u * k / 2 + 9 + 8 * i, place[1]] if self.side == "below" else [place[0], place[1] - v * k / 2 - 9 - 8 * i]
            dim("side", {"faces": {"a": list(map(float, a)), "b": list(map(float, b))}}, line_through_mm=line, **({"tolerance": {"plus": tol[0], "minus": -tol[1]}} if tol else {}))
        note = lambda at, text, **p: ops.append(cmd("drawing.note.add", anchor={"sheet": "Sheet 1"}, at=[float(q) for q in at], content=text, cap_mm=p.pop("cap", CAP), **p))
        rows = self.table()
        if rows:
            y, xs = self.table_at[1], [self.table_at[0] + q for q in (0, 7, 15, 87, 125)]
            for q, t in zip(xs, ("", "No.", "Hole", "X", "Y")):
                note((q, y), t)
            y -= ROW + .6
            for letter, view, text, pts in rows:
                for i, (gx, gy) in enumerate((x[j:j + 4], y) for x, y in grids(pts) for j in range(0, len(x), 4)):
                    cells = [letter if not i else "", str(len(gx) * len(gy)), text if not i else "same", "  ".join(f"{q:g}" for q in gx), "  ".join(f"{q:g}" for q in gy)]
                    if view == "side":
                        cells[3:] = [("" if self.side == "below" else "Y: ") + cells[3], "from the back: " + cells[4]]
                    for q, t, wide in zip(xs, cells, (6, 7, 71, 37, 56)):
                        assert len(t) * 1.75 < wide, f"{self.name}: {t} is too long for its column"
                        if t:
                            note((q, y), t)
                    y -= ROW
                d = max([float(k) for k in re.findall(r"[ØM](\d+\.?\d*)", text)] or [8.0]) * self.k
                off = 0 if d > 14 else d * .35 + 1.8                          # in the middle of a large bore, else beside the hole
                for p in pts:
                    a = self._paper(view, *p)
                    ops.append(cmd("drawing.note.add", anchor={"view": views[view]}, at=[a[0] + off, a[1] + off], content=letter, cap_mm=CAP))
        c = self._paper("main", 0, 0)
        ops.append(cmd("drawing.note.add", anchor={"view": base}, at=[c[0] - 5, c[1] - 4.5], content="0", cap_mm=3.5))
        head = "Surfaces Ra 3.2. X (right) and Y (up) count from corner 0 of the rectangle around the part, on its back: the origin of the STEP file."
        note((25, 58), "\n".join([head, *self.notes]), wrap_mm=195, cap=3.0)
        cells = {"title": self.title, "identification_number": number or "", "material": self.material, "finish": self.finish, "general_tolerances": GENERAL, "legal_owner": "IntuiLATHE", "mass": " ",
                 "document_status": "draft, not made yet"}
        step("c", [opened, *ops, cmd("drawing.sheet.set", sheet="Sheet 1", title_block_overrides=cells)], "b")
        r = step("d", [opened, cmd("drawing.check"), cmd("drawing.export", sheet="Sheet 1", format="pdf", path=str(folder / f"{self.name}.pdf"), stamp=False),
                       cmd("drawing.export", sheet="Sheet 1", format="png", path=str(folder / f"{self.name}.png"), dpi=130)], "c")
        return [f for f in r[1]["findings"] if f["kind"] not in ("empty_field", "overridden")]

    table_at = (222, 195)


def saddle():
    s = Plate("saddle", "Saddle", "ZXY", scale=.5, at=(112, 178), say={
        "3.3": "M4 through, X rails", "5.5+10 top 14.5": "Ø5.5 through, sunk Ø10 x 14.5 in front", "5": "M6 through", "5.5+10 bottom 6.0": "Ø5.5 through, sunk Ø10 x 6 at the back",
        "5.5+10 top 6.0": "Ø5.5 through, sunk Ø10 x 6 in front", "3.3 top 10.0": "M4 x 10 deep", "4.2 top 12.0": "M5 x 12 deep"},
        x=[(0, 0, 25), (117, 294, 25), (121, 139, 25), (149.5, 191, 25), (185, 149, 25), (241, 132, 25), (245, 0, 25), (279.1782, 294, 25)],
        y=[(0, 0, 25), (241, 132, 25), (121, 139, 25), (185, 149, 25), (185, 191, 25), (121, 201, 25), (241, 208, 25), (0, 274, 25), (279.1782, 276, 25), (117, 294, 25)],
        depth=[((100, 100, 0), (20, 20, 25), (.05, -.05))], notes=(
        "Glue the shoulder strip of the X rail on before milling. Mill both seats of the X rails and the edge of the shoulder in one clamping: flat and parallel to the back within 0.015.",
        "Groove on the back for the Z screw: from Y 158.5 to 181.5, 12.5 deep, right across. Back, where the Z carriages sit: flat within 0.015. Holes within Ø0.2 of their place."))
    return s


def turret_foot():
    return Plate("turret_foot", "Foot of the turret", "ZXY", scale=1, at=(100, 190), side="below", say={
        "4.5+7.4 top 8.0": "Ø4.5 through, Ø7.4 to 12 above the back", "4.5+8 top 4.6": "Ø4.5 through, sunk Ø8 x 4.6 in front", "8.1": "M8 through", "2.5 inside 7.5-18.0": "M3 x 10 deep"},
        x=[(0, 0, 17.4), (34, 0, 17.4), (84, 0, 17.4), (118, 0, 17.4), (120, 16.5, 20)], y=[(0, 0, 17.4), (0, 16.5, 20), (0, 112.5, 20), (0, 129, 17.4)],
        depth=[((110, 60, 0), (60, 90, 20), (.05, -.05)), ((60, 60, 12), (110, 60, 0), None), ((10, 5, 17.4), (110, 60, 0), None)], notes=(
        "Back, where the four X carriages sit, flat within 0.015. Front, where the turret stands, flat and parallel to the back within 0.02. Ears 17.4 thick at both ends.",
        "Groove on the back for the block of the X nut: 30 wide from X 43, 12 deep, right across. Screws in D may reach 18 deep, or they meet the carriages."))


def z_nut_block():
    return Plate("z_nut_block", "Block of the Z nut", "XYZ", scale=1, at=(100, 195), side="below", say={
        "36.2": "Ø36.2 +0.1 through", "5": "M6 through"}, side_say={"4.2 inside 8.0-25.0": "M5 x 16 deep from above"},
        x=[(0, 0, 14), (12, 24, 14), (72, 24, 14), (84, 0, 14)], y=[(0, 0, 14), (0, 24, 14), (12, 49, 14)], depth=[((5, 5, 0), (5, 5, 14), None)], notes=(
        "Front face, where the nut sits, square to the two upper faces of the wings within 0.02.",))


def x_nut_block():
    return Plate("x_nut_block", "Block of the X nut", "YZX", scale=2, at=(162, 185), side="left", say={
        "28.2": "Ø28.2 +0.1 through", "4.2 top 15.0": "M5 x 15 deep from the front"}, side_say={"3.3 top 12.0": "M4 x 12 deep"},
        depth=[((12, 2, 0), (12, 2, 40), None)], notes=("Front face, where the nut sits, square to the face with the threads M4 within 0.02.",))


def x_float():
    return Plate("x_float", "Lower bearing of the X screw", "YZX", scale=2, at=(85, 185), side="right", say={"22+26 top 8.0": "Ø22 through, sunk Ø26 H7 x 8 in front"},
                 side_say={"4.2 bottom 12.0": "M5 x 12 deep"}, depth=[((3, 3, 0), (3, 3, 11), None)], notes=(
        "Bearing 6000ZZ. Its axis 25 ±0.02 above the left face, which stands on the saddle, square to that face within 0.02. Ra 0.8 in the seat.",))


def z_motor_plate():
    return Plate("z_motor_plate", "Plate of the Z motor", "XYZ", scale=1, at=(100, 195), side="below", say={"50": "Ø50 H8 through", "4.2": "M5 through"},
                 side_say={"6.6 bottom 39.0": "Ø6.6 through the wings"}, x=[(0, 0, 15), (9, 61, 15), (69, 61, 15), (78, 0, 15)], y=[(0, 0, 15), (0, 20, 15), (9, 61, 15)],
                 depth=[((9.5, 40, 0), (9.5, 40, 15), None)], notes=(
        "Lower face, which stands on the bed, square to the front within 0.02. Bore 31 ±0.05 above it.",))


def x_motor_bracket():
    return Plate("x_motor_bracket", "Bracket of the X motor", "YZX", scale=1, at=(85, 185), side="right", say={"50 top 5.0": "Ø50 +0.2 through", "5.5 top 5.0": "Ø5.5 through"},
                 side_say={"6.6 bottom 7.0": "slot 6.6 x 14.6, along Y"}, depth=[((2, 30, 0), (60, 30, 26), None), ((60, 3, 22.1), (60, 3, 26), None)], notes=(
        "Sheet 4 mm, one bend of 90°, outer size of the foot 26, inner radius 4 or less; the solid shows it with a sharp corner. The cutting file is in design/flat/.",))


def motor_plate():
    return Plate("motor_plate", "Plate of the spindle motor", "XYZ", scale=1, at=(100, 185), side="right", say={"95.1": "slot 95.1 +0.1 x 99.6", "9": "slot 9 x 13.5"},
                 x=[(0, 13, 7.95), (13, 0, 7.95), (111, 0, 7.95)], y=[(13, 0, 7.95), (0, 13, 7.95), (0, 111, 7.95)], depth=[((3, 60, 0), (3, 60, 7.95), None)], notes=(
        "Plate 8 mm. X and Y are the middles of the slots. All slots run the same way, 4.5 long between their round ends, 4.5° from Y (0.35 to the right over 4.49 up): the motor slides on them to tighten the belt.",))


def encoder_plate():
    return Plate("encoder_plate", "Plate of the encoder", "XYZ", ALU, scale=1, at=(100, 190), side="right", say={
        "20.1": "Ø20.1 +0.1 through", "3.4+6.2 bottom 3.0": "Ø3.4 through, sunk Ø6.2 x 3 at the back", "5.5": "slot 5.5 x 9.5, along Y"}, depth=[((3, 3, 0), (3, 3, 5), None)])


PARTS = {f.__name__: f for f in (saddle, turret_foot, z_nut_block, x_nut_block, x_float, z_motor_plate, x_motor_bracket, motor_plate, encoder_plate)}


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or list(PARTS), PARTS, folder=HERE, number=lambda n: f"IL-P-{list(PARTS).index(n) + 1:02d}"))
