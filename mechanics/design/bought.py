"""Bought parts of the X and Z axis, drawn to the sizes their makers print (params/bought_parts.yaml).

Each function adds one part to a Part. A Frame places it: origin, direction a along the shaft or rail, direction u away from the mounting face."""
import math

import numpy as np

from intuilathe.params import load

B = load("bought_parts")


class Frame:
    def __init__(self, P, o, a, u):
        self.P, self.o, self.a, self.u = P, np.array(o, float), np.array(a, float), np.array(u, float)
        self.s = np.cross(self.u, self.a)

    def at(self, a, s=0.0, u=0.0):
        return self.o + a * self.a + s * self.s + u * self.u

    def box(self, a, s, u, op="join"):
        p, q = self.at(a[0], s[0], u[0]), self.at(a[1], s[1], u[1])
        self.P.box(np.minimum(p, q), np.maximum(p, q), op=op)

    def cyl(self, a, d, l, s=0.0, u=0.0, op="join"):
        self.P.cyl(self.at(a, s, u), self.a, d, l, op=op)

    def hole(self, a, s, u, d, l):
        """Hole along u from height u, l deep."""
        self.P.cyl(self.at(a, s, u), self.u, d, l, op="cut")


def motor(P, o, a, u, m=None):
    """o: centre of the flange face, a: out of the shaft, u: side of the plugs."""
    m = m or B["motor"]
    f, h, L = Frame(P, o, a, u), m["frame"] / 2, m["body"]
    f.box((-L, 0), (-h, h), (-h, h)), f.cyl(-1, m["pilot_d"], m["pilot_t"] + 1), f.cyl(-1, m["shaft_d"], m["shaft"] + 1)
    k, c = m["key"], m["hole_circle"] / math.sqrt(8)
    f.box((m["shaft"] - k[1], m["shaft"]), (-k[0] / 2, k[0] / 2), (0, k[2] - m["shaft_d"] / 2))
    for i in (-1, 1):
        for j in (-1, 1):                                            # pockets behind the flange for the screw heads, 12.5 long scaled
            f.box((-m["flange_t"] - 12.5, -m["flange_t"]), sorted((i * (c - 6), i * (h + 1))), sorted((j * (c - 6), j * (h + 1))), op="cut")
            f.cyl(-m["flange_t"] - 1, m["hole_d"], m["flange_t"] + 2, i * c, j * c, op="cut")
    p = m["plugs"]
    for q in (p["encoder"], p["power"]):
        f.box((-L + q["along"][0], -L + q["along"][1]), q["side"], (h - 1, h + p["up"]))      # side counts to the right when you look at the shaft end


def support(P, o, a, u, name):
    """Block BK or BF. o: on its foot plane below the shaft, at the end where the screw comes from; a: away from the screw."""
    q = B["supports"][name]
    f, L = Frame(P, o, a, u), q["l"]
    f.box((0, L), (-q["b"] / 2, q["b"] / 2), (0, q["h_step"])), f.box((0, L), (-q["b_top"] / 2, q["b_top"] / 2), (q["h_step"] - 1, q["h_all"]))
    if "stack" in q:                                                 # sleeve towards the screw; its outside is assumed
        f.cyl(L - q["stack"], q["bore"] + 6, q["stack"] - L + 1, u=q["h"]), f.cyl(L - q["stack"] - 1, q["bore"] + 0.1, q["stack"] + 2, u=q["h"], op="cut")
    else:                                                            # ball bearing in a bore that lets the screw pass
        d, D, w = B["bearings"][q["bearing"]]
        f.cyl(-1, D, L + 2, u=q["h"], op="cut"), f.cyl((L - w) / 2, D, w, u=q["h"]), f.cyl(-1, d + 0.1, L + 2, u=q["h"], op="cut")
    for x in q["holes"]:
        for s in (-1, 1):
            f.hole(x, s * q["pitch"] / 2, -1, q["hole_d"], q["h_all"]), f.hole(x, s * q["pitch"] / 2, q["h_step"] - q["sink"][1], q["sink"][0], q["h_all"])


def nut(P, o, a, u, q):
    """o: on the axis at the free face of the flange, a: towards the body of the nut, u: normal to the flats."""
    f, h = Frame(P, o, a, u), q["flats"] / 2
    f.cyl(0, q["flange_d"], q["flange_t"]), f.cyl(q["flange_t"] - 1, q["nut_d"], q["nut_l"] - q["flange_t"] + 1)
    for i in (-1, 1):
        f.box((-0.5, q["flange_t"] + 0.5), (-q["flange_d"], q["flange_d"]), sorted((i * h, i * q["flange_d"])), op="cut")
        for deg in (-45, 0, 45):                                     # six holes, three to each side
            t, r = math.radians(deg), i * q["bolt_circle"] / 2
            f.cyl(-1, q["hole_d"], q["flange_t"] + 2, r * math.cos(t), r * math.sin(t), op="cut")
    f.cyl(-1, q["d"] + 0.2, q["nut_l"] + 2, op="cut")


