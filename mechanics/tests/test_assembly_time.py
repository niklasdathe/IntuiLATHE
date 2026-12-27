"""Minutes of hand work in the assembly (design/assembly_time.py, params/assembly_steps.yaml)."""
import json
from collections import Counter

import pytest

from design import assembly_time as A
from intuilathe.params import ROOT, load


def test_piston_example():
    # Reference: Boothroyd and Dewhurst, piston, table 2 of ieda.ust.hk/dfaculty/ajay/courses/ielm317/lecs/dfm/dfm.pdf: two screws of 1.8 + 8.0 s, one stop of 1.5 + 1.5 s, one cover of 2.36 + 6.5 s: 31.46 s
    assert A.seconds([["screw", 2], ["place", 1], ["hold", 1]]) == pytest.approx(31.46)


def test_screws_are_those_of_the_model():
    # Reference: bookkeeping: the lists of holes and screws the parts are cut from (design/holes.py, design/fastening.py)
    from design import concept as C, fastening as F, holes as H
    n = lambda s, g: sum(q[1] for q in A.P["stations"][s][g] if q[0] == "screw")
    bed, saddle = Counter(h.why for h in H.bed(C)), Counter(h.why for h in H.saddle(C))
    axes, cover = "rails, screws, axis motors", "lid, tub, covers, seals"
    assert n(axes, "Z rails") == bed["Z rail"] and n(axes, "Z carriages and saddle") == saddle["Z carriage"]
    held = Counter(s.holds for s in F.screws())
    assert n(cover, "rear cover with eight spacers") == held["rear cover"] and n(cover, "left cover and right plate") == held["left cover"] + held["right plate"]
    assert n(cover, "back sheet") == held["back sheet"] + held["corners of the back sheet"] and n(cover, "chains with trays and ends") == held["trays of the cable chains"] + held["ends of the cable chains"]
    assert dict(map(tuple, A.P["stations"][cover]["hinges"]))["rivet"] == held["hinge"]


def test_changes_only_take_away():
    # Reference: bookkeeping: the steps of the ladder add up to the whole way, and no change makes a station slower
    a, b = A.minutes(A.P["stations"]), A.minutes(A.after())
    assert sum(v for _, v in A.ladder()) == pytest.approx(sum(a.values()) - sum(b.values())) and all(b[s] <= a[s] + 1e-9 for s in a)
    assert all(v > 0 for _, v in A.ladder())


def test_price_uses_the_count():
    # No outside reference: regression, params/price.yaml and params/savings.yaml copy these minutes, docs/assembly-time.md quotes them
    r = A.result()
    assert r == json.loads((ROOT / "design" / "assembly_time.json").read_text()), "run python3 -m design.assembly_time"
    assert load("price")["scale"]["assembly_min"] == r["today"]
    option = load("savings")["options"]["assembly"]
    assert option["set"]["scale"]["assembly_min"] == r["after"] and option["tools_eur"] == sum(w["eur"] for w in r["ways"])
    assert f"**{r['sum']['today']:.0f} minutes today, {r['sum']['after']:.0f} with" in (ROOT / "docs" / "assembly-time.md").read_text()
