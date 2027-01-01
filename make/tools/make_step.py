"""make_step.py plan.json OUT.step: one flat STEP with every part under its place name. Shapes are copied entity by entity from the maker's STEP
and from the board's models; nothing in a shape is changed but its number and its name. `sub` in a part puts it into a sub-assembly."""
import re,sys,json,collections,numpy as np
from pathlib import Path
ENT=re.compile(r"#(\d+)\s*=\s*((?:'[^']*'|[^';])*);",re.S); REF=re.compile(r"'[^']*'|#(\d+)"); TYP=re.compile(r"\s*([A-Z_0-9]+)\s*\(")
def refs(s): return [int(m[1]) for m in REF.finditer(s) if m[1]]
def typ(s): m=TYP.match(s); return m[1] if m else ""
class File:
    def __init__(f,path):
        t=re.sub(r"/\*.*?\*/","",Path(path).read_text(errors="replace"),flags=re.S); f.E={int(a):b.strip() for a,b in ENT.findall(t[t.index("DATA;"):])}; by=f.by=collections.defaultdict(list)
        for k,v in f.E.items(): by[typ(v)].append(k)
        f.prod={k:re.findall(r"'([^']*)'",f.E[refs(f.E[refs(f.E[k])[0]])[0]])[0] for k in by["PRODUCT_DEFINITION"]+by["PRODUCT_DEFINITION_WITH_ASSOCIATED_DOCUMENTS"]}
        pds={k:refs(f.E[k])[0] for k in by["PRODUCT_DEFINITION_SHAPE"]}; f.rep={}
        for k in by["SHAPE_DEFINITION_REPRESENTATION"]:
            a,b=refs(f.E[k]); d=pds.get(a)
            if d in f.prod: f.rep.setdefault(d,b)
        f.srr=collections.defaultdict(list)
        for k in by["SHAPE_REPRESENTATION_RELATIONSHIP"]:
            r=refs(f.E[k]); f.srr[r[0]].append(r[1]); f.srr[r[1]].append(r[0])
        f.style=[(k,refs(f.E[k])[-1]) for k in by["STYLED_ITEM"]+by["OVER_RIDING_STYLED_ITEM"]]
    def shape(f,name):
        "ids of the solids (or shells) of a product and the context they are measured in"
        ds=[d for d,n in f.prod.items() if name is None or n==name]; out=[]
        for d in ds:
            for r in {f.rep[d],*f.srr.get(f.rep[d],[])} if d in f.rep else ():
                q=refs(f.E[r]); items=[i for i in q[:-1] if typ(f.E[i]) in("MANIFOLD_SOLID_BREP","BREP_WITH_VOIDS","SHELL_BASED_SURFACE_MODEL")]; out+=[(i,q[-1]) for i in items]
        return list(dict.fromkeys(out))
    def closure(f,roots):
        seen=set(); st=list(roots)
        while st:
            i=st.pop()
            if i in seen: continue
            seen.add(i); st+=refs(f.E[i])
        return seen
class Out:
    def __init__(o): o.n=0; o.L=[]; o.styles=[]
    def __call__(o,s): o.n+=1; o.L.append(f"#{o.n}={s};"); return o.n
    def copy(o,f,ids,skip=()):
        m={i:o.n+1+j for j,i in enumerate(sorted(ids))}; o.n+=len(m)
        for i in sorted(ids): o.L.append(f"#{m[i]}="+REF.sub(lambda q:f"#{m[int(q[1])]}" if q[1] else q[0],f.E[i])+";")
        return m
