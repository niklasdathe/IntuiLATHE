# Monoplate

One 12 mm S355J2+N hot-rolled plate (335 x 680 plus a 150 x 170 headstock tongue) on a 45 deg slant is the whole
precision bed. A 2 mm folded box (80 deep, webs under the headstock foot edges and beside the Z rails) is stitch
welded behind it BEFORE machining. Scored: 37.4 kg, EUR 227 at 100 (EUR 1013 one-off), one machined face.
Stiffness gates fail (see below). All numbers calculated on assumed inputs; nothing is measured.

## Load path
tool -> turret -> cross slide -> X blocks -> saddle 21 mm -> 4 Z blocks -> rail strips -> plate + box
-> headstock foot (on two webs) -> welded cradle -> cast epoxy -> cartridge -> spindle -> chuck -> work.

## Precision without machining (except the strips)
1. Weld box to plate. Set on the mill on 3 support points + jacks under the other spots; toe clamps only over
   supports, so the plate's bow is not pulled flat.
2. +Y only, one clamping: face 2 Z rail strips, mill 1 master shoulder, 2 tailstock strips, spot/drill/tap all holes.
3. Master rail against the shoulder; second rail set from the saddle with an indicator. Build saddle.
4. Headstock: cradle bolted on the foot (epoxy film, release agent). Cartridge holds a D25 x 300 test bar, sits on
   6 jack screws in the cradle; indicate the bar from the saddle to 10 um/100 mm; dam, pour filled epoxy, strap.
5. Tailstock: quill housing potted the same way into its riser, on a bar between spindle and quill.

    [spindle]==test bar==============          indicator on saddle reads the bar
     \jacks/  cradle (welded, unmachined)         |
    ~~epoxy~~                               [saddle on rails]
    ========== plate face (strips milled, holes tapped) ==========

## Operations (batch 100)
| op | where | min | EUR/pc |
|---|---|---|---|
| laser plate 12 mm, box 2 mm, cradle 8 mm; 8 bends | job shop | - | 17 |
| weld cradle; stitch box to plate | weld | 8+10 | 23 |
| load/shim/probe; strips + shoulder; 30 tapped holes (one clamping) | small mill, +Y | 36 | 27 |
| cast headstock, cast tailstock quill, feet/plugs/seal, deburr | bench | 48 | 32 |
| strip flatness record; coating 0.75 m2 | | 8 | 14 |
| material 67, coating 8 (above), hardware 7, one-time 5, overhead 35 | | | 114 |

## The questions
- Thickness: 12, 15, 20 mm change k_xx by < 0.5 % (bed owns 0.01 of 0.22 um/N). Thickness is set by M5/M6
  thread depth and handling, not stiffness. 10 mm would save about EUR 6 (assumed ok for M5, not checked).
- Material: hot rolled S355J2+N. Cold drawn flat is not made 335 wide (read from memory of EN 10278, unverified) and
  carries drawing stress. Alu tooling plate: a third of E and twice the expansion of the steel rails (bimetal bow),
  at 3.75x the EUR/kg; rejected, not calculated.
- Narrow strips only: yes. Bow estimate with 40 MPa residual skin stress (assumed), 1.5 mm removed, L = 600:
  bare 12 mm plate fully skimmed about 550 um; bare plate, strips only about 80 um; strips with box welded first
  about 2 um (kappa = M/EI, I about 7.5e6 mm4). This is the reason to weld first. No stress-relief oven;
  welding stress creeping out over months is the open risk.
- Mill travel: the strips span 600 mm (Z) x 290 (X). This does NOT fit a 500 mm mill; it needs X >= 610
  (750 class). The plate (850 overall) overhangs the table. Cause: the scanner sits 190 mm ahead of the tool.
  Splitting the plate would cost a joint and a second alignment; rejected.
- Headstock height: no shims, no ground spacers, no machining: cast on the test bar. Spacers would fix height
  but not pitch/yaw.

## Chips, coolant, sand, noise, scanner
- Chips fall off the work to -X/-Y onto the plate below the axis (45 deg) and off its lower edge into the tray.
  Rails and Z screw are uphill behind one sheet cover (not modelled). Tailstock strips are in the wet zone.
- Sand: closed box, about 14 L = 22 kg, filled through plugs. No stiffness credit.
- Noise: the sand damps the plate and back sheet; motors and belt are the sources; not analysed.
- Scanner: on the saddle, azimuth 60, beam 190 mm ahead of the tool plane, modules hung from a 12 mm bridge over
  the work (bridge deflection not modelled). Overlap check clean in cut, scan, master (D96 land, z -12..-4).
  The beam crosses the cartridge in the cut pose (light only, ignored).

## Iterations
| change | k_xx N/um | c_struct um/N | kg | EUR@100 |
|---|---|---|---|---|
| first: 15 mm plate, 3 mm box, webs at rails only | 3.2 | 0.164 | 40.1 | 233 |
| webs under headstock foot, epoxy recalculated, saddle 21 mm | 5.0 | 0.055 | - | - |
| 12 mm plate, 2 mm box, saddle edge strips | 5.0 | 0.055 | 31.6 | 214 |
| real turret/scanner clearances (saddle behind disc, longer plate) | 4.6 | 0.060 | 37.4 | 227 |
| final (same model; CAD chamfers) | 4.6 | 0.060 | 37.4 | 227 |
(The result.json is authoritative for the final values.)

## EUR 100: not reached
Material alone is EUR 67 before overhead. Lean list (estimate, not modelled): screwed box instead of weld (-13),
no powder coat (-8), no record inspection (-6), 10 mm plate (-6): about EUR 190. Removing the box (about -40) loses
the mandatory sand cavity and the bow control. Realistic floor about EUR 180-190.

## Biggest unknown / cheapest kill test
Headstock foot rotational stiffness: K = 4e9 Nmm/rad is a hand calc; at 6e8 (bare 15 mm plate, no webs) structure
compliance doubles (0.055 -> 0.11). Test (about EUR 60, assumed): weld a 300 x 300 plate with two webs, bolt and
epoxy a welded post on it, pull at 140 mm with 500 N, indicate rotation. Second: indicate the strips before and
after unclamping and again after 4 weeks.

## Rejected
Alu tooling plate; cold drawn flat; full-face milling; bored headstock block (second machining direction, kg);
ground spacers/shims; separate tailstock rails; split plate.
