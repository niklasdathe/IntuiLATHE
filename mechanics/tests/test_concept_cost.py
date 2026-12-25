"""Amounts in the cost of the body that follow from its geometry."""
import json
from pathlib import Path

import pytest
from shapely.geometry import Polygon

from design import concept as C

FLAT = json.loads((Path(C.__file__).parent / "flat" / "flat.json").read_text())


def area(names):
    return sum(q["kg"] * q["pieces"] / 7.85 / q["thickness_mm"] for q in FLAT if q["name"].startswith(names))


def test_glue_is_enough():
    # Reference: closed form: seam length x width x thickness x density. Every cross plate and both walls are glued along the whole outline;
    # epoxy 1.3 kg per litre (assumed); 1/3 added for bars, headstock and motor box
    outline = Polygon([C.Q.A, C.Q.B, C.Q.C, C.Q.D]).length
    kg = 1.33 * (len(C.S.ribs) + 2) * outline * C.FLANGE * C.GLUE_T * 1.3e-6
    assert kg == pytest.approx(0.115, abs=0.03) and C.GLUE_KG > 2.5 * kg


def test_painted_area():
    # Reference: area = mass / (density x thickness) of the flat patterns, steel 7.85
    m2 = area(("bed", "floor", "wall_")) + area(("motor_box", "air_duct", "bay_")) - area("bay_door")
    assert m2 + 0.15 <= C.COAT_M2 <= 1.15 * (m2 + 0.15)


def test_bends_counted():
    # Reference: the bend lines of the flat patterns
    n = sum(len(q["bends_deg"]) * q["pieces"] for q in FLAT if q["name"].startswith(("cross_plate", "glue_angle")))
    assert any(o.feature == f"{n} bends" for o in C.cost().ops)
