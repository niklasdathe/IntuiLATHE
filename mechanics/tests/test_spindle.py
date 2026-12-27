"""Spindle with makers' parts: their dimensions, limits and that nothing stands in the way of anything else."""
import math

import pytest

pytest.importorskip("gmsh")
pytest.importorskip("manifold3d")
from design import enclosure as E  # noqa: E402
from design import flat as F  # noqa: E402
from design import spindle as S  # noqa: E402
from intuilathe.params import load  # noqa: E402

MINE = ("spindle", "headstock", "drive")


@pytest.fixture(scope="module")
def scene():
    out = []
    for p in E.scene("cut"):
        try:
            out.append((*p, F.solid(p[1])))
        except Exception:                                           # spheres, turned shapes, points of the turret; none of them is part of the spindle
            assert p[3] not in MINE
    return out


@pytest.fixture(scope="module")
def box(scene):
    return {p[0]: p[4].bounding_box() for p in scene}               # x0, y0, z0, x1, y1, z1


def test_no_overlaps(scene):
    # Reference: two solid bodies can not share space; intended pairs (threads, rollers on their tracks) are listed in the design
    from design import fit
    from turret.meshfit import overlaps
    known = {frozenset(q) for q in E.FIT_IGNORE}
    group = {p[0]: p[3] for p in scene}
    bad = [q for q in overlaps([p[:4] for p in scene], {p[0]: p[4] for p in scene}) if (group[q[0]] in MINE or group[q[1]] in MINE) and frozenset(q[:2]) not in known]
    bad = [q for q in bad if not (q[0].startswith("bearing_") and q[1] == q[0] + "_rollers" and q[2] < 20)]
    bad = [q for q in bad if not fit.at_plug(q, group)]
    assert bad == []


def test_bearings_have_the_size_of_the_maker(box):
    # Reference: SKF 32012 X: 60 x 95 x 23, inner ring 23 and outer ring 17.5 wide (bearingsize.info; Timken X32012X has the same bore and width)
    for n in ("bearing_front", "bearing_rear"):
        q, c = box[n], box[f"{n}_cup"]
        assert q[5] - q[2] == pytest.approx(23, abs=0.01) and c[5] - c[2] == pytest.approx(17.5, abs=0.01) and c[3] - c[0] == pytest.approx(95, abs=0.1)
        assert max(q[5], c[5]) - min(q[2], c[2]) == pytest.approx(23, abs=0.01)


def test_shoulders_within_the_limits_of_the_maker():
    # Reference: Timken X32012X, shaft shoulder at the back face at least 68 mm; SKF 32012 X, housing shoulder at least 85 mm, inner ring rib 77.8 mm
    assert S.G["shoulder"] >= 68 and S.G["cartridge"]["land"] >= 85
    assert S.G["front_cover"]["inside"][0] > 77.8 + 2


def test_pressure_centres():
    # Reference: Timken X32012X: effective centre 1.8 mm inside the back face; SKF gives a = 21 from the other side, which is 2 mm
    assert S.B["T"] - S.B["a"] == pytest.approx(1.8, abs=0.3)
    assert S.PRESSURE["front_z"] - S.PRESSURE["rear_z"] == pytest.approx(149.5 - 27.5 - 4)


def test_belt_length():
    # Reference: exact length of an open belt, straight runs plus two arcs, for pitch diameters 50.93 and 76.39 mm (32 and 48 teeth of 5 mm, Lenze Selection)
    r1, r2 = 50.93 / 2, 76.39 / 2
    c = math.hypot(*S.MOTOR_XY)
    a = math.asin((r2 - r1) / c)
    assert 2 * c * math.cos(a) + r1 * (math.pi - 2 * a) + r2 * (math.pi + 2 * a) == pytest.approx(710, abs=0.05)
    assert 2 * 100 + 2 * math.pi * S.ENC_D / 2 == pytest.approx(400)           # 1 : 1, half a turn on each


def test_limits_of_belt_encoder_and_motor():
    # Reference: SIT Mustang Speed tables: 5M15 with 32 teeth carries 3.41 kW at 2850 rpm, at least 160 N per branch; motor drawing A5981: 686 N on the shaft;
    # Omron E6B2-C: 100 kHz, 6000 rpm, 30 N on the shaft; service factor 1.6 for lathes (common tables, unverified)
    rpm = load("components")["spindle_drive"]["spindle_rpm"]
    assert 3.41 > 1.6 * 1.5 and 2 * 160 < 686
    assert 600 * rpm / 60 < 100e3 and rpm < 6000
    assert rpm < 0.7 * S.B["ref_rpm"]
    assert load("components")["spindle_drive"]["teeth"] == [S.PM["teeth"], S.PS["teeth"]]


