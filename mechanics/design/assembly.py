"""Order of assembly: which body of the model comes in which stage, and a picture of each: docs/assembly.md

python3 -m design.assembly                    counts the bodies of each stage
python3 -m design.photo mesh stage3, then <blender python> design/photo.py stage3 32 45      picture of one stage, with all before it
python3 -m design.assembly figure             puts the eight pictures on one sheet, design/assembly.png

The order is a plan: nothing has been put together yet.
"""
from __future__ import annotations

import re
import sys

STAGES = [            # (title, bodies of the model), names before the first dot, cables with what follows it
    ("Body, glued and milled", r"bed_sheet|base|rib51_.*|ts_cross_.*|wall_(left|right)|rail_bar\d|screw_pad\d|head_bar|ts_bars|z_shoulder|motor_box_spindle|air_duct|bay_(control|axes|power)|conduit_.*|cable_(floor_|lid_|screen_)?pipe\d?|foot\d|sand_plug\d"),
    ("Z axis and saddle", r"zrail\d|zblock\d\d|z_(screw|nut|nut_block|fixed|float|lock_nut|shim\d|motor|motor_plate|coupling)|saddle|saddle_caps"),
    ("X axis", r"xrail\d|xblock\d\d|x_(shoulder|screw|nut|nut_block|fixed|float|float_bearing|lock_nut|motor|motor_bracket|motor_pulley|screw_pulley|belt|block_screws)|turret_foot"),
    ("Headstock, spindle and its drive", r"headstock|cartridge|front_cover|rear_cover|rear_cover_screws|cover_circlip|bearing_.*|lock_washer|spindle_(shaft|motor|belt|collar)|tail_spacer|end_ring|end_ring_screws|encoder.*|pulley_.*|motor_(plate|screws|nuts)|chuck.*|head_lid\d"),
    ("Turret, tools and tailstock", r"turret_(?!foot$|drive$|cable_).*|turret_foot_bolts|tool_.*|ts_(?!cross|bars).*"),
    ("Covers inside, coolant and scanner", r"ramp.*|motor_chute|chute|fence|gutter|rail_gutter|drip.*|sill_stops|z_guard|apron.*|x_(lip|lip_up|frame|motor_plate|belt_cover)|cable_shelf|chain_.*|bellows|x_bellows.*|scan_.*|coolant_.*|tank|chip_drawer|pump|filter|cover_screws_[xz]"),
    ("Electronics and cables", r"spindle_drive|axis_drive_.|turret_drive|power_supply|supply_5v|controller|interface_board|scanner_board|contactor_\d|battery_box_.|cable_.*|turret_cable_.*|strap_.*|edge_strip_.*"),
    ("Tub, lid, doors and screen", r"tub_.*|plinth\d|lid.*|window.*|hinge_.*|gas_.*|name_plate|seal_.*|back_sheet|bay_(door|fan|filter)_.*|cover_filter|drive_cover|end_cover|reveal\d|post_bracket|display_.*|hand_wheel|wheel_knob|axis_switch|dial_.*|stop_button(_cup)?|cover_screws_(still|lid)"),
]
NOT_PARTS = "work|scan_beam"


def stage(body):
    """Number of the stage a body comes in, from 1; the first that fits. 0: not part of the machine."""
    n = body.split(".")[0]
    if re.fullmatch(NOT_PARTS, n):
        return 0
    for k, (_, names) in enumerate(STAGES, 1):
        if re.fullmatch(names, n):
            return k
    raise KeyError(f"{body}: new in the scene, give it a stage in design/assembly.py")


def figure():
    from PIL import Image, ImageDraw, ImageFont
    from intuilathe.params import ROOT
    font = ImageFont.load_default(24)
    sheet = None
    for k, (title, _) in enumerate(STAGES):
        im = Image.open(ROOT / "design" / f"photo_stage{k + 1}.png").convert("RGB")
        w, h = im.size
        sheet = sheet or Image.new("RGB", (2 * w + 10, 4 * (h + 10)), "white")
        ImageDraw.Draw(im).text((16, 12), f"{k + 1}  {title}", fill="black", font=font)
        sheet.paste(im, ((k % 2) * (w + 10), (k // 2) * (h + 10)))
    sheet.save(ROOT / "design" / "assembly.png")


def main():
    from . import enclosure as E
    n = [stage(p[0]) for p in E.scene("cut")]
    for k, (title, _) in enumerate(STAGES, 1):
        print(k, title, n.count(k))


if __name__ == "__main__":
    figure() if sys.argv[1:] == ["figure"] else main()
