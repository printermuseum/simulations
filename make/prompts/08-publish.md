# Stage 8: publish

Work only in your work folder. Read make/RUBRIC.md first. Never make up a size. Save scripts and results as you go, so that a stopped session loses nothing. Do not push or post anything.

The printer's folder in your clone of the collection is brands/BRAND/MODEL/ (collection.json). Follow ADDING.md for the tools, with these output folders.
1. The SolidCraft source goes to brands/BRAND/MODEL/model/ and is listed in machine.yaml as the collection's CONTRIBUTING.md says.
2. Write simulation/machine.json (start from make/template/machine.json). Run tools/poses.py, finer.py if round things look coarse, build_model.py with brands/BRAND/MODEL/simulation as its output, cables.py for live cables, clear_view.py, and pack_run.py into simulation/prints/NAME/ with a sim.json.
3. Add made_with to machine.json and to each sim.json (see AGENTS.md: from your own session, ask if you cannot see it, never guess).
4. Build the site: tools/pages.py --collection COLLECTION --out WORK/site. Serve it (python3 -m http.server -d WORK/site), run ROOT=WORK/site node tools/cards.mjs http://localhost:8000, then pages.py again. The link pictures stay in the site folder, not in the collection.
Then: python3 make/check.py --model brands/BRAND/MODEL/simulation, the collection's own checks (npm run validate, npm test), screenshots with tools/shoot.mjs, and a search of every new file (inside .sc zips and the G-code too) for names, addresses, paths, serial numbers and passwords. Use replace in machine.json for parts you may not share.
Write the pull request text into PR.md in your work folder, from the collection's pull request template and make/archive/pull_request_template-addition.md, and leave its boxes unticked. Tell the owner that "Allow edits by maintainers" must be on, from a fork under their own account, and that the maintainers will go through every detail. Commit on a new branch and show the owner. Push nothing until they say so.
