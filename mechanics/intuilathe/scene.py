"""SolidCraft scenes: shared bought parts as envelopes, fit check and renders."""
from __future__ import annotations

import json
import math
import subprocess
import sys

import numpy as np

from .params import ROOT, load
from .sclib import Part, cli, emit, mat, run_script, snapshot

OUT = ROOT / "out"


def rot_to_world(slant_deg: float):
    """Machine frame (X slant, Y out of the bed, Z spindle) to the CAD world used for renders:
    world x = Z (spindle, tailstock to the right), y = to the rear, z = up."""
    a = math.radians(slant_deg)
    # columns: images of machine X, Y, Z
    return np.array([[0, 0, 1], [math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0]])


def bought(name, color="#8d99a6", opacity=1.0):
    return Part(name, kind="bought", color=color, opacity=opacity, material="bought")


def spindle_parts(adapter=0.0, work=(40, 60)):
    c, s = load("components")["chuck"], load("components")["spindle"]
    sh = bought("spindle_shaft", "#b8bec5")
    sh.cyl([0, 0, s["rear_z"] - 45], [0, 0, 1], s["shaft_d"] - 0.02, -s["rear_z"] + 45)
    ck = bought("chuck", "#6f7780")
    ck.cyl([0, 0, adapter], [0, 0, 1], c["d"], c["l"])
    for i in range(3):
        a = math.radians(90 + 120 * i)
        u = np.array([math.cos(a), math.sin(a), 0])
        v = np.array([-u[1], u[0], 0])
        ck.prism(list(u * 21 - v * 8 + np.array([0, 0, adapter + c["l"] - 0.5])), list(u), list(v),
                 [(0, 0), (28, 0), (28, 16), (0, 16)], c["jaws"] + 0.5)
    w = bought("work", "#d6a24a")
    w.cyl([0, 0, adapter + c["l"] + 1], [0, 0, 1], work[0], c["jaws"] + work[1] - 1)
    return [(p.name, p, None, "spindle") for p in (sh, ck, w)]


def turret_parts(tip, body_side=+1, index=0):
    """8-station disc turret whose active OD tool tip is at `tip` (x, y, z); the body is on the
    +Z side for body_side = +1. Tools: 4 radial 12 x 12, 4 axial D16 bars pointing to -Z.
    index: stations turned on; odd brings a bar to the work."""
    t = load("components")["turret"]
    x0, y0, z0 = tip
    ax = x0 + t["tip_r"]
    zd = z0 + 8 if body_side > 0 else z0 - 8 - t["disc_t"]
    d = bought("turret_disc", "#c0c6cc")
    d.cyl([ax, y0, zd - (0 if body_side > 0 else 0)], [0, 0, 1], t["disc_d"], t["disc_t"])
    b = bought("turret_body", "#55606b")
    bz = zd + t["disc_t"] if body_side > 0 else zd - t["body"][2]
    b.box([ax - t["body"][0] / 2, y0 - t["body"][1] / 2, bz], [ax + t["body"][0] / 2, y0 + t["body"][1] / 2, bz + t["body"][2]])
    tl = []
    for i in range(8):
        a = math.pi + (i + index) * math.pi / 4
        u = np.array([math.cos(a), math.sin(a), 0])
        v = np.array([-u[1], u[0], 0])
        p = bought(f"tool_{i + 1}", "#e0b400" if i == 0 else "#a58a1f")
        c = np.array([ax, y0, 0])
        if i % 2 == 0:
            r0, r1 = t["disc_d"] / 2 - 2, t["tip_r"]
            p.prism(list(c + u * r0 - v * 6 + np.array([0, 0, z0])), list(u), list(v), [(0, 0), (r1 - r0, 0), (r1 - r0, 12), (0, 12)], 9)
        else:
            q = c + u * t.get("bar_r", t["disc_d"] / 2 - 16)
            p.cyl([q[0], q[1], zd - 55], [0, 0, 1], 16, 56)
        tl.append(p)
    return [(p.name, p, None, "turret") for p in [d, b, *tl]]


def scanner_parts(beam_z, azimuth_deg, flip=False, arms=+1):
    """IntuiSCAN v2.6 envelopes and beam. azimuth: angle of the scanned radius r from machine +X
    about +Z (180 = the edge on the far side from the turret). flip swaps rx and tx.
    arms: +1 long arms towards the tailstock (v2.6), -1 mirrored, back beside the headstock
    (asked for by the owner 2026-12-21, not designed yet on the scanner side)."""
    s = load("components")["scanner"]
    a = math.radians(azimuth_deg)
    r = np.array([math.cos(a), math.sin(a), 0])
    z = np.array([0, 0, 1.0])
    p = np.cross(z, r) * (-1 if flip else 1)
    out = []
    for key, col, op in (("rx", "#2f6db3", 1.0), ("tx", "#2a8f6a", 1.0), ("gland", "#1b1e21", 1.0), ("beam", "#ff3030", 0.35)):
        e = s[key]
        P = Part(f"scan_{key}", kind="beam" if key == "beam" else "bought", color=col, opacity=op)
        o = p * e["p"][0] + r * e["r"][0]
        w, h = e["p"][1] - e["p"][0], e["r"][1] - e["r"][0]
        x_dir, y_dir, ww, hh = (p, r, w, h) if np.cross(p, r)[2] > 0 else (r, p, h, w)
        P.prism(list(o + z * (beam_z + (e["z"][0] if arms > 0 else -e["z"][1]))), list(x_dir), list(y_dir), [(0, 0), (ww, 0), (ww, hh), (0, hh)], e["z"][1] - e["z"][0])
        out.append((P.name, P, None, "scanner"))
    return out


