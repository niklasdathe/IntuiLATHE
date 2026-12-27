"""Workshop drawings of the turret's machined parts, one A3 sheet each, straight from the solids of turret/model.py.

python3 -m turret.drawings [part ...]   writes turret/drawings/<part>.pdf, .png and .step
First angle projection (ISO 5456-2), sizes ISO 129-1, fits ISO 286-1, geometrical tolerances ISO 1101 with datums ISO 5459, general tolerances ISO 2768-mK.
A size on a sheet is measured on the solid by SolidCraft; only its tolerance is written here. All tolerances are our choice (assumed), none is tested.
"""
from __future__ import annotations

import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from intuilathe import scene as S
from intuilathe.sclib import emit, mat, rotz, run_script

from . import model as M

HERE = Path(__file__).parent / "drawings"
GENERAL = "ISO 2768-mK, ISO 8015. Edges ISO 13715: -0.2 / +0.2"
SURFACE = "Surfaces Ra 3.2, with a fit or a tolerance frame Ra 0.8. Sizes not shown: STEP file of the part."


def cmd(command, /, **p):
    return {"command": command, "params": p}


class Sheet:
    """One drawing: a view from the front (-z) and a section through the index axis beside it, z to the left.

    Points in the section are (z, r): r above the axis when positive. Places on paper are given as offsets in mm from such a point."""

    def __init__(self, body, title, material, finish="", scale=1.0, at=(95, 190), sec_x=255, move=None, view="bottom", cut=False, notes=()):
        self.body, self.title, self.material, self.finish, self.k = body, title, material, finish, scale
        self.view, self.at, self.sec_x, self.cut, self.notes, self.move = view, at, sec_x, cut, notes, move
        self.ops, self.later, self.lines = [], [], {}

    def _p(self, z, r):
        """Point of the body: seen from the front, up on paper is -y of the body as it was placed by `move`."""
        return [0, -r if self.view == "bottom" else r, z]

    # -- sizes in the section ------------------------------------------------------------------------
    def dia(self, z, r, off, tol=None, name=None, text=None):
        """Diameter of the round face at (z, r). `off`: its line stands so many mm of paper left of the part, or right of it when negative."""
        side = -1 if off > 0 else 1
        x = side * ((self.extent[1] - self.extent[0]) / 2 * self.k + abs(off))
        self._dim("sec", {"cylinder": {"face": self._p(z, r)}}, tol, name, text, (x, 0.0))
        if name:
            self.lines[name] = (x, abs(r) * self.k)
        return self

    def len(self, a, b, off, tol=None, name=None, text=None):
        """Distance along z between two flat faces, each given by a point (z, r); `off` mm of paper above the part, below when negative."""
        y = (self.r * self.k + off) if off > 0 else (-self.low * self.k + off)
        self._dim("sec", {"faces": {"a": self._p(*a), "b": self._p(*b)}}, tol, name, text, (0.0, y))
        return self

    def _dim(self, view, kind, tol, name, text, through):
        cx = self.sec_x if view == "sec" else self.at[0]
        p = dict(view=view, kind=kind, decimals=self.decimals, line_through_mm=[cx + through[0], self.at[1] - self.mid * self.k + through[1]])
        if text:                                                                      # SolidCraft shows a typed text without the tolerance
            p["override_text"] = f"{text} {tol}" if tol else text
        elif tol:
            p["tolerance"] = {"fit": tol} if isinstance(tol, str) else {"plus": tol[0], "minus": -tol[1]}
        self.ops.append((name, "drawing.dimension.add", p))

    decimals = 1
    marks = True                        # centre lines at every round face; off for toothed wheels

    # -- notes in the view from the front -----------------------------------------------------------------
    def call(self, p, at, text, view="base"):
        """Note with a leader to the edge through p; `at` on paper from the middle of the view."""
        self.ops.append((None, "drawing.note.add", dict(anchor={"edge": {"view": view, "edge": {"point": list(p)}}}, at=list(at), content=text, cap_mm=3.5)))
        return self

    # -- tolerances -----------------------------------------------------------------------------------------
    def _target(self, t):
        if isinstance(t, str):
            return {"dimension": ("#", t)}
        z, r = t
        return {"face": {"face": self._p(z, r), "end": ("@", z, r)}}

    def _at(self, target, at, row, up):
        """Paper place: given as (z, r, dx, dy), or for a diameter in line with its dimension line, `row` rows of 8 mm outside it."""
        if at:
            return ("@", *at)
        x, r = self.lines[target]
        return ("mm", x, (1 if up else -1) * (r + 7 + 8 * row) - (0 if up else 6) - self.mid * self.k)

    def datum(self, letter, target, at=None, row=0, up=False):
        q = self._at(target, at, row, up)
        self.later.append(("drawing.gdt.datum.add", dict(view="sec", controls=self._target(target), at=q, letters=letter)))
        return self

    def frame(self, kind, tol, target, *datums, at=None, row=0, up=True, dia=False):
        q = self._at(target, at, row, up)
        if q[0] == "mm":
            q = ("mm", q[1] - (3 if q[1] > 0 else 4 + 6 * (len(datums) + dia)), q[2])
        p = dict(view="sec", controls=self._target(target), at=q, characteristic=kind, tolerance_mm=tol)
        if datums:
            p["datums"] = [{"letters": d} for d in datums]
        if dia:
            p["diameter"] = True
        self.later.append(("drawing.gdt.frame.add", p))
        return self

    # -- run ---------------------------------------------------------------------------------------------------
    def build(self, name, folder=HERE, number=None):
        """Writes <folder>/<name>.pdf, .png and .step; number: of the drawing, IL-T-.. of the turret if not given."""
        folder.mkdir(exist_ok=True)
        tmp = S.OUT / f"drawing_{name}"
        tmp.mkdir(parents=True, exist_ok=True)
        step = lambda n, cmds, load=None: run_script(cmds, str(tmp / f"{n}.json"), results=True, save=str(tmp / f"{n}.sc"), extra=["--in", str(tmp / f"{load}.sc")] if load else [])
        k = f"{self.k:g}:1" if self.k >= 1 else f"1:{1 / self.k:g}"
        x, y = self.at
        top, foot = self.r + 9 / self.k, self.low + 9 / self.k
        run_script(emit(self.body, self.body.name), str(tmp / "s.json"), outs=[str(folder / f"{name}.step")])
        r = step("a", emit(self.body, self.body.name, self.move) + [
            cmd("drawing.create", name=name, template="iso-a3-part", projection="first"),
            cmd("drawing.view.base", sheet="Sheet 1", view=self.view, scale=k, position_mm=[x, y])])
        doc, base = r[-2]["id"], r[-1]["view"]
        opened = cmd("drawing.open", drawing=doc, reply="short")
        line = {"kind": "full", "points": [[0, y] for y in ((top, -foot) if self.cut else (-foot, top))], "arrows": "right"}
        r = step("b", [opened, cmd("drawing.view.section", parent=base, line=line, place={"at": [self.sec_x, y]}),
                       cmd("drawing.auto_center_mark.set", view=base, enabled=self.marks)], "a")
        sec, bb = r[1]["view"], r[1]["boundary_mm"]
        r = step("b2", [opened, cmd("drawing.auto_center_mark.set", view=sec, enabled=self.marks)], "b")
        ids, views = {}, {"base": base, "sec": sec}
        ops = [cmd(c, **{**p, **({"view": views[p["view"]]} if "view" in p else {}),
                         **({"anchor": {"edge": {**p["anchor"]["edge"], "view": views[p["anchor"]["edge"]["view"]]}}} if "anchor" in p else {})}) for _, c, p in self.ops]
        r = step("c", [opened, *ops], "b2")
        for (n, *_), q in zip(self.ops, r[1:]):
            if n:
                ids[n] = q["id"] if "id" in q else q["dimension"]
        z0, z1 = self.extent
        put = lambda t: [((z0 + z1) / 2 - t[1]) * self.k + (t[3] if len(t) > 3 else 0), (t[2] - self.mid) * self.k + (t[4] if len(t) > 4 else 0)]

        def fill(v):
            if isinstance(v, tuple):
                return ids[v[1]] if v[0] == "#" else list(v[1:]) if v[0] == "mm" else put(v)
            return {a: fill(b) for a, b in v.items()} if isinstance(v, dict) else v
        text = "\n".join([SURFACE, *self.notes])
        cells = {"title": self.title, "identification_number": number or f"IL-T-{list(PARTS).index(name) + 1:02d}", "material": self.material, "finish": self.finish, "general_tolerances": GENERAL,
                 "legal_owner": "IntuiLATHE", "mass": " ", "document_status": "draft, not made yet"}
        out = [opened, *[cmd(c, **{a: (views[b] if a == "view" else fill(b)) for a, b in p.items()}) for c, p in self.later],
               cmd("drawing.note.add", anchor={"sheet": "Sheet 1"}, at=[25, 60], content=text, cap_mm=3.5, wrap_mm=195),
               cmd("drawing.sheet.set", sheet="Sheet 1", title_block_overrides=cells)]
        step("d", out, "c")
        r = step("e", [opened, cmd("drawing.check"), cmd("drawing.export", sheet="Sheet 1", format="pdf", path=str(folder / f"{name}.pdf"), stamp=False),
                       cmd("drawing.export", sheet="Sheet 1", format="png", path=str(folder / f"{name}.png"), dpi=130)], "d")
        return [f for f in r[1]["findings"] if f["kind"] not in ("empty_field", "overridden")]

    def over(self, z0, z1, r, low=None):
        """The part reaches from z0 to z1 and to radius r above the axis, `low` below it (the same if not given)."""
        self.extent, self.r, self.low = (z0, z1), r, r if low is None else low
        self.mid = (self.r - self.low) / 2
        return self


