"""Workshop drawings of the turned parts of the spindle, one A3 sheet each, straight from the solids of design/spindle.py.

python3 -m design.drawings [part ...]   writes design/drawings/<part>.pdf, .png and .step
Made with the sheets of turret/drawings.py, same standards. Sizes are measured on the solid by SolidCraft. Fits come from params/spindle.yaml (our choice after the bearing
makers' usual advice, tables unverified), all other tolerances and the materials are our choice (assumed), none is tested.
"""
from __future__ import annotations

import sys
from pathlib import Path

from turret.drawings import Sheet, main

from . import spindle as S

HERE = Path(__file__).parent / "drawings"
G = S.G
QT, C45, ALU = "42CrMo4+QT (1.7225)", "C45 (1.0503)", "EN AW-6082-T6"


def part(name):
    return next(p for n, p, *_ in [S.shaft(), S.cartridge(), *S.covers(), *S.tail()] if n == name)


def spindle_shaft():
    z, f, t = G["bearing_back"], G["flange"], G["tail"]["z"]
    s = Sheet(part("spindle_shaft"), "Spindle shaft", QT, "", at=(70, 195), sec_x=255, scale=.5, notes=(
        "Finish bearing seats, register, face and outside of the flange between the same centres, last of all.",
        "Outside of the flange, from 4 to 12 behind its face: reference ring of the scanner, Ra 0.4, no marks.",
        "3 holes Ø8.4 through on Ø84 at 120°. 6 threads M4 x 11 on Ø36 in the rear face. Bore Ø27 +0.2 through.",
        "Thread M60 x 2-6g on the rear seat, 13 long from its groove on. Slot 8.2 wide down to radius 27.5 for the tab of the washer MB 12.")).over(t[0], f["register"][1], 48)
    s.dia(-6, -48, 12, (0, -.02), "od").dia(1.5, -36, 25, "h6", "reg").dia(-20, -34, 38)
    s.dia(-40, -30, 51, "k5", "front").dia(-140, -30, -25, "h5", "rear").dia(-190, -22.5, -12, "h6", "tail")
    s.len((0, -40), (f["register"][1], -20), 10, (0, -.05)).len((f["z"][0], -45), (0, -40), 18).len((z["front"], -32), (0, -40), 26, (.02, -.02))
    s.len((t[1], -25), (z["front"], -32), -12, (.05, -.05)).len((t[0], -20), (t[1], -25), -12).len((t[0], -20), (f["register"][1], -20), 34)
    s.datum("A", "front")
    s.frame("concentricity", .004, "rear", "A", dia=True).frame("concentricity", .005, "reg", "A", dia=True, up=False, row=2)
    s.frame("concentricity", .005, "od", "A", dia=True, up=False, row=3).frame("concentricity", .01, "tail", "A", dia=True, up=False, row=2)
    return s


def cartridge():
    (z0, z1), z = G["cartridge"]["z"], G["bearing_back"]
    front, rear = z["front"] - S.B["T"], z["rear"] + S.B["T"]
    s = Sheet(part("cartridge"), "Cartridge", C45, "", at=(78, 185), sec_x=265, notes=(
        "Bore both seats and their shoulders in one clamping. The seats set the bearings: Ra 0.8, shoulders square to A within 0.005.",
        "1 thread M4 through the wall for the set screw of the rear cover, 3 in front of the rear face, square to the axis. Groove for the circlip DIN 472 - 95 x 3 at the front.")).over(z0, z1, 55)
    s.dia(-80, -55, 12, (0, -.05), "od").dia(-40, 47.505, 26, "JS6", "front", "Ø95").dia(-140, 47.505, -14, "JS6", "rear", "Ø95").dia(-90, 42.5, -28, (.2, 0))
    s.dia(-23.5, G["circlip"]["groove"][0] / 2, 40, (.3, 0))
    s.len((front, -45), (z1, -52), 10, (.05, 0)).len((rear, -45), (front, -45), 10, (.02, -.02), "gap").len((z0, -52), (rear, -45), 10, (.05, 0)).len((z0, -52), (z1, -52), 19)
    s.datum("A", "rear").frame("concentricity", .005, "front", "A", dia=True, up=False, row=2).frame("concentricity", .05, "od", "A", dia=True, up=False)
    return s


def front_cover():
    f = G["front_cover"]
    s = Sheet(part("front_cover"), "Front cover", ALU, "", at=(80, 185), sec_x=240, notes=(
        "Gap seal: bore 0.25 larger all round than the shoulder of the shaft, two grooves 1.2 wide and 1.25 deep.",
        "Slot 4 wide from the grooves to the outside: it has to stand at the lowest point of the leaning machine, 45° from the plane of the section.")).over(*f["z"], 47.475)
    s.dia(-28, -47.475, 14, (0, -.05), "rim").dia(-23, -39, 24).dia(-29, 40, -14).dia(-22.4, 34.25, -26, (.05, 0), "bore")
    s.len((f["z"][0], -45), (f["rim"][1], -45), 10, (0, -.05)).len((f["z"][0], -45), (f["z"][1], -37), 18).len((f["inside"][1], 37), (f["z"][1], -37), -10)
    s.datum("A", "rim").frame("concentricity", .03, "bore", "A", dia=True, up=False)
    return s


