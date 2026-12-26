# Which AI models can do this

Only what we tried and saw, as of 2026-12-25. Everything else is untested.

## The requirement

**Opus 5.6 or Astra 6.3 on high, with a second AI checking the work.**

Medium effort and smaller models are not tested by us.

The second AI is a new session that did not build the model, given `prompts/checker.md`.

## What we tried

**Claude Opus 5.6** (`claude-opus-5-6`), command line, no person in the loop during a round.
- Did: first building rounds for about 20 printer models or their parts, their separate checks, and the firmware simulators. A few small helper calls inside those runs used Claude Haiku 5.5; no job was given to Haiku.
- Effort: **not recorded**. No effort option was passed. Our configuration file today sets medium for this model, so these jobs probably ran at medium, but most ran on another computer and nothing in the job records proves it.
- Rounds needed: no job on a printer or its parts passed its first separate check (8 whole-printer models and 4 part or tool jobs checked, all FAIL; one of the eight failed only because the files were not there yet). Of the firmware simulators, those that passed needed 2, 4, 4 and 9 rounds; two more had not passed after 2 and 8.
- A first building round: middle case 5 hours, 134 turns, about $10 at API list price (range 6 minutes to 6 hours, $3 to $29).

**GPT-6.3 Astra** (`gpt-6.3-astra`), effort **high** in all 38 queued runs.
- Did: later rounds on the models Opus had started (wiring, moving cables, contact faults, looks) and several printers of its own.
- Rounds: several per printer and still open points. One printer had four versions (M3, M3b, M3c, M3d) with items open in each. One was accepted by its owner after its rounds.
- It had no separate AI checker; a person and our lead session looked. So its results and Opus's are **not comparable**.

## What they got wrong (both, from the review files and owner's comments)

- Plain blocks left for connectors, switches and motors, with right names and places.
- A required check not run, or run over part of the pairs and reported as complete.
- Sizes made up and not called assumed; "stand-in" lists missing.
- A belt joined to the motor while its clamps rode the bed; a motor joined to the wrong panel.
- A cut that stayed in space when its part moved, so the hot end lost its fins.
- Imported screws and cut threads left where native ones were asked for.
- A check reading the wrong field and reporting a clean model.
- Saying "done" with verification still open because a long check exceeded a time limit.

The separate checker found most of these. It is the part we would not leave out.

## If you try a smaller model or lower effort

Optional. Build one small printer with freely licensed STEP, stages 1 to 6, from an empty work folder, with no hints between at most 4 rounds. Have it scored by the usual second AI on high. A pass is every gate and 80 % of the points. Send the scores with your pull request, failures too.
