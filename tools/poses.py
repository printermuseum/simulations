#!/usr/bin/env python3
"""poses.py DESIGN.sc OUT_DIR AXIS=JOINT:VALUE,VALUE...    e.g.  x=592:5,-100 y=590:5,100 z=588:5,150 e=593:5,90
JOINT is the number or the name (joint.list) of the joint that drives the axis. Take the slider itself: its values are millimetres and "deg_per_mm" in
machine.json is 1. A motor works too (values in degrees), but only if driving it really moves the slider: that is checked, and a pose that
moves nothing or does not come back stops the run. CHORD=0.2 in front makes a coarser, smaller model.
Asks SolidCraft where every part stands with each joint moved; writes model.glb and poses.json for build_model.py. Every joint is driven
twice: in a big assembly a few parts follow one drive late. The first value of each axis must be small (5; 170 degrees for a screw with a
fine pitch): the turning axes are read from it. Finished axes are kept while design and values stay the same, so a run that was cut off goes on."""
import hashlib,json,struct,subprocess,sys,os
from pathlib import Path
CLI=os.environ.get("SOLIDCRAFT_CLI") or str(Path(__file__).resolve().parents[1]/"make/tools/sc")
def nodes(p):
    b=Path(p).read_bytes(); n=struct.unpack("<I",b[12:16])[0]; return json.loads(b[20:20+n])["nodes"]
def places(N):
    "assembly path of every body -> its place in mm"
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"make/tools")); from meshlib import matrix; import collections; import numpy as np
    up={c:i for i,x in enumerate(N) for c in x.get("children",[])}; seen=collections.Counter(); out={}
    for i,x in enumerate(N):
        if "mesh" not in x: continue
        M,k,j=np.eye(4),[],i
        while j is not None: M=matrix(N[j])@M; k+=[N[j].get("name","")] if j in up else []; j=up.get(j)      # the top is named after the file: another name in every pose
        k="/".join(reversed(k)); seen[k]+=1; M[:3]*=1000; out[k,seen[k]]=M
    return out
def furthest(A,B):
    "the biggest change of place between two poses, in mm at 10 mm from each part's zero point"
    import numpy as np
    if A.keys()!=B.keys(): return float("inf")
    return max((float(np.abs((A[k]-B[k])@np.array([[0,10,0,0],[0,0,10,0],[0,0,0,10],[1,1,1,1]]))[:3].max()) for k in A),default=0)
def main():
    if "-h" in sys.argv or "--help" in sys.argv: print(__doc__); return
    if len(sys.argv)<3: sys.exit(__doc__)
    args=sys.argv[1:]
    machine=None
    if "--machine" in args:
        i=args.index("--machine"); machine=Path(args[i+1]); del args[i:i+2]
    points=None
    if "--points" in args:
        i=args.index("--points"); points=json.loads(Path(args[i+1]).read_text()); del args[i:i+2]
    f,out=args[:2]
    machine=machine or next((p for p in (Path(f).with_name("machine.json"),Path(out)/"machine.json") if p.exists()),None)
    if machine:
        sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"make/tools"))
        from motion_schema import reject_unsupported
        reject_unsupported(json.loads(machine.read_text()),"poses.py")
    out=Path(out).resolve(); out.mkdir(parents=True,exist_ok=True); C=lambda c,**p:dict(command=c,params=p); chord=float(os.environ.get("CHORD",.08)); stamp=hashlib.sha256(Path(f).read_bytes()).hexdigest()
    def run(name,what,cmds,files):
        mark=out/f"{name}.done"; what=json.dumps([stamp,what])
        cached=json.loads(mark.read_text()) if mark.exists() else None
        hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files if p.exists()}
        if isinstance(cached,dict) and cached.get("request")==what and cached.get("files")==hashes and len(hashes)==len(files): print(name,"kept from before",flush=True); return
        mark.unlink(missing_ok=True); (out/"run.json").write_text(json.dumps({"commands":cmds})); r=subprocess.run([CLI,"run",str(out/"run.json"),"--in",f],capture_output=True,text=True)
        if r.returncode: sys.exit((r.stderr or r.stdout)[-900:])
        mark.write_text(json.dumps({"request":what,"files":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}))
    run("model",chord,[C("file.export",path=str(out/"model.glb"),format="glb",chord=chord)],[out/"model.glb"]); base=places(nodes(out/"model.glb")); poses=[]
    configuration=json.loads(machine.read_text()) if machine else {}
    if configuration.get("delta"):
        from delta_motion import Delta
        solver=Delta(configuration); drives=configuration["delta"].get("drives")
        if not drives or len(drives)<3 or not points: sys.exit("delta: give delta.drives {tower axis: joint} and --points JSON with Cartesian {x,y,z} poses")
        samples=[{},*points,{}]; study="Export poses"; files=[out/f"p_delta_{i}.glb" for i in range(len(samples))]
        commands=[C("motion.study",name=study,steps=len(samples)-1,keys=[dict(joint=joint,points=[[i,solver.solve(q)["j"][axis]] for i,q in enumerate(samples)]) for axis,joint in drives.items()])]
        for i,file in enumerate(files): commands += [C("motion.play",study=study,step=i),C("file.export",path=str(file),format="glb",chord=chord)]
        run("delta",[configuration,points],commands,files)
        for q,file in zip(samples,files): poses.append(dict(axis="delta",v=0,q=q,nodes=nodes(file)))
        if furthest(base,places(nodes(files[-1])))>.02: sys.exit("delta did not come home with all drives set")
        solver.close()
    for a in ([] if configuration.get("delta") else args[2:]):
        ax,r=a.split("=",1); j,v=r.rsplit(":",1); V=[*map(float,v.split(",")),0]; files=[out/f"p_{ax}_{d:g}.glb" for d in V]
        drives={item.split("=",1)[0]:item.split("=",1)[1].rsplit(":",1)[0] for item in args[2:]}
        study="Export "+ax
        commands=[C("motion.study",name=study,steps=len(V)-1,keys=[dict(joint=int(joint) if joint.isdigit() else joint,points=[[i,d if key==ax else 0] for i,d in enumerate(V)]) for key,joint in drives.items()])]
        for i,p in enumerate(files): commands += [C("motion.play",study=study,step=i),C("file.export",path=str(p),format="glb",chord=2)]
        run(ax,[a,drives],commands,files)
        for d,p in zip(V,files):
            N=nodes(p); far=furthest(base,places(N)); poses.append(dict(axis=ax,v=d,nodes=N))
            if d and far<.001: (out/f"{ax}.done").unlink(); sys.exit(f"{ax}: driving joint {j} to {d:g} moved nothing. Is it linked to the slider? Drive the slider of this axis itself (values in mm, deg_per_mm 1).")
            if not d and far>.02: (out/f"{ax}.done").unlink(); sys.exit(f"{ax}: with joint {j} back at 0 a part stands {far:.2f} mm from where the design was saved. Save the design with every joint at 0, and look for a part that stays behind.")
        print(f"{ax}: moves, and comes back",flush=True)
    (out/"poses.json").write_text(json.dumps({"poses":poses,"files":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [out/"model.glb",*out.glob("p_*.glb")]}}))
if __name__=="__main__": main()
