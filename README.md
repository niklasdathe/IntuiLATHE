# IntuiLATHE

Mechanical design of the Intui desktop CNC lathe: an affordable, enclosed 45° slant-bed
machine with a 100 mm chuck, an 8-station turret, a tailstock, flood coolant and the
[IntuiSCAN](https://github.com/niklasdathe/IntuiSCAN) profile scanner on the Z saddle.

> **Design study.** Nothing here has been built or measured. Every number is labelled
> calculated, read from a source, or assumed.

- [`mechanics/`](mechanics/README.md): requirements, jobs, scoring, concepts and the chosen design
- [`mechanics/docs/concepts.md`](mechanics/docs/concepts.md): four concepts compared, and why the single plate won
- [`mechanics/docs/tool-setting.md`](mechanics/docs/tool-setting.md): how tools are set, options and prices compared; test cuts without added parts chosen
- [`mechanics/docs/construction-methods.md`](mechanics/docs/construction-methods.md): nine ways to build the bed compared; one bent sheet chosen
- [`mechanics/design/README.md`](mechanics/design/README.md): the current design: body, modules, coolant, look, simulation

![The lathe, version 3](mechanics/design/photo_closed.png)

## Share of the product vision

The [product vision](https://github.com/niklasdathe/IntuiDATHE/blob/main/docs/vision.md) asks the machine to take decisions away from the user. What that means
for the mechanics, in order:

![Order of work for the whole toolchain](https://raw.githubusercontent.com/niklasdathe/IntuiDATHE/main/docs/images/vision/phases.png)

| Vision phase | Here |
|---|---|
| **1 Prove it** | build the first lathe and its control; standard tools chosen by how many parts get made without a hand ([#306](https://github.com/niklasdathe/IntuiLATHE/issues/306), [#263](https://github.com/niklasdathe/IntuiLATHE/issues/263)) |
| **3 Whole parts** | a probe for bores, depths and faces ([#303](https://github.com/niklasdathe/IntuiLATHE/issues/303)); a small set of ways to hold a part, each known to the software ([#304](https://github.com/niklasdathe/IntuiLATHE/issues/304)) |
| **4 Looks after itself** | recognise tools, chucks and bars, if nearly free ([#305](https://github.com/niklasdathe/IntuiLATHE/issues/305)); cheap tool setter ([#107](https://github.com/niklasdathe/IntuiLATHE/issues/107), buying is on hold) |
| **5 Small series** | power chuck or collet closer, bar feed, part catcher ([#262](https://github.com/niklasdathe/IntuiLATHE/issues/262)) |
| Later | second spindle, milling head ([#225](https://github.com/niklasdathe/IntuiLATHE/issues/225)), a controller of our own beyond what the first lathe needs ([#258](https://github.com/niklasdathe/IntuiLATHE/issues/258)) |

The cost goal stands and the estimate is already above it. So the 100 mm chuck and the collet flange
in the parts list are the base, everything else in this table is an extra until it has a price and a
yes. What conflicts with earlier decisions is listed in the
[vision](https://github.com/niklasdathe/IntuiDATHE/blob/main/docs/vision.md#where-the-vision-meets-earlier-decisions).
