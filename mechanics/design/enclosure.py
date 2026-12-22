"""Everything around the working parts of the chosen lathe: side walls, lid, pull-out tub, dry end modules.

python3 -m design.enclosure [--fit]  prints volumes and cost; --fit adds clearances, collision check and renders

The bed is back, floor and front edge of the machine; two side walls are glued to its ends and give the profile that lid
and end modules share. Modules come off without tools or with four screws: tub (chips, coolant, pump, filter), lid,
drive module (spindle motor, belt, bar tube, electronics), end cap (Z motor).
Bench frame: h to the rear, u up from the bench, z along the spindle (ISO 841), all mm.
"""
from __future__ import annotations

import math
import sys

import numpy as np

from intuilathe.cost import Cost
from intuilathe.params import ROOT

from . import concept

M, Q = concept.M, concept.Q
R2 = math.sqrt(2)
T, TW = 1.5, 3.0                              # covers; side walls
Z = M.BED_Z                                   # inside of the side walls
HF, HB = -195.0, 346.8                        # front and back of the profile
TOP, SLOPE = 498.0, 425.0                     # roof; the lid front runs along u = h + SLOPE, parallel to the bed
SILL = 118.0                                  # lower edge of the lid, upper edge of the tub front
CAP_L, CAP_R = 205.0, 112.0                    # depth of the end modules
R, BOT = 30.0, -4.7                          # outer corner radius and lower edge of the profile
TUB = {"h": (HF + 1.0, 38.0), "u": (3.0, 62.0), "z": (Z[0] + 4, Z[1] - 4)}      # settling tank
DRAWER_U, BACK = (66.0, 114.0), 98.0          # chip drawer on the tank, low rear wall under the chute
LEVEL, WEIR, WEIR_Z = 45.0, 47.0, 430.0       # coolant depth in the tank; the weir keeps settled fines out of the clean end
CHUTE = ((42.2, 113.0), (18.0, 101.0))
BELT = {"x": (-45.0, 45.0), "y": (M.Y_FACE, 45.0), "z": (Z[0], -152.0)}         # belt tunnel, open to the drive module only
MOTOR_XY = (0.0, -92.0)                       # spindle motor under the spindle, 80 mm flange (assumed)
CHAIN = {"h": (311.5, 336.5), "u": (416.0, 488.0)}                              # cable chain, 25 wide, bend radius 28
SAND_X, SAND_D, SAND_Z = 285.0, 36.0, (-200.0, -83.0, 40.0, 190.0, 340.0, 480.0)
CONDUIT = (304.0, 322.0, 32.0)                # h, u, diameter: cables from end to end through the sand
# Look: reseda green (RAL 6011, the machine-tool paint of DIN 1844), bright steel, black ball handles; hex values approximate
GREEN, BLACK, INNER, STEEL, GLASS, METAL, DRY = "#68825b", "#23272a", "#dcd9cc", "#d5d9dc", "#8fb9cf", "#a7afb6", "#3b6ea5"
POSES = ("cut", "chuck", "bore", "scan", "master", "tailstock", "swing", "swing_master")


def xy(h, u):
    s = Q.BENCH / R2
    return ((h + u + s) / R2, (-h + u + s) / R2)


def quad(h, u):
    return [(h[0], u[0]), (h[1], u[0]), (h[1], u[1]), (h[0], u[1])]


def poly(P, pts, z, op="join"):
    P.prism([0, 0, z[0]], [1, 0, 0], [0, 1, 0], [xy(*p) for p in pts], z[1] - z[0], op=op)


def body(name, color, quads=(), cuts=(), opacity=1.0, group="enclosure"):
    """quads, cuts: (points in (h, u), (z0, z1))"""
    P = M.Part(name, kind="machined", color=color, opacity=opacity)
    for p, z in quads:
        poly(P, p, z)
    for p, z in cuts:
        poly(P, p, z, "cut")
    return (name, P, None, group)


