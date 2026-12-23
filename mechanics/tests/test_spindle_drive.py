"""Limits of the spindle motor at the spindle."""
import math

import pytest

from design import spindle_drive as S


def test_power_and_speed_limits():
    # Reference: P = torque x angular speed; data sheet A6M100-1500H2A1-M17: 1500 W, 3000 rpm rated, 6000 max, 38.85 V/krpm, 220 V, 686 N on the shaft;
    # A6-RS drive manual 10.6: 10 % less with an oil seal
    w = 2 * math.pi / 60
    assert float(S.torque(2000)) * 2000 * w == pytest.approx(0.95 * 0.9 * 1500, rel=0.01)
    assert float(S.torque(3500)) * 3500 * w == pytest.approx(0.95 * 0.9 * 1500, rel=0.01)
    assert 3500 * S.RATIO < 6000 and S.back_emf(3500) < 220
    assert S.belt_force()[1] < 686


def test_drilling_torque_by_hand():
    # Reference: Mc = kc d^2 fn / 8000 with Kienzle kc = kc1.1 h^-mc, h = fn/2 sin 59 deg, worked by hand:
    # h = 0.0643 mm, kc = 1500 x 0.0643^-0.22 = 2743 N/mm2, Mc = 2743 x 100 x 0.15 / 8000 = 5.14 Nm
    assert S.drill_torque(1500, 0.22, 10, 0.15) == pytest.approx(5.14, abs=0.02)


def test_depth_uses_the_whole_torque():
    # Reference: Fc = 2 M / d
    from intuilathe.forces import kienzle_fc
    ap = S.depth(1500, 0.22, 60, 180, 0.15)
    assert kienzle_fc(1500, 0.22, ap, 0.15) * 60 / 2000 == pytest.approx(6.13, abs=0.01)


def test_cooling_air():
    # Reference: Q = rho V cp dT: 1 m3/h of air (1.2 kg, 1005 J/(kg K)) warmed by 10 K carries 3.35 W
    assert S.air_flow(3.35, 10.0) == pytest.approx(1.0, rel=0.001)


def test_force_limit():
    # Reference: F = 2 M / d by hand: 2 x 6.13 / 0.040 = 306.5 N, 2 x 6.13 / 0.100 = 122.6 N
    assert S.force_limit(40) == pytest.approx(306.5, abs=1) and S.force_limit(100) == pytest.approx(122.6, abs=0.5)
    from intuilathe.params import load
    q = load("jobs")["load_cases"]
    assert q["steel_day"]["Fc"] <= S.force_limit(40) < q["steel_rough"]["Fc"]


def test_run_up_at_constant_torque():
    # Reference: Newton: t = J omega / M below the corner speed
    j = sum(S.inertia().values())
    assert S.inertia()["motor rotor through the belt"] == pytest.approx(2.51e-4 * 2.25)          # data sheet, belt 30 : 45
    assert S.run_up(2000) == pytest.approx(j * 2000 * math.pi / 30 / float(S.torque(2000)), rel=0.01)
