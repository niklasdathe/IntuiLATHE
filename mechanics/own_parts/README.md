# Parts of the lathe made on the lathe

Which round parts of the Intui lathe a finished Intui lathe can turn itself, how long that takes, and what has to change so that it makes more of them.
The aim is to run the machine in earnest: every lathe we build is a test of process reliability and automation for the next one.

All sizes come from the model (`parts.py`), all choices from [`params/own_parts.yaml`](../params/own_parts.yaml). Each part is planned in IntuiCAM on the machine `intui-lathe`
with the tools `intui-standard`, simulated, posted, and the program is read back and simulated again. **Nothing has been cut or measured.** Machine time is calculated, handling is assumed.

![The parts, coloured by how they are held](parts.png)

Blue: from bar of at most 22 mm through the chuck. Orange: blank changed by hand. Green: sawn off or turned round by hand as well. Grey: no complete plan yet.

![Minutes for the parts of one lathe](minutes.png)

## The parts

`bar`, `hand`, `saw` as in the picture. A star: needs a drill or the 10 mm boring bar that the standard set does not have.

<!-- table: own_parts/table.py -->
| Part | Name in the files | Per lathe | Blank | On the lathe, min | With handling, min | Held | Left to do elsewhere |
|---|---|---|---|---|---|---|---|
| Spacer on the spindle tail | `tail_spacer` | 1 | c45 tube 57 / 38 | 2.5 | 3.5 | hand |  |
| End ring of the spindle | `end_ring` | 1 | c45 bar 55 | 1.9 | 2.9 | hand | drill and sink 6 holes for M4 |
| Belt pulley of the spindle | `pulley_spindle` | 1 | en-aw-6082 bar 75.25 | 3.0 | 5.5 | saw |  |
| Toothed ring for the encoder belt | `encoder_ring` | 1 | en-aw-6082 bar 63.15 | 2.0 | 3.0 | hand |  |
| Spacer of the encoder plate | `encoder_spacer` | 2 | 11smnpb30 bar 10 | 0.8 * | 1.1 | bar |  |
| Shaft of the turret | `turret_shaft` | 1 | c45 bar 50 | 8.2 | 10.7 | saw | 8 flutes, 4 sunk holes, pin hole |
| Bronze hub of the worm wheel | `wheel_hub` | 1 | cuzn39pb3 bar 60 | open | open | saw | hole for the driving pin |
| Seat of the rear turret bearing | `bearing_seat` | 1 | c45 bar 70 | 4.4 | 5.4 | hand | mill it clear of the worm |
| Grooved ring of the turret seat | `groove_ring` | 1 | c45 bar 90 | 6.7 | 9.2 | saw | 24 V grooves, 4 screw holes, nitride |
| Carrier of the worm bearing | `worm_carrier` | 1 | en-aw-6082 bar 32 | 1.1 | 2.0 | hand |  |
| Spacer of the turret cover | `cover_spacer` | 2 | en-aw-6082 bar 7 | 0.8 | 1.0 | bar |  |
| Quill | `quill` | 1 | c45 bar 35 | open | open | saw | keyway |
| Live centre | `centre` | 1 | 42crmo4 bar 20 | 2.2 | 4.2 | saw | harden; last pass on the cone and the seat with a CBN insert |
| Outer spacer of the centre bearings | `spacer_outer` | 1 | c45 bar 30 | 1.5 | 2.5 | hand |  |
| Inner spacer of the centre bearings | `spacer_inner` | 1 | c45 bar 18 | 1.1 | 1.3 | bar |  |
| Screw of the quill | `quill_screw` | 1 | 11smnpb30 bar 12 | 0.9 | 1.1 | bar |  |
| Nut of the quill | `quill_nut` | 1 | cuzn39pb3 bar 20 | 0.9 | 1.1 | bar |  |
| Cup of the knob | `knob_cup` | 1 | 11smnpb30 bar 55 | open | open | hand | press the screw in |
| Grip of the knob | `knob_grip` | 1 | en-aw-6082 bar 60 | 0.9 | 3.5 | saw | 10 flutes, or a knurl |
| Brass plug that presses the quill down | `seat_plug` | 2 | cuzn39pb3 bar 14 | 0.5 | 0.7 | bar | hollow of 35 mm at the end, slot for the key |
| Threaded plug M16 x 1 | `seat_screw` | 2 | 11smnpb30 bar 16 | 0.6 | 0.8 | bar | saw a slot instead of the hexagon |
| Pin of the lid springs | `spring_pin` | 4 | 11smnpb30 bar 8 | 0.6 | 0.8 | bar |  |
| Post of the handles | `handle_post` | 4 | 11smnpb30 bar 12 | 1.0 * | 1.2 | bar |  |
| Spacer of the rear cover | `rear_cover_spacer` | 8 | 11smnpb30 bar 8 | 1.0 * | 1.2 | bar |  |
| Spacer of the left cover | `cover_long_spacer` | 6 | 11smnpb30 bar 8 | 1.0 * | 1.2 | bar |  |
| Spacer of the belt cover, X axis | `belt_cover_spacer` | 2 | 11smnpb30 bar 8 | 1.0 * | 1.2 | bar |  |
| Red transport bar | `transport_bar` | 1 | s235 bar 20 | 0.5 | 0.7 | bar | paint |
| Tool sleeve 20/8 | `tool_sleeve_8` | 3 | c45 bar 28 | 2.8 | 3.8 | hand | ream 8 H7, saw the slit |
| Tool sleeve 20/16 | `tool_sleeve_16` | 1 | c45 bar 28 | 2.4 * | 3.4 | hand | saw the slit |
| Tool bush 8/3 | `tool_bush_3` | 1 | 11smnpb30 bar 12 | 1.3 * | 1.5 | bar | ream, saw the slit |
| Tool bush 8/4 | `tool_bush_4` | 2 | 11smnpb30 bar 12 | 1.2 * | 1.4 | bar | ream, saw the slit |
| Tool bush 8/6 | `tool_bush_6` | 1 | 11smnpb30 bar 12 | 1.2 * | 1.4 | bar | ream, saw the slit |

