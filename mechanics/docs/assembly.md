# Assembly

How the lathe goes together, in eight stages. **A plan**: nothing has been built, no step has been tried, and no time has been measured. The first machine will change it.

![The eight stages](../design/assembly.png)

*Renders. Each picture shows everything up to that stage; which body belongs to which stage stands in [`design/assembly.py`](../design/assembly.py), and a test keeps the list complete.*

What to buy and make: [parts-list.md](parts-list.md). Cutting files: `python3 -m design.flat`. Sizes of screws at each cover: table ["How the covers are held"](../design/README.md#how-the-covers-are-held).

**Gauges:** flat plate of at least 800 x 600 mm, dial gauge of 1 µm on a magnetic foot, straightedge of 500 mm, test bar for the spindle, torque wrenches 1 to 25 Nm, micrometer.

## Tightening torques

| Screw | Torque | Where from |
|---|---|---|
| Rails, M5 on Z and M4 on X, into steel | 8.8 and 4.1 Nm | [THK, table for rails in steel](https://www.thk.com/eu/en/products/lm_guide/maintenance/0004/); HIWIN's own table not read, so check it for the rails you have |
| Nut on the ball screw, BK15 and BK12 | 8 and 6.5 Nm, set screws 1.5 Nm with a drop of adhesive | [HIWIN support units](https://www.hiwin.com/wp-content/uploads//hiwin-support-units.pdf) |
| Nuts of the chuck, M8 | 15 Nm | chosen, see [spindle](../design/README.md#spindle-and-headstock-with-makers-parts) |
| All other screws of class 8.8 into steel: M3, M4, M5, M6, M8 | at most 1.3, 3.0, 5.9, 10 and 25 Nm | [Bossard after VDI 2230](https://bossard.com/-/media/bossard-group/website/documents/technical-resources/de/f-048-de.pdf), friction 0.12 |
| Screws into rivet nuts, aluminium or plastic | less; take the maker's value of the rivet nut | not chosen yet |
| Set screws at the transport bar | 5 Nm | [transport lock](../design/README.md#transport-lock-of-the-slides) |

Both links were read by a program; compare with the data sheet that comes with the part.

## 1 Body, glued and milled

1. Grind or blast the bond areas and wipe them. Lay the bed sheet face down on the flat plate.
2. Glue and rivet in the thread bars, the bar below the headstock, seven cross plates and the three small ones below the tailstock, then the motor box, air duct, the three bays and the two pipes for cables. After that the floor and both side walls with their loose angles.
3. Leave it on the plate over night, or as long as the glue asks for.
4. Glue on the shoulder strip for the Z rails. Mill the seats of rails, headstock and tailstock and the edge of the shoulder **in one clamping**, drill and tap the holes. Rails need 15 µm over 400 mm.
5. Paint the outside. Faces towards the sand and milled faces stay bare. No oven: the glue does not stand 180 °C.
6. Put in the six plugs and the feet. The two front feet stand under the angles in the side walls (glue and 2 screws M3 each, from outside).

**Check:** straightedge and gauge along both rail seats, before anything is mounted.

## 2 Z axis and saddle

1. Press the first rail against its shoulder, on the downhill side, and tighten its screws in three steps from the middle outwards. Check it with the gauge.
2. Put on the second rail with loose screws, the four carriages and the saddle. Move the saddle from end to end and tighten the rail behind it. The maker allows 20 µm in parallel and 23 µm in height (HG20 ZA at 134 mm).
3. Ball screw: fixed bearing BK15 on the shaft, its nut only lightly. Fasten the nut to its block, both bearings on their shims, all loose. Move the saddle to each end and let the screw find its place, then tighten nut, block, BK15 and BF15 in this order ([THK's order](https://www.thk.com/eu/en/products/ball_screw/maintenance/0001/)).
4. Motor with its plate and coupling last. Leave the caps on the screws of the carriages for stage 5.

**Check:** the saddle runs by hand over the whole travel with the same light force.

## 3 X axis

The same on the saddle: master rail against its shoulder, second rail behind the turret foot, screw with BK12 and the plate with the 6000 bearing. Then the motor bracket, both belt wheels and the belt. The X slide falls when the motor has no current and the brake is off, so hold it.

## 4 Headstock, spindle and its drive

1. On the bench: press the outer rings of both 32012 X into the cartridge, back to back. Warm the front inner ring and push it against its shoulder (60 k5); the rear one slides (60 h5), because the nut has to move it. Grease, front cover with its circlip.
2. Set the bearings with the nut KM 12 at the rear. Turn the shaft in both directions all the time, so that the rollers go to their rib ([Schaeffler, mounting](https://www.schaeffler.com/remotemedien/media/_shared_media/08_media_library/01_publications/schaeffler_2/catalogue_1/downloads_6/mh1_mounting_angular_concept_de_en.pdf)). **How much preload is not decided yet.** Bend a tab of the washer into the nut. Slide the rear cover into its seat and hold it with the set screw M4. Later the cover, the nut, the rear bearing, the encoder and its belt can still be taken out to the left: take off the left cover, the drive belt and its wheel; the opening in the left wall is 104 mm wide.
3. Screw the box of the headstock together with eight M5 from inside, wet with glue, and set it with the cartridge on the bed with its four M5, also wet and only finger-tight.
4. Put the test bar into the spindle and the gauge onto the saddle. Move Z and turn the spindle by half a turn at each place: the mean of both readings counts, so the bar's own runout falls out. Bring the spindle to 10 µm over 100 mm in both directions, tighten the four screws, read again, let it cure.
5. Encoder with its belt, then spacer, ring and belt wheel with the end ring and six M4. Then the collar.
6. Spindle motor into its box from the left, onto its plate with loose screws. Put the belt on, pull the motor back in its slots, tighten.
7. Chuck with its three nuts.

**Check:** runout of the reference ring outside the flange; the scanner rejects a ring from 2 µm of change on.

## 5 Turret, tools and tailstock

1. The turret is put together on the bench ([turret](../turret/README.md)). Four M8 hold it on its foot; the rear cover goes on afterwards, because it closes over their heads. Seat of the disc: thin film of grease. Ball plungers with thread sealant.
2. Tailstock: rail with its screws and shims, body on the rail. Its sleeve is cast into the body on the test bar in the spindle, which sets height and direction ([tailstock](../tailstock/README.md)). So this comes after stage 4, never before.
3. Caps on the screws of the saddle.

## 6 Covers inside, coolant and scanner

1. Glue fence, gutter, chute and drip edges. Ramp, its lips, the motor chute and the scanner pocket sit on a bead of elastic sealant.
2. Coolant pipe through the bed, coupling at the front edge, hose over the slide, tube with two jets at the turret.
3. Sheets on the slides, both cable chains with their trays, the bellows.
4. Foot of the scanner with its shoulder screw and hand lever, then the scanner. It is set on its own bench first.

**Check:** pour water over everything with the drawer in place, before any cable is in. It must all come out in the drawer.

## 7 Electronics and cables

No end of a wire is made here: every cable comes finished, with its plugs on, and is laid in from behind ([wiring.md](wiring.md)).

1. On a bench: main board with its Linux module, 24 V supply and fan onto the carrier, wire and test them.
2. Drives, mains board and mains inlet into their bays, plug boards onto the drives, the other two fans on their holders.
3. Cables of the motors at the left: through the holes of the left wall and the wide opening of the motor box. Then the carrier over them, four screws.
4. Cables of the slides into the chains and over the fold of the bed. Pump and lid through their two pipes.
5. The short cables from bay to bay, protective earth to every metal part, then the straps.

Each cable with its ends and length: [cables-list.md](cables-list.md), routes: [cables.md](cables.md).

**Work on mains only by a qualified person.** Before the first switching on: protective earth, insulation and the stop circuit are measured ([safety.md](safety.md)).

## 8 Tub, lid, doors and screen

1. Rubber profiles on all edges, back sheet with the fixed halves of the hinges, lid, gas springs. The lid stays open only with both springs.
2. Latch and sensor from outside through the right wall, then the end cover over them. Drive cover on the left with its filter mat.
3. Tub with drawer, tank, basket and pump.
4. Screen on its bracket, its three cables around the right rear corner. Then the rear cover with its filter mats, eight screws. For shipping it comes off again: [shipping](../design/README.md#shipping).

## Before it leaves the workshop

1. Turn the slides, spindle and turret slowly by themselves with the lid shut. Press the stop button and open the lid in every state ([safety.md](safety.md)).
2. Limit the speed in the spindle drive itself: 3500 rpm at the chuck are 5250 rpm at the motor (belt 32 : 48). Set C03.26 = 0, C03.27 = C03.28 = 5250 and C06.03 = 5600 ([why](safety.md#speed-limit-in-the-drive)). Try it: ask for 3600 rpm with an empty chuck.
3. Run the spindle in steps up to 3500 rpm and watch the temperature of both bearings.
4. Turn a bar of 40 mm over 100 mm without the tailstock and measure both ends: that is the direction of the spindle against Z. Then with the tailstock.
5. Set the tools ([tool-setting.md](tool-setting.md)), turn the jaws, clean, pack.

6. Block each fan once by hand: the lathe has to say so and start nothing. Warm each thermostat with a hot air gun: both contactors must open.
7. Stick on the eight [labels](risk-assessment.md#labels). The shutter of the bar opening stays shut.

What the buyer does: [unpacking](../design/README.md#unpacking), [lifting and the bench](moving.md).

## Filling the sand

About 52 kg, filled once by the buyer through the six holes in the bed.

- **Take** washed, fire-dried quartz filter sand of 0.4 to 0.8 mm, as sold for pool filters. It is sold almost free of dust (from memory, unverified). Not play sand and not blasting sand: moist sand rusts the bed, fine dust harms the lungs.
- **Wear** a dust mask FFP2 or better. Fill slowly through a funnel, outdoors or with a vacuum cleaner at the hole. Do not sweep up dry what fell beside it.
- Tap the bed while filling, so that it settles. Top up, then put in the plugs.

## Still open

- Preload of the spindle bearings and how to measure it.
- The headstock is glued. If the spindle stands wrong after curing, nothing can be turned or shimmed (R17 asks for that).
- Glue, sealant, grease and rivet nuts are not chosen, so their times and torques are missing.
- Drawings: the [spindle, the saddle, the foot of the turret and the plates and blocks of screws and motors](../design/drawings/) the [turret](../turret/drawings/) and the [tailstock](../tailstock/drawings/) have them. Thread bars, shims and shoulders are plain bars; their sizes are in the STEP file.
