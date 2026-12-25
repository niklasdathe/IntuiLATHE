"""Turret cost part by part."""
import math

import pytest

from intuilathe.params import load
from turret import cost as K


def test_one_part_by_hand():
    # Reference: cost arithmetic by hand from the params: dog, 0.174 kg of bar at 1.6 EUR/kg, 30 min setup over 100, 4 min at 45 EUR/h
    kg = math.pi / 4 * 5.6 ** 2 * 0.9 * 7.85e-3
    assert K.by_part("cheaper", 100)["dog"] == pytest.approx(kg * 1.6 + (0.3 + 4) / 60 * 45, rel=1e-6)


@pytest.mark.parametrize("build", K.BUILDS)
def test_parts_and_groups_add_up_to_the_total(build):
    # Reference: bookkeeping: the sum of the parts is the total, nothing counted twice or lost
    total = K.cost(build).total(100)
    assert sum(K.by_part(build).values()) == pytest.approx(total, rel=1e-9)
    assert sum(K.by_group(build).values()) == pytest.approx(total, rel=1e-9)


def test_blanks_weigh_more_than_the_finished_parts():
    # Reference: conservation of mass: material can only be cut away. Finished disc side from the CAD volumes (mass.json)
    import json
    done = json.loads((K.HERE / "mass.json").read_text())["disc side"]
    b = K.blanks("as_drawn")
    assert sum(b[k][0] for k in ("turret_disc", "roller_ring", "shaft", "dog", "wedges")) > done


def test_read_prices_name_their_page_and_leave_out_vat():
    # Reference: UStG sec. 12 (1), 19 % VAT; prices on the pages named in the params: 6.75, 2 x 1.10 EUR
    q = load("turret_cost")
    b = q["bought"]
    assert b["timing_belt"]["eur"] == pytest.approx(6.75 / 1.19, abs=0.01) and b["ball_plungers_2x"]["eur"] == pytest.approx(2 * 1.10 / 1.19, abs=0.01)
    for v in [*b.values(), *q["builds"]["as_drawn"].values(), *q["builds"]["cheaper"].values()]:
        assert v["tag"].startswith(("read", "assumed", "calculated"))


def test_cheaper_build_is_cheaper_at_every_batch_size():
    # Regression test, no outside reference
    assert all(K.cost("cheaper").total(n) < K.cost("as_drawn").total(n) for n in (1, 10, 100, 1000))
