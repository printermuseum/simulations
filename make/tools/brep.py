"""brep.py: closed solids of flat, round, conical and torus faces, written as STEP text: turned parts, prisms, tubes along a way. Each solid also gives its triangles,
so that places can be checked in seconds before SolidCraft reads the file. Every edge must be used twice, once each way: checked when a file is written."""
import numpy as np, collections
from pathlib import Path
F=lambda v:"("+",".join(f"{float(x)+0.0:.9f}" for x in v)+")"
unit=lambda v:np.asarray(v,float)/np.linalg.norm(v)
def perp(t): a=np.eye(3)[np.abs(t).argmin()]; return unit(np.cross(t,a))
class Solid:
    def __init__(s): s.n=0; s.L=[]; s.V={}; s.E={}; s.faces=[]; s.use=collections.defaultdict(list); s.tris=[]
    def o(s,t): s.n+=1; s.L.append((s.n,t)); return s.n
    def P(s,p): return s.o(f"CARTESIAN_POINT('',{F(p)})")
    def D(s,d): return s.o(f"DIRECTION('',{F(unit(d))})")
    def ax(s,p,z,x): return s.o(f"AXIS2_PLACEMENT_3D('',#{s.P(p)},#{s.D(z)},#{s.D(x)})")
    def v(s,p):
        k=tuple(np.round(p,6)+0.0)
        if k not in s.V: s.V[k]=s.o(f"VERTEX_POINT('',#{s.P(p)})")
        return s.V[k]
    def line(s,a,b):
        a,b=np.asarray(a,float),np.asarray(b,float); va,vb=s.v(a),s.v(b); k=("L",min(va,vb),max(va,vb))
        if k not in s.E: s.E[k]=(s.o(f"EDGE_CURVE('',#{va},#{vb},#{s.o(f'LINE({chr(39)*2},#{s.P(a)},#{s.vec(b-a)})')},.T.)"),va)
        e,v0=s.E[k]; return e,v0==va
    def vec(s,d): return s.o(f"VECTOR('',#{s.D(d)},1.)")
    def circ(s,c,z,a,b=None):
        "arc from a to b, anticlockwise about z; the whole circle when b is missing"
        a=np.asarray(a,float); full=b is None; b=a if full else np.asarray(b,float); va,vb=s.v(a),s.v(b); m=tuple(np.round(c,5)+0.0); z=unit(z); k=("C",m,min(va,vb),max(va,vb),*(np.round(z,5)+0.0)); k2=("C",m,min(va,vb),max(va,vb),*(np.round(-z,5)+0.0))
        if k in s.E and (full or s.E[k][1]==va): return s.E[k][0],True
        if k2 in s.E and (full or s.E[k2][1]==vb): return s.E[k2][0],False
        r=np.linalg.norm(a-c); g=s.o(f"CIRCLE('',#{s.ax(c,z,a-c)},{r:.9f})"); s.E[k]=(s.o(f"EDGE_CURVE('',#{va},#{vb},#{g},.T.)"),va); return s.E[k][0],True
    def face(s,surf,loops,same=True):
        B=[]
        for i,l in enumerate(loops):
            for e,d in l: s.use[e].append(d)
            q=[s.o(f"ORIENTED_EDGE('',*,*,#{e},.{'T' if d else 'F'}.)") for e,d in l]; q=s.o(f"EDGE_LOOP('',({','.join(f'#{j}' for j in q)}))"); B.append(s.o(f"{'FACE_OUTER_BOUND' if i==0 else 'FACE_BOUND'}('',#{q},.T.)"))
        s.faces.append(s.o(f"ADVANCED_FACE('',({','.join(f'#{b}' for b in B)}),#{surf},.{'T' if same else 'F'}.)"))
    def plane(s,p,n,loops): s.face(s.o(f"PLANE('',#{s.ax(p,n,perp(unit(n)))})"),loops)
    def flip(s,l): return [(e,not d) for e,d in reversed(l)]
    def check(s):
        bad=[e for e,u in s.use.items() if sorted(u)!=[False,True]]
        if bad: raise SystemExit(f"open solid: {len(bad)} of {len(s.use)} edges")
