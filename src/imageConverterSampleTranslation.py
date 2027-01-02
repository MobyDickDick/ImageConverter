"""Fit local placements without changing the shape of native template parts."""
import copy
import time
from xml.etree import ElementTree as ET

import numpy as np


def _placement_scene(svg, width, height, *, deadline=None):
    """Native parts and their display-space connections, independent of IDs."""
    from src.iCCModules.imageCompositeConverterDescriptionScene import native_scene_geometry
    from src.iCCModules.imageCompositeConverterCanvas import _dimensions, _mapping
    from src.iCCModules.imageCompositeConverterArrowAssertions import _compose, _transform
    from src.iCCModules.imageCompositeConverterRepresentation import path_points
    from src.imageConverterTemplateTopology import _segments, _contacts, _point_inside

    root = ET.fromstring(svg)
    nodes = list(root.iter())
    indices = {id(node): i for i, node in enumerate(nodes)}
    matrices = {}
    full_matrices = {}
    parents = {}
    cw, ch, view = _dimensions(root, width, height)
    sx, sy, ox, oy = _mapping(root, cw, ch, view)

    def visit(node, parent):
        full = _compose(parent, _transform(node.get('transform', '')))
        a, b, c, d, _, _ = parent
        matrices[indices[id(node)]] = np.array([[a, c], [b, d]])
        parents[indices[id(node)]] = np.array([[a, c, parent[4]], [b, d, parent[5]], [0., 0., 1.]])
        a, b, c, d, _, _ = full
        full_matrices[indices[id(node)]] = np.array([[a, c], [b, d]])
        for child in node:
            visit(child, full)

    visit(root, (sx, 0., 0., sy, ox, oy))
    for i, node in enumerate(nodes):
        node.set('data-placement-index', str(i))
    try:
        shapes = native_scene_geometry(ET.tostring(root, encoding='unicode'),
            viewport=(width, height), ignore_canvas_background=True, include_nodes=True)
    except (ValueError, TypeError, KeyError):
        return
    records = []
    for shape in shapes:
        node = shape.get('_node')
        if node is None or node.get('data-placement-index') is None or 'text' in shape['kinds']:
            continue
        index = int(node.get('data-placement-index'))
        points = np.asarray(_segments(shape)).reshape(-1, 2)
        records.append((index, shape, points))
    groups = []
    for index, shape, points in records:
        if deadline is not None and time.monotonic() >= deadline:
            return None
        group = [index]
        if 'line' not in shape['kinds']:
            # A crossed panel must move with its contained diagonals. External
            # connectors are left to their own fitter and the contact gates.
            lo, hi = points.min(axis=0), points.max(axis=0)
            rim = .5*np.sqrt(max(0., np.linalg.eigvalsh(shape.get('stroke_tensor', np.zeros((2, 2)))).max()))
            edges = np.asarray(_segments(shape))
            for j, other, p in records:
                if deadline is not None and time.monotonic() >= deadline:
                    return None
                if j == index or 'line' not in other['kinds']:
                    continue
                if not (np.all(p >= lo-rim-1e-6) and np.all(p <= hi+rim+1e-6)):
                    continue
                samples = p[0]+np.linspace(0, 1, 9)[:, None]*(p[-1]-p[0])
                if all(_point_inside(point, edges) or _contacts([(point, point)], list(edges), rim+1e-6)
                       for point in samples):
                    group.append(j)
        attachments = []
        if 'line' not in shape['kinds']:
            edges = _segments(shape)
            rim = .5*np.sqrt(max(0., np.linalg.eigvalsh(shape.get('stroke_tensor', np.zeros((2, 2)))).max()))
            for j, other, _ in records:
                tag = nodes[j].tag.rsplit('}', 1)[-1]
                if j in group or 'line' not in other['kinds'] or len(other.get('points', [])) != 2:
                    continue
                if tag == 'path':
                    paths = path_points(nodes[j])
                    if len(paths) != 1 or paths[0][1] or len(paths[0][0]) != 2:
                        continue
                elif tag != 'line':
                    continue
                thickness = .5*np.sqrt(max(0., np.linalg.eigvalsh(other['stroke_tensor']).max()))
                for endpoint, point in enumerate(other['points']):
                    if _contacts([(point, point)], edges, rim+thickness+.1):
                        attachments.append((j, endpoint))
        if (group, attachments) not in groups:
            groups.append((group, attachments))
    for node in nodes:
        node.attrib.pop('data-placement-index', None)
    return root, records, groups, parents, matrices, full_matrices


def fit_translations(svg, width, height, consider, *, deadline, session):
    from src.iCCModules.imageCompositeConverterRepresentation import path_points
    scene = _placement_scene(svg, width, height, deadline=deadline)
    if scene is None:
        return
    root, records, groups, parents, matrices, full_matrices = scene
    best = consider(ET.tostring(root, encoding='unicode'))
    if best is None:
        return
    for step in (1., .5, .25, .125):
        for group, attachments in groups:
            for axis in (0, 1):
                for sign in (-1, 1):
                    if time.monotonic() >= deadline or session.reason():
                        return
                    candidate = copy.deepcopy(root)
                    elements = list(candidate.iter())
                    try:
                        for index in group:
                            shift = np.linalg.solve(matrices[index], np.eye(2)[axis]*sign*step)
                            node = elements[index]
                            node.set('transform', f'translate({shift[0]:.12g} {shift[1]:.12g}) '
                                     + node.get('transform', ''))
                        # Move just the attached endpoint in the connector's
                        # own coordinates. Its far endpoint and stroke remain
                        # fixed; the ordinary contact/visibility gates decide
                        # whether the resulting connection is admissible.
                        for index, endpoint in attachments:
                            shift = np.linalg.solve(full_matrices[index], np.eye(2)[axis]*sign*step)
                            node = elements[index]
                            if node.tag.rsplit('}', 1)[-1] == 'path':
                                points = np.array(path_points(node)[0][0], copy=True)
                                points[endpoint] += shift
                                node.set('d', 'M %.12g %.12g L %.12g %.12g' % tuple(points.ravel()))
                            else:
                                for key, delta in zip((f'x{endpoint+1}', f'y{endpoint+1}'), shift):
                                    node.set(key, f'{float(node.get(key,"0"))+delta:.12g}')
                    except np.linalg.LinAlgError:
                        continue
                    loss = consider(ET.tostring(candidate, encoding='unicode'))
                    if loss is not None and loss < best-1e-12:
                        best, root = loss, candidate
