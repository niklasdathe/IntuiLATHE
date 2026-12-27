"""Tipping and drop of the packed machine on its foam, screen on the roof, how far the fixed screen gives way."""
import math

import numpy as np
import pytest

pytest.importorskip("gmsh")
from design import display as D  # noqa: E402
from design import packing as P  # noqa: E402


def test_tipping():
    # Reference: statics, a body tips when the resultant leaves its edge: tan(angle) = reach / height = a / g
    t = P.tipping(300.0, 300.0, 200.0)
    assert t["at_g"] == 1.0 and abs(t["at_deg"] - 45.0) < 1e-9
    assert t["strap_N"](1.0, 500.0) == 0.0
    assert abs(t["strap_N"](1.5, 500.0) - 200.0 * 9.81 * 0.5 * 300.0 / 500.0) < 1e-9


def test_drop():
    # Reference: work and energy, F s = m g (h + s): 10 mm fall stopped within 10 mm is twice the weight
    assert P.drop(60.0, 10.0, 10.0) == (2.0, 60.0 * 9.81 * 2.0 / 6)


def test_tip_test_of_ista_3b():
    # Reference: ISTA 3B overview, ista.org/docs/3Boverview.pdf: goods on skids stand a tip of 22 degrees
    r = P.json.loads((P.ROOT / "design" / "packing.json").read_text())
    assert r["tips_at_deg"] > 22.0 and r["stands_the_tip_test"]
    assert r["machine_mm"][0] <= 800.0 and r["machine_mm"][1] <= 600.0
    assert r["room_per_end_after_hood_mm"] > 0 and r["room_per_side_after_hood_mm"] > 0          # with a hood of single wall cardboard, 3 mm


def test_cables_pass_the_hole():
    # Reference: closest packing of three equal circles d: enclosing circle (1 + 2 / sqrt(3)) d = 2.155 d; the usual bundle rule gives 1.2 sqrt(3) d = 2.078 d
    d = max(D.CABLES.values())
    assert (1 + 2 / math.sqrt(3)) * d <= D.BRACKET["hole"] - 4.0                 # 2 mm all around for the rubber grommet
    assert abs(D.bundle([d] * 3) / ((1 + 2 / math.sqrt(3)) * d) - 1) < 0.05
    for (h, u), q in zip(D.BUNDLE, D.CABLES.values()):
        assert math.hypot(h, u) + q / 2 <= D.BRACKET["hole"] / 2


def strip(size, t=3.0, b=60.0, long=240.0):
    from intuilathe import shell
    return shell.mesh([shell.rect_panel((0, 0, 0), (long, 0, 0), (0, b, 0), t)], size), t, b, long


def test_stress_in_a_bent_strip():
    # Reference: Euler-Bernoulli, a cantilever with load F at its end: stress at x is 6 F (L - x) / (b t^2), deflection F L^3 / (3 E I)
    from scipy.sparse.linalg import splu

    from design import screen_flex as X
    from intuilathe import shell
    m, t, b, long = strip(6.0)
    K = shell.assemble(m)[0].tocsc()
    free = np.setdiff1d(np.arange(6 * len(m.x)), (np.flatnonzero(m.x[:, 0] < 0.1)[:, None] * 6 + np.arange(6)).ravel())
    f, end = np.zeros(6 * len(m.x)), np.flatnonzero(m.x[:, 0] > long - 0.1)
    f[6 * end + 2] = 10.0 / len(end)
    u = np.zeros_like(f)
    u[free] = splu(K[free][:, free]).solve(f[free])
    x = m.x[m.q].mean(axis=1)
    s = X.stress(m, u.reshape(-1, 6))
    middle = (abs(x[:, 1] - b / 2) < 10) & (abs(x[:, 0] - long / 2) < 40)
    assert np.allclose(s[middle], 6 * 10.0 * (long - x[middle, 0]) / (b * t * t), rtol=0.04)
    assert u[6 * end + 2].mean() == pytest.approx(10.0 * long**3 / (3 * 205e3 * b * t**3 / 12), rel=0.03)              # the clamped edge can not curl across, so a little stiffer


