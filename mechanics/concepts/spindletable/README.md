# spindletable: grinder-style Z table, X-only turret, stationary scanner

The headstock, spindle motor and tailstock ride on one Z table. The turret has only the X slide, on a column fixed
to the frame. IntuiSCAN is bolted to the frame. `concept.py` drives the model, scene, mass and cost.

## Verdict (calculated, kit v0.1, 45 deg slant)
k_xx/yy/zz 4.6 / 2.2 / 2.7 N/um, c_xx structure 0.063 um/N, b_lim 0.36 mm, f1 72 Hz, 44.1 kg, EUR 443 at 100
(1267 for one), 1 machined side. Fails R01-R05, R08, R09. R01 is not reachable with the kit's shared parts alone:
all concept springs made 1e4 stiffer give only k_xx 9.4, k_yy 2.9, k_zz 4.0.

## Load path
tool -> turret -> bolted joint -> cross slide -> 4 HGH15 -> short column (x 105-385) -> bed box -> 4 HGH20 pads ->
rails under the table -> RHS 160x60x6 table -> welded headstock saddle -> cartridge -> chuck -> work.
The Z blocks are fixed at z_tip -130 / +70, so the cut always sits between them, whatever the Z position.

## Precision without long machining (step by step)
1. Weld headstock saddle and end caps to the RHS table. Then skim the underside once: two rail strips, one shoulder,
   all holes (one direction, two clamp positions on a >700 mm mill). This is the only machined face.
2. Bolt the two Z rails to the strips against the shoulder (parallel within the milling; 15 um/400, not verified).
3. Frame welded from laser-cut plate, never machined. Slide the 4 blocks onto the table rails, stand the table on
   3-4 jack screws over the frame, level, fill epoxy under the block pads. The table is the master.

       table ==[rails]==          <- master (upside-down fixture not needed)
            [blk]    [blk]
           ~grout~  ~grout~
       ======= welded bed =======

4. X: blocks on the slide rails, set square to Z with a granite square on the table and a dial on the column; grout.
5. Dial on the turret seat, move the table along a test bar, jack the cartridge in its V saddle (10 um/100), grout.
6. Tailstock rail strip on the table top: replicate with a bar between centres.

## Operations (rate and minutes in cost(); times assumed)
| part | operation | EUR/unit at 100 |
|---|---|---|
| plates | laser cut | 25 |
| bed, column, saddle, feet | weld | 45 |
| table | saw, deburr, skim one face, drill/tap | 63 machining |
| seats and alignment | grout, set, skirts, deburr | 117 |
| inspection, coating, material | | 19, 14, 77 (+ 68 overhead, 12 hardware, 4 one-time) |

## Chips, coolant, sand, noise
- The cutting point is fixed in the frame (only the table moves in Z), so the chip window is one narrow Z band.
  Chips fall along -X-Y past the table's lower edge (10 mm margin only, assumed adequate: check) into the tray.
  The headstock and tailstock bases are ledges on the table that need sloped caps.
- Z rails, screw and blocks face downward under the table; side and end skirts needed. Cable chain to the motor.
  The X guides sit under the slide over the column and still need a bellows.
- Sand: bed box, about 9 L (about 15 kg at 1600 kg/m3), no stiffness credit, not in the modelled mass or f1.
- Noise: motor and belt are on the table, whose tube is hollow and undamped. Fill or line it (not costed).

## Scanner packaging
Beam plane 190 mm behind the tool tip (z_tip - 190), r axis = +Y (azimuth 90). tx is on +X above, ending 56 mm short
of the tool tip. rx is on -X in front, above the chip fall line, but its +Z end overlaps the cutting band: needs a
hood or shutter, and it stands between operator and work. It is therefore NOT fully outside the splash zone.
Master land D96 x 8 at z -12..-4 on the spindle nose, beam at -8. Table position: z_tip = beam + 190.
**R12 wording differs:** it says "on the Z saddle". Here the scanner is stationary; the Z scale reads the table, and
the relative travel covers the land (-8) to z 244. Abbe offset of the scale about 150 mm (10 urad = 1.5 um).
A smaller offset (about 90) would save 100 mm of travel but tx then collides with the turret.

## Travel, footprint, moving mass
- Table travel 350 mm (z_tip 84..434). A saddle lathe needs the same beam range; only the turret offset adds length.
- Table 695 mm long; swept table and motor span about 1.05 m inside, about 1.1 m machine (estimate for a saddle
  layout: 0.75 m, assumed). This is the main price of the layout.
- Moving mass about 48 kg (assumed sum) against about 32 kg for a saddle with turret. With a 400 W servo and 5 mm
  lead (about 1.4 kN) acceleration is not limiting; screw and rotor reflect about 90 kg (assumed inertia).

## Iterations
| step | k_xx | c_xx str | f1 Hz | kg | EUR@100 |
|---|---|---|---|---|---|
| 1 flat 15 mm plate table, headstock bolted | 2.8 | 0.203 | 72* | 51.7 | 463 |
| 2 RHS 160x80 table, saddle welded | 3.8 | 0.100 | 47* | 54.0 | 463 |
| 3 RHS 160x60, column walls into bed floor | 4.6 | 0.063 | 56 | 48.0 | 452 |
| 4 six spread feet, thinner bed and column | 4.6 | 0.063 | 72 | 44.1 | 443 |

*f1 in steps 1-2 is unreliable: the kit eigen solve changes with the number of modes while nodes are massless.
f1 passes only thanks to the six feet spread to x -200..380 (mode is the machine rocking on the assumed feet).
Plate, column and headstock-joint springs are hand calcs or assumptions (see comments in the code).

## Open, unknown, cheapest kill test
- Biggest unknown: whether epoxy-set block pads plus a skimmed RHS hold rail straightness (RHS residual stress
  releases when one wall is skimmed).
- Kill test (about EUR 40, assumed): skim one face of a 700 mm length of 160x60x6 RHS, measure flatness before and
  after unclamping and after a week. More than 30 um bow that the rail screws cannot pull out kills the tube table.
- Open: X travel below tip x=20 needs the X rails extended toward the axis; turret index sweep; tailstock reclamp;
  milling pad; way covers; door access past rx.

## Rejected
- Flat plate table (bends; k halves). Aluminium table (bimetal bow with steel rails).
- Rails on the frame, blocks on the table (four long seats in a welded frame).
- Spindle motor fixed to the frame with a sliding drive (complex). Scanner azimuth 180 (module in the table).
