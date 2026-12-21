"""Reference tests of the frame solver. Expected values are closed forms."""
import math

import numpy as np
import pytest

from intuilathe.frame import STEEL, Model, rect, tube


def cantilever(n, sec, L=500.0, axis=(0, 0, 1), ref=(0, 1, 0)):
    m = Model()
    a = np.asarray(axis, float)
    for i in range(n + 1):
        m.node(f"n{i}", a * L * i / n)
    for i in range(n):
        m.beam(f"n{i}", f"n{i+1}", sec, ref=ref)
    m.fix("n0")
    return m


@pytest.mark.parametrize("axis,ref", [((0, 0, 1), (0, 1, 0)), ((1, 0, 0), (0, 1, 0)), ((0, 1, 0), (1, 0, 0))])
def test_cantilever_tip(axis, ref):
    # Reference: Timoshenko beam, d = F L^3/(3 E I) + F L/(G As) (Timoshenko, Strength of Materials)
    s, L = rect(20, 40), 500.0
    m = cantilever(4, s, L, axis, ref)
    u = m.solve(m.point_vector("n4", np.asarray(axis, float) * L, ref))
    E, G = STEEL["E"], STEEL["G"]
    d = L**3 / (3 * E * s.Iz) + L / (G * s.Ay)
    got = m.point_vector("n4", np.asarray(axis, float) * L, ref) @ u
    assert got == pytest.approx(d, rel=1e-9)


def test_torsion_of_closed_box():
    # Reference: Bredt's second formula, J = 4 Am^2 / sum(s/t); twist = T L / (G J)
    s = tube(100, 60, 4)
    assert s.J == pytest.approx(4 * (96 * 56) ** 2 * 4 / (2 * (96 + 56)))
    m = cantilever(1, s)
    F = np.zeros(12)
    F[6 + 5] = 1000.0
    assert m.solve(F)[11] == pytest.approx(1000 * 500 / (STEEL["G"] * s.J), rel=1e-9)


def test_first_bending_mode():
    # Reference: Euler-Bernoulli cantilever, f1 = 1.8751^2/(2 pi) sqrt(E I/(rho A L^4))
    s, L = rect(10, 30), 800.0
    f, _ = cantilever(8, s, L).modes(2)
    want = 1.8751**2 / (2 * math.pi) * math.sqrt(STEEL["E"] * s.Iz / (STEEL["rho"] * s.A * L**4))
    assert f[0] == pytest.approx(want, rel=2e-3)


def test_offset_spring_and_mass():
    # Reference: rigid body on a spring at offset r: tip motion F(1/k + r^2/kt); f = sqrt(k/m)/(2 pi)
    m = Model()
    m.node("a", (0, 0, 0))
    m.spring("a", None, [1e3, 1e3, 1e3, 1e7, 1e7, 1e7])
    v = m.point_vector("a", (0, 0, 200), (1, 0, 0))
    assert v @ m.solve(v) == pytest.approx(1 / 1e3 + 200**2 / 1e7)
    m.mass("a", 10.0, size=(1, 1, 1))
    f, _ = m.modes(3)
    assert f[0] == pytest.approx(math.sqrt(1e3 / 10e-3) / (2 * math.pi), rel=1e-6)


def test_energy_shares_add_up_to_the_compliance():
    # Reference: Clapeyron's theorem, sum of element strain energies = F d / 2
    m = cantilever(3, rect(20, 40))
    m.node("t", (0, 0, 500))
    m.spring("t", "n3", [2e4] * 3 + [1e9] * 3, group="joint")
    v = m.point_vector("t", (0, 0, 500), (1, 0, 0))
    u = m.solve(v)
    e = m.energy_by_group(u)
    assert sum(e.values()) == pytest.approx(0.5 * v @ u, rel=1e-9)
    assert 2 * e["joint"] == pytest.approx(1 / 2e4, rel=1e-6)
