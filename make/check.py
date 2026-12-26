#!/usr/bin/env python3
"""check.py [--model models/NAME]: says what is missing, and proves that the checks can find a fault.

Without --model: the programs, the Python and Node parts, and SolidCraft. With SolidCraft it builds two small designs, one
good and one with a known fault, and runs health, overlap-check and plain-parts on them. A check that passes the faulty one is broken.
With --model: looks at a published model folder (model.glb.gz, motion.json).
Exit 0 = everything needed is there and every check behaved."""
import argparse, gzip, json, os, re, shutil, struct, subprocess, sys, tempfile
from pathlib import Path

MAKE = Path(__file__).resolve().parent; TOOLS = MAKE / "tools"; BAD = []


def say(ok, what, hint=""):
    print(("ok      " if ok else "MISSING ") + what + ("" if ok or not hint else f"  ({hint})"))
    if not ok: BAD.append(what)
    return ok


def version(cmd):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        return (p.stdout or p.stderr).strip().splitlines()[0] if p.returncode == 0 else None
    except (OSError, IndexError, subprocess.TimeoutExpired):
        return None


def programs():
    say(sys.version_info >= (3, 11), f"Python {sys.version.split()[0]}", "3.11 or newer")
    for name, cmd in (("git", ["git", "--version"]), ("node", ["node", "--version"]), ("npm", ["npm", "--version"])):
        v = version(cmd); say(bool(v), f"{name} {v or ''}".strip())
    for mod in ("numpy", "trimesh", "manifold3d"):
        try: __import__(mod); say(True, f"Python module {mod}")
        except ImportError: say(False, f"Python module {mod}", "run make/setup.sh, then . make/env.sh")
    say((MAKE / "node_modules/playwright-core").is_dir(), "playwright-core", "run make/setup.sh")
    c = os.environ.get("CHROME", "")
    v = version([c, "--version"]) if c else None
    say(bool(v), f"a browser for pictures: {v or 'CHROME does not start'}", "run make/setup.sh, then . make/env.sh; missing system libraries: sudo npx playwright-core install-deps chromium")


def run(args, **kw):
    return subprocess.run([str(a) for a in args], capture_output=True, text=True, timeout=600, **kw)


def build(d, name, commands):
    (d / f"{name}.json").write_text(json.dumps({"commands": commands}))
    p = run([TOOLS / "sc", "run", f"{name}.json", "--quiet", "--save", f"{name}.sc"], cwd=d)
    if not (d / f"{name}.sc").exists(): raise RuntimeError((p.stderr or p.stdout)[-800:])


def box(x, name):
    return [{"command": "solid.box", "params": {"center": [x, 0, 0], "width": 10, "length": 10, "height": 10, "operation": "new", "body_name": name}}]


def tail(p):
    return (p.stdout + p.stderr).strip()[-500:]


def cad():
    cli = os.environ.get("SOLIDCRAFT_BIN") or shutil.which("solidcraft-cli")
    if not say(bool(cli), "solidcraft-cli", "SolidCraft 0.72 or newer, see make/GUIDE.md"): return
    v = version([cli, "--version"])
    if not say(bool(v), f"SolidCraft runs: {v or ''}"): return
    env = {**os.environ, "SOLIDCRAFT_CLI": str(TOOLS / "sc")}
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        try:
            build(d, "good", box(0, "Plate") + box(30, "Block"))
            build(d, "faulty", box(0, "Plate") + box(5, "USB port"))
            (d / "x.json").write_text(json.dumps({"commands": [{"command": "file.export", "params": {"path": "faulty.glb", "format": "glb"}}]}))
            run([TOOLS / "sc", "run", "x.json", "--in", "faulty.sc", "--quiet"], cwd=d)
            h = run([sys.executable, TOOLS / "health", "good.sc"], cwd=d, env=env)
            say(h.returncode == 0, "health passes a whole design", tail(h))
            (d / "broken.sc").write_bytes(b"not a design")
            h = run([sys.executable, TOOLS / "health", "broken.sc"], cwd=d, env=env)
            say(h.returncode == 1, "health fails a broken file", tail(h))
            a = run([sys.executable, TOOLS / "overlap-check", "good.sc"], cwd=d, env=env)
            say(a.returncode == 0 and answers(a) == {"overlap": 0, "OPEN": 0}, "overlap-check finds nothing where nothing overlaps", tail(a))
            b = run([sys.executable, TOOLS / "overlap-check", "faulty.sc"], cwd=d, env=env)
            say(b.returncode == 0 and answers(b) == {"overlap": 1, "OPEN": 0}, "overlap-check finds the two boxes that overlap", tail(b))
            b = run([sys.executable, TOOLS / "plain-parts", "faulty.glb"], cwd=d)
            say(b.returncode == 1 and "FAULT" in b.stdout, "plain-parts faults a USB port that is a plain block", tail(b))
        except (RuntimeError, OSError, subprocess.TimeoutExpired) as e:
            say(False, "SolidCraft test designs", str(e)[-600:])


def answers(p):
    """the counts in overlap-check's last line; {} when it has none"""
    m = re.findall(r"^answers: (.*)$", p.stdout, re.M)
    n = {k: int(v) for v, k in re.findall(r"(\d+) (\w+)", m[-1])} if m else {}
    return {k: n[k] for k in ("overlap", "OPEN") if k in n}


def model(folder):
    f = Path(folder)
    M = json.loads((f / "motion.json").read_text()); m = M["machine"]
    b = gzip.decompress((f / "model.glb.gz").read_bytes()); n = struct.unpack("<I", b[12:16])[0]; G = json.loads(b[20:20 + n])
    names = {p["name"] for p in M["parts"]}
    say(all(p["n"] < len(G["nodes"]) and "mesh" in G["nodes"][p["n"]] for p in M["parts"]), f"{len(M['parts'])} parts, each with its mesh")
    moving = {a for p in M["parts"] for a in p["slide"]} | {p["spin"]["by"] for p in M["parts"] if "spin" in p}
    for a in m["axes"]:
        if a != "e": say(a in moving and "limits" in m["axes"][a], f"axis {a}: something moves with it and it has limits")
    for s in m.get("switches", []):
        say(s["lever"] in names and s["button"] in names, f"end switch {s['axis']}: lever and button are parts")
    say(bool(m.get("credit")), "the model says whose CAD it is and under which licence")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model")
    a = ap.parse_args()
    if a.model: model(a.model)
    else: programs(); cad()
    print(f"{len(BAD)} missing or failed" if BAD else "all good")
    sys.exit(bool(BAD))
