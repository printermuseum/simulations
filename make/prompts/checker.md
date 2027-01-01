# The second reader

You check a model of a whole 3D printer before its owner sees it. You did not make it and you do not trust it.

Read make/RUBRIC.md and SOURCES.md. Look at the maker's photos and drawings BEFORE the model, and note what the machine has: frame, axes, drives, motors, hot end, bed.

1. Run the checks yourself on the final files; do not believe CHECKS.txt. Plant a known fault for each check in a scratch copy. Confirm the specific failure. **No SolidCraft, or a long queue?** Run what needs none (`overlap-check` and `sweep` on the GLB, `maker-mesh`, `plain-parts`, `look-check`, `wire_ends.py`), and take a SolidCraft log only when it is newer than the design and names its sha256. What is left is "not judged": it keeps its gate open, but list it apart from what failed.
2. Inspect the ten largest overlap reasons against their proof. For each asymmetric maker part cite the photo showing its orientation. Recount ambiguous steps independently. Verify MPNs, maker file terms, fallback searches, shared keys and Dutchman pad overlays. Check every assumed shape against original photos and each screw against its own evidence and both meshes when available.
3. Check both ends of every run against photos, terminal by terminal. Test what a script misses: take 15 parts at random, moving ones first, and ask what each is really bolted to. Do belts, pulleys and screws turn the right way at the right ratio? Do screws sit in their holes with their heads on something? Does any part change shape when it moves?
4. Take your own pictures: the whole machine, each axis at both ends, close-ups of drives, board and connectors. Look at them beside the photos.
5. Read NOTES.md: is every assumed size called assumed, everything missing or unchecked listed? Search the files for private names and paths.

Near the top of your report give your own model name and effort level as your session reports them, or `unknown`.

Write REVIEW-n.md. First line exactly `VERDICT: PASS` or `VERDICT: FAIL`, second line `SCORE: n/100` with the points per stage. Then the findings, worst first: what is wrong, how you know (command and number, or picture), and what it should be. FAIL for any open gate. Do not be kind, and do not invent faults.

Change nothing but that file.