def rounded(pts, radii, n=6):
    """Polygon with rounded corners."""
    out = []
    for i, (p, r) in enumerate(zip(pts, radii)):
        a, b = np.subtract(pts[i - 1], p), np.subtract(pts[(i + 1) % len(pts)], p)
        a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
        if not r:
            out.append(tuple(p))
            continue
        half = math.acos(np.clip(a @ b, -1, 1)) / 2
        c = np.add(p, (a + b) / np.linalg.norm(a + b) * r / math.sin(half))
        s, e = np.add(p, a * r / math.tan(half)) - c, np.add(p, b * r / math.tan(half)) - c
        a0 = math.atan2(s[1], s[0])
        d = (math.atan2(e[1], e[0]) - a0 + math.pi) % (2 * math.pi) - math.pi
        out += [(c[0] + r * math.cos(a0 + d * k / n), c[1] + r * math.sin(a0 + d * k / n)) for k in range(n + 1)]
    return out


def profile(inset=0.0):
    """Side view that walls, lid and end modules share."""
    i = inset
    s = SLOPE - i * R2
    pts = [(HF + i, BOT + i), (HB - i, BOT + i), (HB - i, TOP - i), (TOP - i - s, TOP - i), (HF + i, HF + i + s)]
    return rounded(pts, [8 - min(i, 6), 8 - min(i, 6), R - i, 2 * R - i, 2 * R - i])


def lid_line(inset=0.0):
    """Front, slope and roof of the lid from the sill to the hinge."""
    p = profile(inset)
    i = next(k for k, q in enumerate(p) if q[1] > TOP - inset - 1e-6 and q[0] < HB - R - 1)
    return [(HB - R - 14, TOP - inset), *p[i:], (HF + inset, SILL)]


def turned(pts, deg):
    a, ho, uo = math.radians(deg), HB - R - 14, TOP
    return [(ho + (h - ho) * math.cos(a) + (u - uo) * math.sin(a), uo - (h - ho) * math.sin(a) + (u - uo) * math.cos(a)) for h, u in pts]


def handle(name, u, length, deg=0.0):
    """Bright bar with black balls at both ends on two posts, on the front."""
    zm, h = (Z[0] + Z[1]) / 2, HF - 30.0
    ax = lambda p: xy(*turned([p], deg)[0])
    bar, balls = M.Part(f"{name}_bar", kind="bought", color=STEEL), M.Part(f"{name}_balls", kind="bought", color=BLACK)
    bar.cyl([*ax((h, u)), zm - length / 2], [0, 0, 1], 14, length)
    a, b = ax((h, u)), ax((HF - T - 0.05, u))
    d = [(b[0] - a[0]) / math.dist(a, b), (b[1] - a[1]) / math.dist(a, b), 0]
    for q in (-1, 1):
        bar.cyl([*a, zm + q * (length / 2 - 28)], d, 12, math.dist(a, b))
        balls.sphere([*a, zm + q * (length / 2 + 9)], 14) if q < 0 else balls.sphere([*a, zm + q * (length / 2 + 9)], 14)
    balls.cyl([*a, zm - length / 2 - 9], [0, 0, 1], 7, length + 18)
    return [(bar.name, bar, None, "enclosure"), (balls.name, balls, None, "enclosure")]


def front_controls():
    """On the slope of the end cap, square to it: hand wheel, load dial, emergency stop. On the drive module: name plate."""
    y, z = (SLOPE + Q.BENCH / R2) / R2, Z[1] + TW + CAP_R / 2
    disc = lambda P, x, d, a, b, op="join": P.cyl([x, y + a, z], [0, 1, 0], d, b - a, op=op)
    W, K, D, F, N = (M.Part(n, kind="bought", color=c) for n, c in (("hand_wheel", STEEL), ("wheel_knob", BLACK), ("dial_ring", STEEL), ("dial_face", "#f4f1e6"), ("stop_button", "#c8202a")))
    x = -60.0
    disc(W, x, 40, 0.01, 12), disc(W, x, 80, 11, 21), disc(W, x, 66, 16, 22, "cut"), disc(W, x, 24, 11, 24)
    K.cyl([x + 27, y + 16.01, z], [0, 1, 0], 9, 12)
    K.sphere([x + 27, y + 33, z], 9)
    x = 48.0
    disc(D, x, 72, 0.01, 9), disc(D, x, 62, 4, 10, "cut"), disc(F, x, 61.8, 4, 5)
    disc(N, 130.0, 38, 9, 20), disc(N, 130.0, 24, 0.01, 10)
    P = M.Part("name_plate", kind="bought", color=STEEL)
    zc = Z[0] - TW - CAP_L / 2
    P.box([106, y + 0.01, zc - 62], [152, y + 1.6, zc + 62])
    return [(q.name, q, None, "enclosure") for q in (W, K, D, F, N, P)]


