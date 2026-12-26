# The tool turret

Eight stations for the [standard tool set](../tools/README.md), one of them free: four 12 x 12 mm slots for outside tools, four 20 mm bores for
bars and drills, alternating. One stepper motor turns and clamps it. Data: [`params/turret.yaml`](../params/turret.yaml).
Everything below is **calculated or checked in the model**. Nothing is built or measured.

![The turret](turret.png)
![Cut open, clamped](section.png)

## How a tool change works

1. The motor turns the worm wheel, which is the nut of the screw on the shaft. The disc spring relaxes and the disc lifts 2.8 mm out of its seat.
2. A dog on the wheel meets a stop on the shaft. Now the disc turns with the wheel.
3. The motor reverses. The V grooves catch it up to 6 degrees off and pull it into its station; two ball plungers and the seal keep it from turning back until then.

The seat is three hardened rollers (red) in a ring with 24 V grooves. Six lines of contact fix the disc without play and always in the same place.
After every power-up the control tightens once (14 motor turns, 2.7 s) before it allows a cut. The sensors see that the disc is seated, but not how hard it is
clamped, and the power may have failed while the spring was half relaxed. If the disc is clamped already, the motor just stalls; even with its whole holding
torque and the lowest friction that is 16.8 kN and 1600 MPa in the seat, less than the 1750 MPa when a 10 mm drill cuts steel. This needs no extra sensor.

Eight Hall sensors behind the shaft see a magnet on the disc side: which station, and seated or lifted.

![Lifted](section_lifted.png)
![Parts](apart.png)
![Without the housing](inside.png)
![Back, with the moving cables](turret_back.png)

## Keeping chips and coolant out

![The seal behind the disc, clamped and lifted](../../docs/images/issues/turret_seal.png)

- **Seat:** the neck of the disc overlaps the grooved ring by 12.4 mm, and by 9.6 mm while lifted. One O-ring (84 x 2, NBR 70) in the ring closes the 0.2 mm gap.
  It stays covered through the whole tool change. Its friction takes 34 N of the 8000 N clamp force when greased, 85 N when dry (**calculated**, friction assumed).
- Greased, it needs 1.5 Nm to turn, dry 3.8 Nm. The real ball plungers only give 1.2 Nm in a station, so they do **not** centre the disc by themselves
  (an earlier version assumed stronger ones and said they did). The disc stays where the motor left it and the V grooves centre it. Seal and plungers
  together keep it from turning back while the screw tightens.
- **Motor, belt and front foot bolts:** the cover now closes the open side of the belt pocket and the two holes above the front bolts.
- **Rear cover:** goes on after the turret is screwed down. Its slots slide over the bolt heads, so it needs no holes for the key.
- Edges of both covers get a bead of silicone that cures on the sheet, so they still come off. The ball plungers go in with thread sealant.
- **Grease:** EP grease with solid lubricant (NLGI 2) on the screw and in a third of the worm chamber, a thin film on seat and O-ring. Amount and interval are assumed;
  a test on the bench has to show them (issue 56). There is no grease nipple: the screw is reached by taking the rear cover off.

## Results

| | Value | |
|---|---|---|
| Clamp force | 8000 N | needed: 2969 N rough turning, 7106 N at the measured 1.5 mm peak cut (1.13 times) |
| Drive | NEMA 17, 0.59 Nm, 128:1 | needs 0.35 Nm; 10000 N possible at friction 0.12, 8300 N at 0.16 |
| Tool change | 7.0 s next tool, 9.9 s seven on | ramps not counted, always turns the same way |
| Stiffness at the tool, X / Y / Z | 43 / 23 / 17 N/um | with the outside tool T1; 112 / 43 / 31 without the tool itself. A lug on the disc backs the shank out to radius 80 (74 in the middle, where the quill of the tailstock passes), a wall beside it to 76 |
| Stiffness of the seat | 381 radial, 762 axial N/um, 4.9e5 Nm/rad | used in the lathe model since issue 38 |
| Mass | 8.1 kg with tools | disc steel, housing aluminium |
| Overlaps | none | seven phases of a change, all tools in (`fit`) |
| Path of the forces | closed | 34 pairs of parts meet within 0.3 mm when pushed along their load (`play`) |
| Reach | 17 cuts of J1 to J4 clear by 2.5 mm or more, the 20 swap parts by 1 mm or more (M2 and M2.5 outside 0.5 mm), 3 outside threads 5 mm from the jaws by 0.5 mm or more, the 9 test cuts that [set the tools](../docs/tool-setting.md) by 7.1 mm | chuck, work and tailstock (`reach`) |
| Moving cables | 30.5 mm smallest bend | 30 allowed, over the whole X travel; a U that rolls over a shelf in front of the X motor |

## What makes it stiffer

![Lugs behind the tools](../../docs/images/issues/turret_lugs.png)

Compared for issues 60 and 74, stiffness of the whole lathe at the tool along Z, **calculated**:

