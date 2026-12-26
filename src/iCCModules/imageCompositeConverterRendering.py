"""Rendering helpers extracted from the imageCompositeConverter monolith."""

from __future__ import annotations

import base64
import copy
import gc
import json
import math
import os
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

from src.iCCModules.imageCompositeConverterSvgStyles import inline_simple_svg_styles
from src.iCCModules.imageCompositeConverterAdaptiveSearch import tracked_renderer
from src.iCCModules.imageCompositeConverterDashedRectangles import normalize_dashed_rectangles, normalize_dashed_lines

_INPROCESS_RENDER_COUNT = 0
_INPROCESS_GC_PERIOD = 25
_SUBPROCESS_RENDER_CALL_ID = 0
_SUBPROCESS_RENDER_AGG = {
    "calls": 0,
    "slow_calls": 0,
    "timeouts": 0,
    "elapsed_sum": 0.0,
}


def _rounded_rectangle_path(rectangle):
    """Equivalent ellipse corners for numeric SVG lengths in the private input.

    MuPDF's rect shortcut uses an inaccurate corner curve. Two 45-degree
    cubics per quarter ellipse keep radial error below 5e-6 of the radius.
    SVG's omitted-radius copying and half-side clamping happen before building
    the path. Unresolved units and invalid geometry stay with the SVG reader.
    """
    def length(key, default='0'):
        value = rectangle.get(key, default).strip()
        if value.endswith('px'):
            value = value[:-2]
        number = float(value)
        if not math.isfinite(number):
            raise ValueError('nonfinite length')
        return number

    try:
        x, y, w, h = (length(k) for k in ('x', 'y', 'width', 'height'))
        rx = length('rx', rectangle.get('ry', '0'))
        ry = length('ry', rectangle.get('rx', '0'))
        if min(w, h, rx, ry) <= 0:
            return None
        rx, ry = min(rx, w/2), min(ry, h/2)
        X, Y = x+w, y+h
        if not all(math.isfinite(v) for v in (X, Y)):
            return None
    except (ValueError, TypeError):
        return None
    def point(a, b):
        return f'{a:.12g} {b:.12g}'

    commands = ['M '+point(x+rx, y)]
    k = 4/3*math.tan(math.pi/16)
    for cx, cy, start, edge in (
        (X-rx, y+ry, -math.pi/2, (X-rx, y)),
        (X-rx, Y-ry, 0., (X, Y-ry)),
        (x+rx, Y-ry, math.pi/2, (x+rx, Y)),
        (x+rx, y+ry, math.pi, (x, y+ry)),
    ):
        commands.append('L '+point(*edge))
        for segment in range(2):
            a, b = start+segment*math.pi/4, start+(segment+1)*math.pi/4
            commands.append('C '+point(cx+rx*(math.cos(a)-k*math.sin(a)),
                                        cy+ry*(math.sin(a)+k*math.cos(a)))+' '+
                                  point(cx+rx*(math.cos(b)+k*math.sin(b)),
                                        cy+ry*(math.sin(b)-k*math.cos(b)))+' '+
                                  point(cx+rx*math.cos(b), cy+ry*math.sin(b)))
    return ' '.join(commands)+' Z'


def _normalize_rounded_rectangles_for_fitz(svg):
    """Correct fill, contour and gradient masks without rewriting saved SVGs."""
    if 'rect' not in svg or not ('rx' in svg or 'ry' in svg):
        return svg
    try:
        root = ET.fromstring(svg)
    except ET.ParseError:
        return svg
    # Unresolved selectors could depend on the element kind. Supported styles
    # have already been materialized by inline_simple_svg_styles.
    if any(e.tag.rsplit('}', 1)[-1] == 'style' for e in root.iter()):
        return svg
    ET.register_namespace('', 'http://www.w3.org/2000/svg')
    changed = False
    for rectangle in root.iter():
        if rectangle.tag.rsplit('}', 1)[-1] != 'rect' or len(rectangle):
            continue
        data = _rounded_rectangle_path(rectangle)
        if data is None:
            continue
        rectangle.tag = rectangle.tag[:-4]+'path'
        for name in ('x', 'y', 'width', 'height', 'rx', 'ry'):
            rectangle.attrib.pop(name, None)
        rectangle.set('d', data)
        changed = True
    return ET.tostring(root, encoding='unicode') if changed else svg


def _close_polygons_for_fitz(svg: str) -> str:
    """MuPDF omits a polygon's last stroke edge; paths need an explicit Z.

    Normalize the private input after gradient expansion, including its outline
    polygons. Saved SVGs keep their native polygon elements and point order.
    Polylines deliberately remain open.
    """
    if 'polygon' not in svg:
        return svg
    try:
        root=ET.fromstring(svg)
    except ET.ParseError:
        return svg
    if any(node.tag.rsplit('}',1)[-1]=='style' for node in root.iter()):
        return svg
    changed=False
    number=r'[-+]?(?:\d*\.\d+|\d+\.?\d*)(?:[eE][-+]?\d+)?'
    for node in root.iter():
        if node.tag.rsplit('}',1)[-1]!='polygon' or len(node):
            continue
        raw=node.get('points','')
        if re.sub(number+'|[\\s,]+','',raw):
            continue
        values=re.findall(number,raw)
        if len(values)<6 or len(values)%2 or not all(math.isfinite(float(v)) for v in values):
            continue
        points=[x+' '+y for x,y in zip(values[::2],values[1::2])]
        node.tag=node.tag[:-7]+'path'
        node.attrib.pop('points',None)
        node.set('d','M '+' L '.join(points)+' Z')
        changed=True
    return ET.tostring(root,encoding='unicode') if changed else svg


def _resolve_local_gradient_references(svg: str) -> str:
    """Materialize inherited paint attributes/stops in the private render input.

    SVG2 href wins over xlink:href. Only local, same-kind, acyclic references
    are resolved; external resources and invalid chains are left untouched.
    """
    if 'Gradient' not in svg:
        return svg
    try:
        root = ET.fromstring(svg)
    except ET.ParseError:
        return svg
    gradients = {e.get('id'): e for e in root.iter()
                 if e.tag.rsplit('}', 1)[-1] in {'linearGradient', 'radialGradient'} and e.get('id')}
    xlink = '{http://www.w3.org/1999/xlink}href'

    def resolve(element, visiting):
        if id(element) in visiting:
            return None
        result = copy.deepcopy(element)
        href = element.get('href', element.get(xlink))
        if href is not None:
            target = gradients.get(href[1:]) if href.startswith('#') else None
            if target is None or target.tag != element.tag:
                return None
            base = resolve(target, visiting | {id(element)})
            if base is None:
                return None
            for key, value in base.attrib.items():
                if key not in {'id', 'href', xlink} and key not in result.attrib:
                    result.set(key, value)
            if not any(e.tag.rsplit('}', 1)[-1] == 'stop' for e in element):
                result.extend(copy.deepcopy(e) for e in base if e.tag.rsplit('}', 1)[-1] == 'stop')
            result.attrib.pop('href', None)
            result.attrib.pop(xlink, None)
        # Opaque stop declarations are equivalent to the default. The existing
        # mask adapters intentionally decline genuinely translucent gradients.
        for stop in result:
            if stop.get('stop-opacity') == '1':
                stop.attrib.pop('stop-opacity')
            # Editor metadata is not paint data.
            if stop.tag.rsplit('}', 1)[-1] == 'stop':
                stop.attrib.pop('id', None)
        return result

    changed = False
    for gradient in gradients.values():
        resolved = resolve(gradient, set())
        if resolved is not None and ET.tostring(resolved) != ET.tostring(gradient):
            gradient.attrib.clear()
            gradient.attrib.update(resolved.attrib)
            gradient[:] = list(resolved)
            changed = True
    return ET.tostring(root, encoding='unicode') if changed else svg


