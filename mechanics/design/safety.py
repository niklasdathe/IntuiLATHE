"""Safety of the lathe: latch and sensor of the lid, stopping, window, brake of the X slide. python3 -m design.safety  writes design/safety.json and safety.png

Numbers from params/safety.yaml. This is a design with calculated values; it does not replace a risk assessment (ISO 12100) or a certificate.
"""
from __future__ import annotations

import json
import math

from intuilathe.params import ROOT, load

P = load("safety")
G = 9.81


# ---- latch and sensor of the lid ----
def lock(deg=0.0):
    """Latch and magnet sensor inside the right wall, striker and magnet on the front of the lid (envelopes)."""
    from . import enclosure as E
    (l, w, t), (kw, kl, kt), at, c, g = P["lock"]["size"], P["lock_key"]["size"], P["lock_at"], P["sensor"], P["magnet"]["size"]
    h, z, inside = E.HF + at["behind_lid"], E.Z[1] - at["off_wall"], E.HF + E.T + 0.02
    mid, r = at["u"] + l / 2, c["u"] + c["size"][0] / 2
    rs = inside + g[2] + c["gap"]                     # face of the sensor
    zs = z - 1.5                                      # further from the wall than the latch, clear of the rubber
    on_wall = lambda name, color, hh, uu, zz: E.body(name, color, [(E.quad(hh, uu), zz)], group="structure")
    on_lid = lambda name, color, hh, uu, zz: E.body(name, color, [(E.turned(E.quad(hh, uu), deg), zz)])
    su, sh = (c["u"], c["u"] + c["size"][0]), (rs, rs + c["size"][2])
    return [on_wall("lid_lock", "#e8b820", (h, h + w), (at["u"], at["u"] + l), (z - t, z)), on_wall("lid_lock_plate", E.STEEL, (h, h + w), (at["u"], at["u"] + l), (z + 0.02, E.Z[1] - 0.02)),
            on_wall("lid_sensor", "#23272a", sh, su, (zs - c["size"][1], zs)), on_wall("lid_sensor_foot", E.STEEL, sh, su, (zs + 0.02, E.Z[1] - 0.02)),
            on_lid("lid_key", "#c8202a", (inside, E.HF + E.T + kw), (mid - kl / 2, mid + kl / 2), (z - kt, z)),
            on_lid("lid_magnet", "#c8202a", (inside, inside + g[2]), (r - g[0] / 2, r + g[0] / 2), (zs - g[1], zs))]


def plate_screws(name):
    """(h, u) of the countersunk screws M3 that come from outside through the right wall into the plate of the latch or the foot of the sensor; the end cover hides them."""
    from . import enclosure as E
    if name == "lid_lock_plate":
        (l, w, _), at, e = P["lock"]["size"], P["lock_at"], P["lock_at"]["screws_in"]
        h, u = E.HF + at["behind_lid"], at["u"]
        return [(h + a, u + b) for a in (e, w - e) for b in (e, l - e)]
    c = P["sensor"]
    h = E.HF + E.T + 0.02 + P["magnet"]["size"][2] + c["gap"] + c["size"][2] / 2
    return [(h, c["u"] + b) for b in (6.0, c["size"][0] - 6.0)]


def release():
    """Middle (h, u) of the hole through which the latch is freed without current."""
    from . import enclosure as E
    r, at = P["release"], P["lock_at"]
    return E.HF + at["behind_lid"] + r["at"][0], at["u"] + r["at"][1]


def release_plug():
    """Rubber plug in the right wall, sunk in the end cover."""
    from . import enclosure as E
    r, (x, y), side = P["release"], E.xy(*release()), E.Z[1] + E.TW
    Q = E.M.Part("lid_release_plug", kind="bought", color=E.BLACK)
    Q.cyl([x, y, side - E.TW - 0.5], [0, 0, 1], r["wall"] - 0.1, E.TW + 1.0), Q.cyl([x, y, side + 0.02], [0, 0, 1], r["head"][0], r["head"][1])
    return (Q.name, Q, None, "enclosure")


