"""Screws of covers and guards: pass where they should pass, thread where they should hold, and in the cutting files at the same places."""
import math

import numpy as np
import pytest

pytest.importorskip("manifold3d")
from shapely.geometry import LineString, Point, Polygon  # noqa: E402

from design import concept as C  # noqa: E402
from design import enclosure as E  # noqa: E402
from design import fastening as N  # noqa: E402
from design import flat as F  # noqa: E402

M = C.M
XA = 20.0 + M.PARTS["turret"]["tip_r"]                       # turret axis in the position "cut"


@pytest.fixture(scope="module")
def solids():
    want = {n for s in N.screws() for n in (*s.through, s.into)} | {"xrail0", "xrail1", "x_belt", "x_motor_pulley", "x_screw_pulley", "x_float", "x_bellows_low"}
    return {n: F.solid(P) for n, P, *_ in E.scene("cut") if n in want}


@pytest.fixture(scope="module")
def flats():
    return {p["name"]: p for p in [*F.parts(), *F.cover_parts(), *F.guide_parts()]}


def pin(at, axis, d, length):
    P = M.Part("pin")
    P.cyl([float(v) for v in at], [float(v) for v in axis], d, length)
    return F.solid(P)


def test_every_cover_screw_passes_and_finds_its_thread(solids):
    # Reference: ISO 724 / ISO 965, a screw cuts the ring between core and nominal diameter; rivet nut: hole of the maker, so its body of 6 mm must pass (unverified)
    for s in N.screws(M.Z0, XA):
        a, at = np.array(s.axis), np.array(s.at)
        d = N.D[s.thread]
        through = [n for n in s.through if n in solids]
        assert through
        for n in through:
            assert (pin(at - 0.5 * a, a, d, 3.5 if s.clamp > 6 else s.clamp + 0.4) ^ solids[n]).volume() < 1e-3, (s.holds, n)
        near = sum((pin(at + 0.01 * a, a, N.PASS[s.thread] + 3, 1.0) ^ solids[n]).volume() for n in through)
        assert near > 0.95 * math.pi / 4 * ((N.PASS[s.thread] + 3) ** 2 - N.PASS[s.thread] ** 2), s          # sheet all around, no hole beside it
        if s.into is None:
            continue
        cut = (pin(at + s.clamp * a, a, d, s.bite) ^ solids[s.into]).volume()
        if s.how == "clinch nut":                                # hole for the nut, and sheet all around its rim
            from design.display import WALL_NUT
            assert (pin(at + s.clamp * a, a, WALL_NUT[0] - 0.1, s.bite) ^ solids[s.into]).volume() < 1e-3
            assert (pin(at + s.clamp * a, a, 14.0, s.bite) ^ solids[s.into]).volume() > 0.95 * math.pi / 4 * (14.0 ** 2 - WALL_NUT[0] ** 2) * s.bite, s
        elif s.how == "rivet nut":
            assert cut < 1e-3
            assert (pin(at + s.clamp * a, a, N.RIVET_NUT[s.thread][0] + 4, s.bite) ^ solids[s.into]).volume() > 0.9 * math.pi / 4 * ((N.RIVET_NUT[s.thread][0] + 4) ** 2 - N.RIVET_NUT[s.thread][0] ** 2) * s.bite, s
        else:
            assert cut == pytest.approx(math.pi / 4 * (d ** 2 - N.CORE[s.thread] ** 2) * s.bite, rel=0.08), s


def test_distance_of_cover_screws_from_edges_and_bends(flats):
    # Reference: shop rules: a hole stands 1 d from the edge of its sheet, and its edge clear of the bend itself (common rules of thumb, no standard found)
    seen = 0
    for n in ("x_lip", "x_motor_plate", "x_frame", "x_belt_cover", "z_guard", "chain_arm", "scan_cable_arm", "scan_foot", "apron", "end_cover", "left_cover_face", "chain_tray_left", "chain_tray_right", "chain_end_left", "chain_end_right", "post_bracket", "back_cover", "carrier"):
        p = flats[n]
        rings = list(F.rings(p["shape"]))
        for q in rings[1:]:
            c = F.circle(q)
            if not c or not any(abs(2 * c[1] - v) < 0.15 for v in (*N.PASS.values(), 5.0, 6.0)):
                continue
            seen += 1
            hole = Point(c[0]).buffer(c[1])
            assert Polygon(rings[0]).exterior.distance(Point(c[0])) >= 3.9, (n, c)
            for f in p["folds"]:
                assert hole.distance(LineString(f)) > F.arc(90, F.RADIUS[p["t"]], p["t"]) / 2, (n, c)
    assert seen >= 45


