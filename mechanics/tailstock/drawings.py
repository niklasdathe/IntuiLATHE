"""Workshop drawings of the tailstock's own parts, one A3 sheet each, straight from the solids of tailstock/model.py.

python3 -m tailstock.drawings [part ...]   writes tailstock/drawings/<part>.pdf, .png and .step
Made with the sheets of turret/drawings.py (turned parts) and design/plates.py (flat parts), same standards. Tolerances and materials without a source in params/tailstock.yaml are our choice
(assumed), none is tested.
"""
from __future__ import annotations

import sys
from pathlib import Path

from design.plates import Plate
from intuilathe.sclib import mat, rotz
from turret.drawings import Sheet, main

from . import model as M

HERE = Path(__file__).parent / "drawings"
P, L = M.P, M.LENGTH
Q, C, B, N = P["quill"], P["centre"], P["bearing"], P["knob"]
STEEL = "C45 (1.0503)"


def find(parts, name):
    return next(p for p in parts if (p.name if hasattr(p, "name") else p[0]) == name)


def quill():
    f, key = -Q["out"][0], Q["key"]
    s = Sheet(find(M.quill(Q["out"][0]), "ts_quill"), "Quill", "20MnV6, chromed bar 35 f7", "", at=(75, 185), sec_x=245, scale=1.5, move=mat(rotz(45)), notes=(
        f"Bought bar, only cut, bored and slotted. Keyway {key[0]:g} H9 wide, {key[1]:g} deep, from {key[2]:g} to {key[3]:g} behind the front face.",
        f"Groove for the snap ring DIN 472 - 28 x 1.2: Ø29.4, 1.3 wide, its rear side {B['front']:g} behind the front face.",
        "Bore Ø28 and its shoulder in one clamping: they set the bearings of the centre.")).over(f, f + Q["l"], Q["d"] / 2)
    s.dia(f + 20, 14, 12, "H7", "front", "Ø28").dia(f + 35, 11, 22, (.2, 0)).dia(f + 50, 6.5, -24, (.2, 0)).dia(f + 80, 9, -12, "H7", "nut", "Ø18")
    s.len((f, 16), (f + 30, 12.5), 10, (0, -.05)).len((f, 16), (f + 39, 8), 18).len((f + Q["l"] - Q["nut"][1], 7.5), (f + Q["l"], 16), 10).len((f, 16), (f + Q["l"], 16), 26)
    return s.datum("A", "front").frame("concentricity", .02, "nut", "A", dia=True, up=False)


def centre():
    f = -Q["out"][0]
    s = Sheet(find(M.quill(Q["out"][0]), "ts_centre"), "Live centre", "100Cr6 (1.3505)", "hardened 60 HRC, cone and seat ground", at=(70, 185), sec_x=230, scale=2, notes=(
        "Cone 60°. Grind cone and seat between the same centres.", "Thread M12 x 1.5-6g on the last 8 mm of the seat, undercut 1.5 wide before it.")).over(f - C["out"] - C["tip"], f + 36, C["collar_d"] / 2)
    s.dia(-10, 8, 12).dia(-2, 9, 24, (0, -.1)).dia(15, 6, -12, "h5", "seat", "Ø12")
    s.len((f + .5, 8.7), (0, 8), 10, (0, -.05), None, None).len((0, 8), (f + 36, 3), 10)
    return s.datum("A", "seat")


def cup():
    f1, end = L + N["washer"], N["end_z"] - N["grip_l"]
    s = Sheet(find(M.knob(), "ts_cup"), "Cup with screw", STEEL, "", at=(75, 185), sec_x=240, scale=1.5, notes=(
        f"Thread Tr12 x {N['screw'][1]:g}-7e on the whole pin. Turn pin, bore and flange in one clamping, or solder the pin in and turn the flange after it.",
        "Flange runs between two plastic washers: Ra 0.8, both faces.", "The grip is pressed onto the cup and pinned.")).over(37, end, N["flange_d"] / 2)
    s.dia(73, 27, 12).dia(83, 22, -12, "h9", "od", "Ø44").dia(76, 18.5, -24)
    s.len((37, 3), (end, 10), 10).len((f1 + .02, 25), (f1 + 3.98, 25), 18, (0, -.05)).len((82, 12), (end, 12), -10)
    return s


