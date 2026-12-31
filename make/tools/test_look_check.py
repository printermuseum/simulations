"""Write tiny SolidCraft documents and exercise the public command on each pair."""
import contextlib
import importlib.machinery
import importlib.util
import hashlib
import copy
import io
import json
from pathlib import Path
import struct
import sys
from unittest.mock import patch
import zipfile

loader = importlib.machinery.SourceFileLoader('look', str(Path(__file__).with_name('look-check')))
look = importlib.util.module_from_spec(importlib.util.spec_from_loader('look', loader))
loader.exec_module(look)


def box(name, corner, size):
    return dict(type='box', body_names=[name], corner=corner, length=str(size[0]),
                width=str(size[1]), height=str(size[2]), operation='new_body')


def wire(name, base, length, radius=1, axis=(1,0,0)):
    return dict(type='cylinder', body_names=[name], base=base, axis=axis,
                height=str(length), radius=str(radius), operation='new_body')


def pair(kind, bad):
    d = dict(format='solidcraft/103', units='mm', name=kind, params=[], components=[],
             occurrences=[], features=[], next_id=100, next_component_color_index=0, links={})
    features = d['features']
    if kind in ('guide', 'end'):
        anchors = [dict(component=0, occurrence=[], point=[x,0,0], direction=[1,0,0])
                   for x in (0, 40)]
        d['cable_routes'] = [dict(anchors=anchors, id=90, name='Motor lead', od=2, lengths=[46])]
        features.append(dict(type='cable_body', route=90, body_names=['Motor lead']))
        if kind != 'guide' or not bad:
            d['visibility'] = dict(hidden_routes=[90])
        if kind != 'end' or not bad:
            features.extend([box('Plug', [-4,-2,-2], [4,4,4]), box('Motor', [40,-2,-2], [6,4,4])])
    elif kind == 'board':
        features.append(box('Driver PCB', [0,0,0], [40,30,1.6]))
        if not bad:
            features.extend([box('Chip', [12,12,1.6], [6,6,2]), box('Copper', [5,5,-.1], [15,2,.1])])
    elif kind == 'sleeve':
        features.append(wire('Cable sleeve', [0,0,0], 40, 3))
        if not bad:
            features.append(wire('Red wire', [0,0,0], 40))
    elif kind == 'bend':
        features.extend([wire('Wire 1', [0,0,0], 20),
                         wire('Wire 2', [20,0,0], 20, axis=(0,1,0) if bad else (1,0,0)),
                         box('Socket', [-2,-2,-2], [2,4,4]),
                         box('Terminal', [18,20,-2] if bad else [40,-2,-2], [4,4,4])])
    else:
        height = (80 if kind == 'outside' else 30) if bad else 5
        length = 40 if kind == 'outside' else 160
        features.extend([box('Frame', [0,-10,0], [180,20,3]),
                         wire('Motor wire', [0,0,height], length, .5 if kind == 'strand' else 1),
                         box('Plug', [-4,-2,height-2], [4,4,4]),
                         box('Socket', [length,-2,height-2], [4,4,4])])
    for i, feature in enumerate(features, 1):
        feature.update(id=i, suppressed=False, name=feature['body_names'][0])
    return d


def check(directory, kind, bad, *options):
    folder = directory / (kind + ('-bad' if bad else '-good'))
    folder.mkdir(parents=True, exist_ok=True)
    model = folder / 'test.sc'
    with zipfile.ZipFile(model, 'w') as z:
        z.writestr('container.json', '{"format":"solidcraft-container/1"}')
        z.writestr('document.json', json.dumps(pair(kind, bad)))
    output = folder / 'result.json'
    with patch.object(sys, 'argv', ['look-check', str(model), '--pictures', str(folder),
                                    '--json-out', str(output), *options]), contextlib.redirect_stdout(io.StringIO()):
        status = look.main()
    result = json.loads(output.read_text())
    findings = result['findings']
    expected = bad and not options
    assert status == int(expected), (kind, result)
    count = 2 if kind in ('board', 'end') else 1
    assert [item['kind'] for item in findings] == ([kind]*count if expected else []), result
    if expected and count == 2:
        assert [item['side'] for item in findings] == (['front','back'] if kind == 'board' else ['start','end'])
    assert all(Path(item['picture']).is_file() for item in findings)
    if options:
        assert result['allowed'][0]['reason'] == 'supported by tension'


