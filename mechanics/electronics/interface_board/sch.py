"""Schematic and project files of the interface board from design.py: python3 sch.py <kicad symbols dir>

Every pin gets a short wire and the name of its net; blocks are laid out by themselves."""
import json
import math
import os
import re
import sys
import uuid

import design as D
import sx
from sx import Q, find

HERE = os.path.dirname(os.path.abspath(__file__))
NS = uuid.UUID("0c4b6c1e-7a0f-4f7e-9f7d-196196196196")
G = 2.54
SIZE = (815.0, 345.0)
O = D.OUTPUTS
_ok = lambda *i: [f"OK{k + 1}" for k in i]
_in = lambda i: [f"R{20 + i}", f"D{20 + i}", f"OK{i + 1}"]
BLOCKS = [                                 # title, left edge and width in grid steps, parts in reading order
    ("Ribbon cables to the Mesa 7C81, pull-ups: a pulled cable reads as off", 4, 52, ["J1", "J2", *(f"R{i}" for i in range(70, 81))]),
    ("Supply: 24 V with guard against swapped wires, two fuses, 5 V", 4, 52, ["J3", "Q1", "R50", "R51", "D1", "C1", "F1", "F2", "C2", "D9", "F3", "R67", "R68", "C12", "H1", "H2", "H3", "H4"]),
    ("Pulses: line drivers for X and Z, 5 V buffer for turret and couplers", 58, 56, ["U2", "C4", "U1", "C3", "R64", "R65", "J15"]),
    ("Drives (JST PHD), RS485", 58, 56, ["J5", "J6", "J7", "J16", "R66"]),
    ("Spindle speed: PWM inverted, two filters, follower, 0 to 5 V", 58, 56, ["U6", "R60", "C10", "R61", "C11", "R62", "U7", "R63", "C5", "C6"]),
    ("24 V inputs", 116, 56, [x for i in D.INPUTS for x in _in(i)] + ["J12"]),
    ("Stop circuit without software: latch, stop button, relay, contactor, twice", 116, 56, ["J10", "J11", "K1", "D7", "K2", "D8", "J8", "D4", "D5"]),
    ("Outputs, on while the pin is low", 174, 56, [x for i in O for x in _in(i)] + ["R24", "OK5", "OK6"]),
    ("Transistors: latch, common return of the contactors, pump, brake of X", 174, 56, ["R40", "R44", "Q3", "D3", "R41", "R45", "Q4", "R42", "R46", "Q2", "D2", "J4", "R52", "R53", "Q5", "D6", "J9"]),
    ("Spindle encoder: filter, Schmitt buffer", 232, 84, ["J13", *(x for i in range(3) for x in (f"R{81 + i}", f"R{86 + i}", f"C{20 + i}")), "U3", "C30", "U4", "C31", "R91", "R92", "R93"]),
    ("Hand wheel, its switch, two spare inputs", 232, 84, ["J14", *(x for i in (3, 4) for x in (f"R{81 + i}", f"R{86 + i}", f"C{20 + i}")), "U5", "C32", "R94", "R95", *(x for i in range(4) for x in (f"R{96 + i}", f"C{25 + i}"))]),
]


def lib_symbol(symdir, lib_id):
    lib, name = lib_id.split(":")
    with open(os.path.join(symdir, lib + ".kicad_sym"), encoding="utf8") as f:
        by = {str(s[1]): s for s in find(sx.load(f.read()), "symbol")}
    s = by[name]
    ext = find(s, "extends")
    if ext:
        base = by[str(ext[0][1])]
        props = {str(p[1]): p for p in find(base, "property")} | {str(p[1]): p for p in find(s, "property")}
        body = [x for x in base[2:] if not (isinstance(x, list) and x[0] in ("property", "symbol", "extends"))]
        parts = []
        for u in find(base, "symbol"):
            u = list(u)
            u[1] = Q(re.sub(r"^.*?(_\d+_\d+)$", name + r"\1", str(u[1])))
            parts.append(u)
        s = ["symbol", Q(name), *body, *props.values(), *parts]
    s = list(s)
    s[1] = Q(lib_id)
    return s


def units(sym):
    """{unit: [(number, x, y, angle)]}; unit 0 pins belong to every unit."""
    out = {}
    for u in find(sym, "symbol"):
        k = int(re.search(r"_(\d+)_(\d+)$", str(u[1])).group(1))
        for p in find(u, "pin"):
            a = find(p, "at")[0]
            out.setdefault(k, []).append((str(find(p, "number")[0][1]), float(a[1]), float(a[2]), int(float(a[3]))))
    return out


def uid(*k):
    return Q(uuid.uuid5(NS, "/".join(map(str, k))))


def font(size=1.27, *just):
    return ["effects", ["font", ["size", str(size), str(size)]], *([["justify", *just]] if just else [])]


