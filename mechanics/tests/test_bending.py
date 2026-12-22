"""Fold play-through against geometry worked out by hand."""
import math

import pytest

pytest.importorskip("shapely")
from methods.bending import CANDIDATES, best, flanges, play  # noqa: E402


def test_flange_lengths_and_fold_angles():
    # Reference: plane geometry of the 45 deg bed: face to front leg turns 45 deg, face to rear leg 135 deg
    ln, ang = flanges(CANDIDATES["open profile (2 folds)"])
    assert ln == pytest.approx([50.5 * math.sqrt(2), 320, 210.5 * math.sqrt(2)])
    assert [math.degrees(a) for a in ang] == pytest.approx([45, 135])


def test_a_closed_square_tube_can_not_be_folded_but_a_channel_can():
    # Reference: common press-brake practice: a closed box traps the punch, a wide, shallow channel does not
    a = 200.0
    assert play([(0, 60), (0, 0), (a, 0), (a, 60)], (0, 1))[0]
    assert not best([(0, 0), (a, 0), (a, a), (0, a), (0, 1)])[2][0]


def test_only_the_open_bed_profiles_can_be_folded():
    # No outside reference for this profile: regression of the design decision (issue 8)
    ok = {n: best(p)[2][0] for n, p in CANDIDATES.items()}
    assert [n for n in ok if ok[n]] == [n for n in ok if n.startswith("open")]
