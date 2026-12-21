# foldbox: welded bent-sheet box, seats replicated in filled epoxy

Status: concept-level. **calc** = computed by the kit or by hand, **assumed** = placeholder, **read** = from kit data.
Verdict: cheap to weld, light, no machining, but **fails R01-R06** and does **not** reach EUR 150 (calc 325 at 100).

## Structure and load path
390 x 100 x 650 mm box: 3 mm top skin, 2 mm sides/bottom, three 3 mm webs (one under each rail), 2 mm bulkheads,
tab and slot, stitch welded. 8 mm tapped flat behind the top skin under each rail. Two Z rails (x 110, 280) and a
third replicated rail for the manual tailstock (x 35). Headstock: bought d110 cartridge potted in two 6 mm cradle
plates on a bent pedestal, two straps. Two 4 mm wedge plates hold the box at 45 deg. Sand in the box cells.
Loop: tool - turret - cross slide - X screw/blocks - saddle - Z blocks - rail - grout - skin - web - box -
bulkheads - pedestal - cradle - spindle - chuck - work.

## Precision without machining
```
   master (ground plate + straight edge + V blocks carrying a spindle test bar)
   ======[V]==test bar in cartridge==[V]==========      <- one datum
       rail A screwed on      rail B        rail T      <- rails hang from the master
   ~~~~~~~ paste ~~~~~~~   ~~~~~~~~~~~~   ~~~~~~~~~     <- 2.5..5.5 mm (nominal 4)
   ------- welded box (+-1.5 mm, assumed) on 3 jacks ---
```
Degrease, paste on box, lower the master to stops, gauge, cure 24 h, lift, tighten rail bolts into the tapped bars.
The rails are cast in place, so no seat surface is ever transferred twice. Master accuracy limits the machine.

## Grout, creep, preload (hand calc, assumed material data E 10 GPa, creep coefficient 1)
- Thickness must cover weld distortion: 4 mm nominal. Shrinkage 0.05-0.1 % = 2-4 um, differential about 1-3 um.
- Preload path: M5 head - rail - grout - skin - tapped bar. 6 kN over 60 x 20 mm = 5 MPa; elastic 2 um, creep 2 um,
  bolt stretch 41 um (20 mm grip): preload loss about 5 %. Metal spacers not needed on this estimate; if the creep
  trial fails, screw flanged sleeves to the master and cast them in (preload then stays in steel).
- Cure: 24 h on the master (7 d full, assumed). One master serves about 200 frames a year.
- Hands-on labour about 95 min per frame including inspection.

## Cost (calc, batch 100: EUR 325; batch 1: EUR 1839; batch 1000: EUR 304)
material 51, welding 40, assembly 69, bought 42, cutting 23, inspection 15, coating 11, one-time 10, forming 9,
tapping 7, overhead 50 (rounded). Extra cost elsewhere (delta_cost_eur, assumed): EUR 157. Replication alone (paste, release, 75 min handling, inspection, master/100,
overhead) is about **EUR 120**. Milling the same seats on a large mill (30 min setup/10 + 40 min at EUR 80/h,
assumed) is about EUR 60-70, so replication is NOT the cheaper process at batch 100 where such a mill is available.
The master (420 + 330 + 100 = EUR 850, assumed) amortises at 100 units (EUR 8.5) and not at 1 unit. A prototype
could use a DIN 876 grade 0 granite plate as master (price and fixture not checked).

## Operations
| # | part | operation | process | setup/run min |
|--|--|--|--|--|
|1| all sheet/flat | cut 3 / 4 / 6 / 8 mm with tabs, slots, pilot holes (2 mm parts priced with the 2 mm rate) | laser | 50 / 14 |
|2| skins, bulkheads, pedestal, wedges | 16 bends | brake | 35 / 8 |
|3| rail bars | tap 27 x M5 | drill/tap | 10 / 10 |
|4| box, pedestal | tab-and-slot fit, 3.2 m stitch MAG | weld | 40 / 41 |
|5| box | dress tabs, seal seams | assembly | - / 20 |
|6| seats + master | prep, hang rails, paste, lower, demould, torque | assembly | 15 / 75 |
|7| seats | straightness, twist, spindle parallel to Z | inspect | 10 / 20 |
|8| box | fill sand, close | assembly | - / 8 |
Machined directions: 0.

