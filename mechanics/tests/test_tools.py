"""The standard tool set against the insert, holder and thread standards and the turret's limits."""
import math

import pytest
from shapely.geometry import Point, Polygon

from intuilathe.params import load
from tools.library import library
from tools.model import INSERTS, every_tool, rhombic, thread_outline, tool

T = {q["t"]: q for q in load("tools")["tools"]}
BARS = [q for q in every_tool() if q["kind"] == "threading_in"]
# ISO 724 / ISO 965-1: coarse thread, pitch, drill (ISO 2306), upper limit of the 6H minor diameter
COARSE = {3: (0.5, 2.5, 2.599), 4: (0.7, 3.3, 3.422), 5: (0.8, 4.2, 4.334), 6: (1.0, 5.0, 5.153), 8: (1.25, 6.8, 6.912), 10: (1.5, 8.5, 8.676), 12: (1.75, 10.2, 10.441)}


@pytest.mark.parametrize("code", sorted({q["insert"] for q in T.values() if q.get("insert") in INSERTS}))
def test_insert_sizes_follow_the_code(code):
    # Reference: ISO 1832 designation: letter 1 shape (C 80 deg, D 55 deg), letter 2 clearance (C 7 deg),
    # digits: edge length (whole mm), thickness (02 = 2.38, T3 = 3.97), corner radius in 0.1 mm
    e, ic, s, r, _ = INSERTS[code]
    assert e == {"C": 80, "D": 55}[code[0]] and code[1] == "C"
    assert int(ic / math.sin(math.radians(e))) == int(code[4:6])
    assert s == {"02": 2.38, "T3": 3.97}[code[6:8]]
    assert r == int(code[8:10]) / 10


@pytest.mark.parametrize("t", [1])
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


@pytest.mark.parametrize("q", BARS, ids=lambda q: q["id"])
def test_thread_bars_clear_their_smallest_bore(q):
    # Reference: closed form, as above; smallest bores read from the maker's list
    R, d, (n0, n1) = q["min_bore"] / 2, q["edge_z"], q["neck"]
    assert math.hypot(R - d * math.tan(math.radians(q["relief"])), d) < R
    assert abs(R - (n0 + n1) / 2) + (n1 - n0) / 2 < R
    assert q["neck"][0] > 0.5413 * q["pitch"][1]                  # the tooth stands clear of the neck by a full thread height
    assert q["tooth"] > 0.5413 * q["pitch"][1]                    # ISO 68-1: internal thread height 5/8 H = 0.5413 P


def test_large_thread_bar_clears_its_smallest_bore():
    # Reference: closed form; smallest bore 16 mm read on the seller's page
    q = tool("is-thread-m20")
    R, a = q["min_bore"] / 2, math.radians(q["tilt"])
    pts = [(-y, -x - q["edge_x"]) for x, y in thread_outline(q)[0]]
    far = max(x for x, _ in pts) - 0.73 * 1.2                    # 60 deg corner rounded with 1.2: r (2 cos 30 - 1) shorter along its side
    lean = q["insert_s"] * math.tan(math.radians(q["relief"]))    # the sides lean inwards from the edge down
    for top, bottom in ((0.0, lean), (far, far - lean)):
        for x, z in ((top, 0.0), (bottom, -q["insert_s"])):
            assert math.hypot(R - (x * math.cos(a) - z * math.sin(a)), x * math.sin(a) + z * math.cos(a)) <= R
    assert abs(R - q["f"]) + q["d_neck"] / 2 < R
    for D, P in ((20, 2.5), (24, 3.0)):
        assert D - 1.082532 * P > q["min_bore"] and q["pitch"][0] <= P <= q["pitch"][1]


@pytest.mark.parametrize("D", COARSE)
def test_inside_threads_from_m3(D):
    # Reference: ISO 724 minor diameter D - 1.0825 P, ISO 965-1 6H upper limit, ISO 2306 tapping drills
    P, drill, d1_max = COARSE[D]
    assert D - 1.082532 * P < drill < d1_max
    assert drill in [q["d"] for q in every_tool() if q["kind"] == "drill"]
    assert [q["id"] for q in BARS if q["min_bore"] <= drill and q["pitch"][0] <= P <= q["pitch"][1]]


def test_outside_threads_from_m2():
    # Reference: ISO 261 coarse pitches: M2 0.4, M2.5 0.45, M3 0.5, M24 3.0
    out = [q for q in every_tool() if q["kind"] == "threading"]
    for P in (0.4, 0.45, 0.5, 3.0):
        assert any(q["pitch"][0] <= P <= q["pitch"][1] for q in out)


def test_drills_follow_din_1897():
    # Reference: DIN 1897 l1/l2 as listed by ZPS-FN (2.6: a dealer's size table, 7.8: Hoffmann); the upper three are also in IntuiCAM's table from the standard
    table = {2.0: (38, 12), 2.3: (40, 13), 2.6: (43, 14), 7.5: (74, 34), 7.8: (79, 37), 2.5: (43, 14), 3.3: (49, 18), 4.2: (55, 22), 5.0: (62, 26), 6.8: (74, 34), 8.5: (79, 37), 10.2: (89, 43)}
    assert {q["d"]: (q["total_l"], q["flute_l"]) for q in every_tool() if q["kind"] == "drill" and "hole" not in q} == table


