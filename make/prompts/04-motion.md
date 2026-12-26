# Stage 4: motion

Work only in your work folder. Read make/RUBRIC.md first. Never make up a size. Save scripts and results as you go, so that a stopped session loses nothing. Do not push or post anything.

Give each axis its real joint: a slider per axis, turning motor shafts, pulleys, idlers and screws, tied at the true ratio (a 20 tooth GT2 pulley is 40 mm a turn; a screw's own lead). CoreXY: one helper per motor carries the sum of X and Y. Work out each limit from the faces that meet, set it, then prove it with make/tools/overlap-check on a saved copy: clear at the end, overlap 1 mm past it. Compare with the published build volume and explain any difference.
Run cad-check motion and motion.interference in every configuration. Ask SolidCraft about few parts at a time: one hard pair can make a whole-machine query run for an hour. Check that no cut or feature stays behind when its part moves.
Done when stage 4 passes.
