"""Safety labels (design/labels.py)."""
import numpy as np
import pytest

from design import enclosure as E
from design import labels as L
from intuilathe.params import load


@pytest.fixture(scope="module")
def solids():
    from design.flat import solid
    return {n: solid(p) for n, p, *_ in E.scene("cut") if n in {v[0] for v in L.LABELS.values()} | {"stop_button", "name_plate", "lid_bar", "tub_front"}}


def test_every_label_lies_flat_on_its_sheet(solids):
    # Reference: geometry: all of the area on the sheet, none over a hole, a slot or an edge
    for n in L.LABELS:
        assert L.covered(n, solids) > 0.999, n


def test_labels_are_as_large_as_said():
    # Reference: geometry: sides of a rectangle
    for n, c in L.corners().items():
        a, b = c[1] - c[0], c[3] - c[0]
        assert (np.linalg.norm(a), np.linalg.norm(b)) == pytest.approx(L.LABELS[n][2 + 1:5]) and a @ b == pytest.approx(0.0, abs=1e-6), n


def test_numbers_on_the_labels():
    # Reference: ISO 23125 asks for the highest speed of the chuck on the machine (clause unverified); waiting time of the capacitors: A6-RS manual, safety notes, 10 minutes
    chuck = load("components")["chuck"]
    assert f"{chuck['rpm']:.0f}/min" in L.LABELS["read_and_goggles"][6] and "10 Minuten" in L.LABELS["mains"][6]


def test_files_have_the_true_size():
    # Reference: PDF, ISO 32000-1, 8.3.2.3: one unit of the page is 1/72 inch
    import re
    for n, (_, _, _, w, h, *_) in L.LABELS.items():
        box = re.search(rb"/MediaBox \[ ?0 0 ([\d.]+) ([\d.]+)", (L.OUT / f"{n}.pdf").read_bytes())
        assert [float(v) * 25.4 / 72 for v in box.groups()] == pytest.approx([w, h], abs=0.05), n
