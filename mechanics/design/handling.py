"""Standing, tipping and lifting: python3 -m design.handling  writes design/handling.json and handling.png

Mass and centre of the whole lathe come from the bodies of the model (steel, or the masses in design/packing.py). Bench frame as in design/enclosure.py: h to the rear, u up, z along the spindle.
Calculated, nothing has been weighed, lifted or tipped.
"""
from __future__ import annotations

import json
import math

import numpy as np

from intuilathe.params import ROOT, load

from . import enclosure as E
from . import packing as K

P = load("safety")
G = 9.81
FLOOR = -18.05                                # u of the bench under the feet


def bodies(pose="cut", deg=0.0):
    """[(name, kg, (h, u, z))] of the lathe in use. A few balls, springs and turned rings that design/flat.py can not build are left out, and so are cables and hoses."""
    import manifold3d as m3

    from .flat import solid
    out = []
    for n, p, A, _ in E.scene(pose, deg):
        try:
            m = solid(p)
        except (ValueError, m3.ManifoldError):
            continue
        q = m.to_mesh()
        v, t = np.asarray(q.vert_properties, float)[:, :3], np.asarray(q.tri_verts)
        if A is not None:
            A = np.asarray(A, float)
            v = v @ A[:3, :3].T + A[:3, 3]
        a, b, c = (v[t[:, k]] for k in range(3))
        d = np.einsum("ij,ij->i", a, np.cross(b, c)) / 6
        if n.startswith(("scan_cable_", "coolant_loop", "coolant_slide", "coolant_pipe", "cable_", "coolant_tank_hose")) and n not in ("scan_cable_arm", "cable_clamp"):
            continue
        x, y, z = (d[:, None] * (a + b + c) / 4).sum(axis=0) / d.sum()
        out.append((n, K.KG.get(n, abs(d.sum()) * K.STEEL), ((x - y) / E.R2, (x + y - E.Q.BENCH) / E.R2, z)))
    return out


def centre(rows):
    w = np.array([q[1] for q in rows])
    return float(w.sum()), tuple(float(v) for v in (w[:, None] * np.array([q[2] for q in rows])).sum(axis=0) / w.sum())


def front_feet():
    """Angles screwed and glued into the side walls, on which the two front feet stand: the walls themselves end beside the feet, and the floor of the bed starts only at h 51."""
    a, out = P["front_foot"], []
    for i, (z, d) in enumerate(((E.Z[0], 1.0), (E.Z[1], -1.0))):
        span = lambda p, q: tuple(sorted((z + d * p, z + d * q)))
        n, q, _, g = E.body(f"front_foot{i}", E.STEEL, [(E.quad(a["h"], (-3.1, a["up"])), span(0.03, a["t"])), (E.quad(a["h"], (-3.1, a["t"] - 3.1)), span(0.03, a["reach"]))], group="structure")
        q.cyl([*E.xy(K.FEET_H[0], -4.0), K.FEET_Z[i]], [1 / E.R2, 1 / E.R2, 0], 6.6, 5.0, op="cut")
        out.append((n, q, None, g))
    return out


# ---- standing ----
def reactions(kg, at, push=0.0, where=0.0):
    """N on the front, middle and rear pair of feet: stiff body on equal springs, `push` N downwards at h = where."""
    h, w = np.array(K.FEET_H), kg * G
    load_, turn = w + push, w * (at[0] - h.mean()) + push * (where - h.mean())
    return [float(load_ / 3 + turn * (q - h.mean()) / ((h - h.mean()) ** 2).sum()) for q in h]


def standing(kg, at):
    """Degrees to each side at which the lathe tips over the outer feet, and what a person can do to it at the front."""
    q, (h, u, z), up = P["stand"], at, at[1] - FLOOR
    side = {"front": h - K.FEET_H[0], "back": K.FEET_H[-1] - h, "left": z - K.FEET_Z[0], "right": K.FEET_Z[1] - z}
    return {"tips_at_deg": {k: round(math.degrees(math.atan2(v, up)), 1) for k, v in side.items()},
            "pull_at_handle_n": round(kg * G * side["front"] / (q["handle"][1] - FLOOR))}