def cut(parts):
    """The way of the release tool through end cover, wall and plate of the latch."""
    from . import enclosure as E
    r, (x, y) = P["release"], E.xy(*release())
    z = E.Z[1] + E.TW
    for n, p, *_ in parts:
        d = {"end_cover": r["cover"], "wall_right": r["wall"], "lid_lock_plate": r["plate"]}.get(n)
        if d:
            a, b = {"end_cover": (z, z + 5), "wall_right": (E.Z[1] - 1, z + 1), "lid_lock_plate": (E.Z[1] - P["lock_at"]["off_wall"] - 0.01, E.Z[1])}[n]
            p.cyl([x, y, a], [0, 0, 1], d, b - a, op="cut")


def room(poses=None):
    """Least gap in mm between lock or key and every other part, at most 20, and the part: {pose: (gap, own part, other)}; and
    the parts it could not look at. Needs manifold3d.
    While the turret swings, its longest outside tool sweeps a circle; there the distance from the index axis counts."""
    import manifold3d as m3
    import numpy as np

    from . import concept as C
    from . import enclosure as E
    from .flat import solid as build
    built = {}

    def solid(p):                                              # most parts stand still: each is built once for all poses
        key = json.dumps(p.cmds, default=str)
        if key not in built:
            built[key] = build(p)
        return built[key]
    mine, out, skipped, t = ("lid_lock", "lid_sensor", "lid_key", "lid_magnet"), {}, set(), load("turret")
    # each on its foot; striker and magnet pass the rubber on the wall with 1 mm, the magnet stands near its sensor on purpose
    seat = {"lid_lock": ("lid_lock_plate",), "lid_sensor": ("lid_sensor_foot", "lid_magnet"), "lid_key": ("lid", "seal_wall1"), "lid_magnet": ("lid", "seal_wall1", "lid_sensor")}
    lead = {"lid_lock": ("cable_lid_latch", "cable_lid_sensor"), "lid_sensor": ("cable_lid_latch", "cable_lid_sensor")}       # their own cables lie still beside them; design.fit sees them
    for pose in poses or E.POSES:
        parts = {n: (p, a) for n, p, a, _ in E.scene(pose)}
        own = {n: solid(parts[n][0]) for n in mine}
        best = (20.0, None, None)
        for n, (p, a) in parts.items():
            if n in mine:
                continue
            try:
                s = solid(p) if a is None else solid(p).transform(np.asarray(a)[:3])
            except (ValueError, m3.ManifoldError):    # turned rings and balls of handles, tailstock and turret
                skipped.add(n)
                continue
            b = np.array(s.bounding_box())
            for m, q in own.items():
                c = np.array(q.bounding_box())
                if n not in seat[m] and n.split(".")[0] not in lead.get(m, ()) and (b[:3] < c[3:] + 20).all() and (c[:3] < b[3:] + 20).all():
                    best = min(best, (-1.0 if (q ^ s).volume() > 1.0 else round(q.min_gap(s, 20.0), 2), m, n))
        if pose in C.SWING:
            v = np.asarray(own["lid_lock"].to_mesh().vert_properties)[:, :2]
            v = np.linspace(v[None], v[:, None], 9).reshape(-1, 2)
            best = min(best, (round(float(np.hypot(v[:, 0] - C.X_TIP[1] - t["tip_r"], v[:, 1]).min() - t["tip_r"] - 1), 1), "lid_lock", "swinging tools"))
        out[pose] = best
    return out, sorted(skipped)


# ---- stop circuit ----
FAULTS = {"latch contact stuck": "lid", "magnet sensor stuck": "lid", "stop contact 1 stuck": "stop", "stop contact 2 stuck": "stop", "R1 welded": "both", "R2 welded": "both", "K1 welded": "both",
          "K2 welded": "both", "return shorted": "both", "mirror contacts bridged": "both"}          # single faults that keep something closed, and the demand that needs the part


