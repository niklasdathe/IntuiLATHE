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
Eight Hall sensors behind the shaft see a magnet on the disc side: which station, and seated or lifted.

![Lifted](section_lifted.png)
![Parts](apart.png)
![Without the housing](inside.png)
![Back, with the moving cables](turret_back.png)

## Results

| | Value | |
|---|---|---|
| Clamp force | 8000 N | needed: 2859 N rough turning, 6841 N at the measured 1.5 mm peak cut (1.17 times) |
| Drive | NEMA 17, 0.59 Nm, 120:1 | needs 0.38 Nm; 9400 N possible at friction 0.12, 7800 N at 0.16 |
| Tool change | 6.5 s next tool, 9.2 s seven on | ramps not counted, always turns the same way |
| Stiffness at the tool, X / Y / Z | 88 / 34 / 23 N/um | disc, seat and housing; outside tool |
| Stiffness of the seat | 291 radial, 582 axial N/um, 4.2e5 Nm/rad | used in the lathe model since issue 38 |
| Mass | 7.2 kg with tools | disc steel, housing aluminium |
| Overlaps | none | seven phases of a change, all tools in (`fit`) |
| Reach | 17 cuts of J1 to J4 clear by 2.5 mm or more, the 9 test cuts that [set the tools](../docs/tool-setting.md) by 4.6 mm | chuck, work and tailstock (`reach`) |
| Moving cables | 30.5 mm smallest bend | 30 allowed, over the whole X travel; a U that rolls over a shelf in front of the X motor |

## Limits

- T3 parts bars up to 28 mm in diameter.
- The disc of J4 (D100) must be drilled before it is faced: facing to the centre puts the boring bar next to T1 into the outside jaws. Its bore needs T7 set 36 mm out instead of 32.
- The tailstock centre has to stand 20 mm out of the quill, otherwise T1 meets the quill at the end of a shaft.
- The bottom corner of T1's head turns at radius 90.5; the lathe is checked with the swept ring of all tools (`design.fit`).
- No coolant nozzle yet, and no price quotes.

## Run

In `mechanics/`: `python -m turret.calc`, `python -m turret.solidfe` (stiffness), `python -m turret.model fit mass render`,
`python -m turret.reach`, `python -m turret.cables`. All but `calc` need SolidCraft's `solidcraft-cli`; the cables need 0.69 or later. `fit` and `reach` also need manifold3d.
