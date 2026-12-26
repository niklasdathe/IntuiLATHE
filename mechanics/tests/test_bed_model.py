"""The stiffness model of the bed against the parts that are cut and drawn."""
import json

import numpy as np
import pytest
from shapely.geometry import Polygon

from design import concept as C
from design import enclosure as E
from intuilathe import shell

pytest.importorskip("manifold3d")
from design import flat as F  # noqa: E402

PANELS = C.panels_with_boxes()[0]
X, Y = (1.0, 0, 0), (0, 1.0, 0)


@pytest.fixture(scope="module")
def solids():
    return {q[0]: F.solid(q[1]) for q in E.scene("cut") if q[0] in ("wall_left", "wall_right", "head_bar") or q[0].startswith(("rib", "rail_bar", "screw_pad"))}


def area(name, z):
    return sum(shell.mass_kg([p]) / (p.t * 1e3 * shell.STEEL["rho"]) for p in PANELS if p.name == name and abs(p.pts[0][2] - z) < 0.1)


def test_plates_of_the_model_have_the_openings_that_are_cut(solids):
    # Reference: the solids of the parts, cut at the middle of each plate (issue 19). Closed openings must agree within 5 %: the model draws a circle with
    # 16 corners, 2.6 % less area. The model lies in the middle of the 5 mm sheet, so its plates are 2.5 mm larger all around, at most 8 % of the smallest.
    ring = lambda q: Polygon(np.array(q)[:, :2]).area
    for z in C.S.ribs:
        cut = F.section(next(s for n, s in solids.items() if n.startswith("rib") and n.endswith(f"_{z:g}")), (0, 0, z), X, Y)
        inner = max(getattr(cut, "geoms", [cut]), key=lambda g: g.area)
        model = [p for p in PANELS if p.name == "plate" and abs(p.pts[0][2] - z) < 0.1]
        a, b = sorted(ring(h) for p in model for h in p.holes), sorted(q for i in inner.interiors if (q := Polygon(i).area) > 340)          # the model leaves out cable holes up to 20 mm (concept.py)
        assert len(a) == len(b) >= 1 and a == pytest.approx(b, rel=0.05), z
        assert -0.02 < area("plate", z) / inner.area - 1 < 0.08, z


def test_side_walls_of_the_model_have_their_true_size(solids):
    # Reference: the solids of the two side walls (issue 19)
    for n, z in (("wall_left", C.Q.ZA), ("wall_right", C.Q.ZB)):
        s = solids[n]
        assert area("wall", z) == pytest.approx(s.volume() / C.T_WALL, rel=0.03), n


def test_every_bar_of_the_model_is_drawn(solids):
    # Reference: the solids of the bars (issue 122). Threads take less than 6 % of a bar.
    drawn = sorted(round(s.volume()) for n, s in solids.items() if n.startswith(("rail_bar", "screw_pad", "head_bar")))
    model = sorted((x[1] - x[0]) * (z[1] - z[0]) * (t - C.GLUE_T) for x, z, t, why in C.bars() if why != "tailstock bar")
    assert len(drawn) == len(model) == 6
    for a, b in zip(drawn, model):
        assert 0.90 * b < a <= b + 1


def test_committed_sweep_belongs_to_this_design():
    # No outside reference: the comparison in design/bed_sweep.json must be of the design that is scored
    r = json.loads((C.ROOT / "design" / "bed_sweep.json").read_text())["as designed"]
    m = json.loads((C.ROOT / "design" / "result.json").read_text())["metrics"]
    assert r["k"] == pytest.approx([m["k_xx"], m["k_yy"], m["k_zz"]], abs=0.02) and r["kg"] == pytest.approx(m["mass_structure"], abs=0.1)
