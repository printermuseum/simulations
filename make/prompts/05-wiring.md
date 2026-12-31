# Stage 5: wiring

Reconcile the guide and board against every wire in parts.csv. Record lengths and fill the wire-end table linked in NOTES.md. Mark invisible details “not known” in QUESTIONS.md and keep the gate open. Run `python3 make/check.py --evidence WORK/parts.csv --wire-ends WORK/wire-ends.csv`. Publication checks this table again beside parts.csv.

A cable between two parts that move against each other is a live cable: route.create tied to both parts with its real cut length and diameter, a direction at each end, anchors only where a real clip or tie holds it, then route.body. Leads that ride along whole are fixed to their part. Each end is a plug or a soldered lug, never insulation through metal.
Wires that start and end in the same places travel together as one bundle: a hot end's heater and thermistor pairs take the same way into the sleeve. No pair makes its own loop unless a photo shows it. A pair is twisted only where a photo shows the twist. Curves are smooth, without corners, and ties hug the bundle.
A moving loom stands for its wires: draw the loom alone, list its wires in parts.csv, and let the single leads begin in its mouth. Its two ends name those leads in `wires.ends`.
Name the pin, lug or socket each wire ends on, never the whole motor or board: any point of a motor counts otherwise, also its bare side. The right part can still be the wrong terminal, so put a close-up beside the photo for every kind of end, not only for the board.
Check before you build: `overlap-check` and `sweep` on an exported GLB answer in seconds what costs SolidCraft a quarter of an hour.
Look at every cable at both ends of every axis and check it against the parts near it over the whole travel. Done when stage 5 passes.
