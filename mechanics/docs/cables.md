# Cables and the electronics bays

Every cable of the lathe is drawn as a SolidCraft route, in the length and thickness it has. What each one is stands in
[`params/cables.yaml`](../params/cables.yaml), the list to order and cut from is [cables-list.md](cables-list.md). Nothing is built or measured.

![The open bays from behind](../design/photo_bays.png)
![Cables alone](../design/photo_cables.png)

## How the routes are made

1. [`design/cables.py`](../design/cables.py) gives each cable a few points: plug, pipe, plug.
2. [`design/cable_router.py`](../design/cable_router.py) pulls all cables into place like strings of beads: clear of the solids, of each other and of the room that the cable chains sweep, with
   the bend each one asks for. It takes one to three minutes and writes `design/cable_routes.json`. `on` goes on from the last result, names after it start again.
3. SolidCraft lays them as routes. `design.fit` compares them with every solid, `tests/test_cables.py` checks bends, pipes, distances, wires and the 24 V supply.

Rules: a cable that lies still bends at 3 x its diameter or wider (DIN VDE 0298-3, unverified), one that moves in a chain as its maker says ([coolant and chains](../params/coolant.yaml)).
Inside the chains the cables are counted, not drawn. Cables may press on each other by up to 0.5 mm where they lie side by side.

## What the makers' own models and drawings changed

The models were only used to compare and are not in the repository. Read on 2026-12-25 at files.omc-stepperonline.com and in the A6-RS manual.

| Part | Found | Now |
|---|---|---|
| X motor with brake | its power plug stands 29.2 mm further from the rear end than drawn | corrected in `params/bought_parts.yaml` |
| Z motor and spindle motor | sizes agree; the spindle motor has round plugs with right-angle hoods | cables start there |
| Servo drives | plugs need about 36 mm in front of the axis drives and 34 mm beside the spindle drive; the doors left 21 and 28 | doors 15 mm deeper |
| Driver of the turret | 118.5 x 85.4 x 25.75 mm, was drawn 60 x 80 x 42 | control bay laid out again, 10 mm higher |
| 24 V supply | was a made-up box | Mean Well LRS-100-24, 129 x 97 x 30 mm, 108 W |
| Safety relay, two contactors, mains inlet with filter | had no place at all | in the bays "axes" and "power", inlet in the door |
| Opening between the bays | one lay behind the spindle drive | four pipes, power and signals apart |
| X motor cable | four wires; the brake needs two more | 7 x 0.5 mm2 |
| Rails, blocks, screw bearings (HIWIN) | the maker's files need a login | not compared |

The routes themselves showed more: the straight way of the screen cables crossed the loop of the right cable chain, the lead of the Z motor's encoder had no room below the lip of the ramp,
the two cables of the turret ran into their own moving loops,
and the hole for the screen cables was in the cutting file of the back sheet but not in the model. All four are corrected. The filling hole for the sand at the right end moved by 6 mm
to make room for the pipe of the screen cables.

The larger opening for air and motor cables between motor box and bay "control" makes the bed softer: 6.9 / 6.0 / 6.8 instead of 7.0 / 6.1 / 6.8 N/µm and 1.11 instead of 1.22 mm
chatter-free depth (calculated, required 0.6 mm). With the old opening it would be 1.19 mm (issue 206).

## 24 V

At most 100 W of 108 W are needed at once (powers partly assumed). The pump stops while the turret turns. The controller must keep to that.

## Tests and pictures by subsystem

| Subsystem | Test | Picture |
|---|---|---|
| Coolant | `tests/test_coolant.py` | [coolant.png](../design/coolant.png) |
| Chips | `tests/test_wet.py`, `tests/test_splash.py` | [flow.png](../design/flow.png) |
| Motion | `tests/test_motion.py`, `design.fit` | [motion.png](../design/motion.png) |
| Scanner with light path | `tests/test_lathe_fit.py`, `tests/test_scan_signals.py` | [scan_reach.png](../design/scan_reach.png) |
| Spindle with bar | `tests/test_spindle.py` | [spindle_section.png](../design/spindle_section.png) |
| Electronics | `tests/test_cables.py`, `tests/test_heat.py` | above, [heat.png](../design/heat.png) |

## Open

- Plugs are not drawn as bodies, only their room is kept. The plugs of the axis drives are measured on the manual's drawings.
- Size of the safety relay, inlet and several prices are assumed, see the tags in `params/cables.yaml`.
- Clips that hold the cables in the bays are not placed.
- The left chain's motor cables are spliced to the motor kit's plugs on the slide; the splice box is not drawn.
