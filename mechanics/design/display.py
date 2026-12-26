"""Touch screen on a swivel arm: post on a steel bracket at the back, one link to the right past the open lid, one to the front, screen with hand wheel, its axis switch, load dial and stop button.

python3 -m design.display  prints sag, natural frequency and reach of the arm. All prices and masses assumed unless a source is named.
"""
from __future__ import annotations

import math

import numpy as np

from shapely.geometry import MultiPoint

from . import enclosure as E

M = E.M
EZ, EH, EU = np.array([0, 0, 1.0]), np.array([1, -1, 0]) / E.R2, np.array([1, 1, 0]) / E.R2
SCREEN = (344.0, 194.0)                       # visible area of a 15.6 inch 16:9 panel: 15.6 x 25.4 x 16 / sqrt(337), x 9
CASE = (392.0, 306.0, 34.0)                   # aluminium case: width, height, depth
POST = (520.0, E.HB - 12.0)                   # z, h: on its bracket, behind the open lid
# Steel bracket: up the back wall of the bed, over the back sheet, and forward over the roof. z and lower edge, thickness, front edge, screws into the bed;
# two screws M6 beside the post hold the spacer block or, for shipping, the joint itself
BRACKET = {"z": (440.0, 560.0), "low": 325.0, "t": 8.0, "front": 307.0, "screw_z": (455.0, 545.0), "screw_u": (340.0, 364.0), "post_screws": 26.0, "cable": 16.0}
BLOCK = (66.0, 40.0)                          # spacer block of the post along z and h, aluminium
STEEL_E, STEEL_YIELD = 210e3, 235.0
TUBE, LINK = (40.0, 8.0), (28.0, 3.0)         # post (the round part of its block) and both links, aluminium
MASS = {"screen": 1.3, "case, glass, wheel, stop button": 2.6, "computer": 0.4}
ELBOW, WRIST = (618.0, E.HB - 12.0), (650.0, -60.0)
# Folded for shipping: the same two links, screen face up in the middle of the roof (z, h). It rests on four foam pads and two belts around the machine hold it,
# one on either side of the handle of the lid: (z0, z1), (h0, h1) of the pads, which stand on the flat of the lid and on the fixed back sheet behind it
FOLD_WRIST, FOLD_SCREEN = (140.0, 172.0), ((E.Z[0] + E.Z[1]) / 2, 172.0)
REST = [(z, h) for h in ((100.0, 135.0), (296.0, 324.0)) for z in ((-9.0, 26.0), (346.0, 381.0))]
FOLD_UP = 28.0                                # links over the roof: 9 mm stay free below the joints and 1 mm above them
BELT = {"z": ((-8.0, 12.0), (360.0, 380.0)), "t": 1.0}
# Swivel joint, three alike: a hollow pin in two plastic flange bushes carries the screen, a friction disc under a disc spring only holds the arm where it was put
JOINT = {"pin": (20.0, 16.0), "bush": (23.0, 5.0), "span": 28.0, "play": 0.05, "mu": 0.15, "spring": 900.0, "disc_r": 15.5, "tag": "sizes chosen, friction, play and spring force assumed"}
# Axis switch beside the hand wheel: 22 mm hole, three positions that stay, two closing contacts (none in the middle). A finger's width stays free to the wheel (64 mm)
# and to the stop button (38 mm). Sizes of a usual 22 mm switch, assumed; which one is bought is open.
# With two contact blocks it reaches further back than the case is deep (issue 209)
SWITCH = {"x": 62.0, "bezel": 29.0, "knob": 24.0, "hole": 22.5, "behind": 45.0}
CABLES = {"supply 24 V, 2 x 0.75 mm2": 6.0, "network": 6.0, "stop button, 2 channels": 5.0}     # outside diameters, assumed; pass through the pins and tubes, plugs are fitted afterwards
UP = E.TOP + 62.0                             # height of the links above the bench


def at(z, h, u):
    return np.array([*E.xy(h, u), z])


