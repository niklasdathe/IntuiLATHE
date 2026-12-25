"""Every screw of the axis parts: does it pass what it should pass and find thread where it should?"""
import math

import pytest

pytest.importorskip("manifold3d")
from tailstock import model as K
from design import concept as C  # noqa: E402
from design import flat as F  # noqa: E402
from design import holes as H  # noqa: E402

M = C.M
NOMINAL = {"M4": 4.0, "M5": 5.0, "M6": 6.0}


@pytest.fixture(scope="module")
def solids():
    names = ("saddle", "bed_sheet", "z_", "x_", "zrail", "zblock", "xrail", "rail_bar", "screw_pad", "head_bar", "headstock", "turret_foot", "scan_foot", "scan_cable_arm")
    return {n: F.solid(P) for n, P, *_ in C.scene("cut") if n.startswith(names) and "bellows" not in n and "x_block_screws" != n}


def pin(h, y0, y1, z0=0.0):
    P = M.Part("pin")
    P.cyl([h.x, y0, z0 + h.z], [0, 1, 0], NOMINAL[h.thread], y1 - y0)
    return F.solid(P)


def plug(h, d, z0, sink):
    """Cylinder of 6 mm in the part that the screw enters."""
    P = M.Part("plug")
    P.cyl([h.x, M.Y_SAD if sink == "bottom" else M.Y_ZB - 6, z0 + h.z], [0, 1, 0], d, 6)
    return P


def ring(h, depth):
    """Volume between core and nominal diameter: what a screw cuts into a tapped hole of this depth."""
    return math.pi / 4 * (NOMINAL[h.thread] ** 2 - H.CORE[h.thread] ** 2) * depth


def test_screws_of_the_bed(solids):
    # Reference: HIWIN assembly manual p. 25, thread at least 2 d deep; the hole patterns of rails and bearing blocks stand in tests/test_bought_parts.py
    held = {"Z rail": "zrail", "BK15": "z_fixed", "BF15": "z_float", "Z motor plate": "z_motor_plate", "headstock": "headstock"}
    hs = [h for h in H.bed(C) if h.why != "tailstock rail"]                      # those are held by the bars of tailstock/model.py, see tests/test_tailstock.py
    assert len(H.bed(C)) - len(hs) == len(K.P["pads"]["z"]) == 7
    assert {w: sum(h.why == w for h in hs) for w in held} == {"Z rail": 18, "BK15": 4, "BF15": 2, "Z motor plate": 2, "headstock": 4}
    for h in hs:
        up, down = pin(h, M.Y_FACE + 0.01, M.Y_FACE + 60), pin(h, M.Y_FACE - 20, M.Y_FACE)
        for n, s in solids.items():
            if n.startswith(held[h.why]):
                assert (up ^ s).volume() < 1e-3, h
        steel = sum((down ^ s).volume() for n, s in solids.items() if n.startswith(("bed_sheet", "rail_bar", "screw_pad", "head_bar")))
        assert steel >= 0.98 * ring(h, (1 if h.why == "headstock" else 2) * NOMINAL[h.thread]), h      # the headstock is glued, its screws hold it while the glue cures


def test_screws_of_the_saddle(solids):
    # Reference: the same; carriages HGH20CA have threads M5 x 6 (HIWIN HG table)
    z0 = M.Z0
    hs = H.saddle(C)
    assert len(hs) == 38
    for h in hs:
        inside, above = pin(h, M.Y_ZB, M.Y_SAD, z0), pin(h, M.Y_SAD, M.Y_SAD + 12, z0)
        cut = (inside ^ solids["saddle"]).volume()
        if h.kind == "pass":
            assert cut < 1e-3, h
            into = "x_float" if h.sink == "bottom" else "z_nut_block" if "nut" in h.why else "zblock"
            hit = lambda d: sum((F.solid(plug(h, d, z0, h.sink)) ^ s).volume() for n, s in solids.items() if n.startswith(into) and "bearing" not in n)
            assert hit(H.CORE[h.thread] - 0.2) < 1e-3 and hit(NOMINAL[h.thread] + 1) > ring(h, 4), h      # over the thread, and in its middle
        else:
            assert cut == pytest.approx(ring(h, M.T_SADDLE), rel=0.05), h                       # a full thread, no other hole in the way
            over = {"X rail": "xrail", "BK12": "x_fixed", "X motor bracket": "x_motor_bracket", "scanner foot": "scan_foot"}[h.why]
            assert (above ^ solids[over + ("0" if h.why == "X rail" and h.z < 100 else "1" if h.why == "X rail" else "")]).volume() < 1e-3, h


