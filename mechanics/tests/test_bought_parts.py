"""Bought parts of both axes: the solids are measured and compared with what the makers print. The numbers below are typed from the data sheets
a second time, not taken from params/bought_parts.yaml."""
import math

import pytest

pytest.importorskip("manifold3d")
from design import bought as K  # noqa: E402
from design import concept as C  # noqa: E402
from design import flat as F  # noqa: E402

M = C.M
UP, OUT = (0, 1, 0), (0, 0, 1)


def make(fn, *a):
    P = M.Part("p")
    fn(P, [0, 0, 0], OUT, UP, *a)
    return F.solid(P)


def size(s):
    b = s.bounding_box()
    return [b[3] - b[0], b[4] - b[1], b[5] - b[2]]


def bored(s, x, y, z, d, axis="z", tol=0.12):
    """True if a pin a little thinner than d passes 1 mm of the solid at this place and one a little thicker does not."""
    def pin(q):
        P = M.Part("pin")
        P.cyl([x, y, z], OUT if axis == "z" else UP, q, 1.0)
        return (s ^ F.solid(P)).volume()
    return pin(d - 2 * tol) < 1e-3 and pin(d + 2 * tol) > 1e-3


def test_motor():
    # Reference: StepperOnline drawing A3559, A6M60-400H2A1-M17: frame 60, 88 long behind the flange face, shaft 14 x 30, pilot 50 x 3, holes 5.5 on 70
    s = make(K.motor)
    b = s.bounding_box()
    assert b[5] == pytest.approx(30.0) and b[2] == pytest.approx(-88.0 - 2.5) and b[3] - b[0] == pytest.approx(60.0)       # plugs stand 2.5 behind (scaled)
    assert b[1] == pytest.approx(-30.0)
    for d, z, area in ((50.0, 2.0, math.pi * 25**2), (14.0, 10.0, math.pi * 7**2)):
        assert s.slice(z).area() == pytest.approx(area, rel=0.01), d
    assert s.slice(25.0).bounds()[3] == pytest.approx(16.0 - 7.0)              # height over the key 16
    r = 35.0 / math.sqrt(2)
    assert all(bored(s, i * r, j * r, -4.0, 5.5) for i in (-1, 1) for j in (-1, 1))


@pytest.mark.parametrize("name, b, h, l, centre, pitch, d", [("BK15", 70, 48, 27, 28, 54, 15), ("BK12", 60, 43, 25, 25, 46, 12), ("BF15", 70, 48, 20, 28, 54, 15)])
def test_supports(name, b, h, l, centre, pitch, d):
    # Reference: HIWIN support unit tables: B, H, L, centre height h, hole distance P, shaft; mounting holes 6.6
    s = make(K.support, name)
    q = s.bounding_box()
    assert [q[3] - q[0], q[4] - q[1], q[5]] == pytest.approx([b, h, l])
    assert bored(s, 0, centre, l / 2, d + 0.1)
    x = 6.0 if name != "BF15" else 10.0
    P = M.Part("pin")
    P.cyl([pitch / 2, -1, x], UP, 6.5, h + 2)
    assert (s ^ F.solid(P)).volume() < 1e-3


@pytest.mark.parametrize("axis, flange, flats, length, body, circle, hole", [("z", 58, 44, 51, 36, 47, 6.6), ("x", 48, 40, 50, 28, 38, 5.5)])
def test_nuts(axis, flange, flats, length, body, circle, hole):
    # Reference: Sorotec data sheet of 14.05.2024, SFU2005 and SFU1605: DN1, BN, LN, DN3, DN2, hole
    s = make(K.nut, K.B["screws"][axis])
    assert size(s) == pytest.approx([flange, flats, length], rel=0.003)
    b = s.slice(30.0).bounds()
    assert b[2] - b[0] == pytest.approx(body, rel=0.003)
    assert all(bored(s, i * circle / 2, 0, 4.0, hole) for i in (-1, 1))


