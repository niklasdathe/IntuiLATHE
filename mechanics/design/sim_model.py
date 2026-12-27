"""The lathe as STEP files for the simulator (linuxcnc-lathe-sim) and IntuiCAM: python3 -m design.sim_model FOLDER

Writes <group>/<part>.step (exact surfaces, ISO 10303-242) and manifest.json. One folder per way of moving; everything stands at pose zero, the tip of the tool at the work
on the spindle axis at the front of the jaws. Frame: ISO 841, millimetres, +Z to the tailstock, +X away from the axis to the turret,
+Y out of the bed; x = y = 0 is the spindle axis, z = 0 the front of the jaws.

Which group a body belongs to is measured, not only written down: every body is meshed in three positions of the slides, and one that does not
move with its group stops the export. Bodies that fold or roll (bellows, cables) can not be moved as a whole. The bellows are written with the two
ends they are stretched between, the cables are left out, and so is what stands hidden inside housings and closed boxes.
"""
from __future__ import annotations

import json
import re
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import manifold3d as M3
import numpy as np

from intuilathe.scene import OUT
from intuilathe.sclib import Part, compose, emit, mat, rotz, run_script
from turret import model as T
from turret.meshfit import mesh

from . import concept as C
from . import enclosure as E
from . import spindle as SP

FINE, COARSE = 0.1, 0.3                        # mm: chord of the meshes the export is checked with, inside and outside the machine room
AT = {"cut": 20.0, "chuck": 20.0, "bore": C.X_TIP[0]}          # X of the tip in the positions compared, as in concept.scene

