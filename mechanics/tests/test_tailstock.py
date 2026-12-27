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
    # Reference: ISO 724, M12 x 1.75 has the pitch diameter 10.863; lifting torque F d2 / 2 tan(lead + friction angle), flanks of 60 deg
    F, d2 = P["thrust"]["force"], 10.863
    a, r = math.atan(1.75 / math.pi / d2), math.atan(P["friction"]["thread"] / math.cos(math.radians(30)))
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
    # Reference: none (shell model); regression on the committed result, and the finer mesh has to agree within 8 %: meshes of 14 to 8 mm scatter by that much since openings, bars and tabs are in
    r = json.loads((ROOT / "tailstock" / "bed.json").read_text())
    x = lambda q, f: 1 / r[q]["flex"][f][0][0]
    for f in ("190", "327", "400"):
        assert x("with", f) > 2 * x("without", f)
        assert np.diag(r["with"]["flex"][f]) == pytest.approx(np.diag(r["with, mesh 8"]["flex"][f]), rel=0.08)


def test_price_line_is_the_sum_of_the_parts():
    # No outside reference: the machine cost must carry what tailstock/cost.py adds up
    total = KC.cost().total(100)
    assert load("components")["bought_eur"]["tailstock_quill_centre"]["eur"] + 30 == pytest.approx(total, abs=1)


def test_bearing_is_drawn_true_to_size():
    # Reference: NSK 7001AW (12 x 28 x 8) and SKF 7001 CD/P4A (10 balls 4.762, shoulders 17.1 and 22.9)
    pytest.importorskip("manifold3d")
    from design.flat import solid
    B = P["bearing"]
    assert (B["d"], B["D"], B["B"], B["balls"], B["ball_d"], B["d1"], B["D1"]) == (12.0, 28.0, 8.0, 10, 4.762, 17.1, 22.9)
    pitch = (B["d"] + B["D"]) / 2
    assert pitch * math.sin(math.pi / B["balls"]) > B["ball_d"]                      # the balls do not touch
    assert B["d1"] < pitch < B["D1"] < B["D2"] < B["D"]
    r = B["groove"] * B["ball_d"]
    assert pitch / 2 - r > B["d"] / 2 + 1 and pitch / 2 + r < B["D"] / 2 - 1            # metal under both grooves
    spacers = solid(next(q for q in T.quill(4.0) if q.name == "ts_spacers"))
    assert spacers.volume() == pytest.approx(math.pi / 4 * 9.98 * (17.1**2 - 12**2 + 27.98**2 - 22.9**2), rel=0.01)


def test_small_parts_fit_their_places():
    # Reference: DIN 472 (28 x 1.2: groove 29.4 x 1.3, ring 1.2 thick, 4.8 wide at the lugs), ISO 8675 (M12: 18 across flats, 20.03 over corners)
    Q, C, R, N = P["quill"], P["centre"], P["bought"]["snap_ring"], P["bought"]["centre_nut"]
    assert R["groove_d"] / 2 - R["a"] > C["collar_d"] / 2                              # lugs pass the turning collar
    assert R["groove_w"] > R["s"] and (Q["d"] - R["groove_d"]) / 2 > 2
    assert 20.03 < Q["mid_bore"][0] and P["bearing"]["front"] + 2 * 8 + P["bearing"]["spacer"] + N["m"] <= Q["mid_bore"][1]
    grip = P["bar"]["t"] + 5.3 + P["rail"]["gap"] + P["rail"]["h"] - 8                  # from under the head to the back of the bar
    s = P["bought"]["rail_screw"]
    assert s["l"] < grip and s["l"] - (grip - P["bar"]["t"]) >= 1.5 * s["d"]            # thread in the bar, not through it


