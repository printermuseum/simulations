"""Read the saved pose of a SolidCraft design. All coordinates are in mm."""
import json
import re
import zipfile
import zlib
from collections import defaultdict
from dataclasses import dataclass
from functools import lru_cache
from itertools import product

import numpy as np

from look_cache import imported_vertices
from look_step import flattened_import

norm = np.linalg.norm
IDENTITY = np.eye(4)
CORNERS = np.array(list(product([0, 1], repeat=3)))


def number(value):
    # Only constant dimensions. Never evaluate a design expression as code.
    match = re.fullmatch(r'\(?([-+.\deE]+)(?: mm| deg)?\)?(?: / ([\d.]+))?', str(value))
    if not match:
        raise Unsupported
    result = float(match[1]) / float(match[2] or 1)
    if not np.isfinite(result):
        raise Unsupported
    return result


class Unsupported(Exception):
    pass


@dataclass(eq=False)
class Shape:
    name: str
    points: np.ndarray
    radius: float = 0
    bend: float = 0
    normal: np.ndarray | None = None
    route: bool = False
    visible: bool = True
    source: str = ""

    def __post_init__(self):
        pad = self.radius
        if len(self.points) == 2 and norm(np.diff(self.points, axis=0)):
            v = self.points[1] - self.points[0]
            pad *= np.sqrt(np.maximum(0, 1 - (v / norm(v))**2))
        self.low = self.points.min(axis=0) - pad
        self.high = self.points.max(axis=0) + pad


def plane(sketch):
    p = sketch['plane'].get('plane')
    if not p:
        raise Unsupported
    x, y = np.array(p['x_dir']), np.array(p['y_dir'])
    return np.array(p['origin']), x, y, np.cross(x, y)


def extrusion(feature, sketch):
    origin, x, y, normal = plane(sketch)
    data = sketch['sketch']
    uv = [p['pos'] for p in data['points'] if p['id'] != 'origin']
    for curve in data['curves']:
        if curve['type'] == 'circle' and not curve.get('construction'):
            center = data['points'][curve['c']]['pos']
            uv.extend(center + number(curve['r']) * np.array([[-1,-1], [1,1]]))
    extent = feature['extent']
    if not uv or 'distance' not in extent:
        raise Unsupported
    depth = number(extent['distance'])
    if extent.get('direction') == 'negative':
        depth *= -1
    face = origin + np.array(uv) @ [x, y]
    return np.vstack([face, face + depth * normal]), normal * np.sign(depth)


def arc(f, sketch):
    origin, x, y, normal = plane(sketch)
    curves = sketch['sketch']['curves']
    if len(curves) != 1 or curves[0]['type'] != 'circle':
        raise Unsupported
    u, v = sketch['sketch']['points'][curves[0]['c']]['pos']
    # The cable builders revolve an offset disk towards the sketch normal.
    if abs(v) > 1e-5 or not u or f['axis'].get('axis', 'y') != 'y':
        raise Unsupported
    angle = np.deg2rad(number(f['angle']))
    t = np.linspace(0, angle, max(5, int(abs(angle)*10)+1))[:, None]
    points = origin + u*np.cos(t)*x + abs(u)*np.sin(t)*normal
    return points, number(curves[0]['r']), abs(u)


def pipe_path(feature, sketch):
    origin, x, y, _ = plane(sketch)
    data = sketch['sketch']
    curves = {c['id']: c for c in data['curves'] if not c.get('construction')}
    path = feature['path']
    if not isinstance(path, list) or not path:
        raise Unsupported('path')

    def point(index):
        if type(index) is not int or index < 0:
            raise Unsupported('point')
        uv = np.asarray(data['points'][index]['pos'], dtype=float)
        if uv.shape != (2,) or not np.isfinite(uv).all():
            raise Unsupported('point')
        return uv

    for key in path:
        curve = curves[key]
        a, b = point(curve['a']), point(curve['b'])
        bend = 0
        if curve['type'] == 'line' and norm(a-b) > 0:
            uv = np.array([a,b])
        elif curve['type'] == 'arc':
            center = point(curve['c'])
            u, v = a-center, b-center
            bend = norm(u)
            if not bend or not np.isclose(bend, norm(v)) or norm(a-b) == 0:
                raise Unsupported('arc')
            # Sketch arcs run counterclockwise in the local plane.
            angle = np.arctan2(u[0]*v[1]-u[1]*v[0], u@v) % (2*np.pi)
            t = np.linspace(0, angle, max(5, int(angle*10)+1))[:, None]
            uv = center + np.cos(t)*u + np.sin(t)*[-u[1],u[0]]
            uv[-1] = b
        else:
            raise Unsupported('curve')
        yield points3(origin + uv @ [x,y]), bend