def test_spotting_drill_breaks_the_edge_of_every_drilled_hole():
    # Reference: closed form: a 90 deg point is as deep as its radius; its mouth must be wider than the largest drill of the set that is not bored out
    q = tool("is-spot")
    assert q["point"] == 90 and 2 * q["hole"] < q["d"]
    assert 2 * q["hole"] > max(d["d"] for d in every_tool() if d["kind"] == "drill" and d["d"] < 10)


def test_centre_drills_for_shafts_of_the_tailstock():
    # Reference: DIN 333 form A as two dealers list it (pilot, shank, length: 1.6 x 4 x 35.5 and 3.15 x 8 x 50); centre holes A1.6/3.35 x 2.9 and A3.15/6.7 x 5.9 of IS 2473:1975 cl. 2.1
    sizes = {q["d_pilot"]: (q["d_shank"], q["total_l"], *q["hole"]) for q in every_tool() if q["kind"] == "centre"}
    assert sizes == {1.6: (4, 35.5, 3.35, 2.9), 3.15: (8, 50, 6.7, 5.9)}
    for q in (tool("is-centre"), tool("is-centre-1.6")):
        assert q["hole"][0] < q["d_shank"]
        # clamped over at least 2.5 shank diameters (our own rule), the drill's other end not counted
        far = q["pilot_l"] + (q["d_shank"] - q["d_pilot"]) / 2 / math.tan(math.radians(30)) + q["d_pilot"] / 2 / math.tan(math.radians(59))
        assert q["total_l"] - q["out"] - far >= 2.5 * q["d_shank"]
    assert tool("is-centre-1.6")["hole"][0] + 1 < 6 < tool("is-centre")["hole"][0] + 1        # the thinnest shaft for the tailstock is 6 mm (tailstock/README.md)


def test_groove_bar_makes_circlip_grooves():
    # Reference: DIN 472 (values as in dealers' tables): ring for a bore of 16: groove 16.8 wide across, 1.1 long; for a bore of 68: 71 and 2.65
    q = tool("is-groove-in")
    R, d, (n0, n1) = q["min_bore"] / 2, q["edge_z"], q["neck"]
    for bore, groove, length in ((16, 16.8, 1.1), (68, 71.0, 2.65)):
        assert q["min_bore"] <= bore and (groove - bore) / 2 <= q["tooth"] < n0 and q["width"] <= length
    assert math.hypot(R - d * math.tan(math.radians(q["relief"])), d) < R          # closed form, as for the thread bars
    assert abs(R - (n0 + n1) / 2) + (n1 - n0) / 2 < R


def test_neutral_holder():
    # Reference: ISO 5608 holder code: third letter N = style with 62.5 deg (unverified in the standard, read on the maker's page), fifth letter N = no hand; ISO 3002-1: minor cutting edge angle = 180 - major - included, here the same on both sides
    q = tool("is-neutral")
    assert q["holder"][1] == q["insert"][0] and q["holder"][2] == "N" and q["holder"][4] == "N" and q["insert"] == T[1]["insert"]
    assert 180 - q["kapr"] - INSERTS[q["insert"]][0] == q["kapr"] and q["f"] == q["b"] / 2


def test_why_there_is_no_longer_blade():
    from tools import long_blade as L
    # Reference: Kienzle by hand, C45, 2.2 wide, 0.07 per turn: 1500 x 2.2 x 0.07^0.78 = 414.7 N; 6.13 Nm turn that at D 29.6
    assert L.largest_bar(1500, 0.22, 2.2, 0.07) == pytest.approx(2000 * 6.13 / 414.7, rel=2e-3)
    # Reference: beam theory by hand: 3 x 206000 x (26 x 1.6^3 / 12) / 34^3 = 139.5 N/mm
    assert L.sideways(1.6, 26, 34) == pytest.approx(139.5, rel=2e-3)
    # Reference: Timoshenko and Gere, narrow cantilever with a load at its end: 4.013 sqrt(E I G J) / l^2 = 7860 N
    assert L.tips_over_at(1.6, 26, 34) == pytest.approx(7860, rel=2e-3)


def test_thick_bar_comes_off_without_a_longer_blade():
    from tools import long_blade as L
    # Reference: closed form. A blade 14 deep all round leaves D - 28; the saw cuts an area, so the share goes with the square: (30 / 58)^2 = 0.2675
    assert L.web(58) == (30, pytest.approx(0.2675, abs=1e-4)) and L.web(28) == (0, 0)
    # Reference: closed form: tip on radius 90, disc of radius 73, 14 deep: 3 mm between disc and bar, whatever the bar
    assert L.groove_room() == pytest.approx(90 - 73 - 14)
    # Reference: by hand: 39 GBP x 1.15; (60 / 100 + 30) min at 45 EUR/h x 1.18
    assert L.price() == {"blade": pytest.approx(44.85), "holder": pytest.approx(27.08, abs=0.01)}
    # Reference: Paulimot 4031 data sheet: 22 mm through the chuck. Bar that T3 cannot part cannot be fed through it either
    assert load("spindle")["chuck"]["bore"] < 2 * T[3]["reach"]