STEEL, NITRO = "C45 (1.0503)", "nitrocarburised after machining"


def groove_ring():
    s = Sheet(M.groove_ring(), "Grooved ring", STEEL, NITRO, notes=(
        "24 V grooves 90°, 8 wide at the face, equally spaced, milled in one clamping: each within 0.02 of its place at radius 38, all of the same depth within 0.02.",)).over(32.6, 53, 44)
    s.dia(48, 44, 14, "g6", "od", "Ø88").dia(45, 17, -12, "H7", "bore", "Ø34").dia(39, 42.45, -26, (0, -.05))
    s.len((32.6, 25), (53, 25), 12, (0, -.02)).len((38, 43.5), (40.7, 43.5), -10, (.1, 0)).len((40.7, 43.5), (53, 43.5), -20)
    s.datum("A", (53, -30), at=(53, -30, -26, -4)).datum("B", "od")
    s.frame("perpendicularity", .02, "od", "A", dia=True).frame("flatness", .01, (53, 30), at=(53, 30, -48, -8))
    s.frame("parallelism", .01, (32.6, 24), "A", at=(32.6, 24, 36, 14)).frame("concentricity", .02, "bore", "B", dia=True, up=False)
    p = M.polar(24, 22.5, 32.6)
    s.call((p[0] * (1 - 4.75 / 24), p[1] * (1 - 4.75 / 24), 32.6), (15, 52), "4x Ø5.5 through, Ø9.5 x 6 deep, on Ø48")
    return s


