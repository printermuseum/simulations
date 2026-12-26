<!-- Proposed addition to the collection's CONTRIBUTING.md. Nothing there is replaced. -->

## Simulations

A printer may have a simulation beside its CAD: the machine in the browser, moved by its real firmware on a simulated board. The CAD comes in one pull request, the simulation in a second one. Open them as drafts early. To take a printer, comment on [the issue](https://github.com/printermuseum/simulations/issues/1).

```
brands/BRAND/MODEL/model/                    SolidCraft source, listed in machine.yaml as above
brands/BRAND/MODEL/simulation/               model.glb.gz, motion.json, machine.json, cables.json
brands/BRAND/MODEL/simulation/prints/NAME/    sim.json, run.json.gz, print.gcode.gz
```

The tools, the scoring rules and the instructions for an AI agent are at https://github.com/printermuseum/simulations. You can point your own AI at them and say "make this one".

- The same rules as for models: stock machine only, only files that may be shared, a licence for what you add.
- "Allow edits by maintainers" must be on, from a fork under your own account. We go through the whole design, comment on every small thing, and fix it in your branch if you can't or don't want to.
- `made_with` in `simulation/machine.json` and in each print's `sim.json` says which AI models, at which effort, built and checked it, how many rounds it took and what a person did by hand. The pull request has the same, with a box you tick. It is your own word: nobody can verify it, and the checks on the model are what count.
- Recommended and required for no extra look: Opus 5.6 or Astra 6.3 on high, with a second AI checking the work. Less is not refused; it is looked at more closely. Work done by hand is welcome; say so.
