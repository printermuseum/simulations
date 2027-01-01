#!/usr/bin/env python3
"""glbscene.py MODEL.glb OUT.glb [--without REGEX] [--box X0,Y0,Z0,X1,Y1,Z1]

A quick view of an export, without SolidCraft. Box coordinates are CAD mm,
Z up. The saved scene keeps colors; --box clips closed solids, not just
triangles whose corners happen to be inside it.
"""
import argparse
import gzip
from pathlib import Path
import re
import meshlib as ml
import numpy as np
import trimesh


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('model',type=Path); p.add_argument('out',type=Path)
    p.add_argument('--without',default='(?!)'); p.add_argument('--box')
    o=p.parse_args(); bounds=None
    if o.box:
        bounds=np.array(list(map(float,o.box.split(',')))).reshape(2,3)
        if not (bounds[1]>bounds[0]).all(): p.error('box maxima must exceed minima')
    data=o.model.read_bytes()
    if data[:2]==b'\x1f\x8b': data=gzip.decompress(data)
    import io
    scene=trimesh.load(io.BytesIO(data),file_type='glb',force='scene',process=False)
    result=trimesh.Scene()
    # Retain visual data when merely omitting parts. Clipping uses the mesh's material.
    transform=np.linalg.inv(ml.CAD)
    for name in scene.graph.nodes_geometry:
        if re.search(o.without,name): continue
        matrix,geometry=scene.graph[name]; mesh=scene.geometry[geometry].copy()
        mesh.apply_transform(ml.CAD@matrix)
        if bounds is not None:
            if not mesh.is_watertight: raise ValueError(f'{name}: NOT CHECKED: cannot clip an open mesh')
            clip=trimesh.creation.box(bounds[1]-bounds[0]).apply_translation(bounds.mean(0))
            material=mesh.visual
            mesh=mesh.intersection(clip,engine='manifold')
            if mesh.is_empty: continue
            if hasattr(material,'material'): mesh.visual=trimesh.visual.TextureVisuals(material=material.material)
        mesh.apply_transform(transform)
        result.add_geometry(mesh,node_name=name,geom_name=name)
    if not result.geometry: raise ValueError('no visible parts')
    o.out.write_bytes(result.export(file_type='glb'))


if __name__=='__main__': main()