def circuit(lid_shut, pressed, wanted, faults=(), hot=False):
    """(K1, K2, what the mirror contacts say): the wiring alone. A broken wire or a dead coil opens a contactor, which is the safe side."""
    on = lambda name, value: value or name in faults
    r1 = on("R1 welded", on("latch contact stuck", lid_shut) and on("stop contact 1 stuck", not pressed))
    r2 = on("R2 welded", on("magnet sensor stuck", lid_shut) and on("stop contact 2 stuck", not pressed))
    back = on("return shorted", wanted and not hot)                                                  # a thermostat in the bay of the drives opens the same wire
    k1, k2 = on("K1 welded", r1 and back), on("K2 welded", r2 and back)
    return k1, k2, on("mirror contacts bridged", not (k1 or k2))


def faults():
    """{fault: {"off": the drives lose the mains whatever is demanded, "found": when the control notices}}. The control keeps the return closed for a moment after a demand, so the
    contacts have to open both contactors by themselves; it wants the mirror contacts to say open then, and before every start, and to say closed while the drives run."""
    out = {}
    for f in FAULTS:
        when, off = [], True
        for demand, (shut, pressed) in {"lid": (False, False), "stop": (True, True)}.items():
            k1, k2, says_open = circuit(shut, pressed, True, (f,))
            off &= not (k1 and k2)
            if not says_open:
                when.append("at the next " + {"lid": "opening of the lid", "stop": "press of the stop button"}[demand])
        if circuit(True, False, True, (f,))[2]:
            when.append("while running")
        if not circuit(True, False, False, (f,))[2]:
            when.append("before the next start")
        out[f] = {"off": off, "found": when}
    return out


def unsafe_pairs():
    """Pairs of faults that keep the mains on when the lid opens or the button is pressed, although each alone would have been noticed first."""
    names = list(FAULTS)
    return [[a, b] for i, a in enumerate(names) for b in names[i + 1:] if any(all(circuit(*d, True, (a, b))[:2]) for d in ((False, False), (True, True)))]


# ---- stopping ----
def inertia(bar=True):
    """kg m2 at the spindle, with the heaviest bar that the chuck alone may hold."""
    from . import motion, spindle_drive
    j = sum(v for k, v in spindle_drive.inertia().items() if not k.startswith("bar"))
    return j + (motion.bar_inertia(motion.P["bar"]["d"], motion.P["bar"]["l"]) if bar else 0.0)


def stop_times():
    from . import motion
    rpm = load("components")["chuck"]["rpm"]
    w, j = rpm * math.pi / 30, inertia()
    coast = sorted(j * w / m for m in P["stopping"]["coast_nm"])
    return {"rpm": rpm, "inertia_kgm2": round(j, 4), "energy_j": round(j * w * w / 2), "braked_s": round(rpm / motion.P["spindle_ramp_rpm_s"], 2), "coasting_s": [round(q) for q in coast]}


def reach_time():
    """Seconds a hand needs from the open edge of the lid to the chuck: only the way inside, opening the lid takes longer."""
    from . import enclosure as E
    from .concept import M
    (x, y), r = E.xy(E.HF, E.SILL), load("components")["chuck"]["d"] / 2
    s = math.hypot(x, y) - r
    return {"way_mm": round(s), "s": round(s / 1000 / P["reach"]["speed_m_s"], 2)}


# ---- window ----
def window():
    c, w = load("components")["chuck"], P["window"]
    v = math.pi * c["d"] / 1000 * c["rpm"] / 60
    return {"chuck_m_s": round(v, 1), "class": w["class"], "limit_m_s": w["to_m_s"], "shot_j": round(w["shot_kg"] * w["shot_m_s"] ** 2 / 2), "enough": c["d"] <= w["chuck_to_mm"] and v <= w["to_m_s"] and w["class"] in w["holds_6mm"]}


