"""Pour test against volumes known from geometry."""
import numpy as np
import pytest

from intuilathe.drain import drains_to, height_map, pools


def test_rectangular_basin_holds_its_volume_and_a_notch_drains_it():
    # Reference: volume of a box; a notch sets the water level (communicating vessels)
    H = np.full((30, 40), 10.0)
    H[5:25, 5:35] = 4.0
    assert pools(H).sum() == pytest.approx(20 * 30 * 6)
    H[0:5, 20] = 6.0
    assert pools(H).sum() == pytest.approx(20 * 30 * 2)


def test_a_slope_is_dry_and_a_dam_on_it_is_not():
    # Reference: plane geometry: water behind a dam of height d on a 45 deg slope reaches back d
    H = np.add.outer(np.arange(50.0), np.zeros(20))
    assert pools(H).max() == 0
    H[20] += 8
    H[:, [0, -1]] += 100                     # side walls, or it runs off the ends
    assert pools(H)[:, 10].sum() == pytest.approx(sum(28 - z for z in range(21, 28)))


def test_height_of_a_tilted_triangle():
    # Reference: plane z = x
    H, x0, _ = height_map(np.array([[0, 0, 0], [40, 0, 40], [0, 40, 0.0]]), np.array([[0, 1, 2]]), 2.0)
    i, j = 8, 6
    assert H[i, j] == pytest.approx(x0 + (i + 0.5) * 2)


def test_ridge_splits_the_flow():
    # Reference: closed form. A gabled roof sheds each side into its own gutter.
    x = np.arange(41)
    H = np.repeat((20.0 - abs(x - 15))[:, None], 9, axis=1)
    s = np.zeros(H.shape, int)
    s[0], s[-1] = 1, 2
    L = drains_to(H, s)
    assert (L[:15] == 1).all() and (L[16:] == 2).all()


def test_a_drain_inside_a_basin_empties_it():
    # Reference: communicating vessels: with an open drain in the floor nothing stands above it, whatever the height of the rim
    H = np.full((30, 40), 10.0)
    H[5:25, 5:35] = 4.0
    H[14, 20] = -np.inf
    assert pools(H).max() == 0
