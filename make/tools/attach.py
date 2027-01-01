#!/usr/bin/env python3
"""Suggest a contact tree from a mesh export and named roots. Review it against fasteners and photos before making joints."""
import argparse
import json
import meshlib as ml
import re


def contacts(bodies, roots, gap=.08, soft=r'(?i)wire|loom|cable|sleeve'):
    by={b.name:b for b in bodies}
    if len(by)!=len(bodies): raise ValueError('use unique occurrence names')
    if set(roots)-by.keys(): raise ValueError('a root is absent from the mesh')
    if any(b.solid is None for b in bodies): raise ValueError('unreadable mesh; no attachment tree written')
    free=set(by)-set(roots); todo=list(roots); out=[]
    while todo:
        holder=todo.pop(0); a=by[holder]; held=[]
        for name in sorted(free):
            b=by[name]
            if re.search(soft,holder) and not re.search(soft,name): continue
            if ((a.box[0]-gap<=b.box[1]) & (b.box[0]-gap<=a.box[1])).all() and a.solid.min_gap(b.solid,gap*2)<=gap: held.append(name)
        if held: out.append([holder,*held])
        free.difference_update(held); todo.extend(held)
    return dict(groups=out,loose=sorted(free),status='suggested, needs photo review')


def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('mesh'); p.add_argument('--root',action='append',required=True); p.add_argument('--gap',type=float,default=.08); p.add_argument('--out',required=True); a=p.parse_args()
    if a.gap<=0: p.error('gap must be positive')
    result=contacts(ml.read(a.mesh),a.root,a.gap)
    from pathlib import Path
    Path(a.out).write_text(json.dumps(result,indent=2)+'\n')
    return bool(result['loose'])

if __name__=='__main__': raise SystemExit(main())