def foot_angle(kg, at):
    """N/mm2 in the bend of the angle of a front foot, standing and with a person on the front edge."""
    a, q = P["front_foot"], P["stand"]
    w = (a["h"][1] - a["h"][0]) * a["t"] ** 2 / 6
    arm = K.FEET_Z[0] - E.Z[0] - a["t"]
    return {k: round(reactions(kg, at, n, q["lean_at"][0])[0] / 2 * arm / w) for k, n in (("standing", 0.0), ("person", q["lean_n"]))}


def wandering(kg):
    """Force of the Z slide on the feet while it speeds up, against the friction of the rubber."""
    from . import motion
    return {"slide_n": motion.axis("z")["reaction_n"], "friction_n": round(P["stand"]["mu"] * kg * G)}


# ---- lifting ----
def bar_shape():
    """Outline of a bar in (h, z from the middle of the feet inwards) with its two holes."""
    from shapely.geometry import Point, box
    L = P["lifting"]
    g = box(L["holes_h"][0] - L["end"], 0.0, L["holes_h"][1] + L["end"], L["wide"])
    for h in K.FEET_H:
        g = g.difference(Point(h, 0.0).buffer(L["notch_r"], 32))
    for h in L["holes_h"]:
        g = g.difference(Point(h, L["wide"] / 2).buffer(L["hole_d"] / 2, 24))
    return g


def bars():
    """Both bars where they lie on the bench."""
    L, u, out = P["lifting"], FLOOR, []
    for i, (z, d) in enumerate(zip(K.FEET_Z, (1.0, -1.0))):
        Q = E.body(f"lift_bar{i}", "#e8b820", [(E.quad((L["holes_h"][0] - L["end"], L["holes_h"][1] + L["end"]), (u, u + L["t"])), tuple(sorted((z, z + d * L["wide"]))))])
        for h, v, r in [(h, 0.0, L["notch_r"]) for h in K.FEET_H] + [(h, L["wide"] / 2, L["hole_d"] / 2) for h in L["holes_h"]]:
            Q[1].cyl([*E.xy(h, u - 1), z + d * v], [1 / E.R2, 1 / E.R2, 0], 2 * r, L["t"] + 2, op="cut")
        out.append(Q)
    return out


def lifting(kg, at):
    """Load of the bars when four slings hang straight down from a frame, with the whole load taken at the centre of mass, and their stress with and without sand."""
    from . import concept as C
    L, (h, _, z) = P["lifting"], at
    a, b = L["holes_h"]
    ribs = C.S.ribs[0], C.S.ribs[-1]                                       # the cross plates over the bars carry the load into them
    left = (ribs[1] - z) / (ribs[1] - ribs[0])
    front = (b - h) / (b - a)
    wide = L["wide"] - L["notch_r"]
    W, I = wide * L["t"] ** 2 / 6, wide * L["t"] ** 3 / 12
    out = {"bar_kg": round(bar_shape().area * L["t"] * K.STEEL, 1), "share_left": round(left, 2), "share_front": round(front, 2)}
    for name, m in (("empty", kg), ("with_sand", kg + L["sand_kg"])):
        f = max(left, 1 - left) * m * G
        s, x, y = f * front * (h - a) / W, h - a, b - h
        out[name] = {"kg": round(m), "sling_n": round(max(front, 1 - front) * f), "MPa": round(s), "factor": round(L["rm"] / s, 1), "sinks_mm": round(f * x**2 * y**2 / (3 * 210e3 * I * (b - a)), 1)}
    return out


def results():
    m0, a0 = centre(bodies("cut", 0.0))
    _, a1 = centre(bodies("cut", E.OPEN_DEG))
    kg = json.loads((ROOT / "design" / "packing.json").read_text())["machine_kg"]          # with cables, hoses and loose parts
    r = lambda p: [round(v, 1) for v in p]
    return {"kg": kg, "kg_of_the_bodies": round(m0, 1), "centre_lid_shut": r(a0), "centre_lid_open": r(a1), **report(kg, r(a0), r(a1))}


def report(kg, shut, opened):
    return {"standing_lid_shut": standing(kg, shut), "standing_lid_open": standing(kg, opened), "front_foot_n": round(reactions(kg, shut)[0] / 2), "foot_angle_MPa": foot_angle(kg, shut),
            "wandering": wandering(kg), "lifting": lifting(kg, shut)}


