"""Workshop drawings of the milled plates and blocks (design/plates.py)."""
import re

import pytest

pytest.importorskip("manifold3d")
from design import bought, concept as C, holes, plates as P  # noqa: E402


def table(name):
    return P.PARTS[name]().table()


def count(name, text):
    return sum(len(pts) for _, _, t, pts in table(name) if t.startswith(text))


def test_every_sheet_is_written():
    # Reference: none, bookkeeping
    for n in P.PARTS:
        for end in ("pdf", "png", "step"):
            assert (P.HERE / f"{n}.{end}").stat().st_size > 1000, (n, end)


def test_grids_cover_each_point_once():
    # Reference: by hand: a 2 x 2 square and one point alone
    assert sorted(P.grids([(0, 0), (5, 0), (0, 7), (5, 7), (9, 7.5)])) == [((0, 5), [0, 7]), ((9,), [7.5])]


@pytest.mark.parametrize("name", list(P.PARTS))
def test_no_hole_is_missing_in_the_table(name):
    # Reference: none, bookkeeping: each round cut of the solid is in one row; a slot has two of them, a sunk hole too
    s = P.PARTS[name]()
    axes = {tuple(round(float(q), 1) for j, q in enumerate(s.R @ b) if abs((s.R @ u)[j]) < .5) + (int(abs((s.R @ u)[2]) > .5),) for b, u, *_ in P.cylinders(s.body)}
    assert sum(len(pts) * (2 if t.startswith("slot") else 1) for _, _, t, pts in s.table()) == len(axes)


def test_saddle_has_the_screws_of_rails_and_carriages():
    # Reference: HIWIN HG series: rail HGR15 holes every 60 mm for M4, block HGW/HGH 20 four M5 each, as in params/bought_parts.yaml
    n = len(bought.rail_holes(bought.B["guides"]["15"], C.M.XR_X[1] - C.M.XR_X[0]))
    assert count("saddle", "M4 through") == 2 * n
    assert count("saddle", "Ø5.5 through, sunk Ø10 x 14.5") == 4 * 4
    x = [q for _, _, t, pts in table("saddle") if t.startswith("Ø5.5 through, sunk Ø10 x 14.5") for q in pts]
    a, b = sorted({p[0] for p in x})[:2]
    assert b - a == pytest.approx(bought.B["guides"]["20"]["c"])


def test_thread_names_fit_the_drilled_diameters():
    # Reference: ISO 965 core drills as in design/holes.py (M4 3.3, M5 4.2, M6 5.0), M3 2.5
    core = {f"{d:g}": t for t, d in {**holes.CORE, "M3": 2.5}.items()}
    for f in P.PARTS.values():
        s = f()
        for said in (s.say, s.side_say):
            for key, text in said.items():
                m = re.match(r"M\d+", text)
                if m and key.split(" ")[0] != "8.1":
                    assert core[key.split(" ")[0]] == m[0], (s.name, key, text)