def test_end_ring_holds_the_peak_torque():
    # Reference: Coulomb friction by hand: 6 x 0.7 x 8.78 mm2 x 600 N/mm2 = 22.1 kN, 0.12 x 22.1 kN x 24.75 mm = 65.7 Nm; peak torque of the motor 14.34 Nm (drawing A5981) x 1.5
    f, m = S.clamp()
    assert (f, m) == (pytest.approx(22126, abs=5), pytest.approx(65.7, abs=0.1))
    assert m > 3 * 14.34 * 1.5


def test_chuck_fits_the_nose(box, scene):
    # Reference: Paulimot 4031: register 72, three M8 on 84; K11-100 tables: body 55, with jaws 74.5, register 3.5 deep; ISO 4032: nut M8 is 13 across flats, 14.38 to 15.01 across corners
    assert box["chuck"][5] == pytest.approx(55) and box["chuck_jaws"][5] == pytest.approx(74.5, abs=0.01)
    assert S.G["flange"]["register"][1] < 3.5
    corner = 15.01 / 2
    assert 84 / 2 - corner >= S.G["shoulder"] / 2 + 0.4                        # the nut turns beside the shaft
    f, front = S.G["flange"]["z"][0], S.G["front_cover"]["z"][1]
    gap = 4.5                                                                   # pull the chuck forward by this, clear of its register, and the nut goes on the stud from the side
    assert S.G["stud"]["z"][0] + gap - front >= 6.8 and f - 6.8 > front
    assert (S.G["flange"]["d"] - 84 - S.G["stud"]["hole"]) / 2 == pytest.approx(1.8, abs=0.01)        # wall left under the reference ring


def test_motor_can_slide_in_its_box():
    # Reference: plane geometry: flange 100 mm in a box of 112 mm inside
    room = 58 - E.BOX_T - S.MO["flange"] / 2
    c = math.hypot(*S.MOTOR_XY)
    assert max(abs(s) for s in S.MOTOR_SLIDE) * abs(S.MOTOR_XY[1]) / c < room


def test_rear_cover_fits_seat_and_lathe():
    # Reference: ISO 4027 set screw M4 (socket and cone need 4 mm at least; l = 8 is a listed length); SKF 32012 X, C = 17.5 of T = 23; the lathe's own chuck, 100 mm
    c, r, b = S.G["cartridge"], S.G["rear_cover"], S.P["bearing"]
    fd, fz = r["fit"]
    v = r["screw"]
    assert r["od"] < 100 and fd == c["seat"] == b["D"] and r["z"][1] == c["z"][0]
    assert fz + 1 <= S.G["bearing_back"]["rear"] + b["T"] - b["C"]                       # stays clear of the outer ring, which only the seat's shoulder holds
    assert c["z"][0] + 2 <= v["z"] - 2 + 1 and v["z"] + 2 < -148.0 - 2                   # the thread is in the part of the cartridge that looks out of the headstock
    tip = fd / 2 - v["groove"]
    assert tip + v["l"] <= c["od"] / 2 and (fd - r["inside"]) / 2 - v["groove"] >= 1.5   # flush outside; wall left under the groove
    assert r["inside"] > S.P["washer"]["od"]


def test_bearings_and_encoder_come_out_through_the_left_wall():
    # Reference: plane geometry: a part leaves along the spindle when its outline lies inside the opening; clearance for the hand assumed 1 mm
    from shapely.affinity import translate
    from shapely.geometry import Point, box
    from design import concept as C
    from design import enclosure as E
    hole, G, B = C.spindle_opening(), S.G, S.P["bearing"]
    for d in (G["rear_cover"]["od"], S.P["washer"]["od"], S.P["nut"]["od"], B["D"], G["end_ring"]["od"]):
        assert hole.contains(Point(0, 0).buffer(d / 2 + 1))
    (x, y), e = G["encoder_at"]["xy"], G["encoder_at"]
    plate = box(x - e["plate_x"], e["plate_y"][0], x + e["plate_x"], e["plate_y"][1])
    for part in (plate, Point(x, y).buffer(34.0)):                                       # plate with the encoder; its belt wheel with rims. Lifted by 12 mm first
        assert hole.contains(translate(part, 0, 12.0).buffer(0.5))
    assert E.Polygon(E.collar()).buffer(-E.T).contains(hole)                             # opens only into the dry room
    assert hole.distance(Point(44, y - 30).buffer(4.5)) >= 5                             # web left at the cable's grommet
