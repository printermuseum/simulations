# Make your printer move in the browser

Give an AI coding agent [the kit](https://github.com/printermuseum/simulations) and the request “Read AGENTS.md and make this one, PRINTER, VERSION.” Include any maker links and photos. Budget several rounds. First CAD builds took 6 minutes to 6 hours and cost $3–29 at list price, before review and simulation. Choose a free machine in [PRINTERS.md](../PRINTERS.md). See [tested models](MODELS.md).

Use Python 3.11+ with venv and [SolidCraft CLI](https://github.com/tangency-labs/solidcraft/releases) 0.72+ on PATH or set SOLIDCRAFT_BIN to its absolute path. SOLIDCRAFT_BIN selects the program; SOLIDCRAFT_CLI replaces the locked wrapper for tests only. For the site and for pictures beside photos add Git, Node 18+ (also needed by the shared delta solver), npm and a browser. Simulators need 64-bit Linux, gcc and make, plus libelf headers for 8-bit boards or Python headers for Klipper. Step 7 needs a sliced file: a slicer on PATH (or selected with SLICER), or finished G-code for this exact printer. No slicer: prepare a small relative-E shape with explicitly sourced nozzle, filament, heat and speed values; no machine defaults. Optional: `gh` (posts the claim), OpenSCAD (only for a maker's .scad source; the STL files go without it, see step 2). Allow 16 GB RAM and 20 GB disk.

## Start in the kit folder

Give the agent absolute paths for the kit, [collection](https://github.com/printermuseum/archives), [simulators](https://github.com/printermuseum/printer-simulators), [shared parts library](https://github.com/printermuseum/printer-parts) and private work directory. Reuse existing checkouts under any name. Run the following for CAD without a browser or administrator access; it also fetches the released [board importer](https://github.com/dutchman-cad/dutchman-electronics). Omit both `--cad-only` flags for full setup before step 3's photo views. Set CHROME to reuse a browser.

```
make/setup.sh --cad-only && . make/env.sh
python3 make/check.py --cad-only --work-dir WORK/preflight
```

Use a dedicated visible fixture directory. Interrupted runs keep files. Repeat the second command with `--only` and one of `programs`, `controls`, `build`, `export`, `health`, `overlap`, `plain` in order, or `cad` for all five CAD steps. Raise `--version-timeout 60` and `--timeout 600` (seconds) for queues. BUSY means the program timed out while queued, not missing. For an unbounded queue set CAD_CHECK_TIMEOUT=0. For standalone CAD tools export CAD_WORK_DIR as an existing absolute directory and CAD_CHECK_TIMEOUT in seconds.

**Long runs.** SolidCraft takes 10 to 30 minutes for one question about a whole machine, longer than most agents' command limit. Start it detached with its output in a file and look again later. Ask the mesh first (`overlap-check`, `sweep`, `maker-mesh`: seconds to minutes). One SolidCraft at a time: if yours sits behind a queue, stop waiting for a request if you must, but never delete its files.

## Review and send

Without replies, see NOTES.md for defaults and QUESTIONS.md for open questions. Compare close-ups against the real machine. Inspect the collection diff and licences. In the kit run `python3 tools/pages.py --collection COLLECTION --out WORK/site --site PUBLIC_URL` then `python3 -m http.server -d WORK/site`. If serving is unavailable, take screenshots without a port (`SHOOT_ROOT`, step 8) and transfer the site to a permitted host for interactive checks. Keep those checks pending until seen.

Use a fork under your own account and **leave “Allow edits by maintainers” on**. The maintainers review each detail and can help fix your branch. Only the owner confirms the model, effort, rounds and hand work, ticks the attestation and submits the collection pull request. The licence in credit must allow sharing the viewer files.
