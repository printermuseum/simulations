#!/usr/bin/env python3
"""Check the kit or a published simulation. Split a CAD run with --only build,
export, health, overlap and plain (in that order, same dedicated --work-dir).
Use --only controls for offline regression tests without SolidCraft."""
import argparse
import gzip
import json
import os
import re
import shlex
import shutil
import struct
import subprocess
import sys
from pathlib import Path

MAKE = Path(__file__).resolve().parent
TOOLS = MAKE / "tools"
BAD = []


def say(ok, what, hint=""):
    print(("ok      " if ok else "MISSING ") + what + ("" if ok or not hint else f"  ({hint})"), flush=True)
    if not ok:
        BAD.append(what)
    return ok


def run(args, timeout=None, **kw):
    cmd = list(map(str, args))
    print("+", shlex.join(cmd), flush=True)
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout or options.timeout, **kw)


def version(cmd, pattern=None, minimum=()):
    try:
        p = run(cmd, timeout=options.version_timeout)
        line = (p.stdout or p.stderr).strip().splitlines()[0]
        match = re.search(pattern, line) if pattern else None
        valid = not pattern or (match is not None and tuple(map(int, match.groups())) >= minimum)
        return say(p.returncode == 0 and valid, f"{cmd[0]} {line}", tail(p) if p.returncode else "requires " + ".".join(map(str, minimum)))
    except subprocess.TimeoutExpired:
        print(f"BUSY    {cmd[0]}: version request timed out; fixtures continue. Retry --only build --version-timeout SECONDS",flush=True)
        BAD.append(f"BUSY: version of {cmd[0]} remains unchecked")
        return True
    except (OSError, IndexError) as e:
        return say(False, str(cmd[0]), str(e))


def programs(cad_only):
    say(sys.version_info >= (3, 11), f"Python {sys.version.split()[0]}", "3.11 or newer")
    for mod in ("numpy", "trimesh", "manifold3d", "networkx", "scipy", "rtree", "shapely", "PIL", "yaml"):
        print("+ import", mod, flush=True)
        try:
            __import__(mod)
            say(True, f"Python module {mod}")
        except Exception as e:
            say(False, f"Python module {mod}", str(e))
    version(["dutchman-electronics", "--version"], r"(\d+)\.(\d+)", (0, 6))
    for name, what in (("gh", "posts the claim, with the owner's yes"), ("openscad", "only for a maker's .scad source; STL goes without it")):
        print(f"{'ok      ' if shutil.which(name) else 'optional'} {name}: {what}")
    slicer = os.getenv("SLICER") or shutil.which("prusa-slicer") or shutil.which("PrusaSlicer")
    print(f"{'ok      ' if slicer else 'optional'} prusa-slicer: slices the print of step 7; a finished G-code file for this printer also does")
    if cad_only:
        return
    version(["git", "--version"])
    version(["node", "--version"], r"^v(\d+)\.", (18,))
    version(["npm", "--version"])
    say((MAKE / "node_modules/playwright-core").is_dir(), "playwright-core", "run make/setup.sh")
    if say(bool(os.getenv("CHROME")), "CHROME", "run make/setup.sh, then . make/env.sh"):
        version([os.environ["CHROME"], "--version"])


def tail(p):
    return f"exit {p.returncode}: " + (p.stdout + p.stderr).strip()[-500:]


def answers(p):
    lines = p.stdout.strip().splitlines()
    if not lines or sum(line.startswith("answers:") for line in lines) != 1:
        return {}
    summary = re.fullmatch(r"answers: (\d+) overlap, (\d+) touching, (\d+) clear, (\d+) OPEN", lines[-1])
    if not summary or int(summary[2]) or int(summary[3]):
        return {}
    return {"overlap": int(summary[1]), "OPEN": int(summary[4])}


def overlap_ok(p, expected):
    if p.returncode or answers(p) != {"overlap": expected, "OPEN": 0}:
        return False
    lines = p.stdout.strip().splitlines()
    rows = [line for line in lines if re.match(r"^(overlap|OPEN|touching)\b", line)]
    if not expected:
        return not rows
    return len(rows) == 1 and bool(re.fullmatch(
        r"overlap\s+500(?:\.0+)?\s+(?:Plate \| USB port|USB port \| Plate)\s+\[(?:exact|mesh)\]", rows[0].strip()))


