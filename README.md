# Make a 3D printer move in the browser

Point an AI agent at this repository, name a 3D printer, and it builds the whole machine: real parts, every screw, wiring, and then the printer's own firmware moving it. [See one print a boat](https://printermuseum.github.io/printrbot-models/sims/printrbot-play-benchy/).

**First version.** The Printrbot Play went the whole way. A first try by a fresh AI on another printer stopped early; what it tripped over is being fixed. Expect rough edges, and [tell us](https://github.com/printermuseum/simulations/issues).

## Start

1. Pick a printer nobody is on: **[PRINTERS.md](PRINTERS.md)**.
2. Say so: [comment on this issue](https://github.com/printermuseum/simulations/issues/1). It also shows how far each printer is.
3. Give this to your agent (Astra 6.3 or Opus 5.6, on high):

```
Clone https://github.com/printermuseum/simulations, read AGENTS.md there, and make this one: PRINTER, VERSION.
```

You need [SolidCraft](https://github.com/tangency-labs/solidcraft) (free) and, for the firmware part, Linux. Details, time and cost: [make/GUIDE.md](make/GUIDE.md).

**Tokens running out?** Work goes in steps. Stop after any of them and send what you have: a checked parts list or one good model file already helps the next person.

## What is here

| Where | What |
|---|---|
| [`AGENTS.md`](AGENTS.md) | The instructions your AI follows |
| [`make/`](make) | Guide, scoring rules, a prompt per step, and the checks |
| [`tools/`](tools), [`view/`](view) | From CAD and a recorded firmware run to the page in the browser ([ADDING.md](ADDING.md)) |

Finished printers go into the [Printer Museum Archives](https://github.com/printermuseum/archives), each in its own folder. The firmware simulators are in [printer-simulators](https://github.com/printermuseum/printer-simulators).

## Licence

Tools and viewer: MIT. A printer's model keeps the licence of the maker's files.
