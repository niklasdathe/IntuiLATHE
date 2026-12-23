"""Exploded view of the spindle: only the places of the parts change, and the labels say what the design says."""
import math

import numpy as np
import pytest

pytest.importorskip("gmsh")
from design import exploded as X  # noqa: E402


def test_camera_axes_and_projection():
    # Reference: linear algebra: an orthographic camera has three unit axes at right angles, right x up points at the viewer
    r, u, v = (np.array(q) for q in X.camera())
    assert np.array([r, u, v]) @ np.array([r, u, v]).T == pytest.approx(np.eye(3), abs=1e-12)
    assert np.cross(r, u) == pytest.approx(-v)
    # a length along the spindle shows shortened by the cosine rule: |d|^2 less the part along the view
    a, b = np.array(X.pixel(0, 0, 0)), np.array(X.pixel(0, 0, 100))
    assert math.dist(a, b) * X.WIDTH / X.SIZE[0] == pytest.approx(100 * math.sqrt(1 - v[0] ** 2))


def test_parts_exist_and_are_labelled():
    # No outside reference: regression; a part renamed in the lathe model must not drop out of the picture unseen
    names = [p[0] for p in X.parts()]
    assert names == list(X.MOVES)
    assert {b for *_, b, _ in X.items()} == set(names) - {"spindle_tail", "motor_plate", "head_lid0"}      # one piece with the shaft, on the motor, the second lid


def test_bearing_label_is_the_bearing_of_the_model():
    # Reference: SKF 32012 X: bore 60, outside 95, width 23 mm
    P = {p[0]: p[1] for p in X.parts()}["bearing_front"]
    c = [q["params"] for q in P.cmds]
    assert max(q["diameter"] for q in c) == 95 and c[-1]["diameter"] == 60 and c[1]["height"] == 23
    assert "60 x 95 x 23" in {i[0]: i[1] for i in X.items()}["Rear bearing"]
