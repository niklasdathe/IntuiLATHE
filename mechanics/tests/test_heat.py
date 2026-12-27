"""Heat of drives and spindle motor, the fans that carry it away, sizes of the drives."""
import json
import math

import pytest
from shapely.geometry import Polygon

from design import concept as C
from design import enclosure as E
from design import heat as H
from intuilathe.params import ROOT


def test_warming_of_air():
    # Reference: rule of thumb of the fan makers, V [m3/h] = 3.1 x P [W] / dT [K] near sea level at 20 to 35 degC (e.g. Rittal, Pfannenberg)
    q = 3.1 * 100 / 10 / 3600
    assert H.warmer(100.0, q) == pytest.approx(10.0, rel=0.02)


def test_working_point_of_a_fan():
    # Reference: algebra by hand: fan line p = p0 (1 - q / q0) against k q2 with k = 2 p0 / q0^2 meets at 2 y^2 + y - 1 = 0, y = q / q0 = 0.5
    q0, p0 = H.FAN["m3_h"] / 3600, H.FAN["pa"]
    assert H.working_point(0.0, 2 * p0 / q0**2) == pytest.approx(0.5 * q0)
    assert H.working_point(p0 / q0, 1e-9) == pytest.approx(0.5 * q0, rel=1e-6)          # mat alone, as steep as the fan: half the flow


def test_loss_of_an_opening():
    # Reference: Bernoulli: 10 m/s of air with 1.15 kg/m3 carries 57.5 Pa
    assert H.orifice(1.0, 1000.0) * 0.01**2 == pytest.approx(57.5)


def test_mat_at_its_rated_speed():
    # Reference: Freudenberg data sheet P 15/150 S: 30 Pa at 2 m/s
    assert H.mat(1e4) * (2.0 * 0.01) == pytest.approx(30.0)


def test_derating():
    # Reference: A6-RS manual 2.1: 10 % less for every 5 degC above 45
    assert H.full_power(45.0, 45.0) == 1.0 and H.full_power(50.0, 45.0) == pytest.approx(0.9)


def test_drives_have_the_makers_size():
    # Reference: A6-RS servo drive manual, figures 2-1 (A6-400RS) and 2-4 (A6-1500RS): width, height, depth in mm
    size = lambda n: tuple(round(b - a, 3) for a, b in E.BOXES[n][1:])
    for n in ("axis_drive_x", "axis_drive_z"):
        h, u, z = size(n)
        assert (z, u, h) == (40.0, 170.0, 150.0)                       # front to the door
    h, u, z = size("spindle_drive")
    assert (h, u, z) == (80.0, 170.0, 182.0)                           # front to the right
    a, b = E.BOXES["axis_drive_x"][3], E.BOXES["axis_drive_z"][3]
    assert b[0] - a[1] >= 10.0                                         # same manual, 2.2: side by side at least 10 mm apart
    (z0, z1), t = C.BAY["axes"][1], C.BOX_T
    assert a[0] - z0 - t >= 20.0 and z1 - t - b[1] >= 20.0             # and 20 mm to the walls
    (_, top), (_, u) = C.BAY["power"][0], E.BOXES["spindle_drive"][2]
    assert top - t - u >= 50.0                                         # 50 mm above the spindle drive; the 50 mm below and at the axis drives are not met (README)


def test_air_leaves_the_motor_box_into_the_bay():
    # Reference: geometry: the duct starts inside the motor box, ends inside the bay, and passes the cross plate between them
    duct = Polygon(C.air_hole())
    assert Polygon([((x - y) / math.sqrt(2), (x + y - E.Q.BENCH) / math.sqrt(2)) for x, y in E.outline("spindle", -C.BOX_T)]).covers(duct)
    assert Polygon(E.bay_shape("control", True)).covers(duct)
    assert [z for z in C.S.ribs if C.in_air(z)] == [-20.0]


def test_nothing_gets_too_hot_at_rated_load():
    # Reference: limits read in the A6-RS manual, 2.1: 45 degC for the drives, 40 degC for the motors; the room at 30 degC is our aim
    r = H.bays()
    assert r["power"]["full_power_up_to_room_c"] >= 30.0 and r["axes"]["full_power_up_to_room_c"] >= 30.0 and r["motor"]["full_power_up_to_room_c"] >= 30.0
    assert r["power"]["closed_k"] > 45.0                               # why the closed bay of the earlier design could not work
    assert r == json.loads((ROOT / "design" / "heat.json").read_text())


def test_no_finger_reaches_a_fan():
    # Reference: ISO 13857, table 4: slots up to 4 mm need 2 mm to the danger (from memory, unverified). Blades start behind the cover sheet
    # Area by hand: 2 halves of n slots, each as long as the chord of the circle at the far edge of the slot less half the web
    g = E.guard()
    assert all(min(b - a, d - c) <= 4.0 + 1e-9 for (a, b), (c, d) in g)
    assert E.GUARD["pitch"] - E.GUARD["slot"] >= 1.5                       # bars as thick as the sheet
    r = E.FAN["hole"] / 2
    assert all(math.hypot(max(map(abs, u)), max(map(abs, z))) <= r + 1e-6 for u, z in g)
    assert H.guard() < math.pi * r * r * E.GUARD["slot"] / E.GUARD["pitch"] * 1.05


def test_a_fan_that_stands_still_is_noticed():
    # Reference: first-order heating, T = T_end (1 - exp(-t / RC)): at the time given the metal has just reached the thermostat
    from intuilathe.params import load
    q, r = load("safety")["fan_stop"], H.bays()
    for n, s in H.fan_stop().items():
        w, start = r[n]["heat_w"], H.P["room_c"] + r[n]["warmer_k_old_mat"]
        end = H.closed(n, w)
        for t, c in zip(s["opens_after_min"], (55.0, 65.0)):
            assert start + end * (1 - math.exp(-t * 60 * w / (q["drive_kg"][n] * q["j_kgk"] * end))) == pytest.approx(c, abs=0.6)
        assert s["ends_at_c"] > 65 and s["hot_room_c"] < 55                # it opens without a fan, and never in normal use
