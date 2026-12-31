#!/usr/bin/env python3
"""wire_ends.py MODEL_DIR [MACHINE.json] [--list] [--table WIRE-ENDS.csv]: does every wire of a packed model reach something at BOTH ends?

MODEL_DIR has model.glb.gz and motion.json (build_model.py). machine.json says what each wire ends in:
  "wires": {"are": "regex of every wire's name", "gap": 0.5, "ends": [["regex of wire names", "regex of the parts at one end", "regex of the parts at the other end"], ...]}
Every wire (and every bending cable of cables.json) needs a rule and every rule a wire. The distance goes from the rim of the wire's flat end to the surface of the part, 0 when the end is inside the part.
The first rule that fits a wire counts, its two ends may come in either order, and it is measured in three places of the machine (all axes at one limit, in the middle,
at the other limit), so a wire that stays behind is found too. --list shows the parts nearest to each end, to write the rules from. build_model.py runs this and refuses a bad model.
An end may also name a bending cable (a loom that leads come out of), and a cable's end the leads that leave it: measured to the loom's mouth.
A rule that fits a whole bought part passes on any point of it, a bare side too: name the socket, pin or lug. --table compares with your own list: each end
must reach the very part under "mate" there ("PART" or "PART/TERMINAL", the terminal's own body), so a wire on the wrong lug of the right switch is found.
A model without wires passes; a part that is called a wire while machine.json has no rules does not. Needs numpy."""
import gzip,json,re,struct,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"make/tools"))
import kit_python
import numpy as np
WIRE=r"\b([Ww]ire|[Ll]ead)\b.*, \w+"                      # what counts as a wire when machine.json doesn't say
def load(d):
    b=gzip.decompress((Path(d)/"model.glb.gz").read_bytes()); n=struct.unpack("<I",b[12:16])[0]; G=json.loads(b[20:20+n]); B=b[28+n:]; P=json.loads((Path(d)/"motion.json").read_text())
    def acc(i):
        a=G["accessors"][i]; v=G["bufferViews"][a["bufferView"]]; T={5126:np.float32,5125:np.uint32,5123:np.uint16}[a["componentType"]]; k={"SCALAR":1,"VEC3":3}[a["type"]]
        return np.frombuffer(B,T,a["count"]*k,v.get("byteOffset",0)+a.get("byteOffset",0)).reshape(-1,k)
    def tri(p):
        "the part's triangles in mm, in the machine's own axes, before any axis moves"
        M=np.array(p["m"],float).reshape(4,4).T; return np.concatenate([acc(q["attributes"]["POSITION"]).astype(float)[acc(q["indices"]).ravel()].reshape(-1,3,3) for q in G["meshes"][G["nodes"][p["n"]]["mesh"]]["primitives"]])@M[:3,:3].T+M[:3,3]
    return P,tri
def ends(t):
    "a wire is a tube with two flat round ends: [(middle, direction, rim points)], found as the flat discs as wide as the tube"
    n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); a=np.linalg.norm(n,axis=1); ok=a>1e-9; t,n,a=t[ok],n[ok]/a[ok][:,None],a[ok]/2
    r=2*abs(np.einsum("ij,ij->i",t[:,0],np.cross(t[:,1],t[:,2])).sum()/6)/a.sum(); out=[]; left=np.ones(len(t),bool); d=np.einsum("ij,ij->i",n,t[:,0])
    for i in np.argsort(-a):
        if not left[i]: continue
        left[i]=False; g=np.where((n@n[i]>.9995)&(np.abs(d-d[i])<.2*r))[0]
        if a[g].sum()<.72*np.pi*r*r: continue
        g=g[(np.linalg.norm(t[g]-t[i,0],axis=2).max(1)<2.6*r)&(np.abs(t[g]@n[i]-d[i]).max(1)<.02*r+1e-3)]
        if a[g].sum()<.72*np.pi*r*r: continue
        q=t[g].reshape(-1,3); m=(q.max(0)+q.min(0))/2; rim=np.unique(q.round(4),axis=0); rr=np.linalg.norm(rim-m,axis=1); left[g]=False
        if rr.max()<1.25*r and rr.max()>.8*r: out.append((m,n[i],rim[rr>.7*rr.max()]))
    return r,out
def distance(P,t):
    "from each point to the nearest of the triangles"
    a,b,c=t[:,0],t[:,1],t[:,2]; best=np.full(len(P),np.inf); n=np.cross(b-a,c-a); L=np.linalg.norm(n,axis=1); f=L>1e-12; nn=n[f]/L[f][:,None]
    for k,p in enumerate(P):
        for u,v in ((a,b),(b,c),(c,a)):
            e=v-u; s=np.clip(((p-u)*e).sum(1)/np.maximum((e*e).sum(1),1e-18),0,1); best[k]=min(best[k],np.linalg.norm(p-u-s[:,None]*e,axis=1).min())
        h=((p-a[f])*nn).sum(1); q=p-h[:,None]*nn; ins=np.ones(len(q),bool)
        for u,v in ((a,b),(b,c),(c,a)): ins&=(np.cross(v[f]-u[f],q-u[f])*nn).sum(1)>=0
        if ins.any(): best[k]=min(best[k],np.abs(h[ins]).min())
    return best