def link(P, a, b, d):
    v = b - a
    P.cyl(list(a), list(v / np.linalg.norm(v)), d, float(np.linalg.norm(v)))


def screen(centre, turn, lean):
    """Case with its face towards the operator. turn: degrees about the vertical, lean: degrees backwards."""
    t, l = math.radians(turn), math.radians(lean)
    right = EZ * math.cos(t) + EH * math.sin(t)
    back = EH * math.cos(t) - EZ * math.sin(t)
    up = EU * math.cos(l) + back * math.sin(l)
    n = np.cross(right, up)                                      # towards the operator or away from him
    n = n if n @ back < 0 else -n
    w, h, d = CASE
    pos = lambda x, y, z: centre + right * x + up * y + n * z
    flip = np.cross(right, up) @ n > 0

    def plate(P, x, y, z0, z1, r=10.0, op="join"):
        pts = E.rounded([(x[0], y[0]), (x[1], y[0]), (x[1], y[1]), (x[0], y[1])], [r] * 4)
        o = pos(0, 0, z0 if flip else z1)
        P.prism(list(o), list(right), list(up), pts, z1 - z0, op=op)
    parts = []

    def new(name, color):
        P = M.Part(name, kind="bought", color=color)
        parts.append((name, P, None, "enclosure"))
        return P
    y1 = h / 2 - 16.0                                            # upper edge of the glass
    C = new("display_case", E.GREEN)
    plate(C, (-w / 2, w / 2), (-h / 2, h / 2), -d, 0, 22.0)
    G = new("display_bezel", E.BLACK)
    plate(G, (-SCREEN[0] / 2 - 10, SCREEN[0] / 2 + 10), (y1 - SCREEN[1] - 20, y1), 0.02, 2.0, 8.0)
    S = new("display_glass", "#25465a")
    plate(S, (-SCREEN[0] / 2, SCREEN[0] / 2), (y1 - SCREEN[1] - 10, y1 - 10), 2.02, 2.4, 2.0)
    yc = -h / 2 + 38.0                                           # row of controls below the screen
    disc = lambda P, x, D, a, b, op="join": P.cyl(list(pos(x, yc, a)), list(n), D, b - a, op=op)
    W, K, R, F, N = (new(q, c) for q, c in (("hand_wheel", E.STEEL), ("wheel_knob", E.BLACK), ("dial_ring", E.STEEL), ("dial_face", "#f4f1e6"), ("stop_button", "#c8202a")))
    disc(W, 0, 34, 0.02, 10), disc(W, 0, 64, 9, 18), disc(W, 0, 52, 14, 19, "cut"), disc(W, 0, 20, 9, 20)
    K.cyl(list(pos(19, yc, 14.01)), list(n), 8, 12), K.sphere(list(pos(19, yc, 28)), 7)
    disc(R, -110, 60, 0.02, 8), disc(R, -110, 52, 3, 9, "cut"), disc(F, -110, 51.8, 3, 4)
    disc(N, 110, 24, 0.02, 10), disc(N, 110, 38, 9, 20)
    A = new("axis_switch", E.BLACK)                              # which axis the hand wheel moves: X, off, Z from left to right (issue 209)
    disc(A, SWITCH["x"], SWITCH["bezel"], 0.02, 3), disc(A, SWITCH["x"], SWITCH["knob"], 2, 16)
    o = pos(SWITCH["x"], yc, 15.0 if flip else 26.0)
    A.prism(list(o), list(right), list(up), [(-3.5, -11.0), (3.5, -11.0), (3.5, 11.0), (-3.5, 11.0)], 11.0)
    return parts, pos(0, 0, -d), n


