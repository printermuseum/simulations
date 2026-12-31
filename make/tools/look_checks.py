"""Spatial checks on the saved model. Distances and thresholds are in mm."""
import re
from collections import Counter, defaultdict
from itertools import product

import numpy as np
from look_geometry import norm, relevant

BOARD = re.compile(r'\b(?:motherboard|controller|driver|board|pcb|arduino|printrboard|ramps|rumba|stepstick)\b', re.I)
DETAIL = re.compile(r'\b(?:foil|silk\w*|legend|print\w*|text|letter\w*|label|copper|trace\w*|pad\w*|'
                    r'chip\w*|MCU|IC\d*|AT\d+\w*|ATmega\w*|processor|driver \d+|solder|resistor|capacitor|ferrite|reservoir)\b', re.I)
COMPONENT = re.compile(r'\b(?:pins?|headers?|chip\w*|MCU|IC\d*|AT\d+\w*|ATmega\w*|processor|'
                       r'resistor|capacitor|ferrite|diode|LED|socket|connector)\b', re.I)
SLEEVE = re.compile(r'\b(?:sleeve|sheath|hose|harness wrap|conduit)\b', re.I)
WIRE = re.compile(r'\b(?:wires?|strand|lead|loom|bundle|cable|harness|core|signal|pigtail|pair|jumper|'
                  r'trunk|tail|feed|IDC|return|crossover|extension|red|black|blue|green|yellow|supply)\b', re.I)
HARDWARE = re.compile(r'\b(?:bearing|shaft|nut|screw|bolt|tie|clamp|standoff|pin|post|button|'
                      r'spacer|idler|bush\w*|lock|pivot|bracket|solder|crimp|stud|plunger)\b', re.I)
SUPPORT = re.compile(r'\b(?:frame|panel|rail|wall|plate|clip|tie|channel|mount|base|extrusion|'
                     r'bulkhead|front|back|right|left|shelf|carriage)\b', re.I)


def root(name):
    return re.sub(r' (?:bend )?\d+$', '', name)


def distance(points, lo, hi):
    return norm(np.maximum(0, np.maximum(lo-points, points-hi)), axis=-1)


def line_distance(p, shape):
    a, v = shape.points[:-1], np.diff(shape.points, axis=0)
    t = np.clip(((p-a)*v).sum(1) / np.maximum(1e-12, (v*v).sum(1)), 0, 1)
    return norm(p-a-v*t[:, None], axis=1).min()


class WireGrid:
    """Index endpoints and sampled paths separately. Exact tests follow each lookup."""
    size = 16

    def __init__(self, wires):
        self.ends = defaultdict(set)
        self.paths = defaultdict(set)
        self.radius = max((w.radius for w in wires), default=0)
        for i, wire in enumerate(wires):
            for p in wire.points[[0, -1]]:
                self.ends[tuple(np.floor(p/self.size))].add(i)
            for a, b in zip(wire.points, wire.points[1:]):
                # At most one cell between samples along any axis.
                n = int(max(abs(b-a))/self.size)+1
                for p in np.linspace(a,b,n+1):
                    self.paths[tuple(np.floor(p/self.size))].add(wire)

    def near(self, p, radius, endpoints=False):
        table = self.ends if endpoints else self.paths
        pad = radius if endpoints else radius + self.size/2
        low = np.floor((p-pad)/self.size).astype(int)
        high = np.floor((p+pad)/self.size).astype(int)
        hits = set()
        for key in product(*(range(a,b+1) for a,b in zip(low,high))):
            hits.update(table.get(key, ()))
        return hits


def bundle(name):
    name = re.sub(r' (?:on the |at the |behind the ).*$', '', name)
    name = name.split(',')[0]
    name = re.sub(r'\b(?:black|red|green|blue|yellow|white|brown)\b', '', name, flags=re.I)
    return re.sub(r'(?:[, ]+(?:bend |leg )?\d+|[, ])+$', '', name).strip() or name


def grouped(findings):
    counts = Counter(item['kind'] for item, _ in findings)
    groups = {}
    for item, shape in findings:
        kind = item['kind']
        if counts[kind] <= 12:
            yield item, shape
            continue
        key = (kind, bundle(item['part']))
        if key not in groups:
            groups[key] = (dict(item, members=[]), shape)
        groups[key][0]['members'].append(item)
    for (_, name), (item, shape) in groups.items():
        count = len(item['members'])
        if count > 1:
            item['problem'] = f"{name} ({count}): {item['problem']}"
        else:
            del item['members']
        yield item, shape


