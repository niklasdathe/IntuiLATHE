"""How every sheet around the working parts is held: one list for solids, cutting files, screw heads, tests and the table in design/README.md.

Screws of the axis parts themselves stand in design/holes.py. A sheet that comes off for service gets screws; a sheet that stays is glued or gets a
bead of elastic sealant and needs no hole. Sizes unverified: heads M4 ISO 7380-1, M5 ISO 4762, countersunk ISO 7046, nuts ISO 4032; holes for blind rivet nuts from makers' tables."""
from __future__ import annotations

from collections import namedtuple

import numpy as np

from . import concept as C
from . import enclosure as E
from .holes import CORE, PASS
from .scan_head import ARM

M = C.M
CORE, PASS = {**CORE, "M3": 2.5, "M4 sunk": CORE["M4"]}, {**PASS, "M3": 3.4, "M4 sunk": PASS["M4"], "3.2": 3.3}
D = {"M3": 3.0, "M4": 4.0, "M4 sunk": 4.0, "M5": 5.0, "M6": 6.0, "3.2": 3.2}      # 3.2: blind rivet ISO 15977, unverified
HEAD = {"M3": (6.0, 0.0), "M4": (7.6, 2.2), "M4 sunk": (8.0, 0.0), "M5": (8.5, 5.0), "M6": (10.5, 3.3), "3.2": (6.5, 1.1)}      # diameter and height; M3 is countersunk, M6 a flat round head (ISO 7380); M4 are low button heads. Both end covers have M3: sunk into the sheet they add nothing to the length on the pallet (issue 176)
RIVET_NUT = {"M3": (5.0, 7.0, 9.0), "M4": (6.0, 9.0, 11.0)}                               # hole, width of the flange, depth behind the sheet; closed type, grips 0.5 to 3 mm (assumed)
SPACER = 8.0                                                       # width of the round spacers
PASS_SPACER = 9.0                                                  # holes of the back sheet for the upper spacers of the rear cover, which stand on the bed like the lower ones: one length for all eight

# at: point on the outside of the uppermost sheet; axis: into the material; clamp: from there to the thread, spacer included; through: parts with a pass hole;
# into: part with the thread; how: "tap", "rivet nut", "clinch nut", "nut" or "rivet"; bite: depth of the thread or thickness of the last sheet; moves: "still", "z" (with the slide), "x" (with the turret) or "lid"
Screw = namedtuple("Screw", "holds at axis thread clamp through into how bite moves")
SIDE_R = ((82.0, 46.0), (290.0, 46.0), (290.0, 250.0), (262.0, 476.0), (40.0, 450.0), (-130.0, 270.0))        # (h, u) of the screws in the right plate
SIDE_L = ((62.0, 90.0), (296.0, 46.0), (290.0, 250.0), (140.0, 472.0), (45.0, 446.0), (-155.0, 150.0))
BACK_Z, BACK_U = (-165.0, 45.0, 155.0, 430.0), 358.0      # back sheet on the back wall of the bed, between the cross plates and below its fold
GUARD_Z, GUARD_X = (-48.0, 6.0), 103.0
COVER = [(12.0, z) for z in (-9.0, 99.0, 283.0, 523.0)] + [(356.0, 180.0), *((372.0, z) for z in (-9.0, 365.0, 445.0))]       # (u, z) of the screws of the rear cover: beside the bays, and below the fold of the bed, 10 mm clear of the bend itself (it starts 18 mm below the corner at u 403)


