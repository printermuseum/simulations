# Stage 4: motion

Give each axis its real joint: a slider per axis, turning motor shafts, pulleys, idlers and screws, tied at the true ratio (a 20 tooth GT2 pulley is 40 mm a turn; a screw's own lead). CoreXY: one helper per motor carries the sum of X and Y. Save with every joint at 0. Record each drive ratio as teeth or measured pitch diameters (screws: lead); compare those measurements with the modeled parts, then compare the resulting ratio with the joint. A typed ratio checked against itself is no proof.
**A belt** is one part, a plain band whose clamped ends ride with the carriage or the bed. The viewer draws the teeth and lets the rest run round the pulleys (`machine.belts` in ADDING.md), so draw it that way now.
Work out each limit from the faces that meet and set it. Compare with the published build volume and explain any difference.

Run cad-check motion in every configuration. It shows that the joints go and come back, **not** that the way is free: that is the sweep, on the mesh, without SolidCraft. Copy make/template/machine.json to WORK/moves.json with this machine's axes and limits (no "join", "replace" or "wires" yet), then

```
tools/poses.py PRINTER-moves.sc WORK/poses x=SLIDER:5,-100 y=SLIDER:5,100 z=SLIDER:5,150
tools/build_model.py WORK/poses WORK/moves.json WORK/moves
make/tools/sweep WORK/moves --plant                            it must find the planted block
make/tools/sweep WORK/moves --reasons WORK/sweep-reasons.csv --out WORK/sweep.json
```

Every collision is fixed or has its reason with a size (`overlap-check --help`). It also proves each limit: clear at it, and 1 mm past it something meets. Repeat it after step 5 with the wires and cables in. Check that no cut or feature stays behind when its part moves.
Done when stage 4 passes.
