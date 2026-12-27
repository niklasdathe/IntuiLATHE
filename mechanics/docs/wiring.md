# Wiring and boards: how the lathe is wired

Asked by the owner on 2026-12-27: wiring that is quick on tens of thousands of machines, no cables fished through small holes, and a clear place for every board.
The model shows it since version 0.4.0 of [`params/cables.yaml`](../params/cables.yaml); routes, bends and pictures: [cables.md](cables.md). Nothing is built.

![The open back: one channel, cables from bay to bay, main board at the right](../design/photo_bays.png)

![Minutes before and after](../design/wiring.png)

| | before (PR 240) | after |
|---|---|---|
| hand work at the machine | 172 min | 17 min |
| hand work on a bench | 0 | 3 min |
| ends of wires made by hand (terminal, crimp, solder), steps | 122 | 0 |
| cables put through a pipe or a small hole, times | 50 | 5 |
| work at the maker of the cables, on machines | 0 | 36 min |

Every number is **calculated** from the times of Boothroyd and Dewhurst for each step (`params/wiring.yaml`, `python3 -m design.wiring`). Nothing is timed. Two of the source's numbers are garbled on the slides we could read; they are marked. Walking, looking for parts and testing are not in it, so a real line takes longer on both sides.

Most of the gain, about 139 of the 172 minutes, is the ends of the wires. Finished cables take it away, but only an open way allows them: a plug does not go through a pipe that is as wide as the cable. So the open channel comes first.

## Rules

1. **A cable is laid in, never drawn through.** Every way is a groove that is open to the back or to the side and is closed by a cover at the end.
2. **Covers carry nothing electric.** No cable goes to a cover, so taking one off never pulls a plug.
3. **Every cable is bought finished, with a plug at both ends.** At the machine nobody strips, crimps, solders or screws a bare wire.
4. **Main board, 24 V supply and their fan sit on one sheet, the carrier**, wired and tested on a bench before it meets the machine. The drives stay screwed into their bays: they are heavy, and lifting them on one large sheet saved no plug.
5. **No two plugs that can be swapped are alike** (number of ways, or key).

## Ways

| way | cables | how it is laid |
|---|---|---|
| rear channel, 25 mm deep, behind the back wall, under **one** cover in place of three doors | all | open to the back; cables hop from bay to bay, the five pipes through the cross plates are gone |
| over the rear fold of the bed, through a notch 138 mm wide in the back sheet | both cable chains | laid over the edge from behind |
| notch in the right edge of the rear cover, 28 mm high | screen: picture, touch, controls with 24 V | outside around the corner; the slot in the right wall is gone |
| motor box and air duct, about 75 x 120 mm wide | both motors and encoders from the left | laid through with their plugs on; the Z motor and the spindle encoder first pass a hole in the left wall |
| two pipes through the sand, 14 mm inside | pump; latch and sensor of the lid | the round M8 plug passes, so these cables are finished too |

## Boards

| board | size, layers | place | takes in |
|---|---|---|---|
| main board | 145 x 110 mm, 4 | on the back wall above the bay "control", on the carrier | own controller (RP2350B) and a plug-in Linux module, interface board, driver of the turret, lathe board of the scanner, 5 V, RS485 |
| mains board | 160 x 45 mm, 2 | below the spindle drive | fuses, both contactors, later as relays with mirror contact |
| drive plug board, 3 pieces | 50 x 25 mm, 2 | on plug CN1 of each drive | the soldered 44-way plug; a finished cable of 16 wires plugs in |
| sensor board of the turret | issue 197 | in the turret | eight Hall sensors |
| scanner, 3 boards | unchanged | in the scanner | see IntuiSCAN |

Sizes are **chosen**, no board is laid out yet. Issues: [main board](https://github.com/niklasdathe/IntuiLATHE/issues/250) and [own controller](https://github.com/niklasdathe/IntuiLATHE/issues/258), [mains board](https://github.com/niklasdathe/IntuiLATHE/issues/251), [plug boards](https://github.com/niklasdathe/IntuiLATHE/issues/252).

Why these and no others:

- **On the main board** goes everything that has its cable end at the back wall anyway and runs on 24 V or less. Each board saved there saves a cable with two plugs.
- **The controller is ours** (owner, 2026-12-27): an RP2350B makes the step pulses and reads the encoders, a plug-in module with a cheap Linux processor runs LinuxCNC and the screen. Whether LinuxCNC runs
  this way is **not proven** (issue 258). Mesa 7C81 and Raspberry Pi 5 are for tests only; the bay "control" keeps room for them.
- **A plug-in Linux module**, not a chip on the board: memory and processor need fine tracks and 6 to 8 layers on 55 x 40 mm only, and another module can follow when one is no longer made.
- **The driver of the turret sits on the main board**, not in the turret. Four wires for the motor and four for the sensors go through the chain either way, and a driver in the turret would be warm, small and oily.
- **Mains gets a board of its own.** Mains and signals on one board need wide gaps and a tested barrier, and a fault in the mains part would cost the dear board. IEC 60204-1 asks for the separation of circuits (clause **unverified**).
- **A sub-board where many wires would travel far to do little.** The plug board of a drive turns 44 solder cups into one finished cable.
- **The scanner keeps its own boards.** Its signals are too fast and too small for the chain, and it is built and set on its own bench.
- **The spindle drive and the two axis drives stay bought.** Own power stages would save parts at tens of thousands of machines, but need their own safety and EMC tests. Filed as an idea.
- **The 24 V supply stays bought** (Mean Well LRS-100-24): one that is soldered to a board costs more than the three plugs it saves.

## Relays in place of the contactors

Panasonic AHES4192: 2 closing contacts and 1 opening, 40 A. The opening contact stays 0.5 mm open when a closing one is welded (EN 60947-4-1, mirror contact, **read** in the data sheet of the maker), which is what the check of the stop chain needs (docs/safety.md). Two in series as before. To be settled before it replaces the contactors: inrush of the three drives, and the relay's own proof as a safety part.

## Open

Board schematics and layouts, plugs by type and maker, one timed trial with a mock-up of the rear wall (issue 253). The kit cables of the motors come 3 m long; at scale they are to be ordered in the length of the
[list](cables-list.md). The corner of the carrier where the cables leave the bay "control" needs a brush or foam strip, so that the fan draws its air through the motor box and not through that gap.
