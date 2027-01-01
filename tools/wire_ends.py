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
from motion_schema import reject_unsupported, cable_line
from contact_checks import lead_inside
if __name__=="__main__" and len(sys.argv)>1 and not sys.argv[1].startswith("-"):
    _manifest=Path(sys.argv[1])/"motion.json"
    if len(sys.argv)>2 and not sys.argv[2].startswith("-") and Path(sys.argv[2]).is_file():
        reject_unsupported(json.loads(Path(sys.argv[2]).read_text()),"wire_ends.py")
    if _manifest.exists():
        _motion=json.loads(_manifest.read_text())
        reject_unsupported(_motion["machine"],"wire_ends.py",_motion)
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
def square_cap(t,face,normal,r):
    """Four equal edges, two equal diagonals and a shaft behind each corner."""
    q=np.unique(face.reshape(-1,3).round(4),axis=0)
    # A triangulation fan can also include the centre of the square.
    if len(q)==5:
        q=q[np.linalg.norm(q-q.mean(0),axis=1)>1e-3]
    if len(q)!=4: return None
    # For a long square prism 2*volume/surface approaches half the side.
    lengths=np.sort(np.linalg.norm(q[:,None]-q,axis=2)[np.triu_indices(4,1)])
    side=lengths[:4].mean()
    if not 1.8*r<side<2.2*r or not np.allclose(lengths,side*np.array([1]*4+[np.sqrt(2)]*2),rtol=.01):
        return None
    # Reject square patches along a bend. All four rim vertices must have
    # incident edges running back along the wire, perpendicular to the cut.
    for corner in q:
        delta=t-corner
        near=np.linalg.norm(delta,axis=2).min(1)<1e-3
        edges=delta[near].reshape(-1,3)
        length=np.linalg.norm(edges,axis=1)
        if not np.any((length>1e-3)&(edges@normal<-.999*length)): return None
    return q.mean(0),normal,q

def ends(t,faces=None):
    """Return radius and (centre, normal, rim) for round or square cuts.
    If requested, also collect the cut triangles for other wires to meet."""
    n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); a=np.linalg.norm(n,axis=1); ok=a>1e-9; t,n,a=t[ok],n[ok]/a[ok][:,None],a[ok]/2
    r=2*abs(np.einsum("ij,ij->i",t[:,0],np.cross(t[:,1],t[:,2])).sum()/6)/a.sum(); out=[]; left=np.ones(len(t),bool); d=np.einsum("ij,ij->i",n,t[:,0])
    for i in np.argsort(-a):
        if not left[i]: continue
        left[i]=False; g=np.where((n@n[i]>.9995)&(np.abs(d-d[i])<.2*r))[0]
        if a[g].sum()<.72*np.pi*r*r: continue
        g=g[np.abs(t[g]@n[i]-d[i]).max(1)<.02*r+1e-3]
        span=np.linalg.norm(t[g]-t[i,0],axis=2).max(1)
        # The opposite corner of a square is about 2*sqrt(2)*r away.
        wide=g[span<3.1*r]
        if len(wide) in (2,4):
            cap=square_cap(t,t[wide],n[i],r)
            if cap is not None:
                if faces is not None: faces.extend(t[wide])
                out.append(cap); left[wide]=False; continue
        g=g[span<2.6*r]
        if a[g].sum()<.72*np.pi*r*r: continue
        q=t[g].reshape(-1,3); m=(q.max(0)+q.min(0))/2; rim=np.unique(q.round(4),axis=0); rr=np.linalg.norm(rim-m,axis=1); left[g]=False
        if len(rim[rr>.7*rr.max()]) >= 6 and rr.max()<1.25*r and rr.max()>.8*r:
            if faces is not None: faces.extend(t[g])
            out.append((m,n[i],rim[rr>.7*rr.max()]))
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
    for r in csv.DictReader(open(path,newline="")): out.setdefault(r["wire"].strip(),[]).append((r.get("part") if r.get("part", "").strip() not in {"", "-", "?"} else r["mate"]).strip())
    return out
def same(name,mate):
    "is this part the mate of the table: its own name, or the terminal's after the /"
    n=re.sub(r"(, \d+| \(\d+\))+$","",name); return n==mate or "/" in mate and (n==mate.split("/",1)[1] or n==mate.replace("/"," "))
