"""Water on and under solids, against volumes and ways known from geometry."""
import numpy as np
import pytest

from intuilathe import wet


def box_mesh(lo, hi):
    """Closed triangle mesh of a box, normals outwards."""
    v = np.array([[(lo, hi)[(i >> a) & 1][a] for a in range(3)] for i in range(8)], float)
    q = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    return v, np.array([t for a, b, c, d in q for t in ((a, b, c), (a, c, d))])


def world(*boxes, size=(40, 30, 30)):
    v, f, n = [], [], 0
    for lo, hi in boxes:
        a, b = box_mesh(lo, hi)
        v.append(a), f.append(b + n)
        n += 8
    return wet.fill(np.vstack(v), np.vstack(f), (0, 0, 0), size)


def floor_drain(solid):
    d = np.zeros(solid.shape, bool)
    d[:, :, 0] = True
    return d & ~solid


BASIN = [((10, 10, 10), (70, 50, 12)), ((10, 10, 10), (12, 50, 30)), ((68, 10, 10), (70, 50, 30)), ((10, 10, 10), (70, 12, 30)), ((10, 48, 10), (70, 50, 30))]


def pour(solid, floor=None, at=None):
    d = floor_drain(solid)
    w = wet.ways(solid, d, floor)
    s = wet.upper(solid).astype(float) if at is None else np.zeros(solid.shape)
    if at is not None:
        s[at] = 1.0
    p, gone, basins, left = wet.rain(w, s, d)
    return w, s, p, gone, basins, left


def test_solid_fills_the_volume_of_a_box():
    # Reference: volume of a box, 60 x 40 x 20 mm
    S, _ = world(((10, 10, 10), (70, 50, 30)))
    assert S.sum() * wet.STEP ** 3 == pytest.approx(60 * 40 * 20)


def test_basin_holds_its_volume_and_all_other_water_leaves():
    # Reference: volume of a box, 56 x 36 mm inside and 18 mm deep; what flows in has to flow out (mass balance)
    S, z = world(*BASIN)
    w, s, _, gone, basins, left = pour(S, z)
    assert np.isin(w.basin, basins).sum() * wet.STEP ** 3 == pytest.approx(56 * 36 * 18)
    assert gone.sum() == pytest.approx(s.sum(), rel=1e-4) and left == pytest.approx(0, abs=1e-3)


def test_roof_over_a_basin_does_not_change_what_it_holds():
    # Reference: communicating vessels: the rim sets the level, also where a cover hides the rim from above. The height map used before took the cover for a wall.
    S, z = world(*BASIN, ((0, 0, 40), (80, 40, 42)))
    w, *_, basins, _ = pour(S, z)
    assert np.isin(w.basin, basins).sum() * wet.STEP ** 3 == pytest.approx(56 * 36 * 18)


def test_slot_in_the_wall_sets_the_level():
    # Reference: communicating vessels: a slot 6 mm above the floor of the basin leaves 6 mm of water
    wall = [((68, 10, 10), (70, 50, 18)), ((68, 10, 24), (70, 50, 30))]
    S, z = world(*BASIN[:2], *wall, *BASIN[3:])
    w, *_, basins, _ = pour(S, z)
    assert np.isin(w.basin, basins).sum() * wet.STEP ** 3 == pytest.approx(56 * 36 * 6)


def test_drops_leave_a_shelf_over_the_nearest_edge():
    # Reference: geometry: on a level shelf from x = 10 to 70 a drop at x = 21 leaves on the left
    S, z = world(((10, 0, 20), (70, 60, 22)))
    _, _, _, gone, _, _ = pour(S, z, (10, 15, 11))
    assert gone[:5].sum() == pytest.approx(1.0)


def test_drops_run_down_a_slope_that_falls_less_than_a_cube():
    # Reference: geometry: the same shelf falling 1.5 mm to the right sends the drop there
    v, f = box_mesh((10, 0, 18), (70, 60, 22))
    v[:, 2] -= np.where(v[:, 2] > 20, (v[:, 0] - 10) / 40, 0)
    S, z = wet.fill(v, f, (0, 0, 0), (40, 30, 30))
    _, _, _, gone, _, _ = pour(S, z, (10, 15, 11))
    assert gone[35:].sum() == pytest.approx(1.0)
