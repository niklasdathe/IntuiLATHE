"""Fails when a committed result.json differs from a fresh run (rounding noise allowed)."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
bad = []
for f in sorted(ROOT.glob("**/result.json")):
    old = json.loads(subprocess.check_output(["git", "show", f"HEAD:./{f.relative_to(ROOT)}"], cwd=ROOT))
    new = json.loads(f.read_text())
    for key, v in new["metrics"].items():
        if abs(v - old["metrics"].get(key, 1e99)) > 2e-3 * max(1.0, abs(v)):
            bad.append(f"{f.parent.name} {key}: committed {old['metrics'].get(key)}, now {v}")
print("\n".join(bad) or "scores up to date")
sys.exit(bool(bad))
