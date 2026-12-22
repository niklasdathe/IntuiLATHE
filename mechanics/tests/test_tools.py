"""The standard tool set against the insert, holder and thread standards and the turret's limits."""
import math

import pytest
from shapely.geometry import Point, Polygon

from intuilathe.params import load
from tools.library import library
from tools.model import INSERTS, neck_d, rhombic, tool

T = {q["t"]: q for q in load("tools")["tools"]}


@pytest.mark.parametrize("code", sorted({q["insert"] for q in T.values() if q.get("insert") in INSERTS}))
def test_insert_sizes_follow_the_code(code):
    # Reference: ISO 1832 designation: letter 1 shape (C 80 deg, D 55 deg), letter 2 clearance (C 7 deg),
    # digits: edge length (whole mm), thickness (02 = 2.38, T3 = 3.97), corner radius in 0.1 mm
    e, ic, s, r, _ = INSERTS[code]
    assert e == {"C": 80, "D": 55}[code[0]] and code[1] == "C"
    assert int(ic / math.sin(math.radians(e))) == int(code[4:6])
    assert s == {"02": 2.38, "T3": 3.97}[code[6:8]]
    assert r == int(code[8:10]) / 10


@pytest.mark.parametrize("t", [1, 2])
def test_shank_and_length_follow_the_holder_code(t):
    # Reference: ISO 5608: digits after the hand letter are shank height and width, letter F = 80 mm long
    q = T[t]
    assert q["holder"][5:9] == f"{q['h']}{q['b']}"
    assert q["holder"][9] == "F" and q["sold_l"] == 80
    assert q["holder"][10:12] == q["insert"][4:6]          # same edge length
    assert q["holder"][1] == q["insert"][0] and q["holder"][3] == q["insert"][1]


def test_boring_insert_clears_the_smallest_bore():
    # Reference: closed form: with the tip on the wall of a bore of radius R, a flank leaning back by
    # a stays inside to a depth d while (R - d tan a)^2 + d^2 <= R^2
    q = T[7]
    _, _, s, _, _ = INSERTS[q["insert"]]
    R, a, tilt = q["min_bore"] / 2, math.radians(7), math.radians(q["tilt"])
    x, z = s * math.tan(a), -s                                    # lower end of the flank, then tilted
    x, z = x * math.cos(tilt) - z * math.sin(tilt), x * math.sin(tilt) + z * math.cos(tilt)
    assert math.hypot(R - x, z) < R
    # head stub and bar also fit in the bore round the bar's section at the tip
    cx, dh = q["head_c"]
    assert abs(R - cx) + dh / 2 < R
    assert abs(R - q["f"]) + q["d"] / 2 < R


def test_thread_bar_clears_its_smallest_bore():
    # Reference: closed form, as above; smallest bore 8 mm read from the maker's list
    q = T[8]
    R, d, n = q["min_bore"] / 2, 1.8, neck_d(q)
    assert math.hypot(R - d * math.tan(math.radians(q["relief"])), d) < R
    assert abs(R - (q["f"] + q["d"] / 2 - n / 2)) + n / 2 < R


def test_threads_the_set_must_cut():
    # Reference: ISO 724 minor diameters D1 = D - 1.0825 P: M12 10.106, M18x1 16.917; internal thread
    # height 0.5413 P (ISO 68-1); ISO 2306 tapping drill for M12 is 10.2
    q = T[8]
    for D, P, d1 in ((12, 1.75, 10.106), (18, 1.0, 16.917)):
        assert D - 1.082532 * P == pytest.approx(d1, abs=0.001)
        assert q["min_bore"] <= d1 and q["pitch"][0] <= P <= q["pitch"][1]
    assert q["tooth"] > 0.5413 * q["pitch"][1]
    assert T[6]["d"] == 10.2 and T[6]["d"] >= T[7]["min_bore"]


def test_everything_fits_the_turret():
    # Reference: none outside the project; regression test on the turret's interface (tools.yaml holding):
    # outside tools 64 mm from the tip, bars and chuck 90 mm out of the disc, nut 34 mm
    h = load("tools")["holding"]
    assert sorted(load("tools")["stations"]) == list(range(1, 9))
    for i, t in enumerate(load("tools")["stations"]):
        assert ("b" in T[t]) == (i % 2 == 0)                    # outside tools on the radial stations
    for t in (1, 2, 3, 4):
        assert T[t]["sold_l"] >= h["outside"]["cut_to"] and h["outside"]["cut_to"] - T[t]["head_l"] >= 28
    assert T[6]["out"] + h["chuck"]["nose_l"] <= 90 and h["chuck"]["nut_d"] <= 34
    for t in (5, 7, 8):
        assert T[t]["out"] + h["sleeve"]["collar_l"] <= 90
        assert T[t].get("d", T[t].get("d_shank")) == h["sleeve"]["bore"]
        assert T[t].get("total_l", T[t].get("sold_l")) >= T[t]["out"] + h["sleeve"]["collar_l"] + 20


def test_library_plan_holds_the_insert_behind_the_edges():
    # Reference: ISO 3002-1: minor cutting edge angle = 180 - major - included; and closed form for the plan:
    # last row is the plain shank b wide ending at the cut length
    pts = rhombic("CCMT09T304", 95)[0]
    assert math.degrees(math.atan2(pts[0][1] - pts[1][1], pts[1][0] - pts[0][0])) == pytest.approx(5)
    lib = {t["number"]: t["kind"] for t in library()["tools"]}
    for t in (1, 2, 3, 4):
        s, lo, hi = lib[t]["body"]["plan"][-1]
        assert hi - lo == pytest.approx(12) and s == pytest.approx(64, abs=0.45)
    assert Polygon(pts).contains(Point(4, -4))
    assert tool(7)["f"] == lib[7]["body"]["f"]
