"""The overlap check must never report a design as clean that it has not looked at."""
import pytest

from intuilathe import scene
from intuilathe.sclib import Part

FULL = {"budget_exceeded": False, "truncated": False, "pairs_not_checked": 0, "unchecked": 0, "skipped_pairs": 0}
CANARY = {"a": "canary_a", "b": "canary_b", "volume_mm3": 500.0}


def answer(monkeypatch, tmp_path, result):
    monkeypatch.setattr(scene, "OUT", tmp_path)
    # the CLI prints a list with one entry per command, the check last
    monkeypatch.setattr(scene, "run_script", lambda cmds, *a, **k: [{}] * (len(cmds) - 1) + [result] if "interferences" in result else result)
    parts = []
    for n, x in (("p", 0), ("q", 5)):
        P = Part(n, kind="bought", color="#ffffff")
        P.box([x, 0, 0], [x + 10, 10, 10])
        parts.append((n, P, None, n))
    return scene.interference(parts, 45.0, "test")


def test_reports_what_the_cad_program_found(monkeypatch, tmp_path):
    # Reference: two 10 mm cubes shifted by 5 mm share 5 x 10 x 10 = 500 mm3
    r = {**FULL, "interferences": [CANARY, {"a": "p", "b": "q", "volume_mm3": 500.0}]}
    assert answer(monkeypatch, tmp_path, r) == [("p", "q", 500.0)]


@pytest.mark.parametrize("bad", [
    {"raw": "", "stderr": "killed"},                                                              # unreadable answer
    {**FULL, "budget_exceeded": True, "pairs_not_checked": 40, "interferences": [CANARY]},      # out of time
    {**FULL, "interferences": []},                                                 # known overlap missing
    {"interferences": [CANARY]},                                                   # no word on completeness
])
def test_incomplete_run_is_an_error(monkeypatch, tmp_path, bad):
    # No outside reference: regression test for the version 3 check that passed with a 77 cm3 overlap in it (2026-12-22)
    with pytest.raises(RuntimeError):
        answer(monkeypatch, tmp_path, bad)
