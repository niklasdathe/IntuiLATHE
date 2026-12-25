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
| `docs/` | reports and research notes |

```sh
sudo apt-get install -y libglu1-mesa libxft2 libxinerama1 libxcursor1      # gmsh loads these
pip install -r mechanics/requirements.txt
cd mechanics
python -m pytest -q                      # reference tests
python -m intuilathe.scorecard           # score all concepts, writes result.json
python -m intuilathe.scene monoplate cut scan   # overlap check and renders (needs solidcraft-cli)
python -m intuilathe.figures             # comparison chart
python -m design.sim_model FOLDER        # meshes for the simulator and IntuiCAM (needs solidcraft-cli)
```

`solidcraft-cli` 0.72.0 (0.69 works too, but not for `turret.model exact`) is a download from the [SolidCraft releases](https://github.com/tangency-labs/solidcraft/releases);
put it on the `PATH` or name it in `SOLIDCRAFT_CLI`. The tests do not need it. [Limits we met](docs/solidcraft-limits.md).

### 3D model for the simulator and IntuiCAM

`design/sim_model.py` writes the chosen lathe as one STL file per body, sorted into folders by which axis moves it, and a
`manifest.json` with colours, travel, turret axis and the pairs that touch on purpose. Each body is meshed in three positions of the slides, and the
export stops if one does not move with its folder. After a change to the design, write the folder
[`vismach/models/intui_lathe`](https://github.com/niklasdathe/linuxcnc-lathe-sim/tree/main/vismach/models/intui_lathe) of linuxcnc-lathe-sim again;
IntuiCAM reads it from there. A new body stops the export until it has a line in `RULES`.

![Sorted by what moves them](design/sim_model_groups.png)

Machine frame: origin on the spindle axis at the nose flange face, +Z to the tailstock, +X towards
the turret (up and to the rear), +Y out of the bed towards the operator.
