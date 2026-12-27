"""Plans every part of own_parts/parts.py in IntuiCAM for the Intui lathe and keeps the best plan.

python3 -m own_parts.plan [part ...]   needs SOLIDCRAFT_CLI and INTUICAM (path of the `intuicam` program); writes own_parts/plans.json and out/own_parts/

Two tool sets are tried: the standard set as it ships, and with the drills and the boring bar of params/own_parts.yaml added. IntuiCAM simulates each plan, reads the posted program back
and simulates that again. A plan with a critical finding does not count.
"""
from __future__ import annotations

import copy
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from intuilathe import scene as S
from intuilathe.params import load
from intuilathe.sclib import emit, run_script

from . import parts as Q

Y = load("own_parts")
OUT = S.OUT / "own_parts"
HERE = Path(__file__).parent
SETUPS = ("off", "auto", "two")
RANK = {"critical": 1000, "incomplete": 10, "quality": 0, "note": 0}


def intuicam(*args):
    exe = os.environ.get("INTUICAM") or "intuicam"
    return subprocess.run([exe, *map(str, args)], capture_output=True, text=True, timeout=300)


def step(name, s):
    f = OUT / f"{name}.step"
    run_script(emit(Q.body(name, s), name), str(OUT / f"{name}.json"), outs=[str(f)])
    return f


def with_drills(project):
    """The project with the extra drills beside the 5 mm drill in its station, and a spotting drill of 8 mm in the sleeve of the centre drill, so that breaking the edge
    of a hole needs no change by hand."""
    p = json.loads(project.read_text())
    lib = p["settings"]["tools"]
    like = next(t for t in lib["tools"] if t["id"] == "is-drill-5.0")
    pocket = next(q["pocket"] for q in lib["stations"] if q["tool"] == like["number"])
    for i, d in enumerate(Y["extra_drills"]):
        t = copy.deepcopy(like)
        t.update(id=f"is-drill-{d['d']}", name=f"Drill {d['d']} mm DIN 1897, ER20 chuck", number=60 + i)
        t["kind"].update(diameter=d["d"], flute_length=float(d["flute_l"]))
        t["kind"]["holder"]["stickout"] = d["flute_l"] + 4.0
        lib["tools"].append(t)
        lib["stations"].append({"tool": 60 + i, "pocket": pocket})
    spot, centre = (next(t for t in lib["tools"] if t["id"] == k) for k in ("is-spot", "is-centre"))
    spot.update(name="Spotting drill 8 mm 90 deg, sleeve 20/8")
    spot["kind"].update(diameter=8.0, flute_length=20.0, holder=copy.deepcopy(centre["kind"]["holder"]))
    place = {q["tool"]: q for q in lib["stations"]}
    place[spot["number"]]["pocket"] = place[centre["number"]]["pocket"]
    b, bar = Y["extra_bar"], copy.deepcopy(next(t for t in lib["tools"] if t["id"] == "is-bore"))
    k, x = bar["kind"], b["d"] / bar["kind"]["body"]["h"]
    bar.update(id="is-bore-10", name="A10K-SCLCR06 boring bar 10 mm, sleeve 20/10", number=71)
    k.update(holder="A10K-SCLCR06", min_bore_diameter=b["min_bore"])
    edge = k["body"]["plan"]                                                            # [behind the tip, from, to]: head, bar, collar of the sleeve
    k["body"].update(h=b["d"], b=b["d"], f=b["f"], l1=b["out"] + 5.0, l2=round(16 * x, 1), source="params/own_parts.yaml extra_bar",
                     plan=[[0.5, edge[0][1], b["f"] + b["d"] / 2], [b["out"] - .4, edge[0][1], b["f"] + b["d"] / 2], [b["out"] - .4, b["f"] - 13.0, b["f"] + 13.0], [b["out"] + 4.6, b["f"] - 13.0, b["f"] + 13.0]])
    lib["tools"].append(bar)
    lib["stations"].append({"tool": 71, "pocket": next(q["pocket"] for q in lib["stations"] if q["tool"] == 7)})
    f = project.with_name(project.stem + "_drills.intuicam")
    f.write_text(json.dumps(p))
    return f


def flags(q, turn=False):
    od, bore = q["stock"]
    a = ["--machine", "intui-lathe", "--tools", "intui-standard", "--material", q["material"]]
    a += ["--stock-form", "tube", "--stock-inner-diameter", bore] if bore else []
    a += ["--finished-bar"] if q.get("finished") else ["--stock-diameter", od]
    for t in q.get("threads", []):
        a += ["--thread", t]
    return a + (["--flip"] if turn else [])