def _expand_axis_aligned_linear_gradients_for_fitz(svg_string: str) -> str:
    """Expand gradient-filled rectangles only in the PyMuPDF render input.

    The bundled PyMuPDF build paints SVG linear gradients black.  Conversion
    output must nevertheless remain a native gradient, so this renderer adapter
    expands axis-aligned gradient rectangles in its private input document.  It
    is deliberately generic and keyed by SVG paint-server references, not image
    names or converter-specific gradient IDs.
    """
    if "linearGradient" not in svg_string or "url(#" not in svg_string:
        return svg_string
    try:
        root = ET.fromstring(svg_string)
    except ET.ParseError:
        return svg_string
    ET.register_namespace("", "http://www.w3.org/2000/svg")

    def local_name(element) -> str:
        return str(element.tag).rsplit("}", 1)[-1]

    def number(value: str | None, reference: float, default: float) -> float:
        text = str(value or "").strip()
        try:
            return reference * float(text[:-1]) / 100.0 if text.endswith("%") else float(text)
        except ValueError:
            return default

    def color(value: str) -> tuple[int, int, int] | None:
        text = value.strip()
        if len(text) == 7 and text.startswith("#"):
            try:
                return tuple(int(text[index:index + 2], 16) for index in (1, 3, 5))
            except ValueError:
                return None
        return None

    gradients = {
        element.get("id"): element
        for element in root.iter()
        if local_name(element) == "linearGradient" and element.get("id")
    }
    changed = False
    for parent in root.iter():
        for index, rectangle in reversed(list(enumerate(list(parent)))):
            if local_name(rectangle) != "rect":
                continue
            fill = rectangle.get("fill", "")
            match = re.fullmatch(r"url\(#([^)]+)\)", fill.strip())
            gradient = gradients.get(match.group(1)) if match else None
            if gradient is None:
                continue
            x = number(rectangle.get("x"), 1.0, 0.0)
            y = number(rectangle.get("y"), 1.0, 0.0)
            width = number(rectangle.get("width"), 1.0, 0.0)
            height = number(rectangle.get("height"), 1.0, 0.0)
            user_space = gradient.get("gradientUnits") == "userSpaceOnUse"
            x1 = number(gradient.get("x1"), width, x if user_space else 0.0)
            y1 = number(gradient.get("y1"), height, y if user_space else 0.0)
            x2 = number(gradient.get("x2"), width, x + width if user_space else width)
            y2 = number(gradient.get("y2"), height, y if user_space else 0.0)
            if not user_space:
                x1 += x
                x2 += x
                y1 += y
                y2 += y
            vertical = abs(y2 - y1) > abs(x2 - x1)
            reversed_axis = y2 < y1 if vertical else x2 < x1
            stops = []
            for stop in gradient:
                if local_name(stop) != "stop":
                    continue
                style = dict(
                    item.split(":", 1) for item in stop.get("style", "").split(";") if ":" in item
                )
                rgb = color(stop.get("stop-color", style.get("stop-color", "")))
                if rgb is not None:
                    stops.append((number(stop.get("offset"), 1.0, 0.0), rgb))
            stops.sort(key=lambda item: item[0])
            if width <= 0 or height <= 0 or len(stops) < 2:
                continue
            band_count = max(8, min(128, int(round(height if vertical else width)) * 2))
            inherited = {
                key: value for key, value in rectangle.attrib.items()
                if key not in {"x", "y", "width", "height", "fill", "stroke", "stroke-width"}
            }
            # Antialiased adjacent bands leave partially transparent seams.
            # Back them with an opaque fill and overlap by half a source unit;
            # clamp each band to the rectangle so its outer edge stays intact.
            backing = ET.Element(rectangle.tag, inherited)
            for key in ("x", "y", "width", "height"):
                backing.set(key, f"{dict(x=x, y=y, width=width, height=height)[key]:g}")
            backing.set("fill", "#" + "".join(f"{channel:02x}" for channel in stops[0][1]))
            backing.set("stroke", "none")
            parent.insert(index, backing)
            for band_index in range(band_count):
                position = (band_index + 0.5) / band_count
                if reversed_axis:
                    position = 1.0 - position
                left, right = stops[0], stops[-1]
                for stop_index in range(1, len(stops)):
                    if position <= stops[stop_index][0]:
                        left, right = stops[stop_index - 1], stops[stop_index]
                        break
                span = max(1e-9, right[0] - left[0])
                ratio = max(0.0, min(1.0, (position - left[0]) / span))
                rgb = tuple(round(a * (1.0 - ratio) + b * ratio) for a, b in zip(left[1], right[1]))
                band = ET.Element(rectangle.tag, inherited)
                if vertical:
                    start = max(y, y + height * band_index / band_count - 0.5)
                    end = min(y + height, y + height * (band_index + 1) / band_count + 0.5)
                    band.set("x", f"{x:g}")
                    band.set("y", f"{start:g}")
                    band.set("width", f"{width:g}")
                    band.set("height", f"{end - start:g}")
                else:
                    start = max(x, x + width * band_index / band_count - 0.5)
                    end = min(x + width, x + width * (band_index + 1) / band_count + 0.5)
                    band.set("x", f"{start:g}")
                    band.set("y", f"{y:g}")
                    band.set("width", f"{end - start:g}")
                    band.set("height", f"{height:g}")
                band.set("fill", "#" + "".join(f"{channel:02x}" for channel in rgb))
                band.set("stroke", "none")
                parent.insert(index + 1 + band_index, band)
            rectangle.set("fill", "none")
            parent.remove(rectangle)
            parent.insert(index + 1 + band_count, rectangle)
            changed = True
    return ET.tostring(root, encoding="unicode") if changed else svg_string