def screws(z0=0.0, xa=0.0, deg=0.0):
    """All screws and rivets, for the slide at z0, the turret axis at xa and the lid open by deg."""
    from . import coolant as K
    from . import display as V
    out, dn = [], (0.0, -1.0, 0.0)
    y, t = M.Y_SAD, C.ARM_T

    def add(*a):
        out.append(Screw(*a))
    t5 = ARM["t"]                                    # the foot of the scanner itself slides: scan_head.GUIDES
    for z in (-49.0, -20.0):
        add("sheet for the scanner cables", (239.5, y + t5, z0 + z), dn, "M5", t5, ("scan_cable_arm",), "saddle", "tap", 12.0, "z")
    for x in (243.0, 274.0):
        for z in (-200.0, -70.0):
            add("sliding cover", (x, y + t5, z0 + z), dn, "M4", t5, ("scan_cable_arm",), "apron", "rivet nut", 2.0, "z")
    for x in (190.0, 226.0):
        add("sheet for the cable chain", (x, y + t, z0 + 176.0), dn, "M4", t, ("chain_arm",), "saddle", "tap", 10.0, "z")
    for z in (140.5, 154.5):
        add("plate behind the X rails", (C.MOTOR_X + 8.5, y + 2, z0 + z), dn, "M4", 2.0, ("x_motor_plate",), "saddle", "tap", 10.0, "z")
    for a, b in E.X_FRAME["feet"]:
        add("frame of the lower X bellows", (E.X_FRAME["screw_x"], y + E.T, z0 + (a + b) / 2), dn, "M4", E.T, ("x_frame",), "saddle", "tap", 10.0, "z")
    for q in E.belt_cover_screws(z0):
        add("cover of the X belt", q, (-1.0, 0, 0), "M5", E.BELT_COVER["x"][1] - E.BELT_COVER["x"][0], ("x_belt_cover",), None, "nut", 0.0, "z")
    for a in (xa + M.FT_X[0] - 10.0, xa + M.FT_X[1] + 10.0):
        for z in M.XB_Z:
            add("strips over the X blocks", (a, C.ROOF_Y + C.ROOF_T, z0 + z), dn, "M3", C.ROOF_T, ("x_lip", "x_lip_up"), "turret_foot", "tap", 10.0, "x")
    for z in GUARD_Z:
        add("cover of the Z drive", (GUARD_X, M.Y_FACE + 1.5, z), dn, "M4", 1.5, ("z_guard",), "bed_sheet", "tap", C.S.t, "still")
    zr, zl = E.Z[1] + E.TW, E.Z[0] - E.TW
    for q in SIDE_R:
        add("right plate", (*E.xy(*q), zr + E.GAP_R + E.CAP_R), (0, 0, -1.0), "M3", E.GAP_R + E.CAP_R, ("end_cover",), "wall_right", "rivet nut", E.TW, "still")
    for q in SIDE_L:
        add("left cover", (*E.xy(*q), zl - E.GAP - E.CAP_L), (0, 0, 1.0), "M3", E.GAP + E.CAP_L, ("drive_cover",), "wall_left", "rivet nut", E.TW, "still")
    for q in E.bar_screws():
        add("shutter of the bar opening", (*q, zl - E.GAP - E.CAP_L), (0, 0, 1.0), "M3", E.T + E.BAR_SHUT["gap"], ("drive_cover",), "bar_shutter", "tap", E.BAR_SHUT["t"], "still")
    from .handling import P as SAFE
    a = SAFE["front_foot"]
    for z, d, wall, n in ((zl, 1.0, "wall_left", "front_foot0"), (zr, -1.0, "wall_right", "front_foot1")):
        for h in a["screws_h"]:
            add("angles of the front feet", (*E.xy(h, a["screws_u"]), z), (0, 0, d), "M3", E.TW + 0.03, (wall,), n, "tap", a["t"], "still")
    from .safety import plate_screws
    for n, what in (("lid_lock_plate", "latch of the lid"), ("lid_sensor_foot", "magnet sensor of the lid")):
        for q in plate_screws(n):
            add(what, (*E.xy(*q), zr), (0, 0, -1.0), "M3", E.TW + 0.03, ("wall_right",), n, "tap", 3.5, "still")
    s = 2 ** -0.5
    for u, z in COVER:
        add("rear cover", (*E.xy(E.HB - 1.2 + E.DOOR_H, u), z), (-s, s, 0), "M4", E.DOOR_H + 0.1, ("back_cover",), "bed_sheet", "tap", C.S.t, "still")
    ch = E.CARRIER["h"][1]
    for u, z in ((13.0, 10.0), (13.0, 75.0), (322.0, -4.0), (322.0, 104.0)):
        add("carrier of the electronics", (*E.xy(ch, u), z), (-s, s, 0), "M4", ch - E.HB + 1.3, ("carrier",), "bed_sheet", "tap", C.S.t, "still")
    for n in ("axes", "power"):
        for dz in (-26.0, 26.0):
            add("holders of the fans", (*E.xy(ch, E.FAN_SCREW), E.FAN["at"][n][1] + dz), (-s, s, 0), "M4", ch - E.HB + 1.3, (f"fan_strap_{n}",), "bed_sheet", "tap", C.S.t, "still")
    back = (-s, s, 0)
    for z in BACK_Z:
        add("back sheet", (*E.xy(E.BACK_H, BACK_U), z), back, "M4", E.T, ("back_sheet",), "bed_sheet", "tap", C.S.t, "still")
    t = V.BRACKET["t"] + 0.05
    for i, q in enumerate(V.wall_screws()):
        p, k = tuple(V.at(V.SIDE + t, *q)), t + E.CAP_R + E.GAP_R
        if i < 4:
            add("bracket of the screen on the right wall", p, (0, 0, -1.0), "M6", k, ("post_bracket", "end_cover"), "wall_right", "clinch nut", E.TW, "still")
        else:                                                            # into the angle that is glued into the bed, not drawn as a body
            add("bracket of the screen on the bed", p, (0, 0, -1.0), "M6", k + E.TW, ("post_bracket", "end_cover", "wall_right"), None, "clinch nut", C.S.te, "still")
    for x, u in V.case_screws():
        k = 2 * t if x < V.BRACKET["tab"][1] else t                      # the tab of the wall leg lies behind the case leg
        add("screen on its bracket", tuple(V.on_case(x, k, u)), tuple(-V.axes()[1]), "M4", k, ("post_bracket",), "display_case", "rivet nut", 2.0, "still")
    down, H = (-s, -s, 0), E.HINGE
    for z in (E.Z[0] + E.TAB["screw"], E.Z[1] - E.TAB["screw"]):
        add("corners of the back sheet", (*E.xy(sum(E.TAB["h"]) / 2, E.TOP), z), down, "M4", E.T + 0.03, ("back_sheet",), "wall_left" if z < 0 else "wall_right", "rivet nut", E.TW, "still")

    def on_lid(h, u, z, *a):
        p, q = (np.array(E.xy(*v)) for v in E.turned([(h, u), (h, u - 1.0)], deg))
        add(a[0], (*p, z), (*(q - p), 0.0), *a[1:], "lid")
    top = E.TOP + 0.02 + H["leaf"][1]
    for a, _ in H["pieces"]:
        for z in H["rivets"]:
            add("hinge", (*E.xy(H["h"] + H["row"], top), a + z), down, "3.2", top - E.TOP + E.T, ("hinge_fixed", "back_sheet"), None, "rivet", 0.0, "still")
            on_lid(H["h"] - H["row"], top, a + z, "hinge", "3.2", top - E.TOP + E.T, ("hinge_lid", "lid"), None, "rivet", 0.0)
    for (a, _, z, d), (hb, _) in zip(E.spring_ends(), E.SPRING["on_lid"]):
        wall, side = ("wall_left", E.Z[0] - E.TW) if d > 0 else ("wall_right", E.Z[1] + E.TW)
        px, py = E.xy(*a)
        add("feet of the gas springs", (px, py, side), (0, 0, float(d)), "M4 sunk", E.TW + 0.05 + E.SPRING["plate"], (wall, "gas_feet"), "gas_foot_pins", "tap", E.PIN["deep"], "still")
        on_lid(hb, E.TOP, z + d, "ears of the gas springs", "M4", E.T + 0.03, ("lid",), "gas_ears", "tap", E.SPRING["plate"])
        h, web = E.SPRING["ear_web"]
        p = E.xy(*E.turned([E.SPRING["on_lid"][0 if d > 0 else 1]], deg)[0])
        add("pins in the ears of the gas springs", (*p, z + d * (h + web)), (0, 0, -float(d)), "M4", web + 0.02, ("gas_ears",), "gas_ear_pins", "tap", E.PIN["deep"], "lid")
    H = E.HANDLE
    for n, sheet in (("lid", "lid"), ("tub", "tub_front")):                  # from inside through sheet and post into the bar
        face, u = H["on"][n]
        for q in (-1, 1):
            p, k = (np.array(E.xy(*v)) for v in E.turned([(face + E.T, u), (face, u)], deg if n == "lid" else 0.0))
            add("handles", (*p, (E.Z[0] + E.Z[1]) / 2 + q * (H["length"] / 2 - H["in"])), (*((k - p) / E.T), 0.0), "M5", E.T + H["reach"] - H["seat"], (sheet,), f"{n}_bar", "tap", 8.0, "lid" if n == "lid" else "still")
    for n, feet in K.TRAY_FEET.items():
        for q in feet:
            add("trays of the cable chains", (K.TRAY_X[1], M.Y_FACE + 0.05 + E.T, sum(q) / 2), dn, "M4", E.T + 0.05, (f"chain_tray_{n}",), "bed_sheet", "tap", C.S.t, "still")
    for n, (za, zb) in K.END_FEET.items():
        for z in (za + 4.0, zb - 4.0):
            add("ends of the cable chains", (K.END_X, y + t5 + 0.05 + 2.0, z0 + z), dn, "M4", 2.05, (f"chain_end_{n}",), "scan_cable_arm", "tap", t5, "z")
    return out


