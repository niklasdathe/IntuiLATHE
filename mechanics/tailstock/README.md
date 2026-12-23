# The movable tailstock

The tailstock slides by hand along its own rail, 250 mm, and is clamped with two levers. A knob pushes the centre into the work. No tools
needed. Data: [`params/tailstock.yaml`](../params/tailstock.yaml). Everything below is **calculated or checked in the model**; nothing is built or measured.

![In the lathe](../design/photo_tailstock.png)
![The tailstock](tailstock.png)
![Sizes](sizes.png)

## How to use it

1. Push the tailstock towards the work until the quill can reach it. Its weight lets it rest against the uphill flank of the rail.
2. Turn both levers tight.
3. Turn the knob until the bearing ring behind the body has moved 1.2 mm: the centre now pushes with about 800 N (0.55 mm: 400 N for thin work).
4. For the next part only turn the knob back, change the work, turn it in again. The body stays clamped.

Work from 63 to 200 mm in front of the jaws can be supported. Parked at the right end it leaves the turret and the scanner free.

## How it is built

![Cut open](section.png)
![Parts](apart.png)

| Part | Idea |
|---|---|
| Rail | dovetail of 45 deg, milled together with the seats of the Z rails, so both are parallel. Stands on 5 mm pads, so coolant runs through below it |
| Body | four laser-cut plates, 3 x 20 and 10 mm, glued and bolted. Its sliding seat is cast in resin on the rail |
| Clamp | loose jaw on the operator's side; the levers pull it under the flank and press the body down and against the same uphill flank every time |
| Sleeve | piece of honed cylinder tube 45 x 35, cast into the body on the test bar in the spindle. That sets the height and direction of the centre |
| Quill | chromed bar 35 mm. It lies on the two edges of a slot in the sleeve; two sprung brass plugs hold it there, so there is no play and no second clamp |
| Centre | runs in two angular contact bearings 7001 inside the quill. A bought live centre was not used: the slimmest one looked at (Morse 2, head 26 mm) stands 59 mm out |
| Knob | its bearing ring stands on 3 x 8 disc springs. They show the force and give way when the work gets warm and longer |

### Bought parts, drawn with their catalogue sizes

| Part | Size | Source |
|---|---|---|
| 2 x ball bearing 7001A, back to back | 12 x 28 x 8, 10 balls 4.762 mm, shoulders 17.1 and 22.9 | [NSK](https://www.nsk.com/my-en/engineering/7001aw-apn.html), [SKF 7001](https://im-tek.com/es/skf-7001-cd-p4ah); groove radius and open shoulder assumed |
| Snap ring | DIN 472 28 x 1.2, groove 29.4 x 1.3 | [table](https://www.aspenfasteners.com/content/pdf/Metric_DIN_472_spec.pdf) |
| Nut on the centre | ISO 8675 M12 x 1.5, 18 x 6; goes on before the bearings slide into the quill | [table](https://fasten.it/en/norms/norm/din_en_iso_8675) |
| 24 + 8 disc springs | 10 x 5.2 x 0.5 and 14 x 7.2 x 0.8, DIN EN 16983 | [SPIROL](https://uk.spirol.com/assets/files/dsc-disc-spring-design-guide-uk.pdf) |
| 2 clamping levers | Ganter GN 300.1-63-M8-32 | [table](https://reiman.pt/pub/media/technical_data/GANTER/datasheets/GN%20300.1.pdf); shape of the arm **unverified** |
| Screws | 7 x M6 x 40 and 3 x M8 x 60 ISO 4762, 3 x M5 x 25 ISO 7380-1 | standard sizes, **unverified** against the text |

Threads are drawn plain, as in ISO 6410-1. The seal behind the snap ring is a cut rubber disc, not a catalogue part.

## Results

| | Value | |
|---|---|---|
| Thrust set / at the work | 800 N / 468 to 1132 N | friction of the seat 332 N either way; needed in the heaviest cut the motor can do for a moment: 233 N |
| A 200 mm shaft gets 30 K warmer | +0.07 mm, +43 N | springs; a quill clamped solid would load the bearings with far more |
| Clamp, 100 N at each lever | slips at 2.5, tips at 1.7, turns at 2.6 times the load | friction 0.15 and hand force assumed |
| Torque at the knob | 2.9 Nm | the screw holds by itself |
| Quill on its seat | least contact force 39 N in `steel_rough` | the measured 1.5 mm peak cut would lift it, but the motor cannot do that cut |
| Centre bearings | 570 h in the heaviest cut at 3500 rpm | ISO 281, L10 |
| Mass that moves | about 5.8 kg | rail, bars and extra plates 5.3 kg |
| Tool T1 at the end of a 200 mm shaft | 5.0 mm room | `turret.reach` |
| Overlaps in the whole lathe | none | at both ends of the travel and parked (`design.fit`) |

### Stiffness, and what it needs from the bed

`python3 -m tailstock.bed`. The 5 mm sheet is soft where the tailstock stands, between the cross plates at z 274 and 530 (issue 103). Three small cross plates in front
of the bays and a 20 mm thread bar behind the rail make the bed there about 2.5 times as stiff across the spindle.

| Centre against the slides, N/µm in X / Y | bed only | whole tailstock |
|---|---|---|
| 200 mm shaft, without the extra plates | 2.9 / 7.7 | 2.0 / 4.0 |
| 200 mm shaft, with them | 7.3 / 13.6 | **3.3 / 5.2** |

Without a tailstock the end of a 25 mm shaft, 200 mm long, gives way at 0.9 N/µm (chuck joint assumed). The bed is still the softest part (137 of 306 µm per kN in X), then bearings, body and rail, and
the centre. In a rough cut of 175 N radial force the centre moves about 53 µm, in a finishing cut of 50 N about 15 µm. **So a long shaft comes out slightly thicker at the tailstock
end**; the program has to take that out, or the last pass is repeated.

## Cost

About EUR 181 at 100 pieces, with rail and extra plates, without VAT and without 40 min of assembly (`python3 -m tailstock.cost`). The guess before was EUR 125. The body plates (47) and the rail (18)
are the largest parts. Minutes and nearly all prices are **assumed**, no quotes.

## Open

- **10 µm after every move (R18) is not shown.** The seat is made for it, but only a trial with a dial gauge can tell.
- The extra plates and bars are not in the scorecard and the mass of the body yet. Their flat patterns are in `design/flat/`.
- Chips on the rail must be wiped off before the tailstock is moved; there is no wiper.
- The control does not know where the tailstock stands. Collision checks need its position.
- The new plates divide the space for the sand; two holes in each let it through, filling is not tried.

`python3 -m tailstock.model` (pictures), `python3 -m tailstock.calc`, `python3 -m tailstock.bed`, `python3 -m tailstock.cost`
