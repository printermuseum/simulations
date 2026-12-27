"""Read vertices and circular edge samples from saved SCBREP05 bodies."""
import hashlib
import json
import re
import struct

import numpy as np


def checked(condition):
    if not condition:
        raise ValueError('unsupported or inconsistent model cache')


def entry(archive, name, limit):
    info = archive.getinfo(name)
    checked(0 < info.file_size <= limit)
    data = archive.read(info)
    checked(len(data) == info.file_size)
    return data


def at(table, index):
    checked(type(index) is int and 0 <= index < len(table))
    return table[index]


# Version 5 ends with a counted array of {point: [x,y,z], tolerance: t}.
# Check all type tags and the exact byte count before interpreting any floats.
VERTICES = b'\x08\0\0\0vertices\x07'
POINT = b'\x08\x02\0\0\0\x05\0\0\0point\x07\x03\0\0\0\x05'
TOL = b'\x09\0\0\0tolerance\x05'
ROW = np.dtype([('point', 'S20'), ('x', '<f8'), ('ty', 'u1'), ('y', '<f8'),
                ('tz', 'u1'), ('z', '<f8'), ('tol', 'S14'), ('t', '<f8')])


# Circular rims can have only a seam vertex. The edge stores a series
# of rational quadratic arcs, with a common endpoint between neighbours.
POLE = rb'\x07\x04\0\0\0(?:\x05.{8}){4}'
CIRCLE = re.compile(rb'circle\x06\0\0\0radius\x05.{8}\x08\0\0\0interval'
                    rb'\x07\x02\0\0\0(?:\x05.{8}){2}\x05\0\0\0nurbs'
                    rb'\x08\x03\0\0\0\x0b\0\0\0homogeneous\x07([\x03\x05\x07\x09])\0\0\0'
                    rb'((?:' + POLE + rb'){3,9})\x04\0\0\0kind\x06\x0f\0\0\0rational_spline', re.S)


def arc_samples(data, start, end):
    groups = {}
    for index, match in enumerate(CIRCLE.finditer(data, start, end)):
        checked(index < 100_000)
        count = match[1][0]
        checked(len(match[2]) == 41*count)
        groups.setdefault(count, []).append(match[2])
    for count, rows in groups.items():
        poles = np.ndarray((len(rows),count,4), '<f8', b''.join(rows), offset=6,
                           strides=(41*count,41,9))
        checked(np.isfinite(poles).all() and (poles[:,:,3] > 0).all())
        arcs = np.stack([poles[:,0:-2:2], poles[:,1::2], poles[:,2::2]], axis=2)
        t = np.linspace(0,1,9)
        samples = np.stack([(1-t)**2, 2*t*(1-t), t*t], axis=1) @ arcs
        yield (samples[...,:3]/samples[...,3:]).reshape(-1,3)


def vertices(data, span):
    start, length = span
    checked(type(start) is int and type(length) is int and
            0 <= start < start + length <= len(data))
    end = start + length
    checked(data.startswith(b'SCBREP05', start, end))
    pos = data.rfind(VERTICES, start, end)
    checked(pos >= start)
    pos += len(VERTICES)
    checked(pos + 4 <= end)
    count, = struct.unpack_from('<I', data, pos)
    checked(0 < count <= 500_000 and pos + 4 + count * ROW.itemsize == end)
    rows = np.frombuffer(data, ROW, count, pos + 4)
    checked(np.all((rows['point'] == POINT) & (rows['tol'] == TOL) &
                   (rows['ty'] == 5) & (rows['tz'] == 5)))
    xyz = np.column_stack([rows[k] for k in 'xyz'])
    checked(np.isfinite(xyz).all() and np.isfinite(rows['t']).all())
    return np.vstack([xyz, *arc_samples(data, start, pos)])


def imported_vertices(archive, document, imports):
    """Return local points of active imports only. Reject the whole set on error."""
    cache = json.loads(entry(archive, 'cache/model.json', 64 << 20))
    checked(cache['format'] == 'solidcraft-model-cache/10' and
            cache['document'] == hashlib.sha256(document).hexdigest())
    data = entry(archive, 'cache/bodies.bin', 256 << 20)
    checked(cache['payload'] == hashlib.sha256(data).hexdigest())
    # Slices partition the payload. Reject overlapping or repeated byte
    # ranges before any variable-sized arrays are allocated.
    offset = 0
    for start, length in cache['slices']:
        checked(type(start) is int and type(length) is int and start == offset and length > 0)
        offset += length
    checked(offset == len(data))
    model = cache['model']
    state = at(model['states'], model['features'][-1]['state'])
    records = model['model_bodies']
    checked(imports <= {f['id'] for f in model['features'] if not f['skipped']})
    checked(imports <= {body['feature'] for body in records})
    # The last state lists runs of (first index, count), excluding old revisions.
    seen = set()
    result = []
    spans = {}
    for first, count in state['bodies']:
        checked(type(first) is int and type(count) is int and
                0 <= first < first + count <= len(records))
        for index in range(first, first + count):
            checked(index not in seen)
            seen.add(index)
            body = records[index]
            if body['feature'] not in imports:
                continue
            ref = at(cache['bodies'], body['body'])
            # Shared bodies also carry a share index and a transform. Only
            # identity sharing is understood. Placement follows the occurrence.
            checked(len(ref) == 1 or (len(ref) == 3 and ref[2] == np.eye(4).ravel().tolist()))
            span = at(cache['slices'], ref[0])
            if ref[0] not in spans:
                spans[ref[0]] = vertices(data, span)
            points = spans[ref[0]]
            checked(isinstance(body['name'], str))
            result.append((body['component'], body['name'], points))
    checked(result)
    return result
