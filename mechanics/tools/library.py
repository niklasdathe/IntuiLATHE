"""IntuiCAM's tool library `intui-standard`, written from params/tools.yaml.

The holder plan is rows [s, c_lo, c_hi] about the nose centre (IntuiCAM, holder.rs HolderBody::plan):
s behind the nose centre along the shank, c across it, away from the cutting side.
"""
from __future__ import annotations

from shapely.geometry import LineString, Polygon, box
from shapely.ops import unary_union

from .model import INSERTS, every_tool, spec, thread_outline, threading_head, turning_head


def rows(shape, y_to, y_from=0.0, re=0.0):
    """Section widths of a plan outline (tool frame) at every corner, about the nose centre (re, -re)."""
    ys = {y_from, y_to}
    for g in getattr(shape, "geoms", [shape]):
        ys |= {y for _, y in g.exterior.coords if y_to < y < y_from}
    out = []
    ys = sorted(ys, reverse=True)
    for a, b in zip(ys, ys[1:]):
        if a - b < 1e-6:
            continue
        for y in (a - 1e-7, b + 1e-7):                  # both sides of a corner, so steps stay steps
            s = shape.intersection(LineString([(-100, y), (100, y)]))
            if not s.is_empty:
                row = [round(-y - re, 3), round(s.bounds[0] - re, 3), round(s.bounds[2] - re, 3)]
                if not out or row != out[-1]:
                    out.append(row)
    return out


def shank(q, cut_to):
    return box(q["f"] - q["b"], -cut_to, q["f"], -q["head_l"] + 1)


def body(q, l1, l2, plan, h=None, b=None, round_=False):
    r = {"h": h or q["h"], "b": b or q["b"], "f": q["f"], "l1": l1, "l2": l2,
         "source": f"IntuiLATHE mechanics/params/tools.yaml {spec()['version']}: {q['tag']}", "plan": plan}
    if round_:
        r["round"] = True
    return r


