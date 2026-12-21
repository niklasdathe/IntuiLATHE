# IntuiLATHE: working rules

Mechanical design of the Intui lathe: requirements, concept scoring, simulation, SolidCraft CAD.

## Rule 1: every test is anchored to an outside authority
Closed form, standard, published measurement or a known working implementation, named in a
`# Reference: ...` comment. Expected values never come from running the code. Where no reference
exists, say so and keep it a regression test.

## Rule 2: follow official standards
ISO 841 axes (Z along the spindle, X radial, G-code X is a diameter), ISO 286 fits, ISO 2768
general tolerances, ISO 23125 turning-machine safety. Cite clause; mark unchecked values **unverified**.

## Honesty
Label every number calculated, read, assumed or measured. Report shortfalls against
`mechanics/params/requirements.yaml`. Change a requirement only with a new version, the old value and the reason.

## Working agreements
- One source of dimensions: params YAML plus the constants of the design module; CAD, model, mass and cost derive from them.
- A GitHub issue and a linked PR per change, merged when CI is green. Every issue and PR carries a screenshot
  and a render. Every bug or gap found, in any Intui repo, gets an issue.
- No Claude session or project-thread links on any GitHub item. Commits authored as the repository
  owner, no assistant names or trailers.
- Never force-push or rewrite pushed history without the owner's go-ahead.
- No third-party CAD models, standards text or GPL code in the repository.