def revolve(prof,M=np.eye(4),hexa=None,seg=32):
    "prof: (r,z) anticlockwise in the r-z plane, material inside; hexa=(across flats, depth): a socket in the flat top that touches the axis"
    M=np.asarray(M,float); s=Solid(); R,t=M[:3,:3],M[:3,3]; X,Z=R[:,0],R[:,2]; c=lambda z:t+Z*z; p=lambda r,z:t+Z*z+X*r; C=lambda i:s.circ(c(prof[i][1]),Z,p(*prof[i])); n=len(prof)
    for i in range(n):
        j=(i+1)%n; (r0,z0),(r1,z1)=prof[i],prof[j]
        if r0<1e-9 and r1<1e-9: continue
        if abs(z1-z0)<1e-9:
            up=r1<r0; big,small=(i,j) if r0>r1 else (j,i); loops=[[C(big)]]; loops+=[[C(small)]] if prof[small][0]>1e-9 else []
            if up:
                loops=[loops[0]]+[s.flip(l) for l in loops[1:]]
                if hexa and prof[small][0]<1e-9:
                    af,dp=hexa; h=[t+Z*z0+R@[af/3**.5*np.cos(a),af/3**.5*np.sin(a),0] for a in np.arange(6)*np.pi/3]; lo=[q-Z*dp for q in h]; top=[s.line(h[k],h[(k+1)%6]) for k in range(6)]; bot=[s.line(lo[k],lo[(k+1)%6]) for k in range(6)]; loops.append(s.flip(top)); s.plane(lo[0],Z,[bot])
                    for k in range(6): m=(k+1)%6; s.plane(h[k],-(h[k]+h[m])/2+c(z0),[[top[k],s.line(h[m],lo[m]),(bot[k][0],not bot[k][1]),s.line(lo[k],h[k])]])
            else: loops=[s.flip(loops[0])]+loops[1:]
            s.plane(c(z0),Z if up else -Z,loops)
        else:
            out=z1>z0; lo,hi=(i,j) if out else (j,i); (ra,za),(rb,zb)=prof[lo],prof[hi]; sm=s.line(p(ra,za),p(rb,zb)); l=[C(lo),sm,(C(hi)[0],not C(hi)[1]),(sm[0],not sm[1])]
            if abs(ra-rb)<1e-9: sf=s.o(f"CYLINDRICAL_SURFACE('',#{s.ax(c(za),Z,X)},{ra:.9f})")
            else:
                g=np.arctan(abs(rb-ra)/(zb-za)); sf=s.o(f"CONICAL_SURFACE('',#{s.ax(c(za),Z,X)},{ra:.9f},{g:.12f})") if rb>ra else s.o(f"CONICAL_SURFACE('',#{s.ax(c(zb),-Z,X)},{rb:.9f},{g:.12f})")
            s.face(sf,[l] if out else [s.flip(l)],out)
    a=np.arange(seg)*2*np.pi/seg
    for i in range(n):
        q=[np.array([t+R@[r*np.cos(b),r*np.sin(b),z] for b in a]) for r,z in (prof[i],prof[(i+1)%n])]
        if max(prof[i][0],prof[(i+1)%n][0])<1e-9: continue
        for k in range(seg): m=(k+1)%seg; s.tris+=[[q[0][k],q[0][m],q[1][m]],[q[0][k],q[1][m],q[1][k]]]
    s.check(); return s
