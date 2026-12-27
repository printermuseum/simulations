"""Six orthographic detail views. Boxes are bounds, paths are center lines."""
from PIL import Image, ImageDraw
import numpy as np


class Scene:
    def __init__(self, shapes, routes):
        self.parts = [s for s in shapes if s.visible]
        self.parts.extend(s for s, _, _ in routes if s.source == 'cable_body')
        self.low = np.array([s.low for s in self.parts]).reshape(-1,3)
        self.high = np.array([s.high for s in self.parts]).reshape(-1,3)

    def nearby(self, center, scale, target):
        pad = 75/scale
        mask = np.all((self.low < center+pad) & (self.high > center-pad), axis=1)
        # At this scale, tiny details would just paint over their neighbours.
        mask &= np.max(self.high-self.low, axis=1)*scale >= 1
        return [self.parts[i] for i in np.flatnonzero(mask) if self.parts[i] is not target]


def draw_finding(file, item, target, scene):
    center = np.array(item['mm'])
    scale = 108/max(18, min(310, max(target.high-target.low)*1.4))
    if item['kind'] == 'guide':
        center = (target.high + target.low)/2
    if item['kind'] == 'outside':
        scale = min(scale, 50/item['offset_mm'])
    if item['kind'] == 'end':
        scale = 6
    if item['kind'] == 'bend':
        scale = 108/max(10, target.radius*12)
    if item['kind'] == 'board':
        scale = 88/max(target.high-target.low)
    nearby = scene.nearby(center, scale, target)
    # Compute projections once for all six views, using bounds for boxes.
    projected = {s: ((s.points if s.radius or s.route else np.array([s.low, s.high])) - center)*scale
                 for s in nearby + [target]}
    img = Image.new('RGB', (390, 292), '#f2f6fa')
    draw = ImageDraw.Draw(img)
    draw.text((6, 3), f"{item['part']}   /   {item.get('side', item['kind'])}", fill='#172d47')
    draw.text((6, 18), item['problem'], fill='#84331b')
    for i, (label, u, v, flip) in enumerate([
            ('Front',0,2,1), ('Back',0,2,-1), ('Left',1,2,-1),
            ('Right',1,2,1), ('Top',0,1,1), ('Below',0,1,-1)]):
        tile = Image.new('RGB', (126, 124), 'white')
        pen = ImageDraw.Draw(tile)
        axis = 3-u-v
        for shape in sorted(nearby, key=lambda s: (s.radius > 0, flip*s.low[axis])) + [target]:
            main = shape is target
            color = '#f26913' if main else '#448193' if shape.radius else '#a9b8c6'
            xy = [(63 + flip*p[u], 63 - p[v]) for p in projected[shape]]
            if not shape.radius and not shape.route:
                xs, ys = zip(*xy)
                pen.rectangle((min(xs),min(ys),max(xs),max(ys)), outline=color, width=2 if main else 1)
            else:
                width = max(2 if main else 1, int(2*shape.radius*scale))
                pen.line(xy, fill=color, width=width)
                for x,y in (xy[0], xy[-1]):
                    a = width/2
                    pen.ellipse((x-a,y-a,x+a,y+a), fill=color)
                if shape.route and main:
                    pen.line(xy, fill='white', width=1)
        x, y = (item['mm'] - center)[[u,v]] * [flip*scale,-scale] + 63
        pen.ellipse((x-5,y-5,x+5,y+5), outline='#cc1540', width=2)
        pen.text((3,1), label, fill='#142c46', stroke_width=1, stroke_fill='white')
        img.paste(tile,(2+130*(i%3),34+128*(i//3)))
    img.save(file)
