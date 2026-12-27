# Cables and the electronics bays

Every cable of the lathe is drawn as a SolidCraft route, in the length and thickness it has. What each one is stands in
[`params/cables.yaml`](../params/cables.yaml), the list to order and cut from is [cables-list.md](cables-list.md). Nothing is built or measured.

![The open bays from behind](../design/photo_bays.png)
![Cables alone](../design/photo_cables.png)

## How the wiring is laid out

- **One open channel, 25 mm deep, runs behind the back wall** from end to end, under one rear cover. Every cable is laid into it from behind, with its plugs on. Why: [wiring.md](wiring.md).
- Cables that join two bays leave the one, hop over the wall between them in the channel and dip into the next. No pipe joins the bays any more.
- **Mains and motor cables hop at mid height, the signals low, chain and screen cables above the bays.** Eleven straps of hook and loop tape hold the bundles; they open by hand and are used again.
- The chain cables come over the rear fold of the bed through a notch in the back sheet. The screen cables leave the rear cover at its right edge and go around the corner outside.
- The rear cover carries nothing electric. The three fans sit on sheets on the back wall and blow through it; the mains inlet is screwed into the bay "power" and looks through it.
- Latch and sensor of the lid share one cable with six wires. The sensor's own cable plugs into it at the lid.

### One cable to the screen's controls

Stop button, hand wheel, axis switch and the 24 V of the screen share one cable of twelve wires: two for each contact of the stop button (4), 5 V, ground, A and B of the hand wheel (4), both
contacts of the axis switch (2), 24 V and 0 V (2). It has one plug on the main board. For tests with the interface board the wires go to its plugs J11 and J14 ([plugs](interface-board-plugs.md)).

The axis switch is a lever that stays left (X), upright (off) or right (Z), with a 12 mm thread and a rubber boot. A usual 22 mm switch with two contact blocks reaches about 45 mm behind
the panel, but the case has only 28 mm of room. The cable has no shield, because the board filters the slow pulses of the wheel (100 a turn).

### Battery boxes of the axis encoders

![Both battery boxes, left cover and back sheet taken off](../design/photo_battery.png)

X and Z keep their position with a battery while the drives have no power. The two battery wires go to the motor only, not to the drive. So each box sits near its motor:

- **X:** on the slide, under the shelf that holds the end of the left chain. Take off the back sheet to reach it. In the bay it would have needed six wires through the chain, and the cable there has four;
  the thicker cable with enough wires does not fit the chain beside the motor cable.
- **Z:** on the left wall behind the left cover, beside its cable.

Both are the maker's cable AS7-C-ENC076-BAT, cut behind the box and joined to the chain cable (X) or the kit cable (Z). For Z the cable is also cut in front of the box, drawn through the wall
and joined again, because neither box nor motor plug passes the hole of 28 mm. The box is 54.5 x 27.5 mm, measured on the maker's drawing against the cable; its depth of 20 mm is assumed.
The battery may get 40 °C warm at most (manual). Neither place has been measured.

### Bus or single wires

One bus is used: RS485, for settings and alarms of the three drives and for the sensor board of the turret. It runs inside the control cables and adds none.
Moving the axes over a bus (EtherCAT) was compared and not chosen: it would replace three control cables of 0.1 to 0.6 m, but not one motor, encoder or mains cable. It needs
other drives (a 400 W EtherCAT kit with brake was USD 275 at vxb.com, read 2026-12-26). Lid contacts, stop button, contactor coils and brake stay
single wires in any case, because the stop circuit has to work without software.

## Putting cables in and replacing one

