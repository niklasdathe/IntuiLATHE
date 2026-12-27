"""Lid with its hinges and gas springs, back sheet, feet of the chain trays."""
import math

import numpy as np
import pytest


from design import concept as C  # noqa: E402
from design import coolant as K  # noqa: E402
from design import enclosure as E  # noqa: E402
from design import fastening as N  # noqa: E402
from design import flat as F  # noqa: E402

G = 9.81


LEFT_OUT = ("lid_balls", "tub_balls", "wheel_knob", "axis_switch")   # balls and turned rings, away from springs and hinges


def bodies(deg=0.0, pose="cut"):
    out = {}
    for n, P, A, _ in E.scene(pose, open_deg=deg):
        try:
            out[n] = F.solid(P) if A is None else F.solid(P).transform(np.asarray(A)[:3])
        except F.NotKnown:                                       # design/fit.py sees these
            assert n in LEFT_OUT or n.startswith(("ts_", "tool_", "turret_")), n
    return out


def test_mass_and_centre_of_the_lid():
    # Reference: divergence theorem on the closed meshes; densities of steel 7850 and polycarbonate 1200 kg/m3 (EN 10025 sheet, ISO 7391, handbook values)
    m, c = 0.0, np.zeros(3)
    for n, P, *_ in E.lid():
        if n in ("lid", "window", "lid_bar"):
            q = F.solid(P).to_mesh()
            v, t = np.asarray(q.vert_properties)[:, :3].astype(float), np.asarray(q.tri_verts)
            a, b, d = (v[t[:, k]] for k in range(3))
            six = np.einsum("ij,ij->i", a, np.cross(b, d)) * (1200e-9 if n == "window" else 7850e-9) / 6
            m, c = m + six.sum(), c + (six[:, None] * (a + b + d) / 4).sum(0)
    assert m == pytest.approx(E.LID["kg"], abs=0.35)             # 0.2 kg for balls, frame and rubber
    assert F.hu(c / m) == pytest.approx(E.LID["at"], abs=6.0)


def test_moments_of_the_lid_agree_with_its_energy():
    # Reference: virtual work: the moment of the weight, summed over the way, is the energy that lifts its centre; that of the springs is force times extension
    f = np.array(E.lid_forces())
    a = np.radians(f[:, 0])
    rise = E.turned([E.LID["at"]], E.OPEN_DEG)[0][1] - E.LID["at"][1]
    assert np.trapezoid(f[:, 1], a) == pytest.approx(E.LID["kg"] * G * rise, rel=1e-3)
    work, s = 0.0, E.SPRING
    for (p, q, *_), (_, r, *_) in zip(E.spring_ends(0.0), E.spring_ends(E.OPEN_DEG)):
        n0, n1 = np.linalg.norm(q - p), np.linalg.norm(r - p)
        mean = s["N"] * (1 + (s["rise"] - 1) * (s["long"] - (n0 + n1) / 2) / s["stroke"])      # the force falls evenly
        work += mean * (n1 - n0)
    assert np.trapezoid(f[:, 2], a) == pytest.approx(work, rel=1e-3)


def test_lid_stays_shut_and_stays_open():
    # No outside reference for the margins: our choice. Shut: the weight wins. Open: the springs win with 20 % in hand. In between the hand needs less than 30 N
    f = E.lid_forces()
    assert f[0][1] > 1.2 * f[0][2] and f[-1][2] > 1.2 * f[-1][1]
    assert max(abs(q[3]) for q in f) < 30.0
    for deg in np.arange(0, E.OPEN_DEG + 1, 2.0):                # within the lengths the springs have (read in the shop: 285 mm long, stroke 110)
        for a, b, *_ in E.spring_ends(deg):
            assert E.SPRING["long"] - E.SPRING["stroke"] + 0.5 < np.linalg.norm(b - a) < E.SPRING["long"] - 0.5


