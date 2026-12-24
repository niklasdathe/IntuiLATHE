# SolidCraft limits met in this design

Checked on 2026-12-23 with solidcraft-cli 0.69.0 and 0.70.0 unless noted. None of them blocks the design; each has a way round in use.

| Limit | How it shows | What we do instead |
|---|---|---|
| `inspect.interference` is too slow for the whole turret | no result after 110 s with 0.69, nor after 170 s with 0.70 on a busy computer | `turret/meshfit.py` compares the meshes with manifold3d in seconds; `design/fit.py` does the same for the whole lathe |
| The line of a cable route stays where the route was drawn | two orange lines beside the turret when the cables made by `route.body` are moved; the body moves, the line does not | the pictures are cropped; `route.delete` is no way out, it takes the cable body away too (0.69) |
| `route.body` is new in 0.69 | older versions stop at the unknown command | 0.69 or later is required (`mechanics/README.md`) |
| Some meshes are not closed at a coarse chord | the tools' `Screw` bodies at `--chord 0.1` (0.69 only checked): manifold3d refuses them; 0.07 is fine | `design/sim_model.py` takes the next finer chord |

![The route lines above the turret, 0.69 left, 0.70 right](figures/solidcraft_route_lines.png)
