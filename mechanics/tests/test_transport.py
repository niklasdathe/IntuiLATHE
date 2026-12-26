"""Transport lock of both slides (design/transport.py)."""
import json
import math

import pytest

pytest.importorskip("gmsh")
from design import concept as C  # noqa: E402
from design import enclosure as E  # noqa: E402
from design import transport as X  # noqa: E402

R = json.loads((X.ROOT / "design" / "transport.json").read_text())


def test_bending():
    # Reference: beam theory, cantilever: 32 F l / (pi d^3) and 64 F l^3 / (3 pi E d^4); 1000 N, 100 mm, d 20 by hand: 127.3 N/mm2, 0.202 mm
    s, w = X.bending(1000.0, 100.0, 20.0)
    assert s == pytest.approx(127.32, rel=1e-3) and w == pytest.approx(0.2021, rel=1e-3)


def test_front_bearing():
    # Reference: statics, moments about the rear bearing: supports 118 mm apart, jaws 94.25 mm in front of the front one
    assert X.front_bearing(118.0) == pytest.approx(118.0 + 94.25)


def test_pull_of_the_slides():
    # Reference: Newton: 11.1 kg on 45 degrees in a drop of g; 29.3 kg braked with 0.8 g (EN 12195-1, unverified)
    x = R["x"]["on_foam"]
    assert x["N"] == pytest.approx(11.1 * 9.81 * math.sin(math.pi / 4) * x["peak_g"], rel=0.01)
    assert R["z"]["truck_N"] == pytest.approx(29.3 * 9.81 * 0.8, rel=0.01) and R["z"]["truck_N"] > R["z"]["friction_alone_N"]


def test_lock_holds():
    # Reference: EN 10025-2, S235 yields at 235 N/mm2 (unverified); SKF 32012 X, C0 122 kN
    x = R["x"]["on_foam"]
    assert R["holds"] and x["bar_MPa"] < 235 / 1.5 and x["share_of_bearing_C0"] < 0.1
    # The committed numbers belong to the committed drop
    fresh = X.results()
    assert {k: R[k] for k in fresh} == json.loads(json.dumps(fresh))


def test_bar_fits():
    # Reference: geometry: the chuck lets a bar of 22 mm pass (maker), the station takes 20 mm; nothing overlaps (design/fit.py)
    assert X.D == X.T.D["bore_d"] < X.SP.K["bore"]
    assert R["overlaps_mm3"] == [] and R["in_chuck_mm"] >= X.JAW_L
    # room to push the bar out of the chuck by hand
    assert C.Z_RANGE[1] - C.M.plane("packed") > R["in_chuck_mm"]


def test_bar_stands_on_the_spindle_axis():
    # Reference: ISO 841: X is measured from the spindle axis, so the station is at X 0
    parts = {p[0]: p for p in E.scene("packed", folded=True)}
    assert "transport_bar" in parts and not {"work", "tool_8", "tool_8_sleeve"} & set(parts)
    assert X.T.D["bore_r"] - X.T.P["tip_r"] == -32.0
    assert "transport_bar" not in {p[0] for p in E.scene("cut")}