# Everything else: (sheets, how, why). No holes.
GLUED = [
    (("fence", "gutter", "chute", "drip_edge"), "glue under foot or leg", "structural epoxy as on the bed; never come off"),
    (("ramp", "ramp_lip0", "ramp_lip1", "motor_chute", "collar_roof", "spindle_collar", "scan_pocket", "head_lid"), "bead of elastic sealant along the edges", "can be cut open for service; bearings, encoder and belts are reached through the left wall"),
    (("motor_box_lower", "motor_box_upper", "motor_box_end", "air_duct", "bay_control", "bay_axes_around", "bay_axes_left", "bay_axes_right", "bay_power"), "glued into the bed", "part of the structure"),
    (("apron_rim", "apron_end", "tank_weir", "left_cover_rim", "tub_plinth"), "welded or glued to its neighbour", "one part with the apron, the tank, the left cover, the front of the tub"),
    (("tank", "chip_drawer", "tub_front"), "pulls out", "no tool needed"),
]


OPEN = ()                                                           # sheets without a fixing yet: their holes are missing in the cutting files
BODY = ("bed", "saddle", "x_motor_bracket", "z_motor_plate", "headstock", "cross_plate", "tailstock_plate", "floor", "wall", "glue_angle")       # frame and mounts: design/holes.py, glue lines of the bed