def pocketbox(a,b,holes,half,deep,M=np.eye(4)):
    "a box with square blind holes in its top face (z=b[2]): the wire ways of a plug; holes: (x,y) of each"
    M=np.asarray(M,float); s=Solid(); R,t=M[:3,:3],M[:3,3]; w=lambda x,y,z:t+R@[x,y,z]; Z=R[:,2]; z0,z1=a[2],b[2]; O=[(a[0],a[1]),(b[0],a[1]),(b[0],b[1]),(a[0],b[1])]
    ring=lambda Q,z:[s.line(w(*Q[k],z),w(*Q[(k+1)%4],z)) for k in range(4)]
    B,T=ring(O,z0),ring(O,z1); s.plane(w(*O[0],z0),-Z,[s.flip(B)]); tops=[T]
    def walls(Q,lo,hi,za,zb,out):
        for k in range(4):
            m=(k+1)%4; d=np.array([Q[m][1]-Q[k][1],Q[k][0]-Q[m][0],0.])*(1 if out else -1); l=[lo[k],s.line(w(*Q[m],za),w(*Q[m],zb)),(hi[k][0],not hi[k][1]),s.line(w(*Q[k],zb),w(*Q[k],za))]; s.plane(w(*Q[k],za),R@d,[l if out else s.flip(l)])
    walls(O,B,T,z0,z1,True); import shapely.geometry as G, trimesh; Hs=[]
    for x,y in holes:
        Q=[(x-half,y-half),(x+half,y-half),(x+half,y+half),(x-half,y+half)]; lo,hi=ring(Q,z1-deep),ring(Q,z1); s.plane(w(*Q[0],z1-deep),Z,[lo]); walls(Q,lo,hi,z1-deep,z1,False); tops.append(s.flip(hi)); Hs.append(Q[::-1])
    s.plane(w(*O[0],z1),Z,tops); g=trimesh.creation.extrude_polygon(G.Polygon(O),z1-deep-z0); g.apply_translation([0,0,z0]); h=trimesh.creation.extrude_polygon(G.Polygon(O,Hs),deep); h.apply_translation([0,0,z1-deep])
    # one closed skin: the two inner sheets at the floor's height are replaced by the floors
    def keep(m,z,): c=m.triangles; return c[~(np.abs(c[:,:,2]-z)<1e-9).all(1)]
    tri=[*keep(g,z1-deep),*keep(h,z1-deep)]
    for Q in Hs: q=[np.array([*p,z1-deep]) for p in Q[::-1]]; tri+=[np.array([q[0],q[1],q[2]]),np.array([q[0],q[2],q[3]])]
    s.tris=[[(t+R@p) for p in f] for f in tri]; s.check(); return s
def circle_loop(x,y,r,hole=False): d=-1 if hole else 1; a,b=(x+r,y),(x-r,y); return [(a,b,(x,y),d),(b,a,(x,y),d)]
def poly(pts): return [(tuple(a),tuple(b),None,0) for a,b in zip(pts,pts[1:]+pts[:1])]
def prism(loops,z0,z1,M=np.eye(4)):
    "loops: lists of (from, to, centre or None, +1 anticlockwise / -1 clockwise); the first is the outline, anticlockwise; holes go clockwise"
    import shapely.geometry as G, trimesh
    M=np.asarray(M,float); s=Solid(); R,t=M[:3,:3],M[:3,3]; Z=R[:,2]; w=lambda q,z:t+R@[q[0],q[1],z]; B,T=[],[]; rings=[]
    for l in loops:
        b,u,ring=[],[],[]
        for a,e,c,d in l:
            if c is None:
                eb,et=s.line(w(a,z0),w(e,z0)),s.line(w(a,z1),w(e,z1)); sf=s.o(f"PLANE('',#{s.ax(w(a,z0),R@[e[1]-a[1],a[0]-e[0],0],Z)})"); ok=True; ring.append(a)
            else:
                eb,et=(s.circ(w(c,z),Z*d,w(a,z),w(e,z)) for z in(z0,z1)); r=np.hypot(a[0]-c[0],a[1]-c[1]); sf=s.o(f"CYLINDRICAL_SURFACE('',#{s.ax(w(c,z0),Z,R@[a[0]-c[0],a[1]-c[1],0])},{r:.9f})"); ok=d>0
                h0=np.arctan2(a[1]-c[1],a[0]-c[0]); h1=np.arctan2(e[1]-c[1],e[0]-c[0]); sw=((h1-h0)*d)%(2*np.pi); sw=sw or 2*np.pi; k=max(2,int(sw/.2)); ring+=[(c[0]+r*np.cos(h0+d*sw*i/k),c[1]+r*np.sin(h0+d*sw*i/k)) for i in range(k)]
            up=s.line(w(e,z0),w(e,z1)); dn=s.line(w(a,z1),w(a,z0)); s.face(sf,[[eb,up,(et[0],not et[1]),dn]],ok); b.append(eb); u.append(et)
        B.append(s.flip(b)); T.append(u); rings.append(ring)
    s.plane(w(loops[0][0][0],z0),-Z,B); s.plane(w(loops[0][0][0],z1),Z,T); g=trimesh.creation.extrude_polygon(G.Polygon(rings[0],rings[1:]).buffer(0),z1-z0); g.apply_translation([0,0,z0]); g.apply_transform(M); s.tris=g.triangles.tolist(); s.check(); return s
