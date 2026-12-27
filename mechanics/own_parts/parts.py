"""Half sections of the lathe's round parts, as they leave the lathe. Every size is taken from the model; what is changed says so.

A part is {"outer": [(z0, z1, d0, d1), ...] from the back to the front, "bore": [(z0, z1, d0, d1), ...] in any order}, front = +z. Threads are drawn at their
nominal diameter outside and at the core inside, as in ISO 6410-1.
"""
from __future__ import annotations

import math

from intuilathe.params import load

P = load("own_parts")["parts"]


def _rel(outer, bore=()):
    """Moves the front face to z = 0."""
    f = max(b for _, b, *_ in outer)
    mv = lambda q: (q[0] - f, q[1] - f, q[2], q[3] if len(q) > 3 else q[2])
    return {"outer": sorted(map(mv, outer)), "bore": sorted(map(mv, bore))}


def _turn(s):
    """End for end."""
    l = -min(a for a, *_ in s["outer"])
    f = lambda q: (-l - q[1], -l - q[0], q[3], q[2])
    return {k: sorted(f(q) for q in v) for k, v in s.items()}


def core(d, p):
    """Core diameter of an inside thread, ISO 724: D1 = D - 1.0825 P."""
    return d - 2 * 5 / 8 * math.sqrt(3) / 2 * p


def spindle():
    from design import spindle as S
    g, e, r = S.G, S.G["end_ring"], S.P["encoder_belt"]
    (p0, p1), (n0, n1), bore = g["pulley_z"], g["encoder_ring"]["z"], g["tail"]["d"]
    da = S.ENC_D - 2 * r["line"]
    d, deep = e["recess"]
    return {
        "tail_spacer": _rel([(p1, n0, g["spacer"]["od"])], [(p1, n0, bore)]),
        "end_ring": _rel([(0, e["t"], 55.0)], [(0, e["t"], e["id"])]),
        "pulley_spindle": _turn(_rel([(p0, p1, S.PS["da"])], [(p0, p0 + deep, d), (p0 + deep, p1, bore)])),
        "encoder_ring": _rel([(n0, n1, da)], [(n0, n1, bore)]),
        "encoder_spacer": _rel([(0, -148.0 - g["encoder_at"]["face"], 10)], [(0, -148.0 - g["encoder_at"]["face"], 5.5)]),
    }


def turret():
    from turret import model as T
    s, c, w = T.SH, T.C, T.W
    zf = w["z"] - T.B["worm_wheel"]["face"] / 2
    z0, z1 = T.WHEEL["z"]
    b, x = T.B["bearing"], T.worm_x()
    a, e = T.SNAP_Z, T.BEARING_Z
    q = T.B["worm_bearings"]
    th = s["thread"]
    cd = core(th["d"], th["p"] / 2)                                                     # changed: two starts M24 x 5 (pitch 2.5) instead of Tr24 x 5
    gap = T.Z_R + 14 - T.REAR_T - .02 - (T.Z_R + .02 + T.BOARD_T + .02)
    return {
        "turret_shaft": _rel([(s["head_z"], s["head_z"] + 6, s["head_d"]), (s["head_z"] + 6, 70, s["d"]), (70, 101, th["d"]), (101, s["end_z"], 16)]),
        "wheel_hub": _rel([(66.6, z0, T.WHEEL["hub"]), (z0, zf, T.FLANGE_D), (zf, z1, T.WHEEL["hub"])], [(66.6, 70.2, s["d"] + 1), (70.2, z1, cd)]),
        "bearing_seat": _turn(_rel([(e, a, T.BORE - .05)], [(e, e + b["B"], b["D"] + .02), (e + b["B"], a, 47)])),
        "groove_ring": _rel([(c["face_z"], T.OR["groove"][0], c["ring"]["od"]), (*T.OR["groove"], 2 * (T.D["neck_r"][0] - T.OR["gland"])), (T.OR["groove"][1], c["ring"]["z1"], c["ring"]["od"])],
                            [(c["face_z"], c["ring"]["z1"], c["ring"]["id"])]),
        "worm_carrier": _turn(_rel([(.5, q["B"] + T.CARRIER_LIP, T.B["ring_worm"]["bore"] - .02)], [(.5, q["B"], q["D"] + .02), (q["B"], q["B"] + T.CARRIER_LIP, 17)])),
        "cover_spacer": _rel([(0, gap, 7)], [(0, gap, 4.3)]),
    }


def tailstock():
    from tailstock import model as M
    p, Q, C, B, N, L = M.P, M.P["quill"], M.P["centre"], M.P["bearing"], M.P["knob"], M.LENGTH
    R, l, s = p["bought"]["snap_ring"], Q["l"], p["seat"]
    front, mid, nut = Q["front_bore"], Q["mid_bore"], Q["nut"]
    g0, g1 = B["front"] - R["groove_w"], B["front"]
    # the model puts the front of the quill at z = 0 and its rear at +l; here the front looks to +z
    quill = _turn(_rel([(0, l, Q["d"] - .02)], [(0, g0, front[0]), (g0, g1, R["groove_d"]), (g1, front[1], front[0]), (front[1], mid[1], mid[0]), (mid[1], l - nut[1], Q["screw_bore"]), (l - nut[1], l, nut[0])]))
    e = C["out"] + C["tip"]
    end = 2 * B["B"] + B["front"] + B["spacer"] + p["bought"]["centre_nut"]["m"]
    centre = _rel([(-e, B["front"], C["collar_d"]), (B["front"], end, C["shaft_d"])])       # first clamping: shaft and thread; the nose is still a cylinder of the collar's diameter
    w = B["spacer"] - .02
    f1, end_cup = N["washer"], N["end_z"] - N["grip_l"] - L
    d, dn = N["screw"][0], core(12, 1.75)                                               # changed: M12 instead of Tr12 x 3
    return {
        "quill": quill, "centre": centre,
        "spacer_outer": _rel([(0, w, B["D"] - .02)], [(0, w, B["D1"])]),
        "spacer_inner": _rel([(0, w, B["d1"])], [(0, w, B["d"])]),
        "quill_screw": _rel([(37.0, N["end_z"] - N["grip_l"], d)]),
        "quill_nut": _rel([(0, nut[1], nut[0] - .02)], [(0, nut[1], dn)]),
        "knob_cup": _turn(_rel([(.1, f1 + .02, N["cup"][1]), (f1 + .02, f1 + 3.98, N["flange_d"]), (f1 + 3.98, end_cup, N["cup"][1])], [(.1, 12.0, N["cup"][0]), (12.0, end_cup, d)])),
        "knob_grip": _rel([(.02, N["grip_l"], N["grip_d"])]),
        "seat_plug": _rel([(0, 6, s["plug_d"])]),
        "seat_screw": _rel([(0, p["body"]["head_r"] - Q["d"] / 2 - 8.6, s["screw_d"])]),
    }


