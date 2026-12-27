"""Photo-like pictures of the lathe: export with this repo's Python, render with Blender's (pip install bpy, own environment).

python3 -m design.photo export closed        writes out/photo_closed.obj and .json (body colours)
python3 -m design.photo mesh lock           the same without solidcraft-cli, small round parts missing
<blender python> design/photo.py closed      writes design/photo_closed.png
Paint, steel and light are only for looks; the shapes are the CAD bodies.
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VIEWS = {"closed": {}, "packed": {"folded": True}, "transport": {"folded": True, "open_deg": 78.0, "hide": ("display_case", "display_bezel", "display_glass", "wall_right", "end_cover", "seal_wall1", "reveal1", "gas_springs", "gas_feet", "gas_foot_pins")}, "back": {}, "open": {"open_deg": 78.0}, "tailstock": {"open_deg": 78.0, "hide": ("display_case", "display_bezel", "display_glass", "display_arm", "display_joints", "hand_wheel", "wheel_knob", "axis_switch", "stop_button", "wall_right", "end_cover", "seal_wall1", "reveal1")}, "mounts": {"hide": ("lid", "window", "window_frame", "lid_bar", "lid_posts", "lid_balls", "end_cover", "hand_wheel", "wheel_knob", "axis_switch", "dial_ring", "dial_face", "stop_button", "name_plate",
                               "wall_right", "bellows", "x_bellows", "x_lip", "x_lip_up", "turret_disc", "turret_body", "tool_1", "tool_2", "tool_3", "tool_4", "tool_5", "tool_6",
                               "tool_7", "tool_8", "scan_rx", "scan_tx", "scan_bridge", "scan_foot", "apron", "apron_lip", "fence", "gutter",
                               "chain_left", "chain_right", "chain_tray_left", "chain_tray_right", "chain_arm", "turret_foot", "plinth1", "reveal1", "back_sheet", "post_bracket", "hinge_fixed", "hinge_lid", "gas_springs", "gas_feet", "gas_foot_pins", "gas_ears", "gas_ear_pins", "cover_screws_lid", "cover_screws_still", "display_case", "display_bezel", "display_glass", "seal_wall1", "seal_wall0", "seal_hinge")},
         "lock": {"open_deg": 78.0, "hide": ("display_case", "display_bezel", "display_glass", "hand_wheel", "wheel_knob", "axis_switch", "stop_button", "dial_ring", "dial_face")},
         "drive": {"hide": ("drive_cover", "bar_shutter", "name_plate", "plinth0", "reveal0")}}
# pictures of docs/cables.md, exported with `mesh`: the electronics without the rear cover, and the cables with only the parts they join
VIEWS |= {"bays": {}, "cables": {}, "panel": {}, "right": {}, "battery": {"hide": ("drive_cover", "bar_shutter", "cover_filter", "name_plate", "plinth0", "reveal0", "back_sheet", "hinge_fixed", "hinge_lid", "lid", "lid_bar", "lid_posts", "lid_balls", "window", "window_frame", "seal_hinge", "gas_springs", "gas_ears", "gas_ear_pins", "cover_screws_still", "cover_screws_lid")}}
VIEWS |= {"left": {}}      # labels, shutter of the bar opening and lifting bars
VIEWS |= {f"stage{k}": {"open_deg": 78.0} for k in range(1, 9)}      # docs/assembly.md, bodies from design/assembly.py
PANEL = ("display_case", "display_bezel", "display_glass", "hand_wheel", "wheel_knob", "axis_switch", "stop_button", "dial_")
OPEN = ("back_cover", "bay_filter", "display_", "stop_button", "hand_wheel", "wheel_knob", "axis_switch", "dial_")
JOINED = ("cable_", "battery_box", "spindle_drive", "axis_drive", "turret_body", "power_supply", "main_board", "mains_board", "carrier", "mains_inlet", "z_motor", "x_motor", "spindle_motor", "encoder",
          "chain_left", "chain_right", "pump", "stop_button", "lid_lock", "lid_sensor", "scan_r", "scan_t", "scan_bridge", "scan_box")
# camera position and target in m, focal length in mm
CAMS = {"left": ((-1.75, -1.25, 0.80), (0.12, 0.05, 0.27), 72), "battery": ((-1.25, 1.35, 1.05), (0.02, 0.10, 0.33), 75), "right": ((2.35, -1.75, 0.95), (0.42, -0.02, 0.30), 70), "panel": ((0.52, -1.050, 0.773), (0.700, -0.130, 0.480), 70), "transport": ((0.62, -0.95, 0.80), (0.135, -0.02, 0.31), 95), "bays": ((0.08, 1.5, 0.75), (0.225, 0.17, 0.2), 56), "cables": ((-0.6, 1.75, 0.85), (0.17, 0.06, 0.27), 58), "closed": ((-1.05, -2.75, 1.15), (0.16, 0.02, 0.28), 58), "packed": ((-1.3, -2.75, 1.5), (0.17, 0.05, 0.36), 58), "back": ((1.75, 2.35, 1.2), (0.2, 0.05, 0.28), 58), "open": ((-0.62, -2.45, 1.6), (0.19, 0.02, 0.4), 56), "mounts": ((1.05, -1.0, 1.35), (0.27, 0.05, 0.25), 58), "tailstock": ((0.78, -0.95, 0.88), (0.335, -0.02, 0.27), 62), "lock": ((-0.3, -2.0, 0.42), (0.4, 0.0, 0.42), 66), "drive": ((-1.95, -1.9, 1.0), (-0.02, 0.05, 0.22), 62)}


CAMS |= {f"stage{k}": ((-0.8, 2.3, 1.45), (0.2, 0.06, 0.28), 58) if k == 7 else CAMS["open"] for k in range(1, 9)}


def shown(view):
    """Bodies of a view."""
    from design import enclosure as E, handling, packing
    parts = E.scene({"tailstock": "tailstock", "packed": "packed", "transport": "packed"}.get(view, "cut"), **VIEWS[view])
    if view.startswith("stage"):
        from design import assembly
        parts = [p for p in parts if 0 < assembly.stage(p[0]) <= int(view[5:])]
    if view == "mounts":
        parts = [p for p in parts if p[3] not in ("turret", "scanner", "tailstock")]
    if view == "packed":
        parts += [*packing.cushions(), packing.pallet()]
    if view == "left":
        parts += handling.bars()
    if view in ("bays", "cables"):
        parts = [p for p in parts if (p[0].startswith(JOINED) if view == "cables" else not p[0].startswith(OPEN))]
    if view == "panel":
        parts = [p for p in parts if p[0].startswith(PANEL)]
    return parts


def export(view):
    from intuilathe.scene import OUT, scene_cmds
    from intuilathe.sclib import run_script
    OUT.mkdir(exist_ok=True)
    parts = shown(view)
    run_script(scene_cmds(parts, 45.0), str(OUT / f"photo_{view}_cad.json"), outs=[str(OUT / f"photo_{view}.obj")], extra=("--chord", "0.05", "--flat-faces", "compact"))
    describe(view, parts)


def describe(view, parts):
    """Colours, bench height, name plate and dial of a view, for the pictures."""
    from design import enclosure as E, labels, packing
    from intuilathe.scene import OUT, rot_to_world
    h, (u0, u1), (z0, z1) = E.HF - 1.8, E.PLATE["u"], E.PLATE["z"]
    foot, head = E.turned([(h, u0), (h, u1)], VIEWS[view].get("open_deg", 0.0))
    rise = E.Q.BENCH / E.R2                                              # bench frame -> picture frame
    plate = {"z": (z0 + z1) / 2, "foot": (foot[0], foot[1] + rise), "head": (head[0], head[1] + rise)}
    on, turn = {p[0] for p in parts}, rot_to_world(45.0)
    stuck = {n: [[float(sum(a * b for a, b in zip(row, q))) for row in turn[:3]] for q in c] for n, c in labels.corners(VIEWS[view].get("open_deg", 0.0)).items() if labels.LABELS[n][0] in on}
    (OUT / f"photo_{view}.json").write_text(json.dumps({
        "colors": {p[0].split(".")[0]: p[1].color for p in parts}, "bench": E.Q.BENCH / E.R2 - 18 - (packing.PALLET[2] + packing.LIFT if view == "packed" else 0),
        "dial_z": E.Z[0] - E.TW - E.GAP - E.CAP_L / 2, "plate": plate, "labels": stuck, "slope_y": (E.SLOPE + E.Q.BENCH / E.R2) / E.R2}))


def export_mesh(view):
    """The same, much faster: every body meshed by itself, most of them with manifold3d, balls, springs and turned rings with SolidCraft."""
    import manifold3d as m3
    import numpy as np

    from design import enclosure as E, fit
    from design.flat import solid
    from intuilathe.scene import OUT, rot_to_world
    OUT.mkdir(exist_ok=True)
    R, n, lines, parts, shapes, odd = np.asarray(rot_to_world(45.0)), 1, [], shown(view), {}, []
    for part in parts:
        try:
            shapes[part[0]] = solid(part[1], 128)
        except (ValueError, m3.ManifoldError):
            odd.append(part)
    shapes |= fit.meshes(odd)
    for name, _, A, _ in parts:
        s = shapes[name]
        if A is not None:
            s = s.transform(np.asarray(A)[:3])
        q = s.to_mesh()
        v, t = np.asarray(q.vert_properties)[:, :3] @ R[:3, :3].T, np.asarray(q.tri_verts) + n
        lines += [f"o {name}", *("v %.4f %.4f %.4f" % tuple(p) for p in v), *("f %d %d %d" % tuple(f) for f in t)]
        n += len(v)
    (OUT / f"photo_{view}.obj").write_text("\n".join(lines) + "\n")
    describe(view, parts)


PAINT = ("back_cover", "display_case", "lid", "tub_front", "drive_cover", "end_cover", "back_sheet", "post_bracket")
BRIGHT = ("lid_bar", "lid_posts", "tub_posts", "tub_bar", "steel_line", "hand_wheel", "dial_ring", "name_plate", "zrail", "xrail", "z_screw", "x_screw", "ts_quill", "ts_rail", "ts_sleeve", "ts_centre", "ts_cup", "ts_thrust_ring", "z_nut", "x_nut", "chuck", "turret_disc", "spindle_shaft", "pulley", "tool", "work", "master_land")
# finishes in the picture instead of the group colours of the CAD
FINISH = [("z_nut_block", "#4f6d8a"), ("x_nut_block", "#4f6d8a"), ("z_nut", "#c7a04a"), ("x_nut", "#c7a04a")] + [(k, "#64745a") for k in PAINT] + [("scan_bridge", "#3a4046"), ("scan_foot", "#3a4046"), ("scan_cable_arm", "#b4babf"), ("scan", "#2c3136"), ("transport_bar", "#c8202a"), ("tool", "#b9bec3"), ("work", "#c9a35b"), ("master", "#d0d4d8"),
          ("apron", "#b4babf"), ("fence", "#b4babf"), ("gutter", "#b4babf"), ("x_lip", "#b4babf"), ("head_lid", "#b4babf"), ("chain_arm", "#b4babf"), ("lid_lock_plate", "#b4babf"), ("lid_lock", "#e8b820"), ("lid_key", "#c8202a"), ("lid_magnet", "#c8202a"), ("lid_sensor_foot", "#b4babf"), ("lid_sensor", "#23272a"), ("ts_plate", "#64745a"), ("ts_jaw", "#64745a"), ("ts_rail_screws", "#23272a"), ("ts_scale", "#23272a"), ("ts_centre_nut", "#23272a"),
          ("spindle_drive", "#c9cbc6"), ("axis_drive", "#c9cbc6"), ("main_board", "#2f6b46"), ("mains_board", "#2f6b46"), ("power_supply", "#b4babf"), ("headstock", "#64745a"), ("cartridge", "#aab0b5"), ("bed_sheet", "#cfcdc2"), ("saddle", "#8d959c"), ("turret_body", "#64745a"), ("turret_foot", "#8d959c"), ("chuck", "#c4c9cd"), ("turret_disc", "#c4c9cd")]
GLOSS = ("display_bezel", "display_glass", "lid_balls", "tub_balls", "wheel_knob", "axis_switch", "stop_button")


def show_screen(bpy):
    """IntuiGUI on the touch screen: design/screen.png is the upper 1280 x 720 of docs/images/machine-page-ready.png of the IntuiGUI repository."""
    glass = next((o for o in bpy.context.scene.objects if o.name.startswith("display_glass")), None)
    if glass is None:
        return
    import numpy as np
    p = np.array([tuple(glass.matrix_world @ v.co) for v in glass.data.vertices])
    mid = (p.max(0) + p.min(0)) / 2
    right, up, n = np.linalg.svd(p - p.mean(0), full_matrices=False)[2]   # long side, short side, thickness of the glass
    right, up, n = right * np.sign(right[0]), up * np.sign(up[2]), n * -np.sign(n[1])
    w, h, d = (np.abs((p - mid) @ a).max() for a in (right, up, n))
    mesh = bpy.data.meshes.new("screen")
    mesh.from_pydata([tuple(mid + right * w * i + up * h * j + n * (d + 0.0002)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(0, 1, 2, 3)])
    for loop, uv in zip(mesh.uv_layers.new().data, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop.uv = uv
    m = bpy.data.materials.new("screen")
    m.use_nodes = True
    b, t = m.node_tree.nodes["Principled BSDF"], m.node_tree.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(str(ROOT / "design" / "screen.png"))
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (0.01, 0.01, 0.01, 1), 0.15
    b.inputs["Emission Strength"].default_value = 0.75
    m.node_tree.links.new(t.outputs["Color"], b.inputs["Emission Color"])
    mesh.materials.append(m)
    bpy.context.collection.objects.link(bpy.data.objects.new("screen", mesh))


def stick(bpy, name, corners):
    """A label of design/labels.py on its sheet, 0.3 mm above it so that the picture does not flicker."""
    from mathutils import Vector
    a, b, _, d = q = [Vector(p) / 1000 for p in corners]
    out = (b - a).cross(d - a).normalized() * 0.0003
    mesh = bpy.data.meshes.new(f"label_{name}")
    mesh.from_pydata([tuple(p + out) for p in q], [], [(0, 1, 2, 3)])
    for loop, uv in zip(mesh.uv_layers.new().data, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop.uv = uv
    m = bpy.data.materials.new(f"label_{name}")
    m.use_nodes = True
    s, t = m.node_tree.nodes["Principled BSDF"], m.node_tree.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(str(ROOT / "design" / "labels" / f"{name}.png"))
    s.inputs["Roughness"].default_value = 0.4
    m.node_tree.links.new(t.outputs["Color"], s.inputs["Base Color"])
    mesh.materials.append(m)
    bpy.context.collection.objects.link(bpy.data.objects.new(f"label_{name}", mesh))


def picture(view, samples=96, scale=100):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True)
    info = json.loads((ROOT / "out" / f"photo_{view}.json").read_text())
    bpy.ops.wm.obj_import(filepath=str(ROOT / "out" / f"photo_{view}.obj"), forward_axis="Y", up_axis="Z", global_scale=0.001)
    lin = lambda h: [(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))] + [1.0]

    def material(name, color, **k):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = color
        for key, v in k.items():
            b.inputs[key.replace("_", " ")].default_value = v
        return m, b

    for o in list(bpy.context.scene.objects):
        n = o.name.split(".")[0]
        c = max((k for k in info["colors"] if n == k or n.startswith(k + "_")), key=len, default=None)
        color = lin(next((v for k, v in FINISH if (n == k if k in PAINT else n.startswith(k))), info["colors"].get(c, "#888888")))
        if n == "scan_beam":
            o.hide_render = True
        if n == "window":
            m, _ = material(n, (0.93, 0.97, 0.97, 1), Roughness=0.02, IOR=1.2, Transmission_Weight=1.0)
        elif n in PAINT:                             # hammer finish
            m, b = material(n, color, Roughness=0.38, Coat_Weight=0.35, Coat_Roughness=0.15)
            t = m.node_tree
            v, u = t.nodes.new("ShaderNodeTexVoronoi"), t.nodes.new("ShaderNodeBump")
            g = t.nodes.new("ShaderNodeNewGeometry")
            v.inputs["Scale"].default_value, u.inputs["Strength"].default_value, u.inputs["Distance"].default_value = 260, 0.12, 0.0004
            t.links.new(g.outputs["Position"], v.inputs["Vector"]), t.links.new(v.outputs["Distance"], u.inputs["Height"]), t.links.new(u.outputs["Normal"], b.inputs["Normal"])
        elif n.startswith(BRIGHT):
            m, _ = material(n, color, Metallic=1.0, Roughness=0.22)
        elif n.startswith(GLOSS):
            m, _ = material(n, color, Roughness=0.12, Coat_Weight=1.0)
        else:
            m, _ = material(n, color, Roughness=0.5)
        o.data.materials.clear()
        o.data.materials.append(m)
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(28))
        o.select_set(False)

    def words(text, at, size, color, tilt):
        c = bpy.data.curves.new(text, "FONT")
        c.body, c.size, c.align_x, c.align_y, c.extrude = text, size, "CENTER", "CENTER", 0.0003
        c.space_character = 1.15
        o = bpy.data.objects.new(text, c)
        o.location, o.rotation_euler = at, (tilt, 0, 0)
        m, _ = material(text, color, Roughness=0.4)
        c.materials.append(m)
        bpy.context.collection.objects.link(o)
    show_screen(bpy)
    for n, c in info["labels"].items():
        stick(bpy, n, c)
    z0 = info["bench"] / 1000
    if view in ("closed", "open", "packed"):
        (h0, v0), (h1, v1) = info["plate"]["foot"], info["plate"]["head"]
        for text, at, size in (("INTUI", 0.64, 0.024), ("DREHMASCHINE", 0.2, 0.0085)):          # at: share of the plate height
            words(text, (info["plate"]["z"] / 1000, (h0 + at * (h1 - h0)) / 1000, (v0 + at * (v1 - v0)) / 1000), size, (0.01, 0.01, 0.01, 1), math.atan2(v1 - v0, h1 - h0))

    # scale and needle of the load dial, mm in the plane of the slope: a along z, b up the slope
    bpy.context.view_layer.update()
    k, X, Y, Z = math.sqrt(0.5), 0.048, info["slope_y"] / 1000 + 0.0052, info["dial_z"] / 1000
    for i in range(0):
        a = math.radians(225 - 27 * i)
        for r0, r1, wd in ((0.021, 0.027, 0.0012),) + (((0.0, 0.022, 0.0016),) if i == 2 else ()):
            bpy.ops.mesh.primitive_cube_add(size=1)
            o, m = bpy.context.object, (r0 + r1) / 2
            b = X + m * math.sin(a)
            o.location = (Z + m * math.cos(a), b * k - Y * k, b * k + Y * k)
            o.scale = (r1 - r0, wd, 0.0006)
            o.rotation_mode = "QUATERNION"
            from mathutils import Quaternion
            o.rotation_quaternion = Quaternion((1, 0, 0), math.radians(45)) @ Quaternion((0, 0, 1), a)
            o.data.materials.append(material("tick", (0.6, 0.03, 0.03, 1) if r0 == 0 else (0.01, 0.01, 0.01, 1), Roughness=0.4)[0])
    s = bpy.context.scene
    bpy.ops.mesh.primitive_plane_add(size=30, location=(0, 0, z0))
    fl = bpy.context.object
    fl.data.materials.append(material("floor", (0.62, 0.61, 0.58, 1), Roughness=0.55)[0])
    w = bpy.data.worlds.new("w")
    s.world = w
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.72, 0.76, 0.8, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.45

    def area(at, to, size, power):
        d = bpy.data.lights.new("a", "AREA")
        d.size, d.energy = size, power
        o = bpy.data.objects.new("a", d)
        o.location = at
        o.rotation_euler = (__import__("mathutils").Vector(to) - o.location).to_track_quat("-Z", "Y").to_euler()
        s.collection.objects.link(o)
    area((-1.8, -1.6, 2.6), (0, 0, 0.2), 1.4, 75)
    area((2.4, -1.2, 1.7), (0, 0, 0.2), 0.8, 30)
    area((0.3, 2.0, 2.3), (0, 0, 0.3), 1.8, 45)
    area((0.14, 0.2, z0 + 0.49), (0.14, -0.1, z0 + 0.1), 0.05, 5)
    pos, to, f = CAMS[view]
    c = bpy.data.cameras.new("c")
    c.lens = f
    o = bpy.data.objects.new("c", c)
    from mathutils import Vector
    o.location = Vector(pos) + Vector((0, 0, z0))
    o.rotation_euler = (Vector(to) + Vector((0, 0, z0)) - o.location).to_track_quat("-Z", "Y").to_euler()
    s.collection.objects.link(o)
    s.camera = o
    s.render.engine = "CYCLES"
    s.cycles.samples, s.cycles.use_denoising, s.cycles.use_adaptive_sampling = samples, True, True
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 1600, 1000, scale
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    s.view_settings.exposure = 0.0 if view == "mounts" else 0.35
    s.render.filepath = str(ROOT / "design" / f"photo_{view}.png")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    if sys.argv[1] == "export":
        export(sys.argv[2])
    elif sys.argv[1] == "mesh":
        export_mesh(sys.argv[2])
    else:
        picture(sys.argv[1], *map(int, sys.argv[2:]))