def box(x, name):
    return {"command": "solid.box", "params": {"center": [x, 0, 0], "width": 10, "length": 10,
            "height": 10, "operation": "new", "body_name": name}}


def produce(d, script, commands, args, output):
    (d / script).write_text(json.dumps({"commands": commands}))
    target = d / output
    target.unlink(missing_ok=True)
    cmd = [TOOLS / "sc", "run", script, "--quiet", *args]
    p = run(cmd, cwd=d)
    if p.returncode or not target.is_file() or not target.stat().st_size:
        target.unlink(missing_ok=True)
        raise RuntimeError(f"{shlex.join(map(str, cmd))} failed to create {output}, {tail(p)}")


def cad():
    d = options.work_dir.resolve()
    d.mkdir(parents=True, exist_ok=True)
    print("Fixtures:", d, flush=True)
    env = dict(os.environ, SOLIDCRAFT_CLI=str(TOOLS / "sc"), CAD_WORK_DIR=str(d), TMPDIR=str(d),
               CAD_CHECK_TIMEOUT=str(options.timeout))

    def test(name, *args):
        return run([sys.executable, TOOLS / name, *args], cwd=d, env=env)

    def selected(name):
        return options.only in (None, "cad", name)

    if selected("build"):
        if not version([TOOLS / "sc", "--version"], r"(?<!\d)(\d+)\.(\d+)", (0, 72)):
            return
        for name, x, body in (("good", 30, "Block"), ("faulty", 5, "USB port")):
            (d / f"{name}.glb").unlink(missing_ok=True)
            produce(d, f"{name}.json", [box(0, "Plate"), box(x, body)], ["--save", f"{name}.sc"], f"{name}.sc")
    if selected("export"):
        for name in ("good", "faulty"):
            export = {"command": "file.export", "params": {"path": f"{name}.glb", "format": "glb"}}
            produce(d, f"{name}-export.json", [export], ["--in", f"{name}.sc"], f"{name}.glb")
    if selected("health"):
        h = test("health", "good.sc")
        say(h.returncode == 0 and re.fullmatch(
            r"ok +[^\n]+ failed 0, rolled back 0, routes broken 0/0, links broken 0 \+ out of date 0 of 0, "
            r"open 0/2\n1 files, 0 with faults", h.stdout.strip()) is not None,
            "health sees two closed bodies", tail(h))
        (d / "broken.sc").write_bytes(b"not a design")
        h = test("health", "broken.sc")
        say(h.returncode == 1 and "NOT CHECKED: not a readable .sc" in h.stdout
            and h.stdout.splitlines()[-1] == "1 files, 1 with faults", "health rejects broken file", tail(h))
    if selected("overlap"):
        for name, expected in (("good", 0), ("faulty", 1)):
            p = test("overlap-check", f"{name}.sc")
            say(overlap_ok(p, expected), f"{name}: {expected} overlaps and 0 OPEN", tail(p))
    if selected("plain"):
        for name, expected in (("good", 0), ("faulty", 1)):
            p = test("plain-parts", f"{name}.glb", "--allow", "Plate|Block")
            summary = f"2 bodies, {expected} faults, 0 plain bodies to explain"
            say(p.returncode == expected and p.stdout.splitlines()[-1:] == [summary]
                and (not expected or "USB port: plain box" in p.stdout), f"{name}: plain-parts", tail(p))


def read_glb(path):
    b = path.read_bytes()
    if b.startswith(b"\x1f\x8b"):
        b = gzip.decompress(b)
    magic, version, length, n, tag = struct.unpack("<4sIII4s", b[:20])
    if (magic, version, length, tag) != (b"glTF", 2, len(b), b"JSON"):
        raise ValueError("bad GLB header")
    return json.loads(b[20:20+n])


def evidence(path, glb=None, ends=None):
    from evidence import audit
    faults = list(audit(path, read_glb(glb)["nodes"] if glb else None, ends))
    say(not faults, "parts evidence", "\n".join(faults))