def test_quill_passes_the_hollow_in_the_lugs():
    # Reference: geometry: two parallel cylinders keep the difference of their radii less the distance of their axes; a tool that cuts at radius r
    # brings the index axis to r + 90 from the spindle axis
    S, D, tip = load("turret")["slot"], load("turret")["disc"]["d"], load("turret")["tip_r"]
    room = lambda r: S["quill_d"] / 2 - P["quill"]["d"] / 2 - abs(S["quill_at"] - tip - r)
    assert room(2.5) == pytest.approx(1.0)                                       # concentric there, 1 mm all round
    front = lambda r: r + tip - P["quill"]["d"] / 2 - (S["quill_at"] - S["quill_d"] / 2)          # in the middle plane, for any r above
    assert front(3.0) >= 1.0 and 3.0 + tip - P["quill"]["d"] / 2 - D / 2 >= 1.0      # the lug and the rim of the disc behind it, D6
    r = {q["cut"]: q for q in json.loads((ROOT / "turret" / "reach.json").read_text())["cuts"]}
    assert all(r[f"{w} D6 at the tailstock end"]["gap_mm"] >= 0.2 for w in ("turn", "thread"))      # the tools beside the point of the centre


def test_long_work_can_be_centre_drilled_with_the_tailstock_parked():
    # Reference: requirement R10 (200 mm between chuck and centre) and the tool tip from the CAD: the centre drill stands 2 mm in front of such a shaft
    from design import concept as C
    from turret import model as TM
    offset = -TM.tip(5)[1]
    assert C.M.plane("drill") == pytest.approx(C.JAWS + C.M.WORK_L + offset + 2.0) and C.M.plane("drill") <= C.Z_RANGE[1]
    fit = json.loads((ROOT / "design" / "fit.json").read_text())["drill"]
    assert fit["overlaps_mm3"] == [] and all(g[0] >= 1.9 for g in fit["least_gaps_mm"])


def test_nothing_on_the_slide_reaches_the_column_of_the_tailstock():
    # Reference: geometry: with a drill on the axis the frame of the lower X bellows is what reaches furthest under the work (issue 152 was a lip that reached -66)
    from design import enclosure as E
    assert E.X_FRAME["x"] - P["body"]["column"][1] >= 2.0


def test_scale_counts_millimetres_from_the_nose():
    # Reference: IntuiCAM names the distance from the spindle nose to the front of the head in whole mm, 190 to 440 (issue 153): the line for n stands at z = n
    q = P["scale"]
    (a, b), marks = P["travel"]["front"], T.scale_marks()
    lines = [m for m in marks if m[0] == q["x"]]
    assert [round((u + v) / 2, 6) for _, _, u, v in lines] == [float(n) for n in range(round(a), round(b) + 1)]
    assert [n % 10 == 0 for n in range(190, 441)] == [m[1] - m[0] == q["line"][2] for m in lines]
    digits = [m for m in marks if m[0] > q["x"]]
    assert max(m[1] for m in marks) < sum(P["rail"]["x"]) / 2 - 5.5 - 1                        # beside the counterbores, 11 mm
    assert min(m[0] for m in marks) >= P["rail"]["x"][0] and min(m[2] for m in marks) > P["rail"]["z"][0]
    for n in range(190, 441, 10):                                                            # each number ends in front of its own line, behind the one before
        own = [m for m in digits if n - 10 < m[2] < n]
        assert own and max(m[3] for m in own) < n - 0.5 and min(m[2] for m in own) > n - 10 + 0.5


def test_coolant_tube_passes_above_the_head():
    # Reference: geometry: with a drill on the axis the index axis stands 58 mm beside the spindle axis (turret.yaml, bore_r), so the head is a circle of 34 about (-58, 0)
    from design import coolant
    path, r = coolant.tube_path(0.0, 0.0), load("turret")["disc"]["bore_r"]
    behind = [q for q in path if q[2] > load("turret")["shaft"]["end_z"] + 17]                       # behind the rear cover
    legs = [np.linspace(a, b, 50) for a, b in zip(behind, behind[1:])]
    assert min(math.hypot(x + r, y) for q in legs for x, y, _ in q) - coolant.P["tube"]["od"] / 2 >= P["body"]["head_r"] + 2.0
