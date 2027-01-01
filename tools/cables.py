#!/usr/bin/env python3
"""cables.py DESIGN.sc JOBS.json OUT.json [--fast]: the shape of every live cable (a SolidCraft route with a length) over the travel of what bends it.

JOBS.json: [{"name": body, "by": axis, "joint": joint that drives it, "deg_per_mm": n (1 for a slider), "from": mm, "to": mm, "steps": 17,
             "rides": [axes that carry it whole], "start": [point, direction into the cable], "end": point,
             "start_moves": true if the start moves with "by", else the end, "length": mm, "radius": mm}]
A cable bent by two axes (an extruder's loom: X and Z) also has "by2", "joint2", "deg_per_mm2", "from2", "to2", "steps2" (9); its moving end moves with both.
SolidCraft solves each shape and this traces the middle of the tube it draws. Finished rows stay in OUT.json.work/, so a run that was cut off goes on.
--fast solves the shapes here instead, as the least bending of a line of that length between two clamped ends (needs "end_direction", also into
the cable), and SolidCraft only checks the two far ends: more than 2 mm apart is a failure. Minutes instead of hours for X by Z."""
import argparse,hashlib,itertools,json,os,subprocess,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"make/tools"))
import kit_python
import numpy as np,trimesh
CLI=os.environ.get("SOLIDCRAFT_CLI") or str(Path(__file__).resolve().parents[1]/"make/tools/sc"); N=49; UNIT={"x":0,"y":1,"z":2}
def ring(s,t):
    "of all closed cuts through the plane (a looped cable is cut more than once), the one round the point t"
    K,i=np.unique(s.reshape(-1,3).round(4),axis=0,return_inverse=True); i=i.reshape(-1,2); from_=np.arange(len(K))
    while True:                                          # segments that share an end belong to one cut
        lo=np.minimum(from_[i[:,0]],from_[i[:,1]]); new=from_.copy(); np.minimum.at(new,i[:,0],lo); np.minimum.at(new,i[:,1],lo); new=new[new]
        if (new==from_).all(): break
        from_=new
    g=from_[i[:,0]]; return min((s[g==k] for k in np.unique(g)),key=lambda q:np.linalg.norm(q.mean((0,1))-t))
def even(P,L,what):
    "49 points at even distances"
    P=np.array(P); l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    if abs(l[-1]-L)>3: print(f"{what}: traced {l[-1]:.1f} mm of {L}")
    return np.c_[[np.interp(np.linspace(0,l[-1],N),l,P[:,k]) for k in range(3)]].T
def trace(f,p,d,end,L,near,step=1):
    if isinstance(f,trimesh.Trimesh):
        m=f
    else:
        m=trimesh.load(f,force="mesh"); V=m.vertices*1000; m=trimesh.Trimesh(np.c_[V[:,0],-V[:,2],V[:,1]],m.faces)
    if step<=0: raise ValueError("step must be positive")
    m.merge_vertices(); P=[p]; d=d/np.linalg.norm(d); run=0
    while run<L-2*step:                                       # cut the tube further on, take the middle of the cut
        t=P[-1]+step*d; s=trimesh.intersections.mesh_plane(m,d,t); s=ring(s,t) if len(s) else s; s=s[np.linalg.norm(s.mean(1)-t,axis=1)<near] if len(s) else s
        if len(s)<4: raise SystemExit(f"{f}: lost the tube after {run:.0f} mm")
        w=np.linalg.norm(s[:,1]-s[:,0],axis=1); c=(s.mean(1)*w[:,None]).sum(0)/w.sum(); q=c-P[-1]; run+=np.linalg.norm(q); d=q/np.linalg.norm(q)*.7+d*.3; d/=np.linalg.norm(d); P.append(c)
    P=np.array(P+[end]); l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    if abs(l[-1]-L)>3: print(f"{f}: traced {l[-1]:.1f} mm of {L}")
    return np.c_[[np.interp(np.linspace(0,l[-1],N),l,P[:,k]) for k in range(3)]].T

