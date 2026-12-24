"""Place for a milling head (R16)."""
import json

import pytest

pytest.importorskip("gmsh")
from design import concept as C  # noqa: E402
from design import milling as F  # noqa: E402
from intuilathe.params import ROOT  # noqa: E402
from turret.model import FOOT_BOLTS  # noqa: E402


def test_reach():
    # Reference: geometry by hand: tip X -35 to 65 plus 90 to the turret axis, less 95 to the end of the cutter = -40 to 60;
    # tool plane up to 335 plus 10, less the jaws at 74.5 = 270.5; near the chuck 5 mm of room plus the radius 26
    r = F.reach()
    assert r["x_mm"] == [-40.0, 60.0]
    assert r["z_from_jaws_mm"] == [31.0, 270.5]


def test_plate_takes_the_threads_of_the_turret():
    # Reference: ISO 4762, head of an M8 screw is 13 mm wide, so at least 6.5 mm of plate around each; positions are those of the turret's own screws
    x, z = F.P["plate"]["x"], F.P["plate"]["z"]
    assert all(x[0] + 6.5 <= a <= x[1] - 6.5 and z[0] + 6.5 <= b <= z[1] - 6.5 for a, b in FOOT_BOLTS)
    assert x[0] >= C.M.FT_X[0] and x[1] <= C.M.FT_X[1] and z[0] >= C.M.FT_DZ[0] and z[1] <= C.M.FT_DZ[1]


def test_room_is_free():
    # No outside reference: regression on the committed result of `python -m design.milling`
    r = json.loads((ROOT / "design" / "milling.json").read_text())
    assert set(r["overlaps_mm3"]) == set(F.POSES) and not any(r["overlaps_mm3"].values())
    assert r["x_mm"] == F.reach()["x_mm"]
