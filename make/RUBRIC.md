# What counts as done, stage by stage

The test behind all of it: the owner puts a picture of the model beside a photo of the real machine and finds nothing missing, wrong, plain or grey.

**Scoring.** 100 points in 8 stages. Lines marked **G** are gates: one open gate fails the stage, whatever the points. A line scores all its points or none. Points count only with the proof on file (the command and its real output in `CHECKS.txt`, or a picture).
**Pass:** every gate passed and at least 80 points, as scored by a checker that did not build the model. **Finished:** every gate and 100, or each lost point named in `NOTES.md` with the reason nobody can get it (for example a size only a ruler on the machine can give).

**Always** (a breach fails the stage it happens in): no made-up size without the word assumed; a check counts only after it has been seen to fail on a known fault; an unreadable or timed-out answer is a failure; `errors`, `failures` and `error` are read as the program really writes them.

`python3 make/check.py` proves `health`, `overlap-check` and `plain-parts` can fail on your computer.

## 1. Sources (10)
| | Pts | What | Proof | Does not count |
|---|---|---|---|---|
| G | 3 | Licence of every file that will be published, and it allows publishing | `SOURCES.md` with addresses | "found on the internet", a licence nobody read |
| G | 4 | Parts list with counts, from the maker's list or CAD | table in `NOTES.md` | a list made from your own model |
| | 3 | Build guide and photos of this exact version, read page by page | guide pages cited in `NOTES.md` | photos of another version, guessing what a guide shows |

## 2. Parts (15)
| | Pts | What | Proof | Does not count |
|---|---|---|---|---|
| G | 6 | Every bought part has its real shape: motors, couplers, probe, hot end, extruder, gears, pulleys, bearings, switches, fans, board and its connectors, sockets | `plain-parts` on a GLB export exits 0, each allowed plain body with its reason; a close-up of each connector beside a photo | a box with a pocket; right name, size and place |
| G | 3 | No file loses the maker's bodies or moves them | `cad-check import`, then `compare` | looking at it |
| G | 3 | Every screw: size, head and drive proven one by one, and the recess visible in the browser model | the screw table in `NOTES.md` with guide step or photo; a close-up | one drive for all; a plain cone or disc |
| | 3 | Threads rendered on every part that has one in real life, never cut | `model.threads` lists them | snapshots (they do not draw rendered threads) |
| | 0 | Every bought part has its manufacturer part number, and the maker's file or the reason there is none | `SOURCES.md` | a look-alike |
| | 0 | Every size has a source | the sizes table | a number with no origin |

## 3. Assembly (15)
| | Pts | What | Proof | Does not count |
|---|---|---|---|---|
| G | 3 | Every part of the list is there, in its count | count, model against list | one body standing for several parts |
| G | 4 | Each part is joined to what it is really fastened to; one grounded frame | joint list; 15 parts picked at random, checked against photos | everything grouped to the frame |
| G | 4 | No overlap but those listed with a reason | `overlap-check` over the whole machine, 0 OPEN | pairs not checked; excusing a pair by its name |
| | 4 | Each screw, nut, washer, insert, spring, tie is the right one, turned right and engaged | guide pages against the model | fasteners floating in holes of another size |

## 4. Motion (15)
| | Pts | What | Proof | Does not count |
|---|---|---|---|---|
| G | 4 | Every axis reaches both ends and returns; nothing left behind or loose | `cad-check motion`, in every configuration | one configuration |
| G | 4 | Limits are where parts meet, proven at each end: clear at it, overlap 1 mm past it | `overlap-check` on saved copies | limits copied from the published build volume |
| G | 3 | No collision over the travel, axes at their ends too | `motion.interference` sweeps, nothing unchecked | a sweep answering with 0 samples |
| | 4 | Ratios are true: pulley teeth, screw lead, both motors of a CoreXY; belts stay in their clamps; parts keep their shape while moving | positions at both ends; pictures; volume of a cut part the same in every pose | a belt joined to the motor while its ends ride the bed; a cut that stays behind when the part moves |

## 5. Wiring (10)
| | Pts | What | Proof | Does not count |
|---|---|---|---|---|
| G | 4 | A cable between two parts that move against each other is a live cable with a real length and diameter | `route.check` against the parts near it; pictures at both ends of every axis; the whole travel | a path drawn once at home; a check at one pose |
| G | 3 | No wire through metal or plastic, floating, stopping short or hanging below the nozzle | overlap check of all wires at several poses | |
| G | 3 | Each end is what is really there, looked up one by one: the exact plug or housing, or bare tinned conductor on a lug with solder | the table of wire ends with guide step or photo; close-ups | the plug that matches the header, without a photo; insulation running through a lug |

## 6. Looks (15)
| | Pts | What | Proof | Does not count |
|---|---|---|---|---|
| G | 6 | At least four of the maker's or owner's photo views matched angle for angle, side by side, every difference written down | pictures | pictures nobody looked at |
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
| G | 3 | Every rule of the model agrees with the CAD | `build_model.py` prints a largest difference of 0.02 mm or less | |
| G | 3 | Nothing private and nothing you may not share; `credit` names the CAD's owner and licence | search of every new file, `.sc` files and G-code included | |
| | 2 | The viewer shows it: sliders, the print, "Clear view of the nozzle" | `tools/shoot.mjs` screenshots, looked at | the page loading without errors |
| | 2 | Its card and page | `cards.mjs`, `pages.py --check` | |

## Lessons behind these lines

- The maker's build guide photos settle most questions. Read them before guessing.
- "A USB port and a memory card slot that were plain shapes should not have passed the checks." Right size and place prove nothing about shape.
- A checker reported no errors on a model with 163 failed features, because the answer was called `errors` and it read `error`.
- A maker's STEP can be a hollow shell, or contain two versions side by side. Check what you were given.
- Screenshots of a command line build leave rendered threads out. Never judge a thread by one.
- A cable that looks right at home can cross itself at the lowest Z. Check the whole travel.
