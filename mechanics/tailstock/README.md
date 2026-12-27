# The movable tailstock

The tailstock slides by hand along its own rail, 250 mm, and is clamped with two levers. A knob pushes the centre into the work. No tools
needed. Data: [`params/tailstock.yaml`](../params/tailstock.yaml). Everything below is **calculated or checked in the model**; nothing is built or measured.

![In the lathe](../design/photo_tailstock.png)
![The tailstock](tailstock.png)
![Sizes](sizes.png)

## How to use it

1. Slide the tailstock to the number the program names, for example 244. The scale on the rail counts millimetres from the spindle nose; read it at the front of the head. Its weight lets it rest against the uphill flank of the rail.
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

## Room for turret and slide

![Before and after: a 6 mm shaft](../../docs/images/issues/tailstock_lug.png)

- **Thin shafts (issue 156).** The lugs behind the outside tools reached 80 mm from the axis of the turret, so they met the quill on shafts of 15 mm or less. They now have a round
  hollow of 37 mm where the quill passes. A 6 mm shaft can be turned and threaded up to its end: 1.3 mm to the quill, 0.3 mm between T1 and the point of the centre. Below 6 mm the tool meets
  the centre itself, and up to about 8 mm the tool cannot start 2 mm in front of the end. The hollow costs 3 % of the lathe's stiffness along the spindle (7.05 to 6.8 N/µm).
- **Not done, a longer centre.** 34 mm instead of 20 would also clear the lugs, but tailstock parts without bed, glue and body would give way twice as much (215 instead of 100 µm/kN) and
  the quill would lift off its seat in `steel_rough` (-43 N instead of 39 N).
- **Long drilled work (issue 152).** The lip that ran into the column is gone since the X slide has bellows on both sides; its frame passes the column by 3.5 mm. With the tailstock
  parked the tool plane now reaches 305 mm with a drill on the axis (it was 280), then the rear end of the turret meets the quill. The coolant tube behind the turret had to be led higher for it: it would have met the head at 288. That is enough to centre-drill work that ends 200 mm in front of the jaws.
  Longer tools are limited sooner: with the 79 mm of the drill 10.2, work may end about 139 mm in front of the jaws.

![A 200 mm shaft is centre-drilled, the tailstock parked; the coolant tube (red) passes above its head](../../docs/images/issues/tailstock_long_drill.png)

- **Scale (issue 153).** Lines every millimetre from 190 to 440 and a number every 10 mm, laser-engraved on top of the rail at the operator's edge. Each number stands in front of its line, so the head never covers it.

![The scale on the rail, head at 244](scale.png)

## Results

| | Value | |
|---|---|---|
| Thrust set / at the work | 800 N / 468 to 1132 N | friction of the seat 332 N either way; needed in the heaviest cut the motor can do for a moment: 233 N |
| A 200 mm shaft gets 30 K warmer | +0.07 mm, +43 N | springs; a quill clamped solid would load the bearings with far more |
| Clamp, 100 N at each lever | slips at 2.5, tips at 1.7, turns at 2.6 times the load | friction 0.15 and hand force assumed |
| Torque at the knob | 2.8 Nm | screw M12 x 1.75, holds by itself; 1.75 mm a turn |
| Quill on its seat | least contact force 39 N in `steel_rough` | the measured 1.5 mm peak cut would lift it, but the motor cannot do that cut |
| Centre bearings | 570 h in the heaviest cut at 3500 rpm | ISO 281, L10 |
| Mass that moves | about 5.8 kg | rail, bars and extra plates 5.3 kg |
| Tool T1 at the end of a 200 mm shaft | 5.0 mm room | `turret.reach` |
| Overlaps in the whole lathe | none | at both ends of the travel and parked (`design.fit`) |

### Stiffness, and what it needs from the bed

`python3 -m tailstock.bed`. The 5 mm sheet is soft where the tailstock stands, between the cross plates at z 274 and 530 (issue 103). Three small cross plates in front
of the bays and a 20 mm thread bar behind the rail make the bed there about three times as stiff across the spindle. The bed model now has the openings
of the plates and tabs against every bar; meshes of 14 to 8 mm scatter by up to 8 %.

| Centre against the slides, N/µm in X / Y | bed only | whole tailstock |
|---|---|---|
| 200 mm shaft, without the extra plates | 2.6 / 8.5 | 1.8 / 4.2 |
| 200 mm shaft, with them | 7.9 / 19.3 | **3.4 / 5.9** |

Without a tailstock the end of a 25 mm shaft, 200 mm long, gives way at 0.9 N/µm (chuck joint assumed). The bed is still the softest part (126 of 294 µm per kN in X), then bearings, body and rail, and
the centre. In a rough cut of 175 N radial force the centre moves about 53 µm, in a finishing cut of 50 N about 15 µm. **So a long shaft comes out slightly thicker at the tailstock
end**; the program has to take that out, or the last pass is repeated.

## Cost

About EUR 183 at 100 pieces, with rail and extra plates, without VAT and without 40 min of assembly (`python3 -m tailstock.cost`). The guess before was EUR 125. The body plates (47) and the rail (18)
are the largest parts. Minutes and nearly all prices are **assumed**, no quotes.

## Open

- **10 µm after every move (R18) is not shown.** The seat is made for it, but only a trial with a dial gauge can tell.
- Chips on the rail must be wiped off before the tailstock is moved; there is no wiper.
- The control does not know where the tailstock stands; the program names the number on the scale and the operator sets it.
- The new plates divide the space for the sand; two holes in each let it through, filling is not tried.

`python3 -m tailstock.model` (pictures), `python3 -m tailstock.calc`, `python3 -m tailstock.bed`, `python3 -m tailstock.cost`