# (bodies of the scene, group, part). The first match counts; part None = left out
RULES = [(re.compile(f"(?:{a})$"), b, c) for a, b, c in (
    # not part of the machine, hidden, or not rigid
    (r"work|scan_beam", None, None),
    (r"bearing_.*|lock_washer|rear_cover_screw|cover_circlip|sand_plug.*|fan_strap_.*|bay_fan_.*|bay_filter_.*|cover_filter|encoder.*|x_block_screws|cover_screws_.*|saddle_caps|sill_stops|drip_stop.*|turret_foot_bolts|pump|filter|mains_inlet|mains_board|main_board|plug_board_.*|carrier|cable_(?!shelf|clamp).*|strap_.*|coolant_(loop|slide|pipe|socket|nipple|tank_hose).*", None, None),
    (r"spindle_drive|axis_drive_.*|power_supply|tail_spacer|pulley_.*|end_ring.*|spindle_belt|motor_(plate|screws|nuts)|spindle_motor", None, None),
    (r"ts_(balls|cages|spacers|bearings|resin|thrust_.*|seat_.*|washer.*|screw_nut|snap_ring|cup|plugs|centre_nut|seal)", None, None),
    (r"turret_(roller.*|ring_bolts|dog.*|magnet|worm.*|groove.*|bush|ball_plunger.*|cover_spacer.*|bearing.*|snap_ring|station_board|o_ring|disc_spring|thrust.*|wheel_spacer|pulley.*|timing_belt|motor.*|plate_screws|cable_(motor|sensor))", None, None),
    # stands still
    (r"bed_sheet|base|rib.*|ts_cross.*|rail_bar.*|screw_pad.*|head_bar|ts_bars", "static", "bed"),
    (r"headstock|head_lid.*|cartridge|front_cover|rear_cover", "static", "headstock"),
    (r"wall_.*", "static", "side_walls"),
    (r"motor_box_spindle|bay_(control|axes|power)|air_duct", "static", "motor_box"),
    (r"zrail0", "static", "z_rail_1"), (r"zrail1", "static", "z_rail_2"), (r"z_shoulder", "static", "z_shoulder"),
    (r"z_screw", "static", "z_screw"), (r"z_(float|fixed|lock_nut|shim.*)", "static", "z_screw_supports"), (r"z_(motor|motor_plate|coupling)", "static", "z_motor"),
    (r"z_guard|gutter|rail_gutter|fence", "static", "z_covers"), (r"ramp|ramp_lip.*|motor_chute|chute|drip.*", "static", "chutes"), (r"scan_pocket", "static", "scanner_pocket"),
    (r"chain_(left|right)\..*", None, None),                          # roll
    (r"chain_tray_.*", "static", "cable_chain"),
    (r"tank|chip_drawer", "static", "chip_drawer"), (r"tub_front", "static", "tub_front"), (r"tub_bar|tub_posts", "static", "tub_handle"),
    (r"back_sheet|hinge_fixed|gas_feet|gas_foot_pins|back_cover|end_cover", "static", "covers"), (r"drive_cover|bar_shutter", "static", "drive_cover"), (r"spindle_collar", "static", "spindle_collar"),
    (r"seal_.*|edge_strip_.*|battery_box_z|lid_release_plug|reveal.*|tub_plinth|plinth.*|foot.*|front_foot.*|tub_balls", "static", "seals_and_feet"),
    (r"display_cable\d\.\d+|post_bracket", "static", "display_bracket"), (r"display_(case|bezel)", "static", "display"), (r"display_glass", "static", "display_glass"),
    (r"hand_wheel|dial_.*|wheel_knob|axis_switch", "static", "hand_wheel"), (r"stop_button_cup", "static", "stop_button_cup"), (r"stop_button", "static", "stop_button"),
    (r"ts_(rail|scale|pads|rail_screws|stops)", "static", "tailstock_rail"),
    (r"lid_lock|lid_lock_plate|lid_sensor|lid_sensor_foot", "static", "lid_lock"), (r"lid_key|lid_magnet", "lid", "lid_key"),
    # the lid, shut; a program runs only like this. The simulator hides it
    (r"gas_springs", None, None),                                       # they turn while the lid opens
    (r"lid|hinge_lid|gas_ears|gas_ear_pins|window_frame|lid_balls|lid_bar|lid_posts|name_plate", "lid", "lid"), (r"window", "lid", "window"),
    (r"spindle_shaft", "spindle", "spindle_shaft"), (r"chuck|chuck_studs|chuck_nuts", "spindle", "chuck"), (r"chuck_jaws", "spindle", "chuck_jaw"),
    # tailstock where it is parked, quill drawn in
    (r"ts_(plate.*|ties|jaw|sleeve|grip)", "tailstock", "tailstock"), (r"ts_levers", "tailstock", "tailstock_levers"), (r"ts_quill", "tailstock", "tailstock_quill"),
    (r"ts_centre", "tailstock", "live_centre"),
    # Z slide
    (r"saddle", "carriage_z", "saddle"), (r"zblock0.", "carriage_z", "z_blocks_1"), (r"zblock1.", "carriage_z", "z_blocks_2"),
    (r"z_nut|z_nut_block", "carriage_z", "z_nut"), (r"scan_cable_(?!arm).*", "carriage_z", "scanner_cables"), (r"scan_.*", "carriage_z", "scanner"),
    (r"apron|apron_lip|apron_rim", "carriage_z", "apron"), (r"xrail0", "carriage_z", "x_rail_1"), (r"xrail1", "carriage_z", "x_rail_2"), (r"x_shoulder", "carriage_z", "x_shoulder"),
    (r"x_screw", "carriage_z", "x_screw"), (r"x_(float|float_bearing|fixed|lock_nut)", "carriage_z", "x_screw_supports"),
    (r"x_(motor|motor_bracket|belt|belt_cover|screw_pulley|motor_pulley)", "carriage_z", "x_motor"), (r"x_frame|x_motor_plate|chain_arm|chain_end_.*|battery_box_x", "carriage_z", "cable_shelf"),
    (r"cable_clamp", "carriage_z", "cable_clamp"),
    # X slide with the turret
    (r"xblock.0", "cross_slide_x", "x_blocks_1"), (r"xblock.1", "cross_slide_x", "x_blocks_2"), (r"x_nut|x_nut_block", "cross_slide_x", "x_nut"),
    (r"turret_foot", "cross_slide_x", "turret_foot"), (r"x_lip|x_lip_up", "cross_slide_x", "x_lip"),
    (r"coolant_tube.*", "cross_slide_x", "coolant_tube"),
    (r"turret_body|turret_rear_cover", "cross_slide_x", "turret_housing"), (r"turret_cover|turret_cable_gland.*", "cross_slide_x", "turret_cover"),
    # turns with the disc of the turret
    (r"turret_(disc|shaft|wedge.*|set_screw.*|shaft_screws)", "turret_disc", "turret_disc"),
    *((rf"tool_{k}(_.*)?", "turret_tools", f"station_{k}") for k in range(1, 9)),
    # stretched between two groups
    (r"bellows", "bellows", "bellows_z"), (r"x_bellows", "bellows", "bellows_x"), (r"x_bellows_low", "bellows", "bellows_x_low"))]
