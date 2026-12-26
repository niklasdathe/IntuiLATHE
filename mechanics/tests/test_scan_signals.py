"""What the lathe gives the scanner: Z scale and rate, 5 V, room in the bays."""
import itertools

import pytest

from design import concept as C
from design import enclosure as E
from design import scan_signals as S
from intuilathe.params import load


def test_z_scale_and_rate():
    # Reference: A6-RS manual section 4.1.6: C00.28 is pulses per motor turn, outputs at most 4 Mpps; quadrature has four edges per pulse.
    # Sorotec SFU2005: 5 mm per turn. By hand: 5000 um / 5000 counts; 100 turns/s x 5000 = 500 000 counts/s.
    n = S.P["needs"]
    assert S.z_um_per_count() == pytest.approx(1.0) and n["z_um_per_count"] == 1.0
    top = S.z_counts_s(load("spindle")["encoder"]["max_rpm"])
    assert top == pytest.approx(5.0e5) and top < n["z_counts_s"] and top / 4 < S.P["z_drive"]["max_pulses_s"]


def test_drive_pins():
    # Reference: A6-RS manual section 3.7, terminal CN1: PAO+ 21, PAO- 22, PBO+ 25, PBO- 23, PZO+ 13, PZO- 24, GND 29
    assert S.P["z_drive"]["cn1"] == {"A+": 21, "A-": 22, "B+": 25, "B-": 23, "Z+": 13, "Z-": 24, "GND": 29}


def test_five_volts_reach_the_scanner():
    # Reference: Ohm's law by hand: 2 m x 0.138 ohm/m x (1/2 + 1/2) = 0.276; 5.2 - 0.6 x 0.49 = 4.906 V; needed 4.75 V (issue 125)
    from design.coolant import scanner_cable_m
    assert S.P["drop_ohm"]["cable"] == pytest.approx(0.276, abs=0.005) and scanner_cable_m()[1] == pytest.approx(1.8)      # counted with 2 m, 1.8 m are bought
    assert S.volts_at_scanner() == pytest.approx(4.906) and S.volts_at_scanner() >= S.P["needs"]["volts"]
    lo, hi = S.P["supply"]["range"]
    assert lo <= S.P["supply"]["volts"] <= min(hi, 5.25)                # 5.25 V: most for the receiver chip, TI AM26LS32A data sheet


def test_electronics_fit_their_bays():
    # Reference: makers' sizes in params/scanner_signals.yaml; the bays are the model's own (regression)
    from shapely.geometry import Polygon, box
    t, door = C.BOX_T, E.HB - 1.3 + 0.1 + E.DOOR_H - E.T
    for n, (bay, h, u, z) in E.BOXES.items():
        z0, z1 = C.BAY[bay][1]
        assert z0 + t <= z[0] < z[1] <= z1 - t and h[1] <= door, n
        assert Polygon(E.bay_shape(bay, True)).covers(box(h[0], u[0], min(h[1], E.HB), u[1])), n
    for (n, (_, *p)), (m, (_, *q)) in itertools.combinations(E.BOXES.items(), 2):
        assert any(a[1] <= b[0] or b[1] <= a[0] for a, b in zip(p, q)), (n, m)
    for name, key in (("scanner_board", "board"), ("supply_5v", "supply")):
        assert sorted(b - a for a, b in E.BOXES[name][1:]) == pytest.approx(sorted(S.P[key]["size"]))