def board_faces(board, solids, report):
    """Return True for a checked board, False for unknown geometry, None for a non-board."""
    # Sample each broad face independently. A neighbouring panel can hide a face.
    axis = abs(board.normal).argmax()
    uv = [i for i in range(3) if i != axis]
    size = board.high - board.low
    if not (.35 <= size[axis] <= 3.5 and min(size[uv]) >= 10):
        return False
    if min(size[uv]) <= 25:
        # Small carriers need physical evidence. A label or a copper trace
        # alone cannot distinguish a controller package from a substrate.
        for part in solids:
            if part is board or not part.visible or not COMPONENT.search(part.name):
                continue
            middle = (part.low[uv] + part.high[uv])/2
            if np.any(middle < board.low[uv]) or np.any(middle > board.high[uv]):
                continue
            gap = max(part.low[axis]-board.high[axis], board.low[axis]-part.high[axis])
            if -.25 <= gap <= .6 and part.high[axis] > part.low[axis]:
                break
        else:
            return None
    for side, sign in [('front', np.sign(board.normal[axis])), ('back', -np.sign(board.normal[axis]))]:
        center = (board.high + board.low)/2
        center[axis] += sign * size[axis]/2
        grid = center + np.zeros((49, 3))
        grid[:, uv] += np.array(list(product(np.linspace(-.43, .43, 7), repeat=2))) * size[uv]
        open_cells = np.ones(len(grid), bool)
        for part in solids:
            if part is board or not part.visible:
                continue
            near = (part.low if sign > 0 else part.high)[axis]
            gap = (near - center[axis])*sign
            if gap < -.25 or gap > 12:
                continue
            mid = (part.low + part.high)/2
            if gap <= .6 and DETAIL.search(part.name) and np.all(abs(mid[uv]-center[uv]) <= size[uv]/2):
                break
            open_cells &= ~np.all((grid[:,uv] >= part.low[uv]) & (grid[:,uv] <= part.high[uv]), axis=1)
        else:
            if open_cells.mean() > .25:
                # A housing round the board whose outside is close behind this face: nobody can look at it.
                covered = side == 'back' and any(
                    np.all(p.low[uv] <= board.low[uv]) and np.all(p.high[uv] >= board.high[uv]) and
                    p.low[axis] < center[axis] < p.high[axis] and
                    0 < ((p.high if sign > 0 else p.low)[axis]-center[axis])*sign <= 25
                    for p in solids if p is not board and p.visible)
                report('board', board, center, f'{side} face looks bare', side, **({'covered': True} if covered else {}))
    return True