def screw(P, o, a, u, q, thread_l, far=True):
    """o: on the axis at the shoulder of the driven end, a: towards that end. Returns the full length."""
    f = Frame(P, o, a, u)
    f.cyl(-thread_l, q["d"], thread_l), f.cyl(-0.5, q["seat_d"], q["seat_l"] + 0.5), f.cyl(q["seat_l"] - 0.5, q["drive_d"], q["drive_l"] + 0.5)
    f.cyl(-thread_l - q["far_l"], q["far_d"], q["far_l"] + 0.5)
    return thread_l + q["far_l"] + q["seat_l"] + q["drive_l"]


def lock_nut(P, o, a, u, q, stack):
    """Fine thread nut between the sleeves and the end of the thread; outside assumed 1.7 times the thread."""
    f = Frame(P, o, a, u)
    f.cyl(stack, 1.7 * q["seat_d"], q["seat_l"] - stack), f.cyl(stack - 1, q["seat_d"] + 0.1, q["seat_l"] - stack + 2, op="cut")


def coupling(P, o, a, u, bores):
    """o: free end of the first hub. bores: first hub, second hub."""
    q = B["coupling"]
    f = Frame(P, o, a, u)
    f.cyl(0, q["d"], q["l"]), f.cyl(-1, bores[0], q["hub"] + 1, op="cut"), f.cyl(q["l"] - q["hub"], bores[1], q["hub"] + 1, op="cut")
    f.cyl(q["hub"] - 0.5, q["spider_hole"], q["l"] - 2 * q["hub"] + 1, op="cut")


def pulley(P, o, a, u, bore):
    """o: free end of the hub, a: towards the toothed part. Tooth gaps are not drawn."""
    q = B["belt"]
    f, h = Frame(P, o, a, u), q["l"] - q["face"]
    f.cyl(0, q["hub_d"], h + 1), f.cyl(h, q["od"], q["face"])
    f.cyl(h, q["flange_d"], 1.5), f.cyl(q["l"] - 1.5, q["flange_d"], 1.5)          # flange thickness assumed
    f.cyl(-1, bore, q["l"] + 2, op="cut")


def belt_loop(P, o1, o2, a):
    """Belt around two equal pulleys, o1 and o2: middle of their toothed parts. Straight sides, teeth not drawn."""
    q = B["belt"]
    o1, o2, a = (np.array(v, float) for v in (o1, o2, a))
    d = (o2 - o1) / np.linalg.norm(o2 - o1)
    n = np.cross(a, d)
    for r, w, op in ((q["od"] / 2 + q["belt_back"], q["belt_w"], "join"), (q["od"] / 2 + 0.01, q["belt_w"] + 2, "cut")):
        for o in (o1, o2):
            P.cyl(o - a * w / 2, a, 2 * r, w, op=op)
        L = np.linalg.norm(o2 - o1)
        P.prism(o1 - a * w / 2, d, n, [(0, -r), (L, -r), (L, r), (0, r)], w, op=op)


def belt_centres():
    """Distance of the two shafts at 1:1: belt length = 2 C + pi d."""
    q = B["belt"]
    return (q["belt_l"] - q["teeth"] * q["pitch"]) / 2


def rail(P, o, a, u, q, length):
    """o: on the mounting plane at one end."""
    f, h = Frame(P, o, a, u), q["rail_h"]
    f.box((0, length), (-q["rail_w"] / 2, q["rail_w"] / 2), (0, h))
    for x in rail_holes(q, length):
        f.hole(x, 0, -1, q["hole_d"], h + 2), f.hole(x, 0, h - q["sink"][1], q["sink"][0], h)


def rail_holes(q, length):
    n = math.floor((length - 2 * q["end"][0]) / q["pitch"])
    e = (length - n * q["pitch"]) / 2
    return [e + i * q["pitch"] for i in range(n + 1)]


def block(P, o, a, u, q):
    """o: on the mounting plane of the rail, below the middle of the block."""
    f, c = Frame(P, o, a, u), 0.15
    f.box((-q["l1"] / 2, q["l1"] / 2), (-q["w"] / 2, q["w"] / 2), (q["gap"], q["h"]))
    f.box((-q["l"] / 2, q["l"] / 2), (-q["w"] / 2 + 0.5, q["w"] / 2 - 0.5), (q["gap"] + 0.5, q["h"] - 0.7))         # end caps, a little lower: assumed
    f.box((-q["l"], q["l"]), (-q["rail_w"] / 2 - c, q["rail_w"] / 2 + c), (-1, q["rail_h"] + c), op="cut")
    for i in (-1, 1):
        for j in (-1, 1):
            f.hole(i * q["c"] / 2, j * q["b"] / 2, q["h"] - q["tap"][1], q["tap"][0], q["tap"][1] + 1)