def kind(q):
    hold = spec()["holding"]
    cut, sl, ch = hold["outside"]["cut_to"], hold["sleeve"], hold["chuck"]
    k = q["kind"]
    if k == "turning":
        shape = unary_union([Polygon(turning_head(q)[0]), shank(q, cut)])
        return {"type": "turning", "insert": q["insert"], "holder": q["holder"], "internal": False, "min_bore_diameter": 0.0,
                "body": body(q, cut, q["head_l"], rows(shape, -cut, re=INSERTS[q["insert"]][3]))}
    if k == "parting":
        x0 = (q["width"] - q["blade_t"]) / 2
        shape = unary_union([box(x0, -q["reach"] - 1, x0 + q["blade_t"], -0.6), box(x0, -q["head_l"], q["f"], -q["reach"]), shank(q, cut)])
        return {"type": "parting", "width": q["width"], "max_depth": q["reach"],
                "body": body(q, cut, q["head_l"], rows(shape, -cut, -0.6, re=0.1))}
    if k == "threading":
        ins = Polygon(thread_outline(q)[0])
        shape = unary_union([Polygon(threading_head(q)), ins, shank(q, cut)])
        # in front of this only the 60 deg point stands, which IntuiCAM draws itself
        y0 = -q["edge_x"] / 0.57735
        return {"type": "threading", "profile_angle_deg": 60.0, "min_pitch": q["pitch"][0], "max_pitch": q["pitch"][1], "internal": False,
                "min_bore_diameter": 0.0, "body": body(q, cut, q["head_l"], rows(shape, -cut, y0, re=0.05))}
    collar = lambda c: [c - sl["collar_d"] / 2, c + sl["collar_d"] / 2]
    if k == "boring":
        re, d, f = INSERTS[q["insert"]][3], q["d"], q["f"]
        (cx, dh), (s0, s1) = q["head_c"], q["head_s"]
        bar = [f - d / 2, f + d / 2]
        p = [[s0, cx - dh / 2, cx + dh / 2], [s1, cx - dh / 2, cx + dh / 2], [s1, *bar], [q["out"], *bar],
             [q["out"], *collar(f)], [q["out"] + sl["collar_l"], *collar(f)]]
        return {"type": "turning", "insert": q["insert"], "holder": q["holder"], "internal": True, "min_bore_diameter": float(q["min_bore"]),
                "body": body(q, q["out"] + sl["collar_l"], q["head_l"], [[round(v - re, 3) for v in r] for r in p], h=d, b=d, round_=True)}
    if k in ("threading_in", "grooving_in", "threading_bar"):
        d, f = q["d"], q["f"]
        bar = [f - d / 2, f + d / 2]
        if k != "threading_bar":
            e, neck, back = q["edge_y"], q["neck"], q["reach"] - q["edge_y"]
        else:
            e, neck, back = q["edge_x"], [f - q["d_neck"] / 2, f + q["d_neck"] / 2], q["reach"] - q["edge_x"]
        p = [[-e, *neck], [back, *neck], [back + min(d / 4, (q["out"] - e - back) / 2), *bar], [q["out"] - e, *bar], [q["out"] - e, *collar(f)], [q["out"] - e + sl["collar_l"], *collar(f)]]
        bar = {"internal": True, "min_bore_diameter": float(q["min_bore"]),
               "body": body(q, q["out"] - e + sl["collar_l"], back, [[round(v - 0.05, 3) for v in r] for r in p], h=d, b=d, round_=True)}
        if k == "grooving_in":
            return {"type": "grooving", "width": q["width"], "corner_radius": q["corner_r"], "max_depth": q["tooth"], **bar}
        return {"type": "threading", "profile_angle_deg": 60.0, "min_pitch": q["pitch"][0], "max_pitch": q["pitch"][1], **bar}
    if k == "drill":
        return {"type": "drill", "diameter": q["d"], "point_angle_deg": float(q["point"]), "flute_length": float(q["flute_l"]), "material": "hss",
                "holder": {"kind": {"type": "er_collet_chuck", "collet": "Er20", "nut": "MiniM", "body_diameter": float(ch["body_d"]),
                                    "body_length": round(ch["nose_l"] - 20.0, 3), "adapter": None},   # IntuiCAM draws an ER20 nut 20 mm long
                           "stickout": float(q["out"]), "mount": "turret_axial", "source": f"{ch['tag']} ({ch['src']})"}}
    if k == "centre":
        r, bush = sl["collar_d"] / 2, hold["bush"]
        n = bush["collar_l"] if q["d_shank"] < sl["bore"] else 0.0        # the bush's collar stands in front of the sleeve's
        out, collars = float(q["out"] - n), [(0.0, n, bush["collar_d"] / 2)] if n else []
        collars.append((n, n + sl["collar_l"], r))
        return {"type": "centre_drill", "hole": {"pilot_diameter": q["d_pilot"], "diameter": q["hole"][0], "depth": q["hole"][1]},
                "shank_diameter": float(q["d_shank"]), "stickout": out,
                "holder": {"kind": {"type": "custom", "segments": [{"z0": float(a), "z1": float(b), "r0": c, "r1": c} for a, b, c in collars]},
                           "stickout": out, "mount": "turret_axial", "source": f"{sl['tag']} ({sl['src']})"}}
    raise ValueError(k)


def places():
    """The turret station of every tool. Swap parts name the station of the tool they replace, which is listed first."""
    order = spec()["stations"]
    free = order.index(None)                            # a tool that replaces none stands in the free place
    return [{"tool": q.get("num", q["t"]), "pocket": (order.index(q["t"]) if q["t"] in order else free) + 1} for q in every_tool() if q["kind"] != "stop"]          # IntuiCAM keeps the bar stop with the machine, not with the tools


def library():
    return {"id": "intui-standard", "name": "Intui standard set", "stations": places(),
            "tools": [{"id": q["id"], "name": q["name"], "number": q.get("num", q["t"]), "kind": kind(q)} for q in every_tool() if q["kind"] != "stop"]}
