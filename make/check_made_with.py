#!/usr/bin/env python3
"""check_made_with.py --base REF [--event EVENT.json | --body FILE]: does a pull request say how its work was made?

Run it in the repository the pull request is for. Looks only at the models and prints the pull request adds or changes. Each needs
made_with, in one of two places. With a simulations.json there, its entry in that file. Else (one folder per printer, the layout in
collection.json) the printer's simulation/machine.json, and each print's sim.json:

  "made_with": {"builder": {"model": "...", "effort": "..."}, "checker": {"model": "...", "effort": "..."},
                "rounds": 3, "by_hand": "nothing"}

"builder" and "checker" may be lists. Work done without AI: {"model": "by hand"} (no effort). A value nobody can tell: "unknown".
The pull request text needs the ticked attestation line, and "Allow edits by maintainers" has to be on (read from the event). Exit 1 = something is missing. Below the requirement is only a warning.
It is the contributor's own word; nothing here can verify it."""
import argparse, json, re, subprocess, sys
from pathlib import Path

REQUIRED = "Opus 5.6 or Astra 6.3 on high, with a second AI checking the work"
ATTEST = "I attest that this is the model and effort that really did the work."
EXAMPLE = ('"made_with": {"builder": {"model": "claude-opus-5-6", "effort": "high"}, '
           '"checker": {"model": "claude-opus-5-6", "effort": "high"}, "rounds": 3, "by_hand": "nothing"}')
NO_AI = {"by hand", "none"}


def git(*a):
    return subprocess.run(["git", *a], capture_output=True, text=True, check=True).stdout


def entries(text):
    J = json.loads(text)
    return {(k, e[k]): e for k, key in (("model", "models"), ("sim", "simulations")) for e in J.get(key, [])}


def touched(base, now):
    try: old = entries(git("show", f"{base}:simulations.json"))
    except subprocess.CalledProcessError: old = {}
    out = {k for k, v in now.items() if old.get(k) != v}
    for f in git("diff", "--name-only", f"{base}...HEAD").splitlines():
        m = re.match(r"(model|sim)s/([^/]+)/(.+)", f)
        # pages and cards are written by tools from what is already there
        if m and m[3] not in ("index.html", "card.jpg"): out.add((m[1], m[2]))
    return sorted(out)


def judge(entry):
    """-> (what is missing, why it needs a closer look)"""
    miss, look = [], []
    w = (entry or {}).get("made_with")
    if not isinstance(w, dict):
        return [f"add {EXAMPLE}"], look
    for role in ("builder", "checker"):
        who = w.get(role)
        who = who if isinstance(who, list) else [who]
        if not who or not all(isinstance(x, dict) and str(x.get("model") or "").strip() for x in who):
            miss.append(f'made_with.{role}: give "model" (the exact name) and "effort"'); continue
        for x in who:
            model, effort = str(x["model"]).strip().lower(), str(x.get("effort") or "").strip().lower()
            if model in NO_AI:
                if role == "checker": look.append("no second AI checked the work")
                continue
            if not effort: miss.append(f'made_with.{role}: "effort" is missing for {x["model"]} (write "unknown" if nobody can tell)'); continue
            if not (re.search(r"opus[-_ ]?5[-.]6|6\.3[-_ ]?astra|astra[-_ ]?6\.3", model) and effort in ("high", "xhigh", "max")):
                look.append(f"{role} {x['model']} at {effort} effort is below or outside the requirement ({REQUIRED})")
    r = w.get("rounds")
    if not (isinstance(r, int) and not isinstance(r, bool) and r >= 0) and r != "unknown":
        miss.append('made_with.rounds: a whole number of build and check rounds, or "unknown"')
    if not (isinstance(w.get("by_hand"), str) and w["by_hand"].strip()):
        miss.append('made_with.by_hand: what a person did by hand, or "nothing"')
    return miss, look


def ticked(body):
    body = re.sub(r"<!--.*?-->", "", body or "", flags=re.S)
    return bool(re.search(r"^\s*[-*]\s*\[[xX]\]\s*" + re.escape(ATTEST), body, re.M))


def closed_to_us(event):
    """a pull request from another repository that the maintainers cannot push to"""
    p = event.get("pull_request") or {}
    repo = lambda side: ((p.get(side) or {}).get("repo") or {}).get("full_name")
    return bool(p) and repo("head") != repo("base") and p.get("maintainer_can_modify") is not True


