"""The bulge of the scanner's reference ring beside the chuck studs (design/flange.py)."""
import numpy as np
import pytest

pytest.importorskip("gmsh")

from design import flange as F
from turret.solidfe import STEEL


def test_pressed_ring_bulges_like_the_closed_form():
    # Reference: uniform compression without friction, Hooke's law: radial movement = nu F r / (E A) for a ring free to move sideways
    x, el, tri = F.mesh(h=5.0, fine=5.0, hole=False, shoulder=False)
    f = F.pressed(x, tri, lambda c: c[:, 0] > 0, 1e4)
    u, _ = F.solve(x, el, f, np.abs(x[:, 2]) < 1e-6, *STEEL)
    r = np.hypot(x[:, 0], x[:, 1])
    rim = np.abs(r - F.R) < 1e-4
    E, nu = STEEL
    area = np.pi / 6 * (F.R ** 2 - (F.BORE / 2) ** 2)
    ur = (u[rim, :2] * x[rim, :2]).sum(1) / r[rim]
    assert ur == pytest.approx(nu * 1e4 * F.R / (E * area), rel=0.02)


def test_bulge_stays_below_what_the_scanner_rejects():
    # Reference: IntuiSCAN docs/formats/reference-v1.md, runout of a ring against its table: 2 um.
    q, y = F.at_beam(*F.bulge(h=4.5, fine=1.4))
    assert y.argmax() == 0                                     # beside the stud
    assert F.SCATTER * (y.max() - y.min()) < 2.0


def test_nuts_hold_the_chuck():
    # Reference: Coulomb friction; steel on steel 0.12 dry to lightly oiled (handbook, unverified). Peak of the motor at the spindle 21.5 Nm (design/spindle.json).
    from design.spindle import K
    assert K["bolts"] * F.PRELOAD * (1 - F.SCATTER) * 0.12 * K["pcd"] / 2e3 > 2 * 21.5
