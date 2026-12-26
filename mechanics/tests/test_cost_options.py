"""Cheaper versions of the machine: price arithmetic and what the smaller drives can do."""
import math

import pytest

from design import cost_options as K


def test_shop_price_by_hand():
    # Reference: price with VAT = net x 1.19 (UStG sec. 12 (1)); margin as share of the net price, worked by hand:
    # (1016 + 4 x 40) / 0.7 x 1.19 = 1999
    assert K.shop_price(1016) == pytest.approx(1999, abs=1)
    assert K.shop_price(K.parts_for(1500)) == pytest.approx(1500)


def test_screw_push():
    # Reference: F = 2 pi eta T / lead (ball screw makers' formula), lead 5 mm, eta 0.9: servo 1.27 Nm -> 1436 N, stepper 3.0 x 0.4 = 1.2 Nm -> 1357 N
    assert K.axis_force() == pytest.approx(1436, abs=1)
    assert K.axis_force(1.2) == pytest.approx(1357, abs=1)


def test_small_motor_never_exceeds_its_power():
    # Reference: P = torque x angular speed; 750 W class motor, 2.39 Nm x 3000 rpm = 751 W, less belt 5 % and oil seal 10 %
    for rpm in (500, 1500, 3000):
        assert K.torque_750(rpm) * rpm * 2 * math.pi / 60 <= 0.95 * 0.9 * 751


def test_all_materials_can_be_cut():
    # Reference: Kienzle forces, and measured hard turning force 121 N (upper bound, params/jobs.yaml): 121 x 20 mm = 2.42 Nm of 4.09
    c = K.can_cut()
    assert c["hardened 100Cr6 D40: torque used, share"] == pytest.approx(2.42 / 4.09, abs=0.01)
    # Reference: drilling formula of Machinery's Handbook (IntuiCAM issue 488), D10 HSS in C45 at 0.12 mm: 2.4 kN, and 30 % more when worn
    need = 1.3 * c["push needed for that drill, N"]
    assert c["push of an axis for a short time, N"] > need > c["push of a 3 Nm stepper, N"]
    assert min(v for k, v in c.items() if "depth" in k) > 0.2


def test_tools_in_a_row():
    # No outside reference: geometry worked by hand. D20: 92 - 15 - 10 - 5 = 62 mm left, 25 mm per neighbour -> 1 + 2; D100: 22 left, 65 each -> 1
    assert [K.tools_side_by_side(d) for d in (20, 40, 100)] == [3, 2, 1]


def test_first_round_adds_up():
    # No outside reference: regression, the changes named in params/cost_rounds.yaml explain the whole difference
    from design.machine_cost import lines
    r = K.load("cost_rounds")
    old, now = r["first_design"]["lines"], {n: e for n, e, _ in lines()}
    assert sum(old.values()) == pytest.approx(r["first_design"]["total"], abs=5)
    same = set(old) - set(r["round_1"])
    assert all(now[n] == pytest.approx(old[n], abs=1) for n in same)
    assert set(now) == same | {q[0] for q in r["round_1"].values() if q[0]}


def test_turret_price_is_the_calculated_one():
    # No outside reference: regression, the machine uses the price that turret/cost.py adds up
    from turret.cost import cost
    assert K.load("components")["bought_eur"]["turret_8"]["eur"] == pytest.approx(cost("cheaper").total(100), abs=1)


def test_read_sheet_prices_are_in_the_machine():
    # Reference: prices read at kalkulator.laserteile-online.eu on 2026-12-26 (params/sheet_prices.yaml), added up by hand: 19 sheets, EUR 292.80
    from design import machine_cost as M
    from design import sheet_prices as S
    r = S.table()
    assert len(r) == 19 and sum(q[1] for q in r) == pytest.approx(292.80, abs=0.01)
    now = {n: e for n, e, _ in M.lines()}
    made = M.C.cost().total(100) + M.cover_cost() + sum(e for _, e in M.C.delta_cost_eur())
    held = sum(now[n] for n in ("body: sheet, plates, headstock", "lid, tub, modules, controls", "saddle, covers, bridge, other slide parts"))
    assert held - made == pytest.approx(292.80 - sum(q[3] for q in r), abs=0.01)
