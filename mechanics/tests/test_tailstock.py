"""The movable tailstock: springs, thrust, clamp, seat of the quill, bearings, room on its rail."""
import json
import math

import numpy as np
import pytest
from shapely.geometry import Polygon

from intuilathe.params import ROOT, load
from tailstock import calc as K
from tailstock import cost as KC
from tailstock import model as T

P = T.P


def test_disc_springs_follow_almen_and_laszlo():
    # Reference: SPIROL table of disc springs to DIN EN 16983 (force at 0.25, 0.5 and 0.75 h0), against the formula of DIN EN 16984
    for which in ("thrust", "seat"):
        De, Di, t, l0 = P[which]["disc"]
        for s, f in P[which]["disc_table"]:
            assert K.disc_force(s, De, Di, t, l0) == pytest.approx(f, rel=0.03)


def test_least_thrust_on_a_cone():
    # Reference: statics: work that rests on one side of a 60 deg centre slides up the cone at F = R tan 30 deg without friction
    assert K.thrust_needed(1000.0) == pytest.approx(577.35, abs=0.01)
    r = K.thrust()
    assert r["at_the_work_N"][0] >= 2 * K.thrust_needed(K.radial(K.CASES["steel_rough"]))
    assert r["self_locking"]


def test_screw_torque():
    # Reference: ISO 2904, Tr 12 x 3 has the pitch diameter 10.5; lifting torque F d2 / 2 tan(lead + friction angle)
    F, d2 = P["thrust"]["force"], 10.5
    a, r = math.atan(3 / math.pi / d2), math.atan(P["friction"]["thread"] / math.cos(math.radians(15)))
    thread = F * d2 / 2 * math.tan(a + r)
    collar = F * P["friction"]["collar"] * (P["knob"]["flange_d"] + P["knob"]["cup"][1]) / 4
    assert K.thrust()["knob_Nm"] == pytest.approx((thread + collar) * 1e-3, abs=0.06)


def test_springs_take_up_the_growth_of_a_warm_shaft():
    # Reference: linear expansion of steel, 11.5e-6 per K: 200 mm grow 0.069 mm in 30 K
    r = K.thrust()
    assert r["shaft_200_grows_mm_at_30K"] == pytest.approx(0.069, abs=1e-3)
    assert r["thrust_rises_N"] < 0.1 * P["thrust"]["force"]


def test_seat_forces_balance():
    # Reference: statics: without a load the four contacts carry the two plugs, each half through a line that leans by beta
    f = K.seat((0.0, 0.0))
    zr = P["quill"]["l"] - P["quill"]["work_out"]
    rear = P["seat"]["force"] * sum(P["seat"]["z"]) / zr
    assert f == pytest.approx(rear / 2 / math.cos(K.beta()))
    assert math.sin(K.beta()) == pytest.approx(P["sleeve"]["slot"] / P["quill"]["d"])


def test_quill_stays_on_its_seat_in_cuts_the_motor_can_do():
    # Reference: load cases of params/jobs.yaml; steel_peak is out of reach of the motor and does lift the quill
    assert all(K.seat_margin(K.CASES[n]) > 0 for n in ("steel_day", "steel_rough"))


def test_clamp_holds():
    # Reference: statics; the thrust stands `H` above the rail
    r = K.clamp()
    assert min(r["slip_factor"], r["lift_factor"], r["yaw_factor"]) >= 1.5
    assert K.H == pytest.approx(151 - P["rail"]["gap"] - P["rail"]["h"])


def test_bearing_life_formula():
    # Reference: ISO 281, ball bearings: L10 = (C / P)^3 in 10^6 turns, X = 0.39 and Y = 0.76 for 30 deg; loads of 7001AW from NSK
    r = K.bearings(K.CASES["steel_day"])
    eq = 0.39 * r["radial_front_N"] + 0.76 * r["axial_N"]
    assert r["life_h"] == pytest.approx((6350 / eq) ** 3 * 1e6 / 60 / 3500, rel=0.01)
    assert (P["bearing"]["C"], P["bearing"]["C0"]) == (6350.0, 2980.0) and P["centre"]["collar_d"] >= P["bearing"]["da_min"]


def test_beam_on_two_supports():
    # Reference: beam tables: end load on an overhang a beside a span b sinks F a^2 (a + b) / (3 E I)
    i = K.I(20.0)
    assert K.beam(0, 30.0, 50.0, [(0, 81, i)]) == pytest.approx(30 ** 2 * 80 / (3 * K.E * i), rel=1e-3)


def test_rail_and_jaws():
    # Reference: geometry: both jaws lie on the flanks of the dovetail and reach under them, but never into the rail
    r = Polygon(T.rail_section())
    g = T.outline(P["body"]["head_r"])
    assert r.is_valid and r.intersection(g).area < 0.1
    flank = [(P["rail"]["x"][1] - 3, T.RAIL_TOP - P["rail"]["land"] - 3)]
    from shapely.geometry import Point
    assert g.distance(Point(flank[0])) < 0.05


def test_the_lip_over_the_x_rails_passes_the_column():
    # Reference: geometry of design/concept.py: the lip reaches 124 mm from the turret axis; a tip at 3 mm radius is a thin shaft
    from design import concept as C
    from shapely.geometry import box
    M = C.M
    p = 3.0 + M.PARTS["turret"]["tip_r"] + M.FT_X[0]
    lip = box(p - C.ROOF, C.ROOF_Y, p, C.ROOF_Y + C.ROOF_T)
    assert T.outline(P["body"]["rear_r"]).distance(lip) > 2.0


def test_same_numbers_everywhere():
    # No outside reference: tailstock, machine model and turret check have to agree
    from design import concept as C
    c, M = load("components")["tailstock"], C.M
    assert (P["centre"]["out"], P["quill"]["d"]) == (c["centre_out"], c["quill_d"])
    assert M.Y_FACE == T.Y_FACE and P["travel"]["front"] == [M.TS_NEAR, M.TS_Z[0]]
    assert P["travel"]["front"][0] < M.TS_WORK[0] < P["travel"]["front"][1]
    a, b = P["rail"]["z"]
    assert a < M.TS_NEAR and M.TS_Z[0] + T.LENGTH < b
    assert P["travel"]["front"][1] + P["knob"]["end_z"] + 25 <= M.BED_Z[1]          # room for fingers behind the knob
    k = P["plates"]["bay"]
    assert k < 48.1 + 295.5                                                      # in front of the floor of the bays


def test_extra_plates_stiffen_the_bed():
    # Reference: none (shell model); regression on the committed result, and the finer mesh has to agree within 5 %
    r = json.loads((ROOT / "tailstock" / "bed.json").read_text())
    x = lambda q, f: 1 / r[q]["flex"][f][0][0]
    for f in ("190", "327", "400"):
        assert x("with", f) > 2 * x("without", f)
        assert np.diag(r["with"]["flex"][f]) == pytest.approx(np.diag(r["with, mesh 10"]["flex"][f]), rel=0.05)


def test_price_line_is_the_sum_of_the_parts():
    # No outside reference: the machine cost must carry what tailstock/cost.py adds up
    total = KC.cost().total(100)
    assert load("components")["bought_eur"]["tailstock_quill_centre"]["eur"] + 30 == pytest.approx(total, abs=1)
