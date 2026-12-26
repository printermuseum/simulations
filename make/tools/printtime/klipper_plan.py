"""Print time from Klipper's own planner classes and the machine's own limits."""
import sys,re,math,importlib.util,types,json
# Klipper's klippy folder: the simulators fetch one (klipper/setup.sh); KLIPPER_DIR names another
import os
K=os.environ.get("KLIPPER_DIR") or os.path.join(os.path.dirname(os.path.realpath(__file__)),"../../../../printer-simulators/klipper/runtime/klipper/klippy")
if not os.path.exists(K+"/toolhead.py"): sys.exit("Klipper's klippy folder is needed: run klipper/setup.sh in the simulators, or set KLIPPER_DIR")
src=open(K+"/toolhead.py").read(); ns={"math":math}
a=src.index("class Move:"); b=src.index("BUFFER_TIME_HIGH"); exec(compile(src[a:b],"toolhead","exec"),ns)
Move,LAQ=ns["Move"],ns["LookAheadQueue"]
class Err(Exception): pass
class E_:
    def __init__(s,l): s.l=l
    def check(s,m):
        r=m.axes_r[3]
        if (not m.axes_d[0] and not m.axes_d[1]) or r<0:
            i=1/abs(r); m.limit_speed(s.l["ev"]*i,s.l["ea"]*i)
    def calc_junction(s,p,m,i):
        d=m.axes_r[3]-p.axes_r[3]
        return (s.l["eicv"]/abs(d))**2 if d else m.max_cruise_v2
def estimate(lines,L):
    th=types.SimpleNamespace(max_velocity=L["v"],max_accel=L["a"],junction_deviation=L["scv"]**2*(math.sqrt(2)-1)/L["a"],mcr_pseudo_accel=L["a"]*(1-L.get("mcr",.5)))
    ex=E_(L); th.extra_axes=[ex]; q=LAQ(); T=[0.0]*len(lines); extra=0.
    pos=[0.,0.,0.,0.]; off=0.; f=25.; absx=True; abse=True
    def done(ms):
        for m in ms: T[m.i]+=m.accel_t+m.cruise_t+m.decel_t
    for i,l in enumerate(lines):
        c=l.split(";",1)[0].split()
        if not c: continue
        g=c[0]
        if g in("G0","G1"):
            n=list(pos)
            for w in c[1:]:
                k,v=w[0],float(w[1:])
                if k=="F": f=v/60
                elif k in"XYZ": j="XYZ".index(k); n[j]=v if absx else pos[j]+v
                elif k=="E": n[3]=v+off if abse and absx else pos[3]+v
            if n==pos: continue
            m=Move(th,pos,n,f); m.i=i
            if not m.move_d: pos=n; continue
            if m.axes_d[2]:
                z=m.move_d/abs(m.axes_d[2]); m.limit_speed(L["zv"]*z,L["za"]*z)
            if m.axes_d[3]: ex.check(m)
            pos=n
            if q.add_move(m): done(q.flush(lazy=True))
        elif g=="G92":
            for w in c[1:]:
                if w[0]=="E": off=pos[3]-float(w[1:])
        elif g=="G90": absx=True
        elif g=="G91": absx=False
        elif g=="M82": abse=True
        elif g=="M83": abse=False
        elif g=="G4":
            done(q.flush()); T[i]+=float(c[1][1:])*(1 if c[1][0]=="S" else .001)
        elif g=="M400": done(q.flush())
    done(q.flush()); return T
def limits(cfg):
    """Read the motion limits from a printer.cfg (Klipper's own defaults where a line is missing)."""
    sec=None; d={}
    for l in open(cfg):
        if l.startswith("#*#"): break
        l=l.split("#")[0].split(";")[0].rstrip(); m=re.match(r"\[(.+)\]",l)
        if m: sec=m[1].strip(); continue
        m=re.match(r"(\w+)\s*[:=]\s*(.+)",l)
        if m and sec: d[sec,m[1]]=m[2].strip()
    if ("printer","max_accel") not in d: sys.exit("no [printer] max_accel in "+cfg)
    kin=d["printer","kinematics"]
    if kin not in("cartesian","corexy"): sys.exit("kinematics "+kin+" not covered")
    g=lambda k,x,s="printer": float(d.get((s,k),x))
    v,a=g("max_velocity",0),g("max_accel",0); n,f=g("nozzle_diameter",.4,"extruder"),g("filament_diameter",1.75,"extruder")
    r=g("max_extrude_cross_section",4*n*n,"extruder")/(math.pi*(f/2)**2)
    return dict(v=v,a=a,zv=g("max_z_velocity",v),za=g("max_z_accel",a),scv=g("square_corner_velocity",5),mcr=g("minimum_cruise_ratio",.5),
                ev=g("max_extrude_only_velocity",v*r,"extruder"),ea=g("max_extrude_only_accel",a*r,"extruder"),eicv=g("instantaneous_corner_velocity",1,"extruder"))
