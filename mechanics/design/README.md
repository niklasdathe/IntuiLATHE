# The lathe, version 3: one glued sheet body with modules (2026-12-22)

All values are **calculated**; joint and chuck stiffness, shop rates and most prices are **assumed**. Nothing is built or
measured. How the bent sheet was chosen: [construction-methods.md](../docs/construction-methods.md).

![Closed](photo_closed.png)
![Open](photo_open.png)

## Body

One 5 mm sheet with two folds is bed face, back wall and front edge. Seven cross plates, a floor and two side walls are glued
and riveted in, face down on a flat plate; the face is milled afterwards. **No welds.** The side walls give the profile that lid, tub and
end modules share.

| | version 2, welded | version 3, glued |
|---|---|---|
| Stiffness at the tool X / Y / Z, N/µm | 8.0 / 7.5 / 9.3 | 7.6 / 6.3 / 8.4 |
| Chatter-free depth, mm | 1.3 | 1.1 |
| Structure, kg | 39 | 59 |
| Structure at 100 pieces, EUR | 233 | 417 (now also back wall, floor and side walls of the enclosure) |
| Lid, tub, covers, controls at 100 pieces, EUR | 358 | 687 (now also touch screen on its arm, bay doors, rubber seals, cable chain) |
| Together, EUR | 591 | 1104 |

The accepted limit of EUR 235 for the structure and the 45 kg limit are **missed**.

![Flex](simulation.png)

Glue lines: two-part epoxy, G 600 N/mm², 0.3 mm thick, 20 mm wide (assumed; hot, wet ageing not covered). On the version 2 bed, glue cost
4 % radial stiffness against welds, rivets every 40 mm 23 %, M6 screws every 60 mm 33 %.

## Modules

| Module | Holds | Comes off |
|---|---|---|
| Lid | window, handle | hinged at the back, opens the whole top |
| Tub | chip drawer (4.7 l) with slotted floor, settling tank (5.6 l), weir, filter basket, pump | pulls out to the front |
| Left cover, 22 mm | spindle belt, bar tube, room for the scanner's receiver | cover slides off |
| Right plate, 1.5 mm | closes the box of the Z motor and its belt | screws |
| Two bays in the back wall | spindle drive; axis drives, controller, power supply | flat doors on rubber |
| Screen | 15.6 inch touch screen, hand wheel, load dial, stop button | swings aside, folds onto the roof |

Both motors sit in closed 2 mm boxes inside the bed, glued into the cross plates. The flange of the spindle motor stands 22 mm inside the left wall, so only its
shaft and the belt lie outside. The Z belt runs inside the right wall through a slot at the end of the bed face; a sheet duct keeps the sand out of it. The bays lie
between the cross plates, so none of them is cut. Bars pass through the left cover and the spindle (bore 27). Cables run in a chain in the dry upper corner and
through a conduit in the sand.

## Size and working volume

| | first version 3 | compact | ready to go |
|---|---|---|---|
| Length x depth, mm (handles add 37) | 1138 x 542 | 928 x 518 | 791 x 518 |
| In the chuck | D100 x 100 | D100 x 100 | D100 x 100 |
| To the centre | D40 x 160 | D40 x 200 | D40 x 200 |
| Travel of the tool plane, mm | 230 | 270 | 270 |
| Stiffness at the tool, N/µm | 8.0 / 6.9 / 9.8 | 7.9 / 6.6 / 8.9 | 7.6 / 6.3 / 8.4 |
| Chatter-free depth, mm | 1.65 | 1.15 | 1.1 |

The radial target of 11.5 N/µm is missed. Chuck joint (assumed), screw, spindle, bearings, saddle and X blocks alone give about 12 N/µm, so a stiffer bed
can not reach it; the chuck joint has to be measured first.

## Shipping

![On a half pallet](photo_packed.png)

`python3 -m design.packing`: the machine lies on its feet on a half pallet (800 x 600 mm), screwed to it through the feet, assembled and wired. The arm with the screen
folds onto the roof. About 195 kg packed and 780 mm high (estimate from the CAD volumes). It tips at 0.56 g sideways, without straps. At each end only 4.5 mm are left, so
the ends get film and one layer of cardboard, no foam; whether carriers and drops allow that is open. At home: swing out the screen, fill sand and coolant.

## Seal

EPDM profiles sit on the edges of both side walls under the lid, on the tub, under the hinge joint, between tub and walls, and behind the bay doors. The lower edge of the
lid is folded inwards and drips into the chip drawer, so the tub comes out only with the lid open. Bulb 9 mm, pressed to 7 mm (assumed).
With 0.2 mm leaks along 5 m (assumed) instead of 2 mm gaps, the sound at 1 m falls by about 4 dB.

![Back with one bay open](photo_back.png)

## Screen

`python3 -m design.display`: aluminium case with 344 x 194 mm visible area on a two-link arm, 32 x 3 mm tube. 4.3 kg sag 1.4 mm and swing at 13 Hz (rigid joints assumed,
so real values are worse). The post stands behind the hinge, so the open lid clears the arm. Cable through the tubes, glass bonded in (not detailed).

