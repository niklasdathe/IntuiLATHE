"""Tipping and drop of the packed machine on its foam, folded screen, joint of the screen arm."""
import math

import numpy as np
import pytest

pytest.importorskip("gmsh")
from design import display as D  # noqa: E402
from design import packing as P  # noqa: E402


def test_tipping():
    # Reference: statics, a body tips when the resultant leaves its edge: tan(angle) = reach / height = a / g
    t = P.tipping(300.0, 300.0, 200.0)
    assert t["at_g"] == 1.0 and abs(t["at_deg"] - 45.0) < 1e-9
    assert t["strap_N"](1.0, 500.0) == 0.0
    assert abs(t["strap_N"](1.5, 500.0) - 200.0 * 9.81 * 0.5 * 300.0 / 500.0) < 1e-9


def test_drop():
    # Reference: work and energy, F s = m g (h + s): 10 mm fall stopped within 10 mm is twice the weight
    assert P.drop(60.0, 10.0, 10.0) == (2.0, 60.0 * 9.81 * 2.0 / 6)


def test_tip_test_of_ista_3b():
    # Reference: ISTA 3B overview, ista.org/docs/3Boverview.pdf: goods on skids stand a tip of 22 degrees
    r = P.json.loads((P.ROOT / "design" / "packing.json").read_text())
    assert r["tips_at_deg"] > 22.0 and r["stands_the_tip_test"]
    assert r["machine_mm"][0] <= 800.0 and r["machine_mm"][1] <= 600.0


def test_cables_pass_the_joint():
    # Reference: closest packing of three equal circles d: enclosing circle (1 + 2 / sqrt(3)) d = 2.155 d; the usual bundle rule gives 1.2 sqrt(3) d = 2.078 d
    d = max(D.CABLES.values())
    assert (1 + 2 / math.sqrt(3)) * d <= D.JOINT["pin"][1]
    assert abs(D.bundle([d] * 3) / ((1 + 2 / math.sqrt(3)) * d) - 1) < 0.05


def test_joint():
    # Reference: statics by hand, the weight of the screen at its distance from the post is carried by two bushes 28 mm apart; the moment balance must close
    j = D.joints()
    m = sum(D.MASS.values()) * 9.81
    arm = math.hypot(D.ELBOW[0] - D.POST[0], math.dist(D.ELBOW, D.WRIST) + 60.0)
    assert abs(j["bush_MPa"] * D.JOINT["pin"][0] * D.JOINT["bush"][1] * D.JOINT["span"] / (m * arm) - 1) < 0.01
    # Reference: plain bushes of filled plastic take 20 MPa and more at rest (igus iglidur G catalogue: 80 MPa, unverified)
    assert j["bush_MPa"] < 20.0


def test_arm_compliance():
    # Reference: beam theory, cantilever P L^3 / 3 E I; an arm with a corner of 90 degrees adds b^3 / 3 E I and the twist of the first leg, a b^2 / G J
    e, g, a, b = 70e3, 26e3, 300.0, 200.0
    i = math.pi / 64 * (32.0**4 - 26.0**4)
    t = (32.0, 3.0)
    assert D.compliance([(0, 0, 0), (a, 0, 0)], [t], (a, 0, 0)) == pytest.approx(a**3 / (3 * e * i), rel=1e-4)
    assert D.compliance([(0, 0, 0), (a, 0, 0), (a, b, 0)], [t, t], (a, b, 0)) == pytest.approx((a**3 + b**3) / (3 * e * i) + a * b * b / (g * 2 * i), rel=1e-4)


def test_folded_arm_is_the_same_arm():
    # Reference: geometry, a rigid link keeps its length
    elbow = D.fold_elbow()
    assert math.dist(D.POST, elbow) == pytest.approx(math.dist(D.POST, D.ELBOW))
    assert math.dist(elbow, D.FOLD_WRIST) == pytest.approx(math.dist(D.ELBOW, D.WRIST))


def test_fall_on_a_spring():
    # Reference: Roark's Formulas for Stress and Strain, dynamic loading: a body that falls h onto a spring with static deflection d sees 1 + sqrt(1 + 2 h / d) times its weight
    kg, k, h = 100.0, 500.0, 76.0
    d = kg * 9.81 / k
    r = P.fall(kg, lambda x: max(0.0, k * x), h=h)
    assert r["machine_g"] == pytest.approx(1 + math.sqrt(1 + 2 * h / d), rel=0.005)
    assert r["way_mm"] == pytest.approx(d * r["machine_g"], rel=0.005)


def test_springy_stop_peaks_at_twice_the_mean():
    # Reference: work and energy, the force of a spring over its way is half its peak on average
    r = P.fall(100.0, lambda x: max(0.0, P.springy(100.0) * x))
    assert r["way_mm"] == pytest.approx(P.STOP, rel=0.005)
    assert r["machine_g"] == pytest.approx(2 * P.drop(100.0)[0], rel=0.005)


def test_mount_doubles_a_sudden_force(monkeypatch):
    # Reference: response of an undamped oscillator to a force that is suddenly there and stays: twice the static one (Biggs, Introduction to Structural Dynamics)
    monkeypatch.setattr(P, "DAMPING", 0.0)
    r = P.fall(100.0, lambda x: 100.0 * 9.81 * 10.0 if x > 0 else 0.0, mounts=(200.0,), end=0.01)
    assert r["mounts_g"][0] == pytest.approx(20.0, rel=0.02)


def test_foam_follows_the_data_sheet():
    # Reference: Plastazote LD70, poly.gwp.co.uk, BS EN ISO 7214: 163 kPa at 25 %, 251 kPa at 50 %
    assert P.foam(10.0, 1e4, 40.0) == pytest.approx(1630.0)
    assert P.foam(20.0, 1e4, 40.0) == pytest.approx(2510.0)
    assert P.foam(-1.0, 1e4, 40.0) == 0.0


def test_pull_on_the_screws_of_a_drive():
    # Reference: moment balance, weight x distance from the sheet = pull x distance of the screws
    f, n = P.mount(282.0, 154.0, [(188.0, 47.0), (28.0, 47.0)], 76.0, 0.8, size=16.0)
    assert n * 160.0 == pytest.approx(0.8 * 9.81 * 76.0) and f > 0


def test_drives_and_screen_stand_the_drop():
    r = P.json.loads((P.ROOT / "design" / "packing.json").read_text())["drop"]
    for q in P.FAST:
        c = r[f"foam_x{q:g}"]
        # Reference: IEC 60721-3-2 class 2M4 (corrigendum 2:2022, table 5): 100 m/s2 for 11 ms in transport
        assert max(c["drives_g"].values()) * 9.81 <= 100.0
        # Reference: AUO G156HAN02.3 specification, section 7: 50 g for 20 ms, not running
        assert c["screen_g"] <= 50.0
        # Reference: data sheet of the foam, which ends at 50 %
        assert c["foam_pressed_percent"] <= 52 and c["screen_foam_pressed_percent"] <= 50
        assert c["post_Nm"] < r["post_yields_at_Nm"]
    assert max(r["no_foam"]["drives_g"].values()) * 9.81 > 100.0


def test_pads_lie_on_the_pallet():
    # Reference: outline of the half pallet, 800 x 600 mm
    z = np.array([[q - P.PAD[1] / 2, q + P.PAD[1] / 2] for q in P.PAD_Z])
    h = np.array([[q - P.PAD[0] / 2, q + P.PAD[0] / 2] for q in P.FEET_H])
    assert abs(z - P.MID[0]).max() <= P.PALLET[0] / 2 and abs(h - P.MID[1]).max() <= P.PALLET[1] / 2
