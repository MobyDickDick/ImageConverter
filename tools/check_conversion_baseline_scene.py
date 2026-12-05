"""Bounded external geometric witnesses; paint is checked by separate renderers.

No converter imports, inferred description counts, SVG IDs or data roles.
Unsupported curves/encodings are unverified, never evidence of missing objects.
This diagnoses the frozen inventories/relations, not arbitrary SVG equivalence.
"""
from __future__ import annotations

from collections import Counter
import re
from xml.etree import ElementTree as ET

import numpy as np

from tools.check_native_scene import NUMBER, numbers, scalar, transform


def straight_path(data):
    tokens = re.findall(r'[A-Za-z]|'+NUMBER, data)
    if re.sub(r'[A-Za-z]|'+NUMBER, '', data).strip(' ,\t\r\n'):
        raise ValueError('Malformed path')
    points, current, command, closed = [], np.zeros(2), None, False
    index = 0
    while index < len(tokens):
        if tokens[index].isalpha():
            command = tokens[index]
            index += 1
        if command is None or command.upper() not in {'M', 'L', 'H', 'V', 'Z'}:
            raise ValueError('Curved or unsupported path')
        if command.upper() == 'Z':
            closed = True
            if index != len(tokens):
                raise ValueError('Compound paths unverified')
            break
        count = 2 if command.upper() in {'M', 'L'} else 1
        values = [float(v) for v in tokens[index:index+count]]
        if len(values) != count:
            raise ValueError('Truncated path')
        index += count
        if command.upper() in {'M', 'L'}:
            point = np.array(values)+(current if command.islower() else 0)
        else:
            point = current.copy()
            axis = 0 if command.upper() == 'H' else 1
            point[axis] = values[0]+(current[axis] if command.islower() else 0)
        if command.upper() == 'M' and points:
            raise ValueError('Compound paths unverified')
        points.append(point)
        current = point
        if command.upper() == 'M':
            command = 'l' if command.islower() else 'L'
    if len(points) > 2 and np.allclose(points[0], points[-1]):
        points.pop()
        closed = True
    if len(points) < 2:
        raise ValueError('Empty or degenerate path')
    return np.array(points), closed


def extract_geometry(svg, size):
    if len(svg) > 1000000 or '<!DOCTYPE' in svg.upper() or '<!ENTITY' in svg.upper():
        raise ValueError('Unsafe/excessive XML')
    root = ET.fromstring(svg)
    for node in root.iter():
        if node.get('stop-opacity') not in (None, '1', '1.0') or 'stop-opacity' in node.get('style', ''):
            raise ValueError('Gradient transparency requires visibility annotation')
    width, height = size
    view = numbers(root.get('viewBox', f'0 0 {width} {height}'))
    if len(view) != 4 or min(view[2:]) <= 0:
        raise ValueError('Invalid viewBox')
    if root.get('preserveAspectRatio', 'xMidYMid meet') not in {'xMidYMid', 'xMidYMid meet'}:
        raise ValueError('Unverified viewport alignment')
    scale = min(width/view[2], height/view[3])
    matrix = np.array([[scale, 0, (width-scale*view[2])/2-scale*view[0]],
                       [0, scale, (height-scale*view[3])/2-scale*view[1]], [0, 0, 1.]])
    objects = []

    def walk(node, parent, inherited):
        tag = node.tag.rsplit('}', 1)[-1]
        if tag in {'defs', 'metadata', 'title', 'desc'}:
            return
        if any(node.get(k) for k in ('clip-path', 'mask', 'filter')):
            raise ValueError('Clipped/filtered geometry unverified')
        if node.get('class'):
            raise ValueError('External/class CSS unverified')
        style = dict(inherited)
        for clause in node.get('style', '').split(';'):
            if ':' in clause:
                key, value = clause.split(':', 1)
                style[key.strip()] = value.strip()
        style.update({k: node.get(k) for k in ('fill', 'stroke', 'stroke-width', 'display', 'opacity',
            'visibility', 'clip-path', 'mask', 'filter', 'fill-opacity', 'stroke-opacity') if node.get(k) is not None})
        if any(style.get(k, 'none') != 'none' for k in ('clip-path', 'mask', 'filter')):
            raise ValueError('CSS-clipped/filtered geometry unverified')
        if style.get('visibility', 'visible') != 'visible':
            raise ValueError('Hidden geometry cannot prove a visible required object')
        if any(float(style.get(k, '1')) != 1 for k in ('fill-opacity', 'stroke-opacity')):
            raise ValueError('Paint transparency requires visibility annotation')
        if style.get('display') == 'none' or float(style.get('opacity', '1')) == 0:
            return
        if float(style.get('opacity', '1')) != 1:
            raise ValueError('Partial opacity requires visibility annotation')
        current = parent@transform(node.get('transform', ''))
        mapped = lambda p: (np.c_[np.array(p), np.ones(len(p))]@current.T)[:, :2]
        points, closed, radius = None, True, None
        if tag == 'circle':
            points = mapped([[scalar(node.get('cx', 0)), scalar(node.get('cy', 0))]])
            radius = scalar(node.get('r', 0))*np.linalg.norm(current[:2, 0])
            kind = 'circle'
        elif tag == 'rect':
            x, y, w, h = [scalar(node.get(k, 0)) for k in ('x', 'y', 'width', 'height')]
            if float(node.get('rx', 0)) or float(node.get('ry', 0)):
                raise ValueError('Rounded rectangles unverified')
            points = mapped([[x, y], [x+w, y], [x+w, y+h], [x, y+h]])
        elif tag == 'line':
            points = mapped([[scalar(node.get('x1', 0)), scalar(node.get('y1', 0))],
                             [scalar(node.get('x2', 0)), scalar(node.get('y2', 0))]])
            closed = False
        elif tag in {'polygon', 'polyline'}:
            points = mapped(np.array(numbers(node.get('points', ''))).reshape(-1, 2))
            closed = tag == 'polygon'
        elif tag == 'path':
            raw, closed = straight_path(node.get('d', ''))
            points = mapped(raw)
        elif tag not in {'svg', 'g'}:
            raise ValueError('Unsupported native element: '+tag)
        if points is not None:
            if style.get('fill', 'black') == 'none' and style.get('stroke', 'none') == 'none':
                raise ValueError('Invisible geometry cannot prove a required object')
            if radius is None:
                if not closed and len(points) == 2:
                    kind = 'line'
                elif closed and len(points) == 3:
                    kind = 'triangle'
                elif closed and len(points) == 4:
                    edges = np.roll(points, -1, axis=0)-points
                    lengths = np.linalg.norm(edges, axis=1)
                    if min(lengths) <= 0 or abs(edges[0]@edges[1]) > 1e-4*max(lengths)**2:
                        raise ValueError('Nonrectangular quadrilateral unverified')
                    kind = 'square' if np.allclose(lengths, lengths[0], rtol=1e-4, atol=1e-4) else 'rect'
                else:
                    raise ValueError('Segmented or unsupported native object')
            if kind == 'line' and (style.get('stroke', 'none') == 'none'
                    or scalar(style.get('stroke-width', '1')) <= 0
                    or np.linalg.norm(points[1]-points[0]) <= 1e-9):
                raise ValueError('Invisible line cannot prove a required object')
            if kind in {'rect', 'square'} and style.get('stroke', 'none') == 'none' and np.allclose(
                    [*points.min(axis=0), *points.max(axis=0)], [0, 0, width, height], atol=1e-4):
                pass  # Explicit full-canvas background, not an inferred object.
            else:
                objects.append(dict(kind=kind, points=points, radius=radius))
        if len(objects) > 48:
            raise ValueError('Too many native objects')
        for child in node:
            walk(child, current, style)

    walk(root, matrix, dict(fill='black', stroke='none'))
    return objects


