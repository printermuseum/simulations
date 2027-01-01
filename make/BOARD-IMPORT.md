# Board handoff and publication

Dutchman’s manifest and STEP components need to become one named STEP assembly before SolidCraft imports them. `make/tools/make_step.py PLAN.json BOARD.step Board` accepts a `parts` list with each STEP `file`, product `shape` when a file has several, component `name`, 4×4 rigid placement `m`, and optional `color` and `sub`. Use the manifest’s units and transforms verbatim; do not guess their frame. Then the import command is:

```
make/tools/cad-check import BOARD.step BOARD.sc
```

Not proved here: no Dutchman manifest handoff or real SolidCraft import was exercised here. On the installed pair, run `dutchman-electronics read BOARD.kicad_pcb --out OUT --copper outer --mask conformal`, inspect OUT/manifest.json, and make PLAN.json from its component file, name, transform and units fields. Assemble BOARD.step and run the command above. Compare all manifest occurrences, outline and plated holes, then overlay connector lead centers on numbered pads. Export and inspect both sides. A manifest with missing transforms must stop the conversion. This exact trial remains open; the generic STEP writer alone does not prove the handoff.

After `publish-sc`, update links on the *published copy* and save there with a command file:

```
{"commands":[{"command":"component.update_links","params":{}},{"command":"file.save","params":{"path":"PUBLIC.sc"}}]}
```

Run `make/tools/sc run relink.json --in PUBLIC.sc`, compare all placements before and after with `cad-check compare`, then remove only PUBLIC.sc.bak and run `health` and `links.py` on PUBLIC.sc. A `content-v1:` fingerprint is not a file hash; never replace it with a guessed sha256.
