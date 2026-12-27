"""Room for a forgotten chuck key (design/chuck_key.py)."""
import numpy as np
import pytest

pytest.importorskip("manifold3d")
from design import chuck_key as K  # noqa: E402


def test_way_to_a_plane():
    # Reference: closed form: a ray at the angle a to the normal of a plane at the distance h runs h / cos a
    big = np.array([[[40.0, -1e3, -1e3], [40.0, 1e3, -1e3], [40.0, 0.0, 1e3]]])
    for a in (0.0, 0.4, -1.0):
        assert K.way(big, np.zeros(3), np.array([np.cos(a), np.sin(a), 0.0]))[0] == pytest.approx(40.0 / np.cos(a))
    assert K.way(big, np.zeros(3), np.array([-1.0, 0.0, 0.0]))[0] == np.inf


def test_the_lid_does_not_notice_a_forgotten_key():
    # Reference: closed form with the drawing: the pane lies parallel to the axis 100 mm out along Y, so 50 mm from the rim of the
    # chuck of 100 mm; the key's length is read from the maker's page. The rest is a regression.
    rows = K.room(15)
    r = {a: q for a, q, _ in rows}
    assert r[90] == pytest.approx(50.0, abs=0.1)
    assert r[60] == pytest.approx(100.0 / np.cos(np.radians(30)) - 50.0, abs=6.0)       # the key is 10 mm thick
    assert 90 in K.blocked(rows) and 180 not in K.blocked(rows) and len(K.blocked(rows)) < len(rows) / 2