def bend(p0,t0,p1,t1,L):
    "the line of length L from p0 (leaving along t0) to p1 (arriving against t1) that bends least"
    from scipy.optimize import minimize
    p0,t0,p1,t1=(np.array(v,float) for v in (p0,t0,p1,t1)); t0/=np.linalg.norm(t0); t1/=np.linalg.norm(t1); h=L/(N-1); far=np.linalg.norm(p1-p0)
    if far>L-1e-6: raise SystemExit(f"a cable of {L} mm does not reach over {far:.1f} mm")
    A,B=np.vstack([p0,p0+t0*h]),np.vstack([p1+t1*h,p1]); s=np.linspace(0,1,N)[:,None]; k=L*.55
    x=((1-s)**3*p0+3*(1-s)**2*s*(p0+t0*k)+3*(1-s)*s**2*(p1+t1*k)+s**3*p1)[2:-2]
    def f(v,mu):
        P=np.vstack([A,v.reshape(-1,3),B]); d=np.diff(P,axis=0); l=np.linalg.norm(d,axis=1); b=np.diff(d,axis=0); g=np.zeros_like(P); q=2*b/h**2
        g[:-2]+=q; g[1:-1]-=2*q; g[2:]+=q; c=(l-h)/h; r=(2*mu*c/h/l)[:,None]*d; g[1:]+=r; g[:-1]-=r; return (b**2).sum()/h**2+mu*c@c,g[2:-2].ravel()
    for mu in (10,1e3,1e5): x=minimize(f,x.ravel(),args=(mu,),jac=True,method="L-BFGS-B",options=dict(maxiter=4000,maxfun=6000)).x.reshape(-1,3)
    P=np.vstack([A,x,B]); got=np.linalg.norm(np.diff(P,axis=0),axis=1).sum()
    if abs(got-L)>.01*L: raise SystemExit(f"no shape found: {got:.1f} mm instead of {L}")
    return even(P,L,"bend")
def ends(j,v,v2):
    o=np.eye(3)[UNIT[j["by"]]]*v+(0 if v2 is None else np.eye(3)[UNIT[j["by2"]]]*v2); a,b=np.array(j["start"][0],float),np.array(j["end"],float); return (a+o,b) if j["start_moves"] else (a,b+o)
def solidcraft(sc,j,places,T):
    "the shape at each place, as SolidCraft draws it"
    C=[]; last=None
    for i,(v,v2) in enumerate(places):
        if v2 is not None and v2!=last: C+=[{"command":"joint.drive","params":{"joint":j["joint2"],"values":[v2*j["deg_per_mm2"]]}}]*2; last=v2
        C+=[{"command":"joint.drive","params":{"joint":j["joint"],"values":[v*j["deg_per_mm"]]}}]*2+[{"command":"file.export","params":{"path":f"{T}/{i}.glb","format":"glb","chord":.03,"bodies":[j["name"]]}}]
    json.dump({"commands":C},open(f"{T}/run.json","w")); r=subprocess.run([CLI,"run",f"{T}/run.json","--in",sc],capture_output=True,text=True)
    if r.returncode: sys.exit(r.stderr[-900:])
    return [trace(f"{T}/{i}.glb",ends(j,*p)[0],np.array(j["start"][1],float),ends(j,*p)[1],j["length"],j["radius"]*1.6) for i,p in enumerate(places)]
def grid_job(j, directory, sc=None, row=None):
    """Use one or two axes, outermost first. Pre-exported jobs can
    share a mesh export for every cable in the same pose."""
    from itertools import product
    axes=j.get("grid",[j])
    ticks=[np.linspace(a["from"],a["to"],a.get("steps",7 if len(axes)>1 else 17)) for a in axes]
    points=list(product(*ticks))
    paths=[j.get("samples",directory+"/{i}.glb").format(i=i) for i in range(len(points))]
    if row is not None:
        if len(axes)!=2 or "samples" not in j: raise ValueError("rows require a sampled grid")
        cells=slice(row*len(ticks[1]),(row+1)*len(ticks[1]))
        points,paths=points[cells],paths[cells]
        ticks[0]=ticks[0][row:row+1]
    if "samples" not in j:
        commands=[]
        for values,path in zip(points,paths):
            for a,v in zip(axes,values):
                commands.extend([{"command":"joint.drive","params":{"joint":a["joint"],"values":[v*a["deg_per_mm"]]}}]*2)
            commands.append({"command":"file.export","params":{"path":path,"format":"glb","chord":.03,"bodies":[j["name"]]}})
        with open(directory+"/run.json","w") as stream:
            json.dump({"commands":commands},stream)
        subprocess.run([CLI,"run",directory+"/run.json","--in",sc],check=True)
    lines=[]
    for values,path in zip(points,paths):
        start=np.array(j["start"][0],float)
        end=np.array(j["end"],float)
        for a,v in zip(axes,values):
            offset=np.eye(3)[UNIT[a["by"]]]*v*a.get("sign",1)
            if a.get("start_moves",j.get("start_moves")): start+=offset
            else: end+=offset
        if "samples" in j:
            scene=trimesh.load_scene(path)
            mesh=scene.geometry[j["name"]]
            # Route meshes in a shared export are in the CAD frame.
            path=mesh
        lines.append(trace(path,start,np.array(j["start"][1],float),end,j["length"],j["radius"]*1.6,j.get("step",1)))
    shape=[len(t) for t in ticks]+[N,3]
    result=dict(name=j["name"],slide=j["rides"],radius=j["radius"],colour=j.get("colour","#1b1b1d"),
                lines=np.array(lines).reshape(shape).round(2).tolist())
    grid=[dict(by=a["by"],at=t.round(3).tolist()) for a,t in zip(axes,ticks)]
    if len(grid)==1: result.update(grid[0])
    else: result["grid"]=grid
    return result


