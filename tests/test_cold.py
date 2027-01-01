"""Cold-run regressions that need no CAD program or network."""
import contextlib
import csv
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

KIT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(KIT/'make'),str(KIT/'make/tools')]
from evidence import audit, wire_faults
from motion_schema import reject_unsupported, verify_poses

SEARCH='guide: step 2; photos: photo 2#4; files: BOM revision 1; shop: motor listing'


class Cold(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.d=Path(self.tmp.name)

    def inventory(self,*rows,nodes=None):
        p=self.d/'parts.csv';fields=(KIT/'make/template/parts.csv').read_text().strip().split(',')
        with p.open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
        with contextlib.redirect_stdout(io.StringIO()): return list(audit(p,nodes))

    def test_88_stated_unknown_and_invented_number(self):
        good=dict(name='Motor',kind='bought',installed='1',proof='photo 2#4',library='motor',mpn='not published',match='guide step 2, photo 2#4: no marking',method='photo',source='S1',terms='CC0',photo='photo 2#4',assumed='body depth',searched=SEARCH,reviewed='yes')
        self.assertEqual(self.inventory(good),[])
        for alteration in (dict(searched=''),dict(reviewed=''),dict(mpn='unknown, not published',searched=''),dict(source='unknown, not published'),dict(terms='unknown, not published')):
            self.assertTrue(self.inventory({**good,**alteration}),alteration)
        # Unrelated unknown numbers must not be mistaken for one manufacturer's MPN.
        faults=self.inventory({**good,'mpn':'unknown','searched':''},{**good,'name':'Fan','mpn':'unknown','library':'fan','searched':''})
        self.assertFalse(any('multiple library' in f for f in faults));self.assertTrue(faults)

    def test_81_repeated_internal_screws_need_their_assembly(self):
        assembly=dict(name='Motors',kind='bought',installed='5',proof='photo 1',library='motor',mpn='A1',match='label',method='maker3d',source='S',terms='CC0')
        screw=dict(name='Motors/Rear screw',kind='screw',installed='5',proof='photo 1',library='motor',source='S',terms='CC0',size='M3x8',head='cap',drive='hex',assembly='Motors')
        self.assertEqual(self.inventory(assembly,screw),[])
        nodes=[dict(name=f"Motors/Rear screw ({i})",mesh=0) for i in range(5)]
        self.assertEqual(self.inventory(assembly,screw,nodes=nodes),[])
        self.assertTrue(self.inventory(assembly,screw,nodes=nodes[:-1]))
        for wrong in (dict(assembly=''),dict(library='other'),dict(installed='4')):
            self.assertTrue(self.inventory(assembly,{**screw,**wrong}))

    def test_75_nut_hole_and_screw_classification(self):
        # Exercise the classifier itself with numpy; importing the CLI would
        # also require the unrelated optional mesh-boolean dependencies.
        import ast
        import re
        import numpy as np
        tree=ast.parse((KIT/"make/tools/plain-parts").read_text())
        functions=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in {"fastener","heights","hardware"}]
        namespace={"np":np,"re":re}
        exec(compile(ast.Module(body=functions,type_ignores=[]),"plain-parts","exec"),namespace)
        classify=namespace["hardware"]
        def mesh(profile):
            angles=np.arange(6)*np.pi/3
            vertices=np.vstack([np.column_stack((r*np.cos(angles),r*np.sin(angles),np.full(6,z))) for r,z in profile])
            faces=[]
            for j in range(len(vertices)):
                k=j+1 if (j+1)%6 else j+1-6
                a,b=(j+6)%len(vertices),(k+6)%len(vertices)
                faces.extend([(j,k,b),(j,b,a)])
            rotation=np.array([[.8,0,.6],[0,1,0],[-.6,0,.8]])
            return vertices@rotation,np.array(faces)
        real=mesh([(1,0),(3,0),(3,2),(1,2)])
        false=mesh([(0,0),(3,0),(3,2),(0,2)])
        self.assertIsNone(classify(*real,"nut"))
        self.assertEqual(classify(*false,"nut"),"nut without through hole")
        self.assertEqual(namespace["fastener"]("Screw M3x12 Z nut left 1"),"screw")
        self.assertIsNone(namespace["fastener"]("z-screw-cover"))

    def test_76_real_wire_ends_and_false_ends(self):
        parts=[dict(name='Lead',kind='wire'),dict(name='Motor',kind='bought'),dict(name='Sleeve',kind='wire')]
        a=dict(wire='Lead',end='A',termination='molded',part='',positions='2',colour='black',wires='red|black',mate='Motor',proof='photo 1#2',seen='yes',leaves='towards frame')
        b={**a,'end':'B','termination':'soldered'}
        for term in ('molded','moulded','soldered','bare tinned','bare stripped'):
            self.assertEqual(list(wire_faults(parts[:2],[{**a,'termination':term},b])),[])
        for bad in (dict(proof=''),dict(mate='missing'),dict(seen=''),dict(leaves=''),dict(termination='unknown, not published')):
            self.assertTrue(list(wire_faults(parts[:2],[{**a,**bad},b])))
        # Each sleeve is itself a two-ended run and still needs its own entries.
        sleeve=[{**a,'wire':'Sleeve','end':end} for end in ('A','B')]
        for term in ('into sleeve','into loom'):
            self.assertEqual(list(wire_faults(parts,[{**a,'termination':term,'mate':'Sleeve'},b,*sleeve])),[])
        self.assertTrue(list(wire_faults(parts,[{**a,'mate':'Sleeve'},b,*sleeve])))
        # An unknown termination with four searches is visibly stated, never a guessed plug.
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(list(wire_faults(parts[:2],[{**a,'termination':'not known','searched':SEARCH,'reviewed':'yes'},b])),[])
        self.assertIn('STATED UNKNOWN',out.getvalue())

    def test_64_stale_pose_file(self):
        p=self.d/'model.glb';p.write_bytes(b'original')
        metadata={'files':{'model.glb':hashlib.sha256(p.read_bytes()).hexdigest()}}
        verify_poses(self.d,metadata)
        p.write_bytes(b'changed')
        with self.assertRaisesRegex(SystemExit,'stale poses.json'): verify_poses(self.d,metadata)
        with self.assertRaisesRegex(SystemExit,'no file hashes'): verify_poses(self.d,{'poses':[]})

    def test_delta_never_passes_the_cartesian_tools(self):
        machine={'delta':{'towers':[]},'axes':{}}
        (self.d/'machine.json').write_text(json.dumps(machine));(self.d/'motion.json').write_text(json.dumps({'machine':machine}))
        tools=[KIT/'tools/build_model.py',KIT/'tools/wire_ends.py',KIT/'tools/poses.py',KIT/'make/tools/sweep']
        for tool in tools:
            if tool.name=='build_model.py': args=[self.d,self.d/'machine.json',self.d/'out']
            elif tool.name=='poses.py': args=[self.d/'model.sc',self.d/'out','x=1:5','--machine',self.d/'machine.json']
            else: args=[self.d]
            p=subprocess.run([sys.executable,str(tool),*map(str,args)],capture_output=True,text=True)
            self.assertNotEqual(p.returncode,0);self.assertIn("delta: this tool can't, use",p.stdout+p.stderr,tool)
        with self.assertRaisesRegex(SystemExit,"NOT CHECKED"):
            reject_unsupported({},"build_model.py",{"cables":[{"name":"Loom","route":{}}]})
        for field in ('panels','chains','routedBelts','sleeve'):
            with self.assertRaisesRegex(SystemExit,'NOT CHECKED'):reject_unsupported({field:[{}]},'test')

    def test_73_refusal_invalidates_old_public_model(self):
        out=self.d/'out';out.mkdir();(out/'model.glb.gz').write_bytes(b'old good file')
        machine=self.d/'machine.json';machine.write_text('{"delta": true}')
        p=subprocess.run([sys.executable,str(KIT/'tools/build_model.py'),str(self.d),str(machine),str(out)],capture_output=True,text=True)
        self.assertNotEqual(p.returncode,0);self.assertFalse((out/'model.glb.gz').exists())

    def test_84_pages_check_never_writes(self):
        source=self.d/'collection';source.mkdir();site=self.d/'site'
        def run(*args):return subprocess.run([sys.executable,str(KIT/'tools/pages.py'),'--collection',str(source),'--out',str(site),'--site','https://example.invalid/',*args],capture_output=True,text=True)
        p=run();self.assertEqual(p.returncode,0,p.stderr)
        snapshot={str(p.relative_to(site)):(p.read_bytes(),p.stat().st_mtime_ns) for p in site.rglob('*') if p.is_file()}
        p=run('--check');self.assertEqual(p.returncode,0,p.stdout+p.stderr)
        self.assertEqual(snapshot,{str(p.relative_to(site)):(p.read_bytes(),p.stat().st_mtime_ns) for p in site.rglob('*') if p.is_file()})
        (site/'view/index.html').write_text('stale');before=(site/'view/index.html').stat().st_mtime_ns
        p=run('--check');self.assertEqual(p.returncode,1,p.stdout+p.stderr)
        self.assertEqual((site/'view/index.html').read_text(),'stale');self.assertEqual((site/'view/index.html').stat().st_mtime_ns,before)

    def test_60_batch_preserves_commands(self):
        spec=importlib.util.spec_from_file_location('batch',KIT/'make/tools/batch.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        a=self.d/'a.json';b=self.d/'b.json';command={'command':'component.rename','params':{'name':'Foot'}}
        a.write_text(json.dumps({'commands':[command]}));b.write_text(json.dumps({'commands':[command,command]}))
        self.assertEqual(module.combine([a,b]),{'commands':[command]*3})
        b.write_text('{"commands": [42]}')
        with self.assertRaises(ValueError):module.combine([a,b])


if __name__=='__main__':unittest.main()
