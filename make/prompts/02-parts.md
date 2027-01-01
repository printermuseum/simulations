# 2. Parts

Preserve the maker import upright with a level bed (cad-check import). For independent CAD save the first measured assembly and compare it to dimensioned drawings before further edits.

**The maker publishes STL or OpenSCAD only?** Turn each STL into an exact solid with `make/tools/stl2step` and import that; `make/tools/maker-mesh MODEL.glb STL_FOLDER` then says in seconds whether every part is still the maker's. Thin closed slits inside a printed part steer the slicer: they stay. List the maker's files this version doesn't use, with the photo that shows it.

Apply the part rules in AGENTS.md. Record exact MPN, manufacturer STEP and terms in SOURCES.md. Document the search for any datasheet fallback. A blocked download doesn't prove absence. Search printer-parts/parts.json before drawing any bought part, and link the match: `component.insert_design {"path": ..., "configuration": "ROW", "parameters": {...}}`. Add a missing part there once. Model drive cavities, nut bores and flats. Save the commands for all library parts together; `make/tools/batch.py WORK/parts.json WORK/part-*.json --save WORK/parts.sc` builds them in one turn. List assumed soft contours for review.

Two traps: `solid.coil` may not come back for a spring of many turns (link one, or sweep a circle along a helix from a file), and `solid.revolve` under 360 degrees turns about the sketch plane's normal, whatever `axis.dir` says.

Save the Dutchman command and output, check outline, holes, copper and mask, then place library connectors on numbered pads. Verify pitch, orientation and pin numbers against datasheets. Compare each part with its photo and run make/tools/plain-parts on the GLB.
