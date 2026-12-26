# 1. Sources

Before anything else: is this printer claimed for the owner? If not, do "Pick it and claim it" in AGENTS.md.

Read files.yaml and machine.yaml first. Find the assembly guide separately from the operating manual. Index CAD, drawings, layouts, parts lists, photos and firmware in SOURCES.md. Separate version, firmware build, release and page dates. Resolve mixed guide branches (mounts, wiring, bed, enclosure) before counting. Propose missing assembly links and supported corrections under the collection's rules.

**Access and rights.** Record failed URLs, status and date. Try the correct branch, release, archived copy or owner-supplied file. Check file-level terms for source, adaptations and public meshes separately. Keep unknown or forbidden inputs out of the design and exports. Stop prohibited publication. If printer CAD is unavailable or unusable, independent CAD from permitted measurements and drawings qualifies with a dimensioned baseline and terms of its own. Never trace restricted geometry. Missing required bought-part files or board layouts still block their gate.

**Photo proof.** Read every step. Index its gallery in gallery.csv, including alternate branches. Run `make/tools/contact-sheet WORK/gallery.csv WORK/sheets` (paths relative to CSV). Inspect every sheet. Thumbnails and video previews only locate evidence. Open original resolution for counts and shapes, cite chapter.step#index and describe visible features. If unresolved, get another view or a timestamped full frame.

**Installed counts.** Without a complete BOM, sum chapter lists by location and independently count installed parts in photos. Recount ambiguous wording from another angle, distinguish tails from locks and avoid counting the same tie in successive steps. Reconcile totals by part and chapter in NOTES.md. Exclude spares, packaging and removed parts. Count captive fasteners once. List contents and count a harness or factory assembly once unless expanded into children, then count only children. Expand to expose every screw. A hidden mirror inferred by symmetry remains unproved.

Fill parts.csv using the template notes. Run `python3 make/check.py --evidence WORK/parts.csv`. Resolve missing sources before building.
