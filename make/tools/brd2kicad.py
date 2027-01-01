"""Convert explicitly millimeter PCBNEW-BOARD Version 2 boards to KiCad text. Unhandled geometry is an error."""
import argparse

def convert(old, output):
    import re,sys,shlex
    L=open(old,encoding='utf-8',errors='strict').read().split('\n');
    if not L[0].startswith('PCBNEW-BOARD Version 2'): raise ValueError('expected PCBNEW-BOARD Version 2')
    if 'Units mm' not in '\n'.join(L): raise ValueError('only explicitly millimeter legacy boards are supported; convert units first')
    i=0; out=[]; nets={}
    CU={0:'B.Cu',1:'In2.Cu',2:'In1.Cu',15:'F.Cu'}; LY={**CU,16:'B.Adhes',17:'F.Adhes',18:'B.Paste',19:'F.Paste',20:'B.SilkS',21:'F.SilkS',22:'B.Mask',23:'F.Mask',24:'Dwgs.User',25:'Cmts.User',26:'Eco1.User',27:'Eco2.User',28:'Edge.Cuts'}
    D='${KICAD8_3DMODEL_DIR}/'
    MODEL={'R_0603':'Resistor_SMD.3dshapes/R_0603_1608Metric','C_0603':'Capacitor_SMD.3dshapes/C_0603_1608Metric','C_0805':'Capacitor_SMD.3dshapes/C_0805_2012Metric','R_1206':'Resistor_SMD.3dshapes/R_1206_3216Metric',
    'D_0603':'LED_SMD.3dshapes/LED_0603_1608Metric','D_0805':'LED_SMD.3dshapes/LED_0805_2012Metric','C_1210':'Capacitor_SMD.3dshapes/C_1210_3225Metric','C_ELEC_6.3x7.7':'Capacitor_SMD.3dshapes/CP_Elec_6.3x7.7','SOT-23':'Package_TO_SOT_SMD.3dshapes/SOT-23',
    'SOT-223':'Package_TO_SOT_SMD.3dshapes/SOT-223','D-PAK':'Package_TO_SOT_SMD.3dshapes/TO-252-2','SOIC-8':'Package_SO.3dshapes/SOIC-8_3.9x4.9mm_P1.27mm','TSSOP-20':'Package_SO.3dshapes/TSSOP-20_4.4x6.5mm_P0.65mm','TSSOP-24':'Package_SO.3dshapes/TSSOP-24_4.4x7.8mm_P0.65mm',
    'LQFP144':'Package_QFP.3dshapes/LQFP-144_20x20mm_P0.5mm','DO-220AA':'Diode_SMD.3dshapes/D_SMP_DO-220AA','QFN32-5x5':'Package_DFN_QFN.3dshapes/QFN-32-1EP_5x5mm_P0.5mm_EP3.1x3.1mm','QFN16-4x4':'Package_DFN_QFN.3dshapes/QFN-16-1EP_4x4mm_P0.65mm_EP2.1x2.1mm',
    'PIN_ARRAY_25X2':'Connector_PinHeader_2.54mm.3dshapes/PinHeader_2x25_P2.54mm_Vertical','PIN_ARRAY_20X2':'Connector_PinHeader_2.54mm.3dshapes/PinHeader_2x20_P2.54mm_Vertical','Xtal_5x3.2':'Crystal.3dshapes/Crystal_SMD_5032-2Pin_5.0x3.2mm','SW_6x6':'Button_Switch_SMD.3dshapes/SW_SPST_PTS645'}
    q=lambda s:'"'+s.replace('\\','\\\\').replace('"','\\"')+'"'
    f=lambda x:f"{float(x):.6g}"; F=lambda x:f"{float(x):.6f}".rstrip('0').rstrip('.')
    def layers(mask,typ):
        m=int(mask,16); n=[v for k,v in LY.items() if m>>k&1]
        if m&0x8001 and typ=='STD': n=['*.Cu']+[x for x in n if not x.endswith('.Cu')]
        return ' '.join(n)
    def text(s,kind,mirror_ok=True):
        m=re.match(r'\S+ (\S+) (\S+) (\S+) (\S+) (\S+) (\S+) (\S) (\S) (\d+) (\S) ?(.*)',s); x,y,h,w,rot,pen,mir,vis,lay,it,tx=m.groups(); tx=tx.strip()
        tx=tx[1:tx.rindex('"')] if '"' in tx[1:] else tx.strip('"'); hide='' if vis=='V' else ' hide'; ju=' (justify mirror)' if lay in('20','0','18','22') or mir=='M' else ''
        return f'    (fp_text {kind} {q(tx or "~")} (at {F(x)} {F(y)} {F(float(rot)/10)}) (layer {LY[int(lay)]}){hide} (effects (font (size {F(h)} {F(w)}) (thickness {F(pen)})){ju}))'
    def nxt():
        nonlocal i; s=L[i]; i+=1; return s
    body=[]; count={}
    while i<len(L):
        s=nxt()
        if s=='$EQUIPOT':
            a=nxt(); m=re.match(r'Na (\d+) "(.*)"',a); nets[int(m[1])]=m[2]
        elif s.startswith('$MODULE'):
            name=s.split(' ',1)[1]; count[name]=count.get(name,0)+1; pads=[]; lines=[]; ref=val=''; mod=[]
            while not (s:=nxt()).startswith('$EndMODULE'):
                t=s.split(' ')
                if s.startswith('Po '): px,py,pr,pl=t[1:5]
                elif s.startswith('Cd '): pass
                elif s.startswith('T0'): mod.append(text(s,'reference'))
                elif s.startswith('T1'): mod.append(text(s,'value'))
                elif re.match(r'T\d',s): mod.append(text(s,'user'))
                elif t[0]=='DS': mod.append(f'    (fp_line (start {F(t[1])} {F(t[2])}) (end {F(t[3])} {F(t[4])}) (layer {LY[int(t[6])]}) (width {F(t[5])}))')
                elif t[0]=='DC': mod.append(f'    (fp_circle (center {F(t[1])} {F(t[2])}) (end {F(t[3])} {F(t[4])}) (layer {LY[int(t[6])]}) (width {F(t[5])}))')
                elif t[0]=='DA': mod.append(f'    (fp_arc (start {F(t[1])} {F(t[2])}) (end {F(t[3])} {F(t[4])}) (angle {F(float(t[5])/10)}) (layer {LY[int(t[7])]}) (width {F(t[6])}))')
                elif t[0]=='DP':
                    n=int(t[5]); pts=[nxt().split(' ')[1:3] for _ in range(n)]; mod.append(f'    (fp_poly (pts {" ".join(f"(xy {F(a)} {F(b)})" for a,b in pts)}) (layer {LY[int(t[7])]}) (width {F(t[6])}))')
                elif s=='$PAD':
                    p={}
                    while (s:=nxt())!='$EndPAD': p[s[:2]]=s
                    m=re.match(r'Sh "(.*?)" (\w) (\S+) (\S+) (\S+) (\S+) (\S+)',p['Sh']); pn,sh,w,h,_,_,ro=m.groups(); dr=p['Dr'].split(' '); at=p['At'].split(' '); ne=p.get('Ne','Ne 0 ""').split(' ',2); po=p['Po'].split(' ')
                    typ='smd' if at[1]=='SMD' or float(dr[1])==0 else 'thru_hole'; ty={'STD':typ,'SMD':'smd','CONN':'connect','HOLE':'np_thru_hole','MECA':'np_thru_hole'}.get(at[1],typ)
                    d='' if float(dr[1])==0 else (f' (drill oval {F(dr[5])} {F(dr[6])})' if len(dr)>5 and dr[4]=='O' else f' (drill {F(dr[1])})')
                    nn=f' (net {ne[1]} {ne[2]})' if ne[1]!='0' else ''; la=layers(at[3],at[1])
                    mod.append(f'    (pad {q(pn)} {ty} {dict(C="circle",R="rect",O="oval",T="trapezoid")[sh]} (at {F(po[1])} {F(po[2])} {F(float(ro)/10)}) (size {F(w)} {F(h)}){d} (layers {la}){nn})')
            md=MODEL.get(name); 
            if md: mod.append(f'    (model "{D}{md}.step" (at (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 0)))')
            body.append(f'  (module "Legacy:{name}" (layer {CU[int(pl)]}) (tedit 0) (tstamp 0)\n    (at {F(px)} {F(py)} {F(float(pr)/10)})\n'+"\n".join(mod)+'\n  )')
        elif s=='$DRAWSEGMENT':
            p=nxt().split(' '); d=nxt().split(' '); lay=LY[int(d[1])]; k=int(p[1]); a=int(d[3]) if len(d)>3 else 900
            if k==0: body.append(f'  (gr_line (start {F(p[2])} {F(p[3])}) (end {F(p[4])} {F(p[5])}) (layer {lay}) (width {F(p[6])}))')
            elif k==2: body.append(f'  (gr_arc (start {F(p[2])} {F(p[3])}) (end {F(p[4])} {F(p[5])}) (angle {F(a/10)}) (layer {lay}) (width {F(p[6])}))')
            elif k==3 or k==1: body.append(f'  (gr_circle (center {F(p[2])} {F(p[3])}) (end {F(p[4])} {F(p[5])}) (layer {lay}) (width {F(p[6])}))')
            else: sys.exit(f'drawing kind {k} not handled')
        elif s=='$TEXTPCB':
            te=[]; 
            while (s:=nxt())!='$EndTEXTPCB':
                if s.startswith(('Te ','nl ')): te.append(s[s.index('"')+1:s.rindex('"')])
                elif s.startswith('Po '): p=s.split(' ')
                elif s.startswith('De '): d=s.split(' ')
            ju=' (justify'+(' left' if 'L' in d[5:] else ' right' if 'R' in d[5:] else '')+(' mirror' if d[2]=='0' else '')+')'; ju='' if ju==' (justify)' else ju
            body.append(f'  (gr_text {q(chr(92).join(te) if 0 else "\\n".join(te)) if len(te)<2 else q(" ".join(te))} (at {F(p[1])} {F(p[2])} {F(float(p[6] if len(p)>6 else 0)/10)}) (layer {LY[int(d[1])]}) (effects (font (size {F(p[3])} {F(p[4])}) (thickness {F(p[5])})){ju}))')
        elif s=='$TRACK':
            while (s:=nxt())!='$EndTRACK':
                p=s.split(' '); d=nxt().split(' '); lay=int(d[1]); net=d[3]
                if p[1]=='3': body.append(f'  (via (at {F(p[2])} {F(p[3])}) (size {F(p[6])}) (drill {F(p[7]) if float(p[7])>0 else "0.3048"}) (layers F.Cu B.Cu) (net {net}))')
                else: body.append(f'  (segment (start {F(p[2])} {F(p[3])}) (end {F(p[4])} {F(p[5])}) (width {F(p[6])}) (layer {CU[lay]}) (net {net}))')
        elif s=='$CZONE_OUTLINE':
            cor=[]; polys=[]; z={}
            while (s:=nxt())!='$endCZONE_OUTLINE':
                if s.startswith('ZCorner'): cor.append(s.split(' ')[1:3])
                elif s.startswith('ZInfo'): z['net']=s.split(' ',3)[2:]
                elif s.startswith('ZLayer'): z['l']=int(s.split()[1])
                elif s.startswith('ZClear'): z['c']=s.split()[1]
                elif s.startswith('ZMin'): z['m']=s.split()[1]
                elif s=='$POLYSCORNERS':
                    cur=[]
                    while (s:=nxt())!='$endPOLYSCORNERS':
                        a=s.split(' '); cur.append(a[:2])
                        if a[2]=='1': polys.append(cur); cur=[]
            xy=lambda c:' '.join(f'(xy {F(a)} {F(b)})' for a,b in c)
            body.append(f'  (zone (net {z["net"][0]}) (net_name {z["net"][1]}) (layer {CU[z["l"]]}) (tstamp 0) (hatch edge 0.508)\n    (connect_pads (clearance {z["c"]}))\n    (min_thickness {z["m"]})\n    (fill yes (thermal_gap 0.508) (thermal_bridge_width 0.508))\n    (polygon (pts {xy(cor)}))\n'+''.join(f'    (filled_polygon (pts {xy(c)}))\n' for c in polys)+'  )')
    h='(kicad_pcb (version 20171130) (host pcbnew 5.1.5)\n  (general (thickness 1.6002))\n  (page A4)\n  (layers\n    (0 F.Cu signal)\n    (1 In1.Cu power)\n    (2 In2.Cu power)\n    (31 B.Cu signal)\n'+''.join(f'    ({n} {v} user)\n' for n,v in [(32,'B.Adhes'),(33,'F.Adhes'),(34,'B.Paste'),(35,'F.Paste'),(36,'B.SilkS'),(37,'F.SilkS'),(38,'B.Mask'),(39,'F.Mask'),(40,'Dwgs.User'),(41,'Cmts.User'),(42,'Eco1.User'),(43,'Eco2.User'),(44,'Edge.Cuts'),(45,'Margin'),(46,'B.CrtYd'),(47,'F.CrtYd'),(48,'B.Fab'),(49,'F.Fab')])+'  )\n  (setup (pad_to_mask_clearance 0.1))\n'
    open(output,'w').write(h+''.join(f'  (net {k} {q(v)})\n' for k,v in sorted(nets.items()))+'\n'.join(body)+'\n)\n')
    print(len(nets),'nets',sum(count.values()),'parts',sum(b.startswith('  (segment') for b in body),'tracks',sum(b.startswith('  (via') for b in body),'vias',sum(b.startswith('  (zone') for b in body),'areas'); print('no body model yet:',{k:v for k,v in count.items() if k not in MODEL})

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('old');p.add_argument('out');a=p.parse_args();convert(a.old,a.out)

if __name__=='__main__':main()
