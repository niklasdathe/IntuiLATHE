"""Forced vibration, unbalance and sound sums of design/vibration.py."""
import math

import numpy as np
import pytest

pytest.importorskip("gmsh")
from design import concept as C  # noqa: E402
from design import vibration as V  # noqa: E402
from intuilathe.frame import Model  # noqa: E402


def test_response_of_one_mass_on_a_spring():
    # Reference: closed form of the damped single mass, X/F = 1 / (k - m w^2 + 2 i zeta sqrt(k m) w)
    k, kg, z = 1000.0, 10.0, 0.03                                 # N/mm, kg
    m = Model()
    m.node("a", (0, 0, 0))
    m.spring("a", None, [k] * 3 + [1e9] * 3)
    m.mass("a", kg, size=(100, 100, 100))
    fn, S = m.modes(3)
    e = m.point_vector("a", (0, 0, 0), (1, 0, 0))
    f = np.array([1.0, 40.0, 50.33, 120.0])
    w = 2 * math.pi * f
    exact = 1 / (k - kg * 1e-3 * w**2 + 2j * z * math.sqrt(k * kg * 1e-3) * w)
    assert V.response(fn, S, e, e, f, z) == pytest.approx(exact, rel=1e-3)


def test_unbalance():
    # Reference: ISO 21940-11, grade G = e x omega; centrifugal force m e omega^2
    w = 3000 * math.pi / 30
    u = V.permissible(4.0, 3000, 6.3)
    assert u == pytest.approx(4000 * 6.3 / w)
    assert V.unbalance_force(u, 3000) == pytest.approx(4.0 * 6.3e-3 * w)


def test_levels_and_walls():
    # Reference: energy sum of equal levels, +3.01 dB; mass law, 6.02 dB per doubling; a 1 % hole limits a heavy wall to 20 dB
    assert V.total([60, 60]) == pytest.approx(63.01, abs=0.01)
    assert V.mass_law(20, 1000) - V.mass_law(10, 1000) == pytest.approx(6.02, abs=0.01)
    assert V.composite([(0.99, 80.0), (0.01, 0.0)]) == pytest.approx(20.0, abs=0.01)


def test_rail_shoulders():
    # Reference: HIWIN Linear Guideway Assembly Manual: rail pressed against a shoulder of at most 3.5 mm (HG20) and 3.0 mm (HG15),
    # which stays below the block
    box = {n: p.cmds[0]["params"] for n, p, *_ in C.mounts(C.M.Z0, 0.0) if n.endswith("_shoulder")}
    z, x, M = box["z_shoulder"], box["x_shoulder"], C.M
    assert z["center"][0] + z["length"] / 2 == pytest.approx(M.ZR_X[0] - 10)                    # touches the 20 mm rail, downhill side
    assert x["center"][2] + x["height"] / 2 == pytest.approx(M.Z0 + M.XB_Z[0] - 7.5)            # touches the 15 mm rail
    assert z["center"][1] - z["width"] / 2 == pytest.approx(M.Y_FACE) and z["width"] <= 3.5
    assert x["center"][1] - x["width"] / 2 == pytest.approx(M.Y_SAD) and x["width"] <= 3.0


def test_rotor_mass_from_its_inertia():
    # Reference: solid cylinder J = m r^2 / 2: 1 kg steel, 70 long -> r^2 = 1 / (7850 pi 0.07), J = r^2 / 2
    assert V.rotor_kg(1 / (7850 * math.pi * 0.07) / 2, 70.0) == pytest.approx(1.0)
