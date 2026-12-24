"""The scanner head on the lathe: envelopes, cables, bridge and the sheet that leads its two outgoing cables to the cable chain.
Positions: params/scanner_head.yaml, from the CAD of IntuiSCAN."""
from __future__ import annotations

import math

import numpy as np

from intuilathe.params import load

REPLACED = ("scan_rx", "scan_tx", "scan_gland", "scan_bridge")
FOOT_X = 230.0                                # the foot is wide enough for the electronics box
ARM = {"x": (300.0, 323.0), "z": (-115.0, 269.5), "t": 3.0}     # sheet beside the slide that carries the cables; Z from the beam plane
COLOR = {"scan_rx": "#2f6db3", "scan_tx": "#2a8f6a", "scan_box": "#9aa3ad"}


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


def parts(M, zb):
    """Bodies in the machine frame; zb: Z of the beam plane."""
    Q, out, o = load("scanner_head"), [], np.array([0, 0, zb])

    def add(name, color, kind="bought"):
        P = M.Part(name, kind=kind, color=color)
        out.append((name, P, None, "scanner"))
        return P
    for n, (lo, hi) in Q["boxes"].items():
        add(n, COLOR[n]).box(list(np.array(lo) + o), list(np.array(hi) + o))
    for n, (at, d, af, length) in Q["glands"].items():
        add(n, "#1b1e21").cyl(list(np.array(at, float) + o), d, af, length)
    for n, c in Q["cables"].items():
        q = rounded(c["path"]) + o
        for k, (u, v) in enumerate((u, v) for u, v in zip(q[:-1], q[1:]) if np.linalg.norm(v - u) > 0.05):       # one body per piece: SolidCraft cannot join pieces at an angle
            L = float(np.linalg.norm(v - u))
            add(f"{n}.{k}", "#3b82d6" if c["d"] > 6 else "#e08a1e").cyl(list(u), list((v - u) / L), c["d"], L)
    b = Q["bridge"]
    (x0, x1), (y0, y1), (z0, z1), (p0, p1) = b["x"], b["y"], b["z"], b["post_x"]
    P = add("scan_bridge", "#8a5fb0", "machined")
    P.box([p0, M.Y_SAD, z0 + zb], [p1, y1, z1 + zb]), P.box([x0, y0, z0 + zb], [x1, y1, z1 + zb])
    y, (xa, xb), (za, zc) = M.Y_SAD, ARM["x"], ARM["z"]
    P = add("scan_cable_arm", "#8a5fb0", "machined")                       # one laser-cut sheet, screwed to the saddle under the foot's end; its foot starts behind the rim of the apron
    P.box([FOOT_X + 0.05, y, zb - 104.9], [xb, y + ARM["t"], zb - 75]), P.box([xa, y, za + zb], [xb, y + ARM["t"], zc + zb])
    return out