def roller_ring():
    a, b = M.C["moving_z"]
    s = Sheet(M.roller_ring(), "Roller ring", STEEL, NITRO, view="top", cut=True, notes=(
        f"3 seats for rollers Ø8 m6 x 10 at 120°, from radius 32.8 to 43.2: axis {M.roller_z() - a:.2f} ±0.02 above A, the three equal within 0.01, on a radius within 0.02.",
        "4 threads M4 through on Ø40. 6 holes Ø5.5, countersunk 90° to Ø11.2, on Ø76.")).over(a, b, 43.95)
    s.dia(28, 43.95, 14, (0, -.1), "od").dia(28, 15.01, -14, "H7", "bore", "Ø30").len((a, 25), (b, 25), 12, (0, -.02))
    s.datum("A", (a, -36), at=(a, -36, 20, -12)).frame("flatness", .01, (a, 26), at=(a, 26, 22, 14)).frame("parallelism", .01, (b, 26), "A", at=(b, 26, -52, 26))
    s.frame("perpendicularity", .02, "bore", "A", dia=True, up=False)
    return s


def turret_disc():
    d = M.D
    s = Sheet(M.disc(), "Turret disc", STEEL, NITRO, at=(105, 172), sec_x=275, move=mat(rotz(45)), notes=(
        "4 slots 12 deep across the flats and 4 bores Ø20 H7 alternate every 45°; the bores lie on Ø116 within 0.05 of C, square to A within 0.02.",
        "Slots: floor 8 ±0.05 below the front face, parallel to A within 0.02, all four at the same height within 0.03; flats 60 from the axis.",
        "Three slots have a lug, 24 wide, 16 thick and 80 from the axis, level with the slot floor, hollowed out Ø37 about a line 92.5 from the axis in the middle plane of the station, and a wall 12 wide beside the shank, 76 from the axis. The slot for the blade has neither.",
        "4 threads M6 x 16 beside the slots, 8 threads M8 from the rim into the bores, 6 threads M5 x 9 on Ø76 in the pocket, 4 holes Ø4.5 on Ø40.")).over(d["z"][0], d["neck_z"], 73)
    s.dia(30, 73, 34, None, "od").dia(42, 47.5, 10, (0, -.1), "neck").dia(30, 44.2, 22, "H8", "pocket").dia(23, 15.01, -12, "H7", "bore", "Ø30").dia(12, 25.05, -42, "H8", "head", "Ø50")
    s.len((8, 40), (38, 72), 10).len((8, 40), (45, 46), 19).len((8, 30), (21, 22), -8).len((8, 30), (24, 36), -16, (.02, -.02))
    s.datum("A", (24, -38), at=(38, -38, -62, -26)).datum("C", "bore").frame("flatness", .01, (24, 36), at=(45, 36, -62, 28))
    s.frame("perpendicularity", .02, "bore", "A", dia=True).frame("concentricity", .1, "pocket", "C", dia=True, up=False)
    return s