def layout(libs):
    """{ref: [(unit, x, y)]} in mm and the block frames: rows of parts inside every block, blocks below each other in their column."""
    where, frames, y_of = {}, [], {}
    for title, x0, width, refs in BLOCKS:
        top = max([y for x, y in y_of.items() if x0 <= x < x0 + width] or [6])
        x, y, row = x0 + 1, top + 4, 0
        for ref in refs:
            p = D.PARTS[ref]
            U = units(libs[p["sym"]])
            for unit in [k for k in sorted(U) if k] or [1]:
                pins = U.get(unit, []) + U.get(0, [])
                lab = lambda n: 0.52 * len(p["nets"].get(n, "")) + 1.6
                side = lambda a: max([lab(n) for n, *_, ang in pins if ang == a] or [0])
                xs, ys = [q[1] / G for q in pins], [q[2] / G for q in pins]
                left, right = max(-min(xs) + side(0), 1.5), max(max(xs) + side(180), 1.5)
                if not p["sym"].startswith(("74", "Conn", "Interface", "Relay", "Isolator")):
                    right = max(right, 1.4 + 0.5 * len(p["value"]))
                up, down = max(ys) + side(270) + 1.6, -min(ys) + side(90) + (1.6 if p["sym"].startswith(("Conn", "Isol", "74", "Trans", "Ampl")) else 0.4)
                if x + left + right > x0 + width - 1:
                    x, y, row = x0 + 1, y + row + 0.6, 0
                where.setdefault(ref, []).append((unit, round(x + left) * G, None, up, y))
                row = max(row, up + down)
                x += math.ceil(left + right) + 1
        for ref in refs:                   # parts of a row hang from its top
            where[ref] = [w if w[2] is not None else (w[0], w[1], round(w[4] + w[3]) * G) for w in where[ref]]
        y_of[x0] = y + row + 1.5
        frames.append((x0, top + 0.8, x0 + width, y + row + 0.8, title))
    assert max(f[3] for f in frames) * G < SIZE[1] - 5, [(f[4][:12], round(f[1]), round(f[3])) for f in frames]
    return where, frames