def read(text):
    """Findings, cycle time and operations from what IntuiCAM prints."""
    out = {"findings": {k: [] for k in RANK}, "operations": [], "cycle_s": None, "stock": None}
    for l in text.splitlines():
        w = l.split()
        if not w:
            continue
        if w[0] == "stock":
            out["stock"] = " ".join(w[1:])
        elif w[0].isdigit() and len(w) > 4:
            i = next((k for k, x in enumerate(w) if x[0] == "T" and x[1:].isdigit()), None)
            if i:
                out["operations"].append([" ".join(w[1:i]), w[i], float(w[-1])])
        elif l.startswith(("cycle time", "total cycle time")):
            out["cycle_s"] = float(w[w.index("time") + 1])
        elif w[0].lower() in RANK and " ".join(w[1:]) not in out["findings"][w[0].lower()]:
            out["findings"][w[0].lower()].append(" ".join(w[1:]))
        elif w[0] == "setup" and len(w) > 1 and w[1].isdigit():
            out["setups"] = int(w[1])
    out.setdefault("setups", 1)
    return out


FREED = re.compile(r"PARTIAL PARTING.*to Ø([0-9.]+) mm remains")


def separated(r, s):
    """Takes the partial parting cut out of the findings when the bore is wider than what the blade leaves: the part is loose then (IntuiCAM counts it as attached).
    Otherwise the part has to be sawn off: r["saw"]."""
    back = s["outer"][0][0]
    bore = max((q[2] for q in s["bore"] if abs(q[0] - back) < 1e-6), default=0.0)
    keep = []
    for l in r["findings"]["incomplete"]:
        if "PARTIAL PARTING" not in l:
            keep.append(l)
        elif not ((m := FREED.search(l)) and float(m[1]) < bore):
            r["saw"] = True
    r["findings"]["incomplete"] = keep


def score(r):
    return sum(RANK[k] * len(v) for k, v in r["findings"].items()) + r.get("saw", False), r["cycle_s"] or 1e9


def plan(name, s, q):
    f, tries = step(name, s), []
    for turn in (False, True):                                                          # the other end first only when something is left this way
        if turn and tries and min(score(t)[0] for t in tries) == 0:
            break
        for tools in ("standard", "drills"):
            for setups in SETUPS:
                if any(t["tools"] == tools and t["turned"] == turn and score(t)[0] == 0 for t in tries):
                    break
                tag = f"{name}.{setups}.{tools}{'.turned' if turn else ''}"
                src, a = f, [*flags(q, turn), "--keep-end"][: None if not turn else -1]
                pro = OUT / f"{tag}.intuicam"
                if tools == "drills" or q.get("pull_out"):
                    first = intuicam("plan", f, *a, "--multi-setup", setups, "--release-unverified", "--project", pro)
                    if first.returncode or not pro.exists():
                        continue
                    src, a = with_drills(pro) if tools == "drills" else pro, []
                    if "pull_out" in q:                                                 # bar further out of the jaws, so that the tools beside the one that cuts clear them
                        p = json.loads(src.read_text())
                        p["settings"]["analysis"]["stock"]["parting_clearance"] = float(q["pull_out"])
                        src = src.with_name(f"{tag}_out.intuicam")
                        src.write_text(json.dumps(p))
                r = intuicam("plan", src, *a, "--multi-setup", setups, "--release-unverified", "--json", OUT / f"{tag}.plan.json", "-o", OUT / f"{tag}.ngc", "--project", pro)
                (OUT / f"{tag}.txt").write_text(r.stdout + r.stderr)
                if r.returncode:
                    continue
                t = read(r.stdout)
                t.update(tools=tools, turned=turn, asked=setups, tag=tag)
                separated(t, s if not turn else Q._turn(s))
                if t["cycle_s"]:
                    tries.append(t)
    if not tries:
        return {"error": (OUT / f"{name}.off.standard.txt").read_text()[-300:]}
    best = min(tries, key=score)
    best["standard_set"] = any(score(t)[0] <= score(best)[0] for t in tries if t["tools"] == "standard")
    return best


def main(only=()):
    OUT.mkdir(parents=True, exist_ok=True)
    sec = Q.sections()
    todo = [k for k in sec if not only or k in only]
    with ThreadPoolExecutor(os.cpu_count() or 4) as ex:
        got = dict(zip(todo, ex.map(lambda k: plan(k, sec[k], Y["parts"][k]), todo)))
    f = HERE / "plans.json"
    old = json.loads(f.read_text()) if only and f.exists() else {}
    f.write_text(json.dumps({k: {**old, **got}[k] for k in sec if k in {**old, **got}}, indent=1, ensure_ascii=False) + "\n")
    for k, r in got.items():
        if "error" in r:
            print(f"{k:18} FAILED {r['error']}")
            continue
        print(f"{k:18} {r['cycle_s']:5.0f} s  {r['setups']} setup  {r['tools']:8} {'turned ' if r['turned'] else ''}crit {len(r['findings']['critical'])} inc {len(r['findings']['incomplete'])}{' SAW' if r.get('saw') else ''}{'' if r['standard_set'] else ' needs more tools'}")
        for l in r["findings"]["critical"] + r["findings"]["incomplete"]:
            print("      ", l[:260])


if __name__ == "__main__":
    main(sys.argv[1:])
