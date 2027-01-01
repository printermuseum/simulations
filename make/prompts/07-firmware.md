# Stage 7: firmware run

Use the simulator checkout (https://github.com/printermuseum/printer-simulators). If it has this machine or this board, use it: run a small print first, then the real one. If not, copy the nearest machine file and give pins, steps per mm, travel, switches and heaters their sources. A board whose processor is not simulated is a job of its own: say so to the owner before starting it.
The firmware is the maker's own file or the owner's build. Fetch it with a script, never commit it. No binary? Build the maker’s branch; record compiler, commit and patches. Never open a serial port of this computer and never talk to a real printer.
**It says `start` and then nothing?** It may wait for its first-run wizard or calibration. `[eeprom]` in the machine file holds the settings those leave behind, `[stays_on]` a motor it never lets go (`avr/README.md` there).
Slice the test print with this machine's own settings: 15 to 20 minutes long, a shape everybody may share, its licence cited. 3DBenchy at half size is a good one (its licence changed in 2025: read it on 3dbenchy.com). A printer with several nozzles prints with all of them, in several colours. Keep events.jsonl, the G-code and summary.json. Every BAD line is read and explained: firmware, config or simulator.
Done when stage 7 passes.
