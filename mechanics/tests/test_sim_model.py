"""The model for the simulator (design/sim_model.py): every body of the lathe has its place in it. The meshes themselves need solidcraft-cli and
are checked while they are written."""
import json

import numpy as np
import pytest

from design import concept as C
from design import enclosure as E
from design import sim_model as S


@pytest.fixture(scope="module")
def scenes():
    return {pose: {p[0]: p for p in E.scene(pose)} for pose in ("cut", "chuck", "bore")}


def test_every_body_has_a_group(scenes):
    # No outside reference: completeness against the scene itself, in every position of the overlap check.
    for pose in E.POSES:
        for name in scenes.get(pose) or {p[0] for p in E.scene(pose)}:
            S.rule(name)
    with pytest.raises(KeyError, match="new in the scene"):
        S.rule("a_new_bracket")


def test_every_rule_is_used_and_every_contact_exists(scenes):
    used = {S.rule(n) for n in scenes["cut"]}
    parts = {f"{g}/{p}" for g, p in used if p}
    assert {(g, p) for _, g, p in S.RULES if p} - used <= {("turret_tools", f"station_{k + 1}") for k, t in enumerate(S.T.STATIONS) if t is None}
    for a, b, _ in S.CONTACTS:
        assert a in parts and b in parts


def test_bodies_that_stand_still_are_drawn_the_same_in_every_position(scenes):
    """Reference: ISO 841, clause on lathes: the carriage moves in Z, the cross slide in X and Z, the rest not at all (clause number unverified).
    Commands and placement of a standing body may not depend on the slides."""
    def same(a, b):
        A, B = (np.asarray(q[2]) if q[2] is not None else np.eye(4)[:3] for q in (a, b))
        return json.dumps(a[1].cmds) == json.dumps(b[1].cmds) and np.allclose(A, B)
    moves = {pose: {n for n, q in scenes["cut"].items() if n in scenes[pose] and not same(q, scenes[pose][n])} for pose in ("chuck", "bore")}
    for n in scenes["cut"]:
        group, part = S.rule(n)
        if part is None or group == "bellows" or group.startswith("turret_"):
            continue
        dx, dz = S.MOVES[group]
        assert (n in moves["chuck"]) == bool(dz), n           # these two differ only in Z
        assert (n in moves["bore"]) == bool(dx), n            # and these only in X and in the tool
    assert C.M.plane("bore") == C.M.plane("cut")


def test_outlines_reach_as_far_as_geometry_says():
    # Reference: closed form. A square 20 wide, 30 off the axis: nearest edge 20 away, moved by 5 it is 25 away; a circle about the index axis turns inside its radius.
    square = S.M3.CrossSection.square((20, 20), True).translate((30, 0))
    assert S.reach(square, 0) == pytest.approx(20) and S.reach(square, 5) == pytest.approx(25)
    assert S.reach(square.translate((0, 25)), 0) == pytest.approx(np.hypot(20, 15))
    assert S.area(np.array([(0, 0), (3, 0), (3, 2), (0, 2)], float)) == pytest.approx(6)
    assert S.area(np.array([(0, 2), (3, 2), (3, 0), (0, 0)], float)) == pytest.approx(-6)          # a hole
    rod = S.M3.Manifold.cylinder(10, 7, 7, 360).translate((90, 0, 0))
    assert S.turning_radius(rod, 90) == pytest.approx(7)


def test_outlines_hold_the_part_and_leave_out_what_never_comes_near():
    # Reference: closed form. Disc of radius 70 about the index axis at 90, 10 thick, and a block 60 from the spindle axis at the inner end of the travel.
    disc = S.M3.Manifold.cylinder(10, 70, 70, 720).translate((90, 0, 5))
    far = S.M3.Manifold.cube((10, 10, 10)).translate((95.0 + S.R_WORK, 0, 0))
    (only,) = S.clearance({("turret_disc", "disc"): [(disc, None)], ("cross_slide_x", "far"): [(far, None)]}, 90.0)
    assert only["part"] == "turret_disc/disc" and only["turns"]
    assert [s["z"] for s in only["slabs"]] == [[5.0, 15.0]]
    (outline,) = only["slabs"][0]["outlines"]
    assert np.linalg.norm(np.array(outline) - (90, 0), axis=1).max() == pytest.approx(70, abs=S.FIT)


def test_three_jaws_make_the_chuck_jaws(scenes):
    # No outside reference: the jaws written one by one are the body the design has.
    one_by_one = S.Part("chuck_jaws")
    for i in range(3):
        S.SP.jaw(one_by_one, i)
    assert json.dumps(one_by_one.cmds) == json.dumps(scenes["cut"]["chuck_jaws"][1].cmds)


def test_stop_button_keeps_its_colours():
    # Reference: IEC 60204-1, emergency stop: red actuator on a yellow background (clause number unverified). One part has one colour, so they must be two
    assert S.rule("stop_button") != S.rule("stop_button_cup")
    c = {p[0]: p[1].color.lstrip("#") for p in E.scene("cut") if p[0].startswith("stop_button")}
    r, g, b = (int(c["stop_button"][k:k + 2], 16) for k in (0, 2, 4))
    y = [int(c["stop_button_cup"][k:k + 2], 16) for k in (0, 2, 4)]
    assert r > 2 * max(g, b) and min(y[:2]) > 2 * y[2]
