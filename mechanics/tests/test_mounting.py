"""Mounting rules of the bought guides and screws, and the sand load."""
import math

import numpy as np
import pytest

pytest.importorskip("gmsh")
from design import concept as C  # noqa: E402
from design import mounting as F  # noqa: E402


def test_floor_carries_the_weight_of_the_sand():
    # Reference: statics. Without wall friction floor and boxes carry the columns above them: (section area x length - boxes) x density x g.
    m, _, _ = C.glued_mesh()
    f = F.sand_load(m, C.panels_with_boxes()[0])
    A, B, D, E = (np.array(p) for p in (C.Q.A, C.Q.B, C.Q.C, C.Q.D))
    area = abs(sum(p[0] * q[1] - q[0] * p[1] for p, q in ((A, B), (B, D), (D, E), (E, A)))) / 2
    length = C.M.BED_Z[1] - C.M.BED_Z[0]
    room = area * length - sum(o.area * (b - a) for o, a, b in F.boxes_in_sand())
    assert -(f[:, :3] @ F.UP).sum() == pytest.approx(room * F.RHO * F.G, rel=0.03)              # mesh of 14 mm
    empty = F.sand_load(m, C.panels_with_boxes()[0], boxes=[])
    assert -(empty[:, :3] @ F.UP).sum() == pytest.approx(area * length * F.RHO * F.G, rel=0.01)
    assert abs(f[:, 2]).max() == 0


def test_sand_filling_keeps_the_rails_within_the_makers_tolerance():
    # Reference: HIWIN Linear Guideway Assembly Manual, tables 12.3 and 12.4, HG20 with preload ZA
    m, joints, own = C.glued_mesh()
    _, dx, dy = F.rail_lines(m, own, F.move(m, joints, own, F.sand_load(m, C.panels_with_boxes()[0])))
    p, s = F.errors(dx, dy)
    lim = F.LIMIT["HG20 ZA"]
    assert p < lim["P"] / 2 and s < (C.M.ZR_X[1] - C.M.ZR_X[0]) * lim["K"] * 1e3 / 2       # half is left for milling


def test_screws_find_enough_thread_and_nuts_enough_room():
    # Reference: HIWIN manual p. 25 (thread at least 2 d); HIWIN support units: BK15 and BF15 centre 28, height 48, BK12 centre 25, height 43;
    # Sorotec sheet: SFU2005 flange 44 across the flats, SFU1605 40.
    assert C.S.t + C.RAIL_BAR[1] - 1.0 >= 2 * 5.0                                           # 1 mm milled off the face
    assert C.M.T_SADDLE >= 2 * 4.0
    assert C.ZS_Y - C.M.Y_FACE == 28 + C.Z_SHIM and C.XS_Y - C.M.Y_SAD == 25
    assert C.ZS_Y - 22 > C.M.Y_FACE and C.ZS_Y + 22 <= C.M.Y_SAD
    assert C.XS_Y - 20 > C.M.Y_SAD and C.XS_Y + 20 < C.ROOF_Y
    for z0, z1, pitch, lo, hi in ((*C.M.ZR_Z, 60, 7, 53), (*C.M.XR_X, 60, 6, 54)):          # rail ends, HGR20R and HGR15R
        n = math.floor((z1 - z0 - 2 * lo) / pitch)
        assert lo <= (z1 - z0 - n * pitch) / 2 <= hi
