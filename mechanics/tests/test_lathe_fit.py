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
        assert all(g[0] >= (1.5 if g[1].startswith("turret_cable") and g[2].startswith("cable_turret") else 1.9) for g in q["least_gaps_mm"]), pose      # a loop beside its own fixed end: soft on soft
        assert q["hose_beside_cables_mm"] >= 0.5, pose            # one row out of one clamp, rolling together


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


def test_every_cut_lies_inside_the_travel():
    # Reference: turret/reach.py: where the slides stand for the 17 cuts of params/jobs.yaml
    for q in json.loads((ROOT / "turret" / "reach.json").read_text())["cuts"]:
        assert C.X_TIP[0] <= q["x_tip_slide"] <= C.X_TIP[1], q["cut"]
        assert C.Z_RANGE[0] <= q["z_plane"] <= C.Z_RANGE[1], q["cut"]


def test_every_tool_on_a_bore_reaches_its_smallest_hole():
    # Reference: geometry: a drill stands on the axis; a bar of offset f in a hole of its smallest diameter d (params/tools.yaml, read) has its tip
    # at d / 2, and pulls back 0.5 mm towards the axis (assumed)
    from turret import model as T
    tools = load("tools")
    for q in [*tools["tools"], *tools["swaps"]]:
        if q["kind"] in T.OUTSIDE:
            continue
        x = 0.0 if q["kind"] in ("drill", "centre") else q["min_bore"] / 2 - 0.5
        assert x + T.D["bore_r"] - q.get("f", 0.0) - T.P["tip_r"] >= C.X_TIP[0], q["name"]


def test_one_x_travel_everywhere():
    # No outside reference: the slide, the cables and the machine model must use the same numbers
    assert tuple(load("turret")["cables"]["tip_x"]) == C.X_TIP == (C.M.X_BORE, C.M.X_BACK)


def test_x_motor_clears_the_right_wall():
    # Reference: geometry of design/concept.py: the motor ends 30 mm behind its axis, the wall is 2 mm thick and begins at the end of the bed
    from design import enclosure as E
    walls = [p for p in E.scene("tailstock") if p[0] == "wall_right"]
    assert walls and C.Z_RANGE[1] + C.X_MOTOR_DZ + 30 <= C.M.BED_Z[1] - 2


def test_x_bellows_folds_as_far_as_assumed():
    # Reference: none for the ratio of 8 (assumed); the lengths follow from the travel
    long, short = C.x_bellows_room()
    assert long - short == pytest.approx(C.X_TIP[1] - C.X_TIP[0]) and long / short < C.FOLD


def test_scanner_head_is_turned_not_mirrored():
    # Reference: IntuiLATHE issue 80, corners of the electronics box in the scanner's own frame (from the CAD of IntuiSCAN): X 196.8 to 227.2,
    # Y -21.2 to 44.2, Z -90.9 to 24.5. A rigid body can only be turned, so the matrix scanner -> machine must have determinant +1
    A = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]])
    assert round(np.linalg.det(A)) == 1
    c = np.array([[196.8, -21.2, -90.9], [227.2, 44.2, 24.5]]) @ A.T
    box = np.array(load("scanner_head")["boxes"]["scan_box"])
    assert box[:, :2] == pytest.approx(np.sort(c, axis=0)[:, :2])
    assert box[:, 2] == pytest.approx(np.sort(c, axis=0)[:, 2], abs=0.05)       # envelope: the lid's screws stand out 5.4 mm at one end
    rx, tx = (np.mean(load("scanner_head")["boxes"][k], axis=0)[0] for k in ("scan_rx", "scan_tx"))
    assert rx > 0 > tx                                                        # receiver on the side of the scanner post
    assert all(E.POCKET["x"][0] < q[0] < E.POCKET["x"][1] for q in load("scanner_head")["boxes"]["scan_rx"])


