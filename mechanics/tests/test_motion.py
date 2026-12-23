"""Speeds and ramps of axes and spindle that the simulator and IntuiCAM take over (design/motion.py)."""
import json
import math

import pytest

from design import motion as M


def test_committed_values_are_current():
    # No outside reference: regression, design/motion.json is what the other repositories copy
    assert json.loads((M.ROOT / "design" / "motion.json").read_text()) == json.loads(json.dumps(M.report()))


def test_axis_torque_by_hand():
    # Reference: ISO 3408-1 screw kinematics (lead p per turn) and Newton: T = F p / 2 pi + J a 2 pi / p. Z by hand: 100 N of friction 0.0796 Nm;
    # 29.2 kg at 2 m/s2 = 58 N, 0.0465 Nm; 2513 rad/s2 on rotor 0.59e-4 (data sheet A3559), rod D20 x 583.5 0.720e-4 and coupling 0.218e-4 = 0.384 Nm
    assert M.bar_inertia(20, 583.5) == pytest.approx(0.720e-4, rel=0.005)
    assert M.bar_inertia(30, 35) == pytest.approx(0.218e-4, rel=0.01)
    assert M.axis("z")["torque_nm"] == pytest.approx(0.0796 + 0.0465 + 0.384, abs=0.01)


def test_axes_stay_inside_motor_and_screw():
    # Reference: data sheet A6M60-400H2A1-M17 (drawing A3559): 1.27 Nm and 3000 rpm rated. Limit of the nut: assumed, see params/motion.yaml
    for k in "xz":
        q = M.axis(k)
        assert q["torque_nm"] <= 0.5 * 1.27 and q["rpm"] <= min(q["limits_rpm"].values())


def test_spindle_ramp_is_one_the_motor_keeps():
    # Reference: Newton, a = M / J by hand: steel bar D100 x 100 0.0077 kg m2 with chuck, shaft and rotor 0.0063 = 0.0140; 3.50 Nm at 3500 rpm less 15 %
    assert M.bar_inertia(100, 100) == pytest.approx(0.00771, rel=0.002)
    top = float(M.spindle_ramp(100, 100, 3500))
    assert top == pytest.approx(3.50 * 0.85 / 0.0140 * 30 / math.pi, rel=0.01)
    assert M.P["spindle_ramp_rpm_s"] <= top


def test_machine_zero():
    # Reference: Paulimot 4031 (pattern K11-100): 74.5 mm from the back of the chuck to the front of the jaws
    t = M.travel()
    assert t["nose_z"] == -(74.5 + 100) and t["jaw_face_z"] == -100
    # the blade of T3 (5 mm off the jaws in the test cuts) and the deepest drill stay inside
    assert t["z"][0] < -95 and t["z"][1] >= 100
