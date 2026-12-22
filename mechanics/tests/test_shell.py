"""Shell elements against closed forms."""
import math

import numpy as np
import pytest

pytest.importorskip("gmsh")
from scipy.sparse.linalg import splu  # noqa: E402

from intuilathe.shell import ALU, STEEL, average, assemble, mesh, rect_panel  # noqa: E402

E, NU = STEEL["E"], STEEL["nu"]


def solve(m, fixed, load):
    K, _ = assemble(m)
    free = np.setdiff1d(np.arange(K.shape[0]), fixed)
    u = np.zeros(K.shape[0])
    u[free] = splu(K[free][:, free].tocsc()).solve(load[free])
    return u


def test_clamped_square_plate_with_central_load():
    # Reference: Timoshenko, Plates and Shells, table 37: w = 0.00560 P a^2 / D
    a, t, P = 400.0, 4.0, 100.0
    m = mesh([rect_panel((0, 0, 0), (a, 0, 0), (0, a, 0), t)], 12)
    x = m.x
    edge = np.flatnonzero((np.minimum(x[:, 0], a - x[:, 0]) < 1e-6) | (np.minimum(x[:, 1], a - x[:, 1]) < 1e-6))
    c = int(np.argmin(np.hypot(x[:, 0] - a / 2, x[:, 1] - a / 2)))
    f = np.zeros(6 * len(x))
    f[6 * c + 2] = P
    u = solve(m, (edge[:, None] * 6 + np.arange(6)).ravel(), f)
    assert u[6 * c + 2] == pytest.approx(0.0056 * P * a**2 / (E * t**3 / 12 / (1 - NU**2)), rel=0.03)


def box(b, h, L, t):
    return [rect_panel((-b / 2, y, 0), (b, 0, 0), (0, 0, L), t) for y in (-h / 2, h / 2)] + \
           [rect_panel((x, -h / 2, 0), (0, h, 0), (0, 0, L), t) for x in (-b / 2, b / 2)]


@pytest.mark.parametrize("dof", ["bending", "torsion"])
def test_closed_box_as_a_cantilever(dof):
    # Reference: Timoshenko beam with shear area of the two webs; Bredt J = 4 A^2 t / perimeter
    b, h, L, t = 80.0, 80.0, 800.0, 4.0
    m = mesh(box(b, h, L, t), 13)
    root = np.flatnonzero(m.x[:, 2] < 1e-6)
    tip = np.flatnonzero(m.x[:, 2] > L - 1e-6)
    A = average(m.x, tip, np.array([0, 0, L])).toarray()
    i, F = (1, 1000.0) if dof == "bending" else (5, 1e6)
    u = solve(m, (root[:, None] * 6 + np.arange(6)).ravel(), A[i] * F)
    if dof == "bending":
        I = 2 * (t * h**3 / 12 + b * t * (h / 2) ** 2)
        want = F * L**3 / 3 / E / I + F * L / (E / 2 / (1 + NU) * 2 * h * t * 5 / 6)
    else:
        # twist between two sections away from the clamped and the loaded end (Saint-Venant)
        z = m.x[:, 2]
        near = [np.flatnonzero(np.abs(z - c) < 8) for c in (200.0, 600.0)]
        tw = [float((average(m.x, i, np.array([0, 0, z[i].mean()])).toarray() @ u)[5]) for i in near]
        dz = z[near[1]].mean() - z[near[0]].mean()
        want = F * dz / (E / 2 / (1 + NU) * 4 * (b * h) ** 2 * t / (2 * (b + h)))
        assert tw[1] - tw[0] == pytest.approx(want, rel=0.02)
        return
    assert A[i] @ u == pytest.approx(want, rel=0.04)


def test_rigid_body_motion_costs_no_energy_and_mass_is_right():
    # Reference: a free body has six zero-energy motions; mass = density x volume
    m = mesh(box(100, 60, 200, 5) + [rect_panel((-50, -30, 70), (100, 0, 0), (0, 60, 0), 3, ALU)], 15)
    K, nm = assemble(m)
    from intuilathe.frame import _skew_offset
    R = np.vstack([_skew_offset(x) for x in m.x])
    assert np.abs(K @ R).max() < 1e-6 * K.diagonal().max() * 300
    assert nm.sum() == pytest.approx(320 * 200 * 5 * STEEL["rho"] + 6000 * 3 * ALU["rho"], rel=1e-6)
