"""Pulls every cable into place: python3 -m design.cable_router   writes cable_routes.json (about 2 min; only after a change of bays, boxes, pipes or guides)
`on` goes on from the last result, cable names after it start again; `bed` leaves the cables on the slide as they are.

Each run starts as the straight guide of design/cables.py and is moved like a row of beads until it keeps clear of every solid and of the other cables and
bends no tighter than it may. The distance to the solids comes from their sections on a 1 mm grid in the bench frame. Position based dynamics:
Mueller et al. 2007; the result is checked on the solids themselves in design/fit.py and tests/test_cables.py, so nothing rests on the grid.
"""
from __future__ import annotations

import functools
import hashlib
import inspect
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from multiprocessing import get_context

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, map_coordinates
from scipy.signal import savgol_filter
from scipy.spatial import cKDTree

from intuilathe.scene import OUT

from . import cables as Q, concept as C, coolant as K, enclosure as E, flat as F, harness as H
from .scan_head import rounded

STEP, CLEAR, GAP = 5.0, 0.9, 1.0              # mm: beads, room to the solids and between two cables
LOOP_ROOM = 2.0                               # mm: more than that to the loops that move
# Blocks of the bench frame where cables run: (h, u, z) from and to
BLOCKS = {"bed": (((140, 0, -30), (372, 330, 566)), ((60, 84, -226), (300, 400, 0)), ((-190, 14, 430), (262, 250, 566)), ((268, 290, 190), (345, 500, 566)), ((130, 236, 470), (300, 420, 570))), "slide": (((100, 340, -40), (330, 510, 340)),)}
TURN = np.array([[1, -1, 0], [1, 1, 0], [0, 0, math.sqrt(2)]]) / math.sqrt(2)          # machine frame into bench frame
LIFT = np.array([0, -E.Q.BENCH / math.sqrt(2), 0])


def solids(pose):
    z0 = E.M.plane({"swing": "scan", "swing_master": "master"}.get(pose, pose))
    out = {}
    for n, p, m, g in E.scene(pose):
        if g == "cable" or n in ("scan_beam", "work", "coolant_tube") or n.startswith(("cable_pipe", "cable_floor", "cable_lid_pipe", "cable_screen", "turret_cable")):
            continue                                              # pipes are added as rings below
        try:
            s = F.solid(p, 32)
        except Exception:                                         # bodies this mesher does not know (balls, inserts): none of them is near a cable; design/fit.py sees them
            continue
        s = s if m is None else s.transform(np.asarray(m, float)[:3, :4])
        out[n] = s.transform(np.column_stack([TURN, LIFT]))
    return out, z0


def swept_chains(room=0.0):
    """Room that the two chains sweep while the slide goes from end to end, as boxes in the bench frame, `room` mm bigger across."""
    import manifold3d as m3
    d, out = K.CH["outer"], {}
    for n, q in K.CHAINS.items():
        far = [K.chain(n, z)[2] + q["way"] * (K.CH["bend"] + d[1] / 2) for z in C.Z_RANGE]
        slide = [z + q["slide"] for z in C.Z_RANGE]
        for part, low, z in (("loop", K.MID[0] - d[1] / 2, (q["bed"], *far)), ("upper", K.MID[1] - d[1] / 2, (*slide, *far))):
            size = (d[0] + 2 * room, K.MID[1] + d[1] / 2 - low + 2 * room, max(z) - min(z))
            out[f"chain_{n}_{part}"] = m3.Manifold.cube(size).translate((K.H0 - room, low - room, min(z)))
    return out


def swept_loops(n=9):
    """The two moving cables of the turret at n places of the X slide, in the bench frame with z from the tool plane."""
    from design import fit
    from turret import model as T
    laid = [(f"loop_{p.name}{i}", p, xt + T.P["tip_r"]) for i, xt in enumerate(np.linspace(*T.CB["tip_x"], n)) for p in T.cables(float(xt))[:2]]
    solid = fit.meshes([(k, p, None, "turret") for k, p, _ in laid], 1.0)
    around = [(s if i == k else 0.0) for k in range(3) for s in (-LOOP_ROOM, LOOP_ROOM) for i in range(3)]
    return {f"{k}_{i}": solid[k].translate((x, 0, 0)).transform(np.column_stack([TURN, LIFT])).translate(around[3 * i:3 * i + 3]) for k, _, x in laid for i in range(6)}