def lid(deg=0.0):
    z = (Z[0] - TW, Z[1] + TW)
    ring = lid_line() + lid_line(T)[::-1]
    a, b = (HF + 34.0, HF + 34.0 + SLOPE), (TOP - 26 - SLOPE, TOP - 26)       # window ends along the slope
    n = (-1 / R2, 1 / R2)
    band = lambda p, q, t0, t1: [(p[0] + n[0] * t0, p[1] + n[1] * t0), (q[0] + n[0] * t0, q[1] + n[1] * t0),
                                 (q[0] + n[0] * t1, q[1] + n[1] * t1), (p[0] + n[0] * t1, p[1] + n[1] * t1)]
    w = (Z[0] + 60, Z[1] - 60)
    k = 14 / R2
    L = body("lid", GREEN, [(turned(ring, deg), z)], [(turned(band((a[0] + k, a[1] + k), (b[0] - k, b[1] - k), -4, 4), deg), (w[0] + 14, w[1] - 14))])
    G = body("window", GLASS, [(turned(band(a, b, -T - 6, -T), deg), w)], opacity=0.35)
    F = body("window_frame", BLACK, [(turned(band((a[0] - 8 / R2, a[1] - 8 / R2), (b[0] + 8 / R2, b[1] + 8 / R2), 0, 3), deg), (w[0] - 8, w[1] + 8))],
             [(turned(band((a[0] + k, a[1] + k), (b[0] - k, b[1] - k), -4, 9), deg), (w[0] + 14, w[1] - 14))])
    return [L, G, F, *handle("lid", SILL + 38, 300.0, deg)]


def tub():
    h, u, z = TUB["h"], TUB["u"], TUB["z"]
    f = (HF - T, HF)
    wide = (Z[0] - TW, Z[1] + TW)
    tank = body("tank", METAL, [(quad(h, (u[0], u[0] + T)), z), *[(quad(q, u), z) for q in ((h[0], h[0] + T), (h[1] - T, h[1]))],
                                *[(quad(h, u), (a, a + T)) for a in (z[0], z[1] - T)], (quad(h, (u[0], u[0] + WEIR)), (WEIR_Z, WEIR_Z + T))])
    a, b = DRAWER_U
    slots = [(quad((x, x + 60), (a - 1, a + T + 1)), (q, q + 3)) for q in np.arange(z[0] + 20, WEIR_Z - 20, 24.0) for x in (-180.0, -105.0, -30.0)]
    dr = body("chip_drawer", METAL, [(quad(h, (a, a + T)), z), (quad((h[1] - T, h[1]), (a, BACK)), z), (quad((h[0], h[0] + T), (a, b)), z),
                                     *[(quad(h, (a, BACK)), (q, q + T)) for q in (z[0], z[1] - T)]], slots)
    front = body("tub_front", GREEN, [(quad(f, (30.0, SILL - 6)), wide)])
    plinth = body("tub_plinth", BLACK, [(quad(f, (u[0] - 4, 29.0)), wide)])
    pump = body("pump", DRY, [(quad((-150, -100), (u[0] + T + 1, u[0] + 50)), (450, 500))])
    filt = body("filter", "#d9d2b0", [(quad((-60, 10), (u[0] + T + 1, u[0] + 50)), (445, 520))])
    return [tank, dr, front, plinth, *handle("tub", 72.0, 180.0), pump, filt]


HS = M.HS_X + M.HS_TS / 2                    # half width of the headstock