def _uniform_svg_transform(value):
    """Return positive uniform scale and translation, or reject unsupported syntax."""
    scale, tx, ty = 1., 0., 0.
    cursor = 0
    for match in re.finditer(r'(translate|scale|matrix)\s*\(([^)]*)\)', value):
        if value[cursor:match.start()].strip(' \t\r\n,'):
            raise ValueError('unsupported transform')
        numbers = [float(v) for v in re.split(r'[\s,]+', match[2].strip())]
        if (len(numbers) not in ((6,) if match[1] == 'matrix' else (1, 2))
                or not all(math.isfinite(v) for v in numbers)):
            raise ValueError('invalid transform')
        if match[1] == 'matrix':
            a, b, c, d, x, y = numbers
            if a <= 0 or a != d or b != 0 or c != 0:
                raise ValueError('nonuniform, rotated or reflected transform')
            tx += scale*x
            ty += scale*y
            scale *= a
        elif match[1] == 'translate':
            tx += scale*numbers[0]
            ty += scale*(numbers[1] if len(numbers) == 2 else 0.)
        else:
            if numbers[0] <= 0 or len(numbers) == 2 and numbers[0] != numbers[1]:
                raise ValueError('nonuniform or reflected transform')
            scale *= numbers[0]
        cursor = match.end()
    if value[cursor:].strip(' \t\r\n,') or not all(math.isfinite(v) for v in (scale, tx, ty)):
        raise ValueError('unsupported transform')
    return scale, tx, ty


def _axis_svg_transform(value):
    """Positive axis scales/translations for a paint server's coordinate system."""
    sx, sy, tx, ty = 1., 1., 0., 0.
    cursor = 0
    for match in re.finditer(r'(translate|scale|matrix)\s*\(([^)]*)\)', value):
        if value[cursor:match.start()].strip(' \t\r\n,'):
            raise ValueError('unsupported paint transform')
        numbers = [float(v) for v in re.split(r'[\s,]+', match[2].strip())]
        if len(numbers) not in ((6,) if match[1]=='matrix' else (1,2)) or not all(math.isfinite(v) for v in numbers):
            raise ValueError('invalid paint transform')
        if match[1] == 'matrix':
            a,b,c,d,x,y = numbers
            if a <= 0 or d <= 0 or b != 0 or c != 0:
                raise ValueError('rotated or reflected paint transform')
            tx += sx*x; ty += sy*y
            sx *= a; sy *= d
        elif match[1] == 'translate':
            tx += sx*numbers[0]
            ty += sy*(numbers[1] if len(numbers) == 2 else 0.)
        else:
            sx *= numbers[0]
            sy *= numbers[1] if len(numbers) == 2 else numbers[0]
        cursor = match.end()
    if (value[cursor:].strip(' \t\r\n,') or min(sx, sy) <= 0
            or not all(math.isfinite(v) for v in (sx, sy, tx, ty))):
        raise ValueError('unsupported paint transform')
    return sx, sy, tx, ty


