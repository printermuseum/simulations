#!/usr/bin/env python3
"""batch.py OUT.json STEP.json... [--in DESIGN.sc] [--save DESIGN.sc]

Combine saved {"commands": [...]} steps into one reproducible CLI run. Use one
batch for reusable parts, then one for assembly, joints, wiring and exports.
No inferred sizes or machine-specific commands are added.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess


def combine(files):
    commands=[]
    for file in files:
        steps=json.loads(Path(file).read_text())['commands']
        if not isinstance(steps,list) or not all(isinstance(c,dict) and isinstance(c.get('command'),str) and isinstance(c.get('params',{}),dict) for c in steps):
            raise ValueError(f'{file}: expected commands with command and params')
        commands.extend(steps)
    if not commands: raise ValueError('no commands')
    return {'commands':commands}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path); p.add_argument('steps',nargs='+',type=Path)
    p.add_argument('--in',dest='design'); p.add_argument('--save')
    o=p.parse_args()
    o.out.write_text(json.dumps(combine(o.steps),indent=2)+'\n')
    args=[os.environ.get('SOLIDCRAFT_CLI',str(Path(__file__).with_name('sc'))),'run',str(o.out)]
    if o.design: args+=['--in',o.design]
    if o.save: args+=['--save',o.save]
    return subprocess.run(args,stdin=subprocess.DEVNULL).returncode


if __name__=='__main__': raise SystemExit(main())
