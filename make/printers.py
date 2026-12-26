#!/usr/bin/env python3
"""printers.py ARCHIVES_CLONE [--check]: writes PRINTERS.md, what is being worked on and what is free, from make/printers.json and the collection's own data.
Needs PyYAML. A name in printers.json that the collection does not have is an error."""
import json, re, sys, collections
from pathlib import Path
import yaml

R = Path(__file__).resolve().parent.parent
A = Path(sys.argv[1]); P = json.loads((R / "make/printers.json").read_text()); C = json.loads((R / "collection.json").read_text())
OPEN = re.compile(r"\b(CC-BY|CC0|A?GPL|L?GPL|MIT|BSD|Apache|CERN)", re.I)
M = {}
for f in sorted(A.glob("brands/*/*/machine.yaml")):
    d = yaml.safe_load(f.read_text()); g = f.with_name("files.yaml"); L = (yaml.safe_load(g.read_text()) or {}).get("files", []) if g.exists() else []
    brand = (yaml.safe_load((f.parent.parent / "brand.yaml").read_text()) or {}).get("name", f.parent.parent.name)
    n = d["name"]; n = n if n.lower().startswith(brand.lower()) else f"{brand} {n}"
    M["/".join(f.parts[-3:-1])] = (n, d.get("process"), L)
used = [*P["taken"], *P["simulate"], *[k for k, _ in P["picks"]], *P["whole"]]
bad = [k for k in used if k not in M] + [k for k, c in collections.Counter(used).items() if c > 1]
if bad: sys.exit(f"unknown or listed twice: {bad}")

def openfile(k):
    """the licence of its openly licensed design files, or None"""
    l = [str(x.get("licence")) for x in M[k][2] if x.get("kind") in ("cad", "hardware", "source") and x.get("status") != "pending" and x.get("cad_origin") != "unofficial"]
    l = [x for x in l if OPEN.search(x) and not re.search(r"-N[CD]", x)]
    return l[0] if l else None

link = lambda k: f"[{M[k][0]}]({C['repo_url']}/tree/main/brands/{k})"
row = lambda k, *x: "| " + " | ".join([link(k), *x]) + " |"
claims = f"{C['tool_repo_url']}/issues?q=is%3Aissue+state%3Aopen+label%3Ataken"
new = f"{C['tool_repo_url']}/issues/new?template=take-a-printer.yml"
parts = [k for k in M if k not in used and openfile(k)]
rest = len(M) - len(used) - len(parts)
o = f"""# Which printer?

The museum lists {len(M):,} printers. Most have no 3D model yet, and only one works from CAD to firmware so far. Pick one nobody is on.

**Before you start:** look at [who has taken what]({claims}), then [take yours]({new}). One line is enough. No news for two weeks and it is free again.

## Good ones to start with

Whole-machine CAD from the maker or designer, under a licence that lets you publish your model. Not tried by us: the licence step still comes first. CAD like this is a head start, not a finished model: usually a STEP file that has to be rebuilt in SolidCraft with real parts, every screw, joints and wiring.

| Printer | What there is | Licence |
|---|---|---|
""" + "\n".join(row(k, t, openfile(k) or sys.exit(f"{k}: no open licence")) for k, t in P["picks"]) + f"""

## Not only whole printers

| You have | Do this |
|---|---|
| A few hours of tokens left | Steps 1 and 2 for one printer: sources, licences, parts list, real parts. A half-done model with honest notes is useful |
| A printer on your desk | Any printer below without CAD: photos and measurements are what nobody else has |
| A liking for firmware | Printers with a model that need their firmware run: see the next table, or add a board to [the simulators]({C['simulators_url']}) |
| A liking for electronics | 3D models of [60 open printer boards](https://github.com/printermuseum/boards), made from their layout files with [Dutchman Electronics](https://github.com/dutchman-cad/dutchman-electronics). The Printrboard is taken |
| Neither CAD nor tokens | [Report a mistake or send files]({C['repo_url']}/issues/new/choose) |

**Model there, simulation missing**

| Printer | State |
|---|---|
""" + "\n".join(row(k, t) for k, t in P["simulate"].items()) + f"""

## We are working on these

| Printer | Now |
|---|---|
""" + "\n".join(row(k, t) for k, t in sorted(P["taken"].items())) + f"""

## Free: whole-machine CAD published ({len(P['whole'])} more)

STEP, FreeCAD, SolidWorks, Fusion or SketchUp. STEP is the easiest start.

""" + ", ".join(link(k) for k in sorted(P["whole"])) + f"""

## Free: open design files, not checked for a whole machine ({len(parts)})

Printed parts, drawings or source files. You put the machine together from them, its guide and its parts list.

""" + ", ".join(link(k) for k in parts) + f"""

## Free: the other {rest:,}

No openly licensed design files known. These need somebody with the machine, or new sources: [browse the museum]({C['repo_url']}/tree/main/brands).

<sub>Written by make/printers.py from make/printers.json and the museum's data.</sub>
"""
f = R / "PRINTERS.md"
if "--check" in sys.argv: sys.exit(0 if f.exists() and f.read_text() == o else "PRINTERS.md is out of date")
f.write_text(o); print(f"{len(M)} printers: {len(P['taken'])} taken, {len(P['picks'])} picks, {len(P['whole'])} whole, {len(parts)} parts, {rest} rest")
