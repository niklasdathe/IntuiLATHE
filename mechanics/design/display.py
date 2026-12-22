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


if __name__ == "__main__":
    s, f, m = stiffness()
    print(f"screen {m:.1f} kg, sag {s:.1f} mm, first natural frequency {f:.1f} Hz (joints taken as rigid)")
