# What counts as done, stage by stage

The test behind all of it: the owner puts a picture of the model beside a photo of the real machine and finds nothing missing, wrong, plain or grey.

**Scoring.** 100 points in 8 stages. Lines marked **G** are gates: one open gate fails the stage, whatever the points. A line scores all its points or none. Points count only with the proof on file (the command and its real output in `CHECKS.txt`, or a picture).
**Pass:** every gate passed and at least 80 points, as scored by a checker that did not build the model. **Finished:** every gate and 100, or each lost point named in `NOTES.md` with the reason nobody can get it (for example a size only a ruler on the machine can give).

**Always** (a breach fails the stage it happens in): no made-up size without the word assumed; a check counts only after it has been seen to fail on a known fault; an unreadable or timed-out answer is a failure; `errors`, `failures` and `error` are read as the program really writes them.

`python3 make/check.py` proves `health`, `overlap-check`, `plain-parts` and `look-check` can fail on your computer.

## 1. Sources (10)
| | Pts | What | Proof | Does not count |
|---|---|---|---|---|
| G | 3 | Licence of every file that will be published, and it allows publishing | `SOURCES.md` with addresses | "found on the internet", a licence nobody read |
| G | 4 | Installed counts from BOM, CAD or reconciled chapter and photo counts | parts.csv, gallery.csv and totals in NOTES.md | counts from your own model or assumed mirrors |
| | 3 | Build guide and photos of this exact version, read page by page | selected branches, steps and gallery indexes | photos of another version, guessing what a guide shows |

## 2. Parts (15)
| | Pts | What | Proof | Does not count |
|---|---|---|---|---|
| G | 3 | Shared library for all reusable parts. Bought parts use maker 3D by exact MPN, datasheet only if none exists. No number published or printed: say so, with every place you looked | terms, search, BOM, marking and numbered pad match in parts.csv. Compare shapes to photos, including soft parts. List assumptions for review | generic substitutes or one-off feet, plugs or fans |
| G | 3 | Maker board layouts through Dutchman Electronics with outer copper, conformal mask and library connectors | layout revision, import log, connector pin-to-pad overlay and close-ups. Run plain-parts on all parts with documented exceptions. **No layout you may use** (none published, or no licence): the search in no3d, the board drawn from rectified photos with the error stated, library connectors. The gate then counts as not possible: the stage can pass, these 3 points are lost | guessed boards or plain connectors; "no licence" without the search |
| G | 3 | Preserve all imported bodies and positions. For independent CAD verify every baseline dimension | cad-check import and compare, or measurements against cited drawings and comparison to saved baseline | visual estimates alone |
| | 3 | Threads rendered on every part that has one in real life, never cut | `model.threads` lists them | snapshots (they do not draw rendered threads) |
| G | 3 | Each screw size, head and drive individually proven and visible in public CAD | parts.csv linked from NOTES.md, guide step or photo, mesh check and close-up | a plain disc or inferred drive |
| | 0 | Every size has a source | the sizes table | a number with no origin |

## 3. Assembly (15)
| | Pts | What | Proof | Does not count |
|---|---|---|---|---|
| G | 3 | Every part of the list is there, in its count | --glb with --evidence, plus physical count against source list | one body standing for several parts |
| G | 4 | Each part is joined to what it is really fastened to; one grounded frame | joint list; 15 parts picked at random, checked against photos | everything grouped to the frame |
| G | 4 | Every maker's part has the maker's shape: nothing cut, drilled, thinned or moved to clear an overlap or pass a wire | `maker-check run` exits 0; the checker approved each difference | "assumed clearance"; a contact that was cut away instead of listed |
| G | 4 | No overlap but those listed with a reason | `overlap-check DESIGN.sc --reasons WORK/reasons.csv` exits 0; the checker read the reasons | pairs not checked; a reason without a size |
| | 4 | Each screw, nut, washer, insert, spring, tie is the right one, turned right and engaged | guide pages against the model | fasteners floating in holes of another size |

