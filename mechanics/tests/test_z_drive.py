"""Z motor beside the headstock, coupled straight to the screw."""
import math

import pytest

from design import concept as C
from design import enclosure as E
from design import flat as F

M = C.M
FIXED = ("z_motor", "z_bracket", "z_coupling", "z_guard", "z_fixed", "ramp", "motor_chute")


def test_screw_stiffness():
    # Reference: Hooke's law for a rod, k = E A / L, in series with nut and bearing pair as in ISO 3408-4 (clause unverified).
    # Nut 196 and bearing pair 250 N/um as in design/concept.py, steel 206000 N/mm2, root diameter 17.1 mm of SFU2005
    length = M.Z0 + 80.0 - M.Z_SUPPORT[0]                       # from the bearing to the flange of the nut
    rod = 206e3 * math.pi / 4 * 17.1**2 / length * 1e-3
    assert 1 / (1 / rod + 1 / 196 + 1 / 250) == pytest.approx(M.PARTS["stiffness"]["screw_axial_z"]["k"], rel=0.02)


def test_shafts_meet_inside_the_coupling():
    # No outside reference: regression. Each shaft end sits at least 1.2 times its diameter deep in the coupling, and they do not touch
    parts = {n: F.solid(P).bounding_box() for n, P, *_ in C.mounts(M.Z0, 100.0) if n in ("z_motor", "z_coupling", "z_screw")}
    motor, coupling, screw = (parts[n] for n in ("z_motor", "z_coupling", "z_screw"))
    assert motor[5] - coupling[2] >= 1.2 * 14 and coupling[5] - screw[2] >= 1.2 * 12
    assert screw[2] - motor[5] >= 1.0


@pytest.mark.parametrize("pose", ["chuck", "cut", "master", "scan", "tailstock"])
def test_slide_passes_the_motor(pose):
    # No outside reference: regression, overlap of the solids of the model
    parts = {n: F.solid(P) for n, P, *_ in E.scene(pose) if n in FIXED or n.startswith(("saddle", "apron", "scan_foot", "scan_bridge", "zblock", "z_nut", "headstock", "bellows"))}
    assert set(FIXED) <= set(parts)
    for a in FIXED:
        for b, s in parts.items():
            if b not in FIXED:
                assert (parts[a] ^ s).volume() < 1.0, (a, b)


def test_room_at_the_end_of_travel():
    # No outside reference: regression. Saddle closest to the headstock: 2 mm to the guard of the screw bearing
    assert C.Z_RANGE[0] + M.SAD_DZ[0] - C.Z_GUARD["z"][1] >= 2.0