def test_screws_of_the_headstock(solids):
    # Reference: common rule of thumb, thread in steel at least 1 d deep and 1 d from the edge (no standard found); flange 20 wide with a bend of r = t = 5
    s, z = solids["headstock"], (M.HS_Z[0] + M.HS_T / 2, M.HS_Z[1] - M.HS_T / 2)
    for x, y in H.headstock_ends():
        assert 2 * M.HS_TS + 3 <= M.HS_X + M.HS_TS / 2 - abs(x) <= C.FLANGE - 5
        for z0, a in ((z[0], 1), (z[1], -1)):
            P = M.Part("pin")
            P.cyl([x, y, z0 - a * 12], [0, 0, a], 5.0, 12)
            assert (F.solid(P) ^ s).volume() == pytest.approx(math.pi / 4 * (25 - H.CORE["M5"] ** 2) * 12, rel=0.05)
            P = M.Part("pin")
            P.cyl([x, y, z0], [0, 0, a], 5.0, 60)                       # through the flange, and room for the key behind it
            assert (F.solid(P) ^ s).volume() < 1e-3


def test_screws_of_the_x_nut(solids):
    # Reference: Sorotec data sheet SFU1605, bolt circle 38 with M5, holes at 45 deg; the solid of the nut has them, so a pin through the nut must stay free
    zc, r = M.Z0 + M.XS_DZ, 38 / math.sqrt(8)
    a = solids["x_nut"].bounding_box()[0]
    b = solids["x_nut_block"]
    x1 = b.bounding_box()[3]
    for s in (-1, 1):
        P = M.Part("pin")
        P.cyl([x1 - 12, C.XS_Y - r, zc + s * r], [1, 0, 0], 5.0, 24)
        assert (F.solid(P) ^ solids["x_nut"]).volume() < 1e-3
        assert (F.solid(P) ^ b).volume() == pytest.approx(math.pi / 4 * (25 - H.CORE["M5"] ** 2) * 12, rel=0.05)
    assert a <= x1
    hs = H.nut_foot(C, 20.0 + M.PARTS["turret"]["tip_r"])
    assert len(hs) == 4
    for h in hs:
        assert (pin(h, M.Y_XB, M.Y_XB + M.T_FOOT, M.Z0) ^ solids["turret_foot"]).volume() < 1e-3
        assert (pin(h, M.Y_XB - 8, M.Y_XB, M.Z0) ^ b).volume() == pytest.approx(ring(h, 8), rel=0.05)


def test_edges():
    # Reference: shop rule, a screw hole stands at least 1 d from the edge of its plate (common rule of thumb, no standard found)
    for h in H.saddle(C):
        right = 270.0 if h.z >= 62 else M.SAD_X[1]
        d = NOMINAL[h.thread]
        assert h.x - M.SAD_X[0] >= d and right - h.x >= d and h.z - M.SAD_DZ[0] >= d, h


def test_both_ends_of_the_z_travel():
    # No outside reference: regression, overlap of the solids. Carriages, nut and its block against bearing blocks, motor and brackets
    for z in C.Z_RANGE:
        s = {n: F.solid(P) for n, P, *_ in C.mounts(z, 100.0)}
        fixed = [n for n in s if n.startswith(("z_fixed", "z_float", "z_shim", "z_guard", "z_motor", "z_coupling", "z_lock"))]
        assert len(fixed) == 9
        for a in fixed:
            for b in s:
                if b.startswith(("zblock", "z_nut")):
                    assert (s[a] ^ s[b]).volume() < 1e-3, (a, b, z)
        assert C.Z_FAR - (z + M.SAD_DZ[1]) >= 2.0


def test_hole_check_finds_a_wrong_hole():
    """The comparison of design/hole_check.py, without SolidCraft.
    Reference: closed form, the list itself: a hole that is left out, moved by 0.05 mm, drilled too wide or not sunk deep enough is named, nothing else."""
    from design import hole_check as K
    h = [H.Hole(10.0, 20.0, "M5", "pass", "a", "top", 6.0), H.Hole(30.0, 20.0, "M6", "tap", "b"), H.Hole(50.0, 20.0, "M4", "tap", "c")]
    hole = lambda x, d, sink=None: {"center": [x, -96.0, 120.0], "axis": [0.0, -1.0, 0.0], "diameter": d} | ({"counterbore": {"diameter": 10.0, "depth": sink}} if sink else {})
    good = [hole(10.0, 5.5, 6.0), hole(30.0, 5.0), hole(50.0, 3.3)]
    assert K.missing(h, good, 100.0) == []
    for i, wrong in ((0, hole(10.0, 5.5, 5.0)), (1, hole(30.05, 5.0)), (2, hole(50.0, 4.0))):
        assert [q for q, _ in K.missing(h, good[:i] + [wrong] + good[i + 1:], 100.0)] == [h[i]]
    assert [q for q, _ in K.missing(h, good[1:], 100.0)] == [h[0]]