def route_designs(directory):
    # These variations are also saved for independent eval in SolidCraft.
    for form in ('ribbon', 'fixed', 'sliding'):
        d = pair('guide', True)
        route = d['cable_routes'][0]
        if form == 'sliding':
            route['anchors'].insert(1, dict(component=0, occurrence=[], point=[20,5,0], slides=True))
            route['lengths'] = [23,23]
        else:
            del route['lengths']
            for a in route['anchors']:
                del a['direction']
            if form == 'ribbon':
                del route['od']
                route['anchors'][0]['normal'] = [0,0,1]
                route['section'] = dict(kind='ribbon', width=4, thickness=.5)
            else:
                route['anchors'].insert(1, dict(component=0, occurrence=[], point=[20,5,0],
                                                round=True, radius=3))
                d['features'][0]['corner_radius'] = 3
        path = directory / (form + '.sc')
        with zipfile.ZipFile(path, 'w') as archive:
            archive.writestr('container.json', '{"format":"solidcraft-container/1"}')
            archive.writestr('document.json', json.dumps(d))
        model = look.read_model(path)
        findings, _, coverage = look.inspect(model)
        assert not coverage['missing'], coverage
        assert coverage['live_cables'] == ['Motor lead']
        assert [item['kind'] for item, _ in findings] == ['guide']
        assert model[1][0][0].radius == (2 if form == 'ribbon' else 1)
        print(form, 'passed')


def parse(document):
    # Exercise malformed or future records without writing invalid designs.
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w') as archive:
        archive.writestr('document.json', json.dumps(document))
    return look.read_model(stream)


def reader_tests():
    # A new section type prevents measuring a wire, but its guide is still visible.
    d = pair('guide', True)
    d['cable_routes'][0]['section'] = {'kind': 'unknown'}
    findings, _, coverage = look.inspect(parse(d))
    assert coverage['missing']['route.section.unknown'] == ['Motor lead']
    assert coverage['wire_pieces'] == 0 and findings[0][0]['kind'] == 'guide'

    # A long core must be found between distant end cells, including negative coordinates.
    d = pair('sleeve', True)
    d['features'][0]['base'] = [-20,0,0]
    d['features'].append(dict(wire('Core', [-40,0,0], 80), id=2))
    assert not any(item['kind'] == 'sleeve' for item, _ in look.inspect(parse(d))[0])

    # The metal tab of a transistor carries the board's name but is no board.
    for name, bare in (('RAMPS', True), ('RAMPS Q2 tab 1', False), ('Heat sink of driver X', False)):
        d = pair('board', True)
        d['features'][0]['body_names'] = [name]
        assert any(item['kind'] == 'board' for item, _ in look.inspect(parse(d))[0]) is bare, name

    # Its back may be excused only inside a housing that covers it; the front never.
    d = pair('board', True)
    name = next(i['part'] for i, _ in look.inspect(parse(d))[0] if i['kind'] == 'board')
    say = {name: 'x', name + ' back': 'faces the wall of its box'}
    assert not look.inspect(parse(d), say)[1], 'excused without a housing'
    shapes, routes, skipped = parse(d)
    board = next(s for s in shapes if s.name == name)
    housing = copy.copy(board)
    housing.name, housing.normal, housing.low, housing.high = 'Rear housing', None, board.low - 5, board.high + 5
    left, allowed, _ = look.inspect((shapes + [housing], routes, skipped), say)
    assert [i['side'] for i in allowed] == ['back'] and 'front' in [i.get('side') for i, _ in left]

    # A non-flat substrate is unmeasurable even when its bounding box is known.
    d = pair('board', True)
    d['features'][0]['height'] = '8'
    assert 'board faces' in look.inspect(parse(d))[2]['missing']
    for kind in ('wire', 'sleeve', 'sweep'):
        d = pair('guide', False)
        d['features'].append(dict(id=8, type=kind, name='Test wire', diameter=2,
                                  path=[[0,0,0], [15,2,0], [40,0,0]]))
        model = parse(d)
        assert look.inspect(model)[2]['wire_pieces'] == 2
        assert model[0][-1].points[1].tolist() == [15,2,0]
    d = pair('guide', True)
    d['features'].extend([dict(type='unknown', id=10), dict(type='sweep', id=11, name='Power wire'),
                          dict(type='box', id=12, body_names=['Motor board'])])
    d['features'][1]['extra'] = 42
    d['cable_routes'].append(dict(id=91, name='Bad route', anchors=[{}, {}]))
    d['cable_routes'][0]['future'] = 1
    d['appearances'] = dict(bodies={'Wire 12V 1': {}})
    d['visibility'] = dict(hidden_bodies=['X NC wire bend 1'])
    model = parse(d)
    findings, _, coverage = look.inspect(model)
    assert coverage['visible_guides'] == 1 and findings[0][0]['kind'] == 'guide'
    for label in ('unknown', 'sweep.path', 'box.length', 'route.point', 'box.extra', 'route.future',
                  'wire names in appearance only', 'wire names in hidden only'):
        assert coverage['skipped'][label] == 1, coverage
    assert coverage['missing']['box.length'] == ['Motor board']
    for source in ('hidden', 'appearance'):
        d = pair('guide', False)
        if source == 'hidden':
            d['visibility']['hidden_bodies'] = ['Y NC wire 1']
        else:
            d['appearances'] = dict(bodies={'Wire Y 1': {}})
        with patch.object(look, 'read_model', return_value=parse(d)), \
                patch.object(sys, 'argv', ['look-check', 'partial.sc']), \
                contextlib.redirect_stdout(io.StringIO()) as output:
            assert look.main() == 3
            assert 'coverage incomplete' in output.getvalue() and 'not covered:' in output.getvalue()
    d = pair('guide', True)
    route = d['cable_routes'][0]
    d['cable_routes'] = [dict(route, id=90+i, name=f'Motor lead {i}') for i in range(13)]
    findings, _, coverage = look.inspect(parse(d))
    assert coverage['visible_guides'] == len(findings[0][0]['members']) == 13
    assert len(findings) == 1
    print('wire, sleeve, sweep, unknown records, partial coverage and grouping passed')