def _expand_bezier_linear_gradients_for_fitz(svg_string: str, *, fitz_module=None, size_w=None, size_h=None, shape_kinds=None) -> str:
    """Paint a closed curve or ellipse through its native antialiasing mask.

    Only the private render document gets a temporary image paint layer. Saved
    SVGs retain curves and gradients. The mask is rendered from the native path
    at the requested output resolution, avoiding repeated edge compositing by
    overlapping gradient bands. Flattening is used only for paint bounds.
    Ancestor translation and positive uniform scale preserve the native mask.
    Unsupported commands, compound paths and other transforms are untouched.
    Rectangles also support translucent stops, composited once through the mask.
    """
    shape_kinds = {'path', 'circle', 'ellipse'} if shape_kinds is None else shape_kinds
    if 'linearGradient' not in svg_string:
        return svg_string
    try:
        root = ET.fromstring(svg_string)
    except ET.ParseError:
        return svg_string
    if root.get('transform'):
        return svg_string
    if root.get('preserveAspectRatio', 'xMidYMid meet') not in {'xMidYMid', 'xMidYMid meet', 'none'}:
        return svg_string
    namespace = '{http://www.w3.org/2000/svg}'
    ET.register_namespace('', 'http://www.w3.org/2000/svg')
    gradients = {e.get('id'):e for e in root.iter() if e.tag.rsplit('}', 1)[-1] == 'linearGradient'}
    parents = {child: parent for parent in root.iter() for child in parent}
    changed = False

    def flatten(control, output, depth=0):
        a, b = control[0], control[-1]
        dx, dy = b[0]-a[0], b[1]-a[1]
        length = math.hypot(dx, dy)
        error = max((abs(dx*(v[1]-a[1])-dy*(v[0]-a[0]))/length if length else math.dist(a,v))
                    for v in control[1:-1])
        if error <= .02 or depth >= 12:
            output.append(b)
            return
        levels = [control]
        while len(levels[-1])>1:
            levels.append([((a[0]+b[0])/2, (a[1]+b[1])/2) for a,b in zip(levels[-1],levels[-1][1:])])
        flatten([v[0] for v in levels],output,depth+1)
        flatten([v[-1] for v in levels[::-1]],output,depth+1)

    for parent in list(root.iter()):
        for index, path in reversed(list(enumerate(list(parent)))):
            kind = path.tag.rsplit('}',1)[-1]
            if kind not in shape_kinds:
                continue
            match = re.fullmatch(r'url\(#([^)]+)\)',path.get('fill',''))
            if not match or match.group(1) not in gradients:
                continue
            geometry_attributes = {'path': {'d'}, 'circle': {'cx', 'cy', 'r'}, 'ellipse': {'cx', 'cy', 'rx', 'ry'},
                                   'rect': {'x', 'y', 'width', 'height', 'rx', 'ry'}}[kind]
            if set(path.attrib)-({'id','fill','stroke','stroke-width','stroke-linejoin','data-role'} | geometry_attributes):
                continue
            chain, ancestor = [], parent
            while ancestor is not root:
                chain.append(ancestor)
                ancestor = parents[ancestor]
            scale, tx, ty = 1., 0., 0.
            try:
                for ancestor in reversed(chain):
                    if ancestor.get('transform'):
                        if ancestor.tag.rsplit('}', 1)[-1] != 'g':
                            raise ValueError('unsupported transform container')
                        local_scale, local_x, local_y = _uniform_svg_transform(ancestor.get('transform'))
                        tx, ty = tx+scale*local_x, ty+scale*local_y
                        scale *= local_scale
                if not scale > 0 or not all(math.isfinite(v) for v in (scale, tx, ty)):
                    raise ValueError('invalid combined transform')
            except ValueError:
                continue
            data = path.get('d','')
            if kind == 'rect':
                try:
                    x, y = float(path.get('x', '0')), float(path.get('y', '0'))
                    w, h = float(path.get('width', '0')), float(path.get('height', '0'))
                    if min(w, h) <= 0 or not all(math.isfinite(v) for v in (x, y, w, h)):
                        continue
                    data = f'M {x} {y} L {x+w} {y} L {x+w} {y+h} L {x} {y+h} Z'
                except (ValueError, TypeError):
                    continue
            if kind in {'circle', 'ellipse'}:
                try:
                    cx, cy = float(path.get('cx', '0')), float(path.get('cy', '0'))
                    rx = float(path.get('r' if kind == 'circle' else 'rx', '0'))
                    ry = rx if kind == 'circle' else float(path.get('ry', '0'))
                    if min(rx, ry) <= 0 or not all(math.isfinite(v) for v in (cx, cy, rx, ry)):
                        continue
                    # Only paint bounds use this rectangle; the alpha mask below
                    # is rendered from the original native circle/ellipse.
                    data = f'M {cx-rx} {cy-ry} L {cx+rx} {cy-ry} L {cx+rx} {cy+ry} L {cx-rx} {cy+ry} Z'
                except (ValueError, TypeError):
                    continue
            tokens = re.findall(r'[A-Za-z]|[-+]?(?:\d*\.\d+|\d+\.?\d*)(?:[eE][-+]?\d+)?',data)
            if re.sub(r'[\s,]+','',data) != ''.join(tokens):
                continue
            points, cursor, command = [], 0, None
            try:
                while cursor<len(tokens):
                    command = tokens[cursor]
                    cursor += 1
                    if command == 'Z':
                        if cursor != len(tokens) or len(points)<3:
                            raise ValueError('not one closed contour')
                        break
                    count = {'M':2,'L':2,'Q':4,'C':6}.get(command)
                    if count is None or (command=='M' and points) or (command!='M' and not points):
                        raise ValueError('unsupported path')
                    values = [float(v) for v in tokens[cursor:cursor+count]]
                    cursor += count
                    if len(values)!=count or not all(math.isfinite(v) for v in values):
                        raise ValueError('invalid coordinates')
                    controls = list(zip(values[::2],values[1::2]))
                    if command in {'M','L'}:
                        points.extend(controls)
                    else:
                        flatten([points[-1],*controls],points)
                    if len(points)>512:
                        raise ValueError('too many subdivisions')
                if command != 'Z':
                    continue
            except (ValueError,IndexError):
                continue
            gradient = gradients[match.group(1)]
            if set(gradient.attrib)-{'id','x1','y1','x2','y2','gradientUnits','gradientTransform'}:
                continue
            if any(e.get('opacity') or e.get('style') or e.get('clip-path') or e.get('mask') for e in root.iter()):
                continue
            try:
                import numpy as np
                if fitz_module is None:
                    from src.iCCModules.imageCompositeConverterDependencies import import_with_vendored_fallback
                    fitz_module = import_with_vendored_fallback('fitz')
                xs,ys = zip(*points)
                bx,by,bw,bh = min(xs),min(ys),max(xs)-min(xs),max(ys)-min(ys)
                if min(bw,bh)<=0:
                    continue
                viewport = [float(v) for v in root.get('viewBox','').replace(',',' ').split()]
                if not viewport:
                    viewport = [0.,0.,float(root.get('width','0').removesuffix('px')),float(root.get('height','0').removesuffix('px'))]
                if len(viewport)!=4 or min(viewport[2:])<=0 or not all(math.isfinite(v) for v in viewport):
                    continue
                user = gradient.get('gradientUnits')=='userSpaceOnUse'
                paint_sx, paint_sy, paint_tx, paint_ty = _axis_svg_transform(gradient.get('gradientTransform', ''))
                def coordinate(value,axis):
                    if user:
                        return float(value[:-1])*viewport[axis+2]/100 if value.endswith('%') else float(value)
                    return float(value[:-1])/100 if value.endswith('%') else float(value)
                x1,x2 = coordinate(gradient.get('x1','0%'),0),coordinate(gradient.get('x2','100%'),0)
                y1,y2 = coordinate(gradient.get('y1','0%'),1),coordinate(gradient.get('y2','0%'),1)
                if x1==x2 and y1==y2:
                    continue
                stops = []
                for stop in gradient:
                    supported = {'offset', 'stop-color'} | ({'stop-opacity'} if kind == 'rect' else set())
                    if set(stop.attrib)-supported or stop.tag.rsplit('}',1)[-1]!='stop':
                        raise ValueError('unsupported stop')
                    offset = stop.get('offset','0')
                    fraction = float(offset[:-1])/100 if offset.endswith('%') else float(offset)
                    color = stop.get('stop-color','')
                    if not re.fullmatch(r'#[0-9a-fA-F]{6}',color):
                        raise ValueError('unsupported color')
                    opacity = stop.get('stop-opacity', '1')
                    opacity = float(opacity[:-1])/100 if opacity.endswith('%') else float(opacity)
                    if not math.isfinite(opacity):
                        raise ValueError('invalid stop opacity')
                    stops.append((fraction,[int(color[i:i+2],16) for i in (1,3,5)], min(1., max(0., opacity))))
                stops.sort(key=lambda v:v[0])
                if len(stops)<2 or not all(math.isfinite(v[0]) for v in stops):
                    continue
                mask_root = ET.Element(namespace+'svg',root.attrib)
                native_mask = copy.deepcopy(path)
                native_mask.set('fill', '#ffffff')
                native_mask.set('stroke', 'none')
                if (scale, tx, ty) == (1., 0., 0.):
                    mask_root.append(native_mask)
                else:
                    mask_group = ET.SubElement(mask_root, namespace+'g',
                                               transform=f'translate({tx:.12g} {ty:.12g}) scale({scale:.12g})')
                    mask_group.append(native_mask)
                mask_svg = _normalize_rounded_rectangles_for_fitz(ET.tostring(mask_root, encoding='unicode'))
                with fitz_module.open(stream=mask_svg.encode('utf-8'),filetype='svg') as doc:
                    page = doc[0]
                    w,h = int(size_w or math.ceil(page.rect.width)),int(size_h or math.ceil(page.rect.height))
                    if not 0<w<=2048 or not 0<h<=2048:
                        continue
                    pix = page.get_pixmap(matrix=fitz_module.Matrix(w/page.rect.width,h/page.rect.height),alpha=True)
                alpha = np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width,4)[:,:,3]
                # Preserve the root's default centered aspect-ratio mapping.
                zoom = min(w/viewport[2],h/viewport[3])
                padding = [(w-viewport[2]*zoom)/2,(h-viewport[3]*zoom)/2]
                zooms = [zoom, zoom]
                if root.get('preserveAspectRatio') == 'none':
                    zooms = [w/viewport[2], h/viewport[3]]
                    padding = [0., 0.]
                if x1 != x2 and y1 != y2:
                    # SVG linear paint follows the projection onto its axis,
                    # including diagonal axes and ancestor translation/scale.
                    px = (viewport[0]+(np.arange(w)+.5-padding[0])/zooms[0]-tx)/scale
                    py = (viewport[1]+(np.arange(h)+.5-padding[1])/zooms[1]-ty)/scale
                    gx1, gx2, gy1, gy2 = x1, x2, y1, y2
                    if not user:
                        # objectBoundingBox defines the gradient in a unit
                        # square before nonuniform scaling to the shape bounds.
                        px, py = (px-bx)/bw, (py-by)/bh
                    # Inverse paint transform is applied before projection.
                    # Transforming endpoints alone is wrong for a diagonal
                    # gradient under nonuniform scaling.
                    px, py = (px-paint_tx)/paint_sx, (py-paint_ty)/paint_sy
                    position = ((px[None,:]-gx1)*(gx2-gx1)+(py[:,None]-gy1)*(gy2-gy1))/((gx2-gx1)**2+(gy2-gy1)**2)
                    colors = np.stack([np.interp(position,[v[0] for v in stops],[v[1][c] for v in stops]) for c in range(3)],axis=-1)
                else:
                    axis,low,high = (1,y1,y2) if x1==x2 else (0,x1,x2)
                    coordinates = viewport[axis]+(np.arange((h,w)[1-axis])+.5-padding[axis])/zooms[axis]
                    coordinates = (coordinates-(tx, ty)[axis])/scale
                    if not user:
                        coordinates = (coordinates-(bx, by)[axis])/(bw, bh)[axis]
                    coordinates = (coordinates-(paint_tx, paint_ty)[axis])/(paint_sx, paint_sy)[axis]
                    position = (coordinates-low)/(high-low)
                    colors = np.stack([np.interp(position,[v[0] for v in stops],[v[1][c] for v in stops]) for c in range(3)],axis=-1)
                    colors = np.broadcast_to(colors[:,None,:] if axis==1 else colors[None,:,:],(h,w,3))
                paint_alpha = np.interp(position, [v[0] for v in stops], [v[2] for v in stops])
                if paint_alpha.ndim == 1:
                    paint_alpha = paint_alpha[:, None] if axis == 1 else paint_alpha[None, :]
                paint_alpha = np.broadcast_to(paint_alpha, (h, w))
                analytic_outline = False
                # MuPDF quantizes straight edges to its scan grid. Near an
                # integer boundary that loses a real sliver of coverage and
                # moves Canny's equal-strength maximum by a whole pixel.
                # Integrate axis-aligned sharp rectangles at the output pixel
                # grid instead, including the centered solid stroke. Geometry
                # and the saved vector remain unchanged.
                stroke = path.get('stroke', 'none')
                if (kind == 'rect' and float(path.get('rx', path.get('ry', '0'))) == 0
                        and float(path.get('ry', path.get('rx', '0'))) == 0
                        and 'stroke' in path.attrib
                        and (stroke == 'none' or re.fullmatch(r'#[0-9a-fA-F]{6}', stroke))
                        and path.get('stroke-linejoin', 'miter') == 'miter'
                        and not any(e.get('stroke-width') or e.get('stroke-linejoin') for e in [root, *chain])):
                    def coverage(left, top, right, bottom):
                        xs, ys = np.arange(w), np.arange(h)
                        left, right = ((v*scale+tx-viewport[0])*zooms[0]+padding[0] for v in (left, right))
                        top, bottom = ((v*scale+ty-viewport[1])*zooms[1]+padding[1] for v in (top, bottom))
                        return (np.clip(np.minimum(xs+1, right)-np.maximum(xs, left), 0, 1)[None, :]
                                * np.clip(np.minimum(ys+1, bottom)-np.maximum(ys, top), 0, 1)[:, None])
                    fill_alpha = coverage(bx, by, bx+bw, by+bh)
                    # Quantize each premultiplied source-over operation, rather
                    # than independently rounding a final float color/alpha
                    # pair (which creates a one-level fringe on light paint).
                    opacity = np.rint(fill_alpha*paint_alpha*255)
                    premultiplied = np.rint(np.rint(colors)*opacity[:, :, None]/255)
                    sw = float(path.get('stroke-width', '1')) if stroke != 'none' else 0.
                    if not math.isfinite(sw) or sw < 0:
                        raise ValueError('invalid stroke width')
                    if sw:
                        outer = coverage(bx-sw/2, by-sw/2, bx+bw+sw/2, by+bh+sw/2)
                        inner = coverage(bx+sw/2, by+sw/2, bx+bw-sw/2, by+bh-sw/2)
                        stroke_alpha = np.rint((outer-inner)*255)
                        rgb = np.array([int(stroke[i:i+2], 16) for i in (1, 3, 5)])
                        premultiplied = (np.rint(premultiplied*(255-stroke_alpha[:, :, None])/255)
                                         + np.rint(rgb*stroke_alpha[:, :, None]/255))
                        opacity = np.rint(opacity*(255-stroke_alpha)/255)+stroke_alpha
                    alpha = opacity.astype(np.uint8)
                    rgba = np.concatenate((premultiplied.astype(np.uint8), alpha[:, :, None]), axis=2)
                    analytic_outline = True
                else:
                    alpha = np.rint(alpha*paint_alpha).astype(np.uint8)
                    rgba = np.concatenate((np.rint(colors*alpha[:,:,None]/255).astype(np.uint8),alpha[:,:,None]),axis=2)
                paint = fitz_module.Pixmap(fitz_module.csRGB,w,h,rgba.tobytes(),True)
                encoded = base64.b64encode(paint.tobytes('png')).decode('ascii')
            except (ValueError,TypeError,IndexError,RuntimeError):
                continue
            group = ET.Element(namespace+'g')
            # Full-canvas pixel alignment also preserves antialiasing at curves.
            image = ET.SubElement(group,namespace+'image',x=str((viewport[0]-padding[0]/zooms[0]-tx)/scale),
                                  y=str((viewport[1]-padding[1]/zooms[1]-ty)/scale),
                                  width=str(w/zooms[0]/scale),height=str(h/zooms[1]/scale))
            image.set('href','data:image/png;base64,'+encoded)
            outline = copy.deepcopy(path)
            outline.set('fill','none')
            if not analytic_outline:
                group.append(outline)
            parent.remove(path)
            parent.insert(index,group)
            changed = True
    return ET.tostring(root,encoding='unicode') if changed else svg_string


