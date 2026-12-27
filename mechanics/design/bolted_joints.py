"""How much the screwed flat joints give way at the tool: python3 -m design.bolted_joints   writes design/bolted_joints.json and .png

The stiffness model (design/concept.py) holds the turret on its foot, the slides on their carriages and the chuck on the flange as rigid. Here each of these joints gets the
stiffness of two ground steel faces pressed together: closing = ALPHA * p ** M in um, p in N/cm2 (Weck/Brecher, Werkzeugmaschinen 2, pp. 38 to 40, taken from issue 229). The slope at the
pressure of the screws is the spring. Along the face Mindlin's ratio 2 (1 - nu) / (2 - nu) for a contact that does not slip.
Assumed: the pressure is the same all over the face (really it is higher at the screws), screws tightened as in docs/assembly.md with a torque factor of 0.2, the faces ground. The turret housing is aluminium, taken as steel here.
"""
from __future__ import annotations

import json
import math

import manifold3d as M3
import numpy as np

from intuilathe.params import ROOT, k

ALPHA, M, NU, TORQUE_K = 0.6, 0.4, 0.3, 0.2
TORQUE = {"M4": 4.1, "M5": 8.8, "M8": 25.0}                                  # Nm, docs/assembly.md; the nuts of the chuck only 15
SHEAR = 2 * (1 - NU) / (2 - NU)


def preload(d, nm):
    """Force of one screw, N: M = K F d."""
    return nm / (TORQUE_K * d * 1e-3)


def per_area(p):
    """Spring of 1 cm2 of joint, N/um, at the pressure p in N/cm2."""
    return 1 / (ALPHA * M * p ** (M - 1))


def moments(polygons):
    """Area, middle and second moments (about the middle) of a section, from its polygons (holes run the other way)."""
    a = sx = sy = xx = yy = xy = 0.0
    for q in polygons:
        x, y = np.asarray(q, float).T
        u, v = np.roll(x, -1), np.roll(y, -1)
        c = x * v - u * y
        a, sx, sy = a + c.sum() / 2, sx + ((x + u) * c).sum() / 6, sy + ((y + v) * c).sum() / 6
        xx, yy, xy = xx + ((x * x + x * u + u * u) * c).sum() / 12, yy + ((y * y + y * v + v * v) * c).sum() / 12, xy + ((x * v + 2 * x * y + 2 * u * v + u * y) * c).sum() / 24
    mx, my = sx / a, sy / a
    return a, (mx, my), (xx - a * mx * mx, yy - a * my * my, xy - a * mx * my)


def flexibility(area, middle, second, force, tip):
    """3x3 flexibility at the tip in um/N of one joint; middle and tip in mm in the frame of the joint: two axes in the face, third along its normal. area mm2, second mm4."""
    kn = per_area(force / (area / 100)) / 100                                 # N/um per mm2
    r = np.asarray(tip, float) - np.asarray(middle, float)
    (ixx, iyy, ixy) = second
    out = np.diag([1 / (SHEAR * kn * area)] * 2 + [1 / (kn * area)])
    T = np.array([[0, r[2], -r[1]], [-r[2], 0, r[0]], [r[1], -r[0], 0]])       # turning by w moves the tip by w x r = T w
    turn = np.array([[kn * iyy, -kn * ixy, 0], [-kn * ixy, kn * ixx, 0], [0, 0, SHEAR * kn * (ixx + iyy)]])
    return out + T @ np.linalg.inv(turn) @ T.T