def way(pts,rmin=.0,r=None):
    "corners of a way -> straight and round pieces; each corner gets the largest round that fits (or r)"
    P=[np.asarray(p,float) for p in pts]; P=[P[0]]+[q for p,q in zip(P,P[1:]) if np.linalg.norm(q-p)>1e-6]; i=1
    while i<len(P)-1:
        if np.dot(unit(P[i]-P[i-1]),unit(P[i+1]-P[i]))>1-1e-7: P.pop(i)
        else: i+=1
    S=[]; at=P[0]
    for i in range(1,len(P)-1):
        a,b=unit(P[i]-P[i-1]),unit(P[i+1]-P[i]); h=np.arccos(np.clip(a@b,-1,1))/2; la=np.linalg.norm(P[i]-P[i-1])*(1 if i==1 else .5)-.02; lb=np.linalg.norm(P[i+1]-P[i])*(1 if i==len(P)-2 else .5)-.02; R=min(la,lb)/np.tan(h); R=min(R,r) if r else R; k=R*np.tan(h)
        if R<rmin: raise SystemExit(f"bend {R:.2f} < {rmin} at {P[i].round(1)}")
        q=P[i]-a*k; z=unit(np.cross(a,b)); S.append(("L",at,q)); S.append(("A",q,P[i]+b*k,q+np.cross(z,a)*R,z,R)); at=P[i]+b*k
    return S+[("L",at,P[-1])]
def smooth(pts,step=8.,d0=None,d1=None):
    "points of a soft curve through pts (centripetal), leaving along d0, arriving along d1"
    P=[np.asarray(p,float) for p in pts]; P=([P[0]-unit(d0)*np.linalg.norm(P[1]-P[0])] if d0 is not None else [2*P[0]-P[1]])+P+([P[-1]+unit(d1)*np.linalg.norm(P[-1]-P[-2])] if d1 is not None else [2*P[-1]-P[-2]]); out=[]
    for a,b,c,d in zip(P,P[1:],P[2:],P[3:]):
        t=np.cumsum([0]+[np.linalg.norm(v-u)**.5 for u,v in((a,b),(b,c),(c,d))]); m=[(b-a)/t[1]-(c-a)/t[2]+(c-b)/(t[2]-t[1]),(c-b)/(t[2]-t[1])-(d-b)/(t[3]-t[1])+(d-c)/(t[3]-t[2])]; h=t[2]-t[1]; k=max(2,int(np.linalg.norm(c-b)/step))
        for i in range(k): u=i/k; out.append((2*u**3-3*u**2+1)*b+(u**3-2*u**2+u)*h*m[0]+(3*u**2-2*u**3)*c+(u**3-u**2)*h*m[1])
    return out+[P[-2]]
