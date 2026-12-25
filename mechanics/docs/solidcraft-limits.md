# SolidCraft limits met in this design

Checked on 2026-12-23 with solidcraft-cli 0.69.0 and 0.70.0, and again on 2026-12-25 with 0.72.0, unless noted. None of them blocks the design; each has a way round in use.

| Limit | How it shows | What we do instead |
|---|---|---|
| `inspect.interference` was too slow for the whole turret | no result after 170 s with 0.69 and 0.70; **0.72 needs 26 to 58 s** on 4 cores | `python3 -m turret.model exact` uses it as a second opinion; `turret/meshfit.py` and `design/fit.py` still compare meshes, for every phase and the whole lathe |
| The line of a cable route stays where the route was drawn | two orange lines beside the turret when the cables made by `route.body` are moved; the body moves, the line does not | the pictures are cropped; `route.delete` is no way out, it takes the cable body away too (0.69). Not looked at again with 0.72 |
| `route.body` is new in 0.69 | older versions stop at the unknown command | 0.69 or later is required (`mechanics/README.md`) |
| Some meshes are not closed at a coarse chord | the tools' `Screw` bodies at `--chord 0.1` (0.69 and 0.72): manifold3d refuses them; 0.07 is fine | `design/sim_model.py` takes the next finer chord |
| A very coarse mesh of the whole lathe does not finish | no result after 200 s at `--chord 1.0` (0.72; 0.69 hangs too) | 0.3 or finer |

## 0.69.0 against 0.72.0

All 686 different bodies of the lathe and turret were built one by one in both versions on 2026-12-25 and measured by SolidCraft: every body is closed in both, and no
volume differs by more than 1 part in a million, no bounding box by more than 0.0001 mm. Six bodies (the two turret cables, in both models, the lid and the chip drawer) are cut
into one or two faces more. The export for the simulator gives the same 71 parts. So 0.72.0 can replace 0.69.0; the release notes warn of wrong shells, lofts and
fillets in some cases, so compare volumes again when a new kind of body is added.

## Checks SolidCraft does for us

- `python3 -m design.hole_check`: the holes of `design/holes.py`, looked for in the finished bed and saddle.
- `python3 -m turret.model exact`: overlaps of the exact turret solids, locked and turning.

![Holes of the saddle as SolidCraft finds them](figures/hole_check.png)

![The route lines above the turret, 0.69 left, 0.70 right](figures/solidcraft_route_lines.png)
