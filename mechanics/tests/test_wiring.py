"""Minutes of hand work in the wiring (design/wiring.py, params/wiring.yaml)."""
import json

import pytest

from design import wiring as W
from intuilathe.params import ROOT, load


def test_times_of_single_steps():
    # Reference: Boothroyd/Dewhurst/Knight, chapter 4, slides at slidetodoc.com/1252020, multiplied by hand:
    # crimped plug with 4 contacts 2.6 + 4 x 17.3 = 71.8 s; cable of 5 wires stripped 30 + 3 x 6 = 48 s; 1 m laid 3.4 + 3.94 = 7.34 s; a tube of 3 inches 7.4 + 2 x 2.4 = 12.2 s
    assert W.step("crimp_plug", 1, 4) == pytest.approx(71.8)
    assert W.step("strip", 1, 5) == pytest.approx(48.0) and W.step("strip", 2, 2) == pytest.approx(60.0)
    assert W.lay(1.0) == pytest.approx(7.34) and W.lay(0, [76.2]) == pytest.approx(12.2)


def test_every_cable_of_the_list_is_counted_once():
    # Reference: the cable list itself, params/cables.yaml: each of its cables stands on one line, at the machine or in the unit
    named = [n for c in (*W.P["after"].values(), *W.P["after_unit_cables"]) for n in (c["cables"] if isinstance(c, dict) else [c])]
    assert sorted(named) == sorted(load("cables")["cables"]) and set(W.P["before"]) == set(W.BEFORE)


def test_no_end_is_made_at_the_machine():
    # Reference: our own rule 3 in docs/wiring.md (no outside reference): only finished plugs, lugs and straps
    finished = {"plug", "plug_screwed", "plug_round", "flat_plug", "lug", "tie"}
    steps = [q for s in W.P["after_unit"].values() for q in s] + [q for c in W.P["after"].values() for q in c["steps"]]
    assert {q[0] for q in steps} <= finished


def test_committed_values_are_current():
    # No outside reference: regression, docs/wiring.md quotes them
    r = W.result()
    assert r == json.loads((ROOT / "design" / "wiring.json").read_text())
    text = (ROOT / "docs" / "wiring.md").read_text()
    m = r["minutes"]
    for v in (m["before, at the machine"], m["after, on the bench"], m["after, at the machine"], m["after, ends at the maker of the cables, on machines"]):
        assert f"{v:.0f} min" in text