def ring(path, od, wall, bend=30.0):
    """Hollow pipe as two rows of points: (path, outer radius, inner radius), in the bench frame."""
    q = [(np.array(p, float), 0.0 if i in (0, len(path) - 1) else bend) for i, p in enumerate(path)]
    return np.array(rounded(q, 9)), od / 2, od / 2 - wall


def pipes():
    c, s, f = K.CABLE_PIPE, Q.SCREEN_PIPE, Q.FLOOR_PIPE
    return [*(ring(Q.chain_pipe(k), c["od"], c["wall"]) for k in ("left", "right")), ring(Q.screen_pipe(), s["od"], s["wall"]), ring([(*p, f["z"]) for p in f["path"]], f["od"], f["wall"]), ring(Q.LID_PIPE["path"], Q.LID_PIPE["od"], Q.LID_PIPE["wall"], Q.LID_PIPE["bend"])]


def grid(bodies, block, tubes=()):
    """Signed distance to the solids at the middles of 1 mm cells, positive outside."""
    lo, hi = np.array(block[0]), np.array(block[1])
    full = np.zeros((hi[2] - lo[2], hi[1] - lo[1], hi[0] - lo[0]), bool)      # z, u, h
    for s in bodies:
        q = np.array(s.bounding_box())
        if not ((q[:3] < hi).all() and (q[3:] > lo).all()):
            continue
        for k in range(max(0, int(q[2] - lo[2])), min(len(full), int(q[5] - lo[2]) + 1)):
            rings = s.slice(k + lo[2] + 0.5).to_polygons()
            if not rings:
                continue
            scale = 2
            im = np.zeros((full.shape[1] * scale, full.shape[2] * scale), bool)
            for r in rings:                                       # a ring inside another one is a hole
                one = Image.new("1", im.shape[::-1])
                ImageDraw.Draw(one).polygon([((x - lo[0]) * scale - .5, (y - lo[1]) * scale - .5) for x, y in r], fill=1)
                im ^= np.asarray(one)
            full[k] |= im.reshape(full.shape[1], scale, full.shape[2], scale).sum(axis=(1, 3)) >= 1             # a thin sheet must not slip through
    for path, ro, ri in tubes:
        inside = lambda p: ((p - path[0]) @ (path[1] - path[0]) >= 0) & ((p - path[-1]) @ (path[-2] - path[-1]) >= 0)      # open ends
        for a, b_ in zip(path, path[1:]):
            low = np.maximum(np.floor(np.minimum(a, b_) - ro - 4 - lo), 0).astype(int)
            top = np.minimum(np.ceil(np.maximum(a, b_) + ro + 4 - lo), hi - lo).astype(int)
            if (low >= top).any():
                continue
            h, u, z = (np.arange(low[i], top[i]) + lo[i] + 0.5 for i in range(3))
            p = np.stack(np.meshgrid(z, u, h, indexing="ij")[::-1], -1)
            t = np.clip((p - a) @ (b_ - a) / ((b_ - a) @ (b_ - a)), 0, 1)
            d = np.linalg.norm(p - a - t[..., None] * (b_ - a), axis=-1)
            part = full[low[2]:top[2], low[1]:top[1], low[0]:top[0]]
            part[(d < ro + 3) & (d >= ri) & inside(p)] = True        # thicker than it is, or a cable gets through between two beads
        for a, b_ in zip(path, path[1:]):
            low = np.maximum(np.floor(np.minimum(a, b_) - ro - 4 - lo), 0).astype(int)
            top = np.minimum(np.ceil(np.maximum(a, b_) + ro + 4 - lo), hi - lo).astype(int)
            if (low >= top).any():
                continue
            h, u, z = (np.arange(low[i], top[i]) + lo[i] + 0.5 for i in range(3))
            p = np.stack(np.meshgrid(z, u, h, indexing="ij")[::-1], -1)
            t = np.clip((p - a) @ (b_ - a) / ((b_ - a) @ (b_ - a)), 0, 1)
            full[low[2]:top[2], low[1]:top[1], low[0]:top[0]][(np.linalg.norm(p - a - t[..., None] * (b_ - a), axis=-1) < ri) & inside(p)] = False
    return np.where(full, 0.5 - distance_transform_edt(full), distance_transform_edt(~full) - 0.5).astype(np.float32), lo          # the edge lies half way between two cells


