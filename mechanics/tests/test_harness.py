"""Places of the cables in their bundles (design/harness.py)."""
import itertools

import numpy as np
import pytest

from design import harness as H


def test_places_are_apart():
    # Reference: geometry: neighbours on a hexagonal grid stand one pitch apart
    q = H.hexagon(15, 8.0)
    assert min(np.linalg.norm(a - b) for a, b in itertools.combinations(q, 2)) == pytest.approx(8.0)
    assert np.allclose(q.mean(axis=0), 0)


def test_a_way_with_a_corner():
    # Reference: geometry: 3 + 4 mm with a right angle between
    assert H.way(np.array([(0, 0, 0), (3, 0, 0), (3, 4, 0)], float)) == pytest.approx(7 + H.TURN * np.pi / 2)


def test_untangles_a_bundle():
    # Reference: geometry: cables that start and end in the same order in a row can lie side by side without crossing: seen from above, their order never changes
    n = 5
    ends = [(10.0 * i, 0.0) for i in range(n)]
    runs = [[(x, 0, 0), (20, 0, 100), (20, 0, 200), (20, 0, 300), (x, 0, 400)] for x, _ in ends]
    ps, cost = H.arrange(runs, [6.0] * n, seed=2, moves=20000)
    best = min(sum(np.linalg.norm(np.diff(p, axis=0), axis=1).sum() for p in ps), 1e9)
    assert best < n * 400 + 25                                     # hardly longer than straight lines
    for k in range(1, 4):
        order = [p[k][0] for p in ps]
        assert all(b - a > -0.5 * 7.0 - 1e-6 for a, b in zip(order, order[1:]))
    # each keeps its place from station to station
    assert all(np.linalg.norm(p[1][:2] - p[3][:2]) < 1e-6 for p in ps)