def boundary(brep):
    points = [v['point'] for v in brep['vertices']]
    # A whole circular rim may have just one vertex at its seam.
    for edge in brep['edges']:
        c = edge['curve']
        if c['kind'] == 'circle' and edge['vertices'][0] == edge['vertices'][1]:
            frame = c['frame']
            t = np.linspace(0, 2*np.pi, 16, endpoint=False)
            points.extend(frame['origin'] + c['radius'] * np.stack([np.cos(t), np.sin(t)], axis=1)
                          @ [frame['x_axis'], frame['y_axis']])
    return np.array(points)


# Decode each record independently. Corrupt archives and non-designs still fail.
BAD_RECORD = (Unsupported, KeyError, IndexError, ValueError, TypeError, ArithmeticError,
              AttributeError, zipfile.BadZipFile, zlib.error, EOFError)
ELECTRICAL = re.compile(r'\b(?:wires?|cables?|loom|harness|sleeve|sheath|bundle|lead|'
                        r'pcb|board|motherboard|printrboard|controller|driver|ramps|rumba)\b', re.I)
FITTING = re.compile(r'\b(?:bolt|post|clip|duct|tie|plate|bracket|bearing|screw|mount|lock|nut|'
                     r'connector|crimp|plug|socket|pin|housing|clamp|spacer|ferrule|boot)\b', re.I)
FIELDS = set("""
    id name type suppressed component operation body_names requested_body_names participants
    targets name_kept_by param_names profiles sketch axis angle convention join_profile_arcs
    join_profile_curves extent base height radius corner centred width length route corner_radius
    components file link_faces link_threads made_component records records_blob skip step step_blob
    closed_surface_models plane bodies from to transform path path_sketch points diameter od section
""".split())


def relevant(name):
    return ELECTRICAL.search(name) and not FITTING.search(name)


class Gaps(defaultdict):
    def __init__(self):
        super().__init__(int)
        self.missing = defaultdict(set)

    def skip(self, kind, name='', required=False):
        self[kind] += 1
        if required or relevant(name):
            self.missing[kind].add(name or kind)

    def fields(self, data, known, kind):
        for field in data.keys() - known:
            self[f'{kind}.{field}'] += 1


def points3(values):
    a = np.asarray(values, dtype=float)
    if a.ndim != 2 or a.shape[1] != 3 or not len(a) or not np.isfinite(a).all():
        raise Unsupported('points')
    return a


def section_radius(data):
    section = data.get('section', {})
    kind = section.get('kind', 'round')
    if kind == 'ribbon':
        width, thickness = number(section['width']), number(section['thickness'])
        if min(width, thickness) <= 0:
            raise Unsupported('ribbon')
        return width/2
    if kind not in ('round', 'circle', 'circular'):
        raise Unsupported(f'section.{kind}')
    if not any(k in data for k in ('radius', 'diameter', 'od')) and 'od' not in section:
        raise Unsupported('od')
    if 'radius' in data:
        radius = number(data['radius'])
    else:
        radius = number(section.get('od', data.get('diameter', data.get('od'))))/2
    if not 0 < radius < np.inf:
        raise Unsupported('radius')
    return radius


