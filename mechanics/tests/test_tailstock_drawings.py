"""Workshop drawings of the tailstock's own parts (tailstock/drawings.py)."""
import pytest

pytest.importorskip("manifold3d")
from tailstock import drawings as D, model as M  # noqa: E402


def test_every_sheet_is_written():
    # Reference: none, bookkeeping
    for n in D.PARTS:
        for end in ("pdf", "png", "step"):
            assert (D.HERE / f"{n}.{end}").stat().st_size > 1000, (n, end)


@pytest.mark.parametrize("sheet, size, fit", [("quill", "front", "H7"), ("centre", "seat", "h5"), ("sleeve", "bore", "H9")])
def test_fits(sheet, size, fit):
    # Reference: ISO 286 fits. H9 of the bore is the bought tube's (HANSA-FLEX HKFT, params/tailstock.yaml); the two seats of the ball bearings are our choice: slides outside, tight inside
    p = {n: p for n, _, p in D.PARTS[sheet]().ops if n}[size]
    assert (p.get("tolerance", {}).get("fit") or p["override_text"].split()[-1]) == fit


def test_plates_carry_the_same_screws():
    # Reference: by hand from params/tailstock.yaml: three M8 through all four plates, threaded in the first; three M5 in the last
    rows = [D.PARTS[f"ts_plate{i}"]().table() for i in (1, 2, 3, 4)]
    at = [sorted(p for _, v, t, pts in r if v == "main" and t.startswith(k) for p in pts) for r, k in zip(rows, ("M8 through", "Ø9", "Ø9", "Ø9"))]
    shift = [(a[0] - b[0], a[1] - b[1]) for a, b in zip(at[0], at[3])]
    assert at[0] == at[1] == at[2] and len(at[0]) == 3 and len(set((round(x, 2), round(y, 2)) for x, y in shift)) == 1
    assert sum(len(p) for _, _, t, p in rows[3] if t.startswith("M5")) == M.P["thrust"]["bolts"] == 3
