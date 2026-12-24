"""Tipping and drop of the packed machine, joint of the screen arm."""
import math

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
