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
    # Reference: Ohm's law by hand: 5.2 - 0.6 x 0.63 = 4.822 V; needed 4.75 V (issue 125)
    assert S.volts_at_scanner() == pytest.approx(4.822) and S.volts_at_scanner() >= S.P["needs"]["volts"]
    lo, hi = S.P["supply"]["range"]
    assert lo <= S.P["supply"]["volts"] <= min(hi, 5.25)                # 5.25 V: most for the receiver chip, TI AM26LS32A data sheet


def test_electronics_fit_their_bays():
    # Reference: makers' sizes in params/scanner_signals.yaml; the bays are the model's own (regression)
    t, top = C.BOX_T, E.HB - 1.3
    for n, (bay, *box) in E.BOXES.items():
        (u0, u1), (z0, z1) = C.BAY[bay]
        for (a, b), (lo, hi) in zip(box, ((E.BAY_H, top), (u0 + t, u1 - t), (z0 + t, z1 - t))):
            assert lo <= a < b <= hi, n
    for (n, (_, *p)), (m, (_, *q)) in itertools.combinations(E.BOXES.items(), 2):
        assert any(a[1] <= b[0] or b[1] <= a[0] for a, b in zip(p, q)), (n, m)
    for name, key in (("scanner_board", "board"), ("supply_5v", "supply")):
        assert sorted(b - a for a, b in E.BOXES[name][1:]) == pytest.approx(sorted(S.P[key]["size"]))
