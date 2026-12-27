"""Lock of the lid, stopping, window and brake of the X slide (design/safety.py)."""
import json
import math

import pytest

from design import safety as S


def test_committed_values_are_current():
    # No outside reference: regression, docs/safety.md quotes design/safety.json
    assert json.loads((S.ROOT / "design" / "safety.json").read_text()) == json.loads(json.dumps(S.report()))


def test_the_latch_holds_the_lid_and_costs_little():
    # Reference: maker's page, 100 kg = 981 N. ISO 14119 annex I lists how hard a hand can pull; its values were not read, so no margin is claimed.
    # Prices: (3.85 + 2.77) USD x 1.122 + 7 = 14.4 EUR
    assert S.P["lock"]["hold_kg"] * 9.81 == pytest.approx(981, abs=1)
    assert S.sensor_eur() == pytest.approx(14.4, abs=0.1)


def test_latch_and_sensor_are_of_different_kinds():
    # Reference: ISO 13849-1, diversity against one cause that fools both (clause unverified): a magnet alone moves the reed, not the hook
    assert "hook" in S.P["lock"]["contact"] and S.P["sensor"]["model"].startswith("KMS")


def test_no_single_fault_keeps_the_drives_on():
    # Reference: ISO 13849-1, category 3: a single fault does not lose the safety function and is noticed at or before the next demand (from memory, unverified).
    # Written out by hand for two channels in series: nothing on without both, one stuck part leaves the other channel, the other contactor cuts the mains
    assert S.circuit(True, False, True) == (True, True, False)
    assert all(S.circuit(*q) == (False, False, True) for q in ((False, False, True), (True, True, True), (True, False, False)))
    assert S.circuit(False, False, True, ("K1 welded",)) == (True, False, False)
    got = S.faults()
    assert set(got) == set(S.FAULTS) and all(q["off"] and q["found"] for q in got.values())
    # two faults in the same channel are no worse than one; the return and the mirror contacts are not in the way of the mains
    for a, b in S.unsafe_pairs():
        assert ("1" in a or "latch" in a) != ("1" in b or "latch" in b), (a, b)


def test_the_dropped_relay_does_not_fit():
    # Reference: maker's leaflet, params/safety.yaml: one safety output, automatic start, no feedback input; two contactors need two outputs or both on one, watched
    r = S.P["relay_dropped"]
    assert r["outputs"] < 2 and r["start"] == "automatic" and not r["reads_contactors_back"] and min(r["that_fit"].values()) > 100


def test_stopping_by_hand():
    # Reference: Newton. 3500 rpm = 366.5 rad/s; chuck, shaft and rotor 0.0063 and a steel bar D100 x 100 0.0077 kg m2 (tests/test_motion.py) = 0.0140;
    # 0.0140 x 366.5 / 0.9 Nm = 5.7 s, / 0.3 Nm = 17.1 s; energy 0.0140 x 366.5^2 / 2 = 940 J; ramp 3500 / 2000 = 1.75 s
    q = S.stop_times()
    assert q["inertia_kgm2"] == pytest.approx(0.0140, rel=0.01) and q["energy_j"] == pytest.approx(940, rel=0.01)
    assert q["coasting_s"] == [6, 17] and q["braked_s"] == 1.75


def test_the_lid_must_stay_locked():
    # Reference: ISO 14119, guard locking where the stop takes longer than the way to the danger; speed of a hand ISO 13855 (from memory, unverified).
    # Corner of the opening at (-246, 10) from the spindle axis, less 50 for the chuck: 196 mm / 2.0 m/s
    q = S.reach_time()
    assert q["way_mm"] == pytest.approx(math.hypot(246.05, 9.92) - 50, abs=1) and q["s"] == pytest.approx(0.196 / 2.0, abs=0.005)
    assert S.stop_times()["braked_s"] > q["s"]


def test_window_class():
    # Reference: ISO 23125 class A1 as printed by window makers: chucks to 130 mm, 25 m/s, 0.625 kg at 32 m/s = 320 J, held by 6 mm of polycarbonate.
    # Chuck D100 at 3500 rpm: pi x 0.1 x 58.33 = 18.3 m/s
    q = S.window()
    assert q["chuck_m_s"] == pytest.approx(18.3, abs=0.05) and q["shot_j"] == 320 and q["enough"]


def test_x_slide_needs_a_brake():
    # Reference: Newton on a 45 degree slope: 11.1 kg x 9.81 x 0.7071 = 77 N. Brake 1.27 Nm (maker) on a lead of 5 mm: 2 pi x 1.27 / 0.005 = 1596 N
    q = S.x_slide(50)
    assert q["pull_n"] == 77 and q["falls"] and q["brake_n"] == 1596 >= 2 * q["pull_n"]
    from design import bought
    assert bought.B["motor_x"]["body"] - bought.B["motor"]["body"] == pytest.approx(S.P["x_brake"]["longer_mm"])