def held(sheet):
    """How the sheet of a cutting file is held, in a few words."""
    name = {"left_cover_face": "drive_cover"}.get(sheet, sheet)
    n = [s for s in screws() if name in s.through and s.holds not in ("handles", "shutter of the bar opening", "angles of the front feet")]          # those hold the bar on the sheet
    if name == "scan_foot":
        return "slides to two stops: shoulder screw and hand lever M6 in slots"
    if name == "scan_cable_arm":
        return "2 screws M5; 4 screws M4 hold the sliding cover under it"
    if name == "back_sheet":
        return f"{len(BACK_Z)} screws M4 into the bed, 2 screws M4 into tabs of the side walls"
    if name == "lid":
        return "3 hinges with 4 blind rivets 3.2 on each side, 2 gas springs with a screw M4 each"
    if name == "post_bracket":
        return "4 screws M6 into nuts in the right wall, 2 into nuts in the angle that joins wall and bed"
    if n and not name.startswith("wall"):
        more = "".join(f", {sum(s.thread == t for s in n)} screws {t} of the parts that stand on it" for t in sorted({s.thread for s in n} - {n[0].thread}))
        n = [s for s in n if s.thread == n[0].thread]
        k = len(n) // (2 if name in ("x_lip", "x_lip_up") else 1)
        return f"{k} screws {n[0].thread}" + (", countersunk" if n[0].thread == "M3" else "") + (", on spacers" if spaced(n[0]) else "") + (", rivet nuts behind" if n[0].how == "rivet nut" else "") + more
    if name == "front_foot":
        return "glue and 2 screws M3, countersunk, from outside through the side wall into its threads"
    if name == "lift_bar":
        return "lies loose under the lathe between the feet; 2 screws M12 or shackles in its holes"
    if name == "bar_shutter":
        return "2 screws M3, countersunk, from outside through the left cover into its threads"
    if name == "apron":
        return "hangs on 4 screws M4 under the sheet for the scanner cables, rivet nuts in it"
    for names, how, _ in GLUED:
        if name in names:
            return how
    if name in OPEN:
        return "open"
    if name.startswith(BODY):
        return "frame"
    raise KeyError(f"{sheet}: say in design/fastening.py how it is held")