# ---- X slide without current ----
def x_slide(friction=None):
    """What holds the slide on its 45 degree bed. Friction is an assumption, so the fall is also given for half of it."""
    from . import concept as C
    from . import motion
    m, lead = motion.moving_kg()["x"], load("bought_parts")["screws"]["x"]["lead"] / 1000
    pull, rub = m * G * math.sin(math.radians(C.SLANT_DEG)), motion.P["friction_n"] if friction is None else friction
    heavy = m + motion.rotating("x") * (2 * math.pi / lead) ** 2
    a = max(0.0, pull - rub) / heavy
    s = (motion.travel()["x_radius"][1] - motion.travel()["x_radius"][0]) / 1000
    return {"moving_kg": round(m, 1), "pull_n": round(pull), "friction_n": rub, "falls": a > 0, "s_for_whole_travel": round(math.sqrt(2 * s / a), 1) if a else None,
            "brake_n": round(P["x_brake"]["hold_nm"] * 2 * math.pi / lead)}


# ---- cost ----
def rate():
    return 200 / (2 * 89.11)


def sensor_eur():
    """Latch, magnet sensor and what belongs to them."""
    p = P["prices"]
    return round((p["lock"]["usd"] + p["sensor"]["usd"]) * rate() + p["lock_small"]["eur"], 1)


def cost():
    p = P["prices"]
    out = {"latch and magnet sensor instead of a plain lock": sensor_eur() - p["lock"]["was"], "brake in the X motor": p["x_brake"]["usd"] * rate(),
           "second contactor": p["contactor"]["eur"], "second contact in the stop button": p["stop_contact"]["eur"]}
    return {k: round(v, 1) for k, v in out.items()}


def contactor_years():
    """MTTFD of one contactor in years, B10D / (0.1 n) (ISO 13849-1 annex C)."""
    u = P["use"]
    return u["contactor_b10d"] / (0.1 * u["openings_day"] * u["days_year"])


def report():
    return {"stop": stop_times(), "reach": reach_time(), "window": window(), "x_slide": x_slide(), "x_slide_half_friction": x_slide(50), "contactor_mttfd_years": round(contactor_years()),
            "stop_circuit": faults(), "unsafe_pairs": unsafe_pairs(), "sensor_eur": sensor_eur(), "added_eur": cost(), "added_total_eur": round(sum(cost().values()))}


