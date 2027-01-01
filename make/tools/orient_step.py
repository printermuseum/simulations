#!/usr/bin/env python3
"""Turn a STEP assembly upright by changing only top-level placements. --up accepts signed axes; --turn rotates about the new vertical. Shapes stay untouched."""
import argparse
from pathlib import Path
import re
import numpy as np
from make_step import File,refs,typ


def rotation(up, turn=0):
    v=np.eye(3)['xyz'.index(up[-1])]*(-1 if up.startswith('-') else 1)
    z=np.array([0.,0.,1.]);cross=np.cross(v,z);cos=float(v@z)
    if cos<-.999999:R=np.diag([1.,-1.,-1.])
    else:
        K=np.array([[0,-cross[2],cross[1]],[cross[2],0,-cross[0]],[-cross[1],cross[0],0]])
        R=np.eye(3)+K+K@K/(1+cos)
    angle=np.radians(turn);around=np.array([[np.cos(angle),-np.sin(angle),0],[np.sin(angle),np.cos(angle),0],[0,0,1]])
    M=np.eye(4);M[:3,:3]=around@R;return M


def orient(source,out,up,turn=0):
    f=File(source);E=f.E;text=Path(source).read_text();G=rotation(up,turn)
    usage={k:refs(E[k])[-2:] for k in f.by['NEXT_ASSEMBLY_USAGE_OCCURRENCE']}
    roots=set(f.prod)-{c for p,c in usage.values()}
    if len(roots)!=1:raise ValueError('expected one assembly root')
    root=roots.pop();rep=f.rep[root];parent=set(refs(E[rep]));pds={k:refs(E[k])[-1] for k in f.by['PRODUCT_DEFINITION_SHAPE']}
    def numbers(entity):return np.array([float(v) for v in re.search(r'\(([^()]*)\)\s*\)?$',E[entity])[1].split(',')])
    def axis(entity):
        p,z,x=refs(E[entity]);Z=numbers(z);Z/=np.linalg.norm(Z);X=numbers(x);X-=Z*(X@Z);X/=np.linalg.norm(X)
        M=np.eye(4);M[:3,:3]=np.array([X,np.cross(Z,X),Z]).T;M[:3,3]=numbers(p);return M
    fresh=[];edits={};placements=[];next_id=max(E)+1
    for key in f.by['CONTEXT_DEPENDENT_SHAPE_REPRESENTATION']:
        relation,definition=refs(E[key]);occurrence=pds[definition]
        if usage[occurrence][0]!=root:continue
        transforms=[i for i in refs(E[relation]) if typ(E[i])=='ITEM_DEFINED_TRANSFORMATION']
        if len(transforms)!=1:raise ValueError('ambiguous assembly transform')
        transform=transforms[0];a,b=refs(E[transform])[-2:]
        if (a in parent)==(b in parent):raise ValueError('ambiguous parent axis')
        target=a if a in parent else b;M=G@axis(target);p,z,x,placement=range(next_id,next_id+4);next_id+=4
        values=lambda v:'('+','.join(f'{n:.12f}' for n in v)+')'
        fresh += [f"#{p}=CARTESIAN_POINT('',{values(M[:3,3])});",f"#{z}=DIRECTION('',{values(M[:3,2])});",f"#{x}=DIRECTION('',{values(M[:3,0])});",f"#{placement}=AXIS2_PLACEMENT_3D('',#{p},#{z},#{x});"]
        edits[transform]=re.sub(rf'#{target}\b',f'#{placement}',E[transform]);placements.append(placement)
    if not placements:raise ValueError('no top-level occurrence placements; source unchanged')
    s=E[rep];start=s.index('(',s.index("'"));edits[rep]=s[:start+1]+','.join(f'#{i}' for i in placements)+','+s[start+1:]
    for key,value in edits.items():
        text,n=re.subn(rf'#{key}\s*=\s*{re.escape(E[key])}\s*;',lambda _:f'#{key}={value};',text)
        if n!=1:raise ValueError('entity could not be replaced once')
    end=text.rindex('ENDSEC');Path(out).write_text(text[:end]+'\n'.join(fresh)+'\n'+text[end:])


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source');p.add_argument('out');p.add_argument('--up',choices=['x','y','z','-x','-y','-z'],default='z');p.add_argument('--turn',type=float,default=0);a=p.parse_args();orient(a.source,a.out,a.up,a.turn)

if __name__=='__main__':main()
