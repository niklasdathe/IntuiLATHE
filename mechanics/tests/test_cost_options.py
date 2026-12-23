"""Cheaper versions of the machine: price arithmetic and what the smaller drives can do."""
import math

import pytest

from design import cost_options as K


def test_turret_estimate_adds_up():
    # No outside reference: regression, the total in the price list is the sum of its parts
    b = K.O["turret_build"]
    assert sum(b.values()) == K.P["turret_parts"]["eur"]
    assert b["overhead_1_18"] == pytest.approx(0.18 * (sum(b.values()) - b["overhead_1_18"]), abs=1.0)


def test_shop_price_by_hand():
    # Reference: price with VAT = net x 1.19 (UStG sec. 12 (1)); margin as share of the net price, worked by hand:
    # (1016 + 4 x 40) / 0.7 x 1.19 = 1999
    assert K.shop_price(1016) == pytest.approx(1999, abs=1)
    assert K.shop_price(K.parts_for(1500)) == pytest.approx(1500)


def test_screw_push():
    # Reference: F = 2 pi eta T / lead (ball screw makers' formula), 3.0 x 0.4 = 1.2 Nm, lead 5 mm, eta 0.9 -> 1357 N
    assert K.axis_force() == pytest.approx(1357, abs=1)


def test_small_motor_never_exceeds_its_power():
    # Reference: P = torque x angular speed; 750 W class motor, 2.39 Nm x 3000 rpm = 751 W, less belt 5 % and oil seal 10 %
    for rpm in (500, 1500, 3000):
        assert K.torque_750(rpm) * rpm * 2 * math.pi / 60 <= 0.95 * 0.9 * 751


def test_all_materials_can_be_cut():
    # Reference: Kienzle forces, and measured hard turning force 121 N (upper bound, params/jobs.yaml): 121 x 20 mm = 2.42 Nm of 4.09
    c = K.can_cut()
    assert c["hardened 100Cr6 D40: torque used, share"] == pytest.approx(2.42 / 4.09, abs=0.01)
    assert c["push of an axis, N"] > c["push needed for that drill, N"]
    assert min(v for k, v in c.items() if "depth" in k) > 0.2


def test_tools_in_a_row():
    # No outside reference: geometry worked by hand. D20: 92 - 15 - 10 - 5 = 62 mm left, 25 mm per neighbour -> 1 + 2; D100: 22 left, 65 each -> 1
    assert [K.tools_side_by_side(d) for d in (20, 40, 100)] == [3, 2, 1]