def test_screw_ends():
    # Reference: Sorotec data sheet: SFU2005 driven end 10 x 20 and 15 x 40, far end 15 x 13; SFU1605 10 x 15, 12 x 39, 10 x 11
    for axis, d, ends in (("z", 20, ((15, 40), (10, 20), (15, 13))), ("x", 16, ((12, 39), (10, 15), (10, 11)))):
        s, L = make(K.screw, K.B["screws"][axis], 200.0), 200.0
        (a, la), (b, lb), (c, lc) = ends
        q = s.bounding_box()
        assert [q[5], q[2]] == pytest.approx([la + lb, -L - lc])
        for z, w in ((-100, d), (la / 2, a), (la + lb / 2, b), (-L - lc / 2, c)):
            assert s.slice(z).area() == pytest.approx(math.pi * w * w / 4, rel=0.01), (axis, z)


@pytest.mark.parametrize("n, w, h, l, along, across, rail_w, rail_h", [("20", 44, 30, 77.5, 36, 32, 20, 17.5), ("15", 34, 28, 61.4, 26, 26, 15, 15)])
def test_guides(n, w, h, l, along, across, rail_w, rail_h):
    # Reference: HIWIN HG tables, HGH20CA, HGH15CA with HGR20R, HGR15R: W, H, L, C, B, WR, HR, hole pitch 60
    q = K.B["guides"][n]
    s, r = make(K.block, q), make(K.rail, q, 262.0)
    b = s.bounding_box()
    assert [b[3] - b[0], b[4], b[5] - b[2]] == pytest.approx([w, h, l])
    assert size(r) == pytest.approx([rail_w, rail_h, 262.0])
    assert (s ^ r).volume() < 1e-6                                              # the carriage runs on the rail without touching it
    for i in (-1, 1):
        for j in (-1, 1):
            assert bored(s, i * across / 2, h - 2.0, j * along / 2, 5.0 if n == "20" else 4.0, "y")
    x = K.rail_holes(q, 262.0)
    assert {round(b - a, 6) for a, b in zip(x, x[1:])} == {60.0}


def test_pulley_and_belt():
    # Reference: HPC and BEP tables, 21 teeth HTD 5M for 9 mm: outside 32.28, flange 38, face 14.5, length 22.5, bore up to 15.
    # Belt 300 5M 9 (RS 475-0181): 60 teeth. Two equal pulleys: L = 2 C + z p
    s = make(K.pulley, 14.0)
    assert size(s) == pytest.approx([38.0, 38.0, 22.5], rel=0.003)
    assert 14.0 < K.B["belt"]["bores"][1] == 15.0
    x, y = C.X_MOTOR_DZ - M.XS_DZ, C.X_MOTOR_DY - M.XS_H
    assert 2 * math.hypot(x, y) + 21 * 5.0 == pytest.approx(300.0)


def test_shafts_fit_coupling_and_bearings():
    # Reference: KTR ROTEX GS 14: outside 30, length 35, two hubs of 11, bores 5 to 16. ISO 15: 6002 is 15 x 32 x 9, 6000 is 10 x 26 x 8
    parts = {n: F.solid(P).bounding_box() for n, P, *_ in C.mounts(M.Z0, 100.0) if n in ("z_motor", "z_coupling", "z_screw", "z_fixed", "x_screw", "x_motor_pulley", "x_screw_pulley", "x_motor", "x_float_bearing")}
    c, m, s = parts["z_coupling"], parts["z_motor"], parts["z_screw"]
    assert [c[3] - c[0], c[5] - c[2]] == pytest.approx([30.0, 35.0], rel=0.003)
    assert m[5] - c[2] >= 11.0 and c[5] - s[2] >= 11.0 and s[2] - m[5] >= 1.0        # both shafts fill their hub and do not touch
    assert K.B["bearings"] == {"6000ZZ": [10.0, 26.0, 8.0], "6002ZZ": [15.0, 32.0, 9.0]}
    # No outside reference: regression. The pulleys sit on their shafts for at least 1.2 times the diameter
    assert parts["x_screw"][3] - parts["x_screw_pulley"][0] >= 1.2 * 10 and parts["x_motor"][3] >= parts["x_motor_pulley"][3]
    # Belt pull of the peak torque 4.45 Nm on the 10 mm stub is carried by a shaft of 10 mm: bending stress below 200 N/mm2, C45 yields above 340 (EN ISO 683-1, unverified)
    pull, arm = 2 * 4.45e3 / 33.42 * 1.5, parts["x_screw_pulley"][3] - K.B["belt"]["face"] / 2 - 279.0                     # 1.5: with pre-tension, assumed
    assert pull * arm / (math.pi * 10**3 / 32) < 200
