"""The finished turret in the lathe: overlaps, screws of the X blocks, tailstock centre, cables."""
import json
import math

import numpy as np
import pytest

pytest.importorskip("gmsh")
from design import concept as C  # noqa: E402
from design import enclosure as E  # noqa: E402
from intuilathe.params import ROOT, load  # noqa: E402


def test_committed_check_is_clear_in_every_position():
    # No outside reference: regression on the committed result of `python -m design.fit`
    r = json.loads((ROOT / "design" / "fit.json").read_text())
    assert set(r) == set(E.POSES)
    for pose, q in r.items():
        assert q["overlaps_mm3"] == [], pose
        assert all(g[0] >= 1.9 for g in q["least_gaps_mm"]), pose


def test_swept_ring_of_a_box():
    # Reference: geometry: a box from radius 10 to 20, 6 wide, sweeps to the radius of its outer corner, sqrt(20^2 + 3^2)
    pytest.importorskip("manifold3d")
    import manifold3d as m3
    from design.fit import envelope, swept
    q = m3.Manifold.cube((10, 6, 4)).translate((10, -3, 0)).to_mesh()
    z, r = envelope(np.asarray(q.vert_properties, float)[:, :3], np.asarray(q.tri_verts))
    assert r == pytest.approx(np.full(len(r), math.hypot(20, 3)), rel=1e-6) and (z[0], z[-1]) == (0, 4)
    assert swept(z, r).volume() == pytest.approx(math.pi * (20 ** 2 + 3 ** 2) * 4, rel=0.001)


def test_envelope_of_a_leaning_edge():
    # Reference: geometry: a cone of radius 0 to 10 over height 10 has the radius z at the top of each slice
    pytest.importorskip("manifold3d")
    import manifold3d as m3
    from design.fit import envelope
    q = m3.Manifold.cylinder(10, 0.0, 10.0, quality=360).to_mesh()
    z, r = envelope(np.asarray(q.vert_properties, float)[:, :3], np.asarray(q.tri_verts))
    assert r == pytest.approx(z[1:], abs=1e-3)


def test_every_screw_of_the_x_blocks_has_a_plate_above_it():
    # Reference: HIWIN HG table 3.6, HGH15CA: threads M4, 26 mm apart across and along the rail (B and C); block 61.4 long, 39.4 of it steel (L, L1)
    M = C.M
    xs = sorted({round(x, 6) for x, _ in C.block_screws(0.0, 0.0)})
    assert xs == pytest.approx([-58, -32, 32, 58])
    edge = M.FT_X[1] + M.EAR[0]
    assert edge - xs[-1] >= 1.5 * 4.0                              # edge distance 1.5 d at least (EN 1993-1-8 table 3.3 asks 1.2 d0)
    assert edge <= M.XB_X[1] + 39.4 / 2                            # not beyond the steel of the block
    assert M.Y_XB + M.EAR[1] < C.ROOF_Y                            # the lip lies above the ears
    assert M.BLOCK_15 == 61.4


def test_centre_leaves_room_for_the_tool():
    # Reference: turret/reach.py, 17 cuts of params/jobs.yaml: at 13 mm T1 touches the quill, at 20 it clears
    M = C.M
    work_end = load("components")["chuck"]["l"] + load("components")["chuck"]["jaws"] + M.WORK_L
    assert M.TS_WORK[0] - 23 - work_end == pytest.approx(load("components")["tailstock"]["centre_out"])


def test_cables_stay_clear_of_the_x_motor():
    # Reference: the motor's envelope in design/concept.py: it begins 165 mm behind the tool plane (issue 64)
    cb = load("turret")["cables"]
    for a, b in zip(cb["start"], cb["end"]):
        assert a[2] == b[2]                                        # the U rolls in one plane
        assert max(a[2], b[2]) + cb["od"] / 2 < C.X_MOTOR_DZ - 30
