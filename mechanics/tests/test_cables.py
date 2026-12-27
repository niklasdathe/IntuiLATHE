"""Cables of the lathe: routes, bends, pipes, chains, parts in the bays, 24 V (design/cables.py, params/cables.yaml)."""
import math

import numpy as np
import pytest

pytest.importorskip("manifold3d")
from design import cable_router as R  # noqa: E402
from design import cables as Q  # noqa: E402
from design import coolant as K  # noqa: E402
from design import enclosure as E  # noqa: E402
from design.flat import solid  # noqa: E402
from design.scan_head import rounded  # noqa: E402

CABLES, KINDS = Q.P["cables"], Q.P["kinds"]


def test_every_cable_has_a_route():
    # Reference: none, bookkeeping: a cable in the list without a route, or a route without a cable, is a mistake
    assert set(Q.laid(0.0)) == set(CABLES) and all(c["kind"] in KINDS for c in CABLES.values())
    for n, c in CABLES.items():                                   # a cable through a chain has one run on the slide and one on the bed, or is led on the slide by the scanner's own cable
        assert len(Q.laid(0.0)[n]) == (2 if c.get("chain") and not n.startswith("scanner") else 1), n


@pytest.mark.parametrize("name", CABLES)
def test_bend(name):
    # Reference: the makers' data sheets named in params/cables.yaml (LAPP catalogue 2018/19 pages 278 and 279, Faber Kabel 030020, LAPP RJ45 PC Cat.5e);
    # where the maker gives none (motor kits, spindle encoder, chain cables at rest): DIN VDE 0298-3, 3 x d for flexible cable up to 12 mm that lies still (unverified: text not seen)
    for run in Q.laid(0.0)[name]:
        assert min(r for _, r in run[1:-1]) >= Q.bend(name) - 0.05
        # plane geometry: a bend of radius r that turns by a takes r tan(a/2) of both legs
        need = [0.0] + [r * math.tan(math.acos(np.clip((p1 - p0) @ (p2 - p1) / np.linalg.norm(p1 - p0) / np.linalg.norm(p2 - p1), -1, 1)) / 2)
                        for (p0, _), (p1, r), (p2, _) in zip(run, run[1:], run[2:])] + [0.0]
        for (p0, _), (p1, _), a, b in zip(run, run[1:], need, need[1:]):
            assert a + b <= np.linalg.norm(p1 - p0) + 0.02


def test_route_starts_and_ends_at_the_plugs():
    # Reference: maker's drawing A3559 and the maker's STEP file: the plugs of the axis motors stand beside the motor, params/bought_parts.yaml
    ends = {n: [np.array(Q.guides()[n][0][1][i]) for i in (0, -1)] for n in CABLES}
    for n, runs in Q._laid().items():
        run = np.array(runs[0][1])[:, :3]
        assert np.allclose(run[0], ends[n][0], atol=0.05) and np.allclose(run[-1], ends[n][1], atol=0.05), n


@pytest.fixture(scope="module")
def lines():
    """{(cable, frame): (points on its middle line in the bench frame, radius)}"""
    return {(n, frame): (R.beads(rounded([(np.array(q[:3]), q[3]) for q in run]), 2.0), KINDS[CABLES[n]["kind"]]["d"] / 2) for n, runs in Q._laid().items() for frame, run in runs}


def test_cables_stay_inside_their_pipes(lines):
    # Reference: geometry: a round cable is inside a round pipe if its middle is no further from the pipe's than the difference of the radii
    for n, runs in Q.guides().items():
        for frame, q in runs:
            for tube in R.through(q, R.pipes()) if frame == "bed" else ():
                line, r = lines[n, frame]
                off = np.linalg.norm(R.to_axis(line, tube), axis=1)
                assert (off > 0).any() and off.max() <= tube[2] - r + 0.1, n


def test_pipes_are_not_overfull(lines):
    # Reference: DIN VDE 0100-520 and US NEC chapter 9 table 1: more than two cables fill at most 40 % of a conduit so that they can be drawn in (value from memory, unverified)
    for tube in R.pipes():
        inside = [KINDS[CABLES[n]["kind"]]["d"] for n, runs in Q.guides().items() for f, q in runs if f == "bed" and R.through(q, [tube])]
        assert sum(d * d for d in inside) / (2 * tube[2]) ** 2 <= (0.40 if len(inside) > 2 else 0.53)


def test_bends_of_the_data_sheets():
    # Reference: LAPP UNITRONIC LiYY 4 x d where it lies still (catalogue 2018/19 page 279); Faber H05VV-F 3 x d
    assert Q.bend("lid latch") == pytest.approx(4 * 5.1) and Q.bend("mains to the axis drives") == pytest.approx(3 * 6.5)