def _cyl(P, at, axis, d, length, op="join"):
    P.cyl([float(v) for v in at], [float(v) for v in axis], d, length, op=op)


def drill(parts, z0, xa, deg=0.0):
    """Cuts pass holes, threads and holes for rivet nuts into the bodies of a scene."""
    from . import display as V
    by = {}
    for n, P, *_ in parts:
        by[n] = P
    for s in screws(z0, xa, deg):
        a, at = np.array(s.axis, float), np.array(s.at, float)
        for n in s.through:
            if n in by:                                          # the bracket of the screen is off for shipping
                _cyl(by[n], at - a, a, PASS[s.thread], max(7.0, 1.5 + s.clamp if len(s.through) > 1 else 0.0), "cut")
        if s.holds == "rear cover" and "back_sheet" in by:
            _cyl(by["back_sheet"], at, a, PASS_SPACER, s.clamp, "cut")
    for s in screws(z0, xa, deg):
        if s.into is None:
            continue
        a, at = np.array(s.axis, float), np.array(s.at, float) + np.array(s.axis, float) * s.clamp
        d = {"rivet nut": RIVET_NUT.get(s.thread, (0,))[0], "clinch nut": V.WALL_NUT[0]}.get(s.how, CORE[s.thread])
        _cyl(by[s.into], at - 0.5 * a, a, d, s.bite + (1.0 if s.how.endswith("nut") or s.into in ("bed_sheet", "x_motor_plate", "scan_cable_arm") else 0.5), "cut")


def spaced(s):
    """Length of the spacer between the sheet and the part with the thread, 0 for sheets that lie on it."""
    return {"left cover": E.GAP + E.CAP_L - E.T, "rear cover": E.DOOR_H + 0.1 - E.T, "cover of the X belt": s.clamp - E.T}.get(s.holds, 0.0)


def bodies(z0, xa, deg=0.0, packed=False):
    """Heads, spacers and rivet nuts, one body for what stands still and one for each slide."""
    from . import display as V
    out = []
    for moves in ("still", "z", "x", "lid"):
        P = M.Part(f"cover_screws_{moves}", kind="bought", color="#23272a")
        for s in screws(z0, xa, deg):
            if s.moves != moves or (packed and "post_bracket" in s.through):
                continue
            a, at = np.array(s.axis, float), np.array(s.at, float)
            d, k = HEAD[s.thread]
            if k:
                _cyl(P, at - (k + 0.02) * a, a, d, k)
            else:
                _cyl(P, at + 0.1 * a, a, PASS[s.thread] - 0.1, min(C.ROOF_T, s.clamp) - 0.2)
            if spaced(s):
                _cyl(P, at + (E.T + 0.02) * a, a, SPACER, spaced(s) - 0.04)
            if s.how == "rivet nut":
                _, w, deep = RIVET_NUT[s.thread]
                _cyl(P, at + (s.clamp + s.bite + 0.02) * a, a, RIVET_NUT[s.thread][0] + 1.0, deep)
            elif s.how == "clinch nut":
                _cyl(P, at + (s.clamp + s.bite + 0.02) * a, a, V.WALL_NUT[1], V.WALL_NUT[2])
                _cyl(P, at + (s.clamp - (0.0 if s.into else E.TW) - E.GAP_R + 0.02) * a, a, 14.0, E.GAP_R - 0.04)      # washer between cover and wall
        out.append((P.name, P, None, "enclosure" if moves in ("still", "lid") else "saddle" if moves == "z" else "cross"))
    return out
