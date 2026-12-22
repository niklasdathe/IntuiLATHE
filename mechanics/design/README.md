# The lathe, version 3: one glued sheet body with modules (2026-12-22)

All values are **calculated**; joint and chuck stiffness, shop rates and most prices are **assumed**. Nothing is built or
measured. How the bent sheet was chosen: [construction-methods.md](../docs/construction-methods.md).

![Closed](photo_closed.png)
![Open](photo_open.png)
![Drive module without its cover](photo_drive.png)

## Body

One 5 mm sheet with two folds is bed face, back wall and front edge. Seven cross plates, a floor and two side walls are glued
and riveted in, face down on a flat plate; the face is milled afterwards. **No welds.** The side walls give the profile that lid, tub and
end modules share.

| | version 2, welded | version 3, glued |
|---|---|---|
| Stiffness at the tool X / Y / Z, N/µm | 8.0 / 7.5 / 9.3 | 8.0 / 6.9 / 9.8 |
| Chatter-free depth, mm | 1.3 | 1.6 |
| Structure, kg | 39 | 62 |
| Structure at 100 pieces, EUR | 233 | 392 (now also back wall, floor and side walls of the enclosure) |
| Lid, tub, covers, controls at 100 pieces, EUR | 358 | 419 (now also end modules, cable chain, hand wheel, dial) |
| Together, EUR | 591 | 811 |

The accepted limit of EUR 235 for the structure and the 45 kg limit are **missed**.

![Flex](simulation.png)

Glue lines: two-part epoxy, G 600 N/mm², 0.3 mm thick, 20 mm wide (assumed; hot, wet ageing not covered). On the version 2 bed, glue cost
4 % radial stiffness against welds, rivets every 40 mm 23 %, M6 screws every 60 mm 33 %.

## Modules

| Module | Holds | Comes off |
|---|---|---|
| Lid | window, handle | hinged at the back, opens the whole top |
| Tub | chip drawer (5.9 l) with slotted floor, settling tank (7.1 l), weir, filter basket, pump | pulls out to the front |
| Drive module, left | spindle motor, belt in a closed tunnel, bar tube 30 mm, drives, controller | cover slides off |
| End cap, right | Z motor, plugs, stop button, load dial, hand wheel | four screws |

Bars pass from the left through belt tunnel and spindle (bore 27). Cables run in a chain in the dry upper corner and through a
conduit in the sand from end to end.

## Coolant and chips

![Where it drains](flow.png)

Everything that falls inside runs into the chip drawer, drips through its slots into the settling tank, over a weir through a filter to the pump. At
5 l/min, round aluminium grains down to 24 µm and steel down to 12 µm settle in even flow (ideal). 20 to 100 ml stay behind covers; most of the purple
wedge on the left picture is under the apron, where a ramp leads the water past the headstock (right picture).

## Sand

Six plugged openings of 36 mm sit in the dry strip under the cable chain. 60 l of cavity take about 87 kg dry sand; about 1.6 l stay empty between
the cones (35° angle of repose). Its weight moves the Z rails 0.2 µm out of plane and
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

| | empty | 87 kg sand (mass only) |
|---|---|---|
| Machine rocks on its feet at | 34.9 Hz, 2100 rpm | 29.7 Hz, 1780 rpm |
| Tool against work, balanced chuck (G 6.3, 72 g mm) | 0.3 µm | 0.3 µm |
| Tool against work, 1 kg part 0.5 mm off centre | 1.7 µm | 1.8 µm |
| Headstock, same part, mm/s rms | 19 | 12 |
| Cutting force varying up to 3 times per turn, factor on the static bend | 1.37 | 1.32 |

Rocking carries less than 0.1 % of the flexibility between tool and work, so it shakes the bench more than the cut. Parts that are off centre need less
than about 1700 rpm. Tub, lid, tailstock details and drive module are not in the mass; the mode falls further with them.
Not covered: belt teeth, motor torque ripple, interrupted cuts, damping by sand.

Sound at 1 m, **from assumed source levels, ±10 dB**: about 56 dB(A) cutting with the lid closed, 74 with it open, 46 without a cut.

## Look

An homage to German machine tools of the 1950s to 1970s: reseda green (RAL 6011, the machine paint of DIN 1844 according to a secondary source, unverified), cream inside,
bright bars with black balls, a hand wheel, a dial and a name plate. Modern: one slanted profile, flush modules, one bright line, large window.
The pictures are renders of the CAD bodies (`design/photo.py`); the electronics are placeholders.

## Checks

No overlaps in eight positions (turning, chucking, boring, scanning, master ring, tailstock, turret swing at two places). Least room to the lid 5 mm.

## Open

- Cutting files for version 3 (issue 27); the version 2 files were removed.
- Tipping, lid strength against thrown parts (ISO 23125, needs a specialist), noise, mist, glue ageing.

`python3 -m intuilathe.scorecard design`, `python3 -m design.simulation`, `python3 -m design.enclosure --fit`,
`python3 -m design.flow`, `python3 -m design.mounting`, `python3 -m design.photo export closed`