def substrate_tests():
    d = pair('board', True)
    d['features'] = [dict(box('Stepper driver carrier', [0,0,0], [15,20,1.6]), id=1),
                     dict(box('Header pins', [1,2,1.6], [1,15,5]), id=2),
                     dict(box('Chip', [5,6,1.6], [5,5,2]), id=3)]
    findings, _, coverage = look.inspect(parse(d))
    assert coverage['boards'] == 1 and [i['side'] for i,_ in findings] == ['back']
    d['features'].append(dict(box('Copper', [3,4,-.1], [6,2,.1]), id=4))
    assert not look.inspect(parse(d))[0]
    d['features'] = [dict(box('AT90USB1286 controller', [0,0,0], [20,20,1.55]), id=1),
                     dict(box('MCU lead', [1,2,-.16], [1,1,.85]), id=2),
                     dict(box('Chip', [21,0,1.55], [5,5,2]), id=3)]
    findings, _, coverage = look.inspect(parse(d))
    assert not findings and coverage['boards'] == 0
    for width, expected in [(25,0), (25.1,1)]:
        d['features'] = [dict(box('Controller', [0,0,0], [40,width,1.6]), id=1)]
        assert look.inspect(parse(d))[2]['boards'] == expected
    print('controller chip, driver carrier and 25 mm boundary passed')


def pipe_tests():
    d = pair('board', True)
    sketch = dict(points=[dict(pos=p) for p in [[0,0],[0,-10],[1,0],[0,1]]],
                  curves=[dict(id='a1', type='arc', a=2, b=3, c=0),
                          dict(id='l1', type='line', a=1, b=2)])
    plane = dict(origin=[10,20,30], x_dir=[0,1,0], y_dir=[0,0,1])
    pipe = dict(id=2, type='pipe', path_sketch=1, path=['l1','a1'],
                diameter='1.5 mm', body_names=['Y yellow 1'])
    d['features'] = [dict(id=1, type='sketch', plane=dict(plane=plane), sketch=sketch), pipe,
                     dict(box('Plug', [9,19,19], [2,2,1]), id=3),
                     dict(box('Motor', [9,19,31], [2,2,1]), id=4)]
    model = parse(d)
    line, arc = model[0][:2]
    assert line.points.tolist() == [[10,20,20],[10,21,30]]
    assert arc.points[[0,-1]].tolist() == [[10,21,30],[10,20,31]]
    assert arc.bend == 1 and line.radius == arc.radius == .75
    assert [i['kind'] for i,_ in look.inspect(model)[0]] == ['bend']
    pipe['diameter'] = '0.8'
    assert not look.inspect(parse(d))[0]
    pipe['path'] = ['missing']
    assert look.inspect(parse(d))[2]['missing']['pipe.missing'] == ['Y yellow 1']
    print('pipe path selection, placement, diameter, bend and missing curve passed')


