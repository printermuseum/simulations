# 2. Parts

Save the untouched maker import upright, bed level (`cad-check import`). Check body and component counts against the STEP, and read surface_bodies and warnings: exit 0 alone proves nothing. For independent CAD, measure the first assembly against drawings. Upside down: `cad-check import SOURCE.step OUT.sc --up=-z --turn 90` turns only top-level placements; keep the source.

STL only? `make/tools/stl2step` makes an exact solid; `maker-mesh MODEL.glb STL_FOLDER` checks the shapes. Internal closed slits stay. List unused maker parts with photo proof.

Apply AGENTS.md. Before naming axes, find them in the wiring text. Count bought-part levers and tabs. Before “not published,” inspect every full-size board photo for markings. Search printer-parts, compare the match with your photo, then link it: `component.insert_design {"path": ..., "configuration": "ROW"}`. Save all commands for one `batch.py` run. Standard fasteners need real drives, nut bores and flats. Record exact MPN, maker STEP and terms; a blocked download proves no absence.

Old KiCad `.brd`: `make/tools/brd2kicad.py OLD.brd NEW.kicad_pcb`, then Dutchman. Save its output; compare every connector lead with its numbered pad, pitch and photo. `board_parts.py` offers general openings with explicit dimensions. The board-to-SolidCraft handoff and exact pending trial are in `make/BOARD-IMPORT.md`.

`make_step.py PLAN.json OUT.step` batches explicit names, colors and rigid placements; `brep.py` supplies tubes and springs. Never invent missing sizes. `solid.coil` can stall; link a spring or sweep a circle on a saved helix. `solid.revolve` under 360 degrees uses the sketch normal. Run `plain-parts` on the export.