def build(symdir):
    libs = {}
    for k in [p["sym"] for p in D.PARTS.values()] + ["power:GND", "power:PWR_FLAG"]:
        if k not in libs:
            libs[k] = lib_symbol(symdir, k)
    root, count = uid("root"), [0]
    where, frames = layout(libs)
    doc = ["kicad_sch", ["version", "20250114"], ["generator", Q("intuilathe")], ["generator_version", Q("9.0")], ["uuid", root], ["paper", Q("User"), f"{SIZE[0]:g}", f"{SIZE[1]:g}"],
           ["title_block", ["title", Q(D.TITLE)], ["date", Q("2026-12-26")], ["rev", Q("0.1")], ["company", Q("Design only: not built or measured")],
            ["comment", "1", Q("Generated by mechanics/electronics/interface_board (design.py); IntuiLATHE issue 196")]], ["lib_symbols", *libs.values()]]

    def place(lib, ref, val, unit, x, y, fp="", part="", rot=0, power=False):
        s_ = units(libs[lib])
        pins = s_.get(unit, []) + s_.get(0, [])
        ys = [p[2] for p in pins]
        small = lib.startswith(("Device:", "Diode:", "Mechanical:"))
        flat = small and max(ys) - min(ys) < 1

        def prop(k, v, hide=False):
            first = k == "Reference"
            if small and not flat:
                px, py, j = x + 2.2, y + (-1 if first else 1), ["left"]
            elif flat:
                px, py, j = x, y + (-2.4 if first else 2.6), []
            else:
                px, py, j = x, (y - max(ys) - 3.2 if first else y - min(ys) + 3.6), []
                if power or lib.startswith("Relay"):
                    py = y + (-9.5 if first else 9.5)
            return ["property", Q(k), Q(v), ["at", f"{px:g}", f"{py:g}", "0"], *([["hide", "yes"]] if hide else []), font(1.27, *j)]
        s = ["symbol", ["lib_id", Q(lib)], ["at", f"{x:g}", f"{y:g}", str(rot)], ["unit", str(unit)], ["exclude_from_sim", "no"], ["in_bom", "no" if power or ref.startswith("H") else "yes"],
             ["on_board", "yes"], ["dnp", "no"], ["uuid", uid("sym", ref, unit)], prop("Reference", ref, power), prop("Value", val, power), prop("Footprint", fp, True)]
        if part:
            s.append(prop("Part", part, True))
        s += [["pin", Q(n), ["uuid", uid("pin", ref, unit, n)]] for u in units(libs[lib]).values() for n, *_ in u]
        s.append(["instances", ["project", Q(D.NAME), ["path", Q("/" + root), ["reference", Q(ref)], ["unit", str(unit)]]]])
        doc.append(s)

    def power(lib, x, y, rot=0):
        count[0] += 1
        place(lib, ("#FLG" if "FLAG" in lib else "#PWR") + f"{count[0]:03d}", lib.split(":")[1], 1, x, y, rot=rot, power=True)

    def wire(a, b):
        doc.append(["wire", ["pts", ["xy", f"{a[0]:.6g}", f"{a[1]:.6g}"], ["xy", f"{b[0]:.6g}", f"{b[1]:.6g}"]], ["stroke", ["width", "0"], ["type", "default"]], ["uuid", uid("w", *a, *b)]])

    def label(net, x, y, ang):
        doc.append(["label", Q(net), ["at", f"{x:.6g}", f"{y:.6g}", str(ang)], font(1.27, "right" if ang in (180, 270) else "left", "bottom"), ["uuid", uid("l", net, x, y)]])
    for ref, p in D.PARTS.items():
        U = units(libs[p["sym"]])
        for unit, X, Y in where[ref]:
            X, Y = round(X, 4), round(Y, 4)
            place(p["sym"], ref, p["value"], unit, X, Y, p["fp"], p["part"])
            for n, px, py, pa in U.get(unit, []) + U.get(0, []):
                x, y, out = round(X + px, 4), round(Y - py, 4), (pa + 180) % 360
                if n not in p["nets"]:
                    assert n in D.NC.get(ref, []), (ref, n)
                    doc.append(["no_connect", ["at", f"{x:.6g}", f"{y:.6g}"], ["uuid", uid("nc", ref, n)]])
                    continue
                e = (round(x + round(math.cos(math.radians(out))) * G, 4), round(y - round(math.sin(math.radians(out))) * G, 4))
                wire((x, y), e)
                if p["nets"][n] == "GND":
                    power("power:GND", *e, {270: 0, 90: 180, 0: 90, 180: 270}[out])
                else:
                    label(p["nets"][n], *e, out)
    for i, net in enumerate(D.FED):
        x, y = round((8 + 7 * i) * G, 4), round(112 * G, 4)
        power("power:PWR_FLAG", x, y)
        wire((x, y), (x, round(y + G, 4)))
        power("power:GND", x, round(y + G, 4)) if net == "GND" else label(net, x, round(y + G, 4), 270)
    for x0, y0, x1, y1, t in frames:
        doc.append(["rectangle", ["start", f"{x0 * G:g}", f"{y0 * G:g}"], ["end", f"{x1 * G:g}", f"{y1 * G:g}"], ["stroke", ["width", "0.2"], ["type", "dash"]],
                    ["fill", ["type", "none"]], ["uuid", uid("b", x0, y0)]])
        doc.append(["text", Q(t), ["exclude_from_sim", "no"], ["at", f"{(x0 + 0.6) * G:g}", f"{(y0 + 1.6) * G:g}", "0"], font(2.0, "left", "bottom"), ["uuid", uid("t", x0, y0)]])
    doc.append(["sheet_instances", ["path", Q("/"), ["page", Q("1")]]])
    with open(os.path.join(HERE, D.NAME + ".kicad_sch"), "w", encoding="utf8") as f:
        f.write(sx.dump(doc) + "\n")
    cls = lambda n, w, pr: dict(name=n, clearance=0.15, track_width=w, via_diameter=0.7, via_drill=0.3, microvia_diameter=0.3, microvia_drill=0.1, diff_pair_gap=0.25, diff_pair_width=0.2,
                                diff_pair_via_gap=0.25, priority=pr)
    widths = sorted(set(D.WIDE.values()))
    pro = dict(board=dict(design_settings=dict(rules=dict(min_resolved_spokes=1, min_clearance=0.15, min_track_width=0.2, min_via_diameter=0.6, min_through_hole_diameter=0.3,
                                                          min_copper_edge_clearance=0.2, min_hole_to_hole=0.25, min_via_annular_width=0.13))),
               net_settings=dict(meta=dict(version=4), classes=[cls("Default", 0.2, 2147483647), *(cls(f"W{int(x * 1000)}", x, i) for i, x in enumerate(widths))],
                                 netclass_patterns=[dict(netclass=f"W{int(x * 1000)}", pattern=n if n == "GND" else "/" + n) for n, x in D.WIDE.items()]),
               meta=dict(filename=D.NAME + ".kicad_pro", version=3), schematic=dict(), sheets=[[str(root), "Root"]])
    with open(os.path.join(HERE, D.NAME + ".kicad_pro"), "w", encoding="utf8") as f:
        f.write(json.dumps(pro, indent=1) + "\n")


if __name__ == "__main__":
    build(sys.argv[1])
