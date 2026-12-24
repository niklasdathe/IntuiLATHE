# Tool setting: options compared

How the lathe finds out where the tip of every tool stands. Chosen: **test cuts, no added parts**. Every tool takes a light cut on a
scrap bar, the profile scanner (or a caliper or micrometer) measures it, and the offset is what the cut missed by. The calculation and the
programs are in IntuiCAM (`docs/tool-setting.md` there).

Not tried on metal. Prices were read on 2026-12-22, for one piece.

| Way | Added cost | Accuracy | For | Against |
|---|---|---|---|---|
| **Test cut and scanner** | **none** | about one scan spacing in Z (0.05 mm) and the scanner's error in X; 0.013 mm more for bars (calculated) | also catches what bends; same parts as measuring the work | takes a scrap bar and several rounds; X of drills is not found |
| Test cut and caliper or micrometer | none | that of the instrument | works without the scanner | readings are typed in |
| Touch probe of a hobby router (proposal below) | [from EUR 14.99](https://www.roehl-trading.com) with VAT | below 0.01 mm (seller) | cheap; X and Z; fast | needs a holder and wiring; does not see what bends |
| One-axis tool setter | [EUR 42.90](https://www.oyostepper.de) | 0.001 mm (seller) | cheap | Z only; the same holder and sealing |
| Sealed tool setter, IP54 | [EUR 105](https://www.damencnc.com/en/dcnc-toolsetter/a492) without VAT | 0.01 mm (maker) | made for coolant | one direction; holder |
| Swing arm of an industrial lathe | [USD 3500](https://industrynestparts.com) without stylus and base (Renishaw HPRA kit) | 0.005 mm, 2 sigma (data sheet) | fast, proven | costs more than the whole machine should |
| Electric contact between tip and bar | wires only | not found | nearly free | coated inserts may not conduct, coolant may; not checked |
| Scanner looks at the tool (more below) | none | - | no cut needed | not possible: the beam stands 109 mm in front of the tools on the same saddle |

A probe saves time, but does not make the machine more accurate, because it does not see what bends in the cut.

## Extra: a tool setter like the industrial ones

A cheap version, drills included. Proposal: calculated and drawn, nothing built, nothing tried.

| Drill touches the outside | Boring bar touches the bore |
|---|---|
| ![Drill beside the cup of the tool setter](figures/tool_setter_drill.png) | ![Boring bar in the cup of the tool setter](figures/tool_setter_bar.png) |

Drawn cut open. A touch switch is clamped in the chuck, with a turned aluminium cup (outside D26, bore D18) instead of its ball.

- **X:** outside tools and drills touch the outside of the cup, bars its bore. **Z:** all of them touch its front rim.
- **It finds the spindle axis by itself.** Each X is touched twice, with the spindle turned by 180 degrees in between. A cup that sits `e` beside
  the axis reads `R + e` and `R - e`, so the middle is `R`. Only the two diameters of the cup have to be known, from a micrometer. That
  is why it stands in the chuck and not on an arm.
- **Drills:** X comes from the side of the drill, plus half its diameter. The lips have to lie flat: turned by 10 degrees, a 10.2 mm drill
  reads up to 0.08 mm wrong (`r (1 - cos 10)`). Better once with a ground pin in the drill chuck. After that, every drill in it only needs Z,
  apart from the run-out of the collet.
- **It fits:** the bars of the whole set go into the bore, and in the model all seven tools of the turret touch where they have to, inside the X travel of -35 to 65. The furthest is the boring bar at -28, the
  smallest gap to anything else 17 mm (`python -m turret.reach`).

| Part | Cost | |
|---|---|---|
| Wired touch probe, +-X, +-Y, +Z, below 0.01 mm, called waterproof | about EUR 15 with VAT | [read](https://roehl-trading.com/shop/universal-3d-taster-kantentaster-messtaster-hohe-praezision-cnc-mach3-grbl/?lang=en), shipping extra; accuracy is the seller's |
| Cup, turned on the lathe, and a set screw M2.5 x 10 | EUR 2 | assumed, material |
| Cable, plug, socket | EUR 8 | assumed |
| **Sum** | **about EUR 25** | an industrial arm: see the table above |

### The switch

| Switch | Price | Stylus thread | Repeats | Contact | |
|---|---|---|---|---|---|
| **V6 type, [Roehl Trading](https://roehl-trading.com/shop/universal-3d-taster-kantentaster-messtaster-hohe-praezision-cnc-mach3-grbl/?lang=en)** | from EUR 14.99 with VAT | M2.5 (assumed, see below) | below 0.01 mm | normally open | **chosen** |
| V6 type, [diycnc.ca](https://diycnc.ca/product/anti-roll-3d-touch-probe-edge-finder-latest-version-6/) | CAD 7.29 to 88.89 by variant | M2.5 | below 0.01 mm | open or closed | from Canada |
| [NymoLabs NB-3DTP](https://www.nymolabs.com/products/nb-3dtp-no-nymolabs-3d-touch-probe) | USD 119 | not looked up | | normally open | gives its forces: 0.5 to 0.82 N in X and Y |
| [amastone 3D finder](https://amastone.com/shop/touch-probe-3d-measuring-sensor-3d-finder/) | EUR 341 without VAT | not given | 0.001 mm | normally closed | too expensive |

All read on 2026-12-23, accuracies are the sellers'. The cheap one gives no sizes. They are taken from
[SainSmart's page](https://docs.sainsmart.com/article/du6ppwkz8j-3d-touch-probe) of what looks like the same probe: body D31.5 x 32, shank D6.35 x 15, stylus M2.5.
**Measure the switch before turning the cup.** With another thread only the tapped hole changes.

A normally open switch does not show a broken wire. So the switch is pressed by hand once before every setting, and the control has to see it.

### The cup

| Drawing | On the switch, cut open |
|---|---|
| ![Drawing of the cup with its sizes](../turret/setter/cup.png) | ![Cup on the switch, a quarter cut away](../turret/setter/assembly.png) |

[Drawing (PDF)](../turret/setter/cup.pdf), [solid (STEP)](../turret/setter/cup.step). Sizes: `params/tool_setter.yaml`, files: `python -m turret.setter files`.

- **Aluminium, because it hangs from the switch.** It weighs 9 g. The switch trips at 7.5 times that load (calculated, with the smallest force
  read for the NymoLabs switch). In steel it would be 2.7 times.
- **The switch gives way a little before it trips** (`P`, not known, the same for every tool). Outside tools then read `R - P`, bars
  `R + P`. So set one tool on the cup, turn a bar with it and measure the bar. The difference is `P`. Take `2 P` off the outside diameter and add it to the bore in IntuiCAM.
  This works for both because outside tools and bars push the switch in the same two directions, once each, when the chuck is turned half round.

Open: how strongly the switch pushes back on small drills, and that the spindle must not start with the cable plugged in. The plug needs a contact that blocks it.

A swing-in arm on the headstock would measure tools while a part stays clamped. It would use the same switch, but needs a seat it
comes back to within 0.01 mm, a cover against chips, and a place between chuck and scanner. Worth it later, if tools are changed in the middle of a series.

## Can the scanner set drills?

- **By looking at them: no.** The beam is 109 mm in front of the tool plane on the same saddle, and the longest tool stands 83 mm in front of the
  disc. The scanner also looks up and down (Y), but the slide has to be corrected in X.
- **By scanning what they cut: Z yes, X perhaps.** Z works already: a drill cuts a rim on the scrap bar and the scan shows where. For X, the drill
  could shave the *outside* of the bar with one corner, about 0.3 mm deep, and the scan reads the diameter. The lips have to lie flat, small drills bend, and it
  has not been tried. A hole itself is hidden from the scanner.

## Does every tool get there?

| Drill, station 6 | Boring bar, station 7 |
|---|---|
| ![Drill at its deepest point in the scrap bar](figures/tool_setting_drill.png) | ![Boring bar in the cone at the front of the bar](figures/tool_setting_bore.png) |

The bar is drawn cut open.

`python -m turret.reach` checks it for a bar of 22 mm, 60 mm out of the jaws: the smallest gap is 4.6 mm (drill in station 6 to the chuck,
while the threading tool cuts).

- Bars are set in a hole drilled in the same bar, on the normal side of the axis and with the spindle turning the normal way.
- The boring bar needs the X slide at -31.4 mm, the inside threading bar at -29.2 and the drills at -32. The slide goes to -35.