def cached_frame(height, fault=None):
    d = pair('free', True)
    d['features'] = [dict(id=1, type='import', body_names=['Frame']),
                     dict(wire('Motor wire', [0,0,height], 160), id=2)]
    matrix = [[1,0,0,0],[0,1,0,0],[0,0,1,0],[50,0,0,1]]
    d['occurrences'] = [dict(id=3, parent=0, component=4, transform=matrix)]
    d['body_offsets'] = {'Frame': matrix}
    document = json.dumps(d).encode()
    data = b'SCBREP05\x08\0\0\0vertices\x07\x02\0\0\0'
    for x,y,z in [(-100,-5,0),(60,5,4)]:
        data += (b'\x08\x02\0\0\0\x05\0\0\0point\x07\x03\0\0\0' +
                 struct.pack('<BdBdBd', 5, x, 5, y, 5, z) +
                 b'\x09\0\0\0tolerance\x05' + struct.pack('<d', .01))
    if fault == 'tag':
        data = data.replace(b'point', b'other')
    if fault == 'nan':
        data = data.replace(struct.pack('<d', 60), struct.pack('<d', float('nan')))
    cache = dict(format='solidcraft-model-cache/10', slices=[[0,len(data)]], bodies=[[0]],
                 document=hashlib.sha256(document).hexdigest(), payload=hashlib.sha256(data).hexdigest(),
                 model=dict(features=[dict(id=1, skipped=False, state=0)],
                            states=[dict(bodies=[[1,1]])],
                            model_bodies=[dict(feature=1),dict(feature=1, body=0, name='Frame', component=4)]))
    if fault in ('document','payload','format'):
        cache[fault] = 'unknown'
    if fault == 'slice':
        cache['slices'][0][0] = -1
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, 'w') as archive:
        archive.writestr('document.json', document)
        archive.writestr('cache/model.json', json.dumps(cache))
        archive.writestr('cache/bodies.bin', data)
    return look.inspect(look.read_model(stream))


def cache_tests():
    for height, expected in [(80,['end','end','outside','free']), (30,['end','end','free']), (4,[])]:
        findings, _, coverage = cached_frame(height)
        assert coverage['cached_parts'] == 1 and not coverage['missing']
        assert [item['kind'] for item,_ in findings] == expected
    for fault in ('document','payload','format','slice','tag','nan'):
        findings, _, coverage = cached_frame(80, fault)
        assert not findings and 'unreadable STEP cache' in coverage['missing']
        assert 'endpoints needing STEP geometry' in coverage['missing']
    print('cached supports, offsets, outside, free, ends and invalid caches passed')


def printer_tests():
    inputs = Path(__file__).resolve().parents[1] / 'inputs'
    model = look.read_model(inputs / 'round3/simple-metal-m6.sc')
    findings, _, coverage = look.inspect(model)
    assert coverage['pipe_pieces'] == 497 and coverage['wire_pieces'] == 509
    assert coverage['boards'] == 1 and not coverage['missing']
    assert sum(s.source == 'pipe' and bool(s.bend) for s in model[0]) == 275
    assert [i['kind'] for i,_ in findings] == ['bend']*5
    assert coverage['step_parts'] == 105
    base = next(s for s in model[0] if s.name == '167 PBSM Base')
    assert 320 < base.high[1]-base.low[1] < 321
    model = look.read_model(inputs / 'unseen/cr10.sc')
    findings, _, coverage = look.inspect(model)
    assert coverage['cached_parts'] == 116
    assert {i['part'] for i,_ in findings if i['kind']=='end'} == {'X motor lead','X stop lead'}
    sensor = next(s for s in model[0] if s.name == 'Nozzle thermistor')
    assert 585 < sensor.low[0] < 586 and 1.99 < sensor.high[2]-sensor.low[2] < 2.01
    print('Simple Metal embedded STEP and CR-10 cached circular edges passed')


if __name__ == '__main__':
    directory = Path(sys.argv[1]) if len(sys.argv)>1 else Path('work/out/tests')
    for kind in ('guide', 'board', 'free', 'outside', 'bend', 'strand', 'end', 'sleeve'):
        check(directory, kind, True)
        check(directory, kind, False)
        print(kind, 'bad and good passed')
    check(directory / 'exception', 'free', True, '--allow', 'Motor wire=supported by tension')
    print('named allowance passed')
    route_designs(directory)
    reader_tests()
    pipe_tests()
    substrate_tests()
    cache_tests()
    if (Path(__file__).resolve().parents[1]/'inputs/round3/simple-metal-m6.sc').exists():  # whole printers, not part of the kit
        printer_tests()