def shaft():
    h = M.SH
    s = Sheet(M.shaft(), "Shaft", "42CrMo4+QT (1.7225)", NITRO, at=(75, 200), sec_x=250, notes=(
        "Thread Tr24 x 5-7e over the full length of Ø24, ground or rolled. It runs in the bronze hub: Ra 0.4 on the flanks.",
        "8 flutes 90°, 1.9 deep, every 45°, for the ball plungers; edges rounded 0.2.",
        "4 holes Ø4.5, countersunk 90° to Ø9.4, on Ø40, between the flutes. Cross hole Ø3 H11 for the pin of the dog, square to the first flute.")).over(h["head_z"], h["end_z"], 25)
    s.dia(18, 25, -12).dia(30, 15, -24, "h6", "od").dia(80, 12, 24, None, "th", "Tr24x5-7e").dia(109, 8, 12, "h7", "end")
    s.len((15, 20), (21, 23), 10).len((21, 23), (70, 13.5), 10).len((70, 13.5), (101, 10), 10).len((15, 23), (111, 5), 20)
    s.datum("A", "od", row=1).frame("perpendicularity", .01, (21, -22), "A", at=(21, -22, -40, -22))
    s.frame("concentricity", .02, "end", "A", dia=True, up=False, row=1)
    return s


