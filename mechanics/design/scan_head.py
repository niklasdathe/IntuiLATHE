"""The scanner head on the lathe: envelopes, cables, bridge and the sheet that leads its two outgoing cables to the cable chain.
Positions: params/scanner_head.yaml, from the CAD of IntuiSCAN."""
from __future__ import annotations

import math

import numpy as np

from intuilathe.params import load

REPLACED = ("scan_rx", "scan_tx", "scan_gland", "scan_bridge")
FOOT_X = 230.0                                # the foot is wide enough for the electronics box
ARM = {"x": (296.0, 311.0), "z": (-115.0, 269.5), "t": 5.0}     # sheet that carries the cables, the edge along which the foot slides, and the apron; Z from the beam plane
GUIDES = ((191.0, -45.0), (222.0, -24.0))      # M6 in the saddle, z from the tool plane: shoulder screw and hand lever; the foot has slots for them and slides along the edge of the cable arm
LONG_TIP = 33.0                               # tools may stand this far in front of the tool plane with the scanner pushed forward: 2.5 mm of air when the disc lifts
LONG_SPOTS = (2, 1, 5)                        # places on the disc, counted in stations after the one at the work, where a longer tool passes beside the pushed scanner; most air first
LONG_D = 16.0                                 # up to this diameter; the longest bar of the turret, 90 mm, is allowed there
ROLLS = ("scan_cable_chain", "scan_cable_usb")          # their loops roll along when the scanner is pushed: the far end stays with the saddle, the bend moves half the way
COLOR = {"scan_rx": "#2f6db3", "scan_tx": "#2a8f6a", "scan_box": "#9aa3ad"}


def turn_for_scan(long, stations=8):
    """What to do before the scanner is pushed: (station to turn to the work, stations whose tool comes out), for the stations (1 to 8) that hold a tool longer
    than LONG_TIP. As many tools as possible stay in; without a long tool the turret may stand anywhere: (None, [])."""
    if not long:
        return None, []
    def rank(k):
        spots = [(i - k) % stations for i in sorted(set(long))]
        kept = [LONG_SPOTS.index(s) for s in spots if s in LONG_SPOTS]
        return -len(kept), sum(kept), k
    k = min(range(1, stations + 1), key=rank)
    return k, [i for i in sorted(set(long)) if (i - k) % stations not in LONG_SPOTS]


def spot_air(M, xa, bore_r, spot):
    """Smallest distance in X-Y from the axis of an axial tool on that place of the disc to the three housings of the scanner; turret axis at xa."""
    a = math.pi + math.radians(45 * spot)
    x, y = xa + bore_r * math.cos(a), bore_r * math.sin(a)
    return min(math.hypot(max(lo[0] - x, 0, x - hi[0]), max(lo[1] - y, 0, y - hi[1])) for lo, hi in load("scanner_head")["boxes"].values())


def rounded(path, n=9):
    """Polyline of a run with its corners rounded: tangent length r tan(turn / 2)."""
    out = [np.asarray(path[0][0], float)]
    for i in range(1, len(path) - 1):
        p, r = np.asarray(path[i][0], float), path[i][1]
        a, b = (np.asarray(path[k][0], float) - p for k in (i - 1, i + 1))
        a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
        half = math.acos(float(np.clip(a @ b, -1, 1))) / 2                # half the angle between both legs
        c = p + (a + b) / np.linalg.norm(a + b) * r / math.sin(half)
        s, e, w = p + a * r / math.tan(half) - c, p + b * r / math.tan(half) - c, math.pi - 2 * half
        out += [c + (s * math.sin((1 - k) * w) + e * math.sin(k * w)) / math.sin(w) for k in np.linspace(0, 1, n)]
    return np.array(out + [np.asarray(path[-1][0], float)])


def room(path):
    """Straight length left on every leg of a run after its bends; negative where two bends do not fit."""
    p, r = [np.asarray(q[0], float) for q in path], [q[1] for q in path]
    cut = [0.0]
    for i in range(1, len(p) - 1):
        a, b = p[i - 1] - p[i], p[i + 1] - p[i]
        cut.append(r[i] / math.tan(math.acos(float(a @ b / np.linalg.norm(a) / np.linalg.norm(b))) / 2))
    cut.append(0.0)
    return [float(np.linalg.norm(p[i + 1] - p[i]) - cut[i] - cut[i + 1]) for i in range(len(p) - 1)]


def moved(name, path, shift):
    """Path of a cable once the scanner is pushed by shift; Z from the beam plane of the back place."""
    n = max(i for i, q in enumerate(path) if q[0][2] < -90) if name in ROLLS else None         # last corner of the loop
    return [([*q[:2], q[2] + shift * (1 if n is None or i == 0 else 0.5 if i <= n else 0)], r) for i, (q, r) in enumerate(path)]


def parts(M, zb, shift=0.0):
    """Bodies in the machine frame; zb: Z of the beam plane in the back place, shift: way pushed towards the tools."""
    Q, out, o = load("scanner_head"), [], np.array([0, 0, zb + shift])

    def add(name, color, kind="bought"):
        P = M.Part(name, kind=kind, color=color)
        out.append((name, P, None, "scanner"))
        return P
    for n, (lo, hi) in Q["boxes"].items():
        add(n, COLOR[n]).box(list(np.array(lo) + o), list(np.array(hi) + o))
    for n, (at, d, af, length) in Q["glands"].items():
        add(n, "#1b1e21").cyl(list(np.array(at, float) + o), d, af, length)
    for n, c in Q["cables"].items():
        q = rounded(moved(n, c["path"], shift)) + np.array([0, 0, zb])
        for k, (u, v) in enumerate((u, v) for u, v in zip(q[:-1], q[1:]) if np.linalg.norm(v - u) > 0.05):       # one body per piece: SolidCraft cannot join pieces at an angle
            L = float(np.linalg.norm(v - u))
            add(f"{n}.{k}", "#3b82d6" if c["d"] > 6 else "#e08a1e").cyl(list(u), list((v - u) / L), c["d"], L)
    b = Q["bridge"]
    (x0, x1), (y0, y1), (z0, z1), (p0, p1) = b["x"], b["y"], b["z"], b["post_x"]
    P = add("scan_bridge", "#8a5fb0", "machined")
    zs = zb + shift
    P.box([p0, M.Y_SAD, z0 + zs], [p1, y1, z1 + zs]), P.box([x0, y0, z0 + zs], [x1, y1, z1 + zs])
    y, (xa, xb), (za, zc) = M.Y_SAD, ARM["x"], ARM["z"]
    P, t = add("scan_cable_arm", "#8a5fb0", "machined"), zb + M.BEAM_D          # one laser-cut sheet, screwed to the saddle; the apron hangs on it and its edge guides the foot; screws in design/fastening.py
    P.box([FOOT_X + 0.05, y, zb - 104.9], [xb, y + ARM["t"], t - 15]), P.box([xa, y, za + zb], [xb, y + ARM["t"], zc + zb])
    G = add("scan_foot_clamps", "#23272a")
    for (x, z), d, h in zip(GUIDES, (10.0, 24.0), (4.0, 18.0)):
        G.cyl([x, y - 15, t + z], [0, 1, 0], 4.9, 15.1), G.cyl([x, y + 0.05, t + z], [0, 1, 0], 6.0, 5), G.cyl([x, y + 5.02, t + z], [0, 1, 0], d, h)
    return out
