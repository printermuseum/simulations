# Machine and selected branches
Revision, bed, extruder, firmware, branch choices and conflicting sources.

## Chosen without the owner

## Installed parts
Keep counts and the screw table in [parts.csv](parts.csv). Record chapter totals, independent photo recounts and discrepancies here.

- Use one row per primary mesh name, preserved through publication. Repeated instances may have numeric " (2)" suffixes. Give every screw a unique location name containing "screw", every nut a name containing "nut". Use installed quantities only.
- All rows need name, kind, installed, proof (step or photo and location), source and terms (SOURCES.md references). All except custom and wire need a shared library key. Leave irrelevant fields blank.
- bought, plug and soft need manufacturer + exact MPN in mpn, identification evidence in match, method maker3d or datasheet (search record in no3d). soft needs photo. Put each uncertain contour or size in assumed. One row covers all bodies inside such a part, its own screws too.
- The maker names no number and none is printed on the part: mpn `not published`, in match every place you looked (step, photo of the marking side, parts list), a photo, what is assumed, method photo if there is no datasheet either. Use `searched` with four citations: `guide: ...; photos: ...; files: ...; shop: ...`. The second reader checks them and sets `reviewed` to `yes`. These are counted as stated unknown, never as measured facts. The same words in another field remain missing. Never a number you only think fits.
- stock is what is bought by size: rods, ties, felt, tape. It needs size, match, photo and a library key, no mpn.
- board needs method dutchman, layout and output references in source, numbered pad comparison in match and plug names separated by | in connectors. Without a layout you may use: method photo, the search and the missing licence in no3d, photo and assumed (RUBRIC stage 2).
- screw needs installed 1, size, head and drive. For identical screws inside repeated bought parts, `assembly` names that bought-part row; library key and installed count must agree. Cite “step” or “photo” and its identifier for all three.

## [Wire ends](wire-ends.csv)
Use kind wire for each named two-ended run (installed 1). Divide branches at junctions. In wire-ends.csv give ends A and B, exact termination, wire-side part (kind plug, including lugs and ferrules), position count, housing or metal colour, ordered wire colours separated by | (unused for empty positions), mating part (PART, or PART/TERMINAL with the terminal's own body name: `Y switch/normally closed`) and proof such as “photo 5.33#2” or “step 5.33”. For bare tinned, bare stripped, molded or soldered ends leave part empty; `into sleeve` and `into loom` name that run as the mate. Each needs its own photo. Use `searched` and `reviewed` as above for a stated unknown termination. Set `seen` to `yes` or `taken from PART` and give the direction the leads leave in `leaves`.

## Travel
| Axis | Model limits (mm) | Published (mm) | Proof at both ends |
|---|---|---|---|

## Plain bodies and reasons
## Missing, unchecked, wrong
## Changes to maker parts
## Reproducible tool faults