def rear_cover():
    r = G["rear_cover"]
    (z0, z1), (fd, fz), v = r["z"], r["fit"], r["screw"]
    s = Sheet(part("rear_cover"), "Rear cover", ALU, "", at=(80, 185), sec_x=240, notes=(
        f"Groove 4.4 wide and {v['groove']:g} deep in the Ø{fd:g}, its middle {v['z'] - z1:g} in front of the shoulder: the tip of the set screw M4 stands in it.",
        "Slides into the rear seat by hand and comes off by hand: no glue, no press fit. Turned from Ø100 bar, second side held in its bore.")).over(z0, fz, r["od"] / 2)
    s.dia(z0 + 4, -r["od"] / 2, 14).dia(fz - 3, -fd / 2 + 0.025, 26, "f7", "fit", f"Ø{fd:g}").dia(fz - 3, r["inside"] / 2, -28).dia(z0 + 1.5, r["bore"] / 2, -14, (.1, 0))
    return s.len((z0, -46), (z1, -48), 10).len((z0, -46), (fz, -46), 19).len((z0, -46), (z0 + r["wall"], -40), -10)


def end_ring():
    e = G["end_ring"]
    z = G["pulley_z"][0] + e["recess"][1] - e["t"]
    s = Sheet(part("end_ring"), "End ring", C45, "", at=(85, 190), sec_x=230, scale=2, notes=(
        "Presses belt wheel, spacer and encoder ring against the step of the shaft. 6 holes Ø4.5, countersunk 90° to Ø8.1, on Ø36 at 60°.",)).over(z, z + e["t"], 29)
    s.dia(z + 2, -29, 14).dia(z + 2, 14, -14).len((z, -25), (z + e["t"], -25), 10, (0, -.05))
    return s.datum("A", (z, 25), at=(z, 25, 34, -2)).frame("parallelism", .01, (z + e["t"], -25), "A", at=(z + e["t"], -25, -45, -16))


def tail_spacer():
    z0, z1 = G["pulley_z"][1], G["encoder_ring"]["z"][0]
    s = Sheet(part("tail_spacer"), "Spacer", C45, "", at=(85, 190), sec_x=230, scale=2).over(z0, z1, 27)
    s.dia(-188, -27, 14).dia(-188, 22.51, -14, "H7", "bore", "Ø45").len((z0, -25), (z1, -25), 10, (0, -.05))
    return s.datum("A", (z0, 25), at=(z0, 25, 26, 14)).frame("parallelism", .005, (z1, -25), "A", at=(z1, -25, -52, -14))


def encoder_ring():
    z0, z1 = G["encoder_ring"]["z"]
    s = Sheet(part("encoder_ring"), "Encoder ring", ALU, "", at=(85, 185), sec_x=235, scale=1, notes=(
        f"100 teeth 2GT, outside Ø{S.ENC_D - 2 * S.EB['line']:.2f}. Cut from toothed bar if there is one of this size, else milled or eroded; the teeth on this sheet are simplified.",)).over(z0, z1, 32)
    s.marks = False
    s.dia(-172, 22.51, -14, "H7", "bore", "Ø45").len((z0, -26), (z1, -26), 10, (0, -.05))
    return s.datum("A", (z0, 26), at=(z0, 26, 34, -2)).frame("parallelism", .005, (z1, -26), "A", at=(z1, -26, -52, -14))


def pulley_spindle():
    z0, z1 = G["pulley_z"]
    d, deep = G["end_ring"]["recess"]
    s = Sheet(part("pulley_spindle"), "Belt wheel, spindle", ALU, "", at=(85, 185), sec_x=235, notes=(
        "Cut from the stock toothed bar 48 x 5M (HTD, outside Ø75.25), the teeth on this sheet are simplified. Recess and bore in one clamping.",)).over(z0, z1, 38)
    s.marks = False
    s.dia(-205, 22.51, -14, "H7", "bore", "Ø45").dia(z0 + 2, d / 2, -26, (.2, 0))
    s.len((z0, -33), (z1, -33), 10, (0, -.05)).len((z0, -33), (z0 + deep, -26), -10, (.05, 0))
    return s.datum("A", "bore").frame("perpendicularity", .01, (z1, -33), "A", at=(z1, -33, -52, -14))


PARTS = {f.__name__: f for f in (spindle_shaft, cartridge, front_cover, rear_cover, end_ring, tail_spacer, encoder_ring, pulley_spindle)}


def number(name):
    return f"IL-S-{list(PARTS).index(name) + 1:02d}"


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:] or list(PARTS), PARTS, folder=HERE, number=number))