def main():
    ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("design"); ap.add_argument("jobs"); ap.add_argument("out",type=Path); ap.add_argument("--fast",action="store_true"); o=ap.parse_args()
    work=Path(str(o.out)+".work").resolve(); work.mkdir(parents=True,exist_ok=True); res=[]; stamp=hashlib.sha256(Path(o.design).read_bytes()).hexdigest()
    for j in json.load(open(o.jobs)):
        if "grid" in j or "samples" in j:
            if o.fast: sys.exit("--fast uses by/by2 jobs; grid/samples jobs use their measured exports")
            with tempfile.TemporaryDirectory(dir=work) as directory:
                result=grid_job(j,directory,o.design)
                if "wrap" in j: result["wrap"]=j["wrap"]
                res.append(result)
            continue
        at=np.linspace(j["from"],j["to"],j.get("steps",17)); at2=np.linspace(j["from2"],j["to2"],j.get("steps2",9)) if "by2" in j else [None]; rows=[]
        fast_key=hashlib.sha256(json.dumps([stamp,j,hashlib.sha256(Path(__file__).read_bytes()).hexdigest()]).encode()).hexdigest()[:24]
        fast_file=work/(fast_key+"-fast.json")
        cached=json.loads(fast_file.read_text()) if o.fast and fast_file.exists() else None
        with tempfile.TemporaryDirectory(dir=work) as T:
            if cached is not None:
                rows=cached["rows"]
                if hashlib.sha256(json.dumps(rows).encode()).hexdigest()!=cached["sha256"]: sys.exit("cached cable shapes changed; remove the invalid fast cache and run again")
                print(j["name"],"validated fast shapes kept from before",flush=True)
            elif o.fast:
                if "end_direction" not in j: sys.exit(f"{j['name']}: --fast needs end_direction")
                solve=lambda v,v2: bend(ends(j,v,v2)[0],j["start"][1],ends(j,v,v2)[1],j["end_direction"],j["length"])
                two=[(at[0],at2[0]),(at[-1],at2[-1])]; off=[max(np.linalg.norm(P-q,axis=1).min() for q in solve(*p)) for p,P in zip(two,solidcraft(o.design,j,two,T))]
                print(f"{j['name']}: {max(off):.1f} mm from SolidCraft's shape at the two far ends",flush=True)
                if max(off)>2: sys.exit("more than 2 mm: check length and directions, or run without --fast")
                rows=[[solve(v,v2).round(2).tolist() for v in at] for v2 in at2]
                fast_file.write_text(json.dumps(dict(rows=rows,sha256=hashlib.sha256(json.dumps(rows).encode()).hexdigest())))
            else:
                for v2 in at2:
                    keep=work/(hashlib.sha256(json.dumps([stamp,j,v2]).encode()).hexdigest()[:16]+".json")
                    if not keep.exists(): keep.write_text(json.dumps([P.round(2).tolist() for P in solidcraft(o.design,j,[(v,v2) for v in at],T)]))
                    rows.append(json.loads(keep.read_text())); print(j["name"],"" if v2 is None else f"{j['by2']} {v2:.1f}","done",flush=True)
        res.append({"name":j["name"],**({"wrap":j["wrap"]} if "wrap" in j else {}),"by":j["by"],"slide":j["rides"],"radius":j["radius"],"colour":j.get("colour","#1b1b1d"),"at":at.round(3).tolist(),"lines":rows[len(rows)//2],**({"by2":j["by2"],"at2":np.round(at2,3).tolist(),"lines2":rows} if "by2" in j else {})})
    o.out.write_text(json.dumps(res,separators=(",",":")))
if __name__=="__main__": main()