OUTSIDE = ("side_walls", "motor_box", "chip_drawer", "tub_front", "tub_handle", "covers", "drive_cover", "seals_and_feet", "display_bracket", "display", "display_glass", "hand_wheel", "stop_button", "stop_button_cup", "lid", "window", "lid_lock", "lid_key", "chutes",
           "z_motor", "x_motor", "scanner_cables", "tailstock_rail", "tailstock_levers", "cable_chain")
R_WORK, SLAB, FIT = 50.0, 3.0, 0.1             # largest radius in the chuck (requirement R10); thinnest slab of an outline along Z; its outline may be off by this
STILL, Z, X, XZ = (0, 0), (0, 1), (1, 0), (1, 1)
MOVES = {"static": STILL, "lid": STILL, "spindle": STILL, "tailstock": STILL, "carriage_z": Z, "cross_slide_x": XZ}          # with (X, Z) of the machine
# parts of different groups that touch on purpose; every other contact inside the travel is a crash or a fault of the design
CONTACTS = [("static/z_rail_1", "carriage_z/z_blocks_1", "carriages on their rail"), ("static/z_rail_2", "carriage_z/z_blocks_2", "carriages on their rail"),
            ("static/z_screw", "carriage_z/z_nut", "ball nut on its screw"), ("carriage_z/x_rail_1", "cross_slide_x/x_blocks_1", "carriages on their rail"),
            ("carriage_z/x_rail_2", "cross_slide_x/x_blocks_2", "carriages on their rail"), ("carriage_z/x_screw", "cross_slide_x/x_nut", "ball nut on its screw")]

# parts that run past each other with a small gap on purpose (mm): not a near miss, but a contact is still a crash
RUNNING_GAPS = [("carriage_z/apron", "static/z_covers", 0.5, "the apron slides over the cover of the Z screw to keep chips out"),
                ("carriage_z/scanner", "static/scanner_pocket", 0.8, "the scanner parks in its pocket beside the headstock")]


def rule(name):
    for r, group, part in RULES:
        if r.match(name):
            return group, part
    raise KeyError(f"{name}: new in the scene, give it a group in RULES of design/sim_model.py")


def closed(part, chord):
    """Mesh of one body; a few bodies come out of SolidCraft with a gap at a coarse chord, then a finer one is taken."""
    for c in (chord, 0.07, 0.05, 0.02):
        try:
            return mesh(part, c)
        except Exception as e:                          # manifold3d's own error class is a bare Exception
            last = e
            print(f"{part.name}: not closed at chord {c}")
    raise last


def placed(pose):
    """{name: (mesh in the machine frame, colour)} of all bodies that are written, in one position of the slides."""
    parts = [p for p in E.scene(pose) if rule(p[0])[1]]
    with ThreadPoolExecutor(4) as ex:
        solid = dict(zip((p[0] for p in parts), ex.map(lambda p: closed(p[1], COARSE if rule(p[0])[1] in OUTSIDE else FINE), parts)))
    return {n: (solid[n].transform(np.asarray(A)) if A is not None else solid[n], p.color) for n, p, A, _ in parts}


def travel_of(a, b):
    """Shift that carries mesh a onto mesh b, None if it is not a mere shift."""
    p, q = np.array(a.bounding_box()), np.array(b.bounding_box())
    d = q - p
    return d[:3] if np.abs(d[:3] - d[3:]).max() < 0.01 and abs(a.volume() - b.volume()) < 1e-3 * a.volume() else None


def check_groups(at):
    """Bodies whose measured motion is not that of their group: [(name, group, dX, dZ position)]."""
    bad = []
    for pose in ("chuck", "bore"):
        dx, dz = AT[pose] - AT["cut"], C.M.plane(pose) - C.M.plane("cut")
        for n, (m, _) in at["cut"].items():
            group = rule(n)[0]
            if group in MOVES:
                a, b = MOVES[group]
                d = travel_of(m, at[pose][n][0])
                if d is None or np.abs(d - (a * dx, 0, b * dz)).max() > 0.01:
                    bad.append((n, group, pose, d))
    return bad


def step(path, bodies):
    """Writes bodies [(name, part, placement)] to one STEP file, their surfaces as SolidCraft has them; how many solids it holds."""
    path.parent.mkdir(parents=True, exist_ok=True)
    cmds = [c for n, p, A in bodies for c in emit(p, n, A)]
    run_script(cmds, str(OUT / "sim_model" / f"{path.parent.name}_{path.stem}.json"), outs=[str(path)], extra=["--validation", "off"])
    text = path.read_text()
    return sum(text.count(f"{k}(") for k in ("MANIFOLD_SOLID_BREP", "BREP_WITH_VOIDS"))