def picture(out=ROOT / "design" / "safety.png"):
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch

    from intuilathe.figures import BAR, BG, INK, MUTED
    r = report()
    fig, (a, b) = plt.subplots(2, 1, figsize=(13, 9.6), facecolor=BG, height_ratios=(1.55, 1))
    a.set_xlim(0, 130), a.set_ylim(0, 60), a.axis("off")
    RED, GREEN = "#c8202a", "#1baf7a"

    def box(x, y, w, h, title, text="", col=INK):
        a.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1", fc="white", ec=col, lw=1.6))
        a.text(x + w / 2, y + h - 2.6, title, ha="center", va="center", fontsize=11, color=INK, weight="bold")
        a.text(x + w / 2, y + (h - 4) / 2, text, ha="center", va="center", fontsize=9.5, color=MUTED, linespacing=1.35)

    def way(pts, col=INK, two=False, label="", at=None):
        for d in ((-0.5, 0.5) if two else (0,)):
            q = [(x, y + d) for x, y in pts]
            a.plot(*zip(*q[:-1], q[-1]), color=col, lw=1.4)
        a.annotate("", pts[-1], (pts[-1][0] - 0.01 * (pts[-1][0] - pts[-2][0]), pts[-1][1] - 0.01 * (pts[-1][1] - pts[-2][1])), arrowprops=dict(arrowstyle="-|>", color=col, lw=1.4, mutation_scale=15))
        if label:
            a.text(*at, label, fontsize=9.5, color=col, ha="center", va="center")
    box(1, 20, 25, 15, "Latch and sensor", "contact in the latch\nand a magnet sensor", RED)
    box(1, 41, 25, 13, "Stop button", "2 opening contacts, latches", RED)
    box(39, 28, 20, 20, "Two channels", "each: one sensor,\none stop contact,\na small relay,\none contactor", RED)
    box(72, 28, 20, 20, "Two contactors", "one behind the other\nin the mains of\nthe drives", RED)
    box(105, 41, 24, 13, "Spindle drive", "keeps its control supply")
    a.text(82, 24.6, "The computer reads both back\nand needs a new start", fontsize=9.5, color=BAR, ha="center", va="center")
    box(105, 23, 24, 13, "X and Z drives", "X motor with brake")
    way([(26, 46.5), (32.5, 46.5), (32.5, 41), (39, 41)], RED, True)
    way([(26, 26.5), (32.5, 26.5), (32.5, 34), (39, 34)], RED, True)
    way([(59, 38), (72, 38)], RED, True)
    way([(92, 42), (98, 42), (98, 47.5), (105, 47.5)]), way([(92, 34), (98, 34), (98, 29.5), (105, 29.5)])
    box(39, 3, 24, 14, "Computer", "spindle encoder stands\nand the operator asks", BAR)
    box(72, 3, 24, 14, "Spindle drive says", "motor below 10 rpm", BAR)
    a.plot([129, 129.8, 129.8, 96], [47.5, 47.5, 10, 10], color=BAR, lw=1.4)
    way([(72, 10), (63, 10)], BAR), way([(39, 10), (13.5, 10), (13.5, 20)], BAR)
    a.text(19, 6.6, "A pulse opens the latch only\nwhen both agree", fontsize=9.5, color=BAR, ha="center", va="center")
    a.text(1, 58.4, "Lid open or stop pressed: the drives have no mains. Red works without any software.", fontsize=13, color=INK, weight="bold")
    b.set_facecolor(BG)
    b.spines[["top", "right", "left"]].set_visible(False)
    s, q = r["stop"], r["reach"]
    rows = [("Hand from the lid to the chuck", 0, q["s"], RED, f"{q['s']} s for {q['way_mm']} mm"), ("Spindle, braked by its drive", 0, s["braked_s"], GREEN, f"{s['braked_s']} s from {s['rpm']} rpm"),
            ("Spindle, if the drive fails", s["coasting_s"][0], s["coasting_s"][1], "#eb6834", f"{s['coasting_s'][0]} to {s['coasting_s'][1]} s, friction assumed")]
    for i, (n, lo, hi, c, t) in enumerate(rows):
        b.barh(2 - i, hi, color=c, alpha=0.35 if lo else 1, height=0.5)
        if lo:
            b.barh(2 - i, lo, color=c, height=0.5)
        b.text(hi + 0.2, 2 - i, t, va="center", fontsize=11, color=INK)
    b.set_yticks([2, 1, 0], [n for n, *_ in rows], fontsize=11, color=INK)
    b.tick_params(length=0, labelcolor=INK), b.set_xlabel("seconds", color=MUTED), b.set_xlim(0, s["coasting_s"][1] * 1.3)
    b.set_title("Why a switch alone is not enough: the lid has to stay locked until the chuck stands", loc="left", fontsize=13, color=INK, weight="bold")
    fig.text(0.01, 0.008, "Design, calculated with assumed friction; not built, not certified.", color=MUTED, fontsize=9)
    fig.tight_layout(rect=(0, 0.02, 1, 1))
    fig.savefig(out, dpi=120, facecolor=BG)


if __name__ == "__main__":
    (ROOT / "design" / "safety.json").write_text(json.dumps(report(), indent=1) + "\n")
    print(json.dumps(report(), indent=1))
    picture()
