"""Coolant line and cable chains: python3 -m design.coolant  prints the working point and writes design/coolant.json, coolant.png

Pump in the clean end of the tank, a coupling at the front edge of the bed that closes when the tub slides in, a pipe through the sand, a chain
to the Z slide, a loop to the turret, and a bent tube with two jets that moves with the turret: one for outside tools, one for drills and bars.
Bench frame: h to the rear, u up, z along the spindle (enclosure.py). Sizes and sources: params/coolant.yaml.
"""
from __future__ import annotations

import json
import math

import numpy as np

from intuilathe.params import ROOT, load

from . import enclosure as E
from .scan_head import ARM, rounded

P = load("coolant")
M, C = E.M, E.concept
G, RHO, NU = 9.81, 998.0, 1.0e-6                # water at 20 deg C
HO, CH = P["hose"], P["chain"]
H0 = 289.0                                    # front side of both chains
U0 = 392.0                                    # lower side
PITCH_H = 2 * CH["bend"] + CH["outer"][1]       # room of a chain across its bend
MID = (U0 + CH["outer"][1] / 2, U0 + PITCH_H - CH["outer"][1] / 2)       # centre of the lower and the upper run
LEAD = 30.0                                   # straight link before the bend starts
# end on the slide from the tool plane, end on the bed, which way the bend looks
CHAINS = {"left": {"slide": -25.0, "bed": 215.0, "way": -1}, "right": {"slide": 75.0, "bed": 340.0, "way": 1}}
LANE = H0 + (CH["outer"][0] - CH["inner"][0]) / 2 + 5.0        # the hose lies on the front side of the left chain
HOLE_X = 277.5                                # middle of the openings in the bed face, between the foot of the gutter and the fold at the back
CABLE_PIPE = {"z": (230.0, 256.0), "od": 20.0, "wall": 1.5, "h": 317.0}       # from the strip under the chains into the bay with the axis drives, one for each chain
PIPE = {"od": 16.0, "z": 287.0, "path": [(294.5, 382.9), (327.0, 350.4), (150.0, 173.3), (80.0, 62.0)], "z_out": 478.0, "out": (44.5, 56.0)}
SOCKET = {"od": 20.0, "id": 10.2, "deep": 14.0}
NIPPLE = {"od": 10.0, "len": 15.5}


def chain(name, tool_z):
    """Ends and bend of a chain on z: (end on the slide, end on the bed, centre of the bend)."""
    q = CHAINS[name]
    far = max(abs((lambda a: a + (q["bed"] - a) / 2)(z + q["slide"]) - (max if q["way"] > 0 else min)(z + q["slide"], q["bed"])) for z in C.Z_RANGE) + LEAD
    a = tool_z + q["slide"]
    return a, q["bed"], (a + q["bed"]) / 2 + q["way"] * far


def chain_len(name):
    a, b, c = chain(name, C.Z_RANGE[0])
    return abs(c - a) + abs(c - b) + math.pi * CH["bend"]


def pieces(name, path, d, color, group, kind="bought", core=None):
    """A run of round pieces, one body each: SolidCraft can not join pieces at an angle."""
    out = []
    for k, (a, b) in enumerate((a, b) for a, b in zip(path[:-1], path[1:]) if np.linalg.norm(b - a) > 0.05):
        L = float(np.linalg.norm(b - a))
        q = M.Part(f"{name}.{k}", kind=kind, color=color)
        q.cyl(list(a), list((b - a) / L), d, L)
        out.append((q.name, q, None, group))
    return out


def at(h, u, z):
    return [*E.xy(h, u), z]


