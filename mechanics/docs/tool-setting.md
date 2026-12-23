# Tool setting: options compared

How the lathe finds out where the tip of every tool stands. Chosen: **test cuts, no added parts**. Every tool takes a light cut on a
scrap bar, the profile scanner (or a caliper or micrometer) measures it, and the offset is what the cut missed by. The calculation and the
programs are in IntuiCAM (`docs/tool-setting.md` there).

Not tried on metal. Prices were read on 2026-12-22, for one piece.

| Way | Added cost | Accuracy | For | Against |
|---|---|---|---|---|
| **Test cut and scanner** | **none** | about one scan spacing in Z (0.05 mm) and the scanner's error in X; 0.013 mm more for bars (calculated) | also catches what bends; same parts as measuring the work | takes a scrap bar and several rounds; X of drills is not found |
| Test cut and caliper or micrometer | none | that of the instrument | works without the scanner | readings are typed in |
| Touch probe of a hobby router | [from EUR 14.99](https://www.roehl-trading.com) with VAT | below 0.01 mm (seller) | cheap; X and Z | needs a swing-in holder that comes back to the same place, sealing against chips and coolant, wiring |
| One-axis tool setter | [EUR 42.90](https://www.oyostepper.de) | 0.001 mm (seller) | cheap | Z only; the same holder and sealing |
| Sealed tool setter, IP54 | [EUR 105](https://www.damencnc.com/en/dcnc-toolsetter/a492) without VAT | 0.01 mm (maker) | made for coolant | one direction; holder |
| Swing arm of an industrial lathe | [USD 3500](https://industrynestparts.com) without stylus and base (Renishaw HPRA kit) | 0.005 mm, 2 sigma (data sheet) | fast, proven | costs more than the whole machine should |
| Electric contact between tip and bar | wires only | not found | nearly free | coated inserts may not conduct, coolant may; not checked |
| Scanner looks at the tool | none | - | no cut needed | not possible: the beam stands 125 mm in front of the tools on the same saddle |

A probe can still be added later. It would save time, not make the machine more accurate, because it does not see what bends in the cut.

## Does every tool get there?

| Drill, station 6 | Boring bar, station 7 |
|---|---|
| ![Drill at its deepest point in the scrap bar](figures/tool_setting_drill.png) | ![Boring bar in the cone at the front of the bar](figures/tool_setting_bore.png) |

The bar is drawn cut open.

`python -m turret.reach` checks it for a bar of 22 mm, 60 mm out of the jaws: the smallest gap is 4.6 mm (drill in station 6 to the chuck,
while the threading tool cuts).

- Bars are set in a hole drilled in the same bar, on the normal side of the axis and with the spindle turning the normal way.
- The boring bar needs the X slide at -31.4 mm, the inside threading bar at -29.2 and the drills at -32. The design stops at **-27**, so this
  waits for [issue 79](https://github.com/niklasdathe/IntuiLATHE/issues/79), which the drills need anyway.
