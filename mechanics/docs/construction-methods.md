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
| One bent sheet | 7.2 / 7.1 / 9.4 | 0.013 | 36 | 2.8 | 722 / 224 / 163 / 153 |
| Welded box | 7.4 / 7.2 / 10.5 | 0.010 | 36 | 2.6 | 745 / 239 / 175 / 164 |
| Cast concrete | 7.0 / 7.0 / 9.2 | 0.017 | 37 | 1.7 | 5180 / 653 / 185 / 134 |
| Cast aluminium | 6.5 / 6.7 / 8.6 | 0.026 | 20 | 1.8 | 4830 / 740 / 290 / 233 |
| One square tube | 6.2 / 6.8 / 9.5 | 0.034 | 34 | 2.4 | 535 / 180 / 132 / 123 |
| Welded tube frame | 6.0 / 5.6 / 7.9 | 0.040 | 32 | 0.7 | 835 / 267 / 199 / 188 |
| Bare plate | 5.5 / 5.4 / 5.2 | 0.053 | 39 | 0.5 | 510 / 183 / 135 / 126 |
| Aluminium profiles | 4.9 / 5.5 / 7.5 | 0.075 | 21 | 0.6 | 617 / 259 / 195 / 180 |
| One bent sheet, no web | 4.2 / 3.5 / 6.0 | 0.095 | 42 | 0.5 | 716 / 214 / 152 / 142 |

The headstock tube, saddle, casting to the test bar and inspection add EUR 139 at batch 100 to every bed.

## Decision: one bent sheet

5 mm S235, about 1.13 x 0.69 m, four folds, one closing seam. In order along the sheet: web under the
inner Z rail, base, front leg, mounting face, rear leg. Six slotted 3 mm cross plates close the ends and stand
under the headstock and the Z blocks. One milling set-up from the face side.

![The lathe on the bent sheet](../methods/sheet/machine.png)
![Open end: the web is the start of the same sheet](../methods/sheet/inside.png)

- Second stiffest, and EUR 12 cheaper than the welded box, which is within the error of the assumed rates. It also gives
  the base, the legs and a closed cavity for sand, which the beam-type beds need extra parts for.
- The web matters: without it an 8 mm sheet is heavier and 42 % softer.
- **One square tube** is the fallback: EUR 31 cheaper, 13 % softer. Its top wall bends under the headstock.
- **Concrete** passes the sheet in cost at about 200 machines. One prototype costs about EUR 5200 because of the mould,
  and long-term shrinkage under the rails is not covered here.
- **Cast aluminium** is lightest and never cheapest up to 1000.
- **Aluminium profiles** are soft where the rails and headstock press on their thin walls. They are modelled as plain
  6 mm boxes of similar bending stiffness, so the slots are not resolved.

## Not settled

- The last fold closes the profile around the punch. A press-brake shop must confirm that it can be made.
- Structure and saddle own 0.052 µm/N against the 0.030 allowed (R04), and no bed reaches 11.5 N/µm (R01).
  The bent sheet itself owns only 0.013 of 0.139 µm/N; the rest is headstock, saddle and shared parts.
- Scored in one pose, tool 40 mm from the jaws. Welds and folds count as continuous, bolted joints as 1e6 N/mm.
- Refining the mesh from 14 to 10 mm moved the bent sheet's stiffness by 1.1 % at most.
- Also tried and dropped: a turret on one sliding and turning bar (7.7 N/µm, but 64 kg and EUR 461 at 100);
  headstock plates standing up through the sheet (EUR 10 dearer than the bolted headstock tube and softer in Z).

## Sources for the beds

- Profile 160 x 80: Ix 361, Iy 1228 cm4, 13.5 kg/m ([item](https://product.item24.de/directlink/en/pro/26526)); price
  EUR 60.78/m excl. VAT ([Motedis](https://www.motedis.com/en/Aluminium-profile-80x160-UL-8N-I-type-slot-8-with-core), a similar light profile).
- High-strength concrete: E 40 to 55 GPa ([Industrial Monitor Direct](https://industrialmonitordirect.com/blogs/knowledgebase/epoxy-granite-vs-uhpfrc-for-heavy-duty-cnc-machine-base-construction)); 45 used. Price EUR 0.9/kg assumed.
- Aluminium sand castings over 10 kg USD 100 to 500 a piece, metal patterns USD 1000 to 5000
  ([Taural](https://tauralindia1.blogspot.com/2025/09/aluminium-sand-casting-costs-explained.html)); EUR 9/kg and EUR 3500 taken.
- Folding 5 mm: die opening 8 t, shortest flange about 4 t ([MachineMFG](https://www.machinemfg.com/air-bending-force-chart/)). Shortest flange here is 71 mm.
