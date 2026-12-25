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
    # Reference: makers' data: igus CF10.01.12 7.5 mm, 5 x d in the chain (catalogue EU2024); LAPP 0030962 4.7 mm, 7.5 x d (PRO241); CF9 5 x d;
    # chain 15 x 20 mm with R38 (uxcell, shop page): 38 mm, inside 20 x 15. Issue 143: the cables before (6.7 and 6.6 mm, both 7.5 x d) needed 50.3 and 49.5 mm
    c = K.P["cables"]
    assert (c["scanner supply"]["d"], c["scanner supply"]["moving"]) == (7.5, 5.0) and (c["scanner data"]["d"], c["scanner data"]["moving"]) == (4.7, 7.5)
    assert K.tight_cables() == {}
    for w, h in K.fill().values():
        assert w <= K.CH["inner"][0] and h <= K.CH["inner"][1]


def test_scanner_cables_are_long_enough():
    # Reference: geometry: never shorter than the straight parts of the way: along the spindle from the box to the far end of the chain and
    # back to the board, and down from the chain to the bay (positions of the model, regression)
    run, buy = K.scanner_cable_m()
    head = K.load("scanner_head")["cables"]["scan_cable_chain"]["path"]
    along = head[-1][0][2] - head[0][0][2] + K.CHAINS["right"]["bed"] - K.E.BOXES["scanner_board"][3][1]
    down = K.MID[0] - K.E.BOXES["scanner_board"][2][1]
    assert (along + down) * 1e-3 < run < buy - 0.2


def test_nozzles_clear_the_turning_tools():
    # Reference: geometry: whatever stands outside the circle of the longest tool tip is never met by the turning disc
    n = K.P["nozzles"]
    assert n["clear"] >= T.P["tip_r"] + 5
    front = [q for q in K.tube_path(0.0, 0.0) if q[2] < T.D["z"][1]]
    assert min(math.hypot(x, y) for x, y, _ in front) - K.P["tube"]["od"] / 2 >= n["clear"]
    assert n["outside"]["to"][0] == pytest.approx(-T.P["tip_r"], abs=5) and n["inside"]["to"][0] == pytest.approx(-T.D["bore_r"], abs=5)