def per_printer(base):
    """-> [(label, the entry that needs made_with, or None with a note)] for one folder per printer"""
    conf = Path(__file__).resolve().parent.parent / "collection.json"
    L = json.loads(conf.read_text())["layout"]
    printer = re.escape(L["printer"]).replace(r"\{brand\}", "[^/]+").replace(r"\{machine\}", "[^/]+")
    found = {}
    for f in git("diff", "--name-only", f"{base}...HEAD").splitlines():
        m = re.match(rf"({printer})/({re.escape(L['model'])}|{re.escape(L['simulation'])})/(.+)", f)
        if not m: continue
        here, half, rest = m.groups(); sim = f"{here}/{L['simulation']}"
        if half == L["simulation"]:
            p = re.match(rf"{re.escape(L['prints'])}/([^/]+)/", rest)
            if p: found[f"{sim}/{L['prints']}/{p[1]}", "sim.json"] = None; continue
        elif not rest.endswith(".sc"): continue      # pictures and exports that are made from the model
        found[sim, "machine.json"] = half
    out = []
    for (folder, name), half in sorted(found.items()):
        f = Path(folder, name)
        if not Path(folder).exists(): 
            if half == L["model"]: out.append((folder, None))      # CAD alone, no simulation
            continue
        try: entry = json.loads(f.read_text())
        except (OSError, ValueError): entry = {}
        out.append((f"{folder}/{name}", entry if isinstance(entry, dict) else {}))
    return out


def in_one_file(base):
    now = entries(Path("simulations.json").read_text()); out = []
    for kind, name in touched(base, now):
        if (kind, name) not in now and subprocess.run(["git", "cat-file", "-e", f"HEAD:{kind}s/{name}"], capture_output=True).returncode: continue  # removed
        out.append((f"{kind}s/{name} (in simulations.json)", now.get((kind, name), {})))
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--base")
    group.add_argument("--draft", type=Path, metavar="SIMULATION",
                       help="check an uncommitted simulation and all prints without Git or attestation")
    ap.add_argument("--event")
    ap.add_argument("--body")
    a = ap.parse_args()
    if a.draft:
        layout = json.loads((Path(__file__).resolve().parents[1] / "collection.json").read_text())["layout"]
        prints = a.draft / layout["prints"]
        files = [a.draft / "machine.json"]
        if prints.is_dir():
            files.extend(d / "sim.json" for d in prints.iterdir() if d.is_dir())
        if len(files) < 2:
            print("missing print directory")
            return 1
        todo = []
        for f in files:
            try:
                entry = json.loads(f.read_text())
            except (OSError, ValueError):
                entry = {}
            todo.append((str(f), entry if isinstance(entry, dict) else {}))
    else:
        try: todo = in_one_file(a.base) if Path("simulations.json").exists() else per_printer(a.base)
        except (OSError, ValueError, KeyError, TypeError) as e:
            print(f"::error::the list of models cannot be read: {type(e).__name__}"); return 1
    bad = judged = 0
    clean = lambda s: s.replace("%", "%25").replace("\r", " ").replace("\n", " ")
    for label, entry in todo:
        label = re.sub(r"[^\w./ ()-]", "?", label)
        if entry is None: print(f"::warning::closer look: {label}: CAD without a simulation, so no made_with to read"); continue
        judged += 1
        miss, look = judge(entry)
        for m in miss: print(f"::error::{label}: {clean(m)}"); bad += 1
        for m in look: print(f"::warning::closer look: {label}: {clean(m)}")
        if not miss: print(f"ok {label}: made_with is complete")
    if not judged:
        print("no model or print is added or changed: nothing to attest"); return 0
    if a.draft:
        return int(bool(bad))
    text = ""
    event = json.load(open(a.event)) if a.event else {}
    if a.body: text = open(a.body).read()
    elif a.event: text = (event.get("pull_request") or {}).get("body") or ""
    if closed_to_us(event):
        print('::error::tick "Allow edits by maintainers" on the right of the pull request, then push or edit the text to check again. '
              "The box is missing when the fork belongs to an organisation: use a fork under your own account"); bad += 1
    if not ticked(text):
        print(f'::error::the pull request text needs this line, ticked: "- [x] {ATTEST}" (under "How this was made")'); bad += 1
    conf = Path(__file__).resolve().parent.parent / "collection.json"
    if bad and conf.exists(): print(f"how to fill it in: {json.loads(conf.read_text())['tool_repo_url']}/blob/main/make/GUIDE.md")
    print(f"{bad} things to add" if bad else "all there")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