29 of 32 parts come out complete in IntuiCAM. For one lathe they are 55 pieces, 81 minutes of machine time and 111 with handling; 40 of the pieces (16 parts, 44 minutes) can come from the bar without a hand. Machine time calculated, handling assumed.
<!-- end of table -->

Sawn off means: the 2 mm blade reaches 14 mm deep, so more than 28 mm of solid material does not come off by itself. `centre`: the cone is turned in a second clamping. IntuiCAM refuses the plan in two setups,
because its first setup already turns the cone down to its tip while the part still hangs on it; the time is taken from that plan's second setup.

**The chuck is the weak point.** For 30 of the 32 parts the 14 kN taken for the hand chuck are less than VDI 3106 asks for with its safety factors: about 19 to 53 kN for most, 50 to 117 kN
for the thin bars, which stand out 3 to 6 diameters. IntuiCAM reports this as a warning, not as a part that moves. Expect lighter cuts, a collet, or a centre for these,
and longer times than in the table; what the lathe really holds has to be tried.

## Not complete yet

| Part | What stops it |
|---|---|
| `quill` | bores from both ends, deeper than the bar reaches from one, and a 1.3 mm groove 80 mm deep; IntuiCAM opens 13 mm holes only as deep as the drill reaches from one side |
| `wheel_hub` | flange in the middle needs a left-hand tool or a second clamping; the relief of 31 mm behind the thread leaves only 4.4 mm of wall for the soft jaws, and the turret disc touches the 60 mm bar while parting |
| `knob_cup` | 1.5 mm stay behind the flange, which a right-hand tool does not reach |

## What does not fit on the lathe

The reasons are in `not_turned_here` of the parameter file. In short: spindle (96 x 216), cartridge (110), front and rear cover (95 and 110), turret disc (146) and roller ring (88 x 8, nothing to hold).

## Changes that let the lathe make more (proposed, not in the model)

| Change | Why | What it costs or needs |
|---|---|---|
| Turret shaft and hub: two-start M24, lead 5, pitch 2.5, in place of Tr24 x 5 | cut with the 60° insert of the set | the thread rubs more: 19.8 in place of 18.0 Nm at the wheel for 8 kN, of 22.6 Nm there are (calculated with `turret/calc.py`). Only once the friction has been measured; until then the shaft and the hub are planned here with a thread the model does not have |
| Tailstock screw and nut: M12 x 1.75 in place of Tr12 x 3 | the same insert | 1.7 times the turns of the knob; torque about the same, 2.8 in place of 2.9 Nm (calculated) |
| Pins of the lid springs with M6 in place of a weld | turned in one go | a nut in the sheet, and the seal must stay tight |
| Posts of the handles on a small flat, one screw M5 each | square end in place of a saddle | the flat has to be milled on the handle, and something must stop the post from turning |
| End ring of the spindle from bright bar 55 | outside stays as bought | none known |
| Rear cover of the spindle 98 mm in place of 110 mm with four screws | fits the lathe, held in its bore | sliding fit with an O-ring or one radial screw, because the nut for the bearing preload is behind it |

## What production needs besides

- The chuck is closed with a key. A lathe that goes on by itself needs a power chuck or collet closer, and a bar puller in the free place of the turret.
- Six more drills (`extra_drills`) and a 10 mm boring bar (`extra_bar`).
- Tight seats (`tol` in the parameter file) have to be proved on a real machine; whether it holds them is unknown.

## Run it

```sh
python -m own_parts.plan [part ...]   # needs solidcraft-cli and intuicam on the PATH (or SOLIDCRAFT_CLI, INTUICAM); all parts take about 4 minutes
python -m own_parts.table             # table above and minutes.png
python -m own_parts.table render      # parts.png
```
