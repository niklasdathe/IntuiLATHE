import math

import pytest
from shapely.affinity import translate
from shapely.geometry import LineString, box

from design import cutfiles as F


def test_wide_fold_keeps_the_mid_line_length():
    # Reference: closed form. In a wide fold (ri/t >= 5) the neutral line is the mid-line: length = angle x (ri + t/2).
    assert F.allowance(90, 50, 5) == pytest.approx(math.pi / 2 * 52.5)


def test_tight_fold_neutral_line_moves_inwards():
    # Reference: DIN 6935 correction factor, k = 0.65 for ri = t (secondary source, unverified).
    assert F.allowance(90, 5, 5) == pytest.approx(math.pi / 2 * (5 + 0.65 * 2.5))


def test_flat_length_matches_the_folded_mid_line():
    # Reference: closed form. The flat is the folded mid-line minus angle x (mid-line radius - neutral radius) per fold.
    total, _, folds = F.flat()
    lost = sum(math.radians(a) * (F.RI + F.T / 2) - F.allowance(a, F.RI, F.T) for _, a in folds)
    assert [a for _, a in folds] == pytest.approx([45, 135])
    assert total == pytest.approx(F.midline().length - lost, abs=0.2)       # arcs drawn as 24 chords


def test_cross_plate_goes_in_from_the_bench_side():
    # No outside reference: geometric regression test. The plate never touches the sheet on its way in.
    skin, u0 = F.section(), F.flat()[1]
    z = F.S.ribs[0]
    for r in F.sheet()[0].interiors:
        a, b, c, d = r.bounds
        if b < z < d and d - b < 10:
            skin = skin.difference(box(a - u0, F.M.Y_FACE - 9, c - u0, F.M.Y_FACE + 9))
    for s in range(0, 260, 2):
        assert translate(F.rib(), -s / 2, -s / 2).intersection(skin).area < 1e-6, s


def test_web_fits_in_its_full_thickness():
    # No outside reference: geometric regression test for the bench corner, where the rear leg closes in on the web.
    (ux, uy), _ = F.web_axis()
    a, b = F.web_span()
    at = lambda s: (F.C[0] + s * ux, F.C[1] + s * uy)
    assert LineString([at(a), at(b)]).buffer(F.TW / 2, cap_style="flat").intersection(F.section()).area == 0
    assert 0 < a < 30


def test_dxf_is_closed_and_complete():
    # Reference: DXF is a list of group-code/value pairs ending in EOF (Autodesk DXF reference, R12).
    p, folds = F.sheet()
    lines = F.dxf(p, folds).split("\n")[:-1]
    pairs = list(zip(lines[::2], lines[1::2]))
    assert len(lines) % 2 == 0 and pairs[-1] == ("0", "EOF")
    assert pairs.count(("0", "POLYLINE")) == pairs.count(("0", "SEQEND")) == 1 + len(p.interiors)
