"""Shared component stiffness against published formulas."""
import math

import pytest

from intuilathe.params import k, load


def test_bearing_value_follows_palmgren():
    # Reference: Palmgren line contact, d = 3.84e-5 Q^0.9 / l^0.8 (mm, N; both raceways),
    # as in Harris, Rolling Bearing Analysis; radial stiffness of a preloaded row Z/2 cos^2(a) dQ/dd.
    Z, l, a, Fa = 24, 14.0, math.radians(15.6), 500.0
    Q = Fa / (Z * math.sin(a))
    kq = l**0.8 / (0.9 * 3.84e-5 * Q ** -0.1)
    rollers = Z / 2 * math.cos(a) ** 2 * kq * 1e-3
    assert rollers == pytest.approx(4100, rel=0.05)
    assert 1 / (1 / rollers + 1 / 1000) == pytest.approx(load("components")["stiffness"]["spindle_bearing_radial"]["k"], rel=0.02)


def test_all_stiffnesses_are_numbers():
    # Regression (issue 3): YAML 1.1 reads 1.0e5 as text; no outside reference.
    for name in load("components")["stiffness"]:
        assert k(name) > 0


def test_coupling_tilt_matches_its_axial_stiffness():
    # Reference: ring of springs, tilt = k_axial r^2/2, spin = k_tangential r^2 (closed form)
    s = load("components")["stiffness"]
    kr = s["turret_lock_radial"]["k"] * 1e6
    assert 2 * kr * 0.04**2 / 2 == pytest.approx(s["turret_lock_tilt"]["k"])
    assert kr * 0.04**2 == pytest.approx(s["turret_lock_spin"]["k"])


def test_every_concept_uses_the_shared_spindle_and_x_screw():
    # Reference: closed form. A radial load passes through the X screw in series, so the screw owns
    # at least 1/k of the radial flexibility (more with levers), and the shared spindle, chuck and
    # screw own the same amount in every concept.
    from intuilathe.loop import flexibility
    from intuilathe.scorecard import load_concept
    want = 1e3 / k("screw_axial_x")
    for cid in ("monoplate", "foldbox", "twintube", "spindletable"):
        m, tool, work, pt = load_concept(cid).build_model()
        _, own = flexibility(m, tool, work, pt)
        screw = sum(v for g, v in own[0].items() if "screw" in g.lower())
        assert screw >= 0.99 * want, cid
        assert own[0]["chuck"] == pytest.approx(0.0317, abs=2e-4), cid