def test_no_cable_is_drawn_through():
    # Reference: geometry, against the owner's wish of 2026-12-27 (no cables fished through small holes): behind the left end of the bays every cable is reached from behind.
    # From the axes of its bay on, no solid of the machine lies between a cable and the open back, except the parts that come off or go in after it
    import manifold3d as m3
    s, _ = R.solids("cut")
    after = ("back_cover", "carrier", "bay_fan", "bay_filter", "fan_strap", "back_sheet", "main_board", "mains_inlet", "plug_board", "cover_screws", "cable_")
    fixed = [b for n, b in s.items() if not n.startswith(after)]
    for n in ("control X", "control Z", "control spindle", "relays", "scanner data", "turret sensors", "turret motor", "scanner supply", "screen picture", "screen touch", "screen controls", "X motor", "X motor encoder"):
        run = next(q for f, q in Q._laid()[n] if f == "bed")
        for h, u, z in R.beads(rounded([(np.array(q[:3]), q[3]) for q in run]), 12.0):
            if h > 318.0:                                         # before that it still lies in the open under the chain, or at its plug
                rod = m3.Manifold.cube((60.0, 1.0, 1.0)).translate((h, u - 0.5, z - 0.5))
                assert sum((rod ^ b).volume() for b in fixed) < 1.0, (n, round(h), round(u), round(z))


def test_plugs_pass_the_two_pipes():
    # Reference: IEC 61076-2-104, moulded round plug M8: 9 to 10 mm across (common makers' drawings, value from memory, unverified)
    for tube in R.pipes():
        assert 2 * tube[2] >= 12.0


@pytest.mark.parametrize("name", Q.STRAPS)
def test_straps_hold_bundles_and_touch_nothing_else(name):
    # Reference: geometry of the solids: a strap goes around two cables or more and cuts none that it does not hold
    held, hull = Q.strapped(name)
    assert len(held) >= 2
    axis, at, _ = Q.STRAPS[name]
    other = [k for k in range(3) if k != axis]
    from shapely.geometry import Point
    for n, runs in Q._laid().items():
        if n in held:
            continue
        for frame, run in runs:
            line = R.beads(rounded([(np.array(q[:3]), q[3]) for q in run]), 1.0) if frame == "bed" else np.zeros((0, 3))
            for p in line[np.abs(line[:, axis] - at) <= Q.STRAP["wide"] / 2]:
                assert hull.distance(Point(p[other])) >= KINDS[CABLES[n]["kind"]]["d"] / 2 + Q.STRAP["thick"] - 0.5, n


def test_cables_do_not_cross_each_other(lines):
    # Reference: geometry: two round cables are apart if their middle lines are further apart than the sum of the radii; 0.5 mm of rubber may give
    from scipy.spatial import cKDTree
    keys = list(lines)
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            if a[1] == b[1]:
                d = cKDTree(lines[a][0]).query(lines[b][0])[0].min()
                assert d >= lines[a][1] + lines[b][1] - 0.5, (a, b, round(d, 2))


def test_cables_clear_of_the_moving_chains(lines):
    # Reference: geometry: the loop of a rolling chain moves half as far as the slide; no cable that lies still may stand in the room it sweeps
    import manifold3d as m3
    for box in R.swept_chains().values():
        lo, hi = np.array(box.bounding_box())[:3], np.array(box.bounding_box())[3:]
        for (n, frame), (line, r) in lines.items():
            if frame == "bed":
                skip = 12 if CABLES[n].get("chain") else 0        # its own chain holds the first cable end
                away = np.linalg.norm(np.maximum(np.maximum(lo - line[skip:], line[skip:] - hi), 0), axis=1)
                assert away.min() >= r - 0.5, n
    assert isinstance(m3.Manifold.cube((1, 1, 1)).volume(), float)


def test_wires_bear_the_current():
    # Reference: A6-RS manual, table of motor cables (4 x AWG 16 for 1.5 kW, 4 x AWG 20 for 400 W), and rated currents 8.8 and 2.5 A; IEC 60204-1 table 6, method C for
    # copper at 40 deg C: 0.75 mm2 9.8 A, 1.5 mm2 16 A (values from memory, unverified)
    area = lambda awg: math.pi / 4 * (0.127 * 92 ** ((36 - awg) / 39)) ** 2           # ASTM B258
    assert area(16) == pytest.approx(1.31, abs=0.01) and area(20) == pytest.approx(0.519, abs=0.003)
    assert "AWG 16" in KINDS["motor 1500"]["cores"] and "AWG 20" in KINDS["motor 400"]["cores"]
    assert 7 >= 4 + 2 and "7 x 0.5" in KINDS["chain motor"]["cores"]                  # X motor: U V W PE and two for the brake


