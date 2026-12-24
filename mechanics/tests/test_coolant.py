"""Coolant line and cable chains (design/coolant.py)."""
import math

import numpy as np
import pytest

from design import concept as C
from design import coolant as K
from turret import model as T


def test_friction_factor():
    # Reference: Moody chart as tabulated by White, Fluid Mechanics, for smooth pipes: 0.0309 at Re 1e4, 0.0180 at 1e5; 64 / Re in laminar flow
    assert K.friction(1e4, 0.0) == pytest.approx(0.0309, rel=0.03)
    assert K.friction(1e5, 0.0) == pytest.approx(0.0180, rel=0.03)
    d, L, q = 4e-3, 2.0, 1e-6                                 # Hagen-Poiseuille: dp = 128 mu L Q / (pi d^4)
    assert K.pipe_head(q, d, L) * K.G == pytest.approx(128 * K.NU * L * q / (math.pi * d ** 4), rel=1e-9)


def test_working_point():
    # Reference: energy balance (Bernoulli): the head of the pump equals lift, losses and speed of the jets
    w, p = K.working_point(), K.P["pump"]
    assert p["head_m"] * (1 - w["l_min"] / p["max_l_min"]) == pytest.approx(w["head_m"], abs=0.02)
    assert w["head_m"] > w["lift_m"] + w["jet_m_s"] ** 2 / (2 * K.G) * 0.95
    assert w["bar_at_the_pump"] < K.HO["bar_max"]                # Festo: 3 bar with water


@pytest.mark.parametrize("name", K.CHAINS)
def test_chain_over_the_whole_travel(name):
    # Reference: rolling loop: the bend moves half as far as the slide, the length stays; igus: bend radius and height 2 R + ha
    n, out = K.chain_len(name), []
    for z in np.linspace(*C.Z_RANGE, 9):
        a, b, c = K.chain(name, z)
        assert abs(c - a) + abs(c - b) + math.pi * K.CH["bend"] == pytest.approx(n)
        assert min((c - a) * K.CHAINS[name]["way"], (c - b) * K.CHAINS[name]["way"]) >= K.LEAD - 1e-6
        out.append(c)
    assert out[-1] - out[0] == pytest.approx((C.Z_RANGE[1] - C.Z_RANGE[0]) / 2)
    assert C.M.BED_Z[0] < min(out) - K.PITCH_H / 2 and max(out) + K.PITCH_H / 2 < C.M.BED_Z[1]


def test_hose_loop_on_the_turret():
    # Reference: Festo PUN-H 8 x 1.25: smallest bend 21 mm. The length is fixed: two straights and a half circle
    for xt in np.linspace(*C.X_TIP, 7):
        path, r, xc = K.loop_path(xt + T.P["tip_r"], 0.0)
        (x0, x1) = path[0][0], path[-1][0]
        assert (xc - x0) + (xc - x1) + math.pi * r == pytest.approx(K.P["loop"]["len"])
        assert xc > max(x0, x1) and r >= K.HO["bend_min"]
    assert min(K.smallest_bends().values()) >= K.HO["bend_min"]


def test_cables_fit_the_chain():
    # Reference: makers' bends: chainflex CF9 5 x d, LAPP UNITRONIC FD CP (TP) plus A 7.5 x d while moving. The LAPP cable needs 49.5 mm and the
    # chain gives 38: known fault, open issue. When it is replaced this test must be changed
    assert K.tight_cables() == {"scanner data": pytest.approx(49.5)}
    for w, _ in K.fill().values():
        assert w <= K.CH["inner"][0]


def test_nozzles_clear_the_turning_tools():
    # Reference: geometry: whatever stands outside the circle of the longest tool tip is never met by the turning disc
    n = K.P["nozzles"]
    assert n["clear"] >= T.P["tip_r"] + 5
    front = [q for q in K.tube_path(0.0, 0.0) if q[2] < T.D["z"][1]]
    assert min(math.hypot(x, y) for x, y, _ in front) - K.P["tube"]["od"] / 2 >= n["clear"]
    assert n["outside"]["to"][0] == pytest.approx(-T.P["tip_r"], abs=5) and n["inside"]["to"][0] == pytest.approx(-T.D["bore_r"], abs=5)