class Room:
    """Distance and its slope at any point of the blocks of one frame."""

    def __init__(self, grids):
        self.g = grids

    def __call__(self, p):
        best, slope, seen = np.full(len(p), 99.0), np.zeros((len(p), 3)), np.full(len(p), -1.0)
        for d, lo in self.g:
            size = np.array(d.shape[::-1])
            deep = np.minimum(p - lo, lo + size - p).min(axis=1)              # the block in which the point lies deepest counts
            k = (deep > 1.5) & (deep > seen)
            if not k.any():
                continue
            seen[k] = deep[k]
            best[k] = map_coordinates(d, (p[k][:, ::-1] - lo[::-1] - 0.5).T, order=1, mode="nearest")
            i = np.floor(p[k][:, ::-1] - lo[::-1]).astype(int)
            at = lambda *e: d[tuple(np.clip(i[:, a] + e[a], 0, d.shape[a] - 1) for a in range(3))]
            slope[k] = np.stack([at(0, 0, 1) - at(0, 0, -1), at(0, 1, 0) - at(0, -1, 0), at(1, 0, 0) - at(-1, 0, 0)], 1)
        n = np.linalg.norm(slope, axis=1, keepdims=True)
        return best, slope / np.where(n < 1e-6, 1, n)


def length(p):
    return float(np.linalg.norm(np.diff(p, axis=0), axis=1).sum())


