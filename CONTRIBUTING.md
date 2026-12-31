# Taking part

**Make a printer**

1. Pick one nobody is on: [PRINTERS.md](PRINTERS.md).
2. Comment on [the issue](https://github.com/printermuseum/simulations/issues/1) that you are taking it. That is the whole claim. You have a few days; say so if you need longer.
3. Point your AI at [AGENTS.md](AGENTS.md), or work by hand.
4. Open a draft pull request in [the museum](https://github.com/printermuseum/archives) as soon as you have a first good file, from a fork under your own account. **"Allow edits by maintainers" must be on.**
5. CAD is one pull request, the simulation a second one.

We go through every detail: each screw, each plug, each colour. Fix it, or say you'd rather not, and we do it in your branch.
Stopping halfway? Comment what you have and where it is.

**Improve the kit**

Found something that tripped your AI? [Open an issue](https://github.com/printermuseum/simulations/issues), or a pull request here. `make/generate.py` writes AGENTS.md, make/GUIDE.md and a few others from `make/src/`: edit them there, then run it.
Tests, none needs SolidCraft: `python3 make/generate.py --check && python3 make/test_checks.py && bash make/test_made_with.sh`, then `python3 make/tools/test_mesh_checks.py` and `python3 tests/test_viewer_tools.py` (2 to 3 minutes each).