| Change | Gain along Z | Price of it | |
|---|---|---|---|
| Lug and wall behind the shank, out to radius 80 and 76 | 7 %, now about 4 % | 2 EUR | done, for the tools at three of the four slots; the lugs are hollowed out where the [quill of the tailstock](../tailstock/README.md#room-for-turret-and-slide) passes, which takes 3 % back |
| Rollers 14 instead of 10 mm long | 2.5 % | none | done; the seat is loaded less, 1750 instead of 2040 MPa at the worst |
| Steel or cast iron instead of aluminium for the housing | 2 to 4 % | 2.2 to 2.6 kg on the X slide, dearer milling | not done |
| Larger roller circle | not calculated | larger disc and housing; no room beside the X bellows | not done |

The wall beside the shank used to end at the head pocket, 53 mm from the axis, while the calculation held the shank out to 60. Along Y the tool was therefore softer than the old numbers said (79 instead of 59 µm/kN); now it is 20.
**The blade goes into station 1 only**: its head is deeper than its shank and it needs the room behind it for parting, so that slot has neither lug nor wall.

## Real bought parts

![The worm shaft cut open](drive.png)

Every bought part of the drive is drawn to the size its maker or a dealer states, with the source, in [`params/turret_parts.yaml`](../params/turret_parts.yaml).
Sizes marked unverified there come from memory of the standard. Data sheets were read by a program: check each drawing before ordering.

| Part | Type |
|---|---|
| Motor | StepperOnline 17HS19-2004S1 |
| Belt and pulleys | HTD 195-3M-09, 15 teeth with flanges, 48 teeth without. There is no stock wheel with 45 teeth, and 48 give 7 % more clamp force |
| Worm | KHK SW1.5-R1, pinned on a plain 8 mm bar |
| Worm bearings | 2 x 608-2Z. The thrust is 600 N while clamping, 0.44 of the static rating. If the motor stalls it is 1000 N, 0.73 of it, above the usual advice of 0.5 for pure axial load |
| Wheel | size of KHK BG1.5-40R1, face 12 mm, pressed on our own bronze hub against a flange that carries the clamp force into the thrust bearing |
| Bearings of the wheel | 61808-2RS, AXK 4060 between two AS 4060 |
| Rings | DIN 472 68 x 2.5 and 30 x 1.2 |
| Ball plungers | 2 x GN 615-M8-KS, 36 to 62 N |

The stall happens at most once per power-up. The bench test (issue 56) has to show that the bearing stands it; otherwise the motor gets less current for that move.

## Workshop drawings

![Drawing of the housing](drawings/housing.png)

Ten sheets for the nine machined parts, in [`drawings/`](drawings/) as PDF, picture and STEP. `python -m turret.drawings` makes them from the same solids as every other picture, so a
changed size changes the sheet. Fits after ISO 286, form and position after ISO 1101, the rest ISO 2768-mK. **The tolerances are our choice** and no workshop has looked at them yet.

- Tight where the seat needs it: faces of roller ring, grooved ring and housing floor flat within 0.01, the three rollers at the same height within 0.01.
- Loose where only the return counts: a groove may sit 0.02 off its place, because each station keeps its own tool offsets.
- The wheel is pressed on its hub with H7/s6, which holds 42 Nm at the least (**calculated**, friction 0.1); the stalled motor gives 30 Nm. The usual H7/r6 would have held 21.
- No sheet yet for the sheet metal parts, wedges and the worm shaft (a cut bar with one hole).

## Cost

EUR 354 per turret at 100 pieces, without VAT and without 45 minutes of assembly (**calculated** from prices read in shops and assumed machining
minutes, no quotes). With minutes 0.7 or 1.5 times as long it is EUR 310 or 429. The first drawing would have cost EUR 539.

![Cost part by part](cost.png)

What makes it cheaper, without changing the seat, the disc or the drive:

- **Worm pair:** a plain module 1.5 set with a bronze hub pressed in, instead of a catalogue wheel at USD 124. The set's steel wheel has no stated
  strength or centre distance, so one has to be bought and tested first.
- **Roller ring and grooved ring** start as laser-cut blanks instead of bar.
- **Rear cover** is folded sheet instead of milled aluminium; a standard snap ring holds the bearing seat.
- **Driver:** DM542TE instead of DM542T.

The disc (EUR 54) and the housing (EUR 42) are now the largest parts. Data: [`params/turret_cost.yaml`](../params/turret_cost.yaml), run `python -m turret.cost`.

## Limits

- T3 parts solid bars up to 28 mm in diameter. Thicker work is drilled first, as in J1, or grooved 14 mm deep and sawn; why no longer blade: [tools](../tools/README.md#why-there-is-no-longer-parting-blade).
- The disc of J4 (D100) must be drilled before it is faced: facing to the centre puts the boring bar next to T1 into the outside jaws. Its bore needs T7 set 36 mm out instead of 32.
- Outside threads work right up to the jaws since the drill chuck has the 28 mm nut (issue 81; the 34 mm one hit them). At M2 it passes the jaws by only 0.5 mm, at M8 by 2.4 mm.
  The jaws count as a ring of the chuck's full radius. For 1 mm of room at M2 and M2.5 the work stands 36 mm out. The neutral holder in T2 needs 16 mm. All other swap parts work at any length (`turret.reach`).
- No order of the stations avoids a drill chuck beside an outside tool: there are three for four slots. Beside T1 or T3, which go to the spindle axis, even the 28 mm chuck hits the jaws.
- The tailstock centre has to stand 20 mm out of the quill, otherwise T1 meets the quill at the end of a shaft.
- The bottom corner of T1's head turns at radius 90.5; the lathe is checked with the swept ring of all tools (`design.fit`).
- No coolant nozzle yet, and no price quotes.

## Run

In `mechanics/`: `python -m turret.calc`, `python -m turret.solidfe` (stiffness), `python -m turret.model fit exact play mass render`,
`python -m turret.reach`, `python -m turret.cables`. All but `calc` need SolidCraft's `solidcraft-cli`; the cables need 0.69 or later, `exact` 0.72 ([limits met](../docs/solidcraft-limits.md)). `fit` and `reach` also need manifold3d.