def drive(open_cover=False):
    """Dry module on the left wall: spindle motor and belt, bar tube, electronics."""
    z0 = Z[0] - TW
    out = []
    P = M.Part("belt_tunnel", kind="machined", color=INNER)
    (xa, xb), (ya, yb), (za, zb) = BELT["x"], BELT["y"], BELT["z"]
    P.box([xa, ya, za], [xb, yb, zb])
    # as wide as the headstock on the uphill side, or water ponds behind the headstock; the top sheds away from the tunnel
    P.prism([0, 0, za], [1, 0, 0], [0, 1, 0], [(xb - 1, ya), (HS, ya), (HS, -32), (xb - 1, -1)], M.HS_Z[0] - M.HS_T / 2 - za)
    P.cyl([0, 0, zb], [0, 0, 1], 111, 20, op="cut")
    P.box([xa + T, ya + T, za - 1], [xb - T, yb - T, zb - T], op="cut")
    P.cyl([0, 0, zb - 14], [0, 0, 1], 84, 20, op="cut")
    out.append(("belt_tunnel", P, None, "enclosure"))
    P = M.Part("tunnel_seal", kind="bought", color=BLACK)            # foam ring between tunnel and spindle housing
    P.cyl([0, 0, zb], [0, 0, 1], 110, 2)
    P.cyl([0, 0, zb - 1], [0, 0, 1], 96, 4, op="cut")
    out.append(("tunnel_seal", P, None, "enclosure"))
    for name, d, a, b, color, at in (("spindle_tail", 45, -250, -183, "#b8bec5", (0, 0)), ("pulley_spindle", 72, -245, -215, "#444c53", (0, 0)),
                                     ("pulley_motor", 48, -245, -215, "#444c53", MOTOR_XY), ("bar_tube", 34, z0 - CAP_L, -252, "#b8bec5", (0, 0))):
        P = M.Part(name, kind="bought", color=color)
        P.cyl([*at, a], [0, 0, 1], d, b - a)
        if name in ("spindle_tail", "bar_tube", "pulley_spindle"):
            P.cyl([*at, a - 1], [0, 0, 1], {"spindle_tail": 27, "bar_tube": 30, "pulley_spindle": 45.2}[name], b - a + 2, op="cut")
        out.append((name, P, None, "drive"))
    (mx, my) = MOTOR_XY
    P = M.Part("spindle_motor", kind="bought", color="#1f2327")
    P.box([mx - 40, my - 40, z0 - 175], [mx + 40, my + 40, z0])
    P.cyl([mx, my, z0 - 1], [0, 0, 1], 19, 50)
    out.append(("spindle_motor", P, None, "drive"))
    # envelopes assumed, no part chosen yet
    for name, h, u, l in (("spindle_drive", (150, 320), (20, 100), 170), ("axis_drive_x", (150, 300), (115, 165), 150), ("axis_drive_z", (150, 300), (180, 230), 150),
                          ("turret_drive", (150, 300), (245, 285), 120), ("power_supply", (-150, 65), (25, 75), 120), ("controller", (150, 310), (330, 360), 110)):
        out.append(body(name, DRY, [(quad(h, u), (z0 - 15 - l, z0 - 15))], group="drive"))
    return out


def cap(name, z, wall_at_low):
    """End module: folded cover with the shared profile, open towards the side wall."""
    a, b = z
    inner = (a + T, b + 1) if wall_at_low else (a - 1, b - T)
    P = body(name, GREEN, [(profile(), z)], [(profile(T), inner)])
    if wall_at_low:
        P[1].cyl([0, 0, a - 1], [0, 0, 1], 35, 4, op="cut")
        for k in range(7):                                   # air outlet, filtered inlet is in the floor
            poly(P[1], quad((150 + 0 * k, 320), (395 + 11 * k, 399 + 11 * k)), (a - 1, a + 4), "cut")
    return P


def trim():
    """Bright line at the height of the sill around the end modules, plinth below."""
    zl, zr = Z[0] - TW, Z[1] + TW
    ends = ((zl - CAP_L, zl), (zr, zr + CAP_R))
    return [body("steel_line", STEEL, [(quad((HF - 2, HF - 0.01), (SILL - 5, SILL - 1)), z) for z in ends] + [(quad((HF - 2, HF - 0.01), (SILL - 5, SILL - 1)), (zl - 1, zr + 1))]),
            *[body(f"plinth{i}", BLACK, [(quad((HF - T, HF - 0.01), (BOT + 8, 29)), z)]) for i, z in enumerate(ends)]]


def walls():
    out = []
    for name, z in (("wall_left", (Z[0] - TW, Z[0])), ("wall_right", (Z[1], Z[1] + TW))):
        P = body(name, INNER, [(profile(T), z)], [(quad((HF - 1, TUB["h"][1] + 2), (-1, SILL - 1)), (z[0] - 1, z[1] + 1))], group="structure")
        h, u, d = CONDUIT
        P[1].cyl([*xy(h, u), z[0] - 1], [0, 0, 1], d, 6, op="cut")
        if name == "wall_left":
            P[1].box([BELT["x"][0] + T, BELT["y"][0] + 2 * T, z[0] - 1], [BELT["x"][1] - T, BELT["y"][1] - T, z[1] + 1], op="cut")
        else:
            P[1].cyl([M.ZS_X, concept.ZS_Y, z[0] - 1], [0, 0, 1], 40, 6, op="cut")                  # Z screw
        out.append(P)
    return out


