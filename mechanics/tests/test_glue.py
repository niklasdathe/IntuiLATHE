"""Glue of the bed (design/glue.py, params/glue.yaml)."""
import json

import numpy as np
import pytest
from scipy.sparse import coo_matrix

pytest.importorskip("gmsh")
from design import concept as C, glue as W  # noqa: E402
from intuilathe.params import ROOT  # noqa: E402


def test_modulus_between_the_points_of_the_sheet():
    # Reference: Huntsman, Araldite 2015-2 data sheet: 861 MPa at 23 C, 577 at 50 C (cured 16 h at 40 C); half way by hand 719
    assert (W.modulus(23), W.modulus(50), W.modulus(36.5)) == pytest.approx((861, 577, 719))


def test_design_value_is_safe_in_the_warm_machine():
    # Reference: the same data sheet; the bays reach 35 C (design/heat.py)
    assert W.modulus(45) > C.GLUE_G and C.GLUE_G == pytest.approx(W.modulus(W.params()["design_temperature"]), rel=.05)


def test_shear_of_one_seam():
    # Reference: closed form, stress = G * slip / thickness: 0.003 mm and 0.004 mm crosswise make 0.005; 600 / 0.3 * 0.005 = 10 N/mm2
    k = np.zeros((12, 12))
    for c in range(3):
        k[c, c] = k[c + 6, c + 6] = 5000
        k[c, c + 6] = k[c + 6, c] = -5000
    u = np.zeros(12)
    u[6:8] = .003, .004
    assert W.shear(coo_matrix(k), np.zeros((2, 3)), u, 600 / .3) == pytest.approx(10)
    with pytest.raises(ValueError):                         # nodes apart are no seam
        W.shear(coo_matrix(k), np.array([[0, 0, 0], [5, 0, 0]]), u, 2000)


def test_written_results():
    # Reference: none for the numbers, regression; the order follows from the moduli, and the seams stay below the 10 N/mm2 that the data sheet gives after 7 h
    r = json.loads((ROOT / "design" / "glue.json").read_text())
    k = [r[f"{t} °C"]["k"][0] for t in (23, 50, 65, 75)]
    assert k == sorted(k, reverse=True) and r["50 °C"]["k"][0] == pytest.approx(r["in the design"]["k"][0], abs=.05)
    assert max(max(q["shear_at_1000_N"].values()) for q in r.values()) < W.params()["strength_when_released"] / 3
