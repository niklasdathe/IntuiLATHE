"""Savings at scale: nothing counted twice, nothing left changed behind."""
import json

import pytest

from design import price as K, savings as S
from intuilathe.params import ROOT


def test_prices_are_the_same_after_trying_options():
    # Reference: bookkeeping: trying an idea must not change the price of today's lathe
    before = K.total(K.at_scale())
    for n in S.O:
        S.cost([n])
    assert K.total(K.at_scale()) == before and "change" not in K.P


def test_no_minute_is_saved_twice():
    # Reference: bookkeeping: all savings together can not be more than their sum, and the order of picking does not matter
    names = [n for n, o in S.O.items() if o["step"] == "same"]
    all_of_them = S.cost() - S.cost(names)
    assert all_of_them < sum(S.cost() - S.cost([n]) for n in names)
    assert S.cost(names) == pytest.approx(S.cost(names[::-1]), rel=1e-12)
    # Reference: conservation of mass and time: no option may take away more than there is
    with S.with_options(names):
        assert min(K.minutes_many().values()) > 0 and all(e >= 0 for _, n, e, _ in K.at_scale() if n != "cables counted with the turret")


def test_cheaper_computer_by_hand():
    # Reference: arithmetic by hand from the params: an own module at 35 less a finished board at 26, plus 1 % for faulty parts
    assert S.cost() - S.cost(["computer"]) == pytest.approx((35 - 26) * 1.01)


def test_ladder_ends_at_all_options():
    # Reference: telescoping sum: the steps add up to the whole way
    r = json.loads((ROOT / "design" / "savings.json").read_text())
    assert r["today"] - sum(o["in_order"] for o in r["options"]) == pytest.approx(r["after"]["where and how many"], abs=len(r["options"]))
    assert r["after"]["where and how many"] == pytest.approx(S.cost(list(S.O)), rel=0.02), "run python3 -m design.savings"
