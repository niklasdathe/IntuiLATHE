"""Stiffness of the screwed flat joints (design/bolted_joints.py)."""
import json
import math
import os
import shutil

import numpy as np
import pytest

pytest.importorskip("manifold3d")
from design import bolted_joints as B  # noqa: E402
from intuilathe.params import ROOT  # noqa: E402


def test_spring_is_the_slope_of_the_closing():
    # Reference: Weck/Brecher, Werkzeugmaschinen 2, pp. 38-40: closing 0.6 p^0.4 um for ground steel, p in N/cm2; slope by difference
    for p in (100.0, 900.0):
        slope = (0.6 * (p + 0.01) ** 0.4 - 0.6 * (p - 0.01) ** 0.4) / 0.02
        assert B.per_area(p) == pytest.approx(1 / slope, rel=1e-6)


def test_moments_of_a_rectangle_with_a_hole():
    # Reference: closed form, b h^3 / 12 less the square hole in the middle, moved off the origin
    box = [(10, 5), (50, 5), (50, 25), (10, 25)]
    hole = [(28, 13), (28, 17), (32, 17), (32, 13)]
    a, mid, (xx, yy, xy) = B.moments([box, hole])
    assert (a, *mid) == pytest.approx((40 * 20 - 16, 30, 15))
    assert (xx, yy) == pytest.approx((20 * 40 ** 3 / 12 - 4 ** 4 / 12, 40 * 20 ** 3 / 12 - 4 ** 4 / 12)) and xy == pytest.approx(0, abs=1e-6)


def test_a_tip_above_a_square_joint():
    # Reference: by hand: force along the face at height h: h^2 / (k I) on top of the shear; force along the normal at the side e: 1 / (k A) + e^2 / (k I)
    a, i, f, h, e = 40.0 ** 2, 40.0 ** 4 / 12, 8000.0, 100.0, 30.0
    k = B.per_area(f / 16) / 100
    F = B.flexibility(a, (0, 0, 0), (i, i, 0), f, (0, 0, h))
    assert F[0, 0] == pytest.approx(1 / (B.SHEAR * k * a) + h ** 2 / (k * i)) and F[2, 2] == pytest.approx(1 / (k * a))
    assert B.flexibility(a, (0, 0, 0), (i, i, 0), f, (e, 0, 0))[2, 2] == pytest.approx(1 / (k * a) + e ** 2 / (k * i))


def test_chuck_flange_by_hand():
    # Reference: by hand with 15 Nm on M8: 9375 N per screw, ring 96 / 72 mm of 31.7 cm2, 888 N/cm2, 0.24 * 888^-0.6 = 0.00408 um cm2/N, I = 285 cm4
    assert B.preload(8, 15.0) == pytest.approx(9375)
    assert B.chuck_tilt() == pytest.approx(math.pi / 64 * (9.6 ** 4 - 7.2 ** 4) / 0.00408 * 100, rel=0.01)


@pytest.mark.skipif(not (os.environ.get("SOLIDCRAFT_CLI") or shutil.which("solidcraft-cli")), reason="cuts the faces out of the solids with solidcraft-cli")
def test_table_belongs_to_this_model():
    # No outside reference: regression, the file is written by python3 -m design.bolted_joints
    r = json.loads((ROOT / "design" / "bolted_joints.json").read_text())
    for n, F, p, a in B.joints():
        assert r["joints"][n]["um_per_kN_XYZ"] == pytest.approx([1e3 * F[i, i] for i in range(3)], abs=0.02)
        assert np.linalg.eigvalsh(F).min() > 0