def tube_path(xa, z0):
    b, (x0, y0, z1) = P["tube"]["bend"], P["loop"]["start"]
    o, i = P["nozzles"]["outside"]["at"], P["nozzles"]["inside"]["at"]
    over = P["tube"]["over"]                                        # above the head of the parked tailstock
    pts = [[x0, y0, z1], *[[x, y, z1] for x, y in over], [over[-1][0], i[1] + 4, z1], [i[0], i[1] + 4, P["tube"]["slant_z"]], [i[0], i[1] + 4, o[2]], [o[0], i[1] + 4, o[2]], [o[0], o[1], o[2]]]
    r = [0, *[b] * (len(over) + 3), 10.0, 0]
    return rounded([[np.add(p, [xa, 0, z0]), q] for p, q in zip(pts, r, strict=True)], 6)


def loop_path(xa, z0):
    """U that rolls: straight, half circle, straight. The length is fixed, so the slide sets where the half circle stands."""
    (xs, ys, z), (xe, ye, _), L = P["loop"]["start"], P["loop"]["end"], P["loop"]["len"]
    r = (ys - ye) / 2
    xs += xa
    xc = (xs + xe + L - math.pi * r) / 2
    t = np.linspace(math.pi / 2, -math.pi / 2, 13)
    return np.array([[xs, ys, z + z0], *[[xc + r * math.cos(q), (ys + ye) / 2 + r * math.sin(q), z + z0] for q in t], [xe, ye, z + z0]]), r, xc


def slide_path(z0):
    """From the clamp on the shelf over the X motor to the left chain; stands still on the Z slide."""
    x, y, z = P["loop"]["end"]
    e = z0 + CHAINS["left"]["slide"]
    return rounded([[[x - 12, y, z0 + z], 0], [[140, y, z0 + z], 25], [[140, y, z0 + 184], 25], [[140, -2, z0 + 184], 21], [[272, -2, z0 + 184], 25],
                    [[306, -26, z0 + 184], 25], [[306, -26, e + 85], 30], [at(LANE, MID[1], e + 24), 30], [at(LANE, MID[1], e), 0]])


def chain_path(name, z0, lane=LANE):
    a, b, c = chain(name, z0)
    w = CHAINS[name]["way"]
    t = np.linspace(math.pi / 2, -math.pi / 2, 13)
    um = sum(MID) / 2
    return np.array([at(lane, MID[1], a), *[at(lane, um + CH["bend"] * math.sin(q), c + w * CH["bend"] * math.cos(q)) for q in t], at(lane, MID[0], b)])


def bed_path():
    """From the fixed end of the chain into the pipe, through the sand and out at the front edge of the bed."""
    q, z = PIPE["path"], PIPE["z"]
    pts = [[at(LANE, MID[0], CHAINS["left"]["bed"]), 0], [at(q[0][0], MID[0], z), HO["bend_min"]], *[[at(*p, z), 30.0] for p in q[1:]], [at(*q[-1], PIPE["z_out"]), HO["bend_min"]]]
    return rounded([*pts, [at(PIPE["out"][0] + SOCKET["deep"], PIPE["out"][1], PIPE["z_out"]), 0]])


def tank_path():
    (_, h), u = E.TUB["h"], PIPE["out"][1]
    z = PIPE["z_out"]
    return rounded([[at(-86, 40, z), 0], [at(-60, 40, z), 21], [at(-20, u, z), 21], [at(h - 14, u, z), 0]])


def length(path):
    return float(np.linalg.norm(np.diff(path, axis=0), axis=1).sum())


def lengths(xa=110.0, z0=114.5):
    """m of tube and of hose; the hose is one piece from the coupling to the tube on the turret."""
    hose = {"loop": P["loop"]["len"], "slide": length(slide_path(z0)), "chain": chain_len("left"), "bed": length(bed_path()), "tank": length(tank_path())}
    return length(tube_path(xa, z0)) * 1e-3, {k: v * 1e-3 for k, v in hose.items()}


def friction(re, rough):
    """Darcy factor: 64 / Re below 2300, Haaland above."""
    return 64 / re if re < 2300 else (-1.8 * math.log10((rough / 3.7) ** 1.11 + 6.9 / re)) ** -2