def relation_witness(name, objects, tolerance):
    by_kind = {kind: [o for o in objects if o['kind'] == kind]
               for kind in ('square', 'triangle', 'line', 'circle')}
    lines = [o['points'] for o in by_kind['line']]
    near = lambda a, b: np.linalg.norm(np.array(a)-np.array(b)) <= tolerance
    squares = [o['points'] for o in by_kind['square']]
    triangles = [o['points'] for o in by_kind['triangle']]
    shared = []
    if len(triangles) == 2:
        shared = [a for a in triangles[0] for b in triangles[1] if near(a, b)]
    if name == 'two_triangles_share_vertex':
        return len(shared) == 1
    if name == 'head_stem_to_shared_vertex':
        if len(squares) != 1 or len(shared) != 1:
            return False
        edge = squares[0][np.argsort(squares[0][:, 0])[-2:]].mean(axis=0)
        return any((near(a, edge) and near(b, shared[0])) or
                   (near(b, edge) and near(a, shared[0])) for a, b in lines)
    if name == 'square_diagonals':
        if len(squares) != 1:
            return False
        p = squares[0]
        return all(any((near(a, u) and near(b, v)) or (near(a, v) and near(b, u))
                       for a, b in lines) for u, v in (p[[0, 2]], p[[1, 3]]))
    if name == 'stem_at_square_bottom_midpoint':
        if len(squares) != 1 or len(lines) != 1:
            return False
        edge = squares[0][np.argsort(squares[0][:, 1])[-2:]].mean(axis=0)
        a, b = lines[0]
        return ((near(a, edge) and b[1] > edge[1] and abs(b[0]-edge[0]) <= tolerance) or
                (near(b, edge) and a[1] > edge[1] and abs(a[0]-edge[0]) <= tolerance))
    if name in {'two_chords_on_circle', 'inner_tee'}:
        if len(by_kind['circle']) != 1:
            return False
        circle = by_kind['circle'][0]
        center, radius = circle['points'][0], circle['radius']
        chords = [p for p in lines if all(abs(np.linalg.norm(q-center)-radius) <= tolerance for q in p)]
        if name == 'two_chords_on_circle':
            return len(chords) == 2
        interior = [p for p in lines if all(np.linalg.norm(q-center) < radius-tolerance for q in p)]
        return any(abs(a[0, 1]-a[1, 1]) <= tolerance and abs(b[0, 0]-b[1, 0]) <= tolerance
                   and any(near(q, a.mean(axis=0)) for q in b)
                   for a in interior for b in interior if a is not b)
    raise ValueError('Unimplemented annotated relation: '+name)


def check(svg, size, expected):
    if not expected or expected.get('inventory') is None:
        return dict(status='unverified', passed=False, gaps=['No complete external annotation'])
    try:
        objects = extract_geometry(svg, size)
        actual = dict(Counter(o['kind'] for o in objects))
        relations = {name: bool(relation_witness(name, objects, min(size)*.04))
                     for name in expected['relations']}
        passed = actual == expected['inventory'] and all(relations.values())
        return dict(status='passed' if passed else 'failed', passed=passed,
                    inventory=actual, expected=expected['inventory'], relations=relations,
                    tolerance_fraction=.04, gaps=[])
    except (ValueError, ET.ParseError, TypeError) as exc:
        return dict(status='unverified', passed=False, gaps=[str(exc)])