def test_everything_fits_the_turret():
    # Reference: none outside the project; regression test on the turret's interface (tools.yaml holding):
    # outside tools 64 mm from the tip, bars and chuck 90 mm out of the disc, nut 28 mm
    h = load("tools")["holding"]
    stations = load("tools")["stations"]
    assert len(stations) == 8 and sorted(t for t in stations if t) == sorted(T)
    for i, t in enumerate(stations):
        assert t is None or ("b" in T[t]) == (i % 2 == 0)                    # outside tools on the radial stations
    for t in (1, 3, 4):
        assert T[t]["sold_l"] >= h["outside"]["cut_to"] and h["outside"]["cut_to"] - T[t]["head_l"] >= 28
    for q in every_tool():
        assert q.get("out", 0) + (h["chuck"]["nose_l"] if q["kind"] == "drill" else h["sleeve"]["collar_l"]) <= 90
    # Reference: closed form. At the work a tool's tip stands on the spindle axis (M2: 0.75 mm above it), the bore beside it 45 deg
    # further on the disc. The jaws sweep the chuck's radius, so a chuck beside T4 must fit into what is left, and nothing
    # wider than a sleeve may stand beside T1 or T3, which go to the axis.
    turret, swept = load("turret"), load("components")["chuck"]["d"] / 2
    def room(x):
        r, c = turret["disc"]["bore_r"], math.sqrt(0.5)
        return math.hypot(turret["tip_r"] + x - r * c, r * c) - swept
    assert h["chuck"]["nut_d"] / 2 < room(0.75) and h["chuck"]["body_d"] / 2 < room(0.75)
    assert room(-0.4) < h["chuck"]["nut_d"] / 2 and h["sleeve"]["collar_d"] / 2 < room(-0.4)
    for i in (stations.index(1), stations.index(3)):
        assert 6 not in (stations[i - 1], stations[(i + 1) % 8])
    for t in (5, 7, 8):
        assert T[t].get("d", T[t].get("d_shank")) == h["sleeve"]["bore"]
        assert T[t].get("total_l", T[t].get("sold_l")) >= T[t]["out"] + h["sleeve"]["collar_l"] + 20


def test_library_plan_holds_the_insert_behind_the_edges():
    # Reference: ISO 3002-1: minor cutting edge angle = 180 - major - included; and closed form for the plan:
    # last row is the plain shank b wide ending at the cut length
    pts = rhombic("CCMT09T304", 95)[0]
    assert math.degrees(math.atan2(pts[0][1] - pts[1][1], pts[1][0] - pts[0][0])) == pytest.approx(5)
    lib = {t["number"]: t["kind"] for t in library()["tools"]}
    for t in (1, 3, 4):
        s, lo, hi = lib[t]["body"]["plan"][-1]
        assert hi - lo == pytest.approx(12) and s == pytest.approx(64, abs=0.45)
    assert Polygon(pts).contains(Point(4, -4))
    assert tool(7)["f"] == lib[7]["body"]["f"]


def test_library_puts_every_tool_in_its_station():
    # Reference: params/tools.yaml `stations` (order round the disc) and each swap part's place `t`
    lib = library()
    place = {a["tool"]: a["pocket"] for a in lib["stations"]}
    assert set(place) == {t["number"] for t in lib["tools"]}
    assert [place[t] for t in (3, 7, 1, 5, 6, 4, 8)] == [1, 2, 3, 4, 6, 7, 8]
    for q in load("tools")["swaps"]:
        if q["kind"] == "stop":
            assert q["num"] not in place
            continue
        assert place[q["num"]] == (place[q["t"]] if q["t"] in T else 5)        # what replaces no tool stands in the free place


def test_bar_stop_stands_where_the_programs_count_on_it():
    # Reference: IntuiCAM crates/intuicam-tooling/src/machine.rs, intui_bar_stop(): tool 9 in station 5, face 46 mm in front of the tool plane, radius 6.5, 6.5 from the bar's end, bar 64 long
    from turret import model as M
    q, h = tool("is-stop"), load("tools")["holding"]
    assert (q["num"], M.station("is-stop") + 1) == (9, 5)
    assert M.tip(1)[1] - M.tip("is-stop")[1] == 46.0 and h["stop_screw"]["head_d"] / 2 == 6.5 and h["outside"]["cut_to"] == 64
    # Reference: ISO 4762 / ISO 4032: length without the head; closed form: nut, bar and head leave thread to set the stop by both ways, and the screw ends outside the disc
    s = h["stop_screw"]
    front = q["f"] - q["b"]
    assert front - s["head_h"] - h["stop_nut"]["h"] > 10 and s["head_h"] + s["l"] > q["f"]
    assert load("turret")["tip_r"] - s["head_d"] > load("turret")["disc"]["d"] / 2
