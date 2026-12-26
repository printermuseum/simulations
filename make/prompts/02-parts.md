# 2. Parts

Preserve the maker import upright with a level bed (cad-check import). For independent CAD save the first measured assembly and compare it to dimensioned drawings before further edits.

Apply the part rules in AGENTS.md. Record exact MPN, manufacturer STEP and terms in SOURCES.md. Document the search for any datasheet fallback. A blocked download doesn't prove absence. Search printer-parts/parts.json before drawing any bought part, and link the match. Add a missing part there once. Model drive cavities, nut bores and flats. List assumed soft contours for review.

Save the Dutchman command and output, check outline, holes, copper and mask, then place library connectors on numbered pads. Verify pitch, orientation and pin numbers against datasheets. Compare each part with its photo and run make/tools/plain-parts on the GLB.
