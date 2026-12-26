"""Place, route and pour the interface board. Run with KiCad's python: see build.sh.

pcb.py place <netlist.xml> <footprint dir> <out.dsn> [seed]  -> interface_board.kicad_pcb, unrouted
pcb.py finish <routed.ses>                             -> tracks imported, both grounds poured on all four layers
"""
import os
import random
import re
import sys
import xml.etree.ElementTree as ET

import pcbnew as P

import design as D

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, D.NAME + ".kicad_pcb")
mm = P.FromMM
SHORT = {"V24C": "24", "V24P": "24P", "V24IN": "+24V", "0V24": "0V", "GND": "G", "+5V": "+5V", "+5V_X": "5V", "CHASSIS": "PE"}
TITLES = {"J12": "PROBE", "J10": "LID", "J11": "STOP BUTTON", "J8": "CONTACTORS", "J9": "BRAKE", "J3": "SUPPLY", "J4": "PUMP", "J7": "SPINDLE DRIVE", "J5": "X DRIVE", "J6": "Z DRIVE",
          "J15": "TURRET", "J13": "ENCODER", "J14": "HAND WHEEL", "J16": "RS485"}
NAMES = {"J12": ["24", "IN", "0V"], "J10": ["24", "LC", "C+", "C-", "24", "MG"], "J11": ["1", "1'", "2", "2'"], "J8": ["K1", "K2", "RET", "24", "MC"], "J9": ["+", "-"],
         "J3": ["+24V", "0V", "GND", "+5V"], "J4": ["+", "-"], "J15": ["PU", "G", "DR", "G", "PE"], "J13": ["G", "A", "B", "Z"], "J14": ["5V", "G", "A", "B", "X", "Z", "S1", "S2"],
         "J16": ["5V", "G", "A", "B", "A", "B", "G"]}


def at(u, v):
    return P.VECTOR2I(mm(120 + u), mm(100 - v))


def text(b, s, u, v, layer, size=1.0):
    t = P.PCB_TEXT(b)
    t.SetText(s), t.SetPosition(at(u, v)), t.SetLayer(layer)
    t.SetTextSize(P.VECTOR2I(mm(size), mm(size))), t.SetTextThickness(mm(max(0.12, size * 0.15)))
    if layer == P.B_SilkS:
        t.SetMirrored(True)
    b.Add(t)


def area(b, name, layer, corners, net=None):
    """Ground pour, or without a net an area that keeps tracks and copper out."""
    z = P.ZONE(b)
    o = z.Outline()
    o.NewOutline()
    for u, v in corners:
        q = at(u, v)
        o.Append(q.x, q.y)
    z.SetLayer(layer), z.SetZoneName(name)
    if net is None:
        z.SetIsRuleArea(True), z.SetDoNotAllowTracks(True), z.SetDoNotAllowVias(True), z.SetDoNotAllowZoneFills(True)
        z.SetDoNotAllowPads(False), z.SetDoNotAllowFootprints(False)
    else:
        z.SetNet(b.FindNet(net)), z.SetLocalClearance(mm(0.25)), z.SetMinThickness(mm(0.25))
        z.SetThermalReliefGap(mm(0.3)), z.SetThermalReliefSpokeWidth(mm(0.5)), z.SetIslandRemovalMode(P.ISLAND_REMOVAL_MODE_ALWAYS)
    b.Add(z)


def ground(b, lay):
    for n, c in D.AREA.items():
        area(b, n, lay, c, net_name(n))


def net_name(n):
    """Nets with a power symbol have no slash in KiCad."""
    return n if n == "GND" else "/" + n