## Spindle drive

![What the motor can cut](spindle_drive.png)

Motor A6M100-1500H2A1-M17 (1.5 kW, 4.78 Nm, chosen by the owner), toothed belt 30 : 45, so 6.1 Nm at the spindle up to 2000 rpm and 1.28 kW above, with the 10 % the maker takes off for the oil seal
(`python3 -m design.spindle_drive`). A higher ratio would push the back-EMF at 3500 rpm over the 220 V supply. Peak torque is not used: the maker gives no
overload time. In steel the motor holds 0.9 mm depth at 40 mm diameter and 0.35 mm at 100 mm (0.15 mm per turn), and drills up to 10 mm. The motor loses about
140 W at full load (estimate), so its box needs about 42 m³/h of air for 10 K; the air path is not designed yet.

## Coolant and chips

![Where it drains](flow.png)

Everything that falls inside runs into the chip drawer, drips through its slots into the settling tank, over a weir through a filter to the pump. At
5 l/min, round aluminium grains down to 27 µm and steel down to 13 µm settle in even flow (ideal). 50 to 120 ml stay behind covers; most of the purple
wedge on the left picture is under the apron, where a ramp leads the water past the headstock (right picture).

## Sand

Six plugged openings of 36 mm sit in the dry strip under the cable chain. 42 l of cavity take about 61 kg dry sand; about 1.6 l stay empty between
the cones (35° angle of repose). Its weight moves the Z rails 1.0 µm out of plane and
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
| Ball screws | axial load only; fixed bearing at the drive, supported at the other end | BK15 and BF12 in Z; BK12 and a plate with a 6000 bearing in X |
| Nuts | flange square to the axis, room for 44 mm (SFU2005) and 40 mm (SFU1605) | axes raised to 28 mm over the bed and 25 mm over the saddle; Z nut sits in a window of the saddle |
| Spindle bearings 32012 X | shaft shoulder at least 68, housing shoulder at most 86 mm; shaft k5 for precision spindles | back to back, 72 and 85 mm, set by a nut at the rear |

Sources: HIWIN Linear Guideway Assembly Manual, HIWIN ballscrew assembly instructions, HIWIN support units, Sorotec ball screw sheet, Timken 32012X page,
JTEKT table 9-6. Still open: preload value, seals and housing fit of the spindle, run-out checks. The window in the saddle is not in the stiffness model, the bars neither.
The X motor now sits beside the slide and drives by a belt.

## Vibration and sound

![Vibration](vibration.png)

`python3 -m design.vibration`, calculated with 3 % damping and assumed feet:

| | empty | 60 kg sand (mass only) |
|---|---|---|
| Machine rocks on its feet at | 34.0 Hz, 2040 rpm | 30.3 Hz, 1820 rpm |
| Tool against work, balanced chuck (G 6.3, 72 g mm) | 0.36 µm | 0.59 µm |
| Tool against work, 1 kg part 0.5 mm off centre | 2.0 µm | 2.8 µm |
| Headstock, same part, mm/s rms | 18 | 13 |
| Cutting force varying up to 3 times per turn, factor on the static bend | 1.33 | 1.38 |

Rocking carries less than 0.1 % of the flexibility between tool and work, so it shakes the bench more than the cut. Parts that are off centre need less
than about 1700 rpm. Tub, lid, tailstock details and drive module are not in the mass; the mode falls further with them.
Not covered: belt teeth, motor torque ripple, interrupted cuts, damping by sand.

Sound at 1 m, **from assumed source levels, ±10 dB**: about 51 dB(A) cutting with the lid closed, 74 with it open, 43 without a cut.

## What it costs

![Every euro](machine_cost.png)

`python3 -m design.machine_cost`: about EUR 4120 per machine at 100 pieces, without assembly, testing, freight and VAT. No quotes yet.

## Look

An homage to German machine tools of the 1950s to 1970s: reseda green (RAL 6011, the machine paint of DIN 1844 according to a secondary source, unverified), cream inside,
bright bars with black balls, a hand wheel, a dial and a name plate. Modern: one slanted profile, flush modules, one bright line, large window.
The pictures are renders of the CAD bodies (`design/photo.py`); the electronics are placeholders.

## Checks

`python3 -m intuilathe.scene` with the repaired check (issue 32: it used to pass when it ran out of time): no overlaps in eight positions (turning, chucking, boring, scanning, master ring, tailstock, turret swing at two places). Least room to the lid 5 mm. The folded screen over the roof and the open lid beside the arm are clear too (enclosure parts only).

## Open

- Cutting files for version 3 (issue 27); the version 2 files were removed.
- Tipping, lid strength against thrown parts (ISO 23125, needs a specialist), noise, mist, glue ageing.

`python3 -m intuilathe.scorecard design`, `python3 -m design.simulation`, `python3 -m design.enclosure --fit`,
`python3 -m design.flow`, `python3 -m design.mounting`, `python3 -m design.photo export closed`
