"""Machine units shared by all concepts: spindle + chuck + work, and turret + tool.

Machine frame (ISO 841 for X and Z): origin on the spindle axis at the nose flange face,
+Z along the spindle away from the headstock, +X radially from the axis towards the turret,
+Y = Z x X, out of the bed towards the operator (up and to the front on a slant bed).
The bed lies at negative Y. With slant angle a between X and the horizontal, gravity acts
along -(sin a, cos a, 0).
"""
from __future__ import annotations

import math

import numpy as np

from .frame import STEEL, Model, rect, round_bar
from .params import k, load


def chuck_face_z() -> float:
    c = load("components")["chuck"]
    return c["l"] + c["jaws"]


def add_spindle_and_work(m: Model, housing_front: str, housing_rear: str, work_d=40.0, z_from_jaws=40.0,
                         adapter=0.0):
    """Shaft on two bearings tied to the concept's housing nodes, chuck, steel work.
    housing nodes: any nodes of the headstock; the springs act at the true bearing centres.
    adapter: axial length added between nose and chuck. Returns (node, contact point)."""
    s, c = load("components")["spindle"], load("components")["chuck"]
    kr, ka = k("spindle_bearing_radial"), k("spindle_bearing_axial")
    zf, zr = s["front_z"], s["rear_z"]
    m.node("sp_front", (0, 0, zf))
    m.node("sp_rear", (0, 0, zr))
    m.node("sp_nose", (0, 0, 0))
    m.node("ck", (0, 0, adapter + c["l"] / 2))
    zj = adapter + c["l"] + c["jaws"]
    m.node("wk_root", (0, 0, zj - 10))
    m.node("wk_tip", (0, 0, zj + z_from_jaws))
    sh = round_bar(s["shaft_d"], s["bore_d"])
    m.beam("sp_rear", "sp_front", sh, group="spindle", ref=(0, 1, 0))
    m.beam("sp_front", "sp_nose", sh, group="spindle", ref=(0, 1, 0))
    m.spring("sp_front", housing_front, [kr, kr, ka], at=(0, 0, zf), group="spindle bearings")
    m.spring("sp_rear", housing_rear, [kr, kr, 0], at=(0, 0, zr), group="spindle bearings")
    m.spring("sp_front", housing_front, [0, 0, 0, 0, 0, 1e9], at=(0, 0, zf), group="spindle bearings")
    m.rigid("sp_nose", "ck", group="chuck")
    m.mass("ck", c["mass"], size=(c["d"], c["d"], c["l"]))
    m.mass("sp_front", s["mass"] / 3)
    kj, kt = k("chuck_joint_radial"), k("chuck_joint_tilt")
    m.spring("wk_root", "ck", [kj, kj, 2 * kj, kt, kt, kt], at=(0, 0, zj - 10), group="chuck")
    m.beam("wk_root", "wk_tip", round_bar(work_d), group="work", ref=(0, 1, 0))
    return "wk_tip", np.array([work_d / 2, 0, zj + z_from_jaws])


def add_turret(m: Model, slide: str, contact, axis_offset=(None, 0.0), body_z=100.0):
    """Turret on the cross-slide node `slide`. contact: tool tip point (x, y, z).
    The disc axis is parallel to Z, tip_r further out in X, at y = axis_offset[1].
    body_z: distance from the tip plane to the turret body centre, on the tailstock (+Z) side
    when positive. The slide node is tied rigidly to the turret body base; the concept models
    everything below. Returns the tool node; force acts at `contact`."""
    t = load("components")["turret"]
    x0, y0, z0 = contact
    ax = x0 + t["tip_r"]
    if "flex" in t:
        return _add_finished_turret(m, slide, contact, t)
    m.node("tu_body", (ax, axis_offset[1], z0 + body_z))
    m.node("tu_disc", (ax, axis_offset[1], z0 + 8))
    m.node("tool", (x0 + t["holder"][2], y0, z0))
    m.rigid(slide, "tu_body", group="rigid")
    m.mass("tu_body", t["mass"] * 0.65, size=t["body"])
    m.mass("tu_disc", t["mass"] * 0.35, size=(t["disc_d"], t["disc_d"], t["disc_t"]))
    kr, kt, ks = k("turret_lock_radial"), k("turret_lock_tilt"), k("turret_lock_spin")
    zc = z0 + 8 + math.copysign(t["disc_t"] / 2, body_z)
    m.spring("tu_disc", "tu_body", [kr, kr, 2 * kr, kt, kt, ks], at=(ax, axis_offset[1], zc), group="turret")
    m.rigid("tu_disc", "tool", group="rigid")
    m.node("tip", contact)
    m.beam("tool", "tip", rect(t["holder"][0], t["holder"][1]), group="tool holder", ref=(0, 1, 0))
    return "tip"


def _add_finished_turret(m: Model, slide: str, contact, t):
    """The turret of turret/: disc, seat and housing in series, each with its calculated 6x6 flexibility, and the tool, as a
    flexibility too where `flex` has a "holder", else its shank in front of the disc as a beam. t: `flex` as `matrices` in turret/stiffness.json, `mass_kg` as printed by turret.model mass."""
    x0, y0, z0 = contact
    o = np.array([x0 + t["tip_r"], 0.0, z0])                    # origin of the turret frame: index axis, tool plane
    kg = t["mass_kg"]
    m.node("tu_body", o + [0, 0, 90])
    m.node("tu_ring", o + [0, 0, 40])                           # grooved ring on the housing
    m.node("tu_disc", o + [0, 0, 23])
    m.node("tool", (x0 + t["holder"][2], y0, z0))
    m.rigid(slide, "tu_body")
    m.mass("tu_body", kg["body side"], size=t["body"])
    m.mass("tu_disc", kg["disc side"] + kg["tools"], size=(t["disc_d"], t["disc_d"], t["disc_t"]))
    for part, a, b in (("housing", "tu_ring", "tu_body"), ("coupling", "tu_disc", "tu_ring"), ("disc", "tool", "tu_disc")):
        q = t["flex"][part]
        m.joint(a, b, q["F"], o + q["at"], group=f"turret {part}")
    m.node("tip", contact)
    if "holder" in t["flex"]:
        m.joint("tip", "tool", t["flex"]["holder"]["F"], o + t["flex"]["holder"]["at"], group="tool holder")
    else:
        m.beam("tool", "tip", rect(t["holder"][0], t["holder"][1]), group="tool holder", ref=(0, 1, 0))
    return "tip"


def add_block(m: Model, carriage: str, bed: str, at, kn, axis, group):
    """One guide block at a point: stiff in both directions across the rail (kn, N/mm),
    free along `axis`."""
    a = np.asarray(axis, float)
    kv = [kn * (1 - abs(a[i])) for i in range(3)]
    m.spring(carriage, bed, kv, at=at, group=group)


def feet(m: Model, node: str, points, k_foot=8000.0, kh=4000.0):
    """Elastic machine feet to ground (N/mm, bench included; assumed)."""
    for p in points:
        m.spring(node, None, [kh, k_foot, kh], at=p, group="feet")
