"""Order of assembly (design/assembly.py, docs/assembly.md)."""
import json
import re

import pytest

pytest.importorskip("manifold3d")
from design import assembly as A  # noqa: E402
from design import enclosure as E  # noqa: E402
from intuilathe.params import ROOT  # noqa: E402

BODIES = [p[0] for p in E.scene("cut")]


def test_every_body_comes_in_one_stage():
    # Reference: none, bookkeeping: `stage` raises for a body that no stage names
    assert {A.stage(b) for b in BODIES} == set(range(9))
    twice = {b for b in BODIES if sum(bool(re.fullmatch(names, b.split(".")[0])) for _, names in A.STAGES) > 1 and not b.startswith(("cable_", "turret_cable_"))}
    assert twice == set()


def test_what_carries_comes_first():
    # Reference: none, plain order: nothing can be screwed onto a part that is not there yet; the sleeve of the tailstock is cast on a bar in the spindle (tailstock/README.md)
    for below, above in (("bed_sheet", "zrail0"), ("z_shoulder", "zrail0"), ("saddle", "xrail0"), ("turret_foot", "turret_body"), ("spindle_shaft", "ts_sleeve"), ("saddle", "headstock"), ("wall_right", "lid_lock"),
                         ("chain_tray_left", "cable_x_motor.0"), ("cable_screen_supply.0", "display_case")):
        assert A.stage(below) <= A.stage(above), (below, above)
    assert A.stage("saddle") < A.stage("headstock")           # the gauge stands on the saddle while the spindle is set


def test_guide_has_all_stages():
    text = (ROOT / "docs" / "assembly.md").read_text()
    assert [f"{k} {t}" for k, (t, _) in enumerate(A.STAGES, 1)] == re.findall(r"^## (\d .*)$", text, re.M)


def test_transport_bar_goes_in_where_the_readme_says():
    # Reference: lengths by hand: the bar has to fit between jaws and disc before it goes into the disc, and it does not at the parked place (issue 239)
    t = json.loads((ROOT / "design" / "transport.json").read_text())
    gap, bar, parked = t["between_jaws_and_disc_mm"], t["bar_mm"][1], t["tool_plane_from_jaws_mm"]
    at = float(re.search(r"tool plane stands (\d+) mm in front of the jaws", (ROOT / "design" / "README.md").read_text())[1])
    assert gap < bar < gap + at - parked
