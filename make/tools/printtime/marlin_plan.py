"""Print time from Marlin's planner rules (classic jerk or junction deviation) and the machine's own M503."""
import re,math,json,sys,glob,os
def settings(txt):
    P=dict(J=None,P=None,T=None,R=None); 
    for l in txt:
        l=re.sub(r"^echo:\s*","",l.strip()); la=re.match(r"M900\s.*K([\d.]+)",l)
        if la: P["K"]=float(la[1])
        m=re.match(r"M(201|203|204|205)\s",l)
        if not m: continue
        d={k:float(v) for k,v in re.findall(r"([A-Z])\s*(-?[\d.]+)",l[4:])}
        k=m[1]
        if k=="201": P["amax"]=[d[a] for a in"XYZE"]
        if k=="203": P["vmax"]=[d[a] for a in"XYZE"]
        if k=="204": P["P"]=d.get("P",d.get("S")); P["R"]=d.get("R",P["P"]); P["T"]=d.get("T",P["P"])
        if k=="205":
            P["J"]=d.get("J"); 
            if "X" in d: P["jerk"]=[d["X"],d.get("Y",d["X"]),d["Z"],d["E"]]
    return P
def blocks(lines,P):
    pos=[0.]*4; off=0; f=25.; ab=True; abe=True; B=[]
    for i,l in enumerate(lines):
        c=l.split(";")[0].split()
        if not c: continue
        g=c[0]
        if g in("G0","G1"):
            n=list(pos)
            for w in c[1:]:
                k,v=w[0],float(w[1:])
                if k=="F": f=v/60
                elif k in"XYZ": j="XYZ".index(k); n[j]=v if ab else pos[j]+v
                elif k=="E": n[3]=v+off if ab and abe else pos[3]+v
            d=[a-b for a,b in zip(n,pos)]; pos=n; mm=math.sqrt(d[0]**2+d[1]**2+d[2]**2); eo=mm<1e-6
            if eo: mm=abs(d[3])
            if mm<1e-6: continue
            u=[x/mm for x in d]; v=f
            for a in range(4):
                if u[a]: v=min(v,P["vmax"][a]/abs(u[a]))
            acc=P["R"] if eo else (P["P"] if d[3] else P["T"])
            for a in range(4):
                if u[a]: acc=min(acc,P["amax"][a]/abs(u[a]))
            if P.get("K") and not eo and d[3]>0 and (d[0] or d[1]) and u[3]<=3: acc=min(acc,(P["jerk"][3] if P.get("jerk") else 10)/(P["K"]*u[3]))   # Linear Advance: the extra push stays below the E jerk
            B.append([i,mm,u,v,acc,eo])
        elif g=="G92":
            for w in c[1:]:
                if w[0]=="E": off=pos[3]-float(w[1:])
        elif g=="M83": abe=False
        elif g=="M82": abe=True
    return B
def junctions(B,P):
    J=[.05]*len(B); ps=0
    for k,(i,mm,u,v,a,eo) in enumerate(B):
        if P["J"]:
            if k and not(eo and False):
                pu,pv,pa=B[k-1][2],B[k-1][3],B[k-1][4]
                nu=u; q=pu
                c=-sum(x*y for x,y in zip(q,nu))
                nn=math.sqrt(sum(x*x for x in nu))*math.sqrt(sum(x*x for x in q)); c/=nn
                if c>.999999: vj=.05
                else:
                    c=max(c,-.999999); ju=[x-y for x,y in zip(nu,q)]; m=math.sqrt(sum(x*x for x in ju)) or 1; ju=[x/m for x in ju]
                    ja=min([B[k][4]]+[P["amax"][x]/abs(ju[x]) for x in range(4) if ju[x]])
                    s=math.sqrt(.5*(1-c)); v2=ja*P["J"]*s/(1-s)
                    if mm<1 and c<-.7071067812: v2=min(v2,mm/(math.acos(max(-1,min(1,-c))) or 1e-9)*ja)
                    vj=math.sqrt(v2)
                J[k]=min(vj,v,pv)
            continue
        cs=[x*v for x in u]; jm=P["jerk"]; safe=v
        for x in range(4):
            if abs(cs[x])>jm[x]: safe=min(safe,v*jm[x]/abs(cs[x]))
        if k:
            pv=B[k-1][3]; pc=[x*pv for x in B[k-1][2]]; vj=min(v,pv); sf=vj/pv; vf=1.; lim=False
            for x in range(4):
                ve=pc[x]*sf; vn=cs[x]*(vj/v)
                if lim: ve*=vf; vn*=vf
                if ve>vn: j=ve-vn if (vn>0 or ve<0) else max(ve,-vn)
                else: j=vn-ve if (vn<0 or ve>0) else max(-ve,vn)
                if j>jm[x]: vf*=jm[x]/j; lim=True
            if lim: vj*=vf
            if ps>vj*.99 and safe>vj*.99: vj=safe
        else: vj=safe
        J[k]=min(vj,v); ps=safe
    return J
def estimate(lines,P,buf=16):
    B=blocks(lines,P); J=junctions(B,P); n=len(B); T=0; ent=min(J[0],.05) if B else 0; acc=[]
    for k in range(n):
        # exit speed that still allows stopping inside the buffer
        e=.05
        for q in range(min(n-1,k+buf-2),k,-1): e=min(J[q],math.sqrt(e*e+2*B[q][4]*B[q][1]))
        i,mm,u,v,a,eo=B[k]; e=min(e,math.sqrt(ent*ent+2*a*mm)); s=ent
        if s*s>e*e+2*a*mm: s=math.sqrt(e*e+2*a*mm)
        vp=min(v,math.sqrt((2*a*mm+s*s+e*e)/2)); vp=max(vp,s,e)
        d1=(vp*vp-s*s)/2/a; d2=(vp*vp-e*e)/2/a; T+=(vp-s)/a+(vp-e)/a+max(0,mm-d1-d2)/vp; ent=e
    return T