@pytest.mark.parametrize("deg", [0.0, 26.0, 52.0, E.OPEN_DEG])
def test_springs_and_hinges_run_free(deg):
    # Reference: geometry, two bodies cannot be in one place. The screen stands beside the lid and stays where it is
    s = bodies(deg)
    for n in ("gas_springs", "gas_ears", "gas_feet", "gas_ear_pins", "gas_foot_pins", "hinge_lid", "lid", "lid_posts"):
        for k, q in s.items():
            if k != n:
                assert (s[n] ^ q).volume() < 0.01, (n, k)


def test_shut_springs_clear_the_slide_in_every_pose():
    for pose in ("chuck", "scan_end", "tailstock"):
        s = bodies(0.0, pose)
        for n in ("gas_springs", "gas_feet", "gas_foot_pins", "gas_ear_pins"):
            for k, q in s.items():
                assert k.startswith("gas_") or (s[n] ^ q).volume() < 0.01, (pose, n, k)


def test_blanks_by_hand():
    # Reference: DIN 6935 for sharp bends; middle line for the wide corner (R 30, 1.5 mm sheet: r/t = 20, the neutral line stays in the middle)
    p = {q["name"]: q["shape"] for q in F.guide_parts()}
    x0, _, x1, _ = p["back_sheet"].bounds
    assert x1 - x0 == pytest.approx((498 - 30 - 330) + math.pi / 2 * 29.25 + 13.2, abs=0.05)
    x0, _, x1, _ = p["chain_tray_left"].bounds
    back = (1.5 + 0.75) * math.tan(math.radians(67.5))                                  # corner to start of the bend, on the middle line
    foot = F.corner(K.U0 - 0.85, C.M.Y_FACE + 0.8)[0] - K.TRAY_X[0]
    level = F.hu(F.corner(K.U0 - 0.85, C.M.Y_FACE + 0.8))[0] - K.H0
    assert x1 - x0 == pytest.approx(level + foot - 2 * back + F.arc(135, 1.5, 1.5), abs=0.05)


def test_trays_stand_clear_of_the_sand_plugs():
    # Reference: geometry; the plugs come out with the trays off, but the screws must not sit on their rims
    for n, feet in K.TRAY_FEET.items():
        for a, b in feet:
            assert min(max(a - z, z - b) for z in C.SAND_Z) > (C.SAND_D + 4) / 2, (n, a, b)


def test_no_sheet_is_left_without_a_fixing():
    # Completeness of issue 163
    assert N.OPEN == ()
    lid = [s for s in N.screws() if s.holds == "hinge"]
    assert len(lid) == 2 * 4 * len(E.HINGE["pieces"])


def test_handles_stand_on_their_sheets():
    # Reference: ISO 4762 M5 x 35: grip plus thread; statics: a pin that sticks out of a plate bends at its thread, M = F a, W = pi d3^3 / 32, d3 = 4.773 for M6 (ISO 724)
    from design import fastening as N
    H = E.HANDLE
    s = [q for q in N.screws() if q.holds == "handles"]
    assert len(s) == 4 and all(34.0 < q.clamp + q.bite <= 35.5 for q in s)
    assert H["seat"] ** 2 + (H["post"] / 2) ** 2 == pytest.approx((H["bar"] / 2) ** 2)
    b = bodies(0.0)
    for n, sheet in (("lid", "lid"), ("tub", "tub_front")):                                  # they used to end 1.5 mm in front of the lid
        gap = b[f"{n}_posts"].min_gap(b[sheet], 5.0)
        assert 0.0 < gap < 0.1 and b[f"{n}_posts"].min_gap(b[f"{n}_bar"], 5.0) < 0.05
    F, arm = E.SPRING["N"] * E.SPRING["rise"], 13.0                                          # from the plate to the middle of the eye
    assert F * arm / (math.pi * 4.773 ** 3 / 32) < 355 / 2                                   # half the yield point of a common free-cutting bar, unverified