def bearing_seat():
    a, b = M.BEARING_Z, M.SNAP_Z
    s = Sheet(M.bearing_seat(), "Bearing seat", STEEL, "", move=mat(rotz(90)), notes=("Flat for the worm: 30.5 from the axis.",)).over(a, b, 34)
    s.dia(92, -33.9, 14, "g6", "od", "Ø68").dia(92, 26.01, -12, "H7", "bore", "Ø52").dia(97.5, 23.5, -24)
    s.len((a, -30), (b, -30), 19, (0, -.05)).len((a, -30), (96.5, -24.5), 10, (0, -.05))
    s.datum("A", "od").frame("concentricity", .03, "bore", "A", dia=True, up=False)
    return s


def wheel_hub():
    s = Sheet(M.wheel(ring=False), "Hub of the worm wheel", "CuSn12-C (CC483K)", "", at=(80, 190), sec_x=250, scale=2, notes=(
        "Thread Tr24 x 5-7H through, Ra 0.4 on the flanks. Turn thread, Ø40 and flange in one clamping.",
        "The bought wheel is bored to Ø40 H7 and pressed on from behind against the flange: Ø40 s6 over its 12 mm, h6 elsewhere.",
        "Pin Ø5 m6 x 19, 10 deep in the rear face, on radius 17.4; bond with retaining compound.")).over(66.6, 107, 28)
    s.dia(82, 20, 12, "h6", "od").dia(68, 15.5, -10).dia(85, 12.025, -23, None, "th", "Tr24x5-7H").dia(73, 28, 25)
    s.len((66.6, 18), (70.2, 13), -8).len((66.6, 18), (71, 25), 8).len((71, 25), (76, 25), 16, (0, -.05)).len((66.6, 18), (98, 15), 24)
    s.datum("A", "th").frame("concentricity", .02, "od", "A", dia=True, up=False, row=2).frame("perpendicularity", .02, (71, -25), "A", at=(71, -25, 14, -24))
    return s


def dog():
    s = Sheet(M.dog()[0], "Dog", STEEL, NITRO, scale=2, view="top", cut=True, notes=(
        "Driver 24° wide, to radius 25. Cross hole Ø3 H11 square to it, drilled together with the shaft. The magnet Ø8 x 3 is glued on at radius 20.",)).over(101.2, 107.2, 14)
    return s.dia(102.0, 14, 14).dia(102.0, 8, -12, "H7", "bore").len((101.2, 11), (107.2, 11), 10)


def worm_carrier():
    x = M.worm_x()
    e = x["right"] + 7
    s = Sheet(next(p for p in M.worm_and_motor() if p.name == "worm_carrier"), "Bearing carrier of the worm", "EN AW-6082-T6", "", scale=2,
              move=[[0, 0, -1, M.W["z"]], [0, 1, 0, -M.Y_W], [1, 0, 0, 0]]).over(x["right"] + .5, x["ring"], 15)
    s.dia(28, 14.99, 14, "g6", "od", "Ø30").dia(28, 11.01, -12, "J7", "bore", "Ø22").dia(e + 1, 8.5, -24)
    s.len((x["right"] + .5, 13), (x["ring"], 13), 10, (0, -.05)).len((e, 10), (x["ring"], 13), 19, (0, -.05))
    return s.datum("A", "od").frame("concentricity", .02, "bore", "A", dia=True, up=False)