def test_case_moves_as_one_piece_with_the_sheet():
    # Reference: Euler-Bernoulli and geometry: a rigid body at the end of a cantilever moves by F L^3 / (3 E I) plus its distance times the slope F L^2 / (2 E I)
    from scipy.sparse import csc_matrix
    from scipy.sparse.linalg import splu

    from design import screen_flex as X
    from intuilathe import shell
    m, t, b, long = strip(6.0)
    N, k = 6 * len(m.x), shell.assemble(m)[0].tocoo()
    K = csc_matrix((k.data, (k.row, k.col)), shape=(N + 6, N + 6)) + X.tie(m, np.flatnonzero(m.x[:, 0] > long - 13), None, np.array([long, b / 2, 0.0]), 6)
    free = np.setdiff1d(np.arange(N + 6), (np.flatnonzero(m.x[:, 0] < 0.1)[:, None] * 6 + np.arange(6)).ravel())
    f = np.zeros(N + 6)                                                                             # force along z at the end of the strip, seen from the point of the case
    f[N:N + 3], f[N + 3:] = [0, 0, 10.0], np.cross(np.array([long, b / 2, 0.0]) - X.case_at(), [0, 0, 10.0])
    u = np.zeros(N + 6)
    u[free] = splu(K.tocsc()[free][:, free]).solve(f[free])
    ei, at = 205e3 * b * t**3 / 12, np.array([long + 200.0, b / 2, 0.0])
    w = (u[N:N + 3] + np.cross(u[N + 3:], at - X.case_at()))[2]
    assert w == pytest.approx(10.0 * long**3 / (3 * ei) + 200.0 * 10.0 * long**2 / (2 * ei), rel=0.05)


def test_screen_holds_still_enough():
    # Limits are our choice, no standard found for them: a firm press moves the corner 2 mm at most, weight and press stay below half of the yield stress of S235 (EN 10025-2)
    r = P.json.loads((P.ROOT / "design" / "screen_flex.json").read_text())
    press = r["firm press on the glass"]
    assert press["gives_mm"] <= 2.0 and press["stress_MPa"] < 235 / 2
    assert r["sag_mm"] <= 3.0


def test_fall_on_a_spring():
    # Reference: Roark's Formulas for Stress and Strain, dynamic loading: a body that falls h onto a spring with static deflection d sees 1 + sqrt(1 + 2 h / d) times its weight
    kg, k, h = 100.0, 500.0, 76.0
    d = kg * 9.81 / k
    r = P.fall(kg, lambda x: max(0.0, k * x), h=h)
    assert r["machine_g"] == pytest.approx(1 + math.sqrt(1 + 2 * h / d), rel=0.005)
    assert r["way_mm"] == pytest.approx(d * r["machine_g"], rel=0.005)


def test_springy_stop_peaks_at_twice_the_mean():
    # Reference: work and energy, the force of a spring over its way is half its peak on average
    r = P.fall(100.0, lambda x: max(0.0, P.springy(100.0) * x))
    assert r["way_mm"] == pytest.approx(P.STOP, rel=0.005)
    assert r["machine_g"] == pytest.approx(2 * P.drop(100.0)[0], rel=0.005)


def test_mount_doubles_a_sudden_force(monkeypatch):
    # Reference: response of an undamped oscillator to a force that is suddenly there and stays: twice the static one (Biggs, Introduction to Structural Dynamics)
    monkeypatch.setattr(P, "DAMPING", 0.0)
    r = P.fall(100.0, lambda x: 100.0 * 9.81 * 10.0 if x > 0 else 0.0, mounts=(200.0,), end=0.01)
    assert r["mounts_g"][0] == pytest.approx(20.0, rel=0.02)


