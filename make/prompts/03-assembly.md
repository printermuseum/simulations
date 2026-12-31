# 3. Assembly

Ground one frame. Join each part to its real support, with official variants as configurations. For every screw identify its location, diameter, length, head and drive from its own guide step or photo. Never copy the neighbour. Each screw is its own component with the name of its place: `parts.fastener` or `component.insert_design`, then `component.rename`, then the next one. Check orientation, engagement and the actual recess on each head.

**Look before you go on.** Export the assembly as GLB and put it beside two or three of the maker's photos from the photos' own cameras (`make/tools/photo-match`). A part on the wrong side, a missing one, a silver nut that is black: this shows it in minutes, and it is cheap to mend now.

Compare against the saved baseline with cad-check compare. Explain intentional changes with distances. Run health, then `overlap-check ASSEMBLY.sc --reasons WORK/reasons.csv` until it exits 0: every overlap is fixed, or has its line with a size and the reason (`--help`). While you still move things about, ask the exported GLB instead: seconds, no SolidCraft. Check counts and shapes with `python3 make/check.py --glb ASSEMBLY.glb --evidence WORK/parts.csv`.
