"""Fit the native degrees of freedom of an outlined triangle in a circle."""
import math
import time
from types import SimpleNamespace

import numpy as np


def fit_template(svg, width, height, consider, *, deadline, session, assertions=None):
    from src.iCCModules.imageCompositeConverterDescriptionScene import native_scene_geometry
    from src.iCCModules.imageCompositeConverterFallbackCurves import _simplex
    try:
        shapes = native_scene_geometry(svg, viewport=(width,height), ignore_canvas_background=True)
    except (ValueError, KeyError, TypeError):
        return
    circles = [s for s in shapes if s['kinds'] == {'circle'}]
    triangles = [s for s in shapes if 'triangle' in s['kinds']]
    ellipses = [s for s in shapes if s['kinds'] == {'ellipse'}]
    if len(circles) != 1 or len(triangles) != 1 or len(shapes) != 2+len(ellipses) or len(ellipses)>1:
        return
    circle, triangle = circles[0], triangles[0]
    if triangle['paint']['fill'] != 'none':
        return
    from PIL import ImageColor
    def rgb(paint):
        value = ImageColor.getrgb(paint)
        if len(value) != 3:
            raise ValueError('unsupported_template_paint')
        return value
    try:
        fill = rgb((ellipses[0] if ellipses else circle)['paint']['fill'])
        rim, ink = rgb(circle['paint']['stroke']), rgb(triangle['paint']['stroke'])
    except ValueError:
        return
    def stroke(shape):
        return math.sqrt(max(0., float(np.linalg.eigvalsh(shape['stroke_tensor']).max())))
    center, radius = circle['center'], circle['radius']
    points = triangle['points']
    # The most nearly axis-aligned side supplies the opposite tip. This uses
    # the uploaded geometry, independently of catalogue names or image pixels.
    pairs = [(i,(i+1)%3,(i+2)%3) for i in range(3)]
    tip, left, right = min(pairs, key=lambda t: min(abs(points[t[1]]-points[t[2]])))
    angle = math.degrees(math.atan2(*(points[tip]-center)[::-1]))
    if abs(angle-round(angle/90)*90)<1:
        angle = round(angle/90)*90
    ratio = (np.linalg.norm(ellipses[0]['ellipse_axes'][1])/
             np.linalg.norm(ellipses[0]['ellipse_axes'][0])) if ellipses else 1.
    scene = (assertions or {}).get('description_scene', {})
    contact = any(r['kind']=='vertices_on_circle' for r in scene.get('relations', []))
    claim = next((o for o in scene.get('objects', []) if o['kind']=='triangle'), {})
    if 'tip_direction' in claim:
        angle = math.degrees(claim['tip_direction'])
    white = any(c['kind']=='triangle' and c.get('white_stroke') for c in (assertions or {}).get('scoped_paint', []))
    start = np.array([*center,radius,60.,radius,stroke(circle),stroke(triangle),*fill,*rim,*ink])
    def objective(p):
        if time.monotonic()>=deadline or session.reason():
            return 1000.
        x,y,r,base_angle,tr,sw,tw = p[:7]
        bg,edge,line = p[7:10],p[10:13],p[13:16]
        if contact:
            tr = r
        if white:
            line = np.array([255.,255.,255.])
        from src.iCCModules.imageCompositeConverterPrimitivePaint import project_color_family
        for paint_claim in (assertions or {}).get('scoped_paint', []):
            if paint_claim['kind']=='circle':
                if paint_claim.get('stroke_family'):
                    edge = project_color_family(edge/255,paint_claim['stroke_family'])*255
                if paint_claim.get('fill_family'):
                    bg = project_color_family(bg/255,paint_claim['fill_family'])*255
        if (min(r,tr,sw,tw)<=0 or max(sw,tw)>r*.25 or not 20<base_angle<85
                or np.min(p[7:])<0 or np.max(p[7:])>255):
            return 1000.
        angles = np.radians([angle,angle+180-base_angle,angle+180+base_angle])
        vertices = np.array([x,y])+tr*np.column_stack((np.cos(angles),np.sin(angles)))
        color = lambda v: '#'+''.join(f'{round(channel):02x}' for channel in v)
        backing = (f'<ellipse cx="{x}" cy="{y}" rx="{r}" ry="{r*ratio}" fill="{color(bg)}"/>'
                   if ellipses else '')
        polygon = ' '.join(f'{px},{py}' for px,py in vertices)
        candidate = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
                     f'viewBox="0 0 {width} {height}">{backing}'
                     f'<polygon points="{polygon}" fill="none" stroke="{color(line)}" stroke-width="{tw}"/>'
                     f'<circle cx="{x}" cy="{y}" r="{r}" fill="{"none" if ellipses else color(bg)}" '
                     f'stroke="{color(edge)}" stroke-width="{sw}"/></svg>')
        # Keep the circle below the triangle when it also paints its backing.
        if not ellipses:
            import xml.etree.ElementTree as ET
            root = ET.fromstring(candidate)
            body = root[-1]
            root.remove(body)
            root.insert(0,body)
            candidate = ET.tostring(root,encoding='unicode')
        return consider(candidate)
    seeds = []
    for base_angle in (45.,50.,52.5,55.,57.5,60.,65.):
        for inset in (0.,.45,.9):
            p = start.copy(); p[3] = base_angle
            p[4] -= inset*start[5]/2
            seeds.append((objective(p),p))
    start = min(seeds,key=lambda item:item[0])[1]
    stop = SimpleNamespace(time_reason=lambda: time.monotonic()>=deadline or session.reason())
    _simplex(start,np.array([.5,.5,.5,1.,.5,.2,.2]+[4.]*9),objective,stop,limit=1400)
