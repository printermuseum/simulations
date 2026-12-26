# Stage 5: wiring

Work only in your work folder. Read make/RUBRIC.md first. Never make up a size. Save scripts and results as you go, so that a stopped session loses nothing. Do not push or post anything.

List every wire from the build guide and the board: from which connector to which, colour, length. A cable between two parts that move against each other is a live cable: route.create tied to both parts with its real cut length and diameter, a direction at each end, anchors only where a real clip or tie holds it, then route.body. Leads that ride along whole are fixed to their part. Each end is a plug or a soldered lug, never insulation through metal.
Look at every cable at both ends of every axis and check it against the parts near it over the whole travel. Done when stage 5 passes.
First make the table of wire ends in NOTES.md, one row per end: which wire, what is on the end (Dupont housing, KK, JST XH, screw terminal with ferrule, bare tinned, solder lug, crimp lug), positions, colour, wire colours in order, what it plugs into, and the guide step or photo that shows it. Never take the plug from the header it sits on: a black Dupont housing on a white KK header is common on stepper motors. Not visible: `not known`, on the list for the owner.