def picture(r, out=ROOT / "design" / "handling.png"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle, Polygon as Patch, Rectangle

    from intuilathe.figures import BG, INK, MUTED
    RED, GREEN, BLUE = "#c8202a", "#2f8f5b", "#2a78d6"
    fig, (a, b) = plt.subplots(1, 2, figsize=(14, 6.6), facecolor=BG, width_ratios=(1.25, 1))
    a.add_patch(Patch(E.profile(), fc="#e4e8df", ec=INK, lw=1.6))
    lid = E.turned(E.lid_line(), E.OPEN_DEG)
    a.plot(*zip(*lid), color=E.GREEN, lw=3)
    for h in K.FEET_H:
        a.add_patch(Rectangle((h - 18, FLOOR), 36, 14.8, fc=INK))
    a.plot([-330, 480], [FLOOR, FLOOR], color=MUTED, lw=2)
    L = P["lifting"]
    a.add_patch(Rectangle((L["holes_h"][0] - L["end"], FLOOR), L["holes_h"][1] - L["holes_h"][0] + 2 * L["end"], L["t"], fc="#e8b820", ec=INK, lw=.6))
    for h in L["holes_h"]:
        a.plot([h, h], [FLOOR + 12, 760], color="#b8860b", lw=1.2, ls=(0, (6, 3)))
    a.text(L["holes_h"][0] - 8, 640, "sling, only\nfor lifting", ha="right", color="#8a6508", fontsize=10)
    c, t = r["centre_lid_open"], r["standing_lid_open"]["tips_at_deg"]
    a.add_patch(Circle(c[:2], 9, fc=RED, ec="white", zorder=5))
    a.text(c[0] + 16, c[1] + 6, f"centre of mass\n{r['kg']} kg", color=RED, fontsize=11)
    for foot, k in ((K.FEET_H[0], "front"), (K.FEET_H[-1], "back")):
        a.plot([foot, c[0]], [FLOOR, c[1]], color=RED, lw=1, ls=":")
    a.text(-285, 60, f"tips at\n{t['front']:.0f}°", ha="center", color=INK, fontsize=12), a.text(455, 60, f"tips at\n{t['back']:.0f}°", ha="center", color=INK, fontsize=12)
    a.set(xlim=(-340, 490), ylim=(-45, 1010), aspect="equal"), a.set_axis_off(), a.set_title("From the left, lid open", loc="left", fontsize=13, color=INK)
    s1 = r["lifting"]
    rows = [("Tips forwards", t["front"], GREEN), ("Tips backwards, lid open", t["back"], GREEN), ("Tips to the left", t["left"], GREEN), ("Tips to the right", t["right"], GREEN)]
    for i, (n, v, col) in enumerate(rows):
        b.barh(-i, v, color=col, height=.45), b.text(v + 1, -i, f"{v:.0f}°", va="center", fontsize=11, color=INK), b.text(0, -i + .3, n, fontsize=10.5, color=INK, va="bottom")
    q = P["stand"]["tilt_deg"]
    [b.plot([q, q], [-i - .24, -i + .24], color="white", lw=2) for i in range(4)], b.text(q, -3.42, f"white line: {q:.0f}°, asked for", fontsize=10, color=INK, va="center", ha="center")
    b.set(xlim=(0, 70), ylim=(-4, .75), yticks=[], xticks=[]), b.set_facecolor(BG)
    [b.spines[k].set_visible(False) for k in ("top", "right", "bottom")]
    b.set_title("Slope at which the lathe tips", loc="left", fontsize=13, color=INK)
    e = s1["with_sand"]
    b.text(0, -4.2, f"Lifting bars: {e['MPa']} N/mm² with sand ({e['kg']} kg), {e['factor']} times below breaking", fontsize=10.5, color=INK, va="top")
    fig.text(.012, .012, "Calculated from the model. Nothing has been weighed, tipped or lifted.", fontsize=9.5, color=MUTED)
    fig.tight_layout(rect=(0, .03, 1, 1)), fig.savefig(out, dpi=110, facecolor=BG)


if __name__ == "__main__":
    r = results()
    (ROOT / "design" / "handling.json").write_text(json.dumps(r, indent=1) + "\n")
    print(json.dumps(r, indent=1))
    picture(r)
