# twintube: two welded SHS 100x100x6, rails replicated in epoxy, no machining

Run from `mechanics/`: `python3 -m intuilathe.scorecard twintube`, `python3 -m intuilathe.scene twintube cut scan master tailstock`.
Labels: calc = frame model or formula, assumed = placeholder, read = catalogue. Nothing here is measured.

## Result (calc, shared springs and rates assumed)
k = 4.96 / 2.50 / 2.93 N/um (need 25/15/15), structure c_xx 0.095 um/N (max 0.012), 45.0 kg (max 45, no margin),
EUR 407 at 100 and 1249 at 1 (targets 150 / 300), 0 machined sides, f1 29.7 Hz, b_lim 0.33 mm. Overlap check: none in 4 poses.
Fail R01-R06, R08, R09. Open R11, R16, R18. **The shared springs alone (everything else near rigid) give only
9.4 / 2.9 / 4.0 N/um**, so no concept can pass R01-R03 with `components.yaml` as it is (turret tilt 6e4 N*m/rad x 115 mm lever).

## Load path
Tool -> turret -> cross slide -> X blocks/rails -> saddle 16 -> Z blocks -> rail -> 8 mm flat -> epoxy -> tube top wall (rail 17-22 mm
from a side wall) -> tubes -> headstock plates + y-z webs -> potted cartridge -> spindle -> chuck -> work.
X cut force: X screw. Z thrust: Z screw -> 10 mm bearing block on two gussets in the tube gap (in shear along the tube walls).
Lower rail x=70, upper x=215; spindle axis at x=0, so the tool overhangs the lower rail by 50 mm (it is not between the rails).

## Build and precision (no machining)
1. Saw tubes. Laser-cut headstock plates (10), mid and end plates (6), webs, gussets, caps. Tubes pass through plate windows.
2. Stitch weld against laser-cut stops. Distortion does not matter: no datum exists yet. Powder coat, seats masked.
3. Screw each rail to its cold-drawn flat (flat drilled/tapped using the rail as template).
4. Set the three rails head-down on one grade 0 granite plate (630x400 is enough only for diagonal/pairwise layout: a 580 mm rail
   fits, assumed), spaced by ground spacers. Parallelism and coplanarity come from the plate.
5. Epoxy on the flats' backs, lower the frame onto stops (no weight on rails). Gap 1-2.5 mm absorbs EN 10219 bow and twist
   (straightness 0.15-0.2 % of length, about 1.3 mm on 800; unverified). Cure, lift off.
```
        welded frame (upside down)          spacer
      ===[tube A]==========[tube B]===         |
         ~~epoxy~~         ~~epoxy~~           v
         [ flat ]          [ flat ]     [flat]
         [ rail ]          [ rail ]     [rail]     <- heads down
      ################ granite plate ################
```
6. Fit saddle. Lay the cartridge in the open plate cradles on jack screws, clamp a test bar, indicate from the saddle
   (10 um / 100 mm), dam and pot with epoxy.
7. Re-alignment: rails come off the flats by screws (parallelism then lost); seats and potting release with heat. Untested.

## Operations (batch 100, EUR; calc with assumed rates)
| Operation | Cost |
|---|---|
| material (tubes 27 kg, plates 13 kg, flats) | 94 |
| assembly: bonding rails, potting spindle, seals | 90 |
| overhead 18 % | 62 |
| saw, drill, tap, deburr | 38 |
| welding 1.9 m + fit | 37 |
| bought (epoxy, feet, plugs, screws) | 34 |
| inspection / laser / coating / one-time (granite 280) | 23 / 15 / 10 / 5 |
| total | 407 |

Extra elsewhere (delta, assumed): saddle+cross slide 95, tailstock way 30, rail cover 40, scanner bracket 10.

