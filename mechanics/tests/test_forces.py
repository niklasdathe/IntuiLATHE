"""Force models against published measurements."""
import pytest

from intuilathe.forces import HARD_MEASURED, drill_thrust, drill_thrust_c45, kienzle_fc, power_kw, tlusty_depth
from intuilathe.params import load


def test_c45_against_dynamometer():
    # Reference: Gorog et al., C45, ap 1.5, f 0.2, vc 100-200: Fc 697-820 N over four runs
    # (yadda.icm.edu.pl baztech-ddfee04b). Kienzle constants scatter about +-15 %.
    fc = kienzle_fc(1500, 0.22, 1.5, 0.2)
    assert 697 * 0.85 < fc < 820 * 1.15


def test_kienzle_definition():
    # Reference: definition of kc1.1: 1 mm x 1 mm chip gives Fc = kc1.1
    assert kienzle_fc(1500, 0.22, 1.0, 1.0, 90) == pytest.approx(1500)
    assert power_kw(600, 100) == pytest.approx(1.0)     # 600 N at 100 m/min = 1 kW


def test_hard_load_case_is_the_measured_row():
    # Reference: CTU Prague STC 2013 paper 2581, vc 120, f 0.105, ap 0.10
    lc = load("jobs")["load_cases"]["hard_finish"]
    _, _, _, fc, ff, fp = HARD_MEASURED[0]
    assert (lc["Fc"], lc["Ff"], lc["Fp"]) == (round(fc), round(ff), round(fp))


def test_hard_upper_bound():
    # Reference: Appl. Sci. 12:11526 (2022), 100Cr6 62-64 HRC: Fc = 918 (ap f)^0.44
    lc = load("jobs")["load_cases"]["hard_finish_hi"]
    assert lc["Fc"] == pytest.approx(918 * (0.1 * 0.1) ** 0.44, abs=1)


def test_drill_case():
    # Reference: drilling formula of Machinery's Handbook with chisel edge, D10 HSS in C45: 2.4 kN at 0.12 mm (IntuiCAM issue 488), feed exponent 0.8
    assert load("jobs")["load_cases"]["drill_d10"]["Ff"] == pytest.approx(drill_thrust_c45(0.15), abs=1)
    # Reference: Sandvik drilling formula sheet, main edges only, must stay well below: 0.5 x 1500 x 0.0643^-0.22 x 5 x 0.15 x 0.857 = 882 N
    assert drill_thrust(1500, 0.22, 10, 0.15) == pytest.approx(882, abs=2)


def test_tlusty_single_mode():
    # Reference: one mode, min Re G = -1/(4 k z (1 + z)), so b = 2 k z (1 + z)/Kf (Tlusty; Altintas 2012)
    k, z, kf = 25e3, 0.03, 2500.0
    assert tlusty_depth(kf, -1 / (4 * k * z * (1 + z))) == pytest.approx(2 * k * z * (1 + z) / kf)