def tube(S,r,bore=0,seg=10):
    "S from way(): a wire or a tube along it"
    s=Solid(); t=unit(S[0][2]-S[0][1]); u=perp(t); rings=[(S[0][1],t,u)]
    for q in S:      # the seam runs on without a twist
        if q[0]=="A":
            z,c=q[4],q[3]; h=np.arctan2(np.cross(q[1]-c,q[2]-c)@z,(q[1]-c)@(q[2]-c)); rot=lambda v,h=h,z=z:v*np.cos(h)+np.cross(z,v)*np.sin(h)+z*(z@v)*(1-np.cos(h)); t,u=rot(t),rot(u)
        rings.append((q[2],t,u))
    def wall(rad,out):
        for q,(p0,t0,u0),(p1,t1,u1) in zip(S,rings,rings[1:]):
            c0,c1=s.circ(p0,t0,p0+u0*rad),s.circ(p1,t1,p1+u1*rad)
            if q[0]=="L": sm=s.line(p0+u0*rad,p1+u1*rad); sf=s.o(f"CYLINDRICAL_SURFACE('',#{s.ax(p0,t0,u0)},{rad:.9f})")
            else:
                z,c,R=q[4],q[3],q[5]; a,b=p0+u0*rad,p1+u1*rad; sm=s.circ(c+z*((a-c)@z),z,a,b); sf=s.o(f"TOROIDAL_SURFACE('',#{s.ax(c,z,p0-c)},{R:.9f},{rad:.9f})")
            l=[c0,sm,(c1[0],not c1[1]),(sm[0],not sm[1])]; s.face(sf,[l] if out else [s.flip(l)],out)
    wall(r,True)
    if bore: wall(bore,False)
    for (p,t,u),d in((rings[0],-1),(rings[-1],1)):
        l=[[s.circ(p,t,p+u*r)]]+([s.flip([s.circ(p,t,p+u*bore)])] if bore else []); s.plane(p,t*d,l if d>0 else [s.flip(q) for q in l])
    fine=[]
    for q,(p0,t0,u0) in zip(S,rings):
        if q[0]=="L": fine.append((p0,t0,u0)); continue
        z,c=q[4],q[3]; h=np.arctan2(np.cross(q[1]-c,q[2]-c)@z,(q[1]-c)@(q[2]-c)); k=max(1,int(h/.25))
        for i in range(k): g=h*i/k; rot=lambda v:v*np.cos(g)+np.cross(z,v)*np.sin(g)+z*(z@v)*(1-np.cos(g)); fine.append((c+rot(p0-c),rot(t0),rot(u0)))
    fine.append(rings[-1]); a=np.arange(seg)*2*np.pi/seg
    def ring(p,t,u,rad): w=np.cross(t,u); return [p+rad*(np.cos(b)*u+np.sin(b)*w) for b in a]
    Q=[ring(*f,r) for f in fine]
    for A,B in zip(Q,Q[1:]):
        for k in range(seg): m=(k+1)%seg; s.tris+=[[A[k],A[m],B[m]],[A[k],B[m],B[k]]]
    I=[ring(*f,bore) for f in fine] if bore else None
    for A,B in zip(I or [],(I or [])[1:]):
        for k in range(seg): m=(k+1)%seg; s.tris+=[[A[k],B[m],A[m]],[A[k],B[k],B[m]]]
    for j,g in((0,1),(-1,-1)):
        A=Q[j]; e=fine[j][0]
        for k in range(seg):
            m=(k+1)%seg
            if bore: b=I[j]; f2=[[b[k],A[m],A[k]],[b[k],b[m],A[m]]]; s.tris+=f2 if g>0 else [t[::-1] for t in f2]
            else: s.tris.append([e,A[m],A[k]] if g>0 else [e,A[k],A[m]])
    s.check(); return s