def read_model(path):
    with zipfile.ZipFile(path) as archive:
        document = archive.read('document.json')
        d = json.loads(document)
        if not d['format'].startswith('solidcraft/') or d['units'] != 'mm':
            raise ValueError('Expected a SolidCraft document in mm')
        skipped = Gaps()
        skipped.fields(d, set('''format units name params components occurrences features next_id
                       next_component_color_index links appearances assembly cable_routes configs
                       parts visibility materials metadata reserved_body_names body_components
                       body_offsets deleted_feature_names browser_groups user_materials'''.split()), 'document')
        vis = d.get('visibility') or {}
        if not isinstance(vis, dict):
            skipped.skip('visibility', required=True)
            vis = {}
        for key in ('hidden_routes', 'hidden_bodies', 'hidden_occurrences'):
            if not isinstance(vis.get(key, []), list):
                skipped.skip('visibility.' + key, required=True)
                vis[key] = []

        features, moves, bodies = {}, {}, {}
        components = set()
        declared = set()
        for f in d['features']:
            try:
                if f.get('suppressed'):
                    continue
                kind = f['type']
                if not isinstance(kind, str):
                    raise Unsupported('type')
                components.add(f.get('component', 0))
                features[f['id']] = f
                declared.update(n for n in (f.get('body_names') or []) if isinstance(n, str))
                if kind == 'body_transfer':
                    for b in f['bodies']:
                        moves[f['from'], b] = f
                if kind == 'cable_body':
                    bodies[f['route']] = f
                if kind in ('box', 'cylinder', 'extrude', 'revolve', 'import', 'sketch',
                            'body_transfer', 'cable_body', 'sweep', 'wire', 'sleeve', 'pipe'):
                    skipped.fields(f, FIELDS, kind)
            except BAD_RECORD as error:
                field = str(error).strip("'") if isinstance(error, KeyError) else 'record'
                kind = f.get('type', 'feature') if isinstance(f, dict) else 'feature'
                name = str(f.get('name', '')) if isinstance(f, dict) else ''
                skipped.skip(f'{kind}.{field}', name, kind == 'cable_body')
        occurrences = defaultdict(list)
        for o in d.get('occurrences') or []:
            try:
                occurrences[o['parent']].append(o)
            except BAD_RECORD:
                skipped.skip('occurrence.parent', required=True)

        placements = defaultdict(list)
        def visit(component, transform, hidden, path):
            placements[component].append((transform, hidden, path))
            for o in occurrences[component]:
                try:
                    matrix = np.asarray(o['transform'], dtype=float)
                    if o['id'] in path or matrix.shape != (4,4) or not np.isfinite(matrix).all():
                        raise Unsupported
                    visit(o['component'], matrix @ transform,
                          hidden or o['id'] in vis.get('hidden_occurrences', []), path + [o['id']])
                except BAD_RECORD:
                    skipped.skip('occurrence', str(o.get('name', '')), True)
        visit(0, IDENTITY, False, [])

        @lru_cache(maxsize=16)
        def imported(blob):
            return json.loads(archive.read(blob))['bodies']

        shapes = []
        raw = {f['id'] for f in features.values()
               if f['type'] == 'import' and not f.get('records_blob')}
        imports_loaded = False
        has_cache = 'cache/model.json' in archive.namelist()
        if raw and (has_cache or len(raw) == 1):
            try:
                placed_parts = []
                if has_cache:
                    parts = imported_vertices(archive, document, raw)
                else:
                    parts = flattened_import(archive, features[next(iter(raw))], d['body_components'])
                for component, name, vertices in parts:
                    if not placements[component]:
                        raise Unsupported('placement')
                    offset = np.asarray(d.get("body_offsets", {}).get(name, IDENTITY), dtype=float)
                    if offset.shape != (4,4) or not np.isfinite(offset).all():
                        raise Unsupported("offset")
                    for matrix, hidden, _ in placements[component]:
                        matrix = offset @ matrix
                        placed = points3(vertices @ matrix[:3,:3] + matrix[3,:3])
                        low, high = placed.min(0), placed.max(0)
                        points = low + CORNERS*(high-low)
                        normal = np.eye(3)[(high-low).argmin()]
                        visible = not hidden and name not in vis.get('hidden_bodies', [])
                        placed_parts.append(Shape(name, points, normal=normal, visible=visible,
                                                  source='cache' if has_cache else 'step'))
                shapes.extend(placed_parts)
                imports_loaded = True
            except BAD_RECORD + (RecursionError,):
                if has_cache:
                    skipped.skip('unreadable STEP cache', required=True)

        for f in features.values():
            if imports_loaded and f['id'] in raw:
                continue
            kind = f['type']
            if f.get('operation') == 'cut' or kind in ('body_transfer', 'cable_body', 'sketch', 'thread'):
                continue
            if kind in ('move', 'remove'):
                skipped[kind] += 1
                continue
            names = f.get('body_names') or f.get('participants') or f.get('targets') or []
            if not isinstance(names, list) or not all(isinstance(n, str) for n in names):
                skipped.skip(f'{kind}.body_names', str(f.get('name', '')))
                continue
            for i, name in enumerate(names or [str(f.get('name', kind))]):
                r = bend = 0
                normal = None
                segments = None
                try:
                    if kind == 'box':
                        size = np.array([number(f[k]) for k in ('length','width','height')])
                        points = f['corner'] + (CORNERS - .5*f.get('centred', False))*size
                        normal = np.eye(3)[size.argmin()]
                    elif kind == 'cylinder':
                        a = np.array(f['base'])
                        points = np.array([a, a + number(f['height'])*np.array(f['axis'])])
                        r = number(f['radius'])
                    elif kind in ('wire', 'sweep', 'sleeve'):
                        points = points3(f['points'] if 'points' in f else f['path'])
                        if len(points) < 2:
                            raise Unsupported('path')
                        r = section_radius(f)
                    elif kind == 'pipe':
                        r = section_radius(f)
                        segments = list(pipe_path(f, features[f['path_sketch']]))
                    elif kind == 'extrude':
                        points, normal = extrusion(f, features[f['sketch']])
                    elif kind == 'revolve':
                        points, r, bend = arc(f, features[f['sketch']])
                    elif kind == 'import' and f.get('records_blob'):
                        brep = imported(f['records_blob'])[i]['brep']
                        points = points3(boundary(brep))
                        normal = np.eye(3)[np.ptp(points, axis=0).argmin()]
                        rims = [e['curve'] for e in brep['edges'] if e['curve']['kind'] == 'circle'
                                and e['vertices'][0] == e['vertices'][1]]
                        if relevant(name) and len(rims) == 2 and len(brep['vertices']) == 2:
                            points = points3([c['frame']['origin'] for c in rims])
                            r = number(rims[0]['radius'])
                            normal = None
                    else:
                        raise Unsupported
                    if not 0 <= r < np.inf:
                        raise Unsupported('radius')
                    component = f.get('component', 0)
                    move = moves.get((component, name))
                    if move:
                        component = move['to']
                    if not placements[component]:
                        raise Unsupported('placement')
                    for matrix, hidden, _ in placements[component]:
                        if move:
                            matrix = np.asarray(move['transform']) @ matrix
                        visible = not hidden and name not in vis.get('hidden_bodies', [])
                        for pts, bend_radius in segments or [(points, bend)]:
                            placed = points3(points3(pts) @ matrix[:3,:3] + matrix[3,:3])
                            shapes.append(Shape(name, placed, r, bend_radius,
                                                None if normal is None else normal @ matrix[:3,:3],
                                                visible=visible, source=kind))
                except BAD_RECORD as error:
                    label = kind
                    if isinstance(error, (KeyError, Unsupported)) and str(error):
                        label += '.' + str(error).strip("'")
                    skipped.skip(label, name, bool(re.search(r'wire|cable|sleeve|board|route|pipe', kind, re.I)))

        routes = []
        route_list = d.get('cable_routes', [])
        if not isinstance(route_list, list):
            skipped.skip('cable_routes', required=True)
            route_list = []
        for route in route_list:
            name = str(route.get('name', 'route')) if isinstance(route, dict) else 'route'
            try:
                skipped.fields(route, {'name','id','anchors','lengths','od','section','diameter','radius'}, 'route')
                if 'section' in route:
                    skipped.fields(route['section'], {'kind','od','width','thickness'}, 'section')
                pts = []
                for anchor in route['anchors']:
                    skipped.fields(anchor, {'component','occurrence','point','direction','sources',
                                            'round','radius','slides','normal'}, 'anchor')
                    components.add(anchor.get('component', 0))
                    path = anchor.get('occurrence', [])
                    matrix = next((m for m, _, p in placements[anchor.get('component', 0)]
                                   if p == path), None)
                    if matrix is None:
                        raise Unsupported('placement')
                    pts.append(anchor['point'] @ matrix[:3,:3] + matrix[3,:3])
                points = points3(pts)
                if len(points) < 2:
                    raise Unsupported('anchors')
                shown = route['id'] not in vis.get('hidden_routes', [])
                body = bodies.pop(route['id'], None)
                try:
                    lengths = [number(x) for x in route.get('lengths', [])]
                    if lengths and (len(lengths) != len(points)-1 or min(lengths) <= 0):
                        raise Unsupported('lengths')
                    r = section_radius(route)
                except BAD_RECORD as error:
                    # Visibility still applies even if the cross section is unfamiliar.
                    field = str(error).strip("'") if isinstance(error, (KeyError, Unsupported)) else ''
                    skipped.skip('route.' + (field or 'dimensions'), name, True)
                    r, lengths = 0, []
                shape = Shape(name, points, r, route=True, source='cable_body' if body else 'route')
                routes.append((shape, dict(route, lengths=lengths), shown))
                declared.add(name)
            except BAD_RECORD as error:
                field = str(error).strip("'") if isinstance(error, (KeyError, Unsupported)) else 'geometry'
                skipped.skip('route.' + (field or 'geometry'), name, True)
        for body in bodies.values():
            skipped.skip('cable_body.route', str(body.get('name', '')), True)

        # A partial export can retain paint and visibility even after losing its features.
        appearances = d.get('appearances') or {}
        if not isinstance(appearances, dict):
            skipped.skip('appearances')
            appearances = {}
        for source, names in [('appearance', appearances.get('bodies', {})),
                              ('hidden', vis.get('hidden_bodies', []))]:
            if not isinstance(names, (list, dict)):
                skipped.skip(source, required=True)
                continue
            for name in sorted({n for n in names if isinstance(n, str)} - declared):
                if relevant(name):
                    tag = 'wire' if re.search(r'\bwires?\b', name, re.I) else 'part'
                    skipped.skip(f'{tag} names in {source} only', name)
        for c in d.get('components') or []:
            if not isinstance(c, dict) or not isinstance(c.get('id'), (str,int)):
                skipped.skip('component.id', required=True)
            elif relevant(str(c.get('name', ''))) and c['id'] not in components and not occurrences[c['id']]:
                skipped.skip('component without features', str(c['name']))
        return shapes, routes, skipped
