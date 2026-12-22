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
box and 28 ml between the X blocks; lids, lips and the X bellows bring it to 5 to 8 ml. What is left is mostly behind the
upper edge of the saddle, where the rear wall of the enclosure has to shed the water. The rest sits in slits a few
millimetres wide and up to 40 mm deep between the turret pad and the small bellows; they need a seal or a drain. Splash, chips and slits under 2 mm are not covered.

## Simulation

![Simulation](simulation.png)

Parts we make cause 4.0 of the 12.4 µm the tool moves at 100 N. The assumed chuck joint alone causes 3.2.

## Collisions

`python3 -m intuilathe.scene design cut bore scan master tailstock`: no overlaps in all five positions,
except bodies that belong together (listed in `FIT_IGNORE`).

## Open

- R01, R02 and R04 are still missed; structure cost EUR 233 against 150.
- The turret was not checked while it turns.
- Bellows life with hot chips, wiper on the fence line, chip tray, enclosure and noise.
- Travel: tool plane Z 82 to 312, tool tip X -27 to 65 (radius).

`python3 -m intuilathe.scorecard design`, `python3 -m design.pour`, `python3 -m design.simulation`