def main():
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan"); parser.add_argument("out"); parser.add_argument("name",nargs="?",default="Assembly")
    args=parser.parse_args()
    sys.argv=[sys.argv[0],args.plan,args.out,args.name]
    P=json.load(open(sys.argv[1]))["parts"]; o=Out(); q=lambda s:"'"+s.replace("'","''")+"'"; FILES={}
    ctx=o("(GEOMETRIC_REPRESENTATION_CONTEXT(3)GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT((#5))GLOBAL_UNIT_ASSIGNED_CONTEXT((#2,#3,#4))REPRESENTATION_CONTEXT('',''))")
    o("(LENGTH_UNIT()NAMED_UNIT(*)SI_UNIT(.MILLI.,.METRE.))"); o("(NAMED_UNIT(*)PLANE_ANGLE_UNIT()SI_UNIT($,.RADIAN.))"); o("(NAMED_UNIT(*)SI_UNIT($,.STERADIAN.)SOLID_ANGLE_UNIT())"); o("UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-05),#2,'distance_accuracy_value','')")
    ac=o("APPLICATION_CONTEXT('automotive design')"); o(f"APPLICATION_PROTOCOL_DEFINITION('international standard','automotive_design',2000,#{ac})"); pc=o(f"PRODUCT_CONTEXT('',#{ac},'mechanical')"); dc=o(f"PRODUCT_DEFINITION_CONTEXT('part definition',#{ac},'design')")
    def product(name):
        p=o(f"PRODUCT({q(name)},{q(name)},'',(#{pc}))"); f=o(f"PRODUCT_DEFINITION_FORMATION('','',#{p})"); d=o(f"PRODUCT_DEFINITION('design','',#{f},#{dc})"); s=o(f"PRODUCT_DEFINITION_SHAPE('','',#{d})"); return d,s
    fl=lambda v:"("+",".join(f"{x+0.0:.10f}" for x in v)+")"
    def axis(M):
        a=o(f"CARTESIAN_POINT('',{fl(M[:3,3])})"); z=o(f"DIRECTION('',{fl(M[:3,2])})"); x=o(f"DIRECTION('',{fl(M[:3,0])})"); return o(f"AXIS2_PLACEMENT_3D('',#{a},#{z},#{x})")
    def colour(h): r=[int(h[i:i+2],16)/255 for i in(1,3,5)]; c=o(f"COLOUR_RGB('',{r[0]:.4f},{r[1]:.4f},{r[2]:.4f})"); f=o(f"FILL_AREA_STYLE_COLOUR('',#{c})"); f=o(f"FILL_AREA_STYLE('',(#{f}))"); f=o(f"SURFACE_STYLE_FILL_AREA(#{f})"); f=o(f"SURFACE_SIDE_STYLE('',(#{f}))"); f=o(f"SURFACE_STYLE_USAGE(.BOTH.,#{f})"); return o(f"PRESENTATION_STYLE_ASSIGNMENT((#{f}))")
    made={}; ST={}; count=collections.Counter()
    def part(p):
        k=(p["name"],p.get("sub"))
        if k in made: return made[k]
        src=p["file"]; f=FILES.setdefault(src,None) or FILES.__setitem__(src,File(src)) or FILES[src]; sh=f.shape(p.get("shape"))
        if not sh: sys.exit(f"{p['name']}: no solid in {src} {p['shape']}")
        ids=f.closure([i for i,_ in sh]+[c for _,c in sh]); m=o.copy(f,ids); items=[m[i] for i,_ in sh]
        for j,i in enumerate(items):      # the body bears the part's name
            l=o.L[i-1]; o.L[i-1]=re.sub(r"\(\s*'[^']*'",lambda g:g[0] if g[0].find("'"+p["name"]+", ")>=0 else "("+q(p["name"]),l,count=1) if re.search(r"(BREP|VOIDS|MODEL)\s*\(\s*'",l) else l
        if p.get("color"):
            h=p["color"]; ST.setdefault(h,None) or ST.__setitem__(h,colour(h)); o.styles+=[o(f"STYLED_ITEM('',(#{ST[h]}),#{i})") for i in items]
            for h2,test in p.get("faces",[]):      # single faces in another colour, chosen by the box of their corners in the part's own axes
                ST.setdefault(h2,None) or ST.__setitem__(h2,colour(h2)); q0,q1=np.array(test[0],float),np.array(test[1],float)
                for k_ in f.closure([i for i,_ in sh]):
                    if typ(f.E[k_])!="ADVANCED_FACE": continue
                    v=np.array([[float(x) for x in re.search(r"\(([^()]*)\)\s*\)?$",f.E[refs(f.E[w])[0]])[1].split(",")] for w in f.closure([k_]) if typ(f.E[w])=="VERTEX_POINT"])
                    if len(v) and (v.min(0)>=q0).all() and (v.max(0)<=q1).all(): o.styles.append(o(f"STYLED_ITEM('',(#{ST[h2]}),#{m[k_]})"))
        else:
            for k_,t in f.style:
                if t in ids:
                    extra=f.closure([k_])-ids; mm={i:o.n+1+j for j,i in enumerate(sorted(extra))}; o.n+=len(mm); mm.update(m)
                    for i in sorted(extra): o.L.append(f"#{mm[i]}="+REF.sub(lambda g:f"#{mm[int(g[1])]}" if g[1] else g[0],f.E[i])+";")
                    o.styles.append(mm[k_])
        solid=all("BREP" in o.L[i-1] for i in items); d,s=product(p["name"]); a0=axis(np.eye(4)); r=o(f"{'ADVANCED_BREP_SHAPE_REPRESENTATION' if solid else 'MANIFOLD_SURFACE_SHAPE_REPRESENTATION'}({q(p['name'])},({','.join(f'#{i}' for i in [a0,*items])}),#{m[sh[0][1]]})")
        o(f"SHAPE_DEFINITION_REPRESENTATION(#{s},#{r})"); made[k]=(d,r,a0); return made[k]
    def assembly(name,kids):
        "kids: (product definition, representation, its axis, matrix, name)"
        ax=[axis(np.eye(4))]+[axis(np.array(k[3])) for k in kids]; d,s=product(name); r=o(f"SHAPE_REPRESENTATION({q(name)},({','.join(f'#{a}' for a in ax)}),#{ctx})"); o(f"SHAPE_DEFINITION_REPRESENTATION(#{s},#{r})")
        for (cd,cr,ca,_,nm),a in zip(kids,ax[1:]):
            count[nm]+=1; u=o(f"NEXT_ASSEMBLY_USAGE_OCCURRENCE({q(f'{nm}:{count[nm]}')},{q(f'{nm}:{count[nm]}')},'',#{d},#{cd},$)"); s2=o(f"PRODUCT_DEFINITION_SHAPE('','',#{u})"); t=o(f"ITEM_DEFINED_TRANSFORMATION('','',#{ca},#{a})")
            rr=o(f"(REPRESENTATION_RELATIONSHIP('','',#{cr},#{r})REPRESENTATION_RELATIONSHIP_WITH_TRANSFORMATION(#{t})SHAPE_REPRESENTATION_RELATIONSHIP())"); o(f"CONTEXT_DEPENDENT_SHAPE_REPRESENTATION(#{rr},#{s2})")
        return d,r,ax[0]
    subs=collections.defaultdict(list); top=[]
    for p in P: d,r,a=part(p); (subs[p["sub"]] if p.get("sub") else top).append((d,r,a,p["m"],p["name"]))
    for n,k in subs.items(): d,r,a=assembly(n,k); top.append((d,r,a,np.eye(4),n))
    assembly(sys.argv[3] if len(sys.argv)>3 else "Assembly",top); o(f"MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION('',({','.join(f'#{i}' for i in o.styles)}),#{ctx})")
    Path(sys.argv[2]).write_text("ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION((''),'2;1');\nFILE_NAME('assembly','',(''),(''),'make_step.py','','');\nFILE_SCHEMA(('AUTOMOTIVE_DESIGN { 1 0 10303 214 1 1 1 1 }'));\nENDSEC;\nDATA;\n"+"\n".join(o.L)+"\nENDSEC;\nEND-ISO-10303-21;\n")
    print(len(P),"parts,",len(made),"products,",o.n,"entities,",Path(sys.argv[2]).stat().st_size>>20,"MB")

if __name__=="__main__": main()
