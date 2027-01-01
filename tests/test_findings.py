"""Second cold-test regressions. Each acceptance check also sees a planted fault."""
import copy
import csv
import hashlib
import importlib.machinery
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

KIT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(KIT/'make/tools'),str(KIT/'make'),str(KIT/'tools')]
import numpy as np
import trimesh
import meshlib as ml
from evidence import instances
from contact_checks import lead_inside,stop_contact


def module(name):
    loader=importlib.machinery.SourceFileLoader(name.replace('-','_'),str(KIT/'make/tools'/name))
    result=importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name,loader));loader.exec_module(result);return result


class Findings(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.d=Path(tmp.name)

    def test_F43_and_F46_proof_and_maker_contact(self):
        p=self.d/'reasons.csv'
        p.write_text('pair,max_mm3,reason,proof\nBlock \\| Arm,80,thread in its block,\n')
        self.assertTrue(ml.Reasons(p).faults)
        (self.d/'photo.txt').write_text('photo 4: thread visible, inspect orientation')
        p.write_text('pair,max_mm3,reason,proof\nBlock \\| Arm,80,thread in its block,photo.txt\n')
        reasons=ml.Reasons(p);self.assertFalse(reasons.faults)
        self.assertTrue(reasons.find('Block','Arm',20));self.assertIsNone(reasons.find('Block','Arm',81))
        source=self.d/'maker.step';source.write_text("PRODUCT('Block'); PRODUCT('Arm');")
        evidence=dict(file='maker.step',sha256=hashlib.sha256(source.read_bytes()).hexdigest(),shapes=['Block','Arm'])
        proof=self.d/'maker.json';proof.write_text(json.dumps(evidence))
        p.write_text('pair,max_mm3,reason,proof,kind\nBlock \\| Arm,80,contact in maker drawing,maker.json,as-drawn\n')
        reasons=ml.Reasons(p);self.assertFalse(reasons.faults);self.assertIn('AS DRAWN',reasons.find('Block','Arm',70))
        source.write_text('changed source');self.assertTrue(ml.Reasons(p).faults)

    def test_F57_end_on_surface_is_not_inside(self):
        rim=np.array([[0,-.2,0],[0,.2,0],[0,0,-.2],[0,0,.2]])
        contains=lambda p: -4<=p[0]<=0 and np.linalg.norm(p[1:])<=1
        self.assertTrue(lead_inside((np.zeros(3),np.array([1,0,0]),rim),.2,contains))
        # Same distance to the jacket, with the lead's last 2 mm outside it.
        self.assertFalse(lead_inside((np.zeros(3),np.array([-1,0,0]),rim),.2,contains))

    def test_F58_contact_and_half_mm_before(self):
        self.assertTrue(stop_contact(lambda x:max(0,10-x),10,1))
        self.assertFalse(stop_contact(lambda x:max(0,10.3-x),10,1))
        self.assertFalse(stop_contact(lambda x:0,10,1))
        self.assertTrue(stop_contact(lambda x:max(0,x+10),-10,-1))

    def test_F39_renamed_and_turned_shape_is_still_checked(self):
        mc=module('maker-check')
        def body(name,mesh): return dict(name=name,V=np.asarray(mesh.vertices),F=np.asarray(mesh.faces),frame=np.eye(4))
        shape=trimesh.creation.box([10,7,4]); moved=shape.copy();moved.apply_transform(trimesh.transformations.rotation_matrix(np.pi/3,[0,0,1]));moved.apply_translation([1000,400,30])
        a,b=body('1232',shape),body('Bracket',moved)
        pair,free=mc.match([a],[b],{'1232':'Bracket'});self.assertEqual(pair,{0:0});self.assertFalse(free)
        faults,unread,same,_=mc.compare([a],[b],None,{'1232':'Bracket'})
        self.assertFalse(unread);self.assertEqual(same,1);self.assertFalse(faults)
        altered=body('Bracket',trimesh.creation.box([10,7,8]))
        faults,_,same,_=mc.compare([a],[altered],None,{'1232':'Bracket'})
        self.assertTrue(faults);self.assertEqual(same,0)

    def test_F38_F51_whole_custom_and_packed_instances(self):
        rows=[dict(name='Sign',kind='custom')]
        self.assertEqual(instances([dict(name='Sign',children=[1,2]),dict(name='Body 1',mesh=0),dict(name='Body 2',mesh=1)],rows),['Sign'])
        nodes=[dict(name='Sign, 1',mesh=0,extras=dict(part='Sign',instance='Sign:1')),dict(name='Sign, 2',mesh=1,extras=dict(part='Sign',instance='Sign:1'))]
        self.assertEqual(instances(nodes,rows),['Sign'])
        nodes[1]['extras']['instance']='Sign:2'
        self.assertEqual(instances(nodes,rows),['Sign','Sign'])

    def test_brd2kicad(self):
        old=self.d/'old.brd';new=self.d/'new.kicad_pcb'
        old.write_text('PCBNEW-BOARD Version 2\n$GENERAL\nUnits mm\n$EndGENERAL\n$EQUIPOT\nNa 1 "GND"\n$EndEQUIPOT\n$TRACK\nPo 0 0 0 10 0 0.4 -1\nDe 15 0 1 0 0\n$EndTRACK\n$EndBOARD\n')
        p=subprocess.run([sys.executable,str(KIT/'make/tools/brd2kicad.py'),str(old),str(new)],capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr);text=new.read_text();self.assertIn('(net 1 "GND")',text);self.assertIn('(segment',text)
        old.write_text('not a board');p=subprocess.run([sys.executable,str(KIT/'make/tools/brd2kicad.py'),str(old),str(new)],capture_output=True,text=True);self.assertNotEqual(p.returncode,0)

    def test_make_step_and_brep(self):
        from brep import box,write
        shape=box([0,0,0],[3,4,5]);shape.check();source=self.d/'part.step';write([shape],source,'Block',['#123456'])
        matrix=np.eye(4);matrix[:3,3]=[10,20,30]
        plan=self.d/'plan.json';plan.write_text(json.dumps(dict(parts=[dict(name='Mount',file=str(source),m=matrix.tolist(),color='#abcdef')])))
        out=self.d/'assembly.step';p=subprocess.run([sys.executable,str(KIT/'make/tools/make_step.py'),str(plan),str(out)],capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr);text=out.read_text();self.assertIn("PRODUCT('Mount'",text);self.assertIn('20.0000000000',text);self.assertIn('COLOUR_RGB',text)

    def test_attach(self):
        import attach
        from test_mesh_checks import box,save
        path=self.d/'parts.glb';save(path,{'Base':box((10,10,2),(0,0,0)),'Post':box((2,2,10),(0,0,6)),'Loose':box((2,2,2),(100,0,0))})
        result=attach.contacts(ml.read(path),['Base'])
        self.assertEqual(result['groups'],[['Base','Post']]);self.assertEqual(result['loose'],['Loose'])

    def test_relax(self):
        import relax
        from test_mesh_checks import box,save
        path=self.d/'obstacle.glb';save(path,{'Block':box((20,20,2),(0,0,0))})
        wires=[dict(p=[[-12,0,2],[0,0,.5],[12,0,2]],r=.6)]
        result=relax.relax(wires,ml.read(path),iterations=20)
        self.assertEqual(result[0][0],wires[0]['p'][0]);self.assertEqual(result[0][-1],wires[0]['p'][-1]);self.assertGreater(min(result[0],key=lambda p:abs(p[0]))[2],1.6)

    def test_board_parts(self):
        from board_parts import connector
        plan=dict(kind='header-wall',outer=[0,0,10,5],z0=0,z1=6,depth=4,openings=[[1,1,9,4]])
        for kind in ['header-wall','screw-terminal','rj45','micro-usb','card-slot']:
            solids=connector(dict(plan,kind=kind));self.assertEqual(len(solids),2)
            for s in solids:s.check()
        with self.assertRaises(ValueError):connector(dict(plan,openings=[[0,0,10,5]]))

    def test_viewer_manifest_and_copy(self):
        lines=(KIT/'view.sha256').read_text().splitlines();expected={}
        for line in lines:
            digest,path=line.split('  ',1);expected[path]=digest
        actual={'view/'+p.relative_to(KIT/'view').as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in (KIT/'view').rglob('*') if p.is_file()}
        self.assertEqual(actual,expected)
        for tool in (KIT/"tools").iterdir():
            public=KIT.parent/"inputs-out/viewer/tools"/tool.name
            if tool.is_file() and public.is_file():self.assertEqual(tool.read_bytes(),public.read_bytes(),tool.name)
        checkout=KIT.parent/'inputs-out/viewer/view'
        if not checkout.is_dir():return
        self.assertEqual(actual,{'view/'+p.relative_to(checkout).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in checkout.rglob('*') if p.is_file()})

    def test_pages_requires_an_address(self):
        collection=self.d/'collection';collection.mkdir()
        command=[sys.executable,str(KIT/'tools/pages.py'),'--collection',str(collection),'--out',str(self.d/'site')]
        p=subprocess.run(command,capture_output=True,text=True);self.assertNotEqual(p.returncode,0);self.assertIn('site address',p.stderr)
        p=subprocess.run([*command,'--site','https://example.invalid/'],capture_output=True,text=True);self.assertEqual(p.returncode,0,p.stdout+p.stderr)

    def test_delta_uses_viewer_solver_and_detects_wrong_pose(self):
        from delta_motion import Delta
        from fake_solidcraft import glb
        import gzip
        axes={a:dict(dir=list(direction),deg_per_mm=1,limits=[0,1]) for a,direction in zip('xyzabc',[(1,0,0),(0,1,0),(0,0,1),(0,0,1),(0,0,1),(0,0,1)])}
        machine=dict(title='Test delta',axes=axes,head=['x','y','z'],delta=dict(rod=10,radius=2,home=3,deg_per_mm=1,towers=[dict(axis=a,vector=v,feet=[[0,0,0],[0,.2,0]]) for a,v in zip('abc',[[6,0,8],[-3,3*3**.5,8],[-3,-3*3**.5,8]])]))
        solver=Delta(machine);self.addCleanup(solver.close)
        q=dict(x=.5,y=.2,z=1)
        result=solver.solve(q)
        self.assertAlmostEqual(result['j']['a'],1+(100-5.5**2-.2**2)**.5-8)
        arm=solver.matrix(dict(arm=0,slide=[]),q)
        np.testing.assert_allclose(arm[:3,:3].T@arm[:3,:3],np.eye(3),atol=1e-9)
        rules={'Frame':dict(slide=[]),'Head':dict(slide=['x','y','z']),'Tower':dict(slide=['a']),'Rod':dict(slide=[],arm=0)}
        poses=self.d/'poses';poses.mkdir();out=self.d/'out';out.mkdir()
        shape=trimesh.creation.box([1,1,1])
        glb(poses/'model.glb',[(name,shape,np.eye(4)) for name in rules])
        samples=[]
        for i,q in enumerate([dict(x=.5,y=0,z=0),dict(x=0,y=.5,z=0),dict(x=0,y=0,z=1),dict(x=.5,y=.2,z=1)]):
            file=poses/f'p_{i}.glb';glb(file,[(name,shape,solver.matrix(rule,q)) for name,rule in rules.items()])
            raw=file.read_bytes();n=int.from_bytes(raw[12:16],'little');samples.append(dict(axis='delta',v=0,q=q,nodes=json.loads(raw[20:20+n])['nodes']))
        metadata=dict(poses=samples,files={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in poses.glob('*.glb')})
        (poses/'poses.json').write_text(json.dumps(metadata));mf=self.d/'machine.json';mf.write_text(json.dumps(machine))
        command=[sys.executable,str(KIT/'tools/build_model.py'),str(poses),str(mf),str(out)]
        p=subprocess.run(command,capture_output=True,text=True);self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        packed=json.loads((out/'motion.json').read_text());rod=next(p for p in packed['parts'] if p['name']=='Rod');self.assertEqual(rod['arm'],0)
        # A single bad CAD pose cannot be concealed by choosing another tower or arm.
        metadata['poses'][-1]['nodes'][2]['translation']=[50,0,0]
        (poses/'poses.json').write_text(json.dumps(metadata))
        p=subprocess.run(command,capture_output=True,text=True);self.assertNotEqual(p.returncode,0);self.assertFalse((out/'model.glb.gz').exists())

    def test_F3_signed_up_and_yaw_preserve_shapes(self):
        from orient_step import orient,rotation
        from brep import box,write
        from make_step import File
        source=self.d/'part.step';write([box([0,0,0],[2,3,4])],source,'Block')
        plan=self.d/'plan.json';plan.write_text(json.dumps(dict(parts=[dict(name='Mount',file=str(source),m=np.eye(4).tolist())])))
        assembly=self.d/'assembly.step'
        subprocess.run([sys.executable,str(KIT/'make/tools/make_step.py'),str(plan),str(assembly)],capture_output=True,check=True)
        out=self.d/'upright.step';orient(assembly,out,'-z',90)
        original=File(assembly);turned=File(out)
        for key in original.by['ADVANCED_FACE']:self.assertEqual(original.E[key],turned.E[key])
        for axis in ['x','y','z','-x','-y','-z']:
            vector=np.eye(3)['xyz'.index(axis[-1])]*(-1 if axis.startswith('-') else 1)
            R=rotation(axis,90)[:3,:3];np.testing.assert_allclose(R@vector,[0,0,1],atol=1e-12);self.assertAlmostEqual(np.linalg.det(R),1)

    def test_F40_artwork_channels(self):
        from board_artwork import pack
        from PIL import Image
        paths=[]
        for i,value in enumerate([40,80,120,255]):
            path=self.d/f'channel-{i}.png';Image.new('L',(3,2),value).save(path);paths.append(path)
        out=self.d/'top.webp';pack(paths,out)
        with Image.open(out) as image:self.assertEqual(image.convert('RGBA').getpixel((1,1)),(40,80,120,255))
        Image.new('L',(1,1),0).save(paths[0])
        with self.assertRaises(ValueError):pack(paths,out)

    def test_F41_live_cable_keeps_length_with_three_axes(self):
        from motion_schema import cable_line
        c=dict(start=[0,0,0],end=[20,0,10],samples=49,bow=3,length=45)
        for q in [dict(x=0,y=0,z=0),dict(x=3,y=4,z=5)]:
            points=cable_line(c,q);np.testing.assert_allclose(points[0],c['start']);np.testing.assert_allclose(points[-1],np.array(c['end'])+list(q.values()),atol=1e-9)
            self.assertAlmostEqual(np.linalg.norm(np.diff(points,axis=0),axis=1).sum(),45,places=4)
        with self.assertRaises(ValueError):cable_line(dict(c,length=1),dict(x=0,y=0,z=0))

    def test_F45_slices_need_complete_identical_coverage(self):
        from sweep_sum import combine
        report=dict(slice=[1,2],model_sha256='abc',step=1,bad=0,faults=[],findings=[dict(limit='x max',clear=True,meets=['Stop'],reason=None)],used_reasons=[],reason_lines=[],poses=5,answers=2)
        with self.assertRaises(ValueError):combine([report])
        second=copy.deepcopy(report);second['slice']=[2,2]
        self.assertTrue(combine([report,second])['passed'])
        second['model_sha256']='changed'
        with self.assertRaises(ValueError):combine([report,second])
        second['model_sha256']='abc';second['bad']=1
        self.assertFalse(combine([report,second])['passed'])

    def test_F58_sweep_measures_switch_contact(self):
        from test_mesh_checks import save,box,tool
        for center,want in [(1.6,'touches at limit'),(1.9,'FAULT: does not touch')]:
            bodies={'Carriage':box((1,1,1),(0,0,0)),'Switch lever':box((.2,1,1),(center,0,0))}
            ids=save(self.d/'model.glb.gz',bodies)
            machine=dict(axes={'x':dict(dir=[1,0,0],limits=[0,1],deg_per_mm=1)},stop_contacts=[dict(axis='x',end='max',moving='Carriage',switch='Switch lever')])
            (self.d/'motion.json').write_text(json.dumps(dict(machine=machine,parts=[dict(n=ids[n],name=n,slide=['x'] if n=='Carriage' else []) for n in bodies])))
            rc,out=tool('sweep',self.d);self.assertIn(want,out)

    def test_delta_sweep_finds_a_planted_block(self):
        sweep=module('sweep')
        from test_mesh_checks import save,box
        machine=dict(axes={a:dict(dir=list(d),limits=[0,1],deg_per_mm=1) for a,d in zip('xyzabc',[(1,0,0),(0,1,0),(0,0,1),(0,0,1),(0,0,1),(0,0,1)])},delta=dict(rod=10,radius=2,home=2,deg_per_mm=1,towers=[dict(axis=a,vector=v,feet=[[0,0,0]]) for a,v in zip('abc',[[6,0,8],[-3,3*3**.5,8],[-3,-3*3**.5,8]])]))
        ids=save(self.d/'model.glb.gz',{'Head':box((.4,.4,.4),(0,0,0)),'Planted block':box((.4,.4,.4),(1,0,0))})
        (self.d/'motion.json').write_text(json.dumps(dict(machine=machine,parts=[dict(n=node,name=name,slide=['x','y','z'] if name=='Head' else []) for name,node in ids.items()])))
        axes,parts=sweep.load(self.d,False);S=sweep.Sweep(axes,parts,machine)
        self.assertEqual(list(S.hits(dict(x=0,y=0,z=0),dict(x=0,y=0,z=0))),[])
        self.assertTrue(list(S.hits(dict(x=1,y=0,z=0),dict(x=0,y=0,z=0))))
        parts[0].solver.close()

    def test_F49_modern_fingerprint_stays_pending(self):
        import zipfile
        publisher=module('publish-sc')
        child=self.d/'child.sc';parent=self.d/'parent.sc';out=self.d/'public/parent.sc'
        for file,document in [(child,{}),(parent,dict(link=dict(path='child.sc',file_sha256='content-v1:known-content')))]:
            with zipfile.ZipFile(file,'w') as z:z.writestr('document.json',json.dumps(document))
        P=publisher.Publisher(out,self.d/'parts');P.put(parent,out)
        self.assertIn(out,P.relink)
        import io
        with zipfile.ZipFile(io.BytesIO(P.files[out])) as z:
            self.assertEqual(json.loads(z.read('document.json'))['link']['file_sha256'],'content-v1:known-content')

    def test_F22_sizes_resumes_to_the_comparison_file(self):
        from unittest.mock import patch
        cad=module('cad-check');design=self.d/'saved.sc';design.write_text('saved import')
        with patch.object(cad,'bodies_of',return_value=[{'name':'Plate'}]):
            self.assertEqual(cad.main(['sizes',str(design)]),0)
        self.assertEqual(json.loads(design.with_suffix('.bodies.json').read_text()),{'bodies':[{'name':'Plate'}]})

    def test_new_tools_help(self):
        for name in ('brd2kicad.py','make_step.py','brep.py','attach.py','relax.py','board_parts.py'):
            p=subprocess.run([sys.executable,str(KIT/'make/tools'/name),'--help'],capture_output=True,text=True)
            self.assertEqual(p.returncode,0,name+': '+p.stderr);self.assertIn('usage:',p.stdout)

if __name__=='__main__':unittest.main()