def scene(pose, open_deg=0.0, hide=()):
    z0 = {"cut": 124.0, "bore": 124.0, "scan": 114.0 + M.BEAM_D, "master": -8.0 + M.BEAM_D, "tailstock": 230.0, "chuck": 86.0, "swing": 114.0 + M.BEAM_D,
          "swing_master": -8.0 + M.BEAM_D}[pose]
    parts = [p for p in concept.scene(pose) if p[0] not in ("end0", "end1", "spindle_pulley_guard")]
    ho, uo, dc = CONDUIT
    for n, P, *_ in parts:
        if n == "bed_sheet":                                 # sand openings under the cable chain, in the dry strip behind the covers
            for z in SAND_Z:
                P.cyl([SAND_X, M.Y_FACE - 8, z], [0, 1, 0], SAND_D, 10, op="cut")
        if n.startswith("rib"):
            z = float(n.split("_")[1])
            for h, u, d in ((110.0, 90.0, 60), (230.0, 90.0, 60), (230.0, 220.0, 60), CONDUIT):
                P.cyl([*xy(h, u), z - 5], [0, 0, 1], d, 10, op="cut")
    strip = []
    for i, z in enumerate(SAND_Z):
        P = M.Part(f"sand_plug{i}", kind="bought", color=BLACK)
        P.cyl([SAND_X, M.Y_FACE - 5.9, z], [0, 1, 0], SAND_D - 0.2, 6)
        P.cyl([SAND_X, M.Y_FACE + 0.05, z], [0, 1, 0], SAND_D + 10, 3)
        strip.append((P.name, P, None, "enclosure"))
    P = M.Part("conduit", kind="bought", color="#7d868e")
    P.cyl([*xy(ho, uo), Z[0] - TW], [0, 0, 1], dc - 0.2, Z[1] - Z[0] + 2 * TW)
    P.cyl([*xy(ho, uo), Z[0] - TW - 1], [0, 0, 1], dc - 4, Z[1] - Z[0] + 2 * TW + 2, op="cut")
    strip.append(("conduit", P, None, "enclosure"))
    P = M.Part("gutter", kind="machined", color="#d08a3c")        # upstand uphill of the rails, runs 8 mm downhill to the left
    P.prism([0, M.Y_FACE, 0], [0, 0, 1], [1, 0, 0], [(-22, 251), (Z[1], 260), (Z[1], 261.5), (-22, 252.5)], 22)
    strip.append(("gutter", P, None, "cover"))
    P = M.Part("ramp", kind="machined", color=METAL)              # leads water past the headstock to its front end; passes under the apron
    P.prism([250, 0, 0], [0, 0, 1], [0, 1, 0], [(Z[0], M.Y_FACE), (M.HS_Z[1], M.Y_FACE), (M.HS_Z[1], M.Y_FACE + 0.5), (Z[0], M.Y_FACE + 27)], 250 - HS)
    strip.append(("ramp", P, None, "cover"))
    strip.append(body("back_strip", GREEN, [(quad((HB - 1.3, HB), (CONDUIT[1] + 20, TOP - R - 6)), Z)]))
    strip.append(body("hinge_rail", GREEN, [(rounded(quad((HB - R - 13, HB), (TOP - R - 6, TOP)), [0, 0, R, 0]), Z)],
                      [(rounded(quad((HB - R - 14, HB - T), (TOP - R - 7, TOP - T)), [0, 0, R - T, 0]), (Z[0] - 1, Z[1] + 1))]))
    strip.append(body("cable_chain", "#1b1e21", [(quad(CHAIN["h"], CHAIN["u"]), (30.0, Z[1] - 4))], group="motors"))
    P = M.Part("chain_arm", kind="machined", color="#d08a3c")
    P.box([235.0, M.Y_SAD, z0 + 162], [348.0, M.Y_SAD + 3, z0 + 184])
    strip.append(("chain_arm", P, None, "cover"))
    (ha, ua), (hb, ub) = CHUTE
    strip.append(body("chute", METAL, [([(ha, ua), (hb, ub), (hb, ub - T), (ha - T, ua - T - 1), (ha - T, ua - 14), (ha, ua - 14)], (Z[0] + 4, Z[1] - 4))]))
    feet = []
    for i, (h, z) in enumerate((h, z) for h in (-160.0, 70.0, 315.0) for z in (Z[0] + 25, Z[1] - 25)):
        P = M.Part(f"foot{i}", kind="bought", color="#16181a")
        x, y = xy(h, -18)
        P.cyl([x, y, z], [1 / R2, 1 / R2, 0], 36, 14.8)
        feet.append((P.name, P, None, "enclosure"))
    t = tub()
    zl, zr = Z[0] - TW, Z[1] + TW
    parts += [*walls(), *strip, *lid(open_deg), *t, *drive(), cap("drive_cover", (zl - CAP_L, zl), True), cap("end_cover", (zr, zr + CAP_R), False), *front_controls(), *trim(), *feet]
    return [p for p in parts if p[0] not in hide]


