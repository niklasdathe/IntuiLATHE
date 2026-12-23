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
pip install numpy scipy pyyaml matplotlib pillow pytest
cd mechanics
python -m pytest -q                      # reference tests
python -m intuilathe.scorecard           # score all concepts, writes result.json
python -m intuilathe.scene monoplate cut scan   # overlap check and renders (needs solidcraft-cli 0.68)
python -m intuilathe.figures             # comparison chart
```

Machine frame: origin on the spindle axis at the nose flange face, +Z to the tailstock, +X towards
the turret (up and to the rear), +Y out of the bed towards the operator.
