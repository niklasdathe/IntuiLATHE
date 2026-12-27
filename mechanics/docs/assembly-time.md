# Minutes of hands to put one lathe together

Every screw, rivet, seam and setting step of the lathe as the model shows it, counted one by one. **Calculated, nothing is built or timed.** Steps: [`params/assembly_steps.yaml`](../params/assembly_steps.yaml), run with `python3 -m design.assembly_time`. Wiring is counted apart ([wiring.md](wiring.md), 20 min). A minute costs about EUR 0.97 with breaks ([price.md](price.md)).

![Minutes at each station](../design/assembly_time.png)

**256 minutes today, 151 with all changes below.** The guess before the count was 268 and 161.

## Where the time goes today

| Kind of step | Pieces | Minutes |
|---|---|---|
| Screws, picked up and driven by hand | 419 | 68 |
| Whole blocks that nobody can split yet: setting the scanner, test run, cleaning | | 70 |
| Sheets and parts that are put on, aligned and held | 160 | 24 |
| Readings with the dial gauge | 31 | 21 |
| Rivets | 84 | 14 |
| Glue and sealant, 30 m | | 13 |
| Small parts pushed in | 139 | 13 |
| Everything else | | 31 |

So a screw that falls away saves 10 seconds, and one that is fed by a machine saves half of that.

## What changes

In this order, each on top of the ones before it.

| Change | Minutes | Equipment, EUR (assumed) | Where | What it costs |
|---|---|---|---|---|
| Hand drivers that are fed with screws, one size at each station | 33 | 200,000 | line | nothing; lengths of screws are made alike |
| Scanner modules set, locked and calibrated by a bench that turns the screws itself | 23 | 300,000 | line, IntuiSCAN | the bench has to be built and tried |
| Glue and blasting by robot, nuts pressed into the flat sheets, rivets of the hinges fed | 21 | 250,000 | line | two sizes of nuts at most |
| Test run by program; the lathe measures its first part with its own scanner | 15 | 200,000 | line | nothing |
| Seat of the spindle bored in the glued body, in one clamping with the rails | 12 | 8 minutes more on the milling machine | headstock | a tool that reaches 171 mm; calculated in [seat-bore.md](seat-bore.md) |
| The 14 spacers behind the left and the rear cover pressed into them | 1 | 10,000 | covers | nothing |

Together about EUR 70 a lathe after the equipment is paid ([savings.md](savings.md)). Four of the six change nothing in the lathe. **For the first machines nothing of this is needed;** only the last two belong in the drawings before parts are ordered.

**Already in the drawings** ([issue 283](https://github.com/niklasdathe/IntuiLATHE/issues/283)): 17 screws, 3 rivet nuts and one sheet fewer, 3 minutes less than in the first count. One screw clamps each pin of the gas springs together with its foot; the shelf for the turret cables is folded from the plate behind the X rails; sliding cover, back sheet and right plate have fewer screws.
**Tried on paper and left out:** hooks below the covers, tabs for the cable chains, the frame of the lower bellows in one sheet with the plate. With fed screws they save about 2 minutes together, and hooks need openings in walls that are closed today. The rear cover keeps its eight screws, because they press its rubber evenly.

## Where the times come from

- **Read:** picking up and putting in a part 3.0 s, with resistance 5.5 s, aligned and held 8.9 s, snapped 3.5 s, a screw 9.8 s: Boothroyd and Dewhurst, worked example in [lecture notes](https://ieda.ust.hk/dfaculty/ajay/courses/ielm317/lecs/dfm/dfm.pdf). Heavy parts 9 s to take: [their table 4](https://engineeringproductdesign.com/knowledge-base/design-for-assembly-classification-system/). The book itself was not seen.
- **Read:** fed drivers are [50 % faster than by hand](https://www.assemblymag.com/articles/94136-whats-new-with-automatic-screwdriving), said by a maker of them.
- **Assumed:** gauge readings, glue by the metre, rivets, everything given in whole minutes, all equipment prices.
- Screws of covers, rails, supports and spindle are those of the model; those of turret, tailstock, scanner and electronics are counted from their parts lists and are rougher.

The largest uncertain blocks are the scanner (22 min of setting) and the test run (25 min). A stopwatch at the first machine settles both.
