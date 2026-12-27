"""Workshop drawings of the spindle parts (design/drawings.py)."""
import pytest

pytest.importorskip("manifold3d")
from design import drawings as D  # noqa: E402
from design import spindle as S  # noqa: E402


def sizes(name):
    return {n: p for n, _, p in D.PARTS[name]().ops if n}


def test_every_part_has_its_sheet():
    # Reference: none, bookkeeping: the turned parts of the spindle that are ours, as in params/parts.yaml
    ours = {n for n, p, *_ in [S.shaft(), S.cartridge(), *S.covers(), *S.tail()] if p.kind == "machined"}
    assert ours == set(D.PARTS)
    for n in D.PARTS:
        for end in ("pdf", "png", "step"):
            assert (D.HERE / f"{n}.{end}").stat().st_size > 1000, (n, end)


@pytest.mark.parametrize("sheet, size, fit", [("spindle_shaft", "front", "front inner ring on shaft"), ("spindle_shaft", "rear", "rear inner ring on shaft"), ("cartridge", "front", "outer rings in cartridge"),
                                              ("cartridge", "rear", "outer rings in cartridge"), ("spindle_shaft", "reg", "chuck register")])
def test_fits_are_those_of_the_design(sheet, size, fit):
    # Reference: params/spindle.yaml `fits` (ISO 286, chosen after the bearing makers' advice)
    p = sizes(sheet)[size]
    on_sheet = p.get("tolerance", {}).get("fit") or p["override_text"].split()[-1]
    assert on_sheet == S.P["fits"][fit].split(",")[0].split()[1]