def fold_elbow():
    """Where the elbow comes to lie when both links keep their length, (z, h): the solution towards the front."""
    (zp, hp), (zw, hw) = POST, FOLD_WRIST
    a, b, d = math.dist(POST, ELBOW), math.dist(ELBOW, WRIST), math.dist(POST, FOLD_WRIST)
    x = (d * d + a * a - b * b) / (2 * d)
    y = math.sqrt(a * a - x * x)
    ez, eh = (zw - zp) / d, (hw - hp) / d
    return min(((zp + x * ez + s * y * eh, hp + x * eh - s * y * ez) for s in (-1, 1)), key=lambda q: q[1])


def rests():
    """Foam under the folded screen and two belts around the whole machine, only for shipping."""
    foam = [E.body(f"pack_rest{i}", "#e9e6da", [(E.quad(h, (E.TOP + 0.05, E.TOP + 47.95)), z)]) for i, (z, h) in enumerate(REST)]
    h, half = FOLD_SCREEN[1], CASE[1] / 2
    around = MultiPoint([*E.profile(), *E.quad((h - half, h + half), (E.TOP + 48.0, E.TOP + 84.0)),            # over the edge of the bezel, 2 mm proud of the case,
                         *E.quad((E.HF - 2.0, E.HB - 1.2 + E.DOOR_H), (5.0, 309.0))]).convex_hull           # the front of the tub and the doors of the bays
    line = lambda g: list(around.buffer(g, join_style="mitre").exterior.coords)[:-1]
    return foam + [E.body(f"pack_belt{i}", "#3c4650", [(line(0.3 + BELT["t"]), z)], [(line(0.3), (z[0] - 1, z[1] + 1))]) for i, z in enumerate(BELT["z"])]


def bracket():
    """Bent from 8 mm sheet; the cables go down through its middle and the back sheet."""
    B, P = BRACKET, M.Part("post_bracket", kind="machined", color=E.GREEN)
    back, top = E.BACK_H + 0.02, E.TOP + 0.05
    E.poly(P, [(back, B["low"]), (back + B["t"], B["low"]), (back + B["t"], top + B["t"]), (B["front"], top + B["t"]), (B["front"], top), (back, top)], B["z"])
    for z, d in ((POST[0] - B["post_screws"], 5.0), (POST[0], B["cable"]), (POST[0] + B["post_screws"], 5.0)):
        P.cyl(list(at(z, POST[1], top - 1)), list(EU), d, B["t"] + 2, op="cut")
    return ("post_bracket", P, None, "enclosure")


def bracket_turn():
    """rad per Nmm of the bracket under the moment of the arm around z: its upright leg bends between the upper screws and the roof; and the moment in Nm that makes it yield."""
    b, t = BRACKET["z"][1] - BRACKET["z"][0], BRACKET["t"]
    return (E.TOP + t - max(BRACKET["screw_u"])) / (STEEL_E * b * t**3 / 12), STEEL_YIELD * b * t**2 / 6 * 1e-3


