# The lathe, version 2: bent sheet with chip covers (2026-12-22)

One 5 mm sheet with two folds, eight slotted inner plates and a four-plate headstock carry the machine. How the bed was
chosen: [construction-methods.md](../docs/construction-methods.md). All values are **calculated**; joint and chuck
stiffness, shop rates and most prices are **assumed**. Nothing is measured.

![Turning](cut_iso.png)
![Scanner at the master ring](master_iso.png)

## What changed against the comparison model

| | comparison model | version 2 |
|---|---|---|
| Z rails at X, mm | 62 and 212 | 92 and 226 |
| Stiffness at the tool X / Y / Z, N/µm | 8.3 / 8.0 / 9.3 | 8.0 / 7.5 / 9.3 |
| Structure at 100 pieces, EUR | 232 | 233 |

Both rails now sit uphill of the headstock. That costs 3 % radial stiffness and lets a plain sheet on the saddle slide past
the headstock, so the rails stay covered even with the scanner at the master ring.

## Covers

| Cover | Protects | How |
|---|---|---|
| Apron, 2 mm sheet on the saddle | Z rails and screw on the headstock side | slides beside the headstock; lip hangs behind the fence |
| Bellows, 263 mm open, 33 closed | Z rails and screw on the tailstock side | folds between saddle and end plate; ratio 8 to 1 assumed |
| Fence, 27 mm high on the bed | gap under saddle, apron and bellows | stops water running or bouncing uphill |
| Lips on the turret pad and small bellows (105 open, 13 closed) | X rails and screw | the lip covers 76 mm down the slope |
| Lids on the headstock | headstock box | water runs off both ends |

Covers add about EUR 66 at 100 pieces (assumed), counted outside the structure as the brief asks.

![Pour test](pour.png)

The pour test floods the model at the 45 deg tilt and reports what can not run off. It found 225 ml in the open headstock
box and 28 ml between the X blocks; lids, lips and the X bellows bring it to 5 to 9 ml. What is left is mostly behind the
upper edge of the saddle, where the rear wall of the enclosure has to shed the water. The rest sits in slits a few
millimetres wide and up to 40 mm deep between the turret pad and the small bellows; they need a seal or a drain. Splash, chips and slits under 2 mm are not covered.

## Simulation

![Simulation](simulation.png)

Parts we make cause 4.0 of the 12.4 µm the tool moves at 100 N. The assumed chuck joint alone causes 3.2.

## Collisions and turret swing

`python3 -m intuilathe.scene design cut chuck bore scan master tailstock swing swing_master`: no overlaps in all eight
positions, except bodies that belong together (listed in `FIT_IGNORE`).

![Turret swing](swing_iso.png)

The disc turns with the tool tip backed off to X 65 (radius). The yellow rings are the space the eight tools sweep. With the scanner
beam 90 mm ahead of the tool, drills longer than 62 mm hit the scanner. The beam now sits 125 mm ahead, which clears 90 mm
drills by 7 mm. The swing was checked at two saddle positions: scanner at the master ring and at the part.

## Cutting files

DXF files, part list and assembly order for shop quotes: [cut/README.md](cut/README.md).

## Enclosure, coolant pan and chip drawer

![Closed](enclosure_closed.png)
![Open](enclosure_open.png)

One folded pan under the whole machine is sump and spill tray; nothing passes through it. A chip drawer with a perforated floor hangs above the
coolant and pulls out to the front. Door and front half of the roof are one piece. Outside about 920 x 520 x 500 mm.

| | value | basis |
|---|---|---|
| Least gap to a moving part in eight positions | 14 mm | calculated from the CAD |
| Coolant at 25 mm depth, spare up to the rim | 11.8 l, 7.1 l | calculated |
| Chip drawer | 8.4 l | calculated |
| Pieces until the drawer is full, aluminium bush | 57 short, 29 mixed, 7 stringy chips | loose volume 5, 10, 40 times solid, assumed |
| Cost at 100 pieces | EUR 358 (allowance was 190) | assumed shop rates |

![Where it drains](flow.png)

The flow map shows where water and chips run over the CAD surfaces. Without the chute at the lower bed edge the run-off fell behind the
drawer; with it, all of it from under the work lands in the drawer. The area behind the rail covers drains into the pan.

## Open

- R01, R02 and R04 are still missed; structure cost EUR 233 was accepted by the owner on 2026-12-22 (limit now 235).
- Bellows life with hot chips, wiper on the fence line, noise, coolant pump curve, mist.
- Enclosure: window and door strength against a thrown jaw or part (ISO 23125) needs a specialist; no space reserved yet for the spindle motor.
- Travel: tool plane Z 82 to 312, tool tip X -27 to 65 (radius).

`python3 -m intuilathe.scorecard design`, `python3 -m design.pour`, `python3 -m design.simulation`,
`python3 -m design.enclosure --fit`, `python3 -m design.flow`