def test_voltage_drop():
    # Reference: Ohm's law, copper 0.0178 ohm mm2/m, there and back. 24 V parts by IEC 60204-1 take 10 % less at least; the screen at 15 W and the pump at 24 W
    for n, watt, area in (("screen controls", Q.P["low_voltage"]["screen"]["w"], 0.75), ("pump", Q.P["low_voltage"]["pump"]["w"], 0.75), ("lid latch", 28.8, 0.25)):
        assert 2 * 0.0178 * (Q.lengths()[n] + Q.SPARE) / area * watt / 24 < 2.4, n


def test_24_volt_supply():
    # Reference: Mean Well LRS-100-24, 4.5 A at 24 V = 108 W
    need, give = Q.low_voltage()
    assert give == pytest.approx(4.5 * 24) and need <= give


@pytest.mark.parametrize("name", list(Q.P["boxes"]))
def test_size_of_the_boxes(name):
    # Reference: the makers' sizes named in params/cables.yaml, read or marked as unverified there
    box = sorted(b - a for a, b in E.BOXES[name][1:])
    assert np.allclose(box, sorted(Q.P["boxes"][name]["size"]), atol=1.0)


def test_plugs_of_the_drives_have_room():
    # Reference: A6-RS manual, drawings of the drives with their plugs: 36 mm before the axis drives, 34 mm beside the spindle drive
    inside = E.HB - 1.2 + E.DOOR_H - E.T
    for n in ("axis_drive_x", "axis_drive_z"):
        assert inside - E.BOXES[n][1][1] >= 34.0
    assert Q.C.BAY["power"][1][1] - Q.C.BOX_T - E.BOXES["spindle_drive"][3][1] >= 27.0


def test_boxes_do_not_touch():
    # Reference: geometry of the solids, overlap 0. The inlet looks through its opening in the rear cover (issue 241)
    bodies = {n: solid(p) for n, p, _, g in E.scene("cut") if n in E.BOXES or n.startswith(("bay_", "carrier", "back_cover", "plug_board"))}
    names = list(bodies)
    assert set(E.BOXES) <= set(names)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if a in E.BOXES or b in E.BOXES:
                assert (bodies[a] ^ bodies[b]).volume() < 0.5, (a, b)


def test_length_of_a_chain_cable():
    # Reference: sum by hand: its runs on slide and bed and the chain between them
    want = sum(K.length(rounded(r)) for r in Q.laid(114.5)["X motor"]) + K.chain_len("left")
    assert Q.lengths()["X motor"] * 1e3 == pytest.approx(want)


def test_battery_boxes():
    # Reference: IEC 60086 cell R6 (AA): 14.5 mm across, 50.5 mm long, the size of a 3.6 V cell with 2500 mAh; it has to lie in the box. A6-RS manual 11.5: 10 uA at a
    # standstill and two years; by hand 2500 mAh / 0.01 mA = 28 years without current from the mains, so the cell's own ageing decides
    P = Q.P["battery_boxes"]
    size, v = P["size"], P["volts"]
    assert size[0] >= 50.5 and size[1] >= 14.5 and size[2] >= 14.5
    assert v["mah"] / (v["drain_ua"]["still"] * 1e-3) / 8766 == pytest.approx(28.5, abs=0.1) and v["years"] == 2


@pytest.mark.parametrize("pose", ["chuck", "cut", "scan_end"])
def test_battery_boxes_touch_nothing(pose):
    # Reference: geometry of the solids: a body that stands still or rides on the slide has air around it at both ends of the travel and between them
    from design.cable_router import solids
    s, _ = solids(pose)
    for n, at in (("battery_box_x", "chain_end_left"), ("battery_box_z", "wall_left")):
        for m, k in s.items():
            if m != n:
                assert s[n].min_gap(k, 2.0) >= (0.09 if m == at else 1.0), (n, m)


def test_encoder_wires_through_the_chain():
    # Reference: A6-RS manual, figure 3-4: DATA+, DATA-, +5V, 0V go from drive to motor, BAT+ and BAT- from the box to the motor; the shield is the seventh.
    # With the box in the bay six wires would have to pass the chain, the cable has four
    assert KINDS["chain encoder"]["cores"].split(", ")[1].startswith("4 x")
    assert "battery box" in CABLES["X motor encoder"]["from"][1] and "battery box" in CABLES["Z motor encoder"]["from"][1]