def inside(p,t):
    "is the point inside the part (how often its surface goes round the point; bodies of a joined part may overlap)"
    v=t-p; l=np.linalg.norm(v,axis=2); num=np.einsum("ij,ij->i",v[:,0],np.cross(v[:,1],v[:,2])); den=l.prod(1)+(v[:,0]*v[:,1]).sum(1)*l[:,2]+(v[:,1]*v[:,2]).sum(1)*l[:,0]+(v[:,2]*v[:,0]).sum(1)*l[:,1]
    return abs(np.arctan2(num,den).sum()/(2*np.pi))>.5
def mates(path):
    "wire -> the two parts its ends must reach"
    import csv; out={}
    for r in csv.DictReader(open(path,newline="")): out.setdefault(r["wire"].strip(),[]).append(r["mate"].strip())
    return out
def same(name,mate):
    "is this part the mate of the table: its own name, or the terminal's after the /"
    n=re.sub(r"( \(\d+\))+$","",name); return n==mate or "/" in mate and (n==mate.split("/",1)[1] or n==mate.replace("/"," "))
def check(d,machine,listing=False,table=None):
    "the faults, as lines of text"
    P,tri=load(d); W=machine.get("wires") or {}; are=re.compile(W.get("are",WIRE)); gap=W.get("gap",.5); rules=[[re.compile(x) for x in r] for r in W.get("ends",[])]
    ax={a:v for a,v in P["machine"]["axes"].items() if "dir" in v and "limits" in v}; places=[{a:v["limits"][0]*(1-f)+v["limits"][1]*f for a,v in ax.items()} for f in (0,.5,1)]
    shift=lambda p,at: sum((np.array(ax[a]["dir"],float)*at[a] for a in p["slide"] if a in ax),np.zeros(3))
    wires=[p for p in P["parts"] if are.search(p["name"])]; rest=[p for p in P["parts"] if not are.search(p["name"])]; bad=[]; T={}; used=set(); worst=0; cables=0
    box={}; seen={}; want=mates(table) if table else {}
    def landed(name,E,far):
        "far(end number, test on a part's name) -> distance; both mates of the table, in either order"
        if not table or listing: return
        m=want.get(re.sub(r"( \(\d+\))+$","",name),[])
        if len(m)!=2: bad.append(f"{name}: {len(m)} ends in the table instead of 2"); return
        D=[[far(e,lambda n,k=k: same(n,k)) for k in m] for e in E]; a,b=(D[0][0],D[1][1]),(D[0][1],D[1][0]); pick,to=(a,m) if max(a)<=max(b) else (b,m[::-1])
        bad.extend(f"{name}: "+(f"{g:.1f} mm from {k}" if g<1e9 else f"no part or lead called {k} (keep it out of \"join\")")+", which the table says it ends on" for g,k in zip(pick,to) if g>gap)
    def tris(p):
        if p["n"] not in T: T[p["n"]]=tri(p); q=T[p["n"]].reshape(-1,3); box[p["n"]]=(q.min(0),q.max(0))
        return T[p["n"]]
    def reach(w,e,p,at):
        "from this end of the wire to the part, in this place of the machine"
        t=tris(p); s=(shift(w,at)-shift(p,at)).round(6); m,_,rim=e; key=(w["n"],*m,p["n"],*s)
        if key not in seen: seen[key]=gauge(t,box[p["n"]],s,m,rim)
        return seen[key]
    def gauge(t,b,s,m,rim):
        lo,hi=b; far=np.linalg.norm(np.maximum(0,np.maximum(lo-m-s,m+s-hi)))
        if far>30: return far
        if inside(m+s,t): return 0.
        k=np.linalg.norm(np.maximum(0,np.maximum(t.min(1)-m-s,m+s-t.max(1))),axis=1); return float(distance(rim+s,t[k<=k.min()+8]).min())
    def cable(c,at):
        "the two ends of a bending cable in this place of the machine"
        f=lambda L: np.array([np.interp(at[c["by"]],c["at"],L[:,j,x]) for j in (0,-1) for x in range(3)]).reshape(2,3)
        if "by2" not in c: return f(np.array(c["lines"],float))
        Q=np.array([f(np.array(l,float)) for l in c["lines2"]]); return np.array([np.interp(at[c["by2"]],c["at2"],Q[:,j,x]) for j in (0,1) for x in range(3)]).reshape(2,3)
    def into(w,e,x,at):
        "from this end of a wire to the mouth of a bending cable (a loom) whose name fits"
        m=e[0]+shift(w,at); return [(max(0.,min(np.linalg.norm(q+shift(c,at)-m) for q in cable(c,at))-c["radius"]),c["name"]) for c in P.get("cables",[]) if x.search(c["name"])]
    for c in P.get("cables",[]):                         # a cable the viewer bends: its two ends at the same three places
        k=next((i for i,x in enumerate(rules) if x[0].search(c["name"])),None)
        if listing: continue
        if k is None: bad.append(f"{c['name']}: machine.json has no rule for what it ends in (wires.ends)"); continue
        used.add(k); L=np.array(c["lines"],float); cables+=1
        landed(c["name"],(0,1),lambda e,f: max(min([0. if inside(m,t) else float(distance([m],t)[0]) for p in rest if f(p["name"]) for m,t in [(cable(c,at)[e]+shift(c,at)-shift(p,at),tris(p))]]
            +[max(0.,np.linalg.norm(q[0]+shift(w,at)-cable(c,at)[e]-shift(c,at))-c["radius"]) for w in wires if f(w["name"]) for q in ends(tris(w))[1]],default=np.inf) for at in places))
        for i,at in enumerate(places):
            now=cable(c,at); G=[]
            for m in now: G.append([min(((0. if inside(m+s,t) else float(distance([m+s],t)[0]),p["name"]) for p in rest if x.search(p["name"]) for t,s in [(tris(p),shift(c,at)-shift(p,at))]),default=(np.inf,"no such part")) for x in rules[k][1:]])
            for m,g in zip(now,G):                       # a loom's mouth: the wires that come out of it, measured to the middle of their ends, less the loom's radius
                for j,x in enumerate(rules[k][1:]): g[j]=min([g[j]]+[(max(0.,np.linalg.norm(e[0]+shift(w,at)-m-shift(c,at))-c["radius"]),w["name"]) for w in wires if x.search(w["name"]) for e in ends(tris(w))[1]])
            pick=min(([G[0][0],G[1][1]],[G[0][1],G[1][0]]),key=lambda q:max(q[0][0],q[1][0])); worst=max(worst,*(g for g,_ in pick if g<=gap),0)
            for m,(g,n) in zip(now,pick):
                if g>gap: bad.append(f"{c['name']}: its end at {np.round(m,1).tolist()} is {g:.1f} mm from {n} (place {i+1} of 3)")
    for w in wires:
        r,E=ends(tris(w))
        if len(E)!=2: bad.append(f"{w['name']}: {len(E)} flat ends found instead of 2"); continue
        if listing:
            for e in E:
                q=sorted((reach(w,e,p,places[0]),p["name"]) for p in rest if (tris(p) is not None) and (box[p["n"]][0]-3<e[0]+shift(w,places[0])-shift(p,places[0])).all() and (box[p["n"]][1]+3>e[0]+shift(w,places[0])-shift(p,places[0])).all())
                print(f"{w['name']:46} {np.round(e[0],1).tolist()} "+"; ".join(f"{n} {g:.2f}" for g,n in q[:5]))
            continue
        k=next((i for i,x in enumerate(rules) if x[0].search(w["name"])),None)
        if k is None: bad.append(f"{w['name']}: machine.json has no rule for what it ends in (wires.ends)"); continue
        used.add(k); G=[[max(((min([(reach(w,e,p,at),p["name"]) for p in rest if x.search(p["name"])]+into(w,e,x,at),default=(np.inf,"no such part")),i) for i,at in enumerate(places)),key=lambda q:q[0][0]) for x in rules[k][1:]] for e in E]
        pick=min(([G[0][0],G[1][1]],[G[0][1],G[1][0]]),key=lambda q:max(q[0][0][0],q[1][0][0])); worst=max(worst,*(q[0][0] for q in pick if q[0][0]<=gap),0)
        class On:                                            # a test on names in the shape of a compiled expression
            def __init__(self,f): self.search=f
        landed(w["name"],E,lambda e,f: max(min([reach(w,e,p,at) for p in rest if f(p["name"])]+[g for g,_ in into(w,e,On(f),at)],default=np.inf) for at in places))
        for e,((g,n),i) in zip(E,pick):
            if g>gap: bad.append(f"{w['name']}: its end at {np.round(e[0],1).tolist()} is {g:.1f} mm from {n}"+(f" (place {i+1} of 3)" if i else ""))
    bad+=[f"wires.ends: no wire is called {r[0].pattern}" for i,r in enumerate(rules) if i not in used and not listing]
    if not listing: print("wire ends: this model has no wires" if not wires and not cables else f"wire ends: {len(wires)} wires and {cables} bending cables, both ends, 3 places: "+(f"{len(bad)} faults" if bad else f"all reach their part, largest gap {worst:.2f} mm")+f" (allowed {gap})")
    return bad
if __name__=="__main__":
    import argparse
    ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("model",type=Path); ap.add_argument("machine",nargs="?",type=Path); ap.add_argument("--list",action="store_true"); ap.add_argument("--table",type=Path); o=ap.parse_args()
    bad=check(o.model,json.loads((o.machine or o.model/"machine.json").read_text()),o.list,o.table); print("\n".join(bad)); sys.exit(1 if bad else 0)
