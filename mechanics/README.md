# Mechanics

| Path | What |
|---|---|
| `params/requirements.yaml` | the gates every design must pass, with reasons |
| `params/jobs.yaml` | common jobs and load cases at the tool tip |
| `params/components.yaml` | shared bought parts: stiffness, envelopes, prices (each tagged read, calculated or assumed) |
| `params/process.yaml` | shop rates and material prices |
| `intuilathe/` | frame solver, tool-to-work loop, chatter screen, cost model, SolidCraft scenes |
| `concepts/<id>/` | one concept: `concept.py` drives model, CAD, mass and cost; `result.json` is the score |
| `tools/` | [the standard tool set](tools/README.md): seven tools and their swap parts, models, limits, prices |
| `turret/` | [the tool turret](turret/README.md): mechanism, calculation, CAD, tool-change and reach checks |
| `tailstock/` | [the movable tailstock](tailstock/README.md): rail, clamp, quill, calculation, CAD, cost |
| `own_parts/` | [parts of the lathe made on the lathe](own_parts/README.md): what fits, plans, minutes, changes that let it make more |
| `electronics/interface_board/` | [board between the Mesa 7C81 and the lathe](docs/interface-board.md): circuit, layout, plugs, cost |
| `design/price.py` | [the two prices of the lathe](docs/price.md): one machine as a one-off, and one of 30,000 from an own factory |
| `docs/assembly-time.md` | [minutes of assembly](docs/assembly-time.md), step by step, and what would shorten them |
| `design/handling.py`, `design/labels.py` | [lifting, bench and tipping](docs/moving.md), [labels to print](docs/risk-assessment.md#labels) |
| `docs/wiring.md` | [plan of wiring and boards](docs/wiring.md): open channels, electronics unit, what goes on which board, minutes |
| `docs/` | reports and research notes, [parts list](docs/parts-list.md), [order of assembly](docs/assembly.md) |

```sh
sudo apt-get install -y libglu1-mesa libxft2 libxinerama1 libxcursor1      # gmsh loads these
pip install -r mechanics/requirements.txt
cd mechanics
python -m pytest -q                      # reference tests
python -m intuilathe.scorecard           # score all concepts, writes result.json
python -m intuilathe.scene monoplate cut scan   # overlap check and renders (needs solidcraft-cli)
python -m intuilathe.figures             # comparison chart
python -m design.sim_model FOLDER        # STEP model for the simulator and IntuiCAM (needs solidcraft-cli)
python -m design.whole_step FILE.step    # the whole lathe in one STEP file, 40 MB, about 5 min (needs solidcraft-cli)
python -m design.drawings                # workshop drawings of the spindle parts (needs solidcraft-cli)
python -m design.plates                  # the same for saddle, turret foot, blocks and motor plates, with a table of all holes
python -m tailstock.drawings             # the same for the tailstock
python -m design.parts_list              # parts list, docs/parts-list.md
```

`solidcraft-cli` 0.72.0 (0.69 works too, but not for `turret.model exact`) is a download from the [SolidCraft releases](https://github.com/tangency-labs/solidcraft/releases);
put it on the `PATH` or name it in `SOLIDCRAFT_CLI`. `tests/test_bolted_joints.py` needs it, the other tests do not. [Limits we met](docs/solidcraft-limits.md).

### 3D model for the simulator and IntuiCAM

`design/sim_model.py` writes the chosen lathe as one STEP file per part (exact surfaces, ISO 10303-242), sorted into folders by which axis moves it, and a
`manifest.json` with colours, volumes, travel, turret axis and the pairs that touch on purpose. To check the sorting, each body is meshed in three positions
of the slides, and the export stops if one does not move with its folder; the meshes are not kept. After a change to the design, write the folder
[`vismach/models/intui_lathe`](https://github.com/niklasdathe/linuxcnc-lathe-sim/tree/main/vismach/models/intui_lathe) of linuxcnc-lathe-sim again;
IntuiCAM reads it from there. A new body stops the export until it has a line in `RULES`.

![Sorted by what moves them](design/sim_model_groups.png)

![The turret in the simulator, from the old STL files and from the STEP files](design/sim_model_step.png)

Machine frame: origin on the spindle axis at the nose flange face, +Z to the tailstock, +X towards
the turret (up and to the rear), +Y out of the bed towards the operator.
