# Stage 2: parts

Work only in your work folder. Read make/RUBRIC.md first. Never make up a size. Save scripts and results as you go, so that a stopped session loses nothing. Do not push or post anything.

Import the maker's file untouched and record it (make/tools/cad-check import). It stands on Z with the print bed level. Then draw every part that is missing or is only a placeholder, each in its own file, from a datasheet or drawing, or from a photo with the size called assumed. For a bought part, first find its manufacturer part number and the maker's own STEP file, and write both in SOURCES.md; drawing it is the last resort. Screws, nuts, washers and bearings come from SolidCraft's parts.fastener with cosmetic thread; look up the head and the drive of every single screw in the guide's photos. Every other thread is rendered too (solid.thread without modeled).
Boards: Dutchman Electronics from the layout files, real connectors on top. A connector, socket, switch, motor or fan is never a box, also not a box with a pocket. Export a GLB and run make/tools/plain-parts on it. Put each part beside its photo and look.
Done when stage 2 passes, with every command's real output in CHECKS.txt.
