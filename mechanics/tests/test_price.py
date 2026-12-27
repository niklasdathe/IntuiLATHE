"""The two prices of the lathe: arithmetic by hand, nothing lost or counted twice."""
import json
import math

import pytest

from design import price as K
from intuilathe.params import ROOT, load


def test_fit_goes_through_two_points():
    # Reference: closed form: a power law through (12.5, 43.47) and (107.62, 235.74), prices read at the online maker, has the exponent ln(235.74/43.47)/ln(107.62/12.5) = 0.785;
    # the lid is the third point, so the fit must stay near it and near each price read for one
    b = K.sheet_fit()[1]
    assert b == pytest.approx(math.log(235.74 / 43.47) / math.log(107.62 / 12.5), abs=0.05)
    a, q = K.sheet_fit()[0], load("sheet_prices")
    for n in ("bed", "cross_plate_z530", "lid"):
        assert a * q[n][100] ** b == pytest.approx(q[n][1], rel=0.35)


def test_flat_prices_for_one():
    # Reference: prices read at the online maker, bent against flat, by hand: (235.74 + 43.47 + 113.42) / (137.80 + 36.80 + 41.91) = 1.813
    assert K.bend_factor() == pytest.approx(1.813, abs=0.001)
    one = {n: (e, t) for n, e, t in K.sheets_one()}
    assert one["back_sheet"] == (26.6, "read") and one["fence"] == (pytest.approx(1.813 * 19.93, abs=0.1), "calculated") and one["bed"] == (235.74, "read")
    assert set(load("sheet_prices_one")) <= {r["name"] for r in K.flat()}


def test_every_bought_line_is_in_both_prices_once():
    # Reference: bookkeeping: each line of the other cost lists stands once in each price
    keys = [(s, n) for s, n, _ in K.bought()]
    assert len(keys) == len(set(keys))
    from design import control as B, enclosure as E
    assert {n for s, n in keys if s == "covers"} == {b[0] for b in E.cost().bought} and {n for s, n in keys if s == "control"} == set(B.cost())
    one, many = ([r[1] for r in f()] for f in (K.one_off, K.at_scale))
    assert all(one.count(n) == many.count(n) == [k[1] for k in keys].count(n) for _, n in keys)


def test_steel_is_bought_for_every_kilogram():
    # Reference: conservation of mass: the sheet bought weighs at least what the flat patterns weigh; cheapest steel in the list 0.95 EUR/kg
    kg = sum(r["kg"] * r["pieces"] for r in K.flat())
    assert K.steel_many()[0] > 0.95 * kg


def test_factory_by_hand():
    # Reference: machine hours worked by hand: 10,000 lathes a year, 2 x 8 h x 230 days = 3680 h open, three quarters of it good
    f = K.factory()
    mill = f["machines"]["mill"]
    assert mill["machines"] == math.ceil(mill["minutes"] * 10000 / 60 / 0.75 / 3680)
    # Reference: straight-line wear, 3 of 8 years, and 5 % interest on the value still in the machine (mean of start and end: 1 - 3/16)
    share = 3 / 8 + 3 * 0.05 * (1 - 3 / 16)
    assert mill["wear"] == pytest.approx(mill["machines"] * 160000 * share / 30000)


def test_more_lathes_cost_less_each():
    # Reference: fixed costs spread over more pieces can only fall for each piece; one at a time is dearest, 100 pieces (design/machine_cost.py) lie between
    from design.machine_cost import lines
    few, plan, many = (K.total(K.at_scale(units=n)) for n in (10000, 30000, 100000))
    assert many < plan < few < sum(e for _, e, _ in lines()) < K.total(K.one_off())


def test_committed_prices_are_up_to_date():
    # No outside reference: regression. Fails when a changed design moves a price by more than 2 %: run `python3 -m design.price` and commit what it writes
    old = json.loads((ROOT / "design" / "price.json").read_text())
    assert K.total(K.one_off()) == pytest.approx(old["one_off"]["net"], rel=0.02), "run python3 -m design.price"
    assert K.total(K.at_scale()) == pytest.approx(old["at_scale"]["net"], rel=0.02), "run python3 -m design.price"


def test_vat():
    # Reference: UStG sec. 12 (1): 19 %
    r = json.loads((ROOT / "design" / "price.json").read_text())["one_off"]
    assert r["with_vat"] == pytest.approx(1.19 * r["net"], abs=1)