def test_rounded_corner_is_an_arc_of_the_given_radius():
    # Reference: geometry: a 90 degree corner rounded with r touches both legs r before the corner; its points lie r from the centre
    from design.scan_head import room, rounded
    path = [[(0, 0, 0), 0], [(100, 0, 0), 30], [(100, 80, 0), 0]]
    q = rounded(path)[1:-1]
    assert np.hypot(*(q[:, :2] - (70, 30)).T) == pytest.approx(np.full(len(q), 30.0))
    assert q[0] == pytest.approx((70, 0, 0)) and q[-1] == pytest.approx((100, 30, 0))
    assert room(path) == pytest.approx([70, 50])


def test_scanner_cables_have_room_for_their_bends():
    # Reference for the USB cable: LAPP UNITRONIC FD CP (TP) plus product information, 0030962: 4.7 mm, 4 x d fixed. The others: no outside reference, 5 x d is the design value of IntuiSCAN and of the turret's cables
    from design.scan_head import room
    for n, c in load("scanner_head")["cables"].items():
        assert min(room(c["path"])) >= -0.01, n
        assert all(r >= 4.98 / 5 * c.get("fixed_bend", 5) * c["d"] for _, r in c["path"][1:-1]), n


def test_usb_cable_is_the_makers():
    # Reference: as above
    c = load("scanner_head")["cables"]["scan_cable_usb"]
    assert (c["d"], c["fixed_bend"]) == (4.7, 4)
    # one size in both files: the runs on the slide and the chain
    k = load("coolant")["cables"]
    assert (c["d"], load("scanner_head")["cables"]["scan_cable_chain"]["d"]) == (k["scanner data"]["d"], k["scanner supply"]["d"])


def test_one_chuck_everywhere():
    # Reference: Paulimot 4031 as read in params/spindle.yaml: body 55, with jaws 74.5 (issue 115)
    from intuilathe.units import chuck_face_z
    a, b = load("components")["chuck"], load("spindle")["chuck"]
    assert chuck_face_z() == b["total"] == 74.5 and a["l"] == b["body"] and a["d"] == b["d"]
    # and the tool plane still comes to 3 mm in front of its jaws, as job J4 asks (params/jobs.yaml through turret/reach.py)
    assert C.Z_RANGE[0] <= chuck_face_z() + 3.0


def test_two_scans_cover_a_part_as_long_as_reach_and_grip():
    # Reference: geometry. Held by g, a part of length T shows g to g + reach; turned around, T - g - reach to T - g. Nothing is hidden only
    # if each scan reaches the free end, T <= g + reach: the end that was in the jaws is the free end of the other scan
    reach, g = C.Z_RANGE[1] - C.M.BEAM_D - C.JAWS, 20.0
    seen = lambda T, z: g <= z <= g + reach or T - g - reach <= z <= T - g
    whole = lambda T: all(seen(T, z) for z in np.linspace(0, T, 401))
    assert reach == pytest.approx(151.5)
    assert whole(171.0) and not whole(173.0)