def _expand_rect_linear_gradients_for_fitz(svg_string: str, *, fitz_module=None, size_w=None, size_h=None) -> str:
    """Interpolate at pixel centers through the native rectangle alpha mask."""
    return _expand_bezier_linear_gradients_for_fitz(svg_string, fitz_module=fitz_module,
                                                   size_w=size_w, size_h=size_h, shape_kinds={'rect'})


def _expand_polygon_linear_gradients_for_fitz(svg_string: str) -> str:
    """Render simple native polygon gradients through privately clipped bands.

    PyMuPDF does not implement these paint servers. Clip each band geometrically
    so concave polygons remain vectors without relying on SVG clipPath support.
    Transforms, transparency and non-axis-aligned gradients are left untouched.
    """
    if 'linearGradient' not in svg_string or '<polygon' not in svg_string:
        return svg_string
    try:
        root = ET.fromstring(svg_string)
    except ET.ParseError:
        return svg_string
    namespace = '{http://www.w3.org/2000/svg}'
    gradients = {e.get('id'): e for e in root.iter() if e.tag.rsplit('}',1)[-1] == 'linearGradient'}
    changed = False

    def clip(points, axis, bound, greater):
        output = []
        for a, b in zip(points[-1:]+points[:-1], points):
            inside_a = a[axis] >= bound if greater else a[axis] <= bound
            inside_b = b[axis] >= bound if greater else b[axis] <= bound
            if inside_a != inside_b:
                t = (bound-a[axis])/(b[axis]-a[axis])
                output.append(tuple(a[i]+t*(b[i]-a[i]) for i in (0,1)))
            if inside_b:
                output.append(b)
        return output

    for parent in list(root.iter()):
        for index, polygon in reversed(list(enumerate(list(parent)))):
            if polygon.tag.rsplit('}',1)[-1] != 'polygon':
                continue
            match = re.fullmatch(r'url\(#([^)]+)\)', polygon.get('fill',''))
            gradient = gradients.get(match.group(1)) if match else None
            if gradient is None or any(k not in {'id','x1','y1','x2','y2','gradientUnits'} for k in gradient.attrib):
                continue
            if any(k not in {'id','points','fill','stroke','stroke-width','stroke-linejoin'} for k in polygon.attrib):
                continue
            try:
                numbers = [float(v) for v in re.split(r'[\s,]+',polygon.get('points','').strip())]
                points = list(zip(numbers[::2],numbers[1::2]))
                if len(numbers)%2 or len(points) < 3 or len(points) > 32 or not all(math.isfinite(v) for v in numbers):
                    continue
                xs, ys = zip(*points)
                x,y,w,h = min(xs),min(ys),max(xs)-min(xs),max(ys)-min(ys)
                if min(w,h) <= 0:
                    continue
                # The rectangle adapter implements coordinates, reversal and stops.
                # Restrict to a genuine axis-aligned, opaque paint server.
                if not (gradient.get('x1','0%') == gradient.get('x2','100%')
                        or gradient.get('y1','0%') == gradient.get('y2','0%')):
                    continue
                if any(s.get('stop-opacity','1') != '1' or set(s.attrib)-{'offset','stop-color'}
                       for s in gradient):
                    continue
                proxy = ET.Element(namespace+'svg')
                defs = ET.SubElement(proxy,namespace+'defs')
                paint = copy.deepcopy(gradient)
                vertical = gradient.get('x1','0%') == gradient.get('x2','100%')
                axis = 'y' if vertical else 'x'
                start,extent = (y,h) if vertical else (x,w)
                user_space = gradient.get('gradientUnits') == 'userSpaceOnUse'
                def coord(value):
                    if user_space:
                        reference = float(root.get('height' if vertical else 'width',extent))
                        return reference*float(value[:-1])/100 if value.endswith('%') else float(value)
                    return start+extent*(float(value[:-1])/100 if value.endswith('%') else float(value))
                low = coord(gradient.get(axis+'1','0%'))
                high = coord(gradient.get(axis+'2','100%' if not vertical else '0%'))
                if low == high:
                    continue
                for stop in paint:
                    offset = stop.get('offset','0')
                    fraction = float(offset[:-1])/100 if offset.endswith('%') else float(offset)
                    stop.set('offset',str((low+fraction*(high-low)-start)/extent))
                paint.set('gradientUnits','objectBoundingBox')
                paint.set('x1','0%'); paint.set('y1','0%')
                paint.set('x2','0%' if vertical else '100%')
                paint.set('y2','100%' if vertical else '0%')
                defs.append(paint)
                ET.SubElement(proxy,namespace+'rect',x=str(x),y=str(y),width=str(w),height=str(h),
                              fill=polygon.get('fill'))
                expanded = ET.fromstring(_expand_axis_aligned_linear_gradients_for_fitz(ET.tostring(proxy,encoding='unicode')))
                bands = [e for e in expanded if e.tag.rsplit('}',1)[-1] == 'rect']
                if not bands or bands[0].get('fill','').startswith('url('):
                    continue
            except (ValueError,TypeError):
                continue
            group = ET.Element(namespace+'g')
            if polygon.get('id'):
                group.set('id',polygon.get('id'))
            for band in bands:
                bx,by,bw,bh = (float(band.get(k,0)) for k in ('x','y','width','height'))
                piece = points
                for axis,bound,greater in ((0,bx,True),(0,bx+bw,False),(1,by,True),(1,by+bh,False)):
                    if piece:
                        piece = clip(piece,axis,bound,greater)
                if len(piece) >= 3:
                    ET.SubElement(group,namespace+'polygon',points=' '.join(f'{a:.6f},{b:.6f}' for a,b in piece),
                                  fill=band.get('fill'),stroke='none')
            outline = ET.SubElement(group,polygon.tag,{k:v for k,v in polygon.attrib.items() if k not in {'id','fill'}})
            outline.set('fill','none')
            parent.remove(polygon)
            parent.insert(index,group)
            changed = True
    return ET.tostring(root,encoding='unicode') if changed else svg_string


