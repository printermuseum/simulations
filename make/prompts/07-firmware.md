# Stage 7: firmware run

Work only in your work folder. Read make/RUBRIC.md first. Never make up a size. Save scripts and results as you go, so that a stopped session loses nothing. Do not push or post anything.

Clone https://github.com/printermuseum/printer-simulators. If it has this machine or this board, use it: run a small print first, then the real one. If not, copy the nearest machine file and give pins, steps per mm, travel, switches and heaters their sources. A board whose processor is not simulated is a job of its own: say so to the owner before starting it.
The firmware is the maker's own file or the owner's build. Fetch it with a script, never commit it. Never open a serial port of this computer and never talk to a real printer.
Slice the test print with this machine's own settings. Keep events.jsonl, the G-code and summary.json. Every BAD line is read and explained: firmware, config or simulator.
Done when stage 7 passes.
