#!/usr/bin/env python3
"""General board connector solids from explicit dimensions, never a board-specific replacement table.
PLAN.json: {name, kind, outer:[xmin,ymin,xmax,ymax], openings:[rectangle or polygon vertices,...], z0,z1,depth,color}.
Kinds: header-wall, screw-terminal, rj45, micro-usb, card-slot. Openings are measured from the layout and datasheet; no size is guessed.
"""
import argparse
import json
from pathlib import Path
import numpy as np
from brep import Solid, poly, prism, write


def connector(plan):
    if plan['kind'] not in {'header-wall','screw-terminal','rj45','micro-usb','card-slot'}: raise ValueError('unknown connector kind')
    x0,y0,x1,y1=map(float,plan['outer']);z0,z1,depth=map(float,(plan['z0'],plan['z1'],plan['depth']))
    if not x0<x1 or not y0<y1 or not 0<depth<z1-z0: raise ValueError('invalid body or opening depth')
    loops=[poly([(x0,y0),(x1,y0),(x1,y1),(x0,y1)])]
    for opening in plan['openings']:
        if len(opening)==4 and isinstance(opening[0],(int,float)):
            a,b,c,d=opening;vertices=[(a,b),(a,d),(c,d),(c,b)]
        else:vertices=opening
        if len(vertices)<3 or any(not x0<x<x1 or not y0<y<y1 for x,y in vertices):raise ValueError('opening must leave a wall')
        signed=sum(x*v-u*y for (x,y),(u,v) in zip(vertices,vertices[1:]+vertices[:1]))
        if signed>0:vertices=vertices[::-1]
        loops.append(poly(vertices))
    if len(loops)==1: raise ValueError('a connector needs its real opening')
    # A lower floor and upper walls: separate closed solids, with matching faces.
    return [prism(loops[:1],z0,z1-depth),prism(loops,z1-depth,z1)]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan',type=Path);p.add_argument('out');a=p.parse_args();plan=json.loads(a.plan.read_text());solids=connector(plan)
    write(solids,a.out,plan['name'],[plan['color']]*len(solids))

if __name__=='__main__':main()
