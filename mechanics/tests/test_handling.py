"""Standing, tipping and lifting of the whole lathe (design/handling.py)."""
import json
import math

import pytest

from design import enclosure as E
from design import handling as A
from design import packing as K

AT = (120.0, 240.0, 180.0)


def test_committed_values_are_current():
    # No outside reference: regression, docs/moving.md quotes design/handling.json
    q = json.loads((A.ROOT / "design" / "handling.json").read_text())
    r = json.loads(json.dumps(A.report(q["kg"], q["centre_lid_shut"], q["centre_lid_open"])))
    for k, v in r.items():
        assert q[k] == v, k


def test_centre_of_two_bodies():
    # Reference: lever rule: 1 kg at 0 and 3 kg at 4 balance at 3
    assert A.centre([("a", 1.0, (0.0, 0.0, 0.0)), ("b", 3.0, (4.0, 8.0, -4.0))]) == (4.0, (3.0, 6.0, -3.0))


def test_feet_carry_the_weight():
    # Reference: statics: forces and moments are in balance
    for push, where in ((0.0, 0.0), (750.0, -230.0)):
        r = A.reactions(187.0, AT, push, where)
        assert sum(r) == pytest.approx(187.0 * 9.81 + push)
        assert sum(q * h for q, h in zip(r, K.FEET_H)) == pytest.approx(187.0 * 9.81 * AT[0] + push * where)


def test_it_tips_when_the_centre_passes_the_foot():
    # Reference: ISO 12100, 6.2.6 asks for stability; the limit itself is geometry: turned about the outer foot by the angle, the centre of mass stands exactly over that foot
    t = A.standing(187.0, AT)["tips_at_deg"]
    up = AT[1] - A.FLOOR
    for k, d in (("front", AT[0] - K.FEET_H[0]), ("back", K.FEET_H[-1] - AT[0]), ("left", AT[2] - K.FEET_Z[0]), ("right", K.FEET_Z[1] - AT[2])):
        a = math.radians(t[k])
        assert d * math.cos(a) - up * math.sin(a) == pytest.approx(0.0, abs=1.0)


def test_a_person_can_not_tip_it():
    # Reference: 10 degrees is the usual slope of tipping tests (IEC 61010-1, 7.4, from memory, unverified); a person of 75 kg = 736 N leaning on the front edge must leave load on the rear feet
    q = json.loads((A.ROOT / "design" / "handling.json").read_text())
    assert all(v > 3 * 10.0 for s in ("standing_lid_shut", "standing_lid_open") for v in q[s]["tips_at_deg"].values())
    assert A.P["stand"]["lean_n"] >= 736
    assert min(A.reactions(q["kg"], q["centre_lid_open"], A.P["stand"]["lean_n"], A.P["stand"]["lean_at"][0])) > 0


def test_front_feet_are_held_by_the_walls():
    # Reference: geometry: every foot has a sheet right above it. Raised by 0.8 mm it runs into that sheet
    from design.flat import solid
    s = {n: solid(p) for n, p, *_ in E.scene("cut") if n.startswith(("foot", "front_foot", "base", "wall_"))}
    feet = [n for n in s if n.startswith("foot")]
    assert len(feet) == 6
    for n in feet:
        lifted = s[n].translate((0.8 / E.R2, 0.8 / E.R2, 0.0))
        assert sum((lifted ^ q).volume() for k, q in s.items() if not k.startswith("foot")) > 100, n


def test_bend_of_the_foot_angle():
    # Reference: beam formula M / W by hand: strip 70 x 3 mm, W = 70 x 9 / 6 = 105 mm3
    a = A.P["front_foot"]
    assert (a["h"][1] - a["h"][0]) * a["t"] ** 2 / 6 == pytest.approx(105.0)
    f = A.reactions(187.0, AT)[0] / 2
    assert A.foot_angle(187.0, AT)["standing"] == pytest.approx(f * (K.FEET_Z[0] - E.Z[0] - 3.0) / 105.0, abs=0.6)
    q = json.loads((A.ROOT / "design" / "handling.json").read_text())
    assert q["foot_angle_MPa"]["person"] < 235 / 1.5                      # yield of S235, EN 10025-2


def test_slide_does_not_make_it_walk():
    # Reference: Coulomb friction; Newton's third law for the slide
    q = json.loads((A.ROOT / "design" / "handling.json").read_text())["wandering"]
    assert q["friction_n"] > 5 * q["slide_n"]


def test_lifting_bar_as_a_beam():
    # Reference: beam on two supports with one load between them: M = F a b / L, middle load M = F L / 4. Factor 4 for steel lifting parts: Machinery Directive 2006/42/EC, annex I, 4.1.2.5 (chains 4, from memory, unverified for a plain bar)
    L = A.P["lifting"]
    a, b = L["holes_h"]
    q = A.lifting(100.0, ((a + b) / 2, 240.0, 1e-9))["empty"]
    assert q["sling_n"] >= 100 * 9.81 / 4
    q = json.loads((A.ROOT / "design" / "handling.json").read_text())
    r = q["lifting"]["with_sand"]
    assert r["factor"] >= 4.0 and r["kg"] == pytest.approx(q["kg"] + L["sand_kg"], abs=2)
    W = (L["wide"] - L["notch_r"]) * L["t"] ** 2 / 6
    assert r["MPa"] * W <= r["kg"] * 9.81 * (b - a) / 4                  # never worse than the whole weight in the middle of one bar


def test_bars_and_front_feet_touch_nothing():
    # Reference: geometry: two solids share no volume
    from design.flat import solid
    near = ("base", "bed", "plinth", "tank", "tub_front", "tub_plinth", "foot", "wall_", "bay_", "rib")
    s = {n: solid(p) for n, p, *_ in E.scene("cut") if n.startswith(near)}
    for n, p, *_ in [*A.bars(), *A.front_feet()]:
        b = solid(p)
        for k, q in s.items():
            assert (b ^ q).volume() < 0.5, (n, k)