def pipe_head(q, d, L, rough=0.0):
    """Lost head in m for q in m3/s through a round bore of d and length L in m."""
    v = q / (math.pi * d ** 2 / 4)
    return friction(v * d / NU, rough / d) * L / d * v ** 2 / (2 * G) if q else 0.0


def lift():
    """Height of the higher jet over the level in the tank, m, with the slide where it is highest."""
    n = P["nozzles"]
    u = max((C.X_TIP[1] + M.PARTS["turret"]["tip_r"] + n[k]["at"][0] + n[k]["at"][1] - E.Q.BENCH) / E.R2 for k in ("outside", "inside"))
    return (u - E.LEVEL) * 1e-3


def need(q):
    """Head in m that the line takes at q m3/s, both jets open."""
    (tube, hose), n = lengths(), P["nozzles"]
    di, ti = HO["id"] * 1e-3, (P["tube"]["od"] - 2 * P["tube"]["wall"]) * 1e-3
    v, a = q / (math.pi * di ** 2 / 4), 2 * math.pi * (n["bore"] * 1e-3) ** 2 / 4
    jet = q / (a * n["discharge"])
    return lift() + pipe_head(q, di, sum(hose.values())) + pipe_head(q, ti, tube, P["tube"]["roughness_mm"] * 1e-3) + P["losses"] * v ** 2 / (2 * G) + jet ** 2 / (2 * G)


def working_point():
    top, h0 = P["pump"]["max_l_min"] / 6e4, P["pump"]["head_m"]
    lo, hi = 0.0, top
    for _ in range(60):
        q = (lo + hi) / 2
        lo, hi = (q, hi) if h0 * (1 - q / top) > need(q) else (lo, q)
    n, (tube, hose) = P["nozzles"], lengths()
    v = q / (2 * math.pi * (n["bore"] * 1e-3) ** 2 / 4)
    v_id = v / n["discharge"]                                             # the stream narrows behind the bore
    drop = max(abs(n[k]["at"][1]) for k in ("outside", "inside")) * 1e-3
    return {"l_min": round(q * 6e4, 2), "head_m": round(need(q), 2), "lift_m": round(lift(), 2), "jet_m_s": round(v_id, 1), "hose_m": round(sum(hose.values()), 2), "tube_m": round(tube, 2),
            "hose_l": round(sum(hose.values()) * math.pi * HO["id"] ** 2 / 4e3, 3), "bar_at_the_pump": round(need(q) * RHO * G * 1e-5, 2),
            "warmer_k": round(P["use"]["heat_w"] * P["use"]["share"] / (q * RHO * P["use"]["cp"]), 1), "jet_reach_mm": round(drop * 1e3)}


def smallest_bends():
    """mm: hose at its tightest place on every stretch."""
    _, r, _ = loop_path(110.0, 0.0)
    return {"loop on the turret": r, "slide": 21.0, "chain": CH["bend"], "into the bed": HO["bend_min"]}