def scene_cmds(parts, slant_deg, hide=()):
    W = mat(rot_to_world(slant_deg))
    cmds = []
    for name, P, M, g in parts:
        if name in hide or g in hide:
            continue
        T = W if M is None else mat(W[:, :3] @ np.asarray(M)[:, :3], W[:, :3] @ np.asarray(M)[:, 3])
        cmds += emit(P, name, T)
    return cmds


def interference(parts, slant_deg, tag, ignore=(), min_mm3=1.0):
    """Overlapping body pairs (name, name, mm3), except pairs in `ignore` and pairs inside
    one shared bought group (turret with turret, spindle with spindle)."""
    grp = {n: g for n, _, _, g in parts}
    names = list(grp)
    # Two cubes far away that share 500 mm3: a run that does not report them has not checked anything.
    canary = []
    for n, x in (("canary_a", 5000.0), ("canary_b", 5005.0)):
        P = Part(n, kind="bought", color="#ffffff")
        P.box([x, 0, 0], [x + 10, 10, 10])
        canary.append((n, P, None, n))
    cmds = scene_cmds([*parts, *canary], slant_deg) + [{"command": "inspect.interference", "params": {"bodies": [*names, "canary_a", "canary_b"], "budget_s": 1500}}]
    f = OUT / f"{tag}_fit.json"
    r = run_script(cmds, str(f), results=True)
    found = []

    def walk(o):
        if isinstance(o, dict):
            if "a" in o and "b" in o and any(k.startswith("volume") for k in o):
                v = next(o[k] for k in o if k.startswith("volume"))
                found.append((o["a"], o["b"], float(v)))
            for x in o.values():
                walk(x)
        elif isinstance(o, list):
            for x in o:
                walk(x)
    res = r.get("results") if isinstance(r, dict) else r            # the CLI prints one entry per command
    if not isinstance(res, list) or len(res) != len(cmds):
        raise RuntimeError(f"overlap check of {tag} gave no readable result: {str(r)[:500]}")
    last = res[-1]
    # the CLI stops at its time budget and lists what it has found so far, so a busy computer can look like a clean design
    left = {k: last.get(k) for k in ("budget_exceeded", "truncated", "pairs_not_checked", "unchecked", "skipped_pairs")}
    if any(v is None or v for v in left.values()):
        raise RuntimeError(f"overlap check of {tag} is not complete: {left}")
    walk(last)
    seen = [v for a, b, v in found if {a, b} == {"canary_a", "canary_b"}]
    if not seen or abs(seen[0] - 500) > 1:
        raise RuntimeError(f"overlap check of {tag} missed the known overlap: {seen}")
    found = [q for q in found if not q[0].startswith("canary")]
    ig = {frozenset(p) for p in ignore}
    return [(a, b, round(v, 1)) for a, b, v in found if v > min_mm3 and frozenset((a, b)) not in ig
            and not (grp.get(a) == grp.get(b) and grp.get(a) in ("turret", "spindle"))]


CAMERAS = {   # same for every concept
    "iso": {"target": [150, 40, -40], "yaw": 0.65, "pitch": 0.42, "distance": 1050, "fov": 0},
    "bed": {"target": [195, -30, -140], "yaw": 0.65, "pitch": 0.3, "distance": 900, "fov": 0},
    "apart": {"target": [195, -30, -330], "yaw": 0.65, "pitch": 0.3, "distance": 1500, "fov": 0},
    "inside": {"target": [250, -30, -140], "yaw": -0.95, "pitch": 0.25, "distance": 800, "fov": 0},
    "enclosure": {"target": [100, 60, 0], "yaw": 0.55, "pitch": 0.33, "distance": 1650, "fov": 0},
    "left": {"target": [100, 60, 0], "yaw": 0.95, "pitch": 0.3, "distance": 1500, "fov": 0},
    # seen from the tailstock, operator on the left
    "end": {"target": [100, 40, -20], "yaw": -1.5708, "pitch": 0.0, "distance": 850, "fov": 0},
    "front": {"target": [150, 0, -20], "yaw": 0.0, "pitch": 0.0, "distance": 850, "fov": 0},
}


def render(parts, slant_deg, tag, out_png, cam="iso", hide=(), w=1500, h=1000):
    OUT.mkdir(exist_ok=True)
    f = OUT / f"{tag}_{cam}.json"
    f.write_text(json.dumps({"commands": scene_cmds(parts, slant_deg, hide)}))
    return snapshot(str(f), str(out_png), w, h, camera=CAMERAS[cam])


def main(argv):
    """python -m intuilathe.scene <concept id> [pose ...]: fit check and renders of each pose."""
    from .scorecard import folder, load_concept
    c = load_concept(argv[0])
    d = folder(argv[0])
    for pose in argv[1:] or ["cut", "scan"]:
        parts = c.scene(pose)
        bad = interference(parts, c.SLANT_DEG, f"{argv[0]}_{pose}", getattr(c, "FIT_IGNORE", ()))
        print(argv[0], pose, "overlaps:", bad or "none")
        for cam in ("iso", "end"):
            print("  ", render(parts, c.SLANT_DEG, f"{argv[0]}_{pose}", d / f"{pose}_{cam}.png", cam))


if __name__ == "__main__":
    main(sys.argv[1:])