def box(lo,hi,M=np.eye(4)): return prism([poly([(lo[0],lo[1]),(hi[0],lo[1]),(hi[0],hi[1]),(lo[0],hi[1])])],lo[2],hi[2],M)
def write(solids,path,name,colors=None,names=None):
    "one product with its solids; colors: one #rrggbb for each"
    name=name.replace("'","''")
    names=[n.replace("'","''") for n in names] if names else None
    for solid in solids: solid.check()
    L=[]; off=0; B=[]
    import re
    for n_,s in enumerate(solids):
        sh=s.o(f"CLOSED_SHELL('',({','.join(f'#{f}' for f in s.faces)}))"); b=s.o(f"MANIFOLD_SOLID_BREP('{names[n_] if names else name}',#{sh})"); L+=[f"#{i+off}="+re.sub(r"#(\d+)",lambda m:f"#{int(m[1])+off}",t)+";" for i,t in s.L]; B.append(b+off); off+=s.n
    n=off; q=[f"(GEOMETRIC_REPRESENTATION_CONTEXT(3)GLOBAL_UNCERTAINTY_ASSIGNED_CONTEXT((#{n+5}))GLOBAL_UNIT_ASSIGNED_CONTEXT((#{n+2},#{n+3},#{n+4}))REPRESENTATION_CONTEXT('',''))","(LENGTH_UNIT()NAMED_UNIT(*)SI_UNIT(.MILLI.,.METRE.))","(NAMED_UNIT(*)PLANE_ANGLE_UNIT()SI_UNIT($,.RADIAN.))","(NAMED_UNIT(*)SI_UNIT($,.STERADIAN.)SOLID_ANGLE_UNIT())",f"UNCERTAINTY_MEASURE_WITH_UNIT(LENGTH_MEASURE(1.E-05),#{n+2},'distance_accuracy_value','')","APPLICATION_CONTEXT('automotive design')",f"PRODUCT_CONTEXT('',#{n+6},'mechanical')",f"PRODUCT_DEFINITION_CONTEXT('part definition',#{n+6},'design')",f"PRODUCT('{name}','{name}','',(#{n+7}))",f"PRODUCT_DEFINITION_FORMATION('','',#{n+9})",f"PRODUCT_DEFINITION('design','',#{n+10},#{n+8})",f"PRODUCT_DEFINITION_SHAPE('','',#{n+11})","CARTESIAN_POINT('',(0.,0.,0.))","DIRECTION('',(0.,0.,1.))","DIRECTION('',(1.,0.,0.))",f"AXIS2_PLACEMENT_3D('',#{n+13},#{n+14},#{n+15})",f"ADVANCED_BREP_SHAPE_REPRESENTATION('{name}',(#{n+16},{','.join(f'#{b}' for b in B)}),#{n+1})",f"SHAPE_DEFINITION_REPRESENTATION(#{n+12},#{n+17})"]
    for b,c in zip(B,colors or []):
        i=n+len(q); r=[int(c[k:k+2],16)/255 for k in(1,3,5)]; q+=[f"COLOUR_RGB('',{r[0]:.4f},{r[1]:.4f},{r[2]:.4f})",f"FILL_AREA_STYLE_COLOUR('',#{i+1})",f"FILL_AREA_STYLE('',(#{i+2}))",f"SURFACE_STYLE_FILL_AREA(#{i+3})",f"SURFACE_SIDE_STYLE('',(#{i+4}))",f"SURFACE_STYLE_USAGE(.BOTH.,#{i+5})",f"PRESENTATION_STYLE_ASSIGNMENT((#{i+6}))",f"STYLED_ITEM('',(#{i+7}),#{b})"]
    L+=[f"#{n+1+i}={t};" for i,t in enumerate(q)]; Path(path).write_text("ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION((''),'2;1');\nFILE_NAME('x','',(''),(''),'brep.py','','');\nFILE_SCHEMA(('AUTOMOTIVE_DESIGN { 1 0 10303 214 1 1 1 1 }'));\nENDSEC;\nDATA;\n"+"\n".join(L)+"\nENDSEC;\nEND-ISO-10303-21;\n")
if __name__=="__main__":
    import argparse
    argparse.ArgumentParser(description=__doc__+" Import box, prism, revolve, tube and write in a build script.").parse_args()