def test_flat_blanks_have_the_holes_of_the_solids(flats):
    # Reference: the list of screws itself, counted by hand below: feet 2, frame 2, belt cover 2, guard 2, rear cover 8, carrier of the electronics 4, right plate 6, left cover 6 (M3, countersunk) and 3 for the bar shutter (pivot, shut, open), 2 in each side wall for the angle of a front foot, plate of the lid latch 4 and foot of its sensor 2, and one M4 for the foot of a gas spring in each side wall,
    # one more rivet nut in the tab of each wall; back sheet 4 + 2 and 4 of 9 mm for spacers of the rear cover; bracket of the screen 4 in the wall, 2 in the angle, 4 in the case of which 2 go through its tab as well; 3 hinges with 4 rivets on each side; 1 screw for each ear of the gas springs; 2 for each handle
    def count(n, d):
        return sum(1 for q in list(F.rings(flats[n]["shape"]))[1:] if (c := F.circle(q)) and abs(2 * c[1] - d) < 0.1)
    for n, d, k in (("x_motor_plate", 4.5, 2), ("chain_arm", 4.5, 2), ("x_frame", 4.5, 2), ("x_belt_cover", 5.5, 2), ("z_guard", 4.5, 2), ("x_lip", 3.4, 2), ("scan_cable_arm", 5.5, 2), ("scan_cable_arm", 4.5, 4),
                    ("apron", 6.0, 4), ("end_cover", 3.4, 6), ("left_cover_face", 3.4, 9), ("wall_left", 3.4, 2), ("lid", 5.5, 2), ("tub_front", 5.5, 2), ("wall_right", 5.0, 6), ("wall_right", 3.4, 8), ("wall_right", 4.5, 1), ("wall_left", 4.5, 1), ("lid", 4.5, 2), ("wall_right", 6.0, 1), ("wall_right", 9.0, 1), ("end_cover", 15.0, 1), ("wall_left", 5.0, 6), ("wall_left", 6.0, 1), ("back_sheet", 4.5, 6), ("back_sheet", 9.0, 4), ("wall_right", 8.75, 4), ("wall_right", 6.6, 2), ("end_cover", 6.6, 6), ("post_bracket", 6.6, 6), ("post_bracket", 4.5, 6), ("glue_angle_face", 8.75, 2), ("lid", 3.35, 12), ("back_sheet", 3.3, 12), ("chain_tray_left", 4.5, 2), ("chain_end_right", 4.5, 2), ("back_cover", 4.5, 8), ("carrier", 4.5, 4)):
        assert count(n, d) == k, n


def test_folded_foot_by_hand(flats):
    # Reference: DIN 6935, r = t: arc 90 deg = pi/2 x 1.325 t, outside legs less 2 t each. A hole 8.5 from the inner face of the 2 mm plate lies 8.5 - 4 + 4.163 - 4 below the edge. Clause unverified.
    holes = [F.circle(q)[0] for q in list(F.rings(flats["x_motor_plate"]["shape"]))[1:] if F.circle(q) and abs(2 * F.circle(q)[1] - 4.5) < 0.1]
    feet = sorted(c[1] - M.Y_SAD for c in holes)
    assert feet == pytest.approx([-(8.5 + 4.163 - 8.0)] * 2, abs=0.02)
    # the whole strip through foot and shelf: outside lengths 14 + 51 + 73 less 2 x (8 - 4.163)
    y = flats["x_motor_plate"]["shape"].bounds
    assert y[3] - y[1] == pytest.approx(14.0 + 51.0 + 73.0 - 2 * (8.0 - 4.163), abs=0.02)


def test_one_screw_holds_the_foot_of_a_gas_spring():
    # Reference: statics: a round joint under preload F starts to open at the moment F d / 8 (pressure F / A against M / W of a full circle). Preload of a socket countersunk M4 of class 8.8 at 3 Nm,
    # M / (0.2 d) = 3.7 kN, 80 % of it for the sunk head (ISO 898-1 notes a reduced load for these heads; share unverified). Turning: the spring pushes through the axis of the screw; 1 mm beside it against friction 0.12 at the radius of the pin
    preload = 0.8 * 3000.0 / (0.2 * 4.0)
    force = E.SPRING["N"] * E.SPRING["rise"]
    arm = E.SPRING["wall"] - E.SPRING["plate"]
    assert preload * E.SPRING["eye"][2] / 8 > 1.5 * force * arm
    assert 0.12 * preload * E.SPRING["eye"][2] / 3 > 5 * force * 1.0
    for s in N.screws():
        if s.holds == "feet of the gas springs":
            assert any(np.allclose(s.at[:2], E.xy(*a)) for a, *_ in E.spring_ends())


def test_every_sheet_says_how_it_is_held(flats):
    # No outside reference: completeness. What is not designed yet stands in OPEN and nowhere else
    for n in flats:
        assert (N.held(n) == "open") == (n in N.OPEN)
    with pytest.raises(KeyError, match="how it is held"):
        N.held("a_new_sheet")


def test_lower_bellows_folds_and_covers_the_rails(solids):
    # Reference: none for the ratio of 8 (assumed, as for the upper one); the lengths follow from the travel
    long, short = E.x_bellows_low_room()
    assert long - short == pytest.approx(C.X_TIP[1] - C.X_TIP[0]) and long / short < C.FOLD
    b, top = solids["x_bellows_low"].bounding_box(), solids["x_bellows_low"]
    for n in ("xrail0", "xrail1", "x_float"):
        q = solids[n].bounding_box()
        assert b[0] < q[0] and b[2] < q[2] and q[5] < b[5] and q[4] < b[4]
        assert (top ^ solids[n]).volume() < 1e-3


def test_belt_cover_shields_the_belt_from_above(solids):
    # Reference: geometry: a drop falls along -(x + y); from every point of belt and pulleys the way straight up meets the cover, the motor or its bracket
    c = solids["x_belt_cover"]
    q = np.array(solids["x_belt"].to_mesh().vert_properties)[:, :3]
    up = np.array([1, 1, 0]) / 2 ** 0.5
    for p in q[:: max(1, len(q) // 40)]:
        assert (pin(p + 0.5 * up, up, 0.4, 90.0) ^ c).volume() > 0.05, p


def test_bellows_pass_the_column_of_the_tailstock():
    # Reference: geometry: contour of the tailstock against bellows and frame, which do not move in X; 1.5 mm is our choice
    from shapely.geometry import box
    from tailstock import model as T
    room = box(E.X_FRAME["x"], M.Y_SAD, 60.0, E.X_FRAME["y"])
    assert min(T.outline(T.P["body"][r]).distance(room) for r in ("head_r", "rear_r")) > 1.5