def inspect(model, allowances=None):
    shapes, routes, skipped = model
    findings, allowed = [], []
    allowances = allowances or {}

    def report(kind, part, point, why, side=None, **extra):
        item = dict(kind=kind, part=part.name, mm=np.round(point, 3).tolist(), problem=why, **extra)
        if side:
            item['side'] = side
        reason = allowances.get(part.name)
        if kind == 'board' and extra.get('covered'):
            reason = allowances.get(part.name + ' back')
        if reason and (kind in ('free', 'outside', 'bend', 'strand') or extra.get('covered')):
            allowed.append(dict(item, reason=reason))
        else:
            findings.append((item, part))

    rounded = {root(s.name) for s in shapes if s.bend}
    wires, solids = [], []
    for s in shapes:
        if s.source in ("wire", "sleeve", "pipe") or (s.radius and not HARDWARE.search(s.name) and
                (WIRE.search(s.name) or SLEEVE.search(s.name) or root(s.name) in rounded) and
                not re.search(r'lead sleeve|power supply', s.name, re.I)):
            wires.append(s)
        else:
            solids.append(s)
    for s in solids:
        if re.search(r'\b(?:wire|cable|loom|sleeve)\b', s.name, re.I) and not s.radius:
            if relevant(s.name) and not (SLEEVE.search(s.name) and max(s.high-s.low) < 12):
                skipped.skip('no wire path', s.name)
    boards = 0
    for b in solids:
        if not b.visible or not BOARD.search(b.name) or re.search(
                r'heater|mounting|bracket|cover|tray|cage|plate|foil|silk|MCU|key|header|socket|'
                r'connector|terminal|input|output|chip|heat ?sink|\btabs?\b', b.name, re.I):
            continue
        substrate = b.normal is not None and board_faces(b, solids, report)
        if substrate is None:
            continue
        if substrate:
            boards += 1
        elif relevant(b.name) and re.search(r'\b(?:pcb|board|motherboard|printrboard)$', b.name, re.I):
            skipped.skip('board faces', b.name)

    lengths = {s: data['lengths'] for s, data, _ in routes}
    for s, _, shown in routes:
        if shown:
            report('guide', s, s.points[0], 'orange route guide is visible')
        if s.radius and not re.search(r'\b(?:belt|grommet)\b', s.name, re.I):
            wires.append(s)

    lo = np.array([s.low for s in solids]).reshape(-1,3)
    hi = np.array([s.high for s in solids]).reshape(-1,3)
    support = [i for i, s in enumerate(solids) if SUPPORT.search(s.name) or max(s.high-s.low) >= 75]
    # Without the assembly STEP geometry a smaller part can look like the entire frame.
    frame_known = not any(k == 'import' or k.startswith('import.') for k in skipped)
    if wires and not frame_known:
        skipped.skip('frame and wire support checks need STEP geometry', required=True)
    if support and frame_known:
        frame_low, frame_high = lo[support].min(0), hi[support].max(0)
    ends = np.array([w.points[[0,-1]] for w in wires])
    radii = np.array([w.radius for w in wires])
    grid = WireGrid(wires)
    sleeves = defaultdict(list)
    for i, w in enumerate(wires):
        sleeve = w.source == "sleeve" or SLEEVE.search(w.name)
        for j, label in [(0, 'start'), (1, 'end')]:
            p = ends[i,j]
            # A real continuation can be a lead into a larger bundle or a route anchor.
            nearby = grid.near(p, grid.radius+.5, endpoints=True)
            nearby.discard(i)
            if nearby:
                indices = np.fromiter(nearby, dtype=int)
                gaps = norm(ends[indices]-p, axis=2)
                closest = gaps.min(axis=1)
                if not w.bend and not w.route:
                    for row in np.flatnonzero((indices < i) & (closest <= .01)):
                        k = indices[row]
                        other = wires[k]
                        if other.route or other.bend or root(other.name) != root(w.name):
                            continue
                        v = ends[i,1-j] - p
                        u = ends[k,1-gaps[row].argmin()] - p
                        if np.dot(u,v) > -.8*norm(u)*norm(v):
                            report('bend', w, p, 'abrupt corner without a bend')
                if np.any(closest <= .5 + abs(radii[indices]-w.radius)):
                    continue
            if sleeve:
                continue
            if np.any(distance(p, lo, hi) <= .5):
                continue
            if any(line_distance(p, h) <= h.radius+.5 for h in grid.near(p, grid.radius+.5)
                   if h is not w and (h.source == "sleeve" or SLEEVE.search(h.name))
                   and not lengths.get(h)):
                continue
            if not frame_known:
                skipped.skip('endpoints needing STEP geometry', w.name, True)
                continue
            report('end', w, p, f'{label} does not reach another part', label)

        if sleeve and not lengths.get(w):
            sleeves[root(w.name) if root(w.name) in rounded else w.name].append(w)
        if w.bend and not sleeve:
            angle = norm(np.diff(w.points, axis=0), axis=1).sum()/w.bend
            if w.bend < 1.99*w.radius and angle > .6:
                report('bend', w, w.points[len(w.points)//2],
                       f'bend radius {w.bend:.2f} is below wire diameter {2*w.radius:.2f} mm')
        if support and frame_known:
            over = distance(w.points, frame_low, frame_high)
            if over.max() > 45:
                report('outside', w, w.points[over.argmax()], f'{over.max():.0f} mm beyond frame',
                       offset_mm=round(float(over.max()), 2))
        if w.bend or not frame_known:
            continue
        for index, (a,b) in enumerate(zip(w.points, w.points[1:])):
            length = norm(b-a)
            if length < 85:
                continue
            if lengths.get(w) and lengths[w][index] > length*1.01:
                continue  # A slack route's anchor chord isn't its path.
            samples = np.linspace(a,b, int(length/4)+1)
            clearance = distance(samples[:,None,:],lo[support],hi[support])
            free = ~np.any(clearance < 10+w.radius, axis=1)
            edges = np.flatnonzero(np.diff(np.r_[False,free,False]))
            if not len(edges):
                continue
            start, stop = max(edges.reshape(-1,2), key=lambda v: v[1]-v[0])
            span = (stop-start-1)*length/(len(samples)-1)
            if span < 80:
                continue
            middle = samples[(start+stop)//2]
            local = grid.near(middle, max(5,grid.radius))
            if any(other != w and not other.route and other.radius > w.radius and
                   line_distance(middle,other) < other.radius for other in local):
                continue
            alone = (w.radius <= .85 and not sleeve and support and
                     span >= .4*max(frame_high-frame_low)
                     and not any(other != w and not other.route and line_distance(middle,other)<5
                                 for other in local))
            report('strand' if alone else 'free', w, middle,
                   f'{"single strand crosses open space" if alone else "straight unsupported run"} for {span:.0f} mm')

    for parts in sleeves.values():
        longest, a, b = max(((w, a, b) for w in parts for a,b in zip(w.points,w.points[1:])),
                            key=lambda piece: norm(piece[2]-piece[1]))
        if norm(b-a) < 8:
            continue
        # A perpendicular crossing at just one section is not a core.
        samples = [a + t*(b-a) for t in (.3, .5, .7)]
        occupied = sum(any(h.radius < longest.radius and h.source != 'sleeve'
                           and not SLEEVE.search(h.name) and not lengths.get(h)
                           and line_distance(p, h) + h.radius <= longest.radius+.1
                           for h in grid.near(p, longest.radius+.1)) for p in samples)
        if occupied < 2:
            report('sleeve', longest, (a+b)/2, 'no smaller wire inside the middle of the sleeve')

    coverage = dict(routes=len(routes), boards=boards, wire_pieces=len(wires),
                    pipe_pieces=sum(w.source == 'pipe' for w in wires),
                    step_parts=sum(s.source == 'step' for s in solids),
                    cached_parts=sum(s.source == 'cache' for s in solids), skipped=dict(skipped),
                    missing={k: sorted(v) for k,v in skipped.missing.items()},
                    visible_guides=sum(shown for _,_,shown in routes),
                    live_cables=[s.name for s,_,_ in routes if s.source == 'cable_body'])
    return list(grouped(findings)), allowed, coverage
