"""Flight of drops and chips (design/splash.py)."""
import numpy as np
import pytest

from design import splash as S
from intuilathe import wet

EMPTY = np.zeros((60, 60, 60), bool)


@pytest.mark.parametrize("d, v", [(0.5, 2.06), (1.0, 4.03), (2.0, 6.49)])
def test_falling_drops(d, v):
    # Reference: Gunn and Kinzer 1949, terminal speed of water drops in still air: 2.06, 4.03, 6.49 m/s (larger ones flatten and are slower than a ball)
    f = lambda q: 0.75 * S.AIR / S.WATER / (d * 1e-3) * float(S.drag(q * d * 1e-3 / S.NU_AIR)) * q ** 2 - S.G * (1 - S.AIR / S.WATER)
    lo, hi = 0.1, 20.0
    for _ in range(50):
        lo, hi = ((lo + hi) / 2, hi) if f((lo + hi) / 2) < 0 else (lo, (lo + hi) / 2)
    assert lo == pytest.approx(v, rel=0.08)


def test_heavy_ball_flies_a_parabola():
    # Reference: throw without air: falls g x^2 / (2 v^2) after x
    solid = EMPTY.copy()
    solid[50:] = True                                        # wall at 100 mm
    cube, hit, _ = S.fly(np.array([[1.0, 60.0, 100.0]]), np.array([[1.5, 0.0, 0.0]]), 20.0, 8e4, solid, np.zeros(3), step=0.2)
    assert hit.all() and cube[0][0] == 49
    fall = S.G * 0.099 ** 2 / (2 * 1.5 ** 2) * 1e3
    assert (cube[0][2] + 0.5) * wet.STEP == pytest.approx(100 - fall, abs=1.5 * wet.STEP)


def test_largest_drop():
    # Reference: critical Weber number 12: rho v^2 d / sigma
    v, d = 20.0, S.largest_drop(20.0) * 1e-3
    assert S.AIR * v ** 2 * d / S.SIGMA == pytest.approx(12.0)


def test_drops_leave_along_the_tangent():
    # Reference: circular motion: speed 2 pi n r; at 3500 rpm the rim of a D100 chuck runs at 18.3 m/s
    p, v, w = S.spray(50.0, (0, 1), np.random.default_rng(0), spread=1.001)
    assert w == pytest.approx(18.33, abs=0.01)
    e = p[:, :2] / np.linalg.norm(p[:, :2], axis=1)[:, None]
    assert np.abs((v[:, :2] * e).sum(1)).max() < 0.02 * w and (e[:, 0] * v[:, 1] - e[:, 1] * v[:, 0]).min() > 0        # the work comes up at the edge (+X)