def check(d,machine,listing=False,table=None):
    "the faults, as lines of text"
    reject_unsupported(machine,"wire_ends.py")
    P,tri=load(d); reject_unsupported(P["machine"],"wire_ends.py",P); W=machine.get("wires") or {}; are=re.compile(W.get("are",WIRE)); gap=W.get("gap",.5); rules=[[re.compile(x) for x in r] for r in W.get("ends",[])]
    ax={a:v for a,v in P["machine"]["axes"].items() if "dir" in v and "limits" in v and (not machine.get("delta") or a in "xyz")}; places=[{a:v["limits"][0]*(1-f)+v["limits"][1]*f for a,v in ax.items()} for f in (0,.5,1)]
    import itertools
    places += [dict(zip(ax,values)) for values in itertools.product(*(v["limits"] for v in ax.values()))]
    from delta_motion import Delta
    solver=Delta(machine) if machine.get("delta") else None
    shift=lambda p,at: sum((np.array(ax[a]["dir"],float)*at[a] for a in p["slide"] if a in ax),np.zeros(3))
    rigid_shift=shift
    shift=lambda p,at: solver.matrix(p,at)[:3,3] if solver else rigid_shift(p,at)
    if solver and any(p.get("arm") is not None and re.search(W.get("are",WIRE),p["name"]) for p in P["parts"]): raise ValueError("rotating wires need measured cable curves")
    wires=[p for p in P["parts"] if are.search(p["name"])]; rest=[p for p in P["parts"] if not are.search(p["name"])]; bad=[]; T={}; used=set(); worst=0; cables=0
    box={}; seen={}; want=mates(table) if table else {}
    def landed(name,E,far):
        "far(end number, test on a part's name) -> distance; both mates of the table, in either order"
        if not table or listing: return
        m=want.get(re.sub(r"(, \d+| \(\d+\))+$","",name),[])
        if len(m)!=2: bad.append(f"{name}: {len(m)} ends in the table instead of 2"); return
        D=[[far(e,lambda n,k=k: same(n,k)) for k in m] for e in E]; a,b=(D[0][0],D[1][1]),(D[0][1],D[1][0]); pick,to=(a,m) if max(a)<=max(b) else (b,m[::-1])
        bad.extend(f"{name}: "+(f"{g:.1f} mm from {k}" if g<1e9 else f"no part or lead called {k} (keep it out of \"join\")")+", which the table says it ends on" for g,k in zip(pick,to) if g>gap)
    def tris(p):
        if p["n"] not in T: T[p["n"]]=tri(p); q=T[p["n"]].reshape(-1,3); box[p["n"]]=(q.min(0),q.max(0))
        return T[p["n"]]
    def rotated(p,at):
        return tris(p)@solver.matrix(p,at)[:3,:3].T if solver else tris(p)
    caps={}
    for w in wires:
        faces=[]; ends(tris(w),faces); caps[w["n"]]=np.asarray(faces)
    def reach(w,e,p,at):
        "from this end of the wire to the part, in this place of the machine"
        t=rotated(p,at)
        s=(shift(w,at)-shift(p,at)).round(6); m,_,rim=e; key=(w["n"],*m,p["n"],*s,*(at.values() if solver else []))
        if key not in seen: seen[key]=float(distance(rim+s,caps[p["n"]]).min()) if p["n"] in caps and len(caps[p["n"]]) else (np.inf if p["n"] in caps else gauge(t,(t.reshape(-1,3).min(0),t.reshape(-1,3).max(0)),s,m,rim))
        if re.search(r"(?i)\b(loom|sleeve|jacket)\b", p["name"]) and not re.search(r"(?i)\b(loom|sleeve|jacket)\b",w["name"]):
            local=(e[0]+s,e[1],e[2]+s)
            if not lead_inside(local,0,lambda point: inside(point,t)): return float("inf")
        return seen[key]
    def gauge(t,b,s,m,rim):
        lo,hi=b; far=np.linalg.norm(np.maximum(0,np.maximum(lo-m-s,m+s-hi)))
        if far>30: return far
        if inside(m+s,t): return 0.
        k=np.linalg.norm(np.maximum(0,np.maximum(t.min(1)-m-s,m+s-t.max(1))),axis=1); return float(distance(rim+s,t[k<=k.min()+8]).min())
    def cable(c,at):
        "the two ends of a bending cable in this place of the machine"
        return cable_line(c,at)[[0,-1]]
    def into(w,e,x,at):
        "from this end of a wire to the mouth of a bending cable (a loom) whose name fits"
        m=e[0]+shift(w,at); result=[]
        for c in P.get("cables",[]):
            if not x.search(c["name"]): continue
            line=cable_line(c,at)+shift(c,at)
            def contains(point):
                a,b=line[:-1],line[1:]; v=b-a
                u=np.einsum("ij,ij->i",point-a,v)/np.maximum((v*v).sum(1),1e-12)
                valid=(u>=-1e-8)&(u<=1+1e-8)
                return bool(valid.any() and np.linalg.norm(point-a-u[:,None]*v,axis=1)[valid].min() <= c["radius"]+.001)
            local=(m,e[1],e[2]+shift(w,at))
            distance_=max(0.,min(float(distance([point-shift(w,at)],tris(w))[0]) for point in line[[0,-1]])-c["radius"])
            if not lead_inside(local,0,contains): distance_=float("inf")
            result.append((distance_,c["name"]))
        return result
    for c in P.get("cables",[]):                         # a cable the viewer bends: its two ends at the same three places
        k=next((i for i,x in enumerate(rules) if x[0].search(c["name"])),None)
        if listing: continue
        if k is None: bad.append(f"{c['name']}: machine.json has no rule for what it ends in (wires.ends)"); continue
        used.add(k); cables+=1
        landed(c["name"],(0,1),lambda e,f: max(min([0. if inside(m,t) else float(distance([m],t)[0]) for p in rest if f(p["name"]) for m,t in [(cable(c,at)[e]+shift(c,at)-shift(p,at),rotated(p,at))]]
            +[max(0.,float(distance([cable(c,at)[e]+shift(c,at)-shift(w,at)],tris(w))[0])-c["radius"]) for w in wires if f(w["name"]) for q in ends(tris(w))[1]],default=np.inf) for at in places))
        for i,at in enumerate(places):
            now=cable(c,at); G=[]
            for m in now: G.append([min(((0. if inside(m+s,t) else float(distance([m+s],t)[0]),p["name"]) for p in rest if x.search(p["name"]) for t,s in [(rotated(p,at),shift(c,at)-shift(p,at))]),default=(np.inf,"no such part")) for x in rules[k][1:]])
            for m,g in zip(now,G):                       # a loom's mouth: the wires that come out of it, measured to the middle of their ends, less the loom's radius
                for j,x in enumerate(rules[k][1:]): g[j]=min([g[j]]+[(max(0.,float(distance([m+shift(c,at)-shift(w,at)],tris(w))[0])-c["radius"]),w["name"]) for w in wires if x.search(w["name"]) for e in ends(tris(w))[1]])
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
        used.add(k); G=[[max(((min([(reach(w,e,p,at),p["name"]) for p in P["parts"] if p["n"]!=w["n"] and x.search(p["name"])]+into(w,e,x,at),default=(np.inf,"no such part")),i) for i,at in enumerate(places)),key=lambda q:q[0][0]) for x in rules[k][1:]] for e in E]
        pick=min(([G[0][0],G[1][1]],[G[0][1],G[1][0]]),key=lambda q:max(q[0][0][0],q[1][0][0])); worst=max(worst,*(q[0][0] for q in pick if q[0][0]<=gap),0)
        class On:                                            # a test on names in the shape of a compiled expression
            def __init__(self,f): self.search=f
        landed(w["name"],E,lambda e,f: max(min([reach(w,e,p,at) for p in P["parts"] if p["n"]!=w["n"] and f(p["name"])]+[g for g,_ in into(w,e,On(f),at)],default=np.inf) for at in places))
        for e,((g,n),i) in zip(E,pick):
            if g>gap: bad.append(f"{w['name']}: its end at {np.round(e[0],1).tolist()} is {g:.1f} mm from {n}"+(f" (place {i+1} of 3)" if i else ""))
    if table:
        import csv
        for row in csv.DictReader(open(table,newline="")):
            part,mate=(row.get(k,"").strip() for k in ("part","mate"))
            if not part or part in {"-","?"} or part==mate: continue
            source=[p for p in P["parts"] if same(p["name"],part)]
            target=[p for p in P["parts"] if same(p["name"],mate)]
            if not source or not target:
                bad.append(f"{row['wire']}: missing terminal {part} or its mate {mate}");continue
            for at in places:
                closest=float("inf")
                for a in source:
                    for b in target:
                        ta=rotated(a,at)+shift(a,at);tb=rotated(b,at)+shift(b,at)
                        value=min(float(distance(ta.reshape(-1,3),tb).min()),float(distance(tb.reshape(-1,3),ta).min()))
                        if any(inside(q,tb) for q in ta.reshape(-1,3)): value=0
                        closest=min(closest,value)
                if closest>gap: bad.append(f"{part}: {closest:.1f} mm from its mate {mate}")
    bad+=[f"wires.ends: no wire is called {r[0].pattern}" for i,r in enumerate(rules) if i not in used and not listing]
    if not listing: print("wire ends: this model has no wires" if not wires and not cables else f"wire ends: {len(wires)} wires and {cables} bending cables, both ends, 3 places: "+(f"{len(bad)} faults" if bad else f"all reach their part, largest gap {worst:.2f} mm")+f" (allowed {gap})")
    return bad
if __name__=="__main__":
    import argparse
    ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("model",type=Path); ap.add_argument("machine",nargs="?",type=Path); ap.add_argument("--list",action="store_true"); ap.add_argument("--table",type=Path); o=ap.parse_args()
    bad=check(o.model,json.loads((o.machine or o.model/"machine.json").read_text()),o.list,o.table); print("\n".join(bad)); sys.exit(1 if bad else 0)
