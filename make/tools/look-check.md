# Checking a printer's boards and wiring

Run from the repository root with Python 3.10 or newer, NumPy and Pillow.

```sh
python3 make/tools/look-check MODEL.sc --json-out work/out/check.json
python3 make/tools/test_look_check.py
```

The command reads the saved .sc archive without changing it or launching SolidCraft. It checks the saved pose only. Exit 0 means no findings, 1 means findings and 2 means bad arguments or an unreadable design. **Exit 3 means coverage incomplete** and takes priority over findings. Check the findings even then. The command lists unsupported records under `not covered` and names missing board or wiring geometry separately. The JSON fields `coverage.skipped` and `coverage.missing` contain the counts and full name lists.

For more than twelve findings of one kind on a model, the checker groups matching bundle names after removing colour, segment numbers and location suffixes. Each group has one representative picture and a JSON `members` list of all its findings. Singletons keep their usual format. `coverage.visible_guides` counts individual guides, and `coverage.live_cables` lists routes linked to active cable bodies.

Each finding gives the body or route name, XYZ in millimetres and a PNG under `work/out/<model stem>/`. Use `--pictures DIR` to separate runs. The six views show the offending part in orange, the reported point in red, nearby round bodies in blue and other part bounds in grey. Route lines connect saved anchors. The diagrams omit slack curves, holes and threads. Follow the current output's picture list since older files can remain in the directory.

JSON contains `model`, `coverage`, `findings` and `allowed`. Each finding has `kind`, `part`, `mm`, `problem`, `picture` and, for faces and wire ends, `side`. To accept a wire span or bend, supply its exact printed name and a reason, for example `--allow "Y lead 3=held under tension by the spring"`. Repeat as needed. This records the reason in the summary and JSON. A back face inside a housing whose outside is at most 25 mm behind it (JSON `covered`) can be excused as `--allow "BOARD NAME back=faces the wall of its box"`. Guides, other bare faces, loose ends and empty sleeves cannot be excused.

## What the checks mean

* **guide** compares each route ID to the saved hidden routes. Hiding the cable body leaves the helper line visible. Round and ribbon sections both count. Ribbon clearance uses half the width. Belts and grommets still have guides but are excluded from wire checks. Fixed routes can omit lengths. Sliding anchors are checked in the saved pose. Slack spans are drawn as chords and excluded from sleeve sampling.
* **board** checks named controller and driver substrates 0.35–3.5 mm thick and at least 10 mm across both ways. If either width is 25 mm or less, a visible electronic part such as a chip or header must stand on a face. Front follows the extrusion or local thin axis. Back is the opposite face. More than a quarter of 49 samples must be unobstructed for 12 mm. Named foil, markings, chips or other electronics within 0.6 mm count as detail.
* **free** looks for at least 80 mm of straight wire on a segment at least 85 mm long, sampled about every 4 mm. It allows 10 mm from the wire surface to a support. **strand** singles out thin runs up to 1.7 mm diameter crossing at least 40% of the machine's largest dimension with no companion within 5 mm at midspan. **outside** means over 45 mm beyond the bounds of supports and large parts. **bend** flags square joins and bends over about 34 degrees with centre radius below one wire diameter. Check the actual cable specification before changing a bend.
* **end** checks both ends of each piece and both transformed route anchors against other body bounds, sleeve paths and wire ends within 0.5 mm. The difference in radii allows smaller leads to fan out of a bundle. This tests proximity. It cannot certify a solder connection.
* **sleeve** checks the longest section of a named sleeve, sheath, hose, conduit or harness wrap at least 8 mm long. A smaller wire must fit inside at two of three sections near the middle. Hidden wires count.

The reader uses body names, placed boxes, cylinders, circular bends, sketch extrusions and imported boundary records. It also reads explicit XYZ paths and round pipes along named lines and counterclockwise arcs in a path sketch. Each placed pipe segment counts once in both `coverage.pipe_pieces` and `coverage.wire_pieces`. Endpoints and paths go into a 16 mm grid before exact distance tests. Keep meaningful body names such as `X driver PCB`, `MCU`, `Fan wire 1` and `Cable sleeve`.

Only constant sizes, the printers' offset-circle bend convention and roughly axis-aligned boards are supported. Box bounds can cover openings. A STEP import without readable geometry leaves the frame and supports uncertain. In that case the checker withholds outside, free and single-strand reports and lists unmatched ends as incomplete. It still checks visible guides, measurable boards, bends and sleeves. Appearance, visibility and empty component names can reveal missing wires but supply no path. Arbitrary sketch sweeps, motion, slack curves and unnamed parts need a separate review.

The test command builds eight bad and clean pairs plus fixed, ribbon and sliding routes under `work/out/tests`. It checks the public command, JSON, both sides, picture creation and a named exception. In-memory tests cover pipes, small carriers, chip packages, placed supports, bad caches, partial exports, unknown fields and grouping. The tests also read the supplied Simple Metal and CR-10 designs. Pass a directory as the test script's first argument to change the destination.

## STEP support bounds

For imports without boundary records, the checker reads version 10 of the model cache and version 5 of the binary bodies. It verifies the document and payload hashes, byte ranges and vertex records. It uses the final state's active bodies, applies body offsets and assembly placements, and counts those instances in `coverage.cached_parts`. Unsupported sharing transforms, stale data or damaged records leave coverage incomplete. The index and payload limits are 64 and 256 MiB respectively.

Simple Metal has no cache. For a single flattened import with an explicit body and item map, the reader follows solid edges to their vertices in the embedded STEP file (up to 16 MiB). It handles millimetres and centimetres, skips omitted bodies and applies the component tree's transforms. These instances count in `coverage.step_parts`.

Both readers estimate bounds from vertices and samples on circular edges. Curves can extend beyond the samples and boxes can cover empty space. Bounds can establish proximity but cannot supply the path of an imported wire.
