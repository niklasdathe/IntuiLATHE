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


def test_fastener_stiffness_matches_a_hand_calculation():
    # Reference: Huth formula (ASTM STP 927, 1986, p. 221-250; read in secondary sources), worked by hand for one M6 bolt
    # in two 3 mm steel plates: ((3+3)/12)^(2/3) x 3 x 3/(3 x 205000) = 9.219e-6 mm/N
    from intuilathe.shell import huth
    assert huth(3, 3, 6, 2 / 3, 3.0) == pytest.approx(1 / 9.219e-6, rel=1e-3)
    assert huth(3, 5, 6, 2 / 3, 3.0) == pytest.approx(huth(5, 3, 6, 2 / 3, 3.0))


def test_glue_line_adds_its_shear_flexibility_to_a_lap():
    # Reference: springs in series. Two plates end to end, pulled in line: u = F L / (E A) + F / (k' b).
    from intuilathe.shell import fasteners, loosen
    b, L, t, F, line = 60.0, 200.0, 3.0, 1000.0, 200.0
    m = mesh([rect_panel((0, 0, z), (b, 0, 0), (0, 0, L / 2), t) for z in (0, L / 2)], 10)
    m2, pairs = loosen(m, [0, 1])
    assert len(m2.x) == len(m.x) + len(pairs) and (pairs[:, 2] == 0).all()
    assert (abs(m2.x[pairs[:, 0], 2] - L / 2) < 1e-6).all()
    K = assemble(m2)[0] + fasteners(m2, pairs, 0.0, line=line)[0]
    z = m2.x[:, 2]
    root, tip = np.flatnonzero(z < 1e-6), np.flatnonzero(z > L - 1e-6)
    fixed = np.union1d((root[:, None] * 6 + np.arange(6)).ravel(), (np.arange(len(z))[:, None] * 6 + [1, 3, 5]).ravel())
    free = np.setdiff1d(np.arange(K.shape[0]), fixed)
    f = np.zeros(K.shape[0])
    x = m2.x[tip, 0]
    share = np.where((x < 1e-6) | (x > b - 1e-6), 0.5, 1.0)
    f[tip * 6 + 2] = F * share / share.sum()
    u = np.zeros(len(f))
    u[free] = splu(K[free][:, free].tocsc()).solve(f[free])
    assert u[tip * 6 + 2].mean() == pytest.approx(F * L / (E * b * t) + F / (line * b), rel=0.03)


@pytest.mark.parametrize("per_area", [2000.0, 20.0, 2.0])
def test_bar_glued_behind_a_sheet(per_area):
    # Reference: Newmark, Siess, Viest, Tests and analysis of composite beams with incomplete interaction, Proc. SESA 9 (1951): two layers with a shear
    # connection of k per length. Cantilever with an end load, from their equation: w = P L^3 / 3 EI + P (1/EI0 - 1/EI) (L - tanh(a L) / a) / a^2, with
    # EI0 = sum of the layers alone, EI = one piece, a^2 = k (1/EA1 + 1/EA2 + d^2/EI0)
    from intuilathe.shell import layer
    b, L, t, tb, P = 30.0, 400.0, 5.0, 12.0, 100.0
    m = mesh([rect_panel((0, 0, 0), (b, 0, 0), (0, 0, L), t)], 8)
    m.nu[:] = 0.0                                                       # a beam: no plate effect
    d = (t + tb) / 2
    m2, glue = layer(m, np.ones(len(m.q), bool), tb, (0, -d, 0), per_area, 1, dict(STEEL, nu=0.0))
    assert m2.panel.max() == 1 and np.allclose(m2.x[:, 1].min(), -d)
    K, z = assemble(m2)[0] + glue, m2.x[:, 2]
    fixed = (np.flatnonzero(z < 1e-6)[:, None] * 6 + np.arange(6)).ravel()
    tip = np.flatnonzero(z[:len(m.x)] > L - 1e-6)
    free, f, u = np.setdiff1d(np.arange(K.shape[0]), fixed), np.zeros(K.shape[0]), np.zeros(K.shape[0])
    x = m2.x[tip, 0]
    w = np.where((x < 1e-6) | (x > b - 1e-6), 0.5, 1.0)
    f[tip * 6 + 1] = P * w / w.sum()
    u[free] = splu(K[free][:, free].tocsc()).solve(f[free])
    EA, EI0 = [E * b * q for q in (t, tb)], E * b * (t ** 3 + tb ** 3) / 12
    EI = EI0 + d ** 2 * EA[0] * EA[1] / sum(EA)
    a = math.sqrt(per_area * b * (1 / EA[0] + 1 / EA[1] + d ** 2 / EI0))
    want = P * L ** 3 / 3 / EI + P * (1 / EI0 - 1 / EI) * (L - math.tanh(a * L) / a) / a ** 2
    assert u[tip * 6 + 1].mean() == pytest.approx(want, rel=0.04)


