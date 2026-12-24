"""Touch screen on a swivel arm: post on the hinge rail, one link to the right past the open lid, one to the front, screen with hand wheel, load dial and stop button.

python3 -m design.display  prints sag, natural frequency and reach of the arm. All prices and masses assumed unless a source is named.
"""
from __future__ import annotations

import math

import numpy as np

from . import enclosure as E

M = E.M
EZ, EH, EU = np.array([0, 0, 1.0]), np.array([1, -1, 0]) / E.R2, np.array([1, 1, 0]) / E.R2
SCREEN = (344.0, 194.0)                       # visible area of a 15.6 inch 16:9 panel: 15.6 x 25.4 x 16 / sqrt(337), x 9
CASE = (392.0, 306.0, 34.0)                   # aluminium case: width, height, depth
POST = (520.0, E.HB - 17.0)                   # z, h: on the hinge rail, behind the open lid
TUBE = (32.0, 3.0)                            # arm, aluminium tube
MASS = {"screen": 1.3, "case, glass, wheel, stop button": 2.6, "computer": 0.4}
ELBOW, WRIST = (618.0, E.HB - 17.0), (650.0, -60.0)
# Swivel joint, three alike: a hollow pin in two plastic flange bushes carries the screen, a friction disc under a disc spring only holds the arm where it was put
JOINT = {"pin": (20.0, 16.0), "bush": (23.0, 5.0), "span": 28.0, "play": 0.05, "mu": 0.15, "spring": 900.0, "disc_r": 15.5, "tag": "sizes chosen, friction, play and spring force assumed"}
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
    return parts, pos(0, 0, -d), n


def parts(folded=False):
    A = M.Part("display_arm", kind="machined", color=E.STEEL)
    J = M.Part("display_joints", kind="machined", color=E.BLACK)
    foot = at(*POST, E.TOP + 0.05)
    if folded:                                                   # both links and the screen lie on the roof for shipping
        top = E.TOP + 24.0
        elbow, wrist = at(POST[0] - 76.0, POST[1], top), at(150.0, 214.0, top)
        body, back, n = screen(at(150.0, 172.0, E.TOP + 82.0), 0.0, 90.0)
    else:
        top = UP
        elbow, wrist = at(*ELBOW, top), at(*WRIST, top)
        body, back, n = screen(at(WRIST[0], WRIST[1] - 62.0, UP + 10.0), 14.0, 12.0)
    head = at(*POST, top)
    r = 22.0                                                     # hubs of 44 mm with friction discs
    J.cyl(list(foot), list(EU), 40, 8)
    for p in (head, elbow, wrist):
        J.cyl(list(p - EU * 19), list(EU), 2 * r, 38)
    link(A, foot + EU * 8.02, head - EU * 19.02, TUBE[0])
    for p, q in ((head, elbow), (elbow, wrist)):
        v = (q - p) / np.linalg.norm(q - p)
        link(A, p + v * (r + 0.05), q - v * (r + 0.05), TUBE[0] - 4)
    if not folded:
        J.cyl(list(back - n * 10.02), list(n), 60, 10)
        v = back - n * 10.0 - wrist
        v /= np.linalg.norm(v)
        link(A, wrist + v * (r + 0.05), back - n * 10.0 - v * 9.0, 18)
    return [("display_arm", A, None, "enclosure"), ("display_joints", J, None, "enclosure"), *body]


def stiffness():
    """Sag at the screen (mm) and first natural frequency (Hz) of post and links as round tubes in bending and torsion."""
    e, g = 70e3, 26e3                                            # aluminium
    d, t = TUBE
    I = math.pi / 64 * (d**4 - (d - 2 * t) ** 4)
    post = UP - E.TOP
    a, b = ELBOW[0] - POST[0], math.dist((ELBOW[0], ELBOW[1]), WRIST) + 60.0
    c = post * (a**2 + b**2) / (e * I) + a**3 / (3 * e * I) + b**3 / (3 * e * I) + a * b**2 / (g * 2 * I)      # post bends, first link bends and twists, second bends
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