def _expand_centered_radial_gradients_for_fitz(svg_string: str) -> str:
    """Approximate centered radial ellipse fills in private renderer input.

    PyMuPDF's SVG reader does not reliably render radial paint servers. Native
    gradients stay in saved SVGs; concentric vector fills are only a rendering
    compatibility adapter. Unsupported off-center/transformed gradients stay
    untouched rather than silently changing their meaning.
    """
    if 'radialGradient' not in svg_string or 'url(#' not in svg_string:
        return svg_string
    ET.register_namespace('', 'http://www.w3.org/2000/svg')
    try:
        root = ET.fromstring(svg_string)
    except ET.ParseError:
        return svg_string
    gradients = {e.get('id'): e for e in root.iter() if e.tag.rsplit('}', 1)[-1] == 'radialGradient'}
    changed = False
    namespace = '{http://www.w3.org/2000/svg}'
    for parent in list(root.iter()):
        for index, ellipse in reversed(list(enumerate(list(parent)))):
            if ellipse.tag.rsplit('}', 1)[-1] not in ('circle', 'ellipse'):
                continue
            match = re.fullmatch(r'url\(#([^)]+)\)', ellipse.get('fill', ''))
            gradient = gradients.get(match.group(1)) if match else None
            if gradient is None or any(k not in {'id', 'cx', 'cy', 'r', 'gradientUnits', 'fx', 'fy'} for k in gradient.attrib):
                continue
            if (gradient.get('gradientUnits', 'objectBoundingBox') != 'objectBoundingBox'
                    or any(gradient.get(k, '50%') not in ('50%', '0.5') for k in ('cx', 'cy', 'r', 'fx', 'fy'))):
                continue
            try:
                cx, cy = float(ellipse.get('cx', '0')), float(ellipse.get('cy', '0'))
                rx = float(ellipse.get('rx', ellipse.get('r', '0')))
                ry = float(ellipse.get('ry', ellipse.get('r', '0')))
                stops = []
                for stop in gradient:
                    offset, color = stop.get('offset', '0'), stop.get('stop-color', '')
                    if stop.get('stop-opacity', '1') != '1' or not re.fullmatch(r'#[0-9a-fA-F]{6}', color):
                        raise ValueError('unsupported stop')
                    position = float(offset[:-1])/100 if offset.endswith('%') else float(offset)
                    stops.append((position, tuple(int(color[i:i+2], 16) for i in (1, 3, 5))))
                stops.sort()
                if rx <= 0 or ry <= 0 or len(stops) < 2 or any(not 0 <= p <= 1 for p, _ in stops):
                    continue
            except (ValueError, TypeError):
                continue
            group = ET.Element(namespace+'g', {k: v for k, v in ellipse.attrib.items()
                                               if k not in {'cx', 'cy', 'rx', 'ry', 'r', 'fill', 'stroke', 'stroke-width'}})
            rings = max(16, min(128, int(max(rx, ry)*4)))
            for ring in range(rings, 0, -1):
                position = (ring-.5)/rings
                left, right = stops[0], stops[-1]
                for i in range(1, len(stops)):
                    if position <= stops[i][0]:
                        left, right = stops[i-1], stops[i]
                        break
                ratio = max(0., min(1., (position-left[0])/max(1e-9, right[0]-left[0])))
                rgb = [round(a+(b-a)*ratio) for a, b in zip(left[1], right[1])]
                ET.SubElement(group, namespace+'ellipse', cx=f'{cx:g}', cy=f'{cy:g}',
                              rx=f'{rx*ring/rings:g}', ry=f'{ry*ring/rings:g}',
                              fill='#'+''.join(f'{v:02x}' for v in rgb), stroke='none')
            outline = ET.SubElement(group, ellipse.tag, {k: v for k, v in ellipse.attrib.items()
                                                        if k in {'cx', 'cy', 'rx', 'ry', 'r', 'stroke', 'stroke-width'}})
            outline.set('fill', 'none')
            parent.remove(ellipse)
            parent.insert(index, group)
            changed = True
    return ET.tostring(root, encoding='unicode') if changed else svg_string