def test_foam_follows_the_data_sheet():
    # Reference: Plastazote LD70, poly.gwp.co.uk, BS EN ISO 7214: 163 kPa at 25 %, 251 kPa at 50 %
    assert P.foam(10.0, 1e4, 40.0) == pytest.approx(1630.0)
    assert P.foam(20.0, 1e4, 40.0) == pytest.approx(2510.0)
    assert P.foam(-1.0, 1e4, 40.0) == 0.0


def test_pull_on_the_screws_of_a_drive():
    # Reference: moment balance, weight x distance from the sheet = pull x distance of the screws
    f, n = P.mount(282.0, 154.0, [(188.0, 47.0), (28.0, 47.0)], 76.0, 0.8, size=16.0)
    assert n * 160.0 == pytest.approx(0.8 * 9.81 * 76.0) and f > 0


def test_drives_and_screen_stand_the_drop():
    r = P.json.loads((P.ROOT / "design" / "packing.json").read_text())["drop"]
    for q in P.FAST:
        c = r[f"foam_x{q:g}"]
        # Reference: IEC 60721-3-2 class 2M4 (corrigendum 2:2022, table 5): 100 m/s2 for 11 ms in transport
        assert max(c["drives_g"].values()) * 9.81 <= 100.0
        # Reference: AUO G156HAN02.3 specification, section 7: 50 g for 20 ms, not running
        assert c["screen_g"] <= 50.0
        # Reference: data sheet of the foam, which ends at 50 %
        assert c["foam_pressed_percent"] <= 52 and c["screen_foam_pressed_percent"] <= 50
    assert max(r["no_foam"]["drives_g"].values()) * 9.81 > 100.0


def test_pads_lie_on_the_pallet():
    # Reference: outline of the half pallet, 800 x 600 mm
    z = np.array([[q - P.PAD[1] / 2, q + P.PAD[1] / 2] for q in P.PAD_Z])
    h = np.array([[q - P.PAD[0] / 2, q + P.PAD[0] / 2] for q in P.FEET_H])
    assert abs(z - P.MID[0]).max() <= P.PALLET[0] / 2 and abs(h - P.MID[1]).max() <= P.PALLET[1] / 2


def test_packing_price_by_hand():
    # Reference: prices read on the pages named in params/packing_prices.yaml. By hand: six pads of 90 x 90 x 50 are 2.43 dm3, a sheet of 1700 x 850 x 25 is 36.125 dm3 for GBP 233.74 = EUR 268.80
    c = {n: e for n, e, _ in P.cost()}
    screen = sum((z[1] - z[0]) * (h[1] - h[0]) for z, h in D.REST) * 48.0 / 1e6
    assert c["foam under feet and screen"] == pytest.approx((2.43 + screen) / 36.125 * 1.15 * 268.80 + 3.0, abs=0.01)
    assert c["half pallet"] == 10.50 and c["two belts"] == pytest.approx(3.38)
    r = P.json.loads((P.ROOT / "design" / "packing.json").read_text())
    assert r["packing_eur"]["total"] == round(sum(c.values()))


def test_stop_button_fits_the_case():
    # Reference: none for the 45 mm of the contacts (assumed); by hand: 45 behind the plate, the cup lifts the plate by 20, the case is hollow for 34 - 2 = 32 mm behind its front face
    behind = D.STOP["contacts"][1] - D.STOP["cup"][1]
    assert behind == 25.0 and behind + 5.0 <= D.CASE[2] - 2.0                     # 5 mm for the wires
    # a finger's width, 14 mm at least (our choice, no reference), between switch and cup; cup inside the front of the case
    assert D.STOP["x"] - D.STOP["cup"][0] / 2 - D.SWITCH["x"] - D.SWITCH["nut"] / 2 >= 14.0
    assert D.STOP["x"] + D.STOP["cup"][0] / 2 < D.CASE[0] / 2 - 22.0