def beads(points, step=STEP):
    p = np.asarray(points, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    t = np.linspace(0, s[-1], max(4, int(round(s[-1] / step)) + 1))
    return np.stack([np.interp(t, s, p[:, i]) for i in range(3)], 1)


def turn_radius(p, k=2):
    """Radius of the circle through the beads i - k, i, i + k."""
    a, m, c = p[:-2 * k], p[k:-k], p[2 * k:]
    x, y, z = (np.linalg.norm(v, axis=1) for v in (m - a, c - m, c - a))
    area = np.linalg.norm(np.cross(m - a, c - a), axis=1) / 2
    return x * y * z / np.maximum(4 * area, 1e-9)


def to_axis(p, tube):
    """Way from each point to the middle line of a pipe, for points beside the pipe and less than 25 mm off; else zero."""
    q = tube[0]
    a, v = q[:-1], np.diff(q, axis=0)
    t = np.clip(((p[:, None] - a) * v).sum(-1) / (v * v).sum(-1), 0, 1)
    way = a + t[..., None] * v - p[:, None]
    way = way[np.arange(len(p)), np.linalg.norm(way, axis=-1).argmin(1)]
    there = ((p - q[0]) @ (q[1] - q[0]) >= 0) & ((p - q[-1]) @ (q[-2] - q[-1]) >= 0) & (np.linalg.norm(way, axis=1) < 25)
    return way * there[:, None]


def through(points, tubes):
    """The pipes that a guide goes through."""
    p = np.asarray(points, float)
    return [t for t in tubes if all(np.linalg.norm(p - t[0][i], axis=1).min() < 1.5 for i in (0, -1))]


def pull(runs, room, rounds=4000, seed=1, last=None, spring=True):
    """runs: [(points, radius of the cable, smallest bend, pipes it goes through)]; returns the beads of each run. last: beads of an earlier run with
    the same number of cables, to go on from; a cable whose ends moved starts at its guide again."""
    rng = np.random.default_rng(seed)
    ps = []
    placed = H.arrange([q for q, *_ in runs], [2 * r for _, r, *_ in runs], seed=seed)[0] if last is None and spring else [q for q, *_ in runs]
    for i, q in enumerate(placed):
        p = beads(q)
        if last is not None and np.allclose(last[i][[0, -1]], p[[0, -1]], atol=0.01):
            p = last[i].copy()
        p[2:-2] += rng.normal(0, 0.02 if spring else 0.4, (len(p) - 4, 3))
        ps.append(p)
    home = [beads(q, 2.0) for q in placed]
    trees = [cKDTree(q) for q in home]
    for it in range(rounds):
        if it % 25 == 0:
            ps = [np.vstack([p[:2], beads(p[1:-1], length(p[1:-1]) / max(3, round(length(p[1:-1]) / STEP)))[1:-1], p[-2:]]) for p in ps]
            which = np.concatenate([np.full(len(p), i) for i, p in enumerate(ps)])
            r = np.array([q[1] for q in runs])[which]
            free = np.concatenate([np.r_[0, 0, np.ones(len(p) - 4), 0, 0] for p in ps])[:, None]
            edge = np.cumsum([0] + [len(p) for p in ps])
        x = np.vstack(ps)
        grow = min(1.0, (0.5 if spring else 0.1) + 1.5 * it / rounds) if last is None else 1.0                # the cables start thin and grow, or a crowd in a pipe throws one of them through its wall
        move = np.zeros_like(x)
        hold = min(1.0, max(0.0, 2.2 - 4 * it / rounds)) if last is None and spring else 0.0
        for i, p in enumerate(ps):                                # string and bend
            a, b_ = edge[i], edge[i + 1]
            lap = (p[:-2] + p[2:]) / 2 - p[1:-1]
            back = home[i][trees[i].query(p)[1]] - p               # a weak spring to its place in the bundle keeps straight runs straight
            move[a:b_] += 0.03 * hold * back * np.minimum(1, 4.0 / np.maximum(np.linalg.norm(back, axis=1, keepdims=True), 1e-9))
            move[a + 1:b_ - 1] += 0.04 * lap * max(0.3 * (1 - it / rounds) if spring else 0.0, 1 - 1.6 * it / rounds)
            v = np.diff(p, axis=0)                                # even beads, or two of them stand on both sides of a thin wall
            n = np.linalg.norm(v, axis=1, keepdims=True)
            v *= 0.3 * np.clip(1 - n.mean() / np.maximum(n, 1e-6), -0.5, 0.5)
            move[a:b_ - 1] += v
            move[a + 1:b_] -= v
            for tube in runs[i][3]:                               # a cable that goes through a pipe stays in it
                way = to_axis(p, tube)
                n = np.linalg.norm(way, axis=1, keepdims=True)
                move[a:b_] += way * np.clip(1 - (tube[2] - (runs[i][1] + 0.4) * grow) / np.maximum(n, 1e-9), 0, 1)
            for k in (2, 3):
                if len(p) > 2 * k + 2:
                    tight = np.clip(1.30 * runs[i][2] / turn_radius(p, k) - 1, 0, 0.6)[:, None]
                    wide = tight * ((p[:-2 * k] + p[2 * k:]) / 2 - p[k:-k])          # middle in, ends out
                    move[a + k:b_ - k] += 0.4 * wide
                    move[a:b_ - 2 * k] -= 0.2 * wide
                    move[a + 2 * k:b_] -= 0.2 * wide
        near = cKDTree(x).query_pairs(12.0, output_type="ndarray")
        near = near[which[near[:, 0]] != which[near[:, 1]]]
        if len(near):
            d = x[near[:, 0]] - x[near[:, 1]]
            n = np.linalg.norm(d, axis=1)
            want = np.hypot(r[near[:, 0]] + r[near[:, 1]] + GAP, 2.0) * grow          # the beads of two cables seldom lie face to face
            k = n < want
            push = d[k] / np.maximum(n[k], 0.1)[:, None] * (want[k] - n[k])[:, None] * 0.3
            np.add.at(move, near[k, 0], push), np.add.at(move, near[k, 1], -push)
        dist, slope = room(x)
        deep = np.clip((r + CLEAR) * grow - dist, 0, 6)
        move += slope * (deep * 0.8)[:, None]
        k = np.flatnonzero(which[1:] == which[:-1])               # half way between two beads
        dist, slope = room((x[k] + x[k + 1]) / 2)
        push = slope * (np.clip((r[k] + CLEAR) * grow - dist, 0, 6) * 0.4)[:, None]
        move[k] += push
        move[k + 1] += push
        n = np.linalg.norm(move, axis=1, keepdims=True)
        x = x + free * move * np.minimum(1, 1.0 / np.maximum(n, 1e-9))
        ps = [x[a:b_] for a, b_ in zip(edge, edge[1:])]
    return ps


def corners(p, want, clear):
    """Corners with bends for SolidCraft: spread evenly along the smoothed run, less those in a straight line, with several spacings:
    [(mm that bend and room miss, corners, points on the line)]; clear(line) is the least room along a line."""
    out = []
    for window in (7, 5, 9):
        q = savgol_filter(p, window, 3, axis=0)
        q[0], q[-1] = p[0], p[-1]
        for step in (5.0, 6.0, 7.0, 8.0, 9.0, 10.0, 11.0, 12.0, 14.0, 16.0, 18.0, 20.0):
            run = list(beads(q, step))
            k = 1
            while k < len(run) - 1:
                u, v = run[k] - run[k - 1], run[k + 1] - run[k]
                if np.degrees(np.arccos(np.clip(u @ v / np.linalg.norm(u) / np.linalg.norm(v), -1, 1))) < 1.0:
                    run.pop(k)
                else:
                    k += 1
            aim = np.array(run)
            for _ in range(8):                                     # a bend passes inside its corner: move the corners out until the bends pass through the run
                fit = Q.fitted(run, 1e3)
                if len(fit) != len(run):
                    break
                for i in range(1, len(run) - 1):
                    a, c = fit[i - 1][0] - fit[i][0], fit[i + 1][0] - fit[i][0]
                    m = a / np.linalg.norm(a) + c / np.linalg.norm(c)
                    m, half = m / np.linalg.norm(m), math.acos(np.clip(np.linalg.norm(m) / 2, 0, 1))
                    run[i] = aim[i] - m * fit[i][1] * (1 / math.sin(half) - 1)
            fit = Q.fitted(run, 1e3)
            miss = 3 * max(0.0, 1.01 * want - min((r for _, r in fit[1:-1]), default=1e3)) + 3 * max(0.0, 0.2 - clear(line := beads(rounded(fit), 2.0)))
            out.append((miss, fit, line))
    return out


def choose(many, radii):
    """(mm missed in all, corners of each cable): for each cable the spacing that misses least, touching the others included."""
    pick = [min(c, key=lambda q: q[0]) for c in many]
    for _ in range(3):
        cost = []
        for i, c in enumerate(many):
            others = [(cKDTree(pick[j][2]), radii[i] + radii[j]) for j in range(len(many)) if j != i]
            each = [q[0] + 3 * sum(max(0.0, w - 0.2 - t.query(q[2], distance_upper_bound=w + 1)[0].min()) for t, w in others) for q in c]
            cost.append(min(each))
            pick[i] = c[each.index(cost[-1])]
    return sum(cost), [q[1] for q in pick]


def lay(runs, room, last, seed):
    """One try: (mm missed in all, corners of each cable, its beads)."""
    ps = pull(runs, room, 2000 if last else 4000, seed, last, len(runs) > 6) if seed else last
    return *choose([corners(p, want, lambda line: room(line)[0][4:-4].min() - r) for p, (_, r, want, _) in zip(ps, runs)], [q[1] for q in runs]), ps


def tries(runs, room, last=None, seeds=range(1, 5)):
    """Chance decides which cable passes which, so four tries, and the one that misses least."""
    with ProcessPoolExecutor(4, mp_context=get_context("fork")) as ex:
        return min(ex.map(functools.partial(lay, runs, room, last), seeds), key=lambda q: q[0])


def tightest(fit):
    q, w = min(fit[1:-1], key=lambda c: c[1])
    return w, np.round(q).astype(int).tolist()


def main(argv=()):
    guides = Q.guides()
    base, z_cut = solids("cut")
    still = dict(base)
    for pose in ("chuck", "scan_end"):                             # everything that ever stands in the way of a cable that does not move
        s, _ = solids(pose)
        still.update({f"{n}@{pose}": q for n, q in s.items() if n not in base or not np.allclose(q.bounding_box(), base[n].bounding_box(), atol=0.01)})
    still.update(swept_chains(1.0))
    moved = {n: q.translate((0, 0, -z_cut)) for n, q in base.items()} | swept_loops()
    jobs = [("bed", still, b_, pipes()) for b_ in BLOCKS["bed"]] + [("slide", moved, b_, ()) for b_ in BLOCKS["slide"]]
    parts = [[n, p.cmds, None if A is None else np.asarray(A).tolist()] for n, p, A, g in E.scene("cut") if g != "cable"]
    state = [json.dumps(parts), inspect.getsource(grid), inspect.getsource(swept_chains), inspect.getsource(swept_loops), repr(BLOCKS), repr([(q.tolist(), a, c) for q, a, c in pipes()])]
    key = hashlib.sha1("".join(state).encode()).hexdigest()[:16]

    def one(job):
        k, (frame, bodies, block, tubes) = job
        f = OUT / f"cable_grid_{key}_{k}.npz"                      # half a minute each, kept until a solid changes
        if f.exists():
            return frame, (np.load(f)["d"], np.array(block[0]))
        d, lo = grid(bodies.values(), block, tubes)
        OUT.mkdir(exist_ok=True), np.savez(f, d=d)
        return frame, (d, lo)
    with ThreadPoolExecutor(4) as ex:
        got = list(ex.map(one, enumerate(jobs)))
    grids = {f: Room([g for n, g in got if n == f]) for f in BLOCKS}
    out = {n: [] for n in guides}
    for frame in ("slide", "bed"):
        if frame == "slide" and argv and argv[0] == "bed":           # the slide keeps what it has
            for n, runs in json.loads(Q.ROUTES.read_text()).items():
                out[n] += [r for r in runs if r[0] == frame]
            continue
        names = [(n, q) for n, runs in guides.items() for f, q in runs if f == frame]
        runs = [(q, Q.P["kinds"][Q.P["cables"][n]["kind"]]["d"] / 2, Q.bend(n), through(q, pipes()) if frame == "bed" else []) for n, q in names]

        kept = OUT / f"cable_beads_{frame}.npz"
        last = list(np.load(kept).values()) if argv and argv[0] != "bed" and kept.exists() else None
        if last:                                                  # go on from the last result, the named cables from their guides
            last = [np.zeros((2, 3)) if n in argv else p for (n, _), p in zip(names, last)]
        missed, fits, got = tries(runs, grids[frame], last, [0, 1, 2, 3] if last and argv == ["on"] else range(1, 5))
        np.savez(kept, *got)
        print(f"{frame}: {missed:.1f} mm missed in all")
        for (n, _), p, (_, r, want, _), fit in zip(names, got, runs, fits):
            line = beads(rounded(fit), 2.0)
            d, (w, tight) = grids[frame](line)[0][4:-4] - r, tightest(fit)
            print(f"{frame:5s} {n:26s} {length(p):6.0f} mm {len(fit):3d} corners  room {d.min():5.1f} at {np.round(line[int(d.argmin()) + 4]).astype(int).tolist()}  bend {w:5.1f} of {want:4.1f} at {tight}{'  <--' if d.min() < 0 or w < want else ''}", flush=True)
            out[n].append([frame, [[*(round(float(v), 4) for v in q), round(float(w), 3)] for q, w in fit]])
    Q.ROUTES.write_text("{\n" + ",\n".join(f"{json.dumps(n)}: {json.dumps(v)}" for n, v in out.items()) + "\n}\n")


if __name__ == "__main__":
    main(sys.argv[1:])
