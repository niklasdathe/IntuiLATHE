"""Flat patterns: bend allowance by hand, sheet against solid, files read by a second program."""
import math

import pytest

pytest.importorskip("manifold3d")
from design import flat as F  # noqa: E402


@pytest.fixture(scope="module")
def parts():
    return {p["name"]: p for p in F.parts()}


def test_bend_allowance():
    # Reference: DIN 6935, neutral line at r + k t/2 with k = 0.65 + 0.5 lg(r/t); r = t = 3 mm, 90 deg: pi/2 x 3.975 = 6.244 mm. Clause unverified.
    assert F.k_factor(3, 3) == pytest.approx(0.65)
    assert F.arc(90, 3, 3) == pytest.approx(6.244, abs=0.001)
    assert F.k_factor(30, 3) == 1.0


def test_length_of_the_bed_blank(parts):
    # Reference: plane geometry by hand: middle lines 118.1 + 402 + 402.3, less 2 x 7.5 x (tan 22.5 + tan 67.5) at the bends, plus 6.625 x (45 + 135) deg
    want = 118.09 + 402 + 402.34 - 15 * (math.tan(math.radians(22.5)) + math.tan(math.radians(67.5))) + 6.625 * math.pi
    x0, y0, x1, y1 = parts["bed"]["shape"].bounds
    assert (x1 - x0, y1 - y0) == pytest.approx((want, 756.0), abs=0.05)


def test_no_opening_in_a_bend(parts):
    # Reference: shop rule for sheet metal, holes at least 2 x thickness clear of the bend (common rule of thumb, no standard found)
    p = parts["bed"]
    half = F.arc(135, 5.0, 5) / 2 + 2 * 5 - 0.1
    for (x, *_), _ in p["folds"]:
        assert all(not (q[:, 0].min() < x + half and q[:, 0].max() > x - half) for q in list(F.rings(p["shape"]))[1:])


def test_files_in_a_second_program(parts, tmp_path):
    # Reference: ezdxf reads the file on its own; its areas must be those of the pattern
    ezdxf = pytest.importorskip("ezdxf")
    for p in parts.values():
        f = tmp_path / "a.dxf"
        f.write_text(F.dxf(p))
        areas = []
        for e in ezdxf.readfile(f).modelspace().query('*[layer=="CUT"]'):
            if e.dxftype() == "CIRCLE":
                areas.append(math.pi * e.dxf.radius ** 2)
            else:
                q = [v.dxf.location for v in e.vertices]
                areas.append(abs(sum(a.x * b.y - b.x * a.y for a, b in zip(q, q[1:] + q[:1]))) / 2)
        assert 2 * max(areas) - sum(areas) == pytest.approx(p["shape"].area, rel=1e-3)


def test_openings_of_the_cross_plates_clear_the_folds(parts):
    # No outside reference: regression for issue 95. An opening must stay outside the bend itself, half its length from the bend line.
    from shapely.geometry import LineString, Polygon
    for n, p in parts.items():
        if n.startswith("cross_plate"):
            for q in list(F.rings(p["shape"]))[1:]:
                assert min(Polygon(q).distance(LineString(f)) for f in p["folds"]) > F.arc(90, 3, 3) / 2, n


def test_flanges_of_the_cross_plates_clear_the_bays():
    # Reference: the flange of 20 mm on one side of each plate (issue 95)
    assert all(F.bay_strip(z, (0, 0), (1, 1)) is None for z in F.C.S.ribs)