def cover_spacers():
    """{(what they hold, thread): (pieces, length)} of all round spacers under covers and doors."""
    from collections import Counter

    from design import fastening as F
    k = Counter((s.holds, s.thread, round(F.spaced(s) - .04, 3)) for s in F.screws(0.0, 150.0) if F.spaced(s))
    return {h: (n, t, l) for (h, t, l), n in k.items()}


def housing():
    from design import enclosure as E
    from design import fastening as F
    from design import transport as T
    d, long = F.SPACER, E.PIN["l"]                                                     # length of the pins in enclosure.gas_springs
    z0 = 100.0
    a, b = T.ends(z0)
    pin = E.SPRING["eye"][2]
    bar, post = 14.0, 12.0                                                     # enclosure.handle
    seat = math.sqrt((bar / 2) ** 2 - (post / 2) ** 2)                                  # changed: the post stands on a flat of its own width on the bar, held by a screw M5 through it
    reach = 28.45                                                                       # middle of the bar to the sheet, enclosure.handle; tests compare
    sp = cover_spacers()
    bush = lambda key, hole: _rel([(0, sp[key][2], d)], [(0, sp[key][2], hole)])
    return {
        "spring_pin": _rel([(0, long, pin)], [(long - E.PIN["deep"] - 2, long, core(4, 0.7))]),      # changed: clamped by a screw instead of welded
        "handle_post": _rel([(0, reach - seat, post)], [(0, reach - seat, 5.5)]),
        "rear_cover_spacer": bush("rear cover", 4.5), "cover_long_spacer": bush("left cover", 4.5), "belt_cover_spacer": bush("cover of the X belt", 5.5),
        "transport_bar": _rel([(a, b, T.D)]),
    }


def tools():
    from tools import library as K
    h = K.spec()["holding"]
    s, s16, b = h["sleeve"], h["sleeve16"], h["bush"]
    sleeve = lambda q: _rel([(0, q["in_disc"], q["od"]), (q["in_disc"], q["in_disc"] + q["collar_l"], q["collar_d"])], [(0, q["in_disc"] + q["collar_l"], q["bore"])])
    bush = lambda d: _rel([(0, b["len"], b["od"]), (b["len"], b["len"] + b["collar_l"], b["collar_d"])], [(0, b["len"] + b["collar_l"], d)])
    return {
        "tool_sleeve_8": _turn(sleeve({**s, "bore": 7.8})), "tool_sleeve_16": _turn(sleeve(s16)), "tool_bush_3": _turn(bush(3)), "tool_bush_4": _turn(bush(4)), "tool_bush_6": _turn(bush(6)),
    }


def sections():
    q = {**spindle(), **turret(), **tailstock(), **housing(), **tools()}
    if set(q) != set(P):
        raise SystemExit(f"parts.py and params/own_parts.yaml differ: {sorted(set(q) ^ set(P))}")
    return {k: q[k] for k in P}


def outline(s):
    """Closed half section as (r, z) points, without the closing one."""
    out = []
    for a, b, d0, d1 in s["outer"]:
        out += [(d0 / 2, a), (d1 / 2, b)]
    back, front = s["outer"][0][0], s["outer"][-1][1]
    z = front
    for a, b, d0, d1 in reversed(s["bore"]):
        if b < z - 1e-9:                                                                # solid in front of this bore
            out += [(0.0, z), (0.0, b)]
        out += [(d1 / 2, b), (d0 / 2, a)]
        z = a
    if z > back + 1e-9:
        out += [(0.0, z), (0.0, back)]
    keep = []
    for p in out:
        if not keep or math.dist(p, keep[-1]) > 1e-6:
            keep.append(p)
    if math.dist(keep[0], keep[-1]) < 1e-6:
        keep.pop()
    flat = lambda a, b, c: abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) < 1e-9
    return [p for i, p in enumerate(keep) if not flat(keep[i - 1], p, keep[(i + 1) % len(keep)])]


def size(s):
    """(largest diameter, length, volume in mm3)."""
    ring = lambda q: sum(math.pi / 12 * (b - a) * (d0 * d0 + d0 * d1 + d1 * d1) for a, b, d0, d1 in q)
    return max(max(q[2:]) for q in s["outer"]), s["outer"][-1][1] - s["outer"][0][0], ring(s["outer"]) - ring(s["bore"])


def body(name, s, color="#b8bec5"):
    from intuilathe.sclib import Part
    p, o = Part(name, kind="machined", color=color), outline(s)
    p.revolve([0, 0, 0], [1, 0, 0], [0, 0, 1], [("line", [*o, o[0]])], [0, 0, 0], [0, 0, 1])
    return p