def fill():
    """Room in each chain: cables lie in columns of two, the thickest over the thinnest; the hose is a column of its own."""
    out = {}
    for name in CHAINS:
        cs = {k: v for k, v in P["cables"].items() if v["chain"] == name}
        w = h = 0.0
        free = sorted((v["d"] * (1 + CH["gap"]["cable"]) for v in cs.values() if not v.get("hose")), reverse=True)
        for i in range((len(free) + 1) // 2):
            j = len(free) - 1 - i
            w, h = w + free[i], max(h, free[i] + (free[j] if j > i else 0.0))
        for v in cs.values():
            if v.get("hose"):
                w, h = w + v["d"] * (1 + CH["gap"]["hose"]), max(h, v["d"] * (1 + CH["gap"]["hose"]))
        out[name] = (round(w, 1), round(h, 1))
    return out


def tight_cables():
    """Cables that ask for a wider bend than the chain gives: {name: mm}."""
    return {k: v["d"] * v["moving"] for k, v in P["cables"].items() if not v.get("hose") and v["d"] * v["moving"] > CH["bend"]}


def scanner_cable_m():
    """(run, length to buy) in m of each cable of the scanner, from its electronics box through the right chain to the board in the control bay."""
    head = load("scanner_head")["cables"]["scan_cable_chain"]["path"]
    (_, h, u, z), (hc, uc, _) = E.BOXES["scanner_board"], C.CONDUIT_LOW
    za, zb = C.BAY["axes"][1][0], C.BAY["control"][1][1]
    way = [(LANE, MID[0], CHAINS["right"]["bed"]), (CABLE_PIPE["h"], MID[0], CABLE_PIPE["z"][1]), (CABLE_PIPE["h"], C.BAY["axes"][0][1], CABLE_PIPE["z"][1]),
           (hc, uc, za), (hc, uc, zb), (sum(h) / 2, sum(u) / 2, sum(z) / 2)]
    run = (length(rounded(head)) + chain_len("right") + length(np.array(way, float))) * 1e-3
    return run, math.ceil(10 * (1.1 * run + 0.2)) / 10        # a tenth of slack, 0.1 m inside at each end, cut from a reel to the next 0.1 m


def cut(parts):
    """Openings in the bed, the bay, the side of the tank."""
    up = np.array(E.xy(0, 1)) - np.array(E.xy(0, 0))
    rear = np.array(E.xy(1, 0)) - np.array(E.xy(0, 0))
    for n, p, *_ in parts:
        if n == "bed_sheet":
            for z, d in ((PIPE["z"], PIPE["od"]), *((z, CABLE_PIPE["od"]) for z in CABLE_PIPE["z"])):
                p.cyl([HOLE_X, M.Y_FACE - 8, z], [0, 1, 0], d + 0.2, 10, op="cut")
            p.cyl(at(40, PIPE["out"][1], PIPE["z_out"]), [*rear, 0], SOCKET["od"] + 0.2, 20, op="cut")
        if n == "bay_axes":
            for z in CABLE_PIPE["z"]:
                p.cyl(at(CABLE_PIPE["h"], C.BAY["axes"][0][1] - 10, z), [*up, 0], CABLE_PIPE["od"] - 2 * CABLE_PIPE["wall"], 20, op="cut")
        if n == "tank":
            p.cyl(at(E.TUB["h"][1] - 10, PIPE["out"][1], PIPE["z_out"]), [*rear, 0], NIPPLE["od"] + 0.1, 20, op="cut")


TRAY_FEET = {"left": ((90.0, 116.0), (138.0, 164.0)), "right": ((362.0, 388.0), (426.0, 452.0))}      # along the spindle, clear of the sand plugs
TRAY_X = (270.3, 274.5)                          # machine X of the end of these feet and of their screws: uphill of the foot of the gutter, and the screwdriver passes in front of the chain
END_Z = {"left": (-52.0, -26.0), "right": (76.0, 102.0)}      # ends of the chains on the slide, from the tool plane
END_FEET = {"left": (-52.0, -26.0), "right": (57.0, 74.0)}      # their feet; the right one stands beside the cover of the X belt
END_FOOT = 17.0                                  # foot of the chain ends on the sheet that carries them


def on_face(x, y):
    """(h, u) of a point of the machine."""
    return (x - y) / E.R2, (x + y - E.Q.BENCH) / E.R2


END_X = 287.5 * E.R2 + M.Y_SAD + ARM["t"] + 0.05 - END_FOOT + 6.5      # machine X of the screws in it


def tray(t=1.5):
    """Sections of a tray in (h, u): the shelf over its whole length, and shelf, fold and foot in one. The foot lies on the bed."""
    top, y = U0 - 0.1, M.Y_FACE + 0.05
    x = top * E.R2 + E.Q.BENCH - y                      # where the face of the bed meets the top of the tray
    tip = on_face(x, y)[0]
    foot = [(H0, top), (tip, top), on_face(TRAY_X[0], y), on_face(TRAY_X[0], y + t), on_face((top - t) * E.R2 + E.Q.BENCH - y - t, y + t), (H0, top - t)]
    end = tip - 2 * t / math.tan(math.radians(22.5))    # start of the fold, inner radius t
    return E.quad((H0, end), (top - t, top)), E.rounded(foot, [0, 2 * t, 0, 0, t, 0])


def lying(h_back, h_front, y, t, reach):
    """Section of a foot folded downhill from an upright leg between h_front and h_back: starts at the back of the leg, ends at its front."""
    y = y + 0.05
    x = h_back * E.R2 + y                                # back of the leg meets the bed
    x1 = h_front * E.R2 + y + t                          # front of the leg meets the top of the foot
    return [on_face(x, y), on_face(x - reach, y), on_face(x - reach, y + t), on_face(x1, y + t)]


def parts(z0, xa):
    """Bodies in the machine frame for the slide at z0 and the turret axis at xa."""
    out = []
    grey, blue = "#1b1e21", "#6fa8c9"

    def body(name, color, quads, cuts=(), group="cover"):
        out.append(E.body(name, color, quads, cuts, group=group))
    out.extend(pieces("coolant_tube", tube_path(xa, z0), P["tube"]["od"], "#c3c9cd", "coolant", "machined"))
    out.extend(pieces("coolant_loop", loop_path(xa, z0)[0], HO["od"], blue, "coolant"))
    out.extend(pieces("coolant_slide", slide_path(z0), HO["od"], blue, "coolant"))
    for name in CHAINS:
        a, b, c = chain(name, z0)
        w, (hi, uo), R = CHAINS[name]["way"], (CH["outer"][0], CH["outer"][1]), CH["bend"]
        h, um, ro = (H0, H0 + hi), sum(MID) / 2, R + uo / 2
        s = lambda p, q: tuple(sorted((p, q)))
        for k, (u, e) in enumerate(((MID[1], a), (MID[0], b))):
            body(f"chain_{name}.{k}", grey, [(E.quad(h, (u - uo / 2, u + uo / 2)), s(e, c))], group="coolant")
        q = M.Part(f"chain_{name}.2", kind="bought", color=grey)                 # its bend: half a ring around an axis along h
        d = np.array([*(np.array(E.xy(1, 0)) - np.array(E.xy(0, 0))), 0.0])
        o = at(H0, um, c)
        q.cyl(o, list(d), 2 * ro, hi), q.cyl(list(np.array(o) - d), list(d), 2 * (R - uo / 2), hi + 2, op="cut")
        E.poly(q, E.quad((H0 - 2, H0 + hi + 2), (um - ro - 2, um + ro + 2)), s(c, c - w * (ro + 2)), "cut")
        out.append((q.name, q, None, "coolant"))
    # carriers of the moving ends on the sheet beside the slide
    for name, (za, zb) in END_Z.items():
        low, (fa, fb) = MID[1] - CH["outer"][1] / 2 - 0.1, END_FEET[name]
        x, y, x_top = lying(287.5, 285.5, M.Y_SAD + ARM["t"], 2.0, END_FOOT), low - 2, H0 + CH["outer"][0]
        head = [(287.5, y), (x_top, y), (x_top, low), (285.5, low)]
        if (fa, fb) == (za, zb):
            runs = [([*x, *head[::-1]], (za, zb))]
        else:                                                       # the foot beside the head: leg over both
            leg = [x[0], x[3], (285.5, low), (287.5, low)]
            runs = [([*x, *leg[2:]], (fa, fb)), (leg, (fb, za)), ([x[0], x[3], *head[::-1]], (za, zb))]
        body(f"chain_end_{name}", "#8a5fb0", [(p, (z0 + a, z0 + b)) for p, (a, b) in runs])
    # trays: the fixed run lies on them. Folded back at the rear edge, so that they stand on the bed with two feet beside the sand plugs; they come off to fill the sand
    for name in CHAINS:
        _, b, c = chain(name, C.Z_RANGE[1] if name == "right" else C.Z_RANGE[0])
        z = tuple(sorted((b, c)))
        shelf, foot = tray()
        body(f"chain_tray_{name}", "#c98b2e", [(shelf, z), *[(foot, q) for q in TRAY_FEET[name]]])
    rear = [*(np.array(E.xy(1, 0)) - np.array(E.xy(0, 0))), 0]
    f, top = (HOLE_X - M.Y_FACE) / E.R2, C.BAY["axes"][0][1] + 0.05                       # through the face at a right angle, then down
    g, k = f + (2 * M.Y_FACE - E.Q.BENCH) / E.R2, CABLE_PIPE["h"] - f
    for i, z in enumerate(CABLE_PIPE["z"]):
        out.extend(pieces(f"cable_pipe{i}", rounded([[at(f - 10, g + 10, z), 0], [at(f + k, g - k, z), 20.0], [at(f + k, top, z), 0]], 5), CABLE_PIPE["od"], "#7d868e", "coolant"))
    pts = [at(*p, PIPE["z"]) for p in PIPE["path"]] + [at(*PIPE["path"][-1], PIPE["z_out"]), at(PIPE["out"][0] + SOCKET["deep"] + 2.6, PIPE["out"][1], PIPE["z_out"])]
    out.extend(pieces("coolant_pipe", rounded([[p, 0 if k in (0, len(pts) - 1) else 20.0 if k == len(pts) - 2 else 30.0] for k, p in enumerate(pts)], 5), PIPE["od"], "#7d868e", "coolant"))
    q = M.Part("coolant_socket", kind="machined", color="#c9a45b")
    q.cyl(at(PIPE["out"][0], PIPE["out"][1], PIPE["z_out"]), rear, SOCKET["od"], SOCKET["deep"]), q.cyl(at(PIPE["out"][0] - 1, PIPE["out"][1], PIPE["z_out"]), rear, SOCKET["id"], SOCKET["deep"] - 3, op="cut")
    out.append((q.name, q, None, "coolant"))
    q = M.Part("coolant_nipple", kind="machined", color="#c9a45b")
    q.cyl(at(E.TUB["h"][1] - E.T - 4, PIPE["out"][1], PIPE["z_out"]), rear, NIPPLE["od"], E.T + 4 + NIPPLE["len"])
    out.append((q.name, q, None, "coolant"))
    out.extend(pieces("coolant_tank_hose", tank_path(), HO["od"], blue, "coolant"))
    return out


def results():
    return {**working_point(), "smallest_bend_mm": {k: round(v, 1) for k, v in smallest_bends().items()}, "chain_m": {n: round(chain_len(n) * 1e-3, 3) for n in CHAINS},
            "chain_filled_mm": fill(), "chain_inside_mm": CH["inner"], "cables_too_stiff_for_the_chain": tight_cables(),
            "bend_needed_mm": {k: round(v["d"] * v["moving"], 1) for k, v in P["cables"].items() if not v.get("hose")}, "scanner_cable_m": [round(q, 2) for q in scanner_cable_m()]}


def cable_picture():
    """docs/figures/scanner_cables.png: section of the right chain to scale, and the bend each cable needs against the one the chain gives."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle, FancyBboxPatch
    col = {"scanner supply": "#1d6fb8", "scanner data": "#2a8f6a"}
    cs = sorted(((k, v) for k, v in P["cables"].items() if v["chain"] == "right"), key=lambda q: -q[1]["d"])
    fig, (a, b) = plt.subplots(1, 2, figsize=(13, 5.2), width_ratios=(1, 1.5))
    (wi, hi), (wo, ho) = CH["inner"], CH["outer"]
    a.add_patch(FancyBboxPatch((-(wo - wi) / 2, -(ho - hi) / 2), wo, ho, boxstyle="round,pad=0,rounding_size=1.5", fc="#3a4046", ec="none"))
    a.add_patch(FancyBboxPatch((0, 0), wi, hi, boxstyle="square,pad=0", fc="white", ec="none"))
    x = 0.0
    for i in range((len(cs) + 1) // 2):
        j, w = len(cs) - 1 - i, cs[i][1]["d"] * (1 + CH["gap"]["cable"])
        for (n, c), up in ((cs[i], False), *(((cs[j], True),) if j > i else ())):
            y = hi - c["d"] / 2 - 0.2 if up else c["d"] / 2 + 0.2
            a.add_patch(Circle((x + w / 2, y), c["d"] / 2, fc=col.get(n, "#9aa3ad"), ec="none"))
            a.text(x + w / 2, y, n.replace(" ", "\n") + f"\n{c['d']:g}", ha="center", va="center", color="white", fontsize=9)
        x += w
    a.set(xlim=(-5, 25), ylim=(-4, 18.5), aspect="equal", title=f"Section of the right chain, inside {wi:g} x {hi:g} mm")
    a.axis("off")
    rows = [("before: scanner supply, LAPP 0028885", 6.7 * 7.5, "#c9ced3"), ("before: scanner data, LAPP 0030919", 6.6 * 7.5, "#c9ced3"),
            *((f"{n}, {v['d']:g} mm x {v['moving']:g}", v["d"] * v["moving"], col.get(n, "#9aa3ad")) for n, v in cs)]
    for i, (n, r, c) in enumerate(rows):
        b.barh(-i, r, color=c, height=0.62)
        b.text(r - 0.6, -i, f"{r:.2f}".rstrip("0").rstrip("."), va="center", ha="right", fontsize=10, color="#222" if c == "#c9ced3" else "white")
    b.axvline(CH["bend"], color="#b3261e", lw=1.6)
    b.text(CH["bend"] + 0.6, 0.62, f"the chain bends at {CH['bend']:g} mm", color="#b3261e", va="bottom", fontsize=10)
    b.set(yticks=[-i for i in range(len(rows))], yticklabels=[r[0] for r in rows], xlim=(0, 57), ylim=(-len(rows) + 0.4, 1.1), xlabel="smallest bend radius while moving, mm (makers' data)", title="Bend each cable needs")
    b.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(ROOT / "docs" / "figures" / "scanner_cables.png", dpi=130)
    plt.close(fig)


def main():
    """Picture: the bodies of the line and the chains with a few around them, seen from the front right and from behind the turret."""
    from . import sketch
    r = results()
    (ROOT / "design" / "coolant.json").write_text(json.dumps(r, indent=1) + "\n")
    print(json.dumps(r, indent=1))
    cable_picture()
    show = {"coolant": 1.0, "turret_body": 1.0, "turret_cover": 1.0, "turret_disc": 1.0, "tool_": 1.0, "chain_": 1.0, "saddle": 1.0, "x_motor": 1.0, "scan_cable_arm": 1.0, "cable_shelf": 1.0, "cable_pipe": 1.0, "work": 1.0,
            "chuck": 1.0, "headstock": 1.0, "pump": 1.0, "turret_cable": 1.0, "xrail": 1.0, "turret_foot": 1.0}
    names = [p for p in E.scene("cut") if p[0].startswith(tuple(show)) and not p[0].endswith("saddle_caps")]
    texts = ((0.20, 0.93, "Chain for the X motor and the hose"), (0.70, 0.93, "Chain for scanner and turret:\nbends at 38 mm, its cables need 37.5 or less"), (0.14, 0.68, "Bent tube with two jets,\nmoves with the turret"),
             (0.47, 0.965, "Loop for the X travel"), (0.70, 0.50, "Pipe through the sand"), (0.77, 0.165, "Coupling that closes when\nthe tub slides in"), (0.52, 0.08, "Pump in the tank"))
    sketch.draw(names, ROOT / "design" / "coolant.png", texts, f"Blue: coolant. {r['l_min']:.1f} l/min, jets {r['jet_m_s']:.1f} m/s, pump at {r['bar_at_the_pump']:.1f} bar (calculated)",
                colour=lambda n, p: "#1d8fd1" if n.startswith("coolant") else p.color)


if __name__ == "__main__":
    main()