def _has_unresolved_gradient_paint(svg):
    """Whether native gradient paint remains after the compatibility adapters."""
    if 'Gradient' not in svg:
        return False
    root = ET.fromstring(svg)
    gradient_ids = {node.get('id') for node in root.iter()
                    if node.tag.rsplit('}',1)[-1] in {'linearGradient','radialGradient'}}
    return any(reference in gradient_ids for node in root.iter()
               for value in node.attrib.values()
               for reference in re.findall(r'url\([\s\"\']*#([^\s\)\"\']+)',value))


@tracked_renderer
def render_svg_to_numpy_inprocess(
    svg_string: str,
    size_w: int,
    size_h: int,
    *,
    fitz_module,
    np_module,
    cv2_module,
    constrain_canvas=False,
    prefer_standards=False,
):
    """Render the declared SVG viewport without changing candidate geometry.

    Publication boundaries fit overflowing paint explicitly, then measure the
    fitted vector. A model renderer must preserve the coordinates it scores.
    """
    if fitz_module is None or np_module is None or cv2_module is None:
        return None

    svg_string = str(svg_string or "")
    if re.search(r"(?<![A-Za-z])(nan|inf)(?![A-Za-z])", svg_string, flags=re.IGNORECASE):
        return None

    if 'data-svg-component=' in svg_string:
        # Native donor gradients and viewport clips need the same faithful
        # renderer during matching, final export and GUI revalidation.
        from src.iCCModules.imageCompositeConverterSvgComponents import render_components
        return cv2_module.cvtColor(render_components(svg_string, size_w, size_h), cv2_module.COLOR_RGB2BGR)

    from src.iCCModules.imageCompositeConverterCanvas import contain_svg
    try:
        # size_w/size_h may be a supersampled render, not the source canvas.
        # Constrain intrinsic SVG coordinates before choosing raster resolution.
        if constrain_canvas:
            svg_string = contain_svg(svg_string)
    except (ValueError, ET.ParseError):
        try:
            svg_string = contain_svg(svg_string, size_w, size_h)
        except (ValueError, ET.ParseError):
            return None

    installed_text = re.search(r'<(?:[\w.-]+:)?text(?:\s|>)', svg_string)
    if (prefer_standards and (installed_text or (os.name == 'nt'
            and re.search(r'<(?:[\w.-]+:)?(?:linearGradient|radialGradient)(?:\s|>)', svg_string)))):
        from src.iCCModules.imageCompositeConverterSystemFonts import render_system_fonts
        pixels = render_system_fonts(svg_string, size_w, size_h)
        if pixels is not None:
            return pixels

    from src.iCCModules.imageCompositeConverterCanvas import without_redundant_viewport_crop
    renderer_svg = inline_simple_svg_styles(without_redundant_viewport_crop(svg_string))
    renderer_svg = normalize_dashed_rectangles(renderer_svg)
    renderer_svg = normalize_dashed_lines(renderer_svg)
    renderer_svg = _resolve_local_gradient_references(renderer_svg)
    # Route native polygons through the same closed-path paint adapter before
    # measuring candidates. The polygon-only adapter handles axis-aligned
    # gradients; diagonal gradients otherwise reach MuPDF as solid black.
    renderer_svg = _close_polygons_for_fitz(renderer_svg)
    renderer_svg = _expand_rect_linear_gradients_for_fitz(renderer_svg,fitz_module=fitz_module,size_w=size_w,size_h=size_h)
    renderer_svg = _expand_axis_aligned_linear_gradients_for_fitz(renderer_svg)
    renderer_svg = _expand_bezier_linear_gradients_for_fitz(renderer_svg,fitz_module=fitz_module,size_w=size_w,size_h=size_h)
    renderer_svg = _expand_polygon_linear_gradients_for_fitz(renderer_svg)
    renderer_svg = _expand_centered_radial_gradients_for_fitz(renderer_svg)
    renderer_svg = _normalize_rounded_rectangles_for_fitz(renderer_svg)
    renderer_svg = _close_polygons_for_fitz(renderer_svg)
    # The adapters deliberately support only proven subsets. MuPDF paints
    # remaining native gradient references black; that is not a measurement
    # of the candidate. Use the existing standards renderer for the full SVG.
    # In particular editor metadata and affine paint/object transforms must
    # never turn a good supplied template into a falsely poor search start.
    if _has_unresolved_gradient_paint(renderer_svg):
        from src.iCCModules.imageCompositeConverterSvgComponents import render_components
        pixels = render_components(svg_string,size_w,size_h)
        return None if pixels is None else cv2_module.cvtColor(pixels,cv2_module.COLOR_RGB2BGR)
    attempts = [renderer_svg]
    normalized_svg = re.sub(r">\s+<", "><", renderer_svg.strip())
    if normalized_svg and normalized_svg != renderer_svg:
        attempts.append(normalized_svg)

    for candidate_svg in attempts:
        global _INPROCESS_RENDER_COUNT
        page = None
        pix = None
        try:
            # This is SVG, including valid roots such as <ns0:svg>. PDF-mode
            # content sniffing happens to accept plain <svg> but rejects the
            # prefixed equivalent before any geometry can be evaluated.
            with fitz_module.open("svg", candidate_svg.encode("utf-8")) as doc:
                page = doc.load_page(0)
                zoom_x = size_w / page.rect.width if page.rect.width > 0 else 1
                zoom_y = size_h / page.rect.height if page.rect.height > 0 else 1
                mat = fitz_module.Matrix(zoom_x, zoom_y)
                pix = page.get_pixmap(matrix=mat, alpha=True)
            rgba = np_module.frombuffer(pix.samples, dtype=np_module.uint8).reshape(pix.h, pix.w, 4).astype(np_module.float32)
            rgb = rgba[:, :, :3]
            alpha = (rgba[:, :, 3:4] / 255.0)
            composited = rgb + (255.0 * (1.0 - alpha))
            composited = np_module.clip(composited, 0.0, 255.0)
            img = composited.astype(np_module.uint8)
            return cv2_module.cvtColor(img, cv2_module.COLOR_RGB2BGR)
        except Exception:
            continue
        finally:
            if pix is not None:
                del pix
            if page is not None:
                del page
            _INPROCESS_RENDER_COUNT += 1
            if _INPROCESS_RENDER_COUNT % _INPROCESS_GC_PERIOD == 0:
                gc.collect()
    return None


