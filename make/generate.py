#!/usr/bin/env python3
"""generate.py [--check]: writes the files that hold addresses or folder names, from collection.json and make/src/ (edit them there).
--check changes nothing; exit 1 if something is out of date.  The tools read collection.json themselves."""
import json, re, sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent
C = json.loads((R / "collection.json").read_text())
check = "--check" in sys.argv
V = {k: C[k] for k in ("repo_url", "site", "tool_repo_url", "simulators_url", "parts_url")}
V["repo_dir"], V["tool_dir"] = (C[k].rstrip("/").rsplit("/", 1)[-1] for k in ("repo_url", "tool_repo_url"))
L = C["layout"]
V["printer"] = L["printer"].replace("{brand}", "BRAND").replace("{machine}", "MODEL")
V["model"], V["simulation"], V["prints"] = L["model"], L["simulation"], L["prints"]
V["tool_slug"] = C["tool_repo_url"].rstrip("/").split("github.com/")[-1]
g = L["printer"].replace("{brand}", "*").replace("{machine}", "*")
V["paths"] = f"      - '{g}/{L['model']}/**'\n      - '{g}/{L['simulation']}/**'"
OUT = {"AGENTS.md": "AGENTS.md", "GUIDE.md": "make/GUIDE.md", "07-firmware.md": "make/prompts/07-firmware.md",
       "08-publish.md": "make/prompts/08-publish.md", "pull_request_template.md": ".github/pull_request_template.md",
       "archive-contributing.md": "make/archive/CONTRIBUTING-addition.md", "archive-pr-template.md": "make/archive/pull_request_template-addition.md",
       "archive-agent-brief.md": "make/archive/agent-brief-addition.md", "archive-made-with.yml": "make/archive/made-with.yml"}
stale = []
for src, out in OUT.items():
    text = re.sub(r"(?<!\$)\{\{(\w+)\}\}", lambda m: V[m[1]], (R / "make/src" / src).read_text())
    f = R / out
    if f.exists() and f.read_text() == text: continue
    stale.append(out)
    if not check:
        f.parent.mkdir(parents=True, exist_ok=True); f.write_text(text)
print(("out of date: " if check else "written: ") + ", ".join(stale) if stale else "all up to date")
sys.exit(bool(stale) and check)