## Chips, coolant, sand, noise
Gravity is -(0.71, 0.71, 0): chips leave the cut towards -X/-Y, past the lower tube, into a level tray under the chuck.
Guides and Z screw sit at x >= 45 behind a telescopic cover (not modelled). The tube gap is NOT a chip path.
The mid plate is below the flats; check the pockets at plate/tube corners with a pour test.
Sand: 12.4 L in the two tubes, about 20 kg (assumed 1600 kg/m3), end caps bonded, fill plug up-slope. No stiffness credit.
Noise: spindle motor (on upper tube) and ball screws into hollow tubes; sand damps ringing (effect untested).

## Scanner
Azimuth 90 deg (scans the +Y side): rx on -X in the open, tx on +X. Beam 185 mm behind the tool tip so tx clears the
axial bars. Link plate under the part (7.5 mm, between the turret disc and the saddle) from the saddle's front face.
Master land: D96 spindle nose flange, z -12..-4 (tool tip at z 177). Full D40x160 part: tool tip up to z 429, so the
tailstock column starts at z 345 with a long quill. Modules face the chip side below the cut: they need a shutter.

## Iterations
| # | change | k x/y/z | c_xx str | kg | EUR@100 |
|---|---|---|---|---|---|
| 1 | first model, screw bearing on 6 mm end plate, 12 mm headstock | 5.03/2.51/1.15 | 0.092 | 49.0 | 429 |
| 2 | screw bearing on gussets, 8 mm flats, 10 mm headstock | 4.96/2.50/2.93 | 0.095 | 44.8 | 407 |
| 3 | beam offset 140->185, rails 580, bracket/tailstock moved (fit) | 4.96/2.50/2.93 | 0.095 | 45.0 | 407 |
| v | rails at x 60/240 (away from the inner walls) | 4.83/2.40/2.79 | 0.101 | 45.0 | 407 |
| v | no headstock webs | 4.68/2.49/2.11 | 0.107 | (45.0) | (407) |
| v | one RHS 250x150x6 | 3.19/1.75/2.14 | 0.207 | 42.3 | 400 |
| v | two 120x60x6 | 4.98/2.41/2.86 | 0.094 | 43.2 | 401 |
| v | 8 mm tube wall | 5.37/2.55/3.09 | 0.080 | 53.3 | 425 |
| v | 12 mm headstock plates | 5.02/2.51/2.95 | 0.093 | 46.6 | 423 |
Variants: `TWINTUBE_VARIANT=rail_centre|no_webs|single250|flat120x60|t8|headstock12|screw_on_end_plate`.

## Findings
- One big tube is much worse: rails land in the middle of a wide wall (seat plate bending 0.13 um/N). Two tubes put a
  side wall under each rail. Twist between the tubes did not show up as a large owner (tubes 0.012 um/N in total).
- 120x60x6 laid flat matches 100x100x6 in the static model and is 2 kg lighter: the better pick if this concept goes on
  (torsion/first bending mode not separately checked).
- Plate joints matter more than bed section: rail seats 0.023, headstock seat+plates+webs 0.035, cross slide+saddle 0.023.

## Biggest unknown
Replication: epoxy shrink over an uneven 1-2.5 mm gap, and stress relief of cold-formed welded tubes afterwards,
against 15 um / 400 mm. Second: the rail seat wall springs (lateral 80 N/um and normal 300 N/um are rough hand values).

## Cheapest test that could kill it (about EUR 80, assumed)
One 800 mm SHS 100x100x6 offcut, one flat with a rail, any flat reference plate: bond once, then indicate rail straightness
on day 0, after 2 weeks, after a 40 K heat cycle and with sand filled. More than 10 um change kills it. Pull-test the block
sideways and downwards on the same piece to check the wall springs.

## Rejected
Bolted or bonded plate joints instead of welds (more holes and labour; weld distortion does not matter because every
datum is made afterwards; judged, not modelled).
Single large tube (above); machining the tube tops (long mill, against the brief); rails bolted to the raw tube face
(bow 1.3 mm); shimming by hand (labour); screw bearing on a thin end plate (k_z 1.1); rails on both sides of the axis
(lower rail in the chip fall, saddle and tailstock clash). The last one was judged by geometry, not modelled.
