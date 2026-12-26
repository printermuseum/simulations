# Make your printer move in the browser

You point an AI agent at [this tool repository](https://github.com/printermuseum/simulations) and tell it which printer. It builds the CAD model, moves it with the printer's real firmware on a simulated board, and prepares a pull request to [the collection](https://github.com/printermuseum/archives). You look at pictures and answer a few questions.

Expect a long job, not one chat. In our work a whole printer took several rounds of building and checking over many hours. No printer of ours passed the separate check on the first try.

## What you need

| Thing | Version or size |
|---|---|
| An AI coding agent that can run programs on your computer | Claude Code, Codex CLI or similar |
| The model | **Opus 5.6 or Astra 6.3 on high, with a second AI checking the work.** Why, and what went wrong with them: [MODELS.md](MODELS.md) |
| [SolidCraft](https://solidcraft.io) | 0.72 or newer, free and open source. The command line program `solidcraft-cli` must be on your PATH (it is in the `.tar.gz` packages on [its releases page](https://github.com/tangency-labs/solidcraft/releases), under `bin/`) |
| Python | 3.11 or newer, with venv |
| Node | 18 or newer, with npm |
| git, and for the simulators gcc and make | libelf headers for 8-bit boards, Python headers (python3-dev) for Klipper |
| Computer | 64-bit Linux for the simulators. 16 GB of memory or more: one of our CAD jobs was capped at 10 GB. 8 cores help. About 20 GB of free disk |

The CAD part may work on macOS or Windows (WSL). We have not tried. The simulators need Linux.

## Start

```
git clone https://github.com/printermuseum/simulations
git clone https://github.com/printermuseum/archives
git clone https://github.com/printermuseum/printer-simulators
cd simulations
make/setup.sh && . make/env.sh && python3 make/check.py
```

Then start your agent in that folder and write:

> Read AGENTS.md and make this one: PRINTER, VERSION.

No printer in mind? [PRINTERS.md](../PRINTERS.md) says what is taken and what is free.

Add what you have: links to the maker's files, your own photos, your printer's config folder.

## What it asks you

The exact version, whether you have the machine, and which firmware. Later perhaps a few measurements. Answer "I don't know" when you don't: it then writes "assumed", which is the honest answer.

## Your part

Look at the pictures beside your machine. In our work the person with the printer saw things every check had passed: a connector that was a plain block, letters without their middles, a cable through a solder lug. Say what looks wrong. That is the most useful thing you can do.

## What comes out

- In the collection, in the printer's own folder `brands/BRAND/MODEL/`: `model/` with the SolidCraft source and `simulation/` with the printer for the browser and its prints, moved by the firmware's own motor pulses.
- A work folder with the SolidCraft files, the scripts that rebuild them, sources and notes.

## How long, how many rounds, what it costs

From our own records of the first building round per printer (20 jobs, one model, see MODELS.md):

| | lowest | middle | highest |
|---|---|---|---|
| Time, mostly waiting for CAD | 6 min | 5 h | 6 h (our time limit) |
| Turns | 10 | 134 | 350 |
| Cost at API list price | $3 | $10 | $29 |

A separate check took about 1 h and $3 in the middle case. Plan on three or more rounds of each. These figures are for the CAD model. The firmware simulation and the publishing steps come on top, and if your board is not simulated yet, adding it is the biggest job of all.

## Send it in

1. In the tool folder: `python3 tools/pages.py --collection ../archives --out ../work/site && python3 -m http.server -d ../work/site`, then open `http://localhost:8000/` and watch it.
2. Read the diff of the collection: only files you may share.
3. Fork [the collection repository](https://github.com/printermuseum/archives), push your branch and open a pull request. Fill in the form it shows.
4. **Leave "Allow edits by maintainers" on. This is required**, and a check looks for it. We go through your design part by part and comment on every small thing: a wrong screw head, a plug that isn't the real one, a colour. That is how every printer here gets good, ours included. Can't or don't want to fix something? Say so, and we fix it in your branch. GitHub offers the box only on a fork under your own account, not on an organisation's.

**How it was made.** The pull request form asks which AI models at which effort built and checked the model, how many rounds it took, and what you did by hand. You tick that it is true. It is your own word: nobody can verify it, and the checks on the model are what count. A check on the pull request only sees that nothing is missing. Below the requirement is not refused, it is looked at more closely.

By sending it you agree that the viewer files are shared under the licence you name in `credit`, which must be one the maker's files allow.