def clearance(groups, r):
    """Outlines of what rides on the X slide and can come near the work, seen along Z, slab by slab: IntuiCAM checks a program against
    them without the meshes. x, y as in the meshes at pose zero; each outline holds everything
    of the part inside its slab that can come within R_WORK of the spindle axis, without its holes, to FIT."""
    out = []
    for (group, part), solids in sorted(groups.items()):
        if group not in ("cross_slide_x", "turret_disc"):
            continue
        m = M3.Manifold.batch_boolean([s for s, _ in solids], M3.OpType.Add)
        if group != "turret_disc":                      # what the travel can bring near the work
            size = np.array((R_WORK - C.X_TIP[0] + C.X_TIP[1] + R_WORK, 2 * R_WORK, 1000.0))
            m ^= M3.Manifold.cube(size).translate((-R_WORK - C.X_TIP[1], -R_WORK, -500.0))
            if m.is_empty():
                continue
        b = m.bounding_box()
        # nearest the part can come to the spindle axis with the tip inside the X travel; the disc turns
        near = r + C.X_TIP[0] - turning_radius(m, r) if group == "turret_disc" else min(reach(m.project(), x) for x in np.linspace(*C.X_TIP, 41))
        if near > R_WORK:
            continue
        faces = np.unique(np.round(np.array(m.to_mesh().vert_properties)[:, 2], 3))
        cuts = [b[2]]
        for z in (*faces, b[5]):                        # slabs end on faces of the part, thin ones joined
            if z - cuts[-1] >= SLAB or z == b[5]:
                cuts.append(float(z))
        slabs = []
        for z0, z1 in zip(cuts, cuts[1:]):
            q = m.trim_by_plane((0, 0, 1), z0).trim_by_plane((0, 0, -1), -z1).project()
            if q.is_empty():
                continue
            q = M3.CrossSection([p for p in q.to_polygons() if area(p) > 0])
            if slabs and (slabs[-1][2] + q).area() - (slabs[-1][2] ^ q).area() < 100 * FIT:
                slabs[-1] = (slabs[-1][0], z1, slabs[-1][2] + q)
            else:
                slabs.append((z0, z1, q))
        out.append({"part": f"{group}/{part}", "turns": group == "turret_disc",
                    "slabs": [{"z": [round(z0, 2), round(z1, 2)], "outlines": [np.round(p, 2).tolist() for p in q.simplify(FIT).to_polygons()]} for z0, z1, q in slabs]})
    return out


def area(p):
    return float((p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]).sum()) / 2


def turning_radius(m, r):
    return float(np.linalg.norm(np.array(m.to_mesh().vert_properties)[:, :2] - (r, 0), axis=1).max())


def reach(section, x):
    """Distance of a section, moved by x, from the spindle axis."""
    best = np.inf
    for p in section.to_polygons():
        a = p + (x, 0)
        e = np.roll(a, -1, 0) - a
        t = np.clip(-(a * e).sum(1) / np.maximum((e * e).sum(1), 1e-12), 0, 1)
        best = min(best, float(np.linalg.norm(a + t[:, None] * e, axis=1).min()))
    return best