def test_panel_with_an_opening():
    # Reference: area of a rectangle less a rectangle
    from intuilathe.shell import Panel, mass_kg
    p = Panel([(0, 0, 0), (200, 0, 0), (200, 100, 0), (0, 100, 0)], 3.0, holes=[[(50, 30, 0), (110, 30, 0), (110, 70, 0), (50, 70, 0)]])
    want = (200 * 100 - 60 * 40) * 3.0 * STEEL["rho"] * 1e3
    assert mass_kg([p]) == pytest.approx(want)
    m = mesh([p], 10)
    assert assemble(m)[1].sum() * 1e3 == pytest.approx(want)


def test_bed_keeps_its_own_vibration():
    # Reference: Timoshenko, Vibration problems in engineering: cantilever f_i = (1.875, 4.694)^2 / (2 pi L^2) sqrt(E I / (rho A)); a strip on a
    # rigid block, both as one condensed bed that the frame model only holds by the block
    from intuilathe.frame import Model
    from intuilathe.shell import condense
    b, L, t = 40.0, 300.0, 3.0
    strip = rect_panel((0, 0, 0), (b, 0, 0), (0, 0, L), t)
    m = mesh([strip], 10)
    m.nu[:] = 0.0
    root = lambda x: x[:, 2] < 21.0                                       # held over the first two rows of elements
    m.t[m.x[m.q][:, :, 2].max(axis=1) < 21.0] = 40.0
    foot = lambda x0, z0: ((x0 + 10, 0, z0 + 10), lambda x: (abs(x[:, 0] - x0 - 10) < 11) & (abs(x[:, 2] - z0 - 10) < 11))
    B = condense(m, {"root": ((b / 2, 0, 10.0), root)}, [foot(0, 0), foot(20, 0), foot(10, 10)], k_foot=10.0, kh=10.0, modes=12)
    M = Model()
    for n in B.names:
        M.node(n, B.at[n])
    M.superelement(B.names, B.K)
    M.own_shapes(B.names, *B.inner[:2])
    M.spring("root", None, [1e8] * 3 + [1e12] * 3)
    f, _ = M.modes(14)
    l = L - 20.0
    want = [q ** 2 / (2 * math.pi * l ** 2) * math.sqrt(E * t ** 2 / 12 / STEEL["rho"]) for q in (1.8751, 4.6941)]
    assert min(abs(f - want[0])) < 0.03 * want[0] and min(abs(f - want[1])) < 0.03 * want[1]
    assert M.total_mass_kg() == pytest.approx(B.mass_kg, rel=1e-6)


def test_same_panels_give_the_same_mesh():
    # No outside reference: regression test for issue 271, gmsh places a few nodes differently at every call. Two plates that
    # meet, asked twice: same nodes and quads; what a caller changes in his copy stays with him; a hole or another size is a new mesh.
    from intuilathe.shell import Panel
    build = lambda hole=(): [rect_panel((0, 0, 0), (300, 0, 0), (0, 200, 0), 5.0), rect_panel((100, 0, 0), (0, 200, 0), (0, 0, 90), 2.0)] + [
        Panel([(150, 0, 0), (150, 200, 0), (150, 200, 80), (150, 0, 80)], 2.0, holes=[*hole])]
    a = mesh(build(), 14.0)
    x, q = a.x.copy(), a.q.copy()
    a.x[:], a.t[:] = 0.0, 99.0
    b = mesh(build(), 14.0)
    assert np.array_equal(b.x, x) and np.array_equal(b.q, q) and b.t.max() == 5.0
    assert len(mesh(build(), 20.0).x) != len(x)
    assert len(mesh(build([[(150, 60, 30), (150, 120, 30), (150, 120, 60), (150, 60, 60)]]), 14.0).x) != len(x)