What to open and which straps to undo stands for each cable in [cables-list.md](cables-list.md#replacing-a-cable).

1. Pull the mains plug and wait 10 minutes for the drives to discharge (manual).
2. Take off the rear cover, eight screws, and undo the straps named in the list. No cable hangs on the cover.
3. Unplug both ends, lift the cable out, lay the new one in, plug in, close the straps, and pull lightly at every plug.

Five places are closed: the holes in the left wall for both Z motor cables and the spindle encoder, and the two pipes for pump and lid. The plugs at the ends of the drives and of the main board have to pass them (their sizes are assumed), except that of the spindle encoder: its cable of 5 mm goes through a hole
of 9 mm and gets its plug afterwards. Cables in the chains come out sideways: the chain opens link by link.

**First assembly:** the wired carrier onto the back wall, cables of the motors at the left, both chains, lid and pump, then the short cables from bay to bay, the screen last. Then the straps, then the cover.

## How the routes are made

1. [`design/cables.py`](../design/cables.py) gives each cable a few points: plug, pipe, plug.
2. [`design/cable_router.py`](../design/cable_router.py) pulls all cables into place like strings of beads: clear of the solids, of each other and of the room that the cable chains sweep, with
   the bend each one asks for. [`design/harness.py`](../design/harness.py) first gives each cable its place in the bundles, so that they stay parallel. It takes one to three minutes and writes `design/cable_routes.json`. `on` goes on from the last result, names after it start again.
3. SolidCraft lays them as routes. `design.fit` compares them with every solid, `tests/test_cables.py` checks bends, pipes, distances, wires and the 24 V supply.

Rules: a cable that lies still bends as wide as its data sheet asks: 6 x its diameter for the shielded control cables, 4 x for the thin ones, 3 x for mains cable. Motor kits and spindle encoder
come without such a value; for them 3 x holds (DIN VDE 0298-3, unverified). One that moves in a chain as its maker says ([coolant and chains](../params/coolant.yaml)).
Inside the chains the cables are counted, not drawn. Cables may press on each other by up to 0.5 mm where they lie side by side.

## What the makers' own models and drawings changed

The models were only used to compare and are not in the repository. Read on 2026-12-25 at files.omc-stepperonline.com and in the A6-RS manual.

| Part | Found | Now |
|---|---|---|
| X motor with brake | its power plug stands 29.2 mm further from the rear end than drawn | corrected in `params/bought_parts.yaml` |
| Z motor and spindle motor | sizes agree; the spindle motor has round plugs with right-angle hoods | cables start there |
| Servo drives | plugs need about 36 mm in front of the axis drives and 34 mm beside the spindle drive; the doors left 21 and 28 | the channel behind the bays gives 25 mm more |
| Driver of the turret | 118.5 x 85.4 x 25.75 mm, was drawn 60 x 80 x 42 | gone since: a driver chip on the main board |
| 24 V supply | was a made-up box | Mean Well LRS-100-24, 129 x 97 x 30 mm, 108 W |
| Two contactors, mains inlet with filter | had no place at all | in the bay "power": contactors on the mains board, inlet above the spindle drive |
| Opening between the bays | one lay behind the spindle drive | no opening any more: cables go through the channel behind |
| X motor cable | four wires; the brake needs two more | 7 x 0.5 mm2 |
| Rails, blocks, screw bearings (HIWIN) | the maker's files need a login | not compared |

The routes themselves showed more: the straight way of the screen cables crossed the loop of the right cable chain, the lead of the Z motor's encoder had no room below the lip of the ramp, and
the two cables of the turret ran into their own moving loops. All are corrected.

The holes for the pipes between the bays are gone from the cross plates. That makes the bed no stiffer worth speaking of: 6.9 / 6.05 / 6.8 N/µm and 1.11 mm chatter-free depth (calculated, required 0.6 mm), before
6.9 / 6.0 / 6.8 and 1.11. The wide opening for air and motor cables between motor box and bay "control" stays; with a smaller one it would be 1.19 mm (issue 206).
## 24 V

At most 106 W of 108 W are needed at once (powers partly assumed). The pump stops while the turret turns. The controller must keep to that.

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
- Size of the main board's plugs, the inlet and several prices are assumed, see the tags in `params/cables.yaml`.
- The straps hold the cables together. The bases that hold the straps to the sheet are not drawn.
- Two solder plugs CN2 are needed only when an encoder cable is replaced; no source chosen yet.
- The left chain's motor cables are spliced to the motor kit's plugs on the slide; the splice box is not drawn.