def main(argv):
    folder = Path(argv[0])
    at = {pose: placed(pose) for pose in AT}
    if bad := check_groups(at):
        raise SystemExit("\n".join(f"{n} does not move with {g} ({p}: {d})" for n, g, p, d in bad))
    z0, xt, jaws = C.M.plane("cut"), AT["cut"], C.JAWS
    zero = {STILL: (0, 0, -jaws), Z: (0, 0, -z0), XZ: (-xt, 0, -z0)}
    r = T.P["tip_r"]                                       # index axis from the tip
    turn = 45.0 * T.STATIONS.index(C.AT_WORK["cut"])        # the disc goes back until station 1 is at the work
    scene = {n: (p, A) for n, p, A, _ in E.scene("cut")}
    groups, exact = {}, {}
    for n, (m, color) in at["cut"].items():
        group, part = rule(n)
        if group == "bellows":
            continue
        P = mat(t=zero[MOVES.get(group, XZ)])
        if group.startswith("turret_"):
            P = compose(mat(rotz(turn), (r, 0, 0)), compose(mat(t=(-r, 0, 0)), P))
        q = m.transform(P)
        body, A = scene[n]
        A = P if A is None else compose(P, A)
        if part == "chuck_jaw":
            jaw = sorted(q.decompose(), key=lambda s: np.arctan2(*reversed(np.array(s.to_mesh().vert_properties)[:, :2].mean(0))) % (2 * np.pi))
            for k, s in enumerate(jaw):
                groups.setdefault((group, f"{part}_{k + 1}"), []).append((s, color))
                exact.setdefault((group, f"{part}_{k + 1}"), []).append((n, SP.jaw(Part(n, color=body.color), k), A))
        else:
            groups.setdefault((group, part), []).append((q, color))
            exact.setdefault((group, part), []).append((n, body, A))
    parts = []
    for (group, part), solids in groups.items():
        color = max(solids, key=lambda s: s[0].surface_area())[1]
        parts.append({"group": group, "part": part, "color": color, "volume": round(sum(s.volume() for s, _ in solids), 1)})
    bellows = []
    for n, part, axis, fixed, moving in (("bellows", "bellows_z", 2, "static", "carriage_z"), ("x_bellows", "bellows_x", 0, "carriage_z", "cross_slide_x"),
                                          ("x_bellows_low", "bellows_x_low", 0, "cross_slide_x", "carriage_z")):
        m, color = at["cut"][n]
        # Z: the far end on the right wall, the near end on the saddle. X: the far end on the motor plate, the near end on the turret foot; the lower one the other way round. At pose zero:
        far, near = m.bounding_box()[3 + axis], m.bounding_box()[axis]
        P = mat(t=[-far if k == axis else zero[Z][k] if axis == 0 else 0 for k in range(3)])
        body, A = scene[n]
        exact["bellows", part] = [(n, body, P if A is None else compose(P, A))]
        bellows.append({"part": part, "axis": "xyz"[axis], "color": color, "length": round(far - near, 3),
                        "far_in": fixed, "far_at": round(far + zero[STILL if axis == 2 else MOVES.get(fixed, XZ)][axis], 3), "near_in": moving, "near_at": round(near + zero[Z if axis == 2 else MOVES.get(moving, XZ)][axis], 3)})
    for g in {g for g, _ in exact}:
        shutil.rmtree(folder / g, ignore_errors=True)
    with ThreadPoolExecutor(4) as ex:
        count = dict(zip(exact, ex.map(lambda e: step(folder / e[0][0] / f"{e[0][1]}.step", e[1]), exact.items())))
    for p in parts:
        p["solids"] = count[p["group"], p["part"]]
    jaw = [np.array(s.to_mesh().vert_properties)[:, :2] for (g, p), q in sorted(groups.items()) if p.startswith("chuck_jaw") for s, _ in q]
    grip = min(float((v @ (c := v.mean(0) / np.linalg.norm(v.mean(0)))).min()) for v in jaw)
    manifest = {
        "about": "Intui lathe, written by IntuiLATHE mechanics/design/sim_model.py. Do not edit.",
        "frame": "ISO 841, mm: z = 0 front of the chuck jaws, +Z to the tailstock, +X away from the spindle axis to the turret, +Y out of the bed; slides at pose zero, tool tip on x = 0, z = 0",
        "groups": {"static": "stands still", "lid": "stands still, shut", "spindle": "turns about Z", "tailstock": "stands still, parked", "carriage_z": "moves in Z", "cross_slide_x": "moves in X and Z",
                   "turret_disc": "as cross_slide_x and turns about the index axis", "turret_tools": "as turret_disc, one file per station", "bellows": "stretched, see there: the files have the length given, the far end at 0"},
        "volume": f"mm3, sum over the bodies of a part, measured on meshes with a chord of {FINE} mm in the machine room and {COARSE} mm outside",
        "travel": {"x": list(C.X_TIP), "z": [round(z - jaws, 3) for z in C.Z_RANGE]},
        "turret": {"index_axis_x": r, "stations": T.STATIONS, "station_deg": -45.0, "lift_z": -T.P["lift"]},
        "jaw_grip_radius": round(grip, 3),
        "slope_deg": C.SLANT_DEG,
        "clearance": clearance(groups, r),
        "parts": sorted(parts, key=lambda p: (p["group"], p["part"])),
        "bellows": bellows,
        "contacts": [{"a": a, "b": b, "why": w} for a, b, w in CONTACTS],
        "running_gaps": [{"a": a, "b": b, "gap": g, "why": w} for a, b, g, w in RUNNING_GAPS],
    }
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")
    print(len(exact), "files,", sum(count.values()), "solids,", round(sum(f.stat().st_size for f in folder.glob("*/*.step")) / 1e6, 1), "MB")


if __name__ == "__main__":
    main(sys.argv[1:])
