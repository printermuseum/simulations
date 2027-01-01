#!/usr/bin/env python3
"""Move rough wire lines clear of meshes, swept meshes and each other. Endpoints stay fixed. Recheck the result with overlap-check and sweep."""
import argparse
import json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
import trimesh
import meshlib as ml


def relax(wires, bodies, gap=.35, iterations=200):
    if any(b.solid is None for b in bodies): raise ValueError('unreadable obstacle')
    points=[]; normals=[]
    for b in bodies:
        mesh=trimesh.Trimesh(b.V,b.F,process=False)
        p,f=trimesh.sample.sample_surface(mesh,max(100,int(mesh.area*2)),seed=1)
        points.extend(p); normals.extend(mesh.face_normals[f])
    if not points: raise ValueError('no obstacle surfaces')
    points=np.array(points); normals=np.array(normals); tree=cKDTree(points)
    paths=[np.array(w['p'],float) for w in wires]
    for path in paths:
        if len(path)<3: raise ValueError('wire needs endpoints and at least one free point')
    dense=[]
    for path,wire in zip(paths,wires):
        spacing=min(1.5,max(.1,float(wire['r'])))
        pieces=[a+(b-a)*t for a,b in zip(path[:-1],path[1:]) for t in np.linspace(0,1,max(1,int(np.ceil(np.linalg.norm(b-a)/spacing))),endpoint=False)]
        dense.append(np.array([*pieces,path[-1]]))
    paths=dense
    for _ in range(iterations):
        for i,(path,wire) in enumerate(zip(paths,wires)):
            distance,index=tree.query(path[1:-1]); delta=path[1:-1]-points[index]; normal=normals[index]
            signed=np.einsum('ij,ij->i',delta,normal)
            direction=np.where((signed<0)[:,None],normal,delta/np.maximum(distance[:,None],1e-9))
            push=np.maximum(0,wire['r']+gap-np.where(signed<0,signed,distance))[:,None]*direction
            for j,other in enumerate(paths):
                if i==j: continue
                dist,k=cKDTree(other).query(path[1:-1]); d=path[1:-1]-other[k]
                direction=d/np.maximum(dist[:,None],1e-9)
                direction[dist<1e-9]=[0,0,1 if i<j else -1]
                push+=np.maximum(0,wire['r']+wires[j]['r']+gap-dist)[:,None]*direction
            path[1:-1]+=.35*np.clip(push,-2,2)
    return [p.tolist() for p in paths]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('wires',type=Path);p.add_argument('obstacles',nargs='+');p.add_argument('--out',type=Path,required=True);p.add_argument('--gap',type=float,default=.35);p.add_argument('--iterations',type=int,default=200);a=p.parse_args()
    if a.gap<=0 or a.iterations<=0:p.error('gap and iterations must be positive')
    wires=json.loads(a.wires.read_text()); result=relax(wires,[b for file in a.obstacles for b in ml.read(file)],a.gap,a.iterations)
    a.out.write_text(json.dumps([dict(w,p=line) for w,line in zip(wires,result)],indent=2)+'\n')

if __name__=='__main__':main()
