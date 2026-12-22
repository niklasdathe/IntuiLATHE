# Construction methods for the bed (2026-12-22)

Nine ways to build the slant bed, each under the **same** headstock, slides, turret, tailstock and
scanner ([`methods/machine.py`](../methods/machine.py)), so only the bed differs. Every bed is a shell
finite-element model condensed to the mounting points ([`intuilathe/shell.py`](../intuilathe/shell.py)).
All values are **calculated**; joint stiffness, shop rates and most prices are **assumed**. Nothing is measured.

![Beds](figures/methods_beds.png)
![Bed movement under a 100 N radial load pair at the tool](figures/methods_simulation.png)
![Stiffness, mass and cost](figures/methods_chart.png)

| Bed | k X / Y / Z at the tool, N/µm | Bed's share in X, µm/N | Bed kg | Chatter screen, mm | Bed EUR at 1 / 10 / 100 / 1000 |
|---|---|---|---|---|---|
| One bent sheet | 8.3 / 8.0 / 9.3 | 0.014 | 30 | 1.7 | 700 / 205 / 147 / 138 |
| Welded box | 8.5 / 7.9 / 10.5 | 0.012 | 36 | 1.9 | 745 / 239 / 175 / 164 |
| Cast concrete | 8.1 / 7.7 / 9.2 | 0.017 | 37 | 1.0 | 5180 / 653 / 185 / 134 |
| Cast aluminium | 7.5 / 7.3 / 8.6 | 0.022 | 20 | 1.9 | 4830 / 740 / 290 / 233 |
| One square tube | 7.0 / 7.6 / 9.8 | 0.032 | 34 | 1.3 | 535 / 180 / 132 / 123 |
| Welded tube frame | 6.9 / 7.4 / 9.2 | 0.034 | 32 | 1.8 | 835 / 267 / 199 / 188 |
| Bare plate | 6.3 / 6.0 / 5.3 | 0.042 | 39 | 0.6 | 510 / 183 / 135 / 126 |
| Aluminium profiles | 5.4 / 6.6 / 8.2 | 0.070 | 21 | 0.8 | 617 / 259 / 195 / 180 |
| One bent sheet, no web | 4.0 / 3.6 / 5.2 | 0.094 | 32 | 0.4 | 642 / 176 / 120 / 112 |

The headstock, casting to the test bar and inspection add EUR 85 at batch 100 to every bed, so the structure on the
bent sheet costs EUR 232 against the target of 150 (the owner accepted about 233 on 2026-12-22). The saddle (EUR 57) is a moving axis and is counted outside the structure.

The headstock is a box of four laser-cut plates. An open square tube was tried first and scored with a beam
model that hid its weakness: the shell model shows it racks sideways and leaves 2.4 N/µm at the tool (issue #10).

## Decision: one bent sheet

One 5 mm S235 sheet, 0.69 x 0.69 m, with two folds is mounting face, front leg and rear leg. Slotted in from below:
a 3 mm web from under the inner Z rail to the rear corner, a 2 mm base, and six 3 mm cross plates at the ends, under the
headstock plates and under the Z blocks. Tabs and slots locate everything. One milling set-up from the face side.

![The lathe on the bent sheet](../methods/sheet/machine.png)
![The nine pieces of the bed](../methods/sheet/apart.png)

- Within 3 % of the stiffest bed, 6 kg lighter and EUR 28 cheaper than the welded box. The box's rates are the same assumptions.
  It also gives the base, the legs and a closed cavity for sand, which the beam-type beds need extra parts for.
- The inner plates matter: a bare 8 mm sheet weighs the same and is half as stiff.
- **One square tube** is the fallback: EUR 15 cheaper, 15 % softer. Its top wall bends under the headstock.
- **Concrete** passes the sheet in cost at about 720 machines. One prototype costs about EUR 5200 because of the mould,
  and long-term shrinkage under the rails is not covered here.
- **Cast aluminium** is lightest and never cheapest up to 1000.
- **Aluminium profiles** are soft where the rails and headstock press on their thin walls. They are modelled as plain
  6 mm boxes of similar bending stiffness, so the slots are not resolved.

### Why two folds and not a closed profile

The first version folded web and base from the same sheet (four folds). Played through against a press brake, every fold
order ends with the sheet around the punch ([`methods/bending.py`](../methods/bending.py)). The open two-fold sheet with
loose inner plates can be folded, and it came out as stiff and 6 kg lighter.

![Fold play-through](figures/bending.png)

### Positions checked

No overlaps when turning, boring D90, scanning, reading the master ring and with the tailstock at the work.
The tools beside the active one were checked at rest, not while the turret turns.

![Scanning](../methods/sheet/scan.png)

## Not settled

- Punch, clamp and ram sizes in the fold check are typical values; a shop must confirm the second fold (45 deg between face and rear leg).
- The first mode that moves tool against work is 98 Hz.
- Structure and saddle own 0.038 µm/N against the 0.030 allowed (R04), and no bed reaches 11.5 N/µm (R01).
  The bent sheet itself owns 0.014 of 0.121 µm/N. A perfectly rigid structure and saddle would give 12 N/µm, so R01 also
  needs a stiffer chuck joint, spindle or X slide.
- Y stiffness on the bent sheet is 7.96 against 8 N/µm (R02).
- Scored in one pose, tool 40 mm from the jaws. Welds, folds and the headstock's bolted foot count as continuous, rail seats as 1e6 N/mm.
- Refining the mesh from 14 to 10 mm moved the bent sheet's stiffness by 1.3 % at most.
- Also tried and dropped: a turret on one sliding and turning bar (7.7 N/µm, but 64 kg and EUR 461 at 100).

## Sources for the beds

- Profile 160 x 80: Ix 361, Iy 1228 cm4, 13.5 kg/m ([item](https://product.item24.de/directlink/en/pro/26526)); price
  EUR 60.78/m excl. VAT ([Motedis](https://www.motedis.com/en/Aluminium-profile-80x160-UL-8N-I-type-slot-8-with-core), a similar light profile).
- High-strength concrete: E 40 to 55 GPa ([Industrial Monitor Direct](https://industrialmonitordirect.com/blogs/knowledgebase/epoxy-granite-vs-uhpfrc-for-heavy-duty-cnc-machine-base-construction)); 45 used. Price EUR 0.9/kg assumed.
- Aluminium sand castings over 10 kg USD 100 to 500 a piece, metal patterns USD 1000 to 5000
  ([Taural](https://tauralindia1.blogspot.com/2025/09/aluminium-sand-casting-costs-explained.html)); EUR 9/kg and EUR 3500 taken.
- Folding 5 mm: die opening 8 t, shortest flange about 4 t ([MachineMFG](https://www.machinemfg.com/air-bending-force-chart/)). Shortest flange here is 71 mm.
