# The lathe, version 3: one glued sheet body with modules (2026-12-22)

All values are **calculated**; joint and chuck stiffness, shop rates and most prices are **assumed**. Nothing is built or
measured. How the bent sheet was chosen: [construction-methods.md](../docs/construction-methods.md).

![Closed](photo_closed.png)
![Open](photo_open.png)

## Body

One 5 mm sheet with two folds is bed face, back wall and front edge. Seven cross plates, a floor and two side walls are glued
and riveted in, face down on a flat plate; the face is milled afterwards. **No welds.** The side walls give the profile that lid, tub and
end modules share. Today, with the finished turret and every opening in the model: **6.9 / 6.0 / 6.8 N/µm**, 1.1 mm chatter-free, structure 65 kg; see [below](#what-the-bed-is-made-of).

| | version 2, welded | version 3, glued |
|---|---|---|
| Stiffness at the tool X / Y / Z, N/µm | 8.0 / 7.5 / 9.3 | 7.6 / 6.3 / 8.4 | 7.0 / 6.1 / 6.8 |
| Chatter-free depth, mm | 1.3 | 1.1 |
| Structure, kg | 39 | 59 |
| Structure at 100 pieces, EUR | 233 | 417 (now also back wall, floor and side walls of the enclosure) |
| Lid, tub, covers, controls at 100 pieces, EUR | 358 | 687 (now also touch screen on its arm, bay doors, rubber seals, cable chain) |
| Together, EUR | 591 | 1104 |

The accepted limit of EUR 235 for the structure and the 45 kg limit are **missed**.

![Flex](simulation.png)

Glue lines: two-part epoxy, G 600 N/mm², 0.3 mm thick, 20 mm wide ([a real one](#glue) reaches that up to 48 °C; wet ageing not covered). On the version 2 bed, glue cost
4 % radial stiffness against welds, rivets every 40 mm 23 %, M6 screws every 60 mm 33 %.

## Modules

| Module | Holds | Comes off |
|---|---|---|
| Lid | window, handle | hinged at the back, opens the whole top |
| Tub | chip drawer (4.7 l) with slotted floor, settling tank (5.6 l), weir, filter basket, pump | pulls out to the front |
| Left cover, 25.5 mm | spindle belt, bar tube, room for the scanner's receiver | six screws M4 with spacers, rivet nuts in the side wall |
| Right plate, 1.5 mm | closes the end | seven screws M4, rivet nuts in the side wall |
| Three bays in the back wall, open to one cable channel behind them | spindle drive with mains board and inlet; X and Z drive; 24 V supply, main board above it on the back wall ([wiring and boards](../docs/wiring.md)) | one rear cover on rubber, eight screws; a fan for each bay |
| Screen | 15.6 inch touch screen, hand wheel with a switch for its axis (X, off, Z), load dial, stop button | fixed to the right side; for shipping it lies on the roof |

The spindle motor sits in a closed 1.5 mm box inside the bed, glued into the cross plates. Its flange stands 22 mm inside the left wall, so only its
shaft and the belt lie outside. The Z motor lies beside the headstock and turns the screw through a coupling, without a belt; coupling and screw bearing have a
small guard, the apron steps up over all of it. Coolant from the back runs behind the motor and then forward between motor and headstock. The bays lie
between the cross plates, so none of them is cut. Bars pass through the left cover and the spindle (bore 27). Cables run in two chains in the dry upper corner and
in the open channel behind the back wall; only those of pump and lid go through a pipe in the sand.

## Size and working volume

| | first version 3 | compact | ready to go | with the finished turret | now: stiffer turret, real bays |
|---|---|---|---|---|---|
| Length x depth, mm (handles add 37) | 1138 x 542 | 928 x 518 | 791 x 518 | 793 x 518 | 793 x 518 |
| In the chuck | D100 x 100 | D100 x 100 | D100 x 100 | D100 x 100 | D100 x 100 |
| To the centre | D40 x 160 | D40 x 200 | D40 x 200 | D40 x 200 | D40 x 200 |
| Travel of the tool plane, mm | 230 | 270 | 270 | 270 planned, 255 possible (see Open) | 258, tool plane z 77 to 335 |
| Stiffness at the tool, N/µm | 8.0 / 6.9 / 9.8 | 7.9 / 6.6 / 8.9 | 7.6 / 6.3 / 8.4 | 7.2 / 5.3 / 6.0 | 7.0 / 6.1 / 6.8 |
| Chatter-free depth, mm | 1.65 | 1.15 | 1.1 | 1.0 | 1.2 |

The radial target of 11.5 N/µm is missed. Chuck joint (assumed), screw, spindle, bearings, saddle and X blocks alone give about 12 N/µm, so a stiffer bed
can not reach it; the chuck joint has to be measured first.

## Finished turret in the lathe

![Turret in the lathe](../../docs/images/issues/turret_in_lathe.png)

The [finished turret](../turret/README.md) replaces the simple disc and box of the earlier model. `python3 -m design.fit` compares every body with every other in eight positions,
in two of them with the ring that disc and tools sweep in a full turn while lifted 2.8 mm: **no overlaps**. The older column "ready to go" assumed a stiffer turret.

| Found by the check | Changed |
|---|---|
| Motor cover of the turret stood 3 mm in the window | front slope of the lid 8.5 mm further out; outer size unchanged; 5.4 mm left to the window frame |
| Back of the disc touched the front X blocks | front X rail and pad 2 mm back |
| Outer screws of the X blocks had no plate above them | ears on the turret pad, 16.5 x 17.4 mm, all 16 screws sunk |
| Moving cables ended inside the X motor | they now roll as a U in front of the motor over a shelf on its plate, 30.5 mm smallest bend |
| 13 mm between work and quill was too short for T1 | 20 mm |
| X and Z blocks were drawn 56 and 76 mm long | 61.4 and 77.5 (HIWIN); the X bellows now starts at the turret pad and folds 5.8 : 1 |

![Cables over the shelf](../../docs/images/issues/cables_over_shelf.png)
![Pad on the X blocks with ears](../../docs/images/issues/x_block_screws.png)

With the calculated flex of seat, disc and housing and 30 mm of free 12 x 12 shank, stiffness along Z falls to 6.0 N/µm and **misses the target of 8**.
Later the plain shank was replaced by the calculated flex of the real tool T1, which is 2.6 times softer along Z than assumed. The disc now keeps its rim behind the tools and holds the shank 12 mm further out, which makes up for it: 6.4 / 4.6 / 5.9 N/µm.
Since then the bed got stiffer ([below](#what-the-bed-is-made-of)) and the turret has [lugs behind the tools and longer rollers](../turret/README.md#what-makes-it-stiffer): **7.1 / 6.3 / 7.2 N/µm**; after the larger bays and the [hollow for the tailstock in the lugs](../tailstock/README.md#room-for-turret-and-slide) 7.0 / 6.1 / 6.8. The nine beds in construction-methods.md keep the assumed turret, so their comparison stays valid.

## What the bed is made of

![Bed and what each part is worth](bed_sweep.png)

The model of the bed used to leave out the openings for sand, cables and spindle motor, the thread bars, the plates below the tailstock and most of the side walls, and it treated the
bed as one rigid lump when it vibrates (issues 19, 122). All of that is in now, from the same numbers as the drawings. The unchanged design then gave:

| Calculated | old model | same design, all parts in | changed design |
|---|---|---|---|
| Stiffness at the tool X / Y / Z, N/µm | 6.5 / 4.7 / 5.9 | 6.5 / 4.6 / 6.2 | **6.8 / 5.0 / 6.5** |
| Bed's part of the flex in Z, µm/kN | 62 | 52 | 44 |
| Chatter-free depth, mm | 1.23 | 0.95 | **1.29** |
| Structure, kg | 58 (9 kg left out) | 68 | 66 |

The headstock tilts on the 5 mm face: that alone was more than half of the bed's flex along Z. Three changes (issue 66):

- **A steel bar 150 x 144 x 12 mm behind the face below the headstock**, glued like the thread bars. The four screws of the headstock now have 16 mm of thread. 2 kg.
- **A tab on every cross plate, folded against each bar it passes.** No weight, + 5 % in Z.
- **Side walls 2 instead of 3 mm.** 3.2 kg less, nothing gets softer.

Not worth it: thinner cross plates or a thinner face cost more stiffness than weight, thicker thread bars and side plates of the headstock bring almost nothing. The cross plate at z 530 does nothing for the
tool; it carries the bed below the parked tailstock. A face of 6 mm would bring 5 % for 4.9 kg. The bare side walls ring at 23 and 26 Hz, lid, tub and sand should hold them, which the model does not count. `python3 -m design.bed_sweep`.

The table shows the bed with the turret of that time; with today's turret and the [larger bays](#heat-of-drives-and-spindle-motor) it is 6.9 / 6.0 / 6.8 N/µm. R01, R02, R03 (11.5 / 8 / 8 N/µm) and the 45 kg are still **missed**. A steel turret housing, a 6 mm face and 4 mm cross plates
together would reach 8.1 along Z, for about 10 kg more, and 6.8 along Y.

### Glue

![Stiffness over the temperature of the glue](glue.png)

Choice: **Araldite 2015-2**, a two-part paste, data in [`params/glue.yaml`](../params/glue.yaml) (read in Huntsman's data sheet). Its shear modulus is 861 N/mm² at 23 °C, 577 at 50 °C and 29 at 75 °C, so the 600 of the bed
model hold up to 48 °C and stay (`python3 -m design.glue`). A force of 1 kN at the tool pulls at the worst spot of a seam with 2.8 N/mm² (calculated); a seam that has set for 7 hours at 23 °C holds 10 N/mm² (read).

- The bed must stay below about 60 °C: no powder coat or other paint from the oven.
- Working time is 30 to 35 minutes for 10 g, so the seams are glued in more than one go or by two people. Warming to 40 °C shortens the wait from 7 to 2 hours.
- Not known: strength on zinc-coated sheet and after weeks in water, which the sheet shows as charts only, creep under a lasting load, and the price by the kilogram. The covers have no glued seam that carries a load.

### Screwed joints

![Screwed joints beside the other parts](bolted_joints.png)

The model holds turret, slides and chuck on their faces as if the screws made them one piece. `python3 -m design.bolted_joints` checks that with the closing of two ground steel faces, 0.6 p^0.4 µm with p in N/cm²
(Weck/Brecher, Werkzeugmaschinen 2, pp. 38 to 40; even pressure and torque factor 0.2 assumed; the aluminium housing of the turret is taken as steel, so its joint is a little softer). The four joints together give way by 3.2, 4.3 and 1.4 µm/kN in X, Y and Z, so the lathe would have 6.8 / 5.9 / 6.7 instead of
6.9 / 6.0 / 6.8 N/µm. Larger or more screws are therefore not worth it. The figures elsewhere stay without these 2 %.

The face between chuck and flange tilts with 7.0e6 Nm/rad, about 70 times stiffer than the 1.0e5 assumed for the whole chuck. If the chuck is as soft as assumed, that comes from its jaws and their guides, not from how it is mounted. Only a measurement shows it (#215).

## Room for a milling head

![Room for a milling head](milling.png)

`python3 -m design.milling`: the turret comes off with its four screws M8, and a plate with a small milling spindle goes onto the same threads of its foot, for cross holes, flats
and keyways. The room for a spindle of 52 mm with ER11 collet is free in the cutting, scanning and tailstock positions; the cutter reaches the axis of the work from 31 to
270 mm from the jaws and goes 20 mm deep before the collet nut touches. Sizes in `params/milling.yaml`, assumed. Not designed: the head itself, its stiffness, its cable and a brake that holds the lathe spindle.

## Shipping

![On a half pallet](photo_packed.png)

`python3 -m design.packing`: the machine lies on its feet on a half pallet (800 x 600 mm), assembled and wired, 793 x 589 mm, about 200 kg packed and 842 mm high
(estimate from the CAD volumes). Under every foot lie a 3 mm steel plate and a foam pad of 90 x 90 x 50 mm (Plastazote LD70). A screw goes through foot, pad and deck; its head can move down
below the deck when the foam gives way. The screen lies face up on four foam pads on the roof, and two belts around the machine hold it. The screws of both end covers are
countersunk (M3), so nothing stands out at the ends: 3.7 mm are left at each, enough for a hood of 3 mm cardboard with 0.7 mm to spare. That is tight, so the machine must stand in the middle of the pallet.

The packed machine tips at 27.1° sideways; the tip test for goods on skids asks for 22° (ISTA 3B, public overview). In a truck it tips at 0.51 g sideways and 0.85 g towards an end,
against 0.5 and 0.8 g (EN 12195-1, unverified): hardly any margin sideways, so the carrier must strap it.

![Flat drop of 76 mm](packing_drop.png)

Flat drop of 76 mm (the same test), peaks calculated:

| | without foam | on foam | allowed |
|---|---|---|---|
| Machine | 40 g | 7 to 9 g | |
| Drives | 56 to 64 g | 7 to 9 g | 10 g: transport class 2M4 of IEC 60721-3-2 |
| Screen | lies face up on foam, its load on the roof stays below 650 N | 12 to 15 g | 50 g: data sheet of a like panel (AUO G156HAN02.3) |

- The 20 g named here before were the mean over a stop of 4 mm (assumed). If wood and feet spring instead of crushing, the peak is twice that. That is far too much for the drives, so the foam is needed.
- "On foam" gives both ends of a range: foam as stiff as in its data sheet, and 1.5 times stiffer in a fast blow (assumed). The pads are pressed by up to 52 %; the data sheet ends at 50 %.
- The maker of the drives names no limit for shocks. The class stands for a pulse of 11 ms; on foam it lasts about 50 ms, which makes no difference for parts that swing faster than about 100 Hz. The drives on
  their 1.5 mm sheets do so at 117 to 160 Hz, closer to that limit than with 2 mm (180 to 247 Hz). Parts inside the drives are not known. Their upper screws (M4) are pulled with at most 83 N.
- The roof takes 458 N, about 106 N/mm². The joint at the post sees 205 N/mm² in its pin and 34 N/mm² in its bushes.
- Not in it: a drop on an edge or a corner, shaking, creep of the foam, and the machine as a flexible body. No tip, drop or shaking test has been made.

### Transport lock of the slides

![Red bar between chuck and turret](photo_transport.png)

A red bar of bright steel, 20 x 120 mm, stands in boring bar station 8 of the turret, and the chuck is closed on it. It ties both slides to the spindle and needs no hole, thread or
bracket in the machine. About EUR 2.60 with paint and tag, calculated with assumed rates; packing material, so like foam and pallet not in the cost of the machine. `python3 -m design.transport`:

| | load | what holds it |
|---|---|---|
| X slide, 11.1 kg on 45° | 652 N in the drop on foam (8.5 g) | the bar with 40 N/mm² (S235 yields at 235), bending by 0.02 mm. The brake of the X motor alone would hold too, up to 21 g |
| Z slide, 29.3 kg, motor without brake | 230 N when the truck brakes (0.8 g); friction alone holds about 100 N (assumed) | two set screws M8 in the station, 5 Nm: 1.9 kN. Each jaw of the chuck must press with 510 N |

- The clamped turret takes the load with 2.9 of its 8 kN, the front bearing of the spindle sees 1 % of its static rating.
- Friction 0.15 between bar, jaws and screws and the 5 Nm are assumed. Without foam (40 g) the bar would hold (188 N/mm²), but the seat of the turret would open.
- Parked for shipping: tool plane 40 mm in front of the jaws, X at -32 mm, station 8 at the work. Tool 8 and its sleeve travel in the tool box; no other part touches (checked in the CAD).

### What the packing costs

About **EUR 71** per machine without VAT and freight, not in the price of the machine (`params/packing_prices.yaml`, 2026-12-26):

| | EUR | |
|---|---|---|
| Foam under feet and screen (Plastazote LD70) | 26 | sheet price read, cutting assumed |
| Cardboard hood | 18 | read for the nearest standard box, one made to size should cost less |
| Half pallet | 11 | read |
| Six steel plates | 7 | calculated |
| Two belts | 3 | read |
| Screws, film, drying agent | 5 | assumed |
| Red transport bar | 3 | calculated |

### Unpacking

1. Take off hood, belts, screen and foam. Screw the bracket of the screen (it lies in the chip drawer) to the right side, plug in the three cables that come out at the right edge of the rear cover and screw the screen on. Open the lid (without current: pull the rubber plug in the right plate and push a 5 mm pin in, [safety.md](../docs/safety.md)).
2. **Take out the red bar before the first switching on**, a tag on the mains plug says so: open the chuck with its key, push the slide slowly to the right by hand until the bar is out of the chuck,
   loosen the two set screws of station 8 and pull the bar out to the left. The brake keeps the X slide where it is. Keep the bar for the next move.
3. Put the lathe on its bench with the two lifting bars ([moving.md](../docs/moving.md)), then fill sand and coolant.

To move the lathe again: tool 8 out, station 8 to the spindle axis, chuck open. Send the slide out until the tool plane stands 150 mm in front of the jaws: at the parked place only 48 mm are left between jaws and disc, and the bar is 120 mm long.
Push the bar into the station from the left and tighten its two set screws. Move slowly to 40 mm in front of the jaws, so that the bar enters the chuck, close the chuck on it by hand, then switch off.

## Seal

EPDM profiles sit on the edges of both side walls under the lid, on the tub, on the back sheet under the lid, between tub and walls, and behind the rear cover. The lower edge of the
lid is folded inwards and drips into the chip drawer, so the tub comes out only with the lid open. Bulb 9 mm, pressed to 7 mm (assumed).
With 0.2 mm leaks along 5 m (assumed) instead of 2 mm gaps, the sound at 1 m falls by about 4 dB.

![Back with its cover](photo_back.png)

## Lid

![Lid, back sheet and cable chain trays before and after](../../docs/images/issues/lid_hinges.png)

Three rolled hinges of 140 mm with four blind rivets on each side carry the lid (6.7 kg with window and handle). It opens 78°. Two gas springs of 100 N (15 mm tube, 110 mm stroke) hold it.
All forces calculated in [`enclosure.py`](enclosure.py) (`lid_forces`), friction left out:

| Lid at | Weight turns it shut with | Springs open it with | Push at the handle |
|---|---|---|---|
| 0°, shut | 20.6 Nm | 8.3 Nm | 20 N up |
| 40° | 22.0 Nm | 20.3 Nm | 3 N up |
| 72° | 15.6 Nm | 18.2 Nm | 4 N down to close |

So the lid stays shut by itself, needs one hand, and rises by itself from about 52° on. The screen stands beside the lid and stays where it is.
The back of the machine is one sheet from the bays to the hinges; before it was two pieces that nothing held. Sizes of hinge and springs follow parts in shops, their prices are assumed.
If one spring fails, the other cannot hold the lid open: check both when the lid feels heavy.

## Screen

`design/display.py`: aluminium case with 344 x 194 mm visible area, fixed to the right side of the machine and leaning back by 12 degrees (decided 2026-12-26, before it hung on a swivel arm).
It stands beside the lid, which opens past it. In use the machine is about 1.2 m wide.

![How far the screen gives way](screen_flex.png)

One sheet of 3 mm holds it (`post_bracket`, 2.5 kg): a level shelf runs along the side wall to the bed and out behind the case. One leg stands on the wall, one leans on the case, and a tab
of the first lies behind the second under the same screws, so the corner is closed. Four of its six screws M6 sit in nuts in the 2 mm wall, the last two in the angle that is glued into the bed.
These two matter: a smaller bracket that only held on the wall moved 20 mm at the corner under 50 N, because the wall bent.

`python3 -m design.screen_flex` (shell elements, wall included, mass of the screen 4.3 kg assumed, nothing measured): own weight lowers it by 2.9 mm, 50 N on the outer corner move it by 1.7 mm, first
vibration at 9 Hz. Somebody who leans on it with 250 N can leave a small dent: 345 N/mm2 at one spot.

The three cables of the screen (picture, touch, controls with 24 V) leave the rear cover at its right edge and go around the corner outside, so no wall has a hole for them
([cables](../docs/cables.md)). For shipping the bracket goes into the chip drawer and the screen lies face up on foam on the roof. The buyer fits ten screws and three plugs. Not detailed: how the glass is sealed.

## Spindle drive

![What the motor can cut](spindle_drive.png)

Motor A6M100-1500H2A1-M17 (1.5 kW, 4.78 Nm, chosen by the owner), toothed belt HTD 5M, 15 mm wide, 32 : 48 (45 teeth are not sold as a stock part), so 6.1 Nm at the spindle up to 2000 rpm and 1.28 kW above, with the 10 % the maker takes off for the oil seal
(`python3 -m design.spindle_drive`). A higher ratio would push the back-EMF at 3500 rpm over the 220 V supply. Peak torque is not used here; the drive manual
allows 1.2 times the rated load for 230 s and 1.5 times for 30 s ([motor_options.py](motor_options.py)). The cutting force is therefore at most 307 N on 40 mm and 123 N on 100 mm. The load case `steel_rough` (7.0 Nm) is a short overload, `steel_peak` (16.4 Nm) is out of reach and stays as
a strength case; `steel_day` is the most the motor holds all day. From standstill to 2000 rpm takes 0.23 s, to 3500 rpm 0.47 s (rotor through the belt, chuck, shaft and bar; losses not counted). In steel the motor holds 0.9 mm depth at 40 mm diameter and 0.35 mm at 100 mm (0.15 mm per turn), and drills up to 10 mm. The motor loses about
140 W at full load (estimate), its air is described under [Heat of drives and spindle motor](#heat-of-drives-and-spindle-motor).

## Speeds and ramps

![Limits of axes and spindle](motion.png)

Rapids 10 m/min and 2 m/s² on both axes, spindle 2000 rpm/s (0 to 3500 rpm in 1.75 s). Chosen in [`params/motion.yaml`](../params/motion.yaml), checked by
`python3 -m design.motion` against the real motors and screws: X needs 0.44 and Z 0.51 of the motor's continuous 1.27 Nm, the Z screw turns at 80 % of the limit
taken for its nut. The motor keeps the spindle ramp at every speed with a steel part D100 x 100. Friction, the nut's limit and some masses are assumed.
[`motion.json`](motion.json) also gives travel, machine zero and chuck size: the simulator and IntuiCAM's machine profile copy it.

### Spindle and headstock with makers' parts

![Exploded view of spindle, headstock, encoder and spindle drive](exploded_spindle.png)
![Section through spindle and encoder](spindle_section.png)

`params/spindle.yaml` holds every dimension with its source, `design/spindle.py` draws the parts, `python3 -m design.spindle` prints the limits,
`python3 -m design.spindle_section` the section and `design/exploded.py` the parts apart. In the machine all of it is tilted by 45°.

| Part | Model | Read from |
|---|---|---|
| Spindle bearings | 2 x SKF 32012 X, 60 x 95 x 23, back to back | bearing data sheet values, Timken X32012X as second source |
| Nut and washer | SKF KM 12 (M60 x 2) and MB 12 | seller's pages; slots and tab from handbook values, unverified |
| Chuck | Paulimot 4031 (pattern K11-100): register 72, 3 x M8 on 84, body 55, 74.5 with jaws | seller's page, two tables of the pattern |
| Spindle motor | StepperOnline A6M100-1500H2A1-M17: flange 100, pilot 95, holes 9 on 115, shaft 24 x 45 | drawing A5981 |
| Spindle encoder | Omron E6B2-CWZ6C, 600 pulses, A, B and index: 2400 counts per turn | Omron data sheet |
| Drive belt | 710-5M-15, stock pulley 32-5M-15, second pulley cut from the toothed bar with 48 teeth | Lenze Selection, SIT tables |
| Encoder belt | 400-2GT-6, 100 : 100 teeth | profile only; stock not checked |

How it goes together:

- **Shaft.** One piece with the flange for the chuck. The outside of the flange is the reference ring of the scanner. Bearings sit against a shoulder of 68 mm and are set by the nut at the rear.
- **Chuck.** Three studs in the chuck, three nuts behind the flange, tightened to 15 Nm. That bulges the reference ring by 2.4 µm beside each stud (calculated, `python3 -m design.flange`), so the ring is measured in with the chuck mounted and its nuts tight. Taking the chuck off and on again may change it by 0.7 µm if the nuts end 30 % tighter or looser; the scanner rejects a ring from 2 µm on (issue 114). There are 10 mm behind it, so a flat 13 mm spanner fits; pull the chuck forward by 4.5 mm and the nuts go on from the side.
- **Seals.** Front: a cover with a 0.25 mm gap to the shaft, two grooves and a drain at the lowest point, held by a snap ring. Rear: a pot over the nut. No rubbing seal: the shaft runs at 12.5 m/s there.
- **Pulley.** Spacer, encoder ring and pulley are pressed against a step of the shaft by a ring with six M4 screws. Friction holds 66 Nm, the peak of the motor is 21.5 Nm at the spindle. No key.
- **Belt tension.** The motor slides in slots of its plate, 4 mm towards the spindle to put the belt on. No idler.
- **Encoder.** Behind the headstock, its body looking through the rear plate, driven 1 : 1 by its own belt, so its index comes once per turn of the spindle. It runs at 35 kHz of 100 and 3500 rpm of 6000. Belt and pulleys run in a closed
  room between side wall and headstock. Its cable goes through the wall into the dry left end and on to the bays.

The bearings carry at their pressure centres, 2 mm inside the back faces, 118 mm apart. With this, the hole for the encoder and the new place of the motor, stiffness stays as it was: 6.4 / 4.6 / 5.7 N/µm, chatter-free depth 1.17 mm (1.16 before).

Assumed: rollers and cage of the bearings, pockets and key length of the motor, shape of the jaws, whether the encoder shaft of 15 mm counts from the face or from the boss (both fit).
Still open: preload value and how to measure it, fits (chosen, tables unverified), run-out, thread depth in the chuck, and the points in the issues.

## Heat of drives and spindle motor

![Air through the bays](heat.png)

`python3 -m design.heat`, sizes and sources in [`params/heat.yaml`](../params/heat.yaml). Calculated, nothing is measured.

| | Heat at rated load | Air | Warmer than the room | Full power up to a room of |
|---|---|---|---|---|
| Spindle drive | 89 W | 23 m³/h | 12 K | 31 °C |
| X and Z drive | 66 W | 21 m³/h | 10 K | 33 °C |
| Spindle motor | 140 W | 25 m³/h | 18 K when it leaves, half of that around the motor | 31 °C |

- **Before**, the bays were closed and the drives were drawn smaller than they are. Closed, the spindle drive would have heated its bay by more than 100 K; its maker allows 55 °C and takes 10 % off for every 5 K above 45 °C.
- **Now** the drives stand upright with their real sizes, and a fan of 60 mm for each bay, held by a sheet on the back wall, blows the air out through slots of 4 mm in the rear cover, too narrow for a finger. Two bays take it in through a filter mat low in the cover. The bay beside the headstock has the small
  electronics; its fan draws air through the slots of the left cover, along the spindle motor and through a duct in the cross plate. All of it is room air, none comes from the wet side.
- **Price:** three bays instead of two and the hole for the duct make the lathe softer: 0.9 % in X, 1.4 % in Y, 2.4 % in Z (7.0, 6.2 and 7.05 N/µm after that) and 3 % less chatter-free depth. 52 kg of sand fit instead of 61.
  The parts of the machine cost EUR 15 more, with the fans.
- **Open:** the maker asks for 50 mm of free air above and below each drive. The spindle drive has 66 above, but the mains board (before: the contactors) right below it, the axis drives only 21 below and a sloping ceiling above; the plugs in front of the drives have 21 to 27 mm. The first
  machine needs a thermometer in each bay. The heat of the small electronics (35 W) is assumed, and the loss of the drives comes from another maker's table. Since the bays share one open channel, their fans may draw warm air from each other; the numbers count each bay alone. The mats need changing; at twice their resistance the limits above still hold.

## Coolant and chips

![Where it drains](flow.png)

Everything that falls inside runs into the chip drawer, drips through its slots into the settling tank, over a weir through a filter to the pump. At
5 l/min, round aluminium grains down to 27 µm and steel down to 13 µm settle in even flow (ideal).

`python3 -m design.flow` fills the whole machine with cubes of 2 mm and lets water run over floors, down walls and under covers, with the lid open and rain on
every surface, the hardest case. An older check saw the machine only from above, took covers for dams and missed the leaks. Calculated, not tried with water:

| Position | reaches drawer or tank | stays behind | touches the Z rails | the X screw | the X rails |
|---|---|---|---|---|---|
| turning, boring | 100 % | 19 ml | under 0.01 % | 0.4 % | none |
| with tailstock | 100 % | 22 ml | 1.2 % | 0.4 % | none |
| scanning | 100 % | 24 ml | 0.02 % | 0.3 % | none |

Before, 96.5 % came back and 80 to 150 ml stayed. What is counted at the X screw runs over the housing of its bearing block BK12; screw, nut and lock nut stay dry, and so does the belt of the X motor (0.13 % before its cover). Water that drips off that cover now lands on the lower run of a plastic cable chain (0.2 %).

![Slide pulled back for the scanner, before and after](../../docs/images/issues/slide_covers.png)

A second bellows covers the lower ends of the X rails in every position (issue 140). A longer sheet instead would have met the column of the tailstock when the turret goes down. The bellows ends on a sheet 8.5 mm in front of the saddle and folds 5.8 : 1. Its cloth lies closer to the cut than the others and has to stand hot chips (not tried).

What closed the leaks: a strip on the sliding cover beside the rear Z rail and a rim on its left end, slots in the foot of the fence, lips on the ramp, a rubber
gutter at the right wall, a drip edge that reaches 27.5 mm into the drawer, a tub edge that slopes inwards, rubber stops at both ends of the drip edges, and caps on the
sunk screws of the Z carriages. The pool in the turret enters at the bore of the ball plunger; the turret design seals it with thread sealant, the model does not show that.

### Coolant line and cable chains

![Coolant line](coolant.png)

`python3 -m design.coolant`, sizes and sources in [`params/coolant.yaml`](../params/coolant.yaml). Everything is calculated, nothing was pumped yet.

- **Pump:** 24 V, under water in the clean end of the tank (DC40 class, 7 m head, 11 l/min free). In this line it gives about **3.1 l/min** at 0.5 bar, 4.6 m/s from two bores of 3 mm.
  At full cutting power the water comes back 6 K warmer. The curve of the pump between its two end points is assumed straight.
- **Two jets** on one bent steel tube that moves with the turret but does not turn: one onto the work beside the outside tools, one onto drills and bars. The cutting faces look down, so chips fall
  away and the jet comes from above, onto the side of the edge. The tube stays 5 mm outside the circle of the turning tools.
- **Hose** Festo PUN-H 8 x 1.25, one piece from the bed to the turret. It rolls between the two turret cables, runs over the X motor, through a chain, and through a pipe in the sand to the front of the bed. Tightest bend 21 mm, as the maker allows.
- **Coupling** at the front edge of the bed: it closes when the tub slides in. The line runs empty through the pump when that stops.
- **Two chains** 15 x 20 mm inside with 38 mm bend (no brand, 20 x 29 mm outside; many copies bend at 27 or 28 mm, which is too tight) instead of one: X motor and hose to the left, scanner and turret to the right. A wider bend does not fit between bed and roof. Two pipes lead the cables from the strip
  below straight into the bay with the axis drives. The trays under the chains come off to fill the sand.
- **Cables:** all of them bear the 38 mm (params/coolant.yaml). The tightest is the scanner's supply cable, igus CF10.01.12, with 37.5 mm (#143).
- All cables between the plugs, through the chains and into the bays: [docs/cables.md](../docs/cables.md).

### Splash and thrown chips

![Splash with the lid closed](splash.png)

`python3 -m design.splash`: drops leave chuck (3500 rpm, 20.5 m/s at the jaws) and work along the tangent, chips leave the edge with at most 5.8 m/s. Each flies with air drag until it hits something, then the water runs on
as above. With the lid closed nothing leaves the machine and all water comes back to the drawer. With the tailstock 1.4 % of the drops off the chuck hit the open Z rails and the Z screw and 4 % run over the rails; 0.3 % hit the cable chains. No drop and
no chip reaches the X rails since the bellows cover them. Most chips land on the sloped covers, not in the drawer: the coolant has to wash them down.
Not in it: mist, drops that burst on a wall, long chips, and whether the window holds a thrown part (ISO 23125, needs a specialist).

## Sand

Six plugged openings of 24 mm sit in the dry strip under the cable chains. 36 l of cavity take about 52 kg dry sand; about 1.5 l stay empty between
the cones (35° angle of repose). Its weight, without the space of the bays, moves the Z rails 1.5 µm out of plane and
0.1 µm out of parallel; the maker allows 23 and 20 µm (`python3 -m design.mounting`, sand without wall friction).

![Section](enclosure_section.png)

## Mounting of guides, screws and bearings

![Rails, screws and motors without covers](photo_mounts.png)

| Part | Maker's rule | Here |
|---|---|---|
| Z rails HGR20 | thread at least 2 x d (M5: 10 mm); end distance 7 to 53 mm | steel bars 30 x 12 glued behind the 5 mm sheet, 16 mm after milling; 10 mm |
| Shoulder at the master rail | at most 3.5 mm high for HG20, 3.0 mm for HG15; press the rail against it, tighten in three steps | strips 12 mm wide glued on before milling, edge milled together with the rail seats; on the downhill side in Z, so the weight of the slides rests against it |
| Second rail, no shoulder | align with a dial gauge or the saddle | cost has 20 min for it |
| Rail tolerance, HG20 ZA at 134 mm | parallel 20 µm, height 23 µm | faces milled in one clamping to 15 µm |
| Ball screws | axial load only; fixed bearing at the drive, supported at the other end | BK15 and BF15 in Z; BK12 and a plate with a 6000 bearing in X |
| Nuts | flange square to the axis, room for 44 mm (SFU2005) and 40 mm (SFU1605) | axes raised to 28 mm over the bed and 25 mm over the saddle; Z nut sits in a window of the saddle |
| Spindle bearings 32012 X | shaft shoulder at least 68, housing shoulder at least 85 mm; shaft k5 for precision spindles | back to back, 68 and 85 mm, set by a nut at the rear |

All models and sizes: [bought-parts.md](../docs/bought-parts.md). Sources: HIWIN Linear Guideway Assembly Manual, HIWIN ballscrew assembly instructions, HIWIN support units, Sorotec ball screw sheet, Timken 32012X page,
JTEKT table 9-6. Still open: preload value and run-out checks of the spindle. The window in the saddle is not in the stiffness model.
The X motor now sits beside the slide and drives by a belt.

## Vibration and sound

![Vibration](vibration.png)

`python3 -m design.vibration`, calculated with 3 % damping and assumed feet:

| | empty | 52 kg sand (mass only) |
|---|---|---|
| Machine rocks on its feet at | 31 Hz, 1870 rpm | 29 Hz, 1720 rpm |
| Tool against work, balanced chuck (G 6.3, 72 g mm) | 0.52 µm | 0.47 µm |
| Tool against work, 1 kg part 0.5 mm off centre | 2.3 µm | 3.1 µm |
| Headstock, same part, mm/s rms | 14 | 11 |
| Cutting force varying up to 3 times per turn, factor on the static bend | 1.50 | 1.52 |

Rocking carries less than 0.1 % of the flexibility between tool and work, so it shakes the bench more than the cut. Parts that are off centre need less
than about 1700 rpm. Tub, lid, tailstock details and drive module are not in the mass; the mode falls further with them.
Not covered: belt teeth, motor torque ripple, interrupted cuts, damping by sand.

Sound at 1 m, **from assumed source levels, ±10 dB**: about 51 dB(A) cutting with the lid closed, 74 with it open, 43 without a cut.

## What it costs

![Every euro](machine_cost.png)

`python3 -m design.machine_cost`: about EUR 3662 per machine (4040 before the first round of cost cutting) at 100 pieces, without assembly, testing, freight and VAT. 19 sheets at prices read online (`python3 -m design.sheet_prices`), no written quotes yet. What changed, what is left and two smaller lathes: [cost-options.md](../docs/cost-options.md).

## Why X keeps its belt

![X motor beside the screw and in line with it](x_motor_in_line.png)

In line with the screw, the motor would stick 58 mm through the roof and 35 mm out of the back (calculated from the model), at every slide position, and stand in the way of the cable chain. The housing would need about 41 mm more depth and 63 mm more
height and no longer fit a pallet of 800 x 600 mm. A coupling would save about EUR 7 (assumed prices).

## Flat patterns for quotes

![Flat patterns](flat/flat.png)

`python3 -m design.flat` writes a DXF file per sheet part to [`flat/`](flat/), with sizes, weights and bends in `flat.json` (needs `manifold3d`). Shapes come from the solids
of the model, bend allowance after DIN 6935. **For quotes only:** inner radius = thickness, glue flanges of 20 mm and corner reliefs are assumed, holes that are drilled after milling or bending stand on the layer DRILL. Openings keep the distance from the bends that a maker asks for (5.8, 8, 11.6 mm for 1.5, 2, 3 mm steel). The exceptions stand with their reason in `MAY_DISTORT`: passages for cables, hoses and sand in the cross plates among them; holes that only let a screw through may turn a little oval.

![Covers, tub, motor box and trays](flat/covers.png)
![Coolant guides, covers of the drives, left cover](flat/guides.png)

The left cover is a face with a rim rolled around it, both welded.

### How the covers are held

One list in [`fastening.py`](fastening.py) makes the holes in the model, the holes in the cutting files, the screw heads in the overlap check and the column `held` in `flat.json`. Heads, nuts and rivet nuts
from makers' tables, unverified. A cover that comes off for service has screws; what stays is glued.

| Sheet | Held by |
|---|---|
| Foot of the scanner | slides to two stops: shoulder screw and hand lever M6 in slots, threads in the saddle |
| Sliding cover (apron) | 4 M4 from the sheet for the scanner cables (5 mm, 2 M5 into the saddle), rivet nuts in the apron. The foot of the scanner slides, so nothing hangs on it (#164) |
| Sheet for the cable chain, plate behind the X rails with the shelf for the turret cables folded from it, frame of the lower X bellows | 2 M4 each into the saddle |
| Strips over the X blocks | 2 M3 each, countersunk, into the ears of the turret foot |
| Cover of the X belt | 2 M5 into spacers of 30 mm that are the nuts of two motor screws |
| Cover of the Z drive | foot with 2 M4 into the bed, sealant on its other edges |
| Rear cover | 8 M4 with spacers of 25 mm on the back wall; the back sheet has 9 mm holes for the upper four |
| Carrier of the electronics, holders of the fans | 4 and 2 x 2 M4 into the back wall |
| Left cover, right plate | 6 M3 with spacers of 28 mm, 6 M3, all countersunk; closed rivet nuts in the side walls |
| Shutter behind the bar opening of the left cover | 2 M3 countersunk from outside; the upper one comes out to turn it aside |
| Angles over the front feet | glue and 2 M3 countersunk from outside through the side wall |
| Latch of the lid, its magnet sensor | plate with 4 M3, foot with 2 M3, countersunk from outside through the right wall, hidden by the right plate |
| Holes for cables in bare sheet (spindle encoder, Z motor) | rubber strip pushed onto the edge, open so that it goes on after the cables |
| Back sheet | 4 M4 into the back wall of the bed, 2 M4 at the corners into tabs folded from the side walls (rivet nuts) |
| Lid | 3 hinges with 4 blind rivets 3.2 mm on each side; each gas spring on one sunk M4 through the side wall and one M4 through the lid, each in line with the force of the spring |
| Bracket of the screen | 4 M6 into nuts in the right wall, 2 M6 into nuts in the angle that joins wall and bed; 4 M4 into the case |
| Trays of the cable chains | 2 feet with an M4 each into the bed; they come off to fill the sand |
| Ends of the cable chains | 2 M4 each into the sheet for the scanner cables |
| Fence, gutter, chute, drip edges | structural glue under foot or leg |
| Ramp and its lips, motor chute, collar of the spindle, scanner pocket, lids of the headstock | bead of elastic sealant, can be cut open |

Two mistakes came up: the sheet for the cable chain had no slots for the two screws of the X motor bracket that pass through it, and the foot of the scanner had no cutting file.
The latch itself is screwed to its plate with the holes of the real part, which its maker does not show.

![Headstock with its flanges, turret foot with the X nut](screws.png)

The side plates of the headstock have flanges to both end plates and to the bed. Eight screws M5 from inside hold the box together and four hold it on the bed while the glue cures; the glue carries the load, as in the stiffness model. The X nut sits
with two screws M5 on its block (cutting presses its flange onto the block), and the block with four M4 under the turret foot.

What unfolding the parts showed:

- The sand openings ran 4 mm into the bend at the back. They are now 24 mm wide instead of 36 and stand 10 mm clear of it.
- One row of slots in the chip drawer ran through its front fold. The slots are now 56 instead of 60 mm long and clear of both folds.
- The box of the spindle motor can not be folded in one piece; it is made of two halves and an end.
- Lid, tub and covers were priced at 2 mm but drawn in 1.5 mm; the price now follows the drawing.
- Motor box and trays are glued only to the edge of the sheet they pass, 3 and 5 mm wide instead of 20; the stiffness falls by less than 1 %.
- The side walls are larger than the bed, so they can not have flanges. Eight loose angles hold them.
- The cross plate at z 274 has no room for its flange beside the bays (12 mm between them), so 200 mm of its joint to the back wall are missing.
- The opening for the spindle motor in the cross plate at z -138 reaches the fold of its front flange.

## Look

An homage to German machine tools of the 1950s to 1970s: reseda green (RAL 6011, the machine paint of DIN 1844 according to a secondary source, unverified), cream inside,
bright bars with black balls, a hand wheel, a dial and a name plate. Modern: one slanted profile, flush modules, one bright line, large window.
The pictures are renders of the CAD bodies (`design/photo.py`); the electronics are placeholders.

## Checks

`python3 -m design.fit`: no overlaps in thirteen positions (turning, chucking, boring, scanning near the chuck, at the far end and of long parts, reference ring, [tailstock](../tailstock/README.md) at a long and at a short shaft, turret swing at two places), all parts, meshes compared with manifold3d. Overlaps below 4 mm³ are not reported. Least room to the lid 4.7 mm. The folded screen over the roof and the open lid beside the arm are clear too (enclosure parts only).

## Open

- The scanner stands as IntuiSCAN builds it, with its glands, cables and electronics box (`scan_head.py`, `params/scanner_head.yaml`). Every bend is 5 x d or more. The two outgoing glands of the box have to move to the face where the other two are: on the far face the turning boring bars would hit them. A 3 mm sheet beside the slide leads both cables to the cable chain; it is screwed to the saddle beside the scanner's foot, so its free end needs a second screw point.
- The X motor stops the slide at the right wall: the tool plane reaches z 335. The scanner looks 109 mm ahead of it, as close as a 90 mm drill allows while the disc turns (3 mm), so it reaches 151 mm from the jaws.
- **Parts from 150 to 200 mm (#164).** Tools and scanner ride on the same slide, so the scanner has a second place, 49.5 mm nearer to the tools: loosen the hand lever at its foot, push it to the other stop, tighten. The beam then runs 59.5 mm ahead of the tool plane and sees the whole part in one scan, from the jaws to 201 mm. Tools up to 33 mm in front of the tool plane (41 mm in front of the disc) may stand anywhere; only the drills are longer. **They stay in: the turret turns first.** On three of its eight places a tool up to 90 mm long and 16 mm thick passes beside the housings of the scanner, counted in stations after the one at the work: 2 (34 mm of air), 1 (17 mm) and 5 (8 mm). `scan_head.turn_for_scan` gives the station to turn to and what has to come out:

| Long tools in | Station turned to the work | Comes out |
|---|---|---|
| none | any | nothing |
| one, in station s (the Intui set: the drill in 6) | s - 2 (4) | nothing |
| two opposite each other, s and s + 4 | s - 1 | nothing |
| two neighbouring bores, or more than two | so that most stay | the others |

  Order: turn the turret, stop the spindle, push the scanner, scan, push the scanner back, only then turn the turret again. With the scanner in front the turret must not turn while a long tool is in. In one scan the ring behind the chuck is not seen, so lengths count from the front face of the part and run-out against the spindle is not measured; who needs both scans the first 150 mm from the normal place too and joins them (`intuiscan extend`). How well the foot comes back to its stop is not known. Longer parts: turn the part around and join two scans (IntuiSCAN 191).

![What the scanner reaches](scan_reach.png)

![Both places of the scanner on the slide, slide at its far end](scan_places.png)
- The tool tip travels from X -35 to 65. Drills need -32 to stand on the spindle axis, the bar for M3 threads -33.3.
- Stiffness along Z is below the target.
- Cutting files for version 3 (issue 27); the version 2 files were removed.
- Safety: lock of the lid, stop circuit, window class and brake of the X slide are in [safety.md](../docs/safety.md), with what is still open there.
- Tipping, how the pane is held at its edge (ISO 23125, needs a specialist), noise, mist, glue ageing.

`python3 -m intuilathe.scorecard design`, `python3 -m design.simulation`, `python3 -m design.fit`,
`python3 -m design.flow`, `python3 -m design.splash`, `python3 -m design.coolant`, `python3 -m design.mounting`, `python3 -m design.photo export closed`
