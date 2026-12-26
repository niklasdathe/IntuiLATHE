"""Parts list of the whole lathe: python3 -m design.parts_list   writes docs/parts-list.md

Sheets come from the cutting files (design/flat/flat.json), screws of covers from design/fastening.py, those of rails, supports and headstock from design/holes.py, cables from
params/cables.yaml, everything else from params/parts.yaml, which takes maker and model from the other params files. Each body of the model belongs to one row, so nothing is
forgotten: `unlisted` names what is missing. Nothing is bought or built.
"""
from __future__ import annotations

import json
import re
from collections import Counter

from intuilathe.params import ROOT, load

P = load("parts")


def kind_of(text):
    """Maker and model: the text itself, or what stands in another params file under "@file:path"."""
    if not text.startswith("@"):
        return text
    name, path = text[1:].split(":")
    v = load(name)
    for k in path.split("."):
        v = v[k] if k in v else v[int(k)]
    return str(v)


def rows():
    return [(module, r) for module, rs in P["modules"].items() for r in rs]


def owner(body):
    """Every row a body of the model belongs to."""
    n = body.split(".")[0] if not re.fullmatch(P["cables"], body) else body
    found = [k for k in ("sheets", "cables", "screws", "not_parts") if re.fullmatch(P[k], n) or re.fullmatch(P[k], body)]
    return found + [r["what"] for _, r in rows() if r["bodies"] and re.fullmatch(r["bodies"], n)]


def bodies():
    from . import enclosure as E
    return sorted({p[0] for p in E.scene("cut")})


def unlisted(names=None):
    """Bodies on no row or on more than one."""
    return {n: o for n in names or bodies() if len(o := owner(n)) != 1}


def screws():
    """{(thread, how it holds): count}: covers and small parts, then rails, supports, nut and headstock."""
    from . import concept as C, fastening as F, holes as H
    out = Counter((s.thread, s.how) for s in F.screws())
    for h in [*H.bed(C), *H.saddle(C)]:
        out[h.thread, "tap"] += 1
    return out


def main():
    sheets = json.loads((ROOT / "design" / "flat" / "flat.json").read_text())
    sheets = sheets.get("parts", sheets) if isinstance(sheets, dict) else sheets
    out = ["# Parts list", "", "Written by `python3 -m design.parts_list` from the model and the params files. Nothing is bought or built, and no shop has seen the drawings.",
           "Prices: [cost-options.md](cost-options.md). Cables: [cables-list.md](cables-list.md). *Ours* means: made after our drawings or files.", ""]
    for module in P["modules"]:
        out += [f"## {module}", "", "| Pieces | Part | Type or material | |", "|---|---|---|---|"]
        out += [f"| {r['n']} | {r['what']} | {kind_of(r['type'])} | {'; '.join(q for q in ('ours' if r.get('made') else '', r.get('note', '')) if q)} |" for m, r in rows() if m == module] + [""]
    n, kg = sum(s["pieces"] for s in sheets), sum(s["pieces"] * s["kg"] for s in sheets)
    out += ["## Sheets and plates", "", f"{len(sheets)} shapes, {n} pieces, {kg:.0f} kg (calculated). All ours, laser-cut and bent, steel. Cutting files: `python3 -m design.flat`.", "",
            "| Pieces | Part | Thickness mm | Blank mm | Bends | kg each | Held by |", "|---|---|---|---|---|---|---|"]
    out += [f"| {s['pieces']} | {s['name'].replace('_', ' ')} | {s['thickness_mm']} | {s['blank_mm'][0]:.0f} x {s['blank_mm'][1]:.0f} | {len(s['bends_deg'])} | {s['kg']:.2f} | {s['held']} |" for s in sheets] + [""]
    out += ["## Screws and rivets", "", "Those of bought parts, turret and tailstock stand with their part. Lengths: `clamp` and `bite` in `design/fastening.py`.", "", "| Pieces | Thread | Holds in |", "|---|---|---|"]
    out += [f"| {k} | {t} | {({'tap': 'thread in the part', 'rivet': 'blind rivet', 'nut': 'nut'}).get(how, how)} |" for (t, how), k in sorted(screws().items())] + [""]
    (ROOT / "docs" / "parts-list.md").write_text("\n".join(out))
    print(len(rows()), "rows,", len(sheets), "sheets,", sum(screws().values()), "screws; not on exactly one row:", unlisted() or "none")


if __name__ == "__main__":
    main()