def model(folder):
    machine = json.loads((folder / "machine.json").read_text())
    motion = json.loads((folder / "motion.json").read_text())
    m = motion["machine"]
    sys.path.insert(0,str(TOOLS))
    from motion_schema import reject_unsupported
    reject_unsupported(machine,"make/check.py")
    reject_unsupported(m,"make/check.py",motion)
    say(all("_example" not in obj and obj.get("title") != "MACHINE NAME"
            and "WHO, LICENCE" not in obj.get("credit", "") for obj in (machine, m)),
        "sample machine values replaced")
    g = read_glb(folder / "model.glb.gz")
    parts = motion["parts"]
    names = {p["name"] for p in parts}
    say(bool(parts) and all(0 <= p["n"] < len(g["nodes"]) and
        0 <= g["nodes"][p["n"]].get("mesh", -1) < len(g["meshes"]) for p in parts),
        f"{len(parts)} parts, each with its mesh")
    moving = {a for p in parts for a in p["slide"]} | {p["spin"]["by"] for p in parts if "spin" in p}
    say(bool(m["axes"]), "machine has axes")
    for a, axis in m["axes"].items():
        if a != "e":
            limits = axis.get("limits", [])
            say(a in moving and len(limits) == 2 and limits[0] < limits[1],
                f"axis {a}: something moves with it and it has limits")
    for s in m.get("switches", []):
        say(s["lever"] in names and s["button"] in names, f"end switch {s['axis']}: lever and button are parts")
    say(bool(m.get("credit")), "the model says whose CAD it is and under which licence")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    mode = ap.add_mutually_exclusive_group()
    ap.add_argument("--evidence", type=Path, metavar="PARTS.CSV")
    ap.add_argument("--wire-ends", type=Path, help="check both ends against --evidence")
    ap.add_argument("--allow", default="(?!)", help="explained plain bodies, as in plain-parts")
    mode.add_argument("--glb", type=Path, help="check an assembly export")
    mode.add_argument("--model", type=Path)
    mode.add_argument("--only", choices=["programs", "controls", "cad", "build", "export", "health", "overlap", "plain"])
    ap.add_argument("--cad-only", action="store_true", help="skip Git, Node and browser prerequisites")
    ap.add_argument("--work-dir", type=Path, default=Path(os.getenv("CAD_WORK_DIR", "preflight")),
                    help="dedicated fixture directory, overwritten on rebuild")
    ap.add_argument("--timeout", type=int, default=int(os.getenv("CAD_CHECK_TIMEOUT", "600")))
    ap.add_argument("--version-timeout", type=int, default=60)
    options = ap.parse_args()
    if options.wire_ends and not options.evidence:
        ap.error("--wire-ends requires --evidence")
    if options.only and options.evidence:
        ap.error("--only cannot be combined with --evidence")
    try:
        if options.model:
            model(options.model)
            options.glb = options.model / "model.glb.gz"
        if options.evidence:
            if options.model and not options.wire_ends:
                options.wire_ends = options.evidence.with_name("wire-ends.csv")
            evidence(options.evidence, options.glb, options.wire_ends)
            if options.model and options.wire_ends:
                p = run([sys.executable, MAKE.parent / "tools/wire_ends.py", options.model, "--table", options.wire_ends])
                say(p.returncode == 0, "each wire ends on the part or terminal of wire-ends.csv", tail(p))
        if options.glb:
            p = run([sys.executable, TOOLS / "plain-parts", options.glb, "--allow", options.allow, *(["--evidence",options.evidence] if options.evidence else [])])
            print(p.stdout, end="")
            say(p.returncode == 0, "exported shapes", tail(p))
        elif not options.evidence:
            if options.only in (None, "programs"):
                programs(options.cad_only)
            if options.only in (None, "controls"):
                p = run([sys.executable, MAKE / "test_checks.py"])
                say(p.returncode == 0, "offline controls", tail(p))
            if options.only not in ("programs", "controls"):
                cad()
    except (RuntimeError, OSError, ValueError, KeyError, IndexError, TypeError, struct.error, subprocess.TimeoutExpired) as e:
        say(False, "check failed", str(e))
    print(f"{len(BAD)} missing or failed" if BAD else "all good")
    sys.exit(bool(BAD))
