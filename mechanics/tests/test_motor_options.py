"""What a smaller spindle motor can still cut."""
import math

import pytest

from design import motor_options as M
from design import spindle_drive as S


def test_the_motor_of_the_design_gives_the_same_numbers_as_its_own_page():
    # Reference: design/spindle_drive.py, itself checked against P = M omega and the data sheet A5981
    m = M.MOTORS[0]
    assert [m["rated_nm"], m["teeth"], m["back_emf_v_krpm"]] == [S.D["rated_nm"], S.D["teeth"], S.D["back_emf_v_krpm"]]
    for n in (500, 2500, 3500):
        assert M.torque(m, n) == pytest.approx(float(S.torque(n)))


def test_1_kw_motor_against_its_data_sheet():
    # Reference: data sheet A3563 (A6M80-1000H2A1-M17): 1000 W, 3000 rpm, 6000 rpm at most, 220 V, 33.9 V/krpm, curve 3.18 Nm to 3000 rpm, 2.1 Nm at 6000 rpm; P = M omega
    for m in M.MOTORS[1:]:
        loss = S.D["efficiency"] * S.D["seal_derating"]
        corner = 3000 / M.ratio(m)
        assert M.torque(m, corner) * corner * math.pi / 30 / loss == pytest.approx(1000, rel=0.005)
        assert M.torque(m, 6000 / M.ratio(m)) / M.ratio(m) / loss == pytest.approx(2.1, abs=0.01)
        assert 3500 * M.ratio(m) <= 6000.01 and 3.5 * M.ratio(m) * m["back_emf_v_krpm"] < 220


def test_overload_time():
    # Reference: A6-RS drive manual, figure 10-4: 230 s at 120 %, 40 s at 140 %, 20 s at 160 %, no limit at the rated load
    assert M.seconds(1.0) == math.inf
    assert [M.seconds(x) for x in (1.2, 1.4, 1.6)] == pytest.approx([230, 40, 20])
    assert 40 < M.seconds(1.35) < 80


def test_every_job_still_runs_with_1_kw():
    # Reference: jobs.yaml: hard finishing force measured (Appl. Sci. 12:11526); drill torque by hand 5.14 Nm for D10 (test_spindle_drive.py)
    m = M.MOTORS[2]
    share, allowed, needed = M.drilling(m, 10)
    assert share == pytest.approx(5.14 / (0.855 * 3.18 * 48 / 28), abs=0.01) and needed < allowed
    assert 121 * 0.04 / 2 < M.torque(m, 1000)
