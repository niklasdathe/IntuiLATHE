# The lathe, version 3: one glued sheet body with modules (2026-12-22)

All values are **calculated**; joint and chuck stiffness, shop rates and most prices are **assumed**. Nothing is built or
measured. How the bent sheet was chosen: [construction-methods.md](../docs/construction-methods.md).

![Closed](photo_closed.png)
![Open](photo_open.png)
![Drive module without its cover](photo_drive.png)

## Body

One 6 mm sheet with two folds is bed face, back wall and front edge. Six cross plates, a floor and two side walls are glued
and riveted in, face down on a flat plate; the face is milled afterwards. **No welds.** The side walls give the profile that lid, tub and
end modules share.

| | version 2, welded | version 3, glued |
|---|---|---|
| Stiffness at the tool X / Y / Z, N/µm | 8.0 / 7.5 / 9.3 | 7.6 / 6.7 / 8.5 |
| Chatter-free depth, mm | 1.3 | 1.0 |
| Structure, kg | 39 | 63 |
| Structure at 100 pieces, EUR | 233 | 357 (now also back wall, floor and side walls of the enclosure) |
| Lid, tub, covers, controls at 100 pieces, EUR | 358 | 419 (now also end modules, cable chain, hand wheel, dial) |
| Together, EUR | 591 | 776 |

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
the cones (35° angle of repose). How far the weight moves the rails is not calculated yet.

![Section](enclosure_section.png)

## Look

An homage to German machine tools of the 1950s to 1970s: reseda green (RAL 6011, the machine paint of DIN 1844 according to a secondary source, unverified), cream inside,
bright bars with black balls, a hand wheel, a dial and a name plate. Modern: one slanted profile, flush modules, one bright line, large window.
The pictures are renders of the CAD bodies (`design/photo.py`); the electronics are placeholders.

## Checks

No overlaps in eight positions (turning, chucking, boring, scanning, master ring, tailstock, turret swing at two places). Least room to the lid 5 mm, to the cable chain 4 mm.

## Open

- Rails, ball screws and spindle bearings do not yet follow the makers' mounting rules (issue 26).
- Cutting files for version 3 (issue 27); the version 2 files were removed.
- Tipping, lid strength against thrown parts (ISO 23125, needs a specialist), noise, mist, glue ageing.

`python3 -m intuilathe.scorecard design`, `python3 -m design.simulation`, `python3 -m design.enclosure --fit`,
`python3 -m design.flow`, `python3 -m design.photo export closed`