def sleeve():
    q = P["sleeve"]
    s = Sheet(find(M.fixed_small(), "ts_sleeve"), "Sleeve", "E355, honed tube 45 x 35 H9", "", at=(80, 185), sec_x=245, scale=1.5, move=mat(rotz(-45)), notes=(
        f"Bought tube. Slot {q['slot']:g} wide along the bottom, right through; deburr its inner edges, the quill lies on them.",
        "The slot points to the side here. 2 holes Ø14.1 opposite the slot, 10 and 30 behind the front face. The sleeve is cast in with resin while the quill stands in line with the spindle.")).over(0, L, q["od"] / 2)
    return s.dia(50, -22.5, 12).dia(50, -17.5, -12, "H9", "bore", "Ø35").len((0, -20), (L, -20), 10)


def _plate(i, title, say, extra=(), **p):
    n = f"ts_plate{i}"
    b = find(M.body(), n)
    return Plate(n, title, "XYZ", "S355J2 (1.0577)", scale=1, at=(112, 180), body=b, say=say, notes=(
        "Laser-cut contour after the STEP file. The four plates are stacked, glued and held by three screws M8 x 60; threads are cut after the glue has set.", *extra), **p)


BORE = {"48": "Ø48 through, for the sleeve"}
SEAT = "Thread M16 x 1.5 from the top down into the bore, at 45° between X and Y, {:g} behind the front of the stack."


def ts_plate1():
    return _plate(1, "Plate 1, front", {**BORE, "8": "M8 through"}, (SEAT.format(P["seat"]["z"][0]),), side_say={"8 bottom 24.0": "M8 x 24 deep, lever"}, slanted=1, depth=[((20, 60, 0), (20, 60, 20), None)])


def ts_plate2():
    return _plate(2, "Plate 2", {**BORE, "9": "Ø9 through"}, (SEAT.format(P["seat"]["z"][1]),), slanted=1, depth=[((20, 60, 0), (20, 60, 20), None)])


def ts_plate3():
    return _plate(3, "Plate 3", {**BORE, "9": "Ø9 through"}, side_say={"8 bottom 24.0": "M8 x 24 deep, lever"}, depth=[((20, 60, 0), (20, 60, 20), None)])


def ts_plate4():
    return _plate(4, "Plate 4, rear", {**BORE, "5": "M5 through", "9+14 top 8.8": "Ø9 through, sunk Ø14 x 8.8 in front"}, depth=[((20, 60, 0), (20, 60, 10), None)])


def ts_rail():
    r = P["rail"]
    neck = r["x"][1] - r["x"][0] - 2 * r["flank"]
    s = Plate("ts_rail", "Rail of the tailstock", "ZXY", "S355J2 (1.0577), 40 x 20", scale=.5, at=(118, 195), side="right", body=find(M.rail(), "ts_rail")[1],
                 say={"6.6+11 top 8.0": "Ø6.6 through, sunk Ø11 x 8 in front", "6 top 8.0": "Ø6 H7 x 8 deep, pin as stop"}, depth=[((5, 14, 0), (5, 10, 20), None)], notes=(
        f"Dovetail along both edges, over the whole length: straight for {r['land']:g} below the front face, then 45° inwards by {r['flank']:g}, neck {neck:g} wide down to the back.",
        "Front face and both flanks are milled on the machine, in the clamping of the Z rails: leave 0.5 on them (assumed). Scale engraved by laser after that, see params/tailstock.yaml."))
    s.table_at = (222, 150)
    return s


def ts_jaw():
    b = find(M.jaw(), "ts_jaw")
    q = next(c["params"]["points"] for c in b.cmds if c["command"] == "sketch.line")
    lo = [min(p[i] for p in q) for i in (0, 1)]
    pts = sorted({(round(p[0] - lo[0], 4), round(p[1] - lo[1], 4)) for p in q})
    one = lambda i: [(*p, L) for p in {p[i]: p for p in reversed(pts)}.values()]
    return Plate("ts_jaw", "Loose jaw", "XYZ", "S355J2 (1.0577)", scale=1.5, at=(75, 185), side="right", body=b, side_say={"9": "Ø9 through, clamping levers"}, x=sorted(one(0)), y=sorted(one(1), key=lambda p: p[1]),
                 depth=[((3, 20, 0), (3, 20, L), None)], notes=("Mill the whole contour in one clamping. The 45° flank clamps on the rail, the heel at the upper right leans on the column.",))


PARTS = {f.__name__: f for f in (quill, centre, cup, sleeve, ts_plate1, ts_plate2, ts_plate3, ts_plate4, ts_rail, ts_jaw)}


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or list(PARTS), PARTS, folder=HERE, number=lambda n: f"IL-R-{list(PARTS).index(n) + 1:02d}"))
