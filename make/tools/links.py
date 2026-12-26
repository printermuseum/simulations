#!/usr/bin/env python3
"""links.py FILE.sc|DIR ...: which other files a design links to, and whether each is there. Exit 1 = a link is broken."""
import json, pathlib, sys, zipfile


def paths(o):
    if isinstance(o, dict):
        for k, v in o.items():
            if k == "path" and isinstance(v, str) and v.lower().endswith((".sc", ".step", ".stp")):
                yield v
            else:
                yield from paths(v)
    elif isinstance(o, list):
        for v in o:
            yield from paths(v)


bad = 0
for a in sys.argv[1:]:
    a = pathlib.Path(a)
    for f in sorted(a.rglob("*.sc")) if a.is_dir() else [a]:
        if not zipfile.is_zipfile(f):
            continue
        z, found = zipfile.ZipFile(f), set()
        for n in z.namelist():
            if n.endswith(".json"):
                try:
                    found |= set(paths(json.loads(z.read(n))))
                except ValueError:
                    pass
        for p in sorted(found):
            if p.startswith("parts/"):  # a library part's own note of where it lives in the vitamins repo
                continue
            there = (f.parent / p).exists() or p in z.namelist()
            step = not p.endswith(".sc")  # an imported STEP is stored inside, its path only tells where it came from
            bad += not there and not step
            print("ok     " if there else "origin " if step else "BROKEN ", f, "->", p)
sys.exit(bool(bad))
