"""Parts list of the whole lathe (design/parts_list.py, params/parts.yaml)."""
import re

import pytest

pytest.importorskip("manifold3d")
from design import parts_list as L  # noqa: E402
from intuilathe.params import ROOT  # noqa: E402

BODIES = L.bodies()


def test_every_body_is_on_exactly_one_row():
    # Reference: none, bookkeeping: a part of the model that is on no row would be forgotten when parts are ordered, one on two rows would be bought twice
    assert L.unlisted(BODIES) == {}


def test_no_row_without_a_body():
    # Reference: none, bookkeeping the other way round: a row whose part is no longer in the model has to go
    names = {b.split(".")[0] for b in BODIES}
    assert [r["what"] for _, r in L.rows() if r["bodies"] and not any(re.fullmatch(r["bodies"], n) for n in names)] == []


@pytest.mark.parametrize("what, n", [("carriages", 4), ("rails", 2), ("plug boards of the drives", 3), ("fans", 3), ("machine feet", 6), ("plugs of the sand holes", 6), ("clamping wedges", 4)])
def test_pieces_are_those_of_the_model(what, n):
    # Reference: counting: each of these pieces is a body of its own in the model
    for _, r in L.rows():
        if r["what"].split(",")[0] == what:
            assert r["n"] == n == len({b.split(".")[0] for b in BODIES if re.fullmatch(r["bodies"], b.split(".")[0])})


def test_screws_of_the_rails():
    # Reference: HIWIN HG catalogue, one row of screws at a pitch of 60 mm with 7 mm or more to each end: a rail of 500 mm takes (500 - 2 x 7) / 60 = 8 steps, so 9 screws, two rails 18
    from design import concept as C, fastening as F, holes as H
    assert sum(h.why == "Z rail" for h in H.bed(C)) == 18
    assert sum(L.screws().values()) == len(F.screws()) + len(H.bed(C)) + len(H.saddle(C))


def test_types_come_from_the_params_files():
    # Reference: the params files, where each type is written with its source
    assert L.kind_of("@bought_parts:guides.20.rail") == "HIWIN HGR20R" and L.kind_of("@turret_parts:motor.type").startswith("StepperOnline 17HS19")
    text = (ROOT / "docs" / "parts-list.md").read_text()
    assert "HIWIN HGR20R" in text and "@" not in text