## 4. Motion (15)
| | Pts | What | Proof | Does not count |
|---|---|---|---|---|
| G | 4 | Every axis reaches both ends and returns; nothing left behind or loose | `cad-check motion`, in every configuration | one configuration |
| G | 4 | Limits are where parts meet, proven at each end: clear at it, overlap 1 mm past it | `sweep`: clear at each limit (0.001 mm contact tolerance, 0.000001 mm³), contact 1 mm past it, worst positions of the other axes recorded | limits copied from the published build volume |
| G | 3 | No collision over the travel, axes at their ends too | `sweep` exits 0 after finding its planted block: the full joint grid at ≤1 mm, both stop planes against the full travel of the other axes, plus repeatable random poses. Rerun the whole sweep after a repair; the checker reads every contact allowance | `cad-check motion` saying OK (it passes through parts); a sweep answering with 0 samples; a step over 1 mm |
| | 4 | Ratios are true: pulley teeth, screw lead, both motors of a CoreXY; belts stay in their clamps; parts keep their shape while moving | independently measured teeth, pitch diameters and screw leads against the modeled drive ratios; positions at both ends; pictures; volume of a cut part the same in every pose | a belt joined to the motor while its ends ride the bed; a cut that stays behind when the part moves |

## 5. Wiring (10)
| | Pts | What | Proof | Does not count |
|---|---|---|---|---|
| G | 4 | A cable between two parts that move against each other is a live cable with a real length and diameter | `route.check` and `sweep` with every live cable against bodies and other cables over the full joint grid; planted cable block found; pictures at both ends of every axis | a path drawn once at home; a check at one pose |
| G | 3 | No wire through metal or plastic, floating, stopping short or hanging below the nozzle | overlap check of all wires at several poses; `look-check` with every finding fixed or allowed by name with its reason | |
| G | 3 | Each end is what is really there, looked up one by one: the exact plug or housing, or bare tinned conductor on a lug with solder | --wire-ends against parts.csv, cited steps or photos and close-ups | the plug that matches the header, without a photo; insulation running through a lug |

## 6. Looks (15)
| | Pts | What | Proof | Does not count |
|---|---|---|---|---|
| G | 6 | At least four of the maker's or owner's photo views matched angle for angle, side by side, every difference written down | `photo-match`: camera good, pictures | pictures nobody looked at; a view turned by hand until it looked similar |
| | 4 | Every body has the colour and finish the photos show; nothing left default grey | pictures | guessed colours not called assumed |
| | 3 | Engraved text and logos, with open letters keeping their middles; set screws visible where the photo has them | close-ups | |
| | 2 | Close-ups: extruder, hot end and probe, Z drive, one joint cut open, board, belt clamps | pictures | |

## 7. Firmware run (10)
| | Pts | What | Proof | Does not count |
|---|---|---|---|---|
| G | 5 | The firmware itself, on a simulated board, prints a file to its end; heaters and motors off | the simulator's `summary.json`, every check good or each bad one explained | a G-code previewer; moving the model from the G-code |
| G | 2 | The recording and the file belong together | `pack_run.py` reports the nozzle within a few tenths of a millimetre | |
| | 3 | Pins, steps, switches and travel of the machine file each have a source; what is assumed is listed | the machine file | |

## 8. Published (10)
| | Pts | What | Proof | Does not count |
|---|---|---|---|---|
| G | 3 | Every rule agrees with CAD and every drive recess survives publication | build_model.py maximum difference ≤0.02 mm, --model with --evidence and public GLB close-ups | checking only the source |
| G | 3 | Nothing private and nothing you may not share; `credit` names the CAD's owner and licence | search of every new file, `.sc` files and G-code included | |
| | 2 | The viewer shows it: sliders, the print, "Clear view of the nozzle" | `tools/shoot.mjs` screenshots, looked at | the page loading without errors |
| | 2 | Its card and page | `cards.mjs`, `pages.py --check` | |

For overlap reasons, require a proof file and inspect the ten largest against it. An `as-drawn` contact remains visible on the printer page with the maker’s source shapes; it is never described as clearance. A soft part is not automatically exempt: without a measured deflection model and travel proof, its collision stays open. End stops must touch at the limit and clear 0.5 mm inward. Parts.csv photo citations are checked against a sibling gallery.csv when present; finish that index first.