def volumes():
    h, z = TUB["h"], TUB["z"]
    w = (h[1] - h[0] - 2 * T) * 1e-6
    return {"settling tank": w * (WEIR_Z - z[0]) * LEVEL, "clean tank": w * (z[1] - WEIR_Z) * LEVEL, "chip drawer": w * (z[1] - z[0]) * (BACK - DRAWER_U[0])}


def settles_from(flow_l_min, rho=2700.0, rho_f=1000.0, mu=1.0e-3):
    """Smallest round particle (um) that reaches the tank floor: Hazen's overflow rate against Stokes' settling speed.
    Even flow, water-like coolant; eddies under the drawer make it worse."""
    h, z = TUB["h"], TUB["z"]
    v = flow_l_min / 6e4 / ((h[1] - h[0]) * (WEIR_Z - z[0]) * 1e-6)
    return 1e6 * math.sqrt(18 * mu * v / (9.81 * (rho - rho_f)))


def ring(d1, d0, length):
    return math.pi / 4 * (d1**2 - d0**2) * length * 1e-6


# litres of solid metal removed per piece, from the shapes in params/jobs.yaml where given; the rest assumed
REMOVED = {"J1": ("aluminium bush", ring(40, 30, 30) + ring(16, 0, 45) + ring(40, 0, 3)), "J2": ("steel shaft", ring(40, 25, 100)),
           "J4": ("cast-iron disc", ring(100, 95, 25) + ring(100, 0, 2) + ring(30, 0, 30))}
BULK = (5.0, 10.0, 40.0)                      # loose over solid volume: short, mixed, stringy chips (assumed)


def cost():
    """Lid, tub, end modules, covers of the electronics. Motors, drives and pump are in components.yaml."""
    c = Cost()
    L = (Z[1] - Z[0]) * 1e-3
    run = sum(math.dist(a, b) for a, b in zip(lid_line(), lid_line()[1:])) * 1e-3
    c.laser("lid", "S235_sheet", 2, L * run, 2 * (L + run) + 2.2, 16)
    c.bends("lid", 6)
    c.laser("tank", "S235_sheet", 2, (L + .12) * 0.36, 3.0, 10)
    c.bends("tank", 5)
    c.laser("chip drawer", "S235_sheet", 2, (L + .1) * 0.33, 12.0, 90)
    c.bends("chip drawer", 6)
    c.laser("end covers", "S235_sheet", 2, 2 * 0.25 + (CAP_L + CAP_R) * 1.65e-3, 9.0, 40, parts=2)
    c.bends("end covers", 12)
    c.laser("belt tunnel, ramp, gutter, chute, hinge rail", "S235_sheet", 2, 0.30, 9.0, 40, parts=5)
    c.bends("belt tunnel, ramp, gutter, chute, hinge rail", 10)
    c.op("modules", "rivet and seal, fit window, hinges, seals", "assembly", 10, 45)
    c.bought += [("6 mm polycarbonate 690 x 220", 16.0, "assumed"), ("hinge, 2 gas springs, handle", 18.0, "assumed"), ("lid switch with guard locking", 35.0, "assumed"),
                 ("seals, rivets, feet, plugs", 20.0, "assumed"), ("filter basket 100 um, hose coupling", 12.0, "assumed"), ("fan with filter mat", 10.0, "assumed"), ("hand wheel with encoder, dial, stop button, name plate, bright handles, LED strip", 48.0, "assumed"),
                 ("cable chain, conduit", 16.0, "assumed")]
    c.coat_m2 = 2 * (L * run + (L + .1) * 0.7 + 1.0)
    c.one_time += [("programs, fixtures", 250.0)]
    return c