## Open vs closed section (calc)
Torsion constant J: closed 13.6e6 mm4, same plates with the bottom skin removed 2.2e4 mm4 (ratio 626).
Tool stiffness k_xx: closed 4.31 N/um, open 0.34 N/um. The bottom skin is the cheapest stiffness in the machine.

## Chips, coolant, noise, scanner
- Chips and coolant fall toward -X/-Y, over the lower box edge into a pull-out tray. A roof sheet covers the Z rails.
  The tailstock rail and its grout edge lie in the fall path: **R14 not met as drawn**.
- Sand: about 29 L in the cells, fill ports at the upper end, drain at the lower end. No stiffness credit.
- Noise: 2-3 mm panels would drum when empty; sand and short bulkhead bays damp them (not tested). Motors bolt to
  the pedestal and saddle ends; no decoupling yet.
- Scanner: azimuth 150 deg (rx at +60 deg, tx at +240 deg from +X), C bracket round the free -X side, link to the
  saddle below the tailstock body. Master land: D96 x 8 flange at z -12..-4, between headstock face and chuck.
  Poses cut/scan/master/tailstock have no overlaps (calc); travel between them was not swept.

## Metrics (calc, kit scorecard)
k 4.31 / 1.97 / 2.51 N/um (need 25/15/15); structure part of c_xx 0.082 um/N (max 0.012); mass 27.2 kg (max 45).
**The kit's mode solver is numerically wrong for this model** (it prints f1 = 0 or 30 Hz, so result.json f1 and
b_lim are unreliable). A well-conditioned solve (M v = mu K v) gives f1 41.8 Hz, b_lim 0.44 mm (both still fail).
f1 is rocking on the kit's assumed feet (with rigid feet 113 Hz).
With every structure group AND every Z/X guide and screw rigid, k is still only 9.4 / 2.9 / 4.0 N/um: the shared
chuck, spindle and turret springs make R01-R03 unreachable for any frame.

## Iterations
| step | change | k_xx | c_struct | mass kg | EUR@100 |
|--|--|--|--|--|--|
|1| first complete model (screws 1000x too stiff, my unit error) | 4.66 | 0.103 | 34.4 | 348 |
|2| unit error fixed | 3.92 | 0.106 | 34.4 | 348 |
|3| assumed springs corrected (plate and top skin stiff in plane; no design change) | 4.39 | 0.078 | 34.4 | 348 |
|4| sides/bottom 2 mm, depth 120 to 100, 0.8 m less weld | 4.33 | 0.081 | 28.0 | 327 |
|5| feet 80 mm wider (f1 30 to 42 Hz, robust solve), overlaps removed | 4.31 | 0.082 | 27.2 | 325 |

## Unknowns, test, rejected
- Biggest unknown: does a paste-cast rail set stay within 15 um over 400 mm and the spindle within 10 um over 100 mm
  through cure, bolt torque, heat and months? Also the headstock path (cradle, foot springs are assumed).
- Cheapest kill test (about EUR 100-150, assumed): weld a 650 mm offcut box, cast one rail against a granite plate,
  torque it, measure straightness at once, after 7 days and after a 20-40 C cycle. Kill if it moves more than 8 um.
- Rejected: open C or ladder frame (J 626x lower); rail bolts tapped into the 3 mm skin; a welded and then bored
  headstock block (machining); shared tailstock on the Z rails (saddle collides); casting onto release-coated
  master faces and remounting rails (two transfers instead of one).
