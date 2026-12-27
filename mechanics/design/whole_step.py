"""The whole lathe as one STEP file, every body under its own name: python3 -m design.whole_step FILE.step [pose]

Everything the model holds, cables and screws included, without the work and the light of the scanner. Frame of the bed: ISO 841, z = 0 at the nose flange of the spindle,
+Z to the tailstock, +X up the slope, +Y out of the bed, millimetres. The file is large and can be made again at any time, so it does not go into the repository.
Which row of the parts list a body stands on: `owner` in design/parts_list.py.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

from intuilathe.scene import OUT
from intuilathe.sclib import emit, run_script

from . import enclosure as E

LEFT_OUT = r"work|scan_beam"


def main(argv):
    path, pose = Path(argv[0]).resolve(), argv[1] if len(argv) > 1 else "cut"
    bodies = [p for p in E.scene(pose) if not re.fullmatch(LEFT_OUT, p[0])]
    run_script([c for n, p, A, _ in bodies for c in emit(p, n, A)], str(OUT / "whole.json"), outs=[str(path)], extra=["--validation", "off"])
    text = path.read_text()
    print(len(bodies), "bodies,", sum(text.count(f"{k}(") for k in ("MANIFOLD_SOLID_BREP", "BREP_WITH_VOIDS")), "solids,", round(path.stat().st_size / 1e6, 1), "MB")


if __name__ == "__main__":
    main(sys.argv[1:])