def sand():
    """Litres inside, litres that stay empty under each filling cone, and kg at 1.5 kg per litre loose."""
    from shapely.geometry import Polygon
    area = Polygon([Q.A, Q.B, Q.C, Q.D]).buffer(-S_T).area
    lost, edges = 0.0, sorted(SAND_Z)
    for a, b in zip([Z[0], *edges], [*edges, Z[1]]):         # ridge of 35 deg between openings, wall to opening at the ends
        s = (b - a) / (1 if a == Z[0] or b == Z[1] else 2)
        lost += (1 if a == Z[0] or b == Z[1] else 2) * s**2 / 2 * math.tan(math.radians(35)) * 250 / 3
    v = area * (Z[1] - Z[0]) * 1e-6
    return v, lost * 1e-6, 1.5 * (v - lost * 1e-6)


S_T = 4.0


def bounds(pose):
    """Bounding box of the moving machine in (h, u, z), and its least distance from the lid slope."""
    from intuilathe import drain
    from intuilathe.scene import OUT, rot_to_world, scene_cmds
    from intuilathe.sclib import run_script
    OUT.mkdir(exist_ok=True)
    o = str(OUT / f"ext_{pose}.obj")
    keep = [p for p in concept.scene(pose) if p[3] not in ("structure", "headstock") and p[0] not in ("fence", "bellows", "z_motor", "spindle_pulley_guard")]
    run_script(scene_cmds(keep, concept.SLANT_DEG), str(OUT / f"ext_{pose}.json"), outs=[o], extra=("--chord", "0.1", "--flat-faces", "compact"))
    m = drain.read_obj(o)[0] @ rot_to_world(concept.SLANT_DEG)
    h, u = (m[:, 0] - m[:, 1]) / R2, (m[:, 0] + m[:, 1] - Q.BENCH) / R2
    return pose, h.min() - HF, CHAIN["h"][0] - h.max(), TOP - u.max(), m[:, 2].min() - Z[0], ((SLOPE - (u - h)) / R2).min()


FIT_IGNORE = concept.FIT_IGNORE + [("spindle_shaft", "spindle_tail"), ("z_screw", "wall_right"), ("spindle_motor", "pulley_motor"), ("pulley_spindle", "spindle_tail"),
                                   ("chain_arm", "cable_chain"), ("lid_bar", "lid_balls"), ("tub_bar", "tub_balls")]


OUTSIDE = ("lid_bar", "lid_balls", "window_frame", "tub_", "tank", "pump", "filter", "drive_cover", "end_cover", "hand_wheel", "wheel_knob", "dial_", "stop_button", "name_plate",
           "steel_line", "plinth", "foot", "back_strip", "sand_plug", "conduit", "rib", "base")


def check(pose):
    """Overlaps in one position. Parts outside the machine room can not meet a moving part, so only "cut" looks at them."""
    from intuilathe.scene import interference
    parts = scene(pose)
    if pose != "cut":
        parts = [p for p in parts if not p[0].startswith(OUTSIDE) and p[3] != "drive"]
    return pose, interference(parts, concept.SLANT_DEG, f"enc_{pose}", FIT_IGNORE)


def main(argv):
    from concurrent.futures import ProcessPoolExecutor
    v, c = volumes(), cost()
    print({k: round(x, 1) for k, x in v.items()}, "litres")
    print("settles out down to", {n: round(settles_from(5.0, r)) for n, r in (("aluminium", 2700.0), ("steel", 7850.0))}, "um at 5 l/min")
    for j, (name, solid) in REMOVED.items():
        print(j, name, "drawer full after", " / ".join(f"{v['chip drawer'] / (solid * b):.0f}" for b in BULK), "pieces (short / mixed / stringy)")
    print("sand: %.0f l, %.1f l stay empty, %.0f kg" % sand())
    print("cost", {n: round(c.total(n)) for n in (1, 10, 100, 1000)}, {k: round(x) for k, x in c.breakdown(100).items()})
    if "--fit" in argv:
        from intuilathe.scene import render
        with ProcessPoolExecutor(3) as ex:
            print("room to front, cable chain, roof, left wall, lid slope")
            for p, *room in ex.map(bounds, POSES):
                print("  ", p, *(round(float(x), 1) for x in room))
            for p, bad in ex.map(check, POSES):
                print(p, "overlaps:", bad or "none", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
