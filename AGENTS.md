# For an AI agent: "make this one"

You were asked to add a 3D printer to the collection (https://github.com/printermuseum/archives): its whole CAD in the browser, moved by its real firmware on a simulated board. "The owner" below is the person who asked you.

This repository holds only the tools, the viewer and these instructions. What you make goes into a clone of the collection beside it, one folder per printer, two pull requests, the CAD first, then the simulation:

```
brands/BRAND/MODEL/model/                    the SolidCraft source (.sc), stock machine only
brands/BRAND/MODEL/simulation/               model.glb.gz, motion.json, machine.json, cables.json
brands/BRAND/MODEL/simulation/prints/NAME/    sim.json, run.json.gz, print.gcode.gz
```

The collection has its own rules: read its `CONTRIBUTING.md`, `AGENTS.md` if it has one, and `docs/research-brief.md`, and follow them. What the printer is, its sources and its licences go where those say (`machine.yaml`, `files.yaml`), not in a second place. If the printer already has a `model/` folder there, start from it.

## The model

**Opus 5.6 or Astra 6.3 on high, with a second AI checking the work.** If you are another model or at a lower effort, tell the owner before you start: that is not tested by us.

## Which printer

`PRINTERS.md` says what is being worked on and what is free. If the owner named none, offer three free ones with whole-machine CAD. Read the comments on the "Who is making which printer" issue (https://github.com/printermuseum/simulations/issues/1) too. Give the owner one line to post there. As soon as there is a first good file, prepare a draft pull request with it; CAD and simulation are two pull requests, CAD first.

## Ask the owner, once, then work

1. Which printer, and which exact version (year, revision, bed, extruder). Stock unless they say otherwise.
2. Do they have one here? If yes: photos, and measurements you may ask for later. Never ask for what a public source already says.
3. Which firmware should move it: the maker's own file, or their own (then ask for the config folder; remove names, addresses and passwords before anything is published).

**Nobody answers?** Go on with: the stock machine, its newest revision that has open files, the maker's own firmware, nobody has one here. Write each such choice in `NOTES.md` under "Chosen without the owner".

Ask nothing else up front. Later, ask only when a choice changes the result and no source settles it. Put the questions in one list and go on with everything that does not depend on them.

The addresses and folder names are in `collection.json`; take them from there, never from memory.

## Before the first step

```
make/setup.sh && . make/env.sh && python3 make/check.py
```

Fix every MISSING line. Then read `make/RUBRIC.md` (what counts), and from SolidCraft itself: `solidcraft-cli skill solidcraft-mechanisms SKILL.md`, then `reference.md`, and the same for `solidcraft-modeling`.

Clone the collection beside this repository (`git clone https://github.com/printermuseum/archives ../archives`). Make a work folder outside both (`../work/PRINTER/`), copy `make/template/*` into it, and `git init` there. Commit after every step. Downloaded files stay in that folder and never enter the collection unless their licence allows it.

## Steps, in order

Each step has a prompt in `make/prompts/` that says it in full, and a stage in `make/RUBRIC.md` with the check that proves it. Do not start a step while a gate of the one before is open.

| # | Step | Prompt | Comes out |
|---|---|---|---|
| 1 | Sources: maker's CAD, drawings, build guide, parts list, photos, licences. **Stop if the licence forbids publishing** and say so | `01-sources.md` | `SOURCES.md`, the parts list in `NOTES.md` |
| 2 | Parts: every part with its real shape | `02-parts.md` | `parts/*.sc`, the imported maker's file |
| 3 | Assembly: in place, joined to what it is bolted to, every fastener | `03-assembly.md` | `PRINTER-assembly.sc` |
| 4 | Motion: axes, screws, belts, pulleys at true ratios; limits where parts meet | `04-motion.md` | `PRINTER-moves.sc` |
| 5 | Wiring: every wire from connector to connector; cables between moving parts solved over the travel | `05-wiring.md` | `PRINTER-wired.sc` |
| 6 | Looks: colours, threads, letters; matched photo views side by side | `06-looks.md` | `pictures/` |
| 7 | Firmware run: the real firmware on a simulated board prints a file | `07-firmware.md` | `events.jsonl`, the G-code |
| 8 | Publish: model, run, pages, licence lines | `08-publish.md` | the printer's `model/` and `simulation/` |

After steps 3, 5, 6 and 8, have **a second reader** check the work with `make/prompts/checker.md`: a new session that did not build it, given the files and not your opinion of them. Deal with every finding, or show with a number or a picture why it is wrong.

## Rules that hold in every step

- Never make up a size. Each has a source: maker CAD, drawing, guide, datasheet, photo, or `assumed`.
- Read the maker's build guide and look at its photos before you guess how anything goes together.
- A bought part is never a plain block or cylinder. Find its exact manufacturer part number (parts list, board layout, marking, pads matched to the datasheet) and use the maker's own 3D file. Follow the site's terms. Draw it from the datasheet only when there is no file.
- Every single screw is looked up: size, length, head and drive (Phillips, hex socket, slot), each with its guide step or photo. Never carry one over from its neighbour. Not visible: `not known`, on the list for the owner. Standard screws and nuts are SolidCraft's own `parts.fastener`, and the drive must show in the browser model.
- Circuit boards come from the maker's layout files with Dutchman Electronics (https://github.com/dutchman-cad/dutchman-electronics): `dutchman-electronics read BOARD --out DIR --copper outer --mask conformal` gives copper, solder mask, lettering and plated holes. Then put the real connectors on.
- A maker's STEP file is where the work starts, not a finished model. It is dead shapes: no joints, usually no threads, wires or belts, bought parts simplified, screws missing. Rebuild it in SolidCraft: real parts in place of simplified ones, every fastener, joints, wiring, colours.
- What is on the end of each wire is looked up, one end at a time. The plug is often not the one that matches the board's header: many motors come with plain black Dupont housings pushed onto a white KK header. Look at the photo.
- Soft and small shapes (feet, grommets, sleeves, ties) are looked up in a photo like everything else.
- A part used twice is one library file that the design links to, not a copy.
- Threads are rendered on the face of the shaft or hole, never cut.
- Every file is made by a saved script from the file before it, so it can be rebuilt.
- A check counts only after you have seen it fail on a known fault. An answer you cannot read is a failure.
- A check that ran out of time or skipped pairs did not pass. Say what was not checked.
- Right name, size and place prove nothing about shape. Look at every picture you make.
- Publish nothing you may not share: no maker's guide or photos, no files under a licence that forbids it, no names, addresses, passwords or serial numbers.
- Do not push, open a pull request or post anywhere before the owner says so.

## Tools

| Where | What |
|---|---|
| `make/tools/sc` | your `solidcraft-cli`, one run at a time |
| `make/tools/cad-check` | `import`, `measure`, `compare` (nothing lost or moved), `motion` (both ends and back) |
| `make/tools/overlap-check` | every overlapping pair, none left unanswered |
| `make/tools/health` | every configuration: no failed feature, broken route, missing link or open solid |
| `make/tools/plain-parts` | bought parts that are only a box or a cylinder, from a GLB export |
| `make/tools/links.py` | files a design links to, and whether they are there |
| `tools/poses.py`, `finer.py`, `build_model.py` | the viewer's model from the design (see `ADDING.md`) |
| `tools/cables.py`, `clear_view.py` | bending cables; what hides the nozzle |
| `tools/pack_run.py` | a recorded run for the viewer |
| `tools/pages.py --collection DIR --out SITE`, `cards.mjs`, `shoot.mjs` | a local site from the collection; link pictures; screenshots |
| `make/tools/printtime/print-time` | how long a G-code file takes with this machine's limits (moves only) |
| https://github.com/printermuseum/printer-simulators | the simulators that run the firmware |

`tools/leds.py` (LEDs that light during a run) needs board data that is not published yet. Skip it.
There is no shared library of parts published yet: draw the parts yourself, from datasheets and drawings, and use SolidCraft's own `parts.fastener` for screws, nuts, washers and bearings.

## Say how it was made

Every model you add gets `made_with` in its `simulation/machine.json`, every print in its `prints/NAME/sim.json`, and the pull request text gets the "How this was made" table (`make/archive/pull_request_template-addition.md`):

```
"made_with": {"builder": {"model": "claude-opus-5-6", "effort": "high"},
              "checker": {"model": "claude-opus-5-6", "effort": "high"},
              "rounds": 3, "by_hand": "nothing"}
```

- Take model and effort from your own session: what the program you run in reports, not what you were meant to be or what these pages ask for.
- If you cannot see your model or your effort, ask the person. Never guess. If nobody can tell, write `unknown`.
- The checker's own report names its model and effort. A list, when more than one model built or checked.
- Work a person did without AI is allowed: say what in `by_hand`.
- Leave the tick boxes in the pull request empty. Only the person ticks them.
- In the collection clone, `python3 ../simulations/make/check_made_with.py --base main --body PR.md` checks it before you hand over (commit first).

## When to stop

Stop when every gate in `make/RUBRIC.md` passes, a second reader has passed the result, and the pull request is prepared locally. Give the owner: the score per stage, what is assumed, what is missing, and pictures.
Stop earlier only when the licence forbids publishing, or a needed source or decision is missing and nothing else is left to do. Name it in one sentence.
