"""Vertex bounds for uncached, flattened STEP imports with explicit item maps."""
import re
from functools import lru_cache

import numpy as np

from look_cache import checked, entry


def flattened_import(archive, feature, components):
    # The saved component tree supplies placements in mm. The referenced
    # solids themselves can be in other units, even within the same file.
    checked(not feature.get('component') and not feature.get('made_component'))
    data = entry(archive, feature['step_blob'], 16 << 20)
    entities = {int(k): v for k,v in re.findall(rb'#(\d+)=([^;]+);', data)}

    def refs(value):
        return [int(i) for i in re.findall(rb'#(\d+)', value)]

    scales = {}
    for value in entities.values():
        if value.startswith(b'ADVANCED_BREP_SHAPE_REPRESENTATION('):
            *items, context = refs(value)
            units = re.search(rb'GLOBAL_UNIT_ASSIGNED_CONTEXT\(\(([^)]+)', entities[context])
            checked(units)
            lengths = [entities[i] for i in refs(units[1]) if b'LENGTH_UNIT()' in entities[i]]
            unit, = lengths
            scale, = [v for key,v in [(b'.CENTI.',10), (b'.MILLI.',1)]
                         if b'SI_UNIT(' + key + b',.METRE.)' in unit]
            for item in items:
                scales[item] = scale

    def vector(index, kind):
        value = entities[index]
        checked(value.startswith(kind + b'('))
        xyz = value.rsplit(b'(',1)[1].split(b')')[0].split(b',')
        checked(len(xyz) == 3)
        return np.array([float(x) for x in xyz])

    @lru_cache(maxsize=256)
    def vertices(item):
        # Follow topology only. Surface origins and spline controls may
        # lie far outside the trimmed faces.
        points = []
        level = {item}
        for kinds in ((b'MANIFOLD_SOLID_BREP',), (b'CLOSED_SHELL',), (b'ADVANCED_FACE',),
                      (b'FACE_BOUND', b'FACE_OUTER_BOUND'), (b'EDGE_LOOP',),
                      (b'ORIENTED_EDGE',), (b'EDGE_CURVE',), (b'VERTEX_POINT',)):
            children = set()
            for index in level:
                value = entities[index]
                kind = value.partition(b'(')[0]
                checked(kind in kinds)
                ids = refs(value)
                if kind == b'ADVANCED_FACE':
                    ids = ids[:-1]
                elif kind == b'EDGE_CURVE':
                    a,b,curve = ids
                    circle = entities[curve]
                    if a == b and circle.startswith(b'CIRCLE('):
                        frame, = refs(circle)
                        center, normal, axis = refs(entities[frame])
                        x = vector(axis, b'DIRECTION')
                        y = np.cross(vector(normal, b'DIRECTION'), x)
                        radius = float(circle.rsplit(b',',1)[1][:-1])
                        t = np.linspace(0, 2*np.pi, 32, endpoint=False)
                        points.extend(vector(center, b'CARTESIAN_POINT') + radius *
                                      np.stack([np.cos(t), np.sin(t)], axis=1) @ [x,y])
                    ids = [a,b]
                checked(ids)
                children.update(ids)
            level = children
        points.extend(vector(i, b'CARTESIAN_POINT') for i in level)
        return np.asarray(points)*scales[item]

    names = feature['body_names']
    remaining = set(range(len(names))) - set(feature.get('skip', []))
    result = []
    def visit(node, parent):
        matrix = np.asarray(node['transform'], dtype=float) @ parent
        checked(matrix.shape == (4,4) and np.isfinite(matrix).all())
        for i, item in zip(node.get('bodies', []), node.get('items', []), strict=True):
            if i in remaining:
                name = names[i]
                points = vertices(item) @ matrix[:3,:3] + matrix[3,:3]
                result.append((components[name], name, points))
                remaining.remove(i)
        for child in node.get('children', []):
            visit(child, matrix)

    for node in feature['components']:
        visit(node, np.eye(4))
    checked(result and not remaining)
    return result
