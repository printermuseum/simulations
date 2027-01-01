# Stage 4: motion

Use the real joints and ratios. Straight axes use sliders; CoreXY has a helper per motor carrying X plus or minus Y. Deltas use the viewer’s `machine.delta.towers` and arm rules (ADDING.md); never the old second delta format. Save every drive at 0. Count the drawn pulley’s teeth: teeth × pitch × steps/mm must equal motor steps/turn; screws use measured lead.

A belt is a plain band, clamped ends riding with their carriage. Set its direction and measured pitch in machine.belts. Teeth and motion come from the viewer.

Set limits from meeting faces, compare with the published volume, explain differences. At each end stop the moving part touches the lever at the limit and clears it 0.5 mm before. Put axis, end, moving and switch names in `stop_contacts`; reasons cannot replace this test.

Run cad-check motion in each configuration. For loops set every independent drive at once with `motion.study` and `motion.play`; poses.py does this. Check the jointed export with overlap-check at home.

```
tools/poses.py PRINTER-moves.sc WORK/poses x=SLIDER:5,-100 y=SLIDER:5,100 z=SLIDER:5,150
tools/build_model.py WORK/poses WORK/moves.json WORK/moves
make/tools/sweep WORK/moves --plant
make/tools/sweep WORK/moves --reasons WORK/sweep-reasons.csv --out WORK/sweep.json
```

For a delta, poses.py takes `--machine MACHINE.json --points POINTS.json`, with delta.drives naming all joints; points are Cartesian XYZ objects. Sweep uses the same viewer solver, tower limits and delta.walls to report panel-limited room. `--part K/N` slices a long grid; an incomplete slice is never a pass. Inspect the whole room, including its edge.

Every collision needs a size and proof file. Maker contacts use `kind=as-drawn`, hashed maker file and named shapes; show them in `maker_contacts` on the page. They remain contacts, not claims of clearance. Limits must be clear and meet 1 mm past. Repeat with wiring; nothing may stay behind when its part moves. Stage 4 must pass.
