"""Cutting the seat of the spindle in the glued body (design/seat_bore.py)."""
import json
import math

import pytest

from design import seat_bore as S
from intuilathe.params import ROOT


def test_tool_bends_like_a_beam(monkeypatch):
    # Reference: closed form of a round cantilever, F L^3 / (3 E I), I = pi d^4 / 64: with tool and holder alike the two parts must give one beam
    monkeypatch.setitem(S.HOLDER, "d", 20.0), monkeypatch.setitem(S.HOLDER, "E", 210e3)
    monkeypatch.setitem(S.TOOL, "d", 20.0), monkeypatch.setitem(S.TOOL, "E", 210e3)
    assert S.bend(30.0, 160.0) == pytest.approx(30.0 * 160.0 ** 3 / (3 * 210e3 * math.pi * 20.0 ** 4 / 64))


def test_layer_all_around_is_the_same_both_ways():
    # Reference: closed form of a thin bonded bush: pi R w / h (E confined + G), the same in every direction, and inverse to the thickness
    g, nu = 861.0, 0.4                        # Huntsman, sheet of Araldite 2015-2, 23 degrees; Poisson's number assumed
    x, y = S.layer(1.5, half=math.pi)
    assert x == pytest.approx(y) and x == pytest.approx(math.pi * S.R * S.M.HS_T / 1.5 * (2 * g * (1 - nu) / (1 - 2 * nu) + g))
    assert S.layer(0.1)[0] == pytest.approx(15 * S.layer(1.5)[0])


def test_result_is_the_committed_one():
    # No outside reference: regression, docs/seat-bore.md quotes it. The notch opens upwards: an arc under half a circle has no undercut
    r = S.result()
    assert r == json.loads((ROOT / "design" / "seat_bore.json").read_text()), "run python3 -m design.seat_bore"
    assert r["arc_deg"] < 180 and r["holder_to_wall_mm"] > 10 and r["bend_um"] < r["allowed_between_seats_um"]