def place(net_xml, fpdir, dsn, seed=0):
    root = ET.parse(net_xml).getroot()
    if os.path.exists(PCB):
        os.remove(PCB)
    b = P.BOARD()
    b.SetCopperLayerCount(4)
    s = b.GetDesignSettings()
    s.SetBoardThickness(mm(D.BOARD_T))
    s.m_CopperEdgeClearance = mm(0.2)
    of = {}
    for n in root.iter("net"):
        ni = P.NETINFO_ITEM(b, n.get("name"))
        b.Add(ni)
        for k in n.iter("node"):
            of[(k.get("ref"), k.get("pin"))] = ni
    comp = {c.get("ref"): c for c in root.iter("comp")}
    order = list(D.PARTS.items())
    random.Random(int(seed)).shuffle(order)          # the router's result hangs on the order: another seed is another try
    for ref, p in order:
        lib, name = p["fp"].split(":")
        f = P.FootprintLoad(os.path.join(fpdir, lib + ".pretty"), name)
        assert f, p["fp"]
        f.SetFPID(P.LIB_ID(lib, name)), b.Add(f), f.SetReference(ref), f.SetValue(p["value"])
        u, v, rot = p["at"]
        f.SetLocalClearance(mm(0.15)), f.SetPosition(at(u, v)), f.SetOrientationDegrees(rot)
        f.SetPath(P.KIID_PATH("/" + comp[ref].find("tstamps").text.split()[0]))
        if p["part"]:
            f.SetField("Part", p["part"]), f.GetField("Part").SetVisible(False)
        r = f.Reference()
        r.SetLayer(P.F_Fab), r.SetTextSize(P.VECTOR2I(mm(0.7), mm(0.7))), r.SetTextThickness(mm(0.1)), r.SetPosition(f.GetPosition())
        f.Value().SetVisible(False)
        for g in f.GraphicalItems():       # drop the libraries' second reference text on the Fab layer
            if isinstance(g, P.PCB_TEXT) and "REFERENCE" in g.GetText():
                g.SetText("")
        for pad in f.Pads():
            if (ref, pad.GetNumber()) in of:
                pad.SetNet(of[(ref, pad.GetNumber())])
    e = P.PCB_SHAPE(b, P.SHAPE_T_RECT)
    w, h = D.BOARD_W / 2, D.BOARD_H / 2
    e.SetLayer(P.Edge_Cuts), e.SetStart(at(-w, h)), e.SetEnd(at(w, -h)), e.SetWidth(mm(0.1)), b.Add(e)
    for ref, title in TITLES.items():
        u, v, _ = D.PARTS[ref]["at"]
        fp = D.PARTS[ref]["fp"]
        step = 2.5 if "_XH_" in fp else 3.96 if "_VH_" in fp else 2.0
        n = len(NAMES[ref]) if ref in NAMES else int(re.search(r"2x(\d+)", fp).group(1))
        top = {2.5: 3.5, 3.96: 4.75, 2.0: 2.85 if ref in NAMES else 2.6}[step]
        for i, s_ in enumerate(NAMES.get(ref, [])):
            text(b, s_, u + step * i, v + top, P.F_SilkS, 0.8)
        if ref not in NAMES:
            text(b, "1", u - 1.7, v + top, P.F_SilkS, 0.8)
        text(b, title, u + step * (n - 1) / 2, v + top + (1.25 if ref in NAMES else 0), P.F_SilkS, 0.9)
    text(b, "7C81 P1", 30.0, 21.0, P.F_SilkS, 0.9), text(b, "7C81 P2", -51.6, 21.0, P.F_SilkS, 0.9)
    for i, s_ in enumerate(("Intui lathe interface board v0.1", "24 V side below, computer side above", "Set the 5 V supply to 5.2 V")):
        text(b, s_, -20, 4 - 2.4 * i, P.B_SilkS, 1.3)
    ground(b, P.In1_Cu)        # the router sees the two ground planes and gives every SMD ground pad a via
    P.SaveBoard(PCB, b)
    b = P.LoadBoard(PCB)
    assert P.ExportSpecctraDSN(b, dsn)
    wide_tracks(dsn)


def wide_tracks(dsn):
    """Give the router the widths of design.WIDE: the export puts every net into one class."""
    with open(dsn, encoding="utf8") as f:
        s = f.read()
    i = s.index("(class kicad_default")
    j = s.index("(circuit", i)
    k = s.index("(rule", j)
    nets, more = s[i + len("(class kicad_default"):j], ""
    for n, x in D.WIDE.items():
        m = net_name(n)
        nets, hits = re.subn(rf'(?<=\s)"?{re.escape(m)}"?(?=\s)', "", nets, count=1)
        assert hits == 1, n
        more += f"    (class w_{n.strip('+')} {m}\n      {s[j:k]}(rule (width {x * 1000:g}) (clearance 150))\n    )\n"
    end = s.index("\n    )", k) + len("\n    )\n")
    rule = re.sub(r"\(width [\d.]+\)", "(width 200)", s[k:end]).replace("(clearance 200", "(clearance 150")
    with open(dsn, "w", encoding="utf8") as f:
        f.write(s[:i] + "(class kicad_default" + nets + s[j:k] + rule + more + s[end:])


def inside(u, v, poly, edge=0.8):
    """Point in a right-angled polygon, at least `edge` from its border."""
    def hit(x, y):
        c = False
        for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
            if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
                c = not c
        return c
    return all(hit(u + a, v + b) for a in (-edge, edge) for b in (-edge, edge))


def stitch(b, step=1.0, apart=3.0):
    """Ground vias wherever all layers are free, 3 mm apart or more: they join the pours across the tracks."""
    r = mm(0.3 + 0.21)
    items = [(t, t.GetEffectiveShape()) for t in b.GetTracks()] + [(p, p.GetEffectiveShape(P.F_Cu)) for f in b.GetFootprints() for p in f.Pads()]
    box = [(k.GetLeft() - r, k.GetRight() + r, k.GetTop() - r, k.GetBottom() + r, t) for i, t in items for k in (i.GetBoundingBox(),)]
    done = []
    for i in range(int(D.BOARD_W / step)):
        for j in range(int(D.BOARD_H / step)):
            u, v = -D.BOARD_W / 2 + 0.9 + step * i, -D.BOARD_H / 2 + 0.9 + step * j
            net = [n for n, c in D.AREA.items() if inside(u, v, c)]
            if not net or any((u - x) ** 2 + (v - y) ** 2 < 20 for x, y in D.HOLES.values()) or any((u - x) ** 2 + (v - y) ** 2 < apart ** 2 for x, y in done):
                continue
            q = at(u, v)
            if any(x0 < q.x < x1 and y0 < q.y < y1 and t.Collide(q, r) for x0, x1, y0, y1, t in box):
                continue
            done.append((u, v))
            k = P.PCB_VIA(b)
            k.SetPosition(q), k.SetWidth(mm(0.6)), k.SetDrill(mm(0.3)), k.SetNet(b.FindNet(net_name(net[0]))), k.SetLocked(True), b.Add(k)


def finish(ses):
    b = P.LoadBoard(PCB)
    assert P.ImportSpecctraSES(b, ses)
    stitch(b)
    for lay in (P.F_Cu, P.In2_Cu, P.B_Cu):
        ground(b, lay)
    P.ZONE_FILLER(b).Fill(b.Zones())
    P.SaveBoard(PCB, b)


if __name__ == "__main__":
    {"place": place, "finish": finish}[sys.argv[1]](*sys.argv[2:])
