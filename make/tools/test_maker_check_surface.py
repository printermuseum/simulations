import importlib.util,importlib.machinery,trimesh,numpy as np
l=importlib.machinery.SourceFileLoader('mc',str(__import__('pathlib').Path(__file__).with_name('maker-check'))); s=importlib.util.spec_from_loader('mc',l); mc=importlib.util.module_from_spec(s); l.exec_module(mc)
B=lambda m:{"V":np.asarray(m.vertices),"F":np.asarray(m.faces)}
box=trimesh.creation.box((300,300,6)); hole=box.difference(trimesh.creation.cylinder(1.5,20,sections=32),engine='manifold'); coarse=box.difference(trimesh.creation.cylinder(1.5,20,sections=12),engine='manifold')
m2=box.copy(); m2.apply_translation((0,0,.2))
far=lambda a,b:max(mc.apart(B(a),B(b)),mc.apart(B(b),B(a)))
assert far(box,box)==0; assert far(hole,box)>=.3,"a lost 3 mm hole must show"; assert far(hole,coarse)<.1; assert abs(far(box,m2)-.2)<1e-6; print("ok")