@tracked_renderer
def render_svg_to_numpy_via_subprocess(
    svg_string: str,
    size_w: int,
    size_h: int,
    *,
    np_module,
    timeout_sec: float,
    status_callback=None,
):
    if np_module is None:
        return None
    if os.environ.get('IMAGE_CONVERTER_REUSE_RENDER_WORKER', '').strip().lower() in {'1', 'true', 'yes', 'on'}:
        from src.iCCModules.imageCompositeConverterRenderWorker import render_svg_to_numpy_via_worker
        return render_svg_to_numpy_via_worker(svg_string, size_w, size_h,
            np_module=np_module, timeout_sec=timeout_sec, status_callback=status_callback)
    payload = json.dumps(
        {"svg": str(svg_string or ""), "w": int(size_w), "h": int(size_h)},
        ensure_ascii=False,
    ).encode("utf-8")
    cmd = [sys.executable, "-m", "src.imageCompositeConverter", "--_render-svg-subprocess"]
    child_env = os.environ.copy()
    pythonpath_entries: list[str] = []
    for entry in sys.path:
        if not entry:
            entry = os.getcwd()
        if entry and entry not in pythonpath_entries:
            pythonpath_entries.append(entry)
    existing_pythonpath = child_env.get("PYTHONPATH", "")
    if existing_pythonpath:
        for entry in existing_pythonpath.split(os.pathsep):
            if entry and entry not in pythonpath_entries:
                pythonpath_entries.append(entry)
    child_env["PYTHONPATH"] = os.pathsep.join(pythonpath_entries)
    anchor_test_active = "test_ac08_semantic_anchor_variants_convert_without_failed_svg" in str(
        os.environ.get("PYTEST_CURRENT_TEST", "")
    )
    global _SUBPROCESS_RENDER_CALL_ID
    _SUBPROCESS_RENDER_CALL_ID += 1
    call_id = int(_SUBPROCESS_RENDER_CALL_ID)
    debug_render_timeout = (
        os.environ.get("ICC_DEBUG_RENDER_TIMEOUT", "").strip().lower() in {"1", "true", "yes", "on"}
        or "pytest" in sys.modules
    )
    started = time.monotonic()
    try:
        completed = subprocess.run(
            cmd,
            input=payload,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
            timeout=timeout_sec,
            env=child_env,
        )
    except subprocess.TimeoutExpired:
        elapsed = time.monotonic() - started
        _SUBPROCESS_RENDER_AGG["calls"] += 1
        _SUBPROCESS_RENDER_AGG["timeouts"] += 1
        _SUBPROCESS_RENDER_AGG["elapsed_sum"] += float(elapsed)
        if debug_render_timeout:
            print(
                (
                    "[ICC_RENDER_TIMEOUT] render subprocess exceeded timeout "
                    f"({elapsed:.2f}s > {timeout_sec:.2f}s, size={size_w}x{size_h}, payload_bytes={len(payload)})"
                ),
                file=sys.stderr,
                flush=True,
            )
        if anchor_test_active:
            print(
                "[ANCHOR_DEBUG] render_probe "
                f"call_id={call_id} status=timeout timeout_sec={timeout_sec:.2f} "
                f"size={size_w}x{size_h} payload_bytes={len(payload)} elapsed={elapsed:.2f}s",
                flush=True,
            )
        if status_callback is not None:
            status_callback("timeout")
        return None
    except Exception:
        if status_callback is not None:
            status_callback("error")
        return None
    elapsed = time.monotonic() - started
    _SUBPROCESS_RENDER_AGG["calls"] += 1
    _SUBPROCESS_RENDER_AGG["elapsed_sum"] += float(elapsed)
    if elapsed > 1.0:
        _SUBPROCESS_RENDER_AGG["slow_calls"] += 1
    if anchor_test_active:
        print(
            "[ANCHOR_DEBUG] render_probe "
            f"call_id={call_id} status=done returncode={completed.returncode} timeout_sec={timeout_sec:.2f} "
            f"size={size_w}x{size_h} payload_bytes={len(payload)} elapsed={elapsed:.2f}s",
            flush=True,
        )
    if _SUBPROCESS_RENDER_AGG["calls"] % 25 == 0 and anchor_test_active:
        calls = int(_SUBPROCESS_RENDER_AGG["calls"])
        mean_elapsed = float(_SUBPROCESS_RENDER_AGG["elapsed_sum"]) / float(max(1, calls))
        print(
            "[ANCHOR_DEBUG] render_probe_aggregate "
            f"calls={calls} slow_calls_gt_1s={int(_SUBPROCESS_RENDER_AGG['slow_calls'])} "
            f"timeouts={int(_SUBPROCESS_RENDER_AGG['timeouts'])} mean_elapsed={mean_elapsed:.2f}s",
            flush=True,
        )
    if completed.returncode != 0 or not completed.stdout:
        if status_callback is not None:
            status_callback("error")
        return None
    try:
        response = json.loads(completed.stdout.decode("utf-8"))
    except Exception:
        if status_callback is not None:
            status_callback("error")
        return None
    if not isinstance(response, dict) or not response.get("ok", False):
        if status_callback is not None:
            status_callback("error")
        return None
    try:
        w = int(response["w"])
        h = int(response["h"])
        raw = base64.b64decode(str(response["data"]).encode("ascii"))
        return np_module.frombuffer(raw, dtype=np_module.uint8).reshape(h, w, 3).copy()
    except Exception:
        return None
