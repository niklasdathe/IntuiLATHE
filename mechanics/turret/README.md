# The tool turret

Eight stations for the [standard tool set](../tools/README.md), one of them free: four 12 x 12 mm slots for outside tools, four 20 mm bores for
bars and drills, alternating. One stepper motor turns and clamps it. Data: [`params/turret.yaml`](../params/turret.yaml).
Everything below is **calculated or checked in the model**. Nothing is built or measured.

![The turret](turret.png)
![Cut open, clamped](section.png)

## How a tool change works

1. The motor turns the worm wheel, which is the nut of the screw on the shaft. The disc spring relaxes and the disc lifts 2.8 mm out of its seat.
2. A dog on the wheel meets a stop on the shaft. Now the disc turns with the wheel.
3. The motor reverses. Two ball plungers hold the disc in its station while the screw pulls it back into the seat.

The seat is three hardened rollers (red) in a ring with 24 V grooves. Six lines of contact fix the disc without play and always in the same place.
After every power-up the control tightens once (13 motor turns, 2.5 s) before it allows a cut. The sensors see that the disc is seated, but not how hard it is
clamped, and the power may have failed while the spring was half relaxed. If the disc is clamped already, the motor just stalls; even with its whole holding
torque and the lowest friction that is 15.7 kN and 1830 MPa in the seat, less than the 2040 MPa when a 10 mm drill cuts steel. This needs no extra sensor.

Eight Hall sensors behind the shaft see a magnet on the disc side: which station, and seated or lifted.

![Lifted](section_lifted.png)
![Parts](apart.png)
![Without the housing](inside.png)
![Back, with the moving cables](turret_back.png)

## Keeping chips and coolant out

![The seal behind the disc, clamped and lifted](../../docs/images/issues/turret_seal.png)

- **Seat:** the neck of the disc overlaps the grooved ring by 12.4 mm, and by 9.6 mm while lifted. One O-ring (84 x 2, NBR 70) in the ring closes the 0.2 mm gap.
  It stays covered through the whole tool change. Its friction takes 34 N of the 8000 N clamp force when greased, 85 N when dry (**calculated**, friction assumed).
- Greased, it needs 1.5 Nm to turn. The two ball plungers centre with 1.8 Nm, so they still pull the disc into its station. A dry ring needs 3.8 Nm: then
  the disc stays where the motor left it, and only the V grooves centre it. The grease in the seat is therefore part of the design.
- **Motor, belt and front foot bolts:** the cover now closes the open side of the belt pocket and the two holes above the front bolts.
- **Rear cover:** goes on after the turret is screwed down. Its slots slide over the bolt heads, so it needs no holes for the key.
- Edges of both covers get a bead of silicone that cures on the sheet, so they still come off. The ball plungers go in with thread sealant.
- **Grease:** EP grease with solid lubricant (NLGI 2) on the screw and in a third of the worm chamber, a thin film on seat and O-ring. Amount and interval are assumed;
  a test on the bench has to show them (issue 56). There is no grease nipple: the screw is reached by taking the rear cover off.

## Results

| | Value | |
|---|---|---|
| Clamp force | 8000 N | needed: 2859 N rough turning, 6841 N at the measured 1.5 mm peak cut (1.17 times) |
| Drive | NEMA 17, 0.59 Nm, 120:1 | needs 0.38 Nm; 9400 N possible at friction 0.12, 7800 N at 0.16 |
| Tool change | 6.5 s next tool, 9.2 s seven on | ramps not counted, always turns the same way |
| Stiffness at the tool, X / Y / Z | 36 / 12 / 13 N/um | with the outside tool T1; 89 / 36 / 23 without the tool itself. The rim of the disc backs the shank out to radius 72 |
| Stiffness of the seat | 291 radial, 582 axial N/um, 4.2e5 Nm/rad | used in the lathe model since issue 38 |
| Mass | 7.9 kg with tools | disc steel, housing aluminium |
| Overlaps | none | seven phases of a change, all tools in (`fit`) |
| Reach | 17 cuts of J1 to J4 clear by 2.5 mm or more, the 11 swap parts by 1.6 mm, the 9 test cuts that [set the tools](../docs/tool-setting.md) by 4.6 mm | chuck, work and tailstock (`reach`) |
| Moving cables | 30.5 mm smallest bend | 30 allowed, over the whole X travel; a U that rolls over a shelf in front of the X motor |

## Cost

EUR 353 per turret at 100 pieces, without VAT and without 45 minutes of assembly (**calculated** from prices read in shops and assumed machining
minutes, no quotes). With minutes 0.7 or 1.5 times as long it is EUR 309 or 427. The first drawing would have cost EUR 538.

![Cost part by part](cost.png)

What makes it cheaper, without changing the seat, the disc or the drive:

- **Worm pair:** a plain module 1.5 set with a bronze hub pressed in, instead of a catalogue wheel at USD 124. The set's steel wheel has no stated
  strength or centre distance, so one has to be bought and tested first.
- **Roller ring and grooved ring** start as laser-cut blanks instead of bar.
- **Rear cover** is folded sheet instead of milled aluminium; a round snap ring holds the bearing seat.
- **Driver:** DM542TE instead of DM542T.

The disc (EUR 51) and the housing (EUR 42) are now the largest parts. Data: [`params/turret_cost.yaml`](../params/turret_cost.yaml), run `python -m turret.cost`.

## Limits

- T3 parts solid bars up to 28 mm in diameter. Thicker work is drilled first, as in J1, or cut on the saw; a longer blade would be softer and reach into the chuck.
- The disc of J4 (D100) must be drilled before it is faced: facing to the centre puts the boring bar next to T1 into the outside jaws. Its bore needs T7 set 36 mm out instead of 32.
- Outside threads need the work far enough out of the jaws: with the M2 insert (T4) the drill chuck in the next station comes within 1.6 mm of the jaws at 35 mm. All other swap parts work at any length (`turret.reach`).
- The tailstock centre has to stand 20 mm out of the quill, otherwise T1 meets the quill at the end of a shaft.
- The bottom corner of T1's head turns at radius 90.5; the lathe is checked with the swept ring of all tools (`design.fit`).
- No coolant nozzle yet, and no price quotes.

## Run

In `mechanics/`: `python -m turret.calc`, `python -m turret.solidfe` (stiffness), `python -m turret.model fit mass render`,
`python -m turret.reach`, `python -m turret.cables`. All but `calc` need SolidCraft's `solidcraft-cli`; the cables need 0.69 or later. `fit` and `reach` also need manifold3d.
