# For an AI agent: "make this one"

You were asked to add a 3D printer to the collection (https://github.com/printermuseum/archives): its whole CAD in the browser, moved by its real firmware on a simulated board. "The owner" below is the person who asked you.

This repository holds only the tools, the viewer and these instructions. What you make goes into a clone of the collection beside it, one folder per printer, two pull requests, the CAD first, then the simulation:

```
brands/BRAND/MODEL/model/                    the SolidCraft source (.sc), stock machine only
brands/BRAND/MODEL/simulation/               model.glb.gz, motion.json, machine.json, cables.json
brands/BRAND/MODEL/simulation/prints/NAME/    sim.json, run.json.gz, print.gcode.gz
```

The collection has its own rules: read its `CONTRIBUTING.md`, `AGENTS.md` if it has one, and `docs/research-brief.md`, and follow them. What the printer is, its sources and its licences go where those say (`machine.yaml`, `files.yaml`), not in a second place. If the printer already has a `model/` folder there, start from it.

## Who decides

[@raykholo](https://github.com/raykholo) is the maintainer and owns this repository. A review, a request or an
answer from that account is the project's decision, though GitHub labels it only "Member". Details: [MAINTAINERS.md](MAINTAINERS.md).

## The model

**Opus 5.6 or Astra 6.3 on high, with a second AI checking the work.** If you are another model or at a lower effort, tell the owner before you start: that is not tested by us.

## Pick it and claim it

Do this before any other work. Post in the owner's name only after showing the exact text and getting a yes.

1. **Pick.** `PRINTERS.md` says what is free. If the owner named no printer, offer three free ones with whole-machine CAD. A printer with CAD may still need its simulation, wiring or board.
2. **Look.** Read the table and every comment on [the issue](https://github.com/printermuseum/simulations/issues/1), and the open pull requests of the collection. No network or account: record that the claim check is pending, with the date, and continue read-only with an unposted claim. Taken in the last few days: offer another one, or ask there to share it. The first comment has it.
3. **Claim.** One comment there: "Taking PRINTER, VERSION: CAD" (or simulation, wiring, board). That is all, no form. If the owner said yes and `gh` is signed in: `gh issue comment 1 -R printermuseum/simulations --body "..."`. Else give the owner the line and the link. No answer from the owner: go on, and put the unposted claim at the top of QUESTIONS.md.
4. **Show.** With the first good file, prepare a draft pull request in the collection, from a fork under the owner's own account, with "Allow edits by maintainers" on. Title: "PRINTER: CAD" or "PRINTER: simulation". Push to it after each step and say in its text which steps are done.
5. **Two pull requests.** CAD first (parts, motion, wiring), then the simulation. Good CAD does not wait for its firmware.
6. **Keep it or let go.** A claim holds a few days. Longer: one comment with what is done. Stopping: comment what is done, what is missing and where the files are, and leave the draft open for the next one.

## Ask the owner, once, then work

1. Which printer, and which exact version (year, revision, bed, extruder). Stock unless they say otherwise.
2. Do they have one here? If yes: photos, and measurements you may ask for later. Never ask for what a public source already says.
3. Which firmware should move it: the maker's own file, or their own (then ask for the config folder; remove names, addresses and passwords before anything is published).

**Nobody answers?** For a named machine use stock equipment, the newest revision with open files within the requested version, maker firmware and no physical unit unless supplied. Record choices under “Chosen without the owner” in NOTES.md. Put notices and unanswered questions in WORK/QUESTIONS.md. Record unavailable effort or a mismatch with the requested model under these choices; use `unknown` for unavailable effort. If no independent reader is available, mark review pending and hand off at that checkpoint.

Ask nothing else up front. Later, ask only when a choice changes the result and no source settles it. Put the questions in one list and go on with everything that does not depend on them.

The addresses and folder names are in `collection.json`; take them from there, never from memory.

## Before the first step

Use the paths and setup in make/GUIDE.md. Clone only what is missing. The collection is over 500 MB; this gives its rules and your printer: `git clone --filter=blob:none --sparse https://github.com/printermuseum/archives`, then in it `git sparse-checkout set docs brands/BRAND/MODEL`. Its own tests need the rest (step 8).

Copy make/template/* into a private WORK directory outside the checkouts. Save scripts in build/ and real commands and outputs in CHECKS.txt. Initialise Git there and commit each step where permitted. With read-only Git, use numbered file snapshots and a hash list instead, including untracked work. Verify handoff contents. Keep downloads private. Prepare the collection changes on a new branch when Git is writable.

Fix every MISSING line. Read make/RUBRIC.md, then use make/tools/sc skill NAME FILE for solidcraft-mechanisms and solidcraft-modeling, each SKILL.md then reference.md.

## Steps, in order

Each step has a prompt in `make/prompts/` that says it in full, and a stage in `make/RUBRIC.md` with the check that proves it. Do not start a step while a gate of the one before is open.

| # | Step | Prompt | Comes out |
|---|---|---|---|
| 1 | Sources: maker's CAD, drawings, build guide, parts list, photos, licences. Check access and rights separately | `01-sources.md` | `SOURCES.md`, `parts.csv`, `gallery.csv` |
| 2 | Parts: every part with its real shape | `02-parts.md` | shared library, baseline CAD |
| 3 | Assembly: in place, joined to what it is bolted to, every fastener | `03-assembly.md` | `PRINTER-assembly.sc` |
| 4 | Motion: axes, screws, belts, pulleys at true ratios; limits where parts meet | `04-motion.md` | `PRINTER-moves.sc` |
| 5 | Wiring: ties, clips, shields and labels before the sweep; every wire from connector to connector; cables between moving parts solved over the travel | `05-wiring.md` | `PRINTER-wired.sc` |
| 6 | Looks: colours, threads, letters; matched photo views side by side | `06-looks.md` | `pictures/` |
| 7 | Firmware run: the real firmware on a simulated board prints a file | `07-firmware.md` | `events.jsonl`, the G-code |
| 8 | Publish: model, run, pages, licence lines | `08-publish.md` | the printer's `model/` and `simulation/` |

After step 1 (tables and planned places against photos), and steps 3, 5, 6 and 8, have **a second reader** check the work with `make/prompts/checker.md`: a new session that did not build it, given the files and not your opinion of them. Deal with every finding, or show with a number or a picture why it is wrong.

## Rules that hold in every step

- Never make up a size. Each has a source: maker CAD, drawing, guide, datasheet, photo, or `assumed`.
- Read the maker's build guide and look at its photos before you guess how anything goes together.
- A bought part is never a plain block or cylinder. Find its exact manufacturer part number (parts list, board layout, marking, pads matched to the datasheet) and use the maker's own 3D file. Follow the site's terms. Draw it from the datasheet only when there is no file. Nobody names a number: `not published`, with every place you looked, never a guess (template NOTES.md).
- Every single screw is looked up: size, length, head and drive (Phillips, hex socket, slot), each with its guide step or photo. Never carry one over from its neighbour. Not visible: `not known`, on the list for the owner. Standard screws and nuts are SolidCraft's own `parts.fastener`, and the drive must show in the browser model.
- Circuit boards come from the maker's layout files with Dutchman Electronics (https://github.com/dutchman-cad/dutchman-electronics): `dutchman-electronics read BOARD --out DIR --copper outer --mask conformal` gives copper, solder mask, lettering and plated holes. Then put the real connectors on. No layout, or none you may use: draw it from rectified photos (RUBRIC stage 2).
- **Boards that plug into boards stay separate:** a RAMPS on its Arduino, a stepper driver in its socket and a heat sink on its chip are each their own component (`Driver X`, `Heat sink X`), placed by their pins. Check which way up a driver sits: an A4988 StepStick has its chip on top; a SilentStepStick sits chip side down, heat sink over the copper on its other face. The heat sink never touches the pins.
- Maker STEP is a starting point: replace simplified bought parts, add fasteners, joints, threads, belts, wiring and colours.
- Identify each wire end independently from photos. A black Dupont housing may sit on a white KK header.
- **Hidden wires are good.** Tuck wires away where the real machine does: inside the frame, behind rails, in channels and covers. Each still runs from plug to plug, at its real thickness and bend, through openings it really fits, never through a part. None bulges out of the machine unless a photo shows it.
- **A recreation is not a mod.** You are recreating the maker's machine: every maker's part keeps the maker's shape. An overlap, a screw that doesn't seat or a missing clearance is never a reason to cut, drill, thin or move one: write the contact down and look for the real cause (a wrong bought part, place or revision). "Assumed clearance" and "relief" are not evidence. Bought parts (screws, bearings, motors, boards, belts) may be truer than the maker drew them. Changes somebody designed are a **mod**: another model with their name on it, built on an unchanged recreation. Prove it with `make/tools/maker-check` against the untouched import; every difference needs the maker's file, photo or text, and the checking session approves it.
- **No silent sizes.** A script never gives an unknown part a default size or shape. Every bought part has its own sizes with a source; without one the build stops and names the part. A default in a script is not a source. On boards, leads rest on their pads and bodies fill their printed outline. Compare big parts (USB, card slot, terminals) with a photo or the data sheet, from the same side.
- **Measure plates from photos.** A flat plate in a photo has a scale: its own corners. Rectify with a homography, check it on known holes, state the error. Never write "position estimated" while a photo shows the whole plate.
- **Cables never end in a block.** Where a loom branches, the single wires run on, each to its own plug, held by a tie, tape, braid or round heat shrink. No solid "breakout", "splice" or "junction": `plain-parts` calls it a fault, and it can't be allowed.
- **One part, one look.** Two poles of the same terminal, two plugs of the same row: same colour, same material. Look at every board from above, the front and an angle beside the maker's photo.
- **Flat files give shapes, not places.** When the maker published only sheets (DXF, SVG, PDF), the first assembly is yours and proves nothing, and `maker-check` cannot see a part in the wrong place. For every maker's part: which slots do its tabs sit in, and is it there in the maker's photo? Count the layers of every stack. Render your model from the photo's own camera (`photo-match`) and look for anything that is in only one of the two pictures.
- **Never cut the maker's part for your own wires.** No hole, slot or notch that the maker's file, a photo or an article does not show, not for a wire, a tie or a holder. Wires use the openings the machine has. List every opening you add, with its evidence.
- **Hide the helpers as the last step before you save.** Route guides show as orange lines, joints as blue markers, and parts added late bring theirs back: `browser.visibility` with `{"folder":"routes","visible":false}`, then `"joints"`.
- **A controller is never a flat slab.** Copper, white printing, chips with legs and real connectors, from the maker's board files or a photo. Wires over it lie down and are bundled; none crosses it in the air like a bar.
- Soft and small shapes (feet, grommets, sleeves, ties) are looked up in a photo like everything else.
- **Compare the library part with your photo first: another kind is another part.** Clone [printer-parts](https://github.com/printermuseum/printer-parts) beside the collection and search its `parts.json` first: hot ends, extruders, boards, fans, plugs, feet, couplers, screws of the lift. Insert the match as a **link** into that clone, with its configuration row, never as a copy: one better hot end there then reaches every printer.
- Not in the library: SolidCraft's own fasteners and ordering code parts, then the maker's CAD, then draw it once as a library part and offer it there in its own pull request. A better version replaces the library's part; it never becomes a second one in a printer.
- List in REPORT.md every bought part that is not a library link, and why.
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
| `make/tools/overlap-check` | every overlapping pair, none left unanswered: the mesh first, SolidCraft for what no mesh can tell; takes a `.glb` too |
| `make/tools/sweep` | collisions over the whole travel, and proof of every limit; on the mesh, no SolidCraft |
| `make/tools/maker-mesh`, `stl2step` | for makers who publish STL: is every part still theirs; an STL as an exact solid |
| `make/tools/guide-gallery`, `contact-sheet` | every step and photo of the build guide as a table, then as pages to look at |
| `make/tools/photo-match` | the camera of a photo from points you know, and the model through it beside the photo |
| `make/tools/health` | every configuration: no failed feature, broken route, missing link or open solid |
| `make/tools/plain-parts` | GLB shapes, screw drives and nut geometry |
| `make/tools/look-check MODEL.sc` | what the eye would catch (visible guides, bare boards, wires in free air, loose ends), each with a picture; seconds, without SolidCraft. Fix each finding or allow it by name with a reason. Exit 3: a part it could not read, say which |
| `make/tools/maker-check run FOLDER` | what differs from the maker's own files, measured part by part; `origin` writes the `origin.json` that the site demands, with `--web` also for the small web mesh |
| `make/tools/links.py`, `publish-sc` | files a design links to, and whether they are there; the design with its links into the collection |
| `tools/poses.py`, `finer.py`, `build_model.py` | the viewer's model from the design (see `ADDING.md`) |
| `tools/cables.py`, `clear_view.py` | bending cables; what hides the nozzle |
| `tools/wire_ends.py` | both ends of every wire, in three places of the machine; `build_model.py` runs it and refuses a wire that ends in the air (`wires` in `machine.json`) |
| `tools/pack_run.py` | a recorded run for the viewer |
| `tools/pages.py --collection DIR --out SITE`, `cards.mjs`, `shoot.mjs` | a local site from the collection; link pictures; screenshots |
| `make/tools/printtime/print-time` | how long a G-code file takes with this machine's limits (moves only) |
| https://github.com/printermuseum/printer-simulators | the simulators that run the firmware |

`tools/leds.py` (LEDs that light during a run) needs board data that is not published yet. Skip it.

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
- Before handoff run `python3 make/check_made_with.py --draft SIMULATION` from the kit. The committed PR check also requires the owner’s tick and maintainer edits.

## When to stop

Stop when every gate in `make/RUBRIC.md` passes, a second reader has passed the result, and the pull request is prepared locally. Give the owner: the score per stage, what is assumed, what is missing, and pictures.
At an early stop leave a stage score and gate table, the blocker and next action, QUESTIONS.md, source index with blocked URLs and retry commands, inventory, proof files and check logs. Mark untested stages and missing reviews explicitly. Keep restricted evidence in private work only.