def parts(folded=False):
    A = M.Part("display_arm", kind="machined", color=E.STEEL)
    J = M.Part("display_joints", kind="machined", color=E.BLACK)
    foot = E.TOP + 0.1 + BRACKET["t"]
    if folded:                                                   # both links and the screen lie over the roof for shipping
        top = E.TOP + FOLD_UP
        elbow, wrist = at(*fold_elbow(), top), at(*FOLD_WRIST, top)
        body, back, n = screen(at(*FOLD_SCREEN, E.TOP + 82.0), 0.0, 90.0)
    else:
        top = UP
        elbow, wrist = at(*ELBOW, top), at(*WRIST, top)
        body, back, n = screen(at(WRIST[0], WRIST[1] - 62.0, UP + 10.0), 14.0, 12.0)
    head = at(*POST, top)
    r = 22.0                                                     # hubs of 44 mm with friction discs
    for p in (head, elbow, wrist):
        J.cyl(list(p - EU * 19), list(EU), 2 * r, 38)
    if not folded:                                               # for shipping the spacer block comes out and the joint sits on the bracket
        w, d = BLOCK
        A.prism(list(at(POST[0], POST[1], foot)), list(EZ), list(EH), E.rounded([(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], [12.0] * 4), top - 19.05 - foot)
        A.cyl(list(at(*POST, foot - 1)), list(EU), TUBE[0] - 2 * TUBE[1], top - foot, op="cut")
    for p, q in ((head, elbow), (elbow, wrist)):
        v = (q - p) / np.linalg.norm(q - p)
        link(A, p + v * (r + 0.05), q - v * (r + 0.05), LINK[0])
    if not folded:
        J.cyl(list(back - n * 10.02), list(n), 60, 10)
        v = back - n * 10.0 - wrist
        v /= np.linalg.norm(v)
        link(A, wrist + v * (r + 0.05), back - n * 10.0 - v * 9.0, 18)
    return [("display_arm", A, None, "enclosure"), ("display_joints", J, None, "enclosure"), bracket(), *body, *(rests() if folded else [])]


def second_moment(tube):
    d, t = tube
    return math.pi / 64 * (d**4 - (d - 2 * t) ** 4)


def compliance(points, tubes, load, e=70e3, g=26e3, n=200):
    """mm/N downwards at `load` (z, h, u) of a chain of straight tubes that is clamped at its first point: unit load, bending and torsion of every piece."""
    c = 0.0
    for a, b, tube in zip(points, points[1:], tubes):
        a, b, i = np.asarray(a, float), np.asarray(b, float), second_moment(tube)
        length = np.linalg.norm(b - a)
        v = (b - a) / length
        s = (np.arange(n) + 0.5) / n
        m = np.cross(np.asarray(load, float) - (a + s[:, None] * (b - a)), [0.0, 0.0, -1.0])
        twist = m @ v
        c += length / n * float((((m * m).sum(axis=1) - twist**2) / (e * i) + twist**2 / (g * 2 * i)).sum())
    return c


def folded_arm():
    """The folded arm alone, without foam: stiffness at the middle of the screen in N/mm, its lever at the post and at the worst tube in mm."""
    top = FOLD_UP
    p = [(*POST, 8.0), (*POST, top), (*fold_elbow(), top), (*FOLD_WRIST, top)]
    c = compliance(p, (TUBE, LINK, LINK), (*FOLD_SCREEN, top)) + bracket_turn()[0] * (POST[1] - FOLD_SCREEN[1]) ** 2
    return 1 / c, math.dist(POST, FOLD_SCREEN), math.dist(fold_elbow(), FOLD_SCREEN)


def stiffness():
    """Sag at the screen (mm) and first natural frequency (Hz) of bracket, post and links, the last two as round tubes in bending and torsion."""
    post = UP - E.TOP
    v = [WRIST[k] - ELBOW[k] for k in (0, 1)]
    far = 1 + 60.0 / math.dist(ELBOW, WRIST)                     # the screen hangs 60 mm in front of the last joint
    end = (ELBOW[0] + v[0] * far, ELBOW[1] + v[1] * far, post)
    c = compliance([(*POST, BRACKET["t"]), (*POST, post), (*ELBOW, post), end], (TUBE, LINK, LINK), end) + bracket_turn()[0] * (POST[1] - end[1]) ** 2
    m = sum(MASS.values())
    return m * 9.81 * c, math.sqrt(1 / (c * m * 1e-3)) / (2 * math.pi), m


def bundle(d):
    """Diameter of a round bundle of cables, usual rule 1.2 x root of the sum of squares."""
    return 1.2 * math.sqrt(sum(q * q for q in d))


def joints():
    """Pressure in the bushes, what turns a joint, and what the play adds at the screen."""
    j, m = JOINT, sum(MASS.values())
    arm = math.dist(ELBOW, WRIST) + 60.0
    post = math.hypot(ELBOW[0] - POST[0], arm)                                       # the joint on the post carries most
    moment = m * 9.81 * post * 1e-3                                                  # Nm
    side = moment / (j["span"] * 1e-3)                                               # N on each bush
    disc = j["mu"] * j["spring"] * j["disc_r"] * 1e-3
    bush = 2 * side * j["mu"] * j["pin"][0] / 2 * 1e-3
    return {"moment_Nm": round(moment, 1), "bush_MPa": round(side / (j["pin"][0] * j["bush"][1]), 1), "turns_at_Nm": round(disc + bush, 1), "push_at_the_screen_N": round((disc + bush) / (post * 1e-3), 1),
            "play_at_the_screen_mm": round(j["play"] / j["span"] * (post + arm), 1), "cables_mm": round(bundle(CABLES.values()), 1), "bore_mm": j["pin"][1]}


def picture(out):
    """Section through one joint, to scale."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    from intuilathe.figures import BG, INK, MUTED
    j, r = JOINT, joints()
    (do, di), (bo, bl) = j["pin"], j["bush"]
    fig, ax = plt.subplots(figsize=(10, 6.4), facecolor=BG)
    ax.set_facecolor(BG)

    def ring(a, b, y0, y1, c, z=2):
        for s in (-1, 1):
            ax.add_patch(Rectangle((min(s * a, s * b), y0), b - a, y1 - y0, fc=c, ec=INK, lw=0.7, zorder=z))
    ring(bo / 2, 22, -19, 5, E.STEEL)                                                # hub of the arm
    ring(di / 2, do / 2, -27, 16, "#8d959c", 3)                                      # pin
    ring(di / 2, 22, -33, -27, "#8d959c", 3)
    for y in (-19, 5 - bl):
        ring(do / 2, bo / 2, y, y + bl, "#d08a2e", 4)
    ring(bo / 2, 20, 5, 6.5, "#d08a2e", 4), ring(bo / 2, 20, -20.5, -19, "#d08a2e", 4)
    ring(do / 2, 20, -27, -20.5, "#5d666d"), ring(do / 2, 20, 6.5, 8.5, "#5d666d"), ring(do / 2, 17, 8.5, 11, "#c9a45b"), ring(do / 2, 15, 11, 16, "#33383c")
    ax.add_patch(Rectangle((22, -16), 48, 18, fc="#c9d0d5", ec=INK, lw=0.7)), ax.add_patch(Rectangle((22, -13), 48, 12, fc=BG, ec=INK, lw=0.5))
    for x, d, c in ((-4.4, 6, "#33383c"), (1.7, 6, "#1d8fd1"), (5.4, 5, "#c8202a")):
        ax.plot([x, x], [-40, 24], color=c, lw=d * 2.0, solid_capstyle="butt", zorder=5, alpha=0.9)
    for y, t, x in ((13.5, "Nut, sets the friction", 15), (9.7, "Disc spring", 17), (5.9, "Friction disc", 20), (2.5, "Plastic bush", 11.5), (-24, "Hollow pin", 10), (21, "Supply, network and stop button cables", 8)):
        ax.annotate(t, (x, y), (76, y * 1.35 + 3), fontsize=11, color=INK, va="center", arrowprops={"arrowstyle": "-", "color": MUTED})
    ax.text(46, -7, "arm", ha="center", va="center", fontsize=11, color=INK)
    ax.set(xlim=(-30, 150), ylim=(-44, 34), aspect="equal"), ax.set_axis_off()
    ax.set_title("Joint of the screen arm, section", loc="left", fontsize=13, color=INK)
    fig.text(0.02, 0.02, f"Turns at {r['turns_at_Nm']} Nm, a push of {r['push_at_the_screen_N']:.0f} N at the screen (calculated, friction assumed). Cables {r['cables_mm']} mm in a bore of {di:.0f} mm", fontsize=10, color=MUTED)
    fig.savefig(out, dpi=120, facecolor=BG)


if __name__ == "__main__":
    s, f, m = stiffness()
    print(f"screen {m:.1f} kg, sag {s:.1f} mm, first natural frequency {f:.1f} Hz (joints taken as rigid)")
    print(joints())
    picture(E.ROOT / "design" / "display_joint.png")