def test_scanner_in_front_sees_a_200_mm_part_in_one_scan():
    # Reference: geometry. The beam runs from the jaws to the far end of the slide's travel less its lead on the tools; requirement R12 asks for the whole
    # 200 mm part. Tool lengths: params/tools.yaml, read from the makers
    from design import scan_head as S
    from tools import model as X
    from turret import model as T
    lead = C.M.BEAM_D - C.M.SCAN_SHIFT
    assert C.Z_RANGE[1] - lead - C.JAWS >= C.M.WORK_L + 1.0 and C.CLAIMS["R12"]["ok"]
    assert C.Z_RANGE[0] <= C.JAWS + lead == pytest.approx(C.M.plane("scan_long_start"))          # from the jaws on without moving the scanner
    front = max(load("scanner_head")["boxes"][n][1][2] for n in ("scan_rx", "scan_box")) - lead          # nearest point of the scanner, from the tool plane
    assert -S.LONG_TIP - T.P["lift"] - front >= 2.49                                  # shorter tools stand in front of it, even if the disc lifts
    ids = [q["id"] for q in X.every_tool()]
    assert {i for i in ids if -T.tip(i)[1] > S.LONG_TIP} == {i for i in ids if X.tool(i)["kind"] in ("drill", "stop")}
    assert {X.tool(i)["t"] for i in ids if X.tool(i)["kind"] == "drill"} == {6}          # one drill at a time
    # The bar stop stands in the place before the drill's: the turret turns to one position where both pass, so nothing comes out. The stop is a bar 13 wide at the rim: circle against rectangles as below
    long = [T.station("is-stop") + 1, T.STATIONS.index(6) + 1]
    k, out = S.turn_for_scan(long)
    assert out == [] and S.turn_for_scan(long[1:]) == (k, [])
    assert S.spot_air(C.M, C.X_TIP[1] + T.P["tip_r"], T.P["tip_r"] - 6.5, (long[0] - k) % 8) - 6.5 * math.sqrt(2) > 8.0


def test_long_tools_pass_beside_the_scanner_on_three_places_of_the_disc():
    # Reference: geometry, circle against rectangles in X-Y. The bore circle and the 45 deg steps are the turret's, the housings IntuiSCAN's; 8 mm is our choice
    from design import scan_head as S
    from turret import model as T
    xa = C.X_TIP[1] + T.P["tip_r"]
    air = {k: S.spot_air(C.M, xa, T.D["bore_r"], k) - S.LONG_D / 2 for k in range(8)}
    assert {k for k, a in air.items() if a >= 8.0} == set(S.LONG_SPOTS)
    best = sorted(S.LONG_SPOTS, key=lambda k: -air[k])
    assert best == list(S.LONG_SPOTS)


def test_turret_turns_before_a_tool_comes_out():
    # Reference: exhaustive search over the eight positions, written apart from the rule
    from itertools import combinations
    from design import scan_head as S
    for n in range(1, 5):
        for long in combinations((2, 4, 6, 8), n):                                  # the stations with bores
            k, out = S.turn_for_scan(long)
            most = max(sum((i - q) % 8 in S.LONG_SPOTS for i in long) for q in range(1, 9))
            assert len(long) - len(out) == most
            assert all((i - k) % 8 in S.LONG_SPOTS for i in long if i not in out)
    assert S.turn_for_scan([6]) == (4, []) and S.turn_for_scan([2, 6])[1] == [] and len(S.turn_for_scan([6, 8])[1]) == 1 and S.turn_for_scan([]) == (None, [])


def test_cable_loops_keep_their_length_when_the_scanner_is_pushed():
    # Reference: geometry of a U-shaped loop: one end moves by s, the bend by s / 2, so one leg grows by what the other loses
    from design import scan_head as S
    for n in S.ROLLS:
        c = load("scanner_head")["cables"][n]
        L = [float(np.linalg.norm(np.diff(S.rounded(S.moved(n, c["path"], s)), axis=0), axis=1).sum()) for s in (0.0, C.M.SCAN_SHIFT)]
        assert L[0] == pytest.approx(L[1], abs=0.01)
        assert min(S.room(S.moved(n, c["path"], C.M.SCAN_SHIFT))) >= -1e-6


def test_scanner_stays_in_front_of_the_longest_drill():
    # Reference: turret/README.md, longest bar 90 mm in front of the disc, which lifts to turn
    from turret import model as T
    tip = T.D["z"][0] - T.P["lift"] - C.BAR_L
    Q = load("scanner_head")["boxes"]
    assert all(tip - (Q[n][1][2] - C.M.BEAM_D) >= 2.99 for n in ("scan_rx", "scan_box"))


def test_turret_swings_where_the_slide_stands():
    # Reference: definition: the swept ring is compared with a scene, so both must stand at the same tool plane
    assert all(z0 == C.M.plane(pose) for pose, z0 in C.SWING.values())