def test_lock_and_key_touch_nothing():
    # No outside reference: geometry of our own model, every position of the machine, and the key while the lid opens
    pytest.importorskip("manifold3d")
    room, skipped = S.room(("cut", "scan_end", "tailstock", "swing"))
    assert all(q[0] >= 2.0 for q in room.values()), room
    assert not [n for n in skipped if n.startswith(("lid_lock", "lid_key", "lid_sensor", "lid_magnet", "lid_line", "wall", "x_", "scan"))]
    from design import enclosure as E
    from design.flat import solid
    for deg in (0.5, 1, 2, 4, 8, 16, 40, 78):
        body, foot, sensor, foot2, key, magnet = (solid(p[1]) for p in S.lock(deg))
        near = [solid(p[1]) for p in (*E.walls(), *E.tub()[:4], *E.seals(deg)) if "balls" not in p[0]]
        assert all((m ^ q).volume() < 1.0 for m in (key, magnet) for q in (body, foot, sensor, foot2, *near)), deg


def test_release_tool_reaches_the_latch():
    # Reference: geometry: with the plug out, a straight pin of 5 mm runs from outside through cover, wall and plate to the latch and meets nothing else; outside
    # there is room for a handle of 30 mm along 100 mm, beside the screen
    pytest.importorskip("manifold3d")
    from design import enclosure as E
    from design.flat import solid
    M, r = E.M, S.P["release"]
    (x, y), face = E.xy(*S.release()), E.Z[1] - S.P["lock_at"]["off_wall"]
    out = E.Z[1] + E.TW + E.GAP_R + E.CAP_R

    def pin(a, b, d):
        P = M.Part("pin")
        P.cyl([x, y, a], [0, 0, 1], d, b - a)
        return solid(P)
    way, hand, tip = pin(face + 0.05, out, r["pin"]), pin(out + 0.05, out + 100, 30.0), pin(face - 2.0, face - 0.05, r["pin"])
    seen = 0
    for n, p, A, g in E.scene("cut"):
        if n != "lid_balls" and n.startswith(("wall_right", "end_cover", "lid", "display", "post_bracket", "edge_strip", "seal_", "cable_lid", "cover_screws_still", "reveal1", "hand_wheel", "stop_button")) and n != "lid_release_plug":
            q = solid(p)
            seen += 1
            assert (way ^ q).volume() < 1e-3 and (hand ^ q).volume() < 1e-3, n
            if n == "lid_lock":
                assert (tip ^ q).volume() == pytest.approx(math.pi / 4 * r["pin"] ** 2 * 1.95, rel=0.02)
    assert seen > 15


def test_screws_hold_the_latch():
    # Reference: ISO 898-1: M3, stress area 5.03 mm2, tensile strength of class 8.8 800 N/mm2; VDI 2230: shear strength 0.6 of it (unverified). The latch gives way at 100 kg (its maker)
    n = len(S.plate_screws("lid_lock_plate"))
    assert n == 4 and n * 5.03 * 800 * 0.6 > 5 * S.P["lock"]["hold_kg"] * 9.81


def test_a_hot_bay_stops_the_drives():
    # Reference: wiring: a thermostat that opens in series with the coils of both contactors is a broken return wire
    assert S.circuit(True, False, True, hot=True) == S.circuit(True, False, False) == (False, False, True)


def test_the_drive_itself_limits_the_chuck():
    # Reference: 3500 rpm of the chuck (its label) times 48 / 32 teeth = 5250 rpm of the motor. Order of the settings, A6-RS manual C03.26 to C03.28 and C06.03: limit below the alarm, alarm below the motor's 6000
    from design import spindle as SP
    from intuilathe.params import load
    q, chuck = S.P["speed_limit"], load("components")["chuck"]
    assert q["C03.27"] == q["C03.28"] == chuck["rpm"] * 1.5 == 5250
    assert q["C03.27"] < q["C06.03"] < 6000 and q["C03.26"] == 0


def test_shutter_closes_the_bar_opening():
    # Reference: geometry: shut, the strip covers the whole opening; open, none of it. The belt runs free behind it
    from design import enclosure as E
    from design.flat import solid
    import manifold3d as m3
    r = E.BAR_SHUT["hole"] / 2
    pin = m3.Manifold.cylinder(400.0, r, r, 64).translate((0, 0, -200.0 + E.Z[0]))
    shut, opened = solid(E.bar_shutter()[1]), solid(E.bar_shutter(True)[1])
    assert (pin ^ shut).volume() == pytest.approx(math.pi * r * r * E.BAR_SHUT["t"], rel=0.01)
    assert (pin ^ opened).volume() < 1e-6
    around = {n: solid(p) for n, p, *_ in E.scene("cut") if n.startswith(("spindle_belt", "pulley_spindle", "pulley_motor", "drive_cover", "wall_left", "encoder", "motor_plate", "tail_spacer"))}
    for s in (shut, opened):
        for n, q in around.items():
            assert (s ^ q).volume() < 0.5, n