def housing():
    s = Sheet(M.housing(), "Housing, index axis", "EN AW-6082-T6", "hard anodised 25 µm, fits masked", at=(90, 180), sec_x=265, move=mat(rotz(180)), notes=(
        "Foot face 48 ±0.05 below B, parallel to it within 0.02. 4 holes Ø9 for M8, Ø14 from above to 14 over the foot, at x ±40, z 14 and 76 from the front.",
        "4 threads M5 x 7 on Ø48 in the floor A at 22.5°, 4 threads M5 x 12 on Ø92 in the rear face at 45°. 2 threads M8 x 1.25 for the ball plungers, 11.4 behind the front.",
        "Worm side, belt pocket and motor face: sheet 2.")).over(46, 130, 61.5, 48)
    s.dia(49, 44, -10, "H7", "seat").dia(57, 15.2, -22).dia(64, -34, -34, "H8", "bore").dia(99, 35.5, 12, (.3, 0))
    s.len((46, 46), (53, 30), 10, (.02, -.02)).len((53, 30), (61.6, 25), -24).len((46, 46), (98.2, 35), 19, (.05, -.05)).len((98.2, 35), (100.9, 35), 10, (.1, 0))
    s.len((46, -46), (114, 40), -8).len((46, -46), (130, -40), -16)
    s.datum("A", (53, -30), at=(46, -30, 56, -14)).datum("B", "seat")
    s.frame("flatness", .01, (53, 30), at=(46, 30, 56, 14)).frame("perpendicularity", .01, "seat", "A", dia=True, up=False, row=1)
    s.frame("concentricity", .03, "bore", "B", dia=True, up=False, row=1).frame("parallelism", .02, (61.6, -28), "A", at=(130, -28, -36, 8))
    return s


def housing_worm():
    q, g, x = M.B["worm_bearings"], M.B["ring_worm"], M.worm_x()
    s = Sheet(M.housing(), "Housing, worm axis", "EN AW-6082-T6", "hard anodised 25 µm, fits masked", at=(90, 172), sec_x=265,
              move=[[0, 0, 1, -M.W["z"]], [0, -1, 0, M.Y_W], [1, 0, 0, 0]], notes=(
        "Axis of the worm 42.5 ±0.03 from the index axis B of sheet 1, square to it within 0.03, 36 ±0.05 behind the front face.",
        "Bore all diameters of the worm in one clamping from the open side.",
        "4 threads M3 x 8 in the top face for the motor plate, countersunk Ø4.2: x -16 and 20, 56.5 and 64 from the front.")).over(-48, 48, 19, 90.5)
    s.dia(x["left"] + 2, 11.01, 12, "J7", "left", "Ø22").dia(-27, 8.5, 24).dia(28, 15, -10, "H7", "bore", "Ø30").dia(x["ring"] + .6, 15.7, -24, (.2, 0))
    s.len((-48, -60), (M.POCKET_X, 12), -8).len((M.POCKET_X, 12), (x["left"], 9.5), 10).len((x["left"], 9.5), (-18, 13), 18, (0, -.05)).len((x["left"], 9.5), (x["ring"], 15.4), 26, (.1, 0))
    s.len((x["ring"], 15.4), (x["ring"] + g["m"], 15.4), 10, (.1, 0)).len((x["left"], 9.5), (M.WORM_END, 17), 34)
    s.datum("C", "bore").frame("concentricity", .02, "left", "C", dia=True, up=False, row=1)
    return s


PARTS = {f.__name__: f for f in (housing, housing_worm, turret_disc, roller_ring, groove_ring, shaft, dog, wheel_hub, bearing_seat, worm_carrier)}


def main(names, parts=PARTS, **where):
    """where: folder and number (a function of the name) of another set of drawings."""
    number = where.pop("number", lambda n: None)
    with ThreadPoolExecutor(3) as ex:
        jobs = {n: ex.submit(lambda n=n: parts[n]().build(n, number=number(n), **where)) for n in names}
    for n, j in jobs.items():
        bad = str(j.exception())[-300:] if j.exception() else [f"{f['kind']}: {f['why']}"[:200] for f in j.result()]
        print(n, bad or "ok")
    return any(j.exception() for j in jobs.values())


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or list(PARTS)))
