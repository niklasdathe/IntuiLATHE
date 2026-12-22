"""Evaluates a concept against params/requirements.yaml.

A concept is a Python module `concepts/<id>/concept.py` with:
  NAME, SUMMARY (str)
  build_model(z_from_jaws=40.0) -> (Model, tool_node, work_node, point)
  STRUCTURE_GROUPS: set of Model groups that count as the stationary structure and saddles
  mass_structure_kg() -> float      stationary structure, empty
  cost() -> cost.Cost               stationary structure, inspected, ready for motion parts
  delta_cost_eur() -> list[(what, eur)]   extra or saved cost elsewhere against components.yaml
  CLAIMS: {req id: {"ok": bool, "value": str, "evidence": calculated|catalogue|sketch|open}}
  scene(pose) -> list[(name, sclib.Part, matrix or None, group)]   pose: "cut" | "scan" | "master" | "tailstock"
"""
from __future__ import annotations

import importlib.util
import json
import sys

from .loop import cutting_modes, flexibility, stable_depth, under_load
from .params import ROOT, load


def folder(cid: str):
    """concepts/<id>, or the chosen design in design/."""
    return ROOT / "design" if cid == "design" else ROOT / "concepts" / cid


def load_concept(cid: str):
    p = folder(cid) / "concept.py"
    spec = importlib.util.spec_from_file_location(f"concept_{cid}", p)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def evaluate(cid: str) -> dict:
    return score(load_concept(cid), cid)


def score(c, cid: str) -> dict:
    """Scores an object with the concept interface above."""
    m, tool, work, pt = c.build_model()
    C, owners = flexibility(m, tool, work, pt)
    unknown = set(c.STRUCTURE_GROUPS) - {g for _, g, *_ in m.elems}
    if unknown:
        raise ValueError(f"{cid}: STRUCTURE_GROUPS not in the model: {unknown}")
    b = stable_depth(m, tool, work, pt)
    fn, _ = m.modes(12)
    cost = c.cost()
    val = {
        "k_xx": 1 / C[0, 0], "k_yy": 1 / C[1, 1], "k_zz": 1 / C[2, 2],
        "c_xx_structure": sum(v for g, v in owners[0].items() if g in c.STRUCTURE_GROUPS),
        "b_lim": min(b.values()), "f1": float(fn[0]),
        "f1_cut": cutting_modes(m, tool, work, pt)[0][0],
        "mass_structure": c.mass_structure_kg(),
        "cost_1": cost.total(1), "cost_10": cost.total(10), "cost_100": cost.total(100), "cost_1000": cost.total(1000),
        "sides": cost.sides(), "setups": cost.setups(),
        "delta_eur": sum(e for _, e in c.delta_cost_eur()),
    }
    rows = []
    for r in load("requirements")["requirements"]:
        if r["check"] == "claim":
            cl = c.CLAIMS.get(r["id"])
            st = "open" if cl is None or cl["evidence"] == "open" else ("pass" if cl["ok"] else "fail")
            rows.append({"id": r["id"], "name": r["name"], "status": st, "mandatory": r["mandatory"],
                         "value": cl["value"] if cl else "no claim", "evidence": cl["evidence"] if cl else "open"})
        else:
            v = val[r["check"]]
            ok = v >= r["min"] if "min" in r else v <= r["max"]
            rows.append({"id": r["id"], "name": r["name"], "status": "pass" if ok else "fail", "mandatory": r["mandatory"],
                         "value": round(float(v), 4), "evidence": "calculated"})
    cases = {n: [round(float(x), 2) for x in under_load(m, tool, work, pt, q)] for n, q in load("jobs")["load_cases"].items()}
    return {"id": cid, "name": c.NAME, "summary": c.SUMMARY, "metrics": {k: round(float(v), 4) for k, v in val.items()},
            "flexibility_um_per_N": C.round(5).tolist(), "modes_hz": fn.round(1).tolist(),
            "c_xx_owners": {k: round(v, 5) for k, v in sorted(owners[0].items(), key=lambda t: -t[1])},
            "b_lim": {k: round(v, 3) for k, v in b.items()},
            "displacement_um": cases, "cost_100": {k: round(v, 2) for k, v in cost.breakdown(100).items()},
            "rows": rows,
            "mandatory_fail": [r["id"] for r in rows if r["mandatory"] and r["status"] == "fail"],
            "mandatory_open": [r["id"] for r in rows if r["mandatory"] and r["status"] == "open"]}


def main(argv):
    ids = argv or sorted(p.name for p in (ROOT / "concepts").iterdir() if (p / "concept.py").exists()) + (["design"] if (ROOT / "design" / "concept.py").exists() else [])
    for cid in ids:
        r = evaluate(cid)
        out = folder(cid) / "result.json"
        out.write_text(json.dumps(r, indent=1) + "\n")
        print(f"== {cid}: {r['name']}")
        print("   " + "  ".join(f"{k}={v:.4g}" for k, v in r["metrics"].items()))
        print("   c_xx owners um/N: " + ", ".join(f"{k} {v:.4f}" for k, v in list(r["c_xx_owners"].items())[:8]))
        print("   modes Hz:", r["modes_hz"][:6], " b_lim", r["b_lim"])
        for q in r["rows"]:
            print(f"   {q['id']} {q['status']:4s} {'M' if q['mandatory'] else ' '} {q['name']}: {q['value']} ({q['evidence']})")


if __name__ == "__main__":
    main(sys.argv[1:])
