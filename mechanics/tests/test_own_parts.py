"""Parts of the lathe that the lathe can turn itself (own_parts/)."""
import json
import math
from pathlib import Path

import pytest

from intuilathe.params import load
from own_parts import parts as Q
from own_parts import table as T

Y = load("own_parts")
SEC = Q.sections()


@pytest.mark.parametrize("name", list(SEC))
def test_half_section_encloses_the_volume(name):
    # Reference: Pappus-Guldinus theorem: volume = 2 pi x radius of the centroid x area, against the sum of cone frustums
    p = Q.outline(SEC[name])
    v = math.pi / 3 * sum((r0 * z1 - r1 * z0) * (r0 + r1) for (r0, z0), (r1, z1) in zip(p, p[1:] + p[:1]))
    assert abs(v) == pytest.approx(Q.size(SEC[name])[2], rel=1e-9)


@pytest.mark.parametrize("d, p, want", [(6, 1, 4.917), (12, 1.75, 10.106), (16, 1, 14.917)])
def test_core_of_inside_threads(d, p, want):
    # Reference: ISO 724, minor diameter D1 (values as printed in thread tables, three decimals)
    assert Q.core(d, p) == pytest.approx(want, abs=1e-3)


def test_blanks_are_large_enough_and_fit_the_lathe():
    # Reference: working room in params/requirements.yaml (diameter 100 x 100 in the chuck, 40 x 200 to the centre) and grip of the Paulimot 4031 chuck, params/spindle.yaml; plain geometry
    for k, s in SEC.items():
        d, l, _ = Q.size(s)
        od, bore = Y["parts"][k]["stock"]
        assert od >= d - .06, k                                                         # bright bar carries its own tolerance
        assert od <= 90 and (l <= 100 or (od <= 40 and l <= 200)), k
        assert bore == 0 or all(min(q[2:]) >= bore for q in s["bore"]), k


def test_two_start_thread_still_clamps_the_turret():
    # Reference: closed form of the power screw, M = F d2/2 tan(rho' + phi), tan rho' = mu / cos(half flank angle), as in VDI 2230 for 60 degree threads
    from turret import calc as C
    d2, half = 24 - 3 / 8 * math.sqrt(3) * 2.5, math.radians(30)
    M = lambda mu, s=1: C.P["clamp_n"] * d2 / 2e3 * math.tan(math.atan(mu / math.cos(half)) + s * math.atan(5 / math.pi / d2))
    have = C.drive()
    lost = C.P["clamp_n"] * C.P["friction"]["thrust"] * .020
    assert M(C.P["friction"]["thread"]) + lost < .9 * have["wheel_nm"]
    assert M(C.P["friction"]["range"][0], -1) > 0                                       # does not run back


def test_table_is_the_one_of_the_plans():
    # Regression: no outside reference; the README must show the committed plans
    text = (Path(T.HERE) / "README.md").read_text()
    assert text.split(T.MARK[0])[1].split(T.MARK[1])[0].strip() == T.table().strip()
    plans = json.loads((T.HERE / "plans.json").read_text())
    assert set(plans) == set(Y["parts"])
    assert not any(p["findings"]["critical"] for p in plans.values())
