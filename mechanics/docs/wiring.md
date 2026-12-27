# Wiring and boards: how the lathe is to be wired

Asked by the owner on 2026-12-27: wiring that is quick on tens of thousands of machines, no cables fished through small holes, and a clear place for every board. This page is the plan. The model still shows the way before (`design/cables.py`, three bays joined by pipes); it follows in the issue "Rear cable channel and electronics unit in the model".

![Minutes before and after](../design/wiring.png)

| | before (PR 240) | after |
|---|---|---|
| hand work at the machine | 172 min | 9 min |
| hand work on a bench | 0 | 9 min |
| ends of wires made by hand (terminal, crimp, solder), steps | 122 | 0 |
| cables put through a pipe or a wall, times | 50 | 5 |
| work at the maker of the cables, on machines | 0 | 25 min |

Every number is **calculated** from the times of Boothroyd and Dewhurst for each step (`params/wiring.yaml`, `python3 -m design.wiring`). Nothing is timed. Two of the source's numbers are garbled on the slides we could read; they are marked. Walking, looking for parts and testing are not in it, so a real line takes longer on both sides.

Most of the gain, about 139 of the 172 minutes, is the ends of the wires. Finished cables take it away, but only an open way allows them: a plug does not go through a pipe that is as wide as the cable. So the open channel comes first.

## Rules

1. **A cable is laid in, never drawn through.** Every way is a groove that is open to the back or to the side and is closed by a cover at the end.
2. **Covers carry nothing electric.** No cable goes to a cover, so taking one off never pulls a plug.
3. **Every cable is bought finished, with a plug at both ends.** At the machine nobody strips, crimps, solders or screws a bare wire.
4. **Everything with mains or a board is one unit**, wired and tested on a bench before it meets the machine.
5. **No two plugs that can be swapped are alike** (number of ways, or key).

## Ways

| way | cables | how it is laid |
|---|---|---|
| rear channel, about 25 mm deep, behind the back wall, under **one** cover in place of three doors | all | open to the back; replaces the five pipes through the cross plates |
| over the rear fold of the bed | both cable chains, screen | laid over the edge from behind |
| behind the left cover, around the rear corner | Z motor, spindle motor, spindle encoder | open while the left cover is off |
| one straight pipe through the sand, 16 mm inside | pump, latch and sensor of the lid | the only pipe that is left; its two cables have a plug that is smaller than 16 mm at one end |

## Boards

| board | size, layers | place | takes in |
|---|---|---|---|
| main board | 160 x 110 mm, 4 | lid of the bay control: plugs outside, Raspberry Pi 5 and Mesa 7C81 inside | interface board, lathe board of the scanner, 5 V supply, USB to RS485 |
| mains board | 160 x 55 mm, 2 | below the spindle drive | inlet with filter, fuses, both contactors as relays with mirror contact |
| drive plug board, 3 pieces | 50 x 25 mm, 2 | on plug CN1 of each drive | the soldered 44-way plug; a flat cable of 16 wires is pressed on |
| turret board | 50 x 40 mm, 4 | behind the shaft of the turret | eight Hall sensors, stepper driver, RS485; the bought driver and one cable fall away |
| scanner, 3 boards | unchanged | in the scanner | see IntuiSCAN |

Sizes are **chosen**, no board is laid out yet.

Why these and no others:

- **On the main board** goes everything that has its cable end in the bay anyway and runs on 24 V or less. Each board saved there saves a cable with two plugs.
- **Mains gets a board of its own.** Mains and signals on one board need wide gaps and a tested barrier, and a fault in the mains part would cost the dear board. IEC 60204-1 asks for the separation of circuits (clause **unverified**).
- **A sub-board where many wires would travel far to do little.** The turret needs 12 wires through a moving chain today; with its own board it needs 4 (24 V and RS485). The plug board of a drive turns 44 solder cups into one flat cable.
- **The scanner keeps its own boards.** Its signals are too fast and too small for the chain, and it is built and set on its own bench.
- **The spindle drive and the two axis drives stay bought.** Own power stages would save parts at tens of thousands of machines, but need their own safety and EMC tests. Filed as an idea.
- **The 24 V supply stays bought** (Mean Well LRS-100-24): one that is soldered to a board costs more than the three plugs it saves.

## Relays in place of the contactors

Panasonic AHES4192: 2 closing contacts and 1 opening, 40 A. The opening contact stays 0.5 mm open when a closing one is welded (EN 60947-4-1, mirror contact, **read** in the data sheet of the maker), which is what the check of the stop chain needs (docs/safety.md). Two in series as before. To be settled before it replaces the contactors: inrush of the three drives, and the relay's own proof as a safety part.

## Open

Board schematics and layouts, plugs by type and maker, one timed trial with a mock-up of the rear wall.