def joints(pose="cut"):
    """[(name, 3x3 flexibility at the tip in X, Y, Z of the machine, pressure N/cm2, area cm2)]."""
    from turret.meshfit import meshes

    from . import concept as C, enclosure as E, spindle as S
    want = {"turret_body": None, **{f"{a}block{i}{j}": None for a in "xz" for i in "01" for j in "01"}}
    parts = [(n, p, A, g) for n, p, A, g in E.scene(pose) if n in want]
    solid = meshes(parts, 0.1)
    for n, p, A, _ in parts:
        if A is not None:
            solid[n] = solid[n].transform(np.asarray(A)[:3])
    tip = np.array([20.0, 0.0, C.M.plane(pose)])

    def face(names, top, n, thread):
        """Joint on faces that look along Y, cut just inside the body."""
        polys = []
        for q in names:
            b = solid[q].bounding_box()
            y = b[4] - 0.3 if top else b[1] + 0.3
            polys += [np.asarray(p) for p in solid[q].transform([[0, 0, 1, 0], [1, 0, 0, 0], [0, 1, 0, 0]]).slice(y).to_polygons()]   # (z, x) in the plane, y up
        a, m, s = moments(polys)
        F = flexibility(a, (*m, y), s, n * preload(float(thread[1:]), TORQUE[thread]), (tip[2], tip[0], tip[1]))
        order = [1, 2, 0]                                                      # X, Y, Z out of (z, x, y)
        return F[np.ix_(order, order)], n * preload(float(thread[1:]), TORQUE[thread]) / a * 100, a / 100
    out = [("turret on its foot, 4 M8", *face(["turret_body"], False, 4, "M8")),
           ("turret foot on the X carriages, 16 M4", *face([f"xblock{i}{j}" for i in "01" for j in "01"], True, 16, "M4")),
           ("saddle on the Z carriages, 16 M5", *face([f"zblock{i}{j}" for i in "01" for j in "01"], True, 16, "M5"))]
    f = S.G["flange"]
    ring = M3.CrossSection.circle(f["d"] / 2, 128) - M3.CrossSection.circle(S.K["register"] / 2, 128)
    for x, y in S.STUDS:
        ring -= M3.CrossSection.circle(S.G["stud"]["hole"] / 2, 32).translate((x, y))
    a, m, s = moments(ring.to_polygons())
    force = 3 * preload(S.K["thread"], 15.0)
    out.append(("chuck on the flange, 3 M8", flexibility(a, (*m, 0.0), s, force, (20.0, 0.0, tip[2])), force / a * 100, a / 100))
    return out


def chuck_tilt():
    """Tilt spring of the joint between chuck and flange, Nm/rad."""
    from . import spindle as S
    ro, ri = S.G["flange"]["d"] / 2, S.K["register"] / 2
    a = math.pi * (ro ** 2 - ri ** 2)
    return per_area(3 * preload(S.K["thread"], 15.0) / (a / 100)) / 100 * a * (ro ** 2 + ri ** 2) / 4    # N/um mm2 = Nm/rad


def figure(r):
    """What gives way at the tool in X, the screwed joints beside the largest parts of the model."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    own = json.loads((ROOT / "design" / "result.json").read_text())["c_xx_owners"]
    bars = [(n, 1e3 * v, "#8a9199") for n, v in sorted(own.items(), key=lambda q: -q[1])[:6]] + [(n, q["um_per_kN_XYZ"][0], "#2a6fb0") for n, q in r["joints"].items()]
    bars[0] = ("chuck, jaws and work (assumed)", *bars[0][1:])
    fig, ax = plt.subplots(figsize=(9, 4.4), dpi=150)
    y = range(len(bars))[::-1]
    ax.barh(y, [b[1] for b in bars], color=[b[2] for b in bars], height=0.62)
    for i, b in zip(y, bars):
        ax.text(b[1] + 0.4, i, f"{b[1]:.1f}", va="center", fontsize=10)
    ax.set_yticks(list(y), [b[0] for b in bars], fontsize=10)
    ax.set_xlabel("gives way at the tool in X, µm per kN")
    ax.set_title("Screwed joints (blue) hardly matter beside the rest (grey)", loc="left", fontsize=12)
    ax.spines[["top", "right"]].set_visible(False)
    fig.text(0.01, 0.01, "Calculated, nothing measured. Joints: two ground steel faces, even pressure (assumed).", fontsize=8, color="#666666")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(ROOT / "design" / "bolted_joints.png")


def main():
    now = np.array(json.loads((ROOT / "design" / "result.json").read_text())["flexibility_um_per_N"])
    rows = joints()
    then = now + sum(F for _, F, *_ in rows)
    r = {"joints": {n: {"pressure_N_per_cm2": round(p), "area_cm2": round(a, 1), "um_per_kN_XYZ": [round(1e3 * F[i, i], 2) for i in range(3)]} for n, F, p, a in rows},
         "k_now": [round(1 / now[i, i], 2) for i in range(3)], "k_with_joints": [round(1 / then[i, i], 2) for i in range(3)],
         "chuck_tilt_joint_Nm_rad": round(chuck_tilt(), -4), "chuck_tilt_assumed_Nm_rad": k("chuck_joint_tilt") / 1e3}
    (ROOT / "design" / "bolted_joints.json").write_text(json.dumps(r, indent=1) + "\n")
    figure(r)
    print(json.dumps(r, indent=1))


if __name__ == "__main__":
    main()
