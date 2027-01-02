"""Bounded native shape, placement and paint fitting in displayed pixel units.

The caller owns description, topology, visibility and checkpoint validation.
Exploration follows pixel error, rather than the discontinuous contour score;
only the caller's independently checked candidates can become deliverables.
"""
import copy
import time
from xml.etree import ElementTree as ET

import numpy as np
from PIL import ImageColor

from src.imageConverterSampleTranslation import _placement_scene
from src.iCCModules.imageCompositeConverterArrowAssertions import _transform
from src.iCCModules.imageCompositeConverterRepresentation import path_points


def _matrix(node):
    a, b, c, d, x, y = _transform(node.get('transform', ''))
    return np.array([[a, c, x], [b, d, y], [0., 0., 1.]])


def _pose(root, group, attachments, parents, change):
    candidate = copy.deepcopy(root)
    nodes = list(candidate.iter())
    for index in group:
        node = nodes[index]
        local = np.linalg.solve(parents[index], change @ parents[index]) @ _matrix(node)
        a, c, x = local[0]; b, d, y = local[1]
        node.set('transform', f'matrix({a:.12g} {b:.12g} {c:.12g} {d:.12g} {x:.12g} {y:.12g})')
    for index, endpoint in attachments:
        node = nodes[index]
        tag = node.tag.rsplit('}', 1)[-1]
        if tag == 'path':
            points = np.array(path_points(node)[0][0], copy=True)
        else:
            points = np.array([[float(node.get(k, '0')) for k in ('x1', 'y1')],
                               [float(node.get(k, '0')) for k in ('x2', 'y2')]])
        full = parents[index] @ _matrix(node)
        local = np.linalg.solve(full, change @ full)
        points[endpoint] = (local @ np.r_[points[endpoint], 1.])[:2]
        if tag == 'path':
            node.set('d', 'M %.12g %.12g L %.12g %.12g' % tuple(points.ravel()))
        else:
            for key, value in zip(('x1', 'y1', 'x2', 'y2'), points.ravel()):
                node.set(key, f'{value:.12g}')
    return candidate


def fit_local_template(svg, width, height, consider, *, deadline, session):
    """Propose uniform local scales, attached translations and native paint.

    No raster pixels, filenames, semantic IDs or model families are inspected.
    Invalid proposals return None from consider; accepted loss is finite MSE.
    """
    stats = dict(proposals=0, accepted=0)
    if time.monotonic() >= deadline or session.reason():
        return stats
    scene = _placement_scene(svg, width, height, deadline=deadline)
    if scene is None:
        return stats
    root, records, groups, parents, _, _ = scene
    if not records:
        return stats
    anchors = {i: points.mean(axis=0) for i, _, points in records}
    from src.iCCModules.imageCompositeConverterSceneProgram import triangle_apex
    from src.imageConverterTemplateTopology import _segments
    original_nodes = list(root.iter())
    triangle_axes = {}
    for index, shape, _ in records:
        if 'triangle' not in shape['kinds']:
            continue
        points = np.asarray(shape['points'])
        if len(points) != 3:
            continue
        contacts = [edge for _, other, _ in records if other is not shape for edge in _segments(other)]
        tip = triangle_apex(points, contacts)
        direction = points[tip]-np.delete(points, tip, axis=0).mean(axis=0)
        length = np.linalg.norm(direction)
        if length > 1e-12:
            unit = direction/length
            triangle_axes[index] = (points[tip], unit, parents[index] @ _matrix(original_nodes[index]))
    all_parts = list(dict.fromkeys(i for i, _, _ in records))
    groups = [(group, attached, False) for group, attached in groups]
    # Small shared corrections after local fitting retain exact inter-part
    # directions when an individual lateral connector move would be invalid.
    groups.append((all_parts, [], True))
    best = consider(ET.tostring(root, encoding='unicode'))
    if best is None or not np.isfinite(best):
        return stats

    def stopped():
        return time.monotonic() >= deadline or bool(session.reason())

    def evaluate(candidate):
        nonlocal root, best
        stats['proposals'] += 1
        loss = consider(ET.tostring(candidate, encoding='unicode'))
        if loss is not None and np.isfinite(loss) and loss < best-1e-12:
            root, best = candidate, loss
            stats['accepted'] += 1
            return True
        return False

    for cycle in range(3):
        previous_accepts = stats['accepted']
        for position, scale, paint in [(1., .10, 16), (.5, .05, 8), (.25, .02, 4),
                                        (.125, .01, 2), (.0625, .005, 1), (.03125, .0025, 1)]:
            for _ in range(3):
                changed = False
                for group, attached, shared in groups:
                    axes = ((0, 1) if shared else (0, 1, 2, 3, 4, 5)
                            if group[0] in triangle_axes else (0, 1, 2))
                    for axis in axes:
                        for sign in (-1, 1):
                            if stopped():
                                return stats
                            change = np.eye(3)
                            if axis < 2:
                                change[axis, 2] = sign*(min(position, .25) if shared else position)
                            elif axis == 2:
                                factor = 1+sign*scale
                                change[:2, :2] *= factor
                                change[:2, 2] = anchors[group[0]]*(1-factor)
                            else:
                                tip, unit, original_full = triangle_axes[group[0]]
                                if axis == 4:
                                    unit = np.array([-unit[1], unit[0]])
                                node = list(root.iter())[group[0]]
                                current = parents[group[0]] @ _matrix(node)
                                pivot = (current @ np.linalg.solve(original_full, np.r_[tip, 1.]))[:2]
                                if axis == 5:
                                    angle = sign*scale
                                    c, s = np.cos(angle), np.sin(angle)
                                    change[:2, :2] = [[c, -s], [s, c]]
                                else:
                                    change[:2, :2] += sign*scale*np.outer(unit, unit)
                                change[:2, 2] = pivot-change[:2, :2]@pivot
                            try:
                                candidate = _pose(root, group, attached, parents, change)
                            except np.linalg.LinAlgError:
                                continue
                            changed |= evaluate(candidate)
                for index, _, _ in records:
                    for attribute in ('fill', 'stroke', 'stroke-width'):
                        node = list(root.iter())[index]
                        if attribute == 'stroke-width':
                            if attribute not in node.attrib:
                                continue
                            channels = [None]
                        else:
                            try:
                                rgb = np.array(ImageColor.getrgb(node.get(attribute, '')))
                            except ValueError:
                                continue
                            if len(rgb) != 3:
                                continue
                            channels = [None] if np.ptp(rgb) <= 2 else range(3)
                        for channel in channels:
                            for sign in (-1, 1):
                                if stopped():
                                    return stats
                                candidate = copy.deepcopy(root)
                                node = list(candidate.iter())[index]
                                if attribute == 'stroke-width':
                                    full = parents[index] @ _matrix(node)
                                    unit = float(np.linalg.svd(full[:2, :2], compute_uv=False).max())
                                    if node.get('vector-effect') == 'non-scaling-stroke':
                                        unit = 1.
                                    try:
                                        value = float(node.get(attribute))+sign*position*.25/max(unit, 1e-12)
                                    except ValueError:
                                        continue
                                    if value <= 0:
                                        continue
                                    node.set(attribute, f'{value:.12g}')
                                else:
                                    rgb = np.array(ImageColor.getrgb(node.get(attribute)))
                                    delta = np.ones(3) if channel is None else np.eye(3)[channel]
                                    rgb = np.clip(rgb+sign*paint*delta, 0, 255).astype(int)
                                    node.set(attribute, '#%02x%02x%02x' % tuple(rgb))
                                changed |= evaluate(candidate)
                for index, shape, _ in records:
                    if 'line' not in shape['kinds'] or len(shape.get('points', [])) != 2:
                        continue
                    original = list(root.iter())[index]
                    tag = original.tag.rsplit('}', 1)[-1]
                    if tag not in {'line', 'path'}:
                        continue
                    if tag == 'path':
                        paths = path_points(original)
                        if len(paths) != 1 or paths[0][1] or len(paths[0][0]) != 2:
                            continue
                    for endpoint in (0, 1):
                        for axis in (0, 1):
                            for sign in (-1, 1):
                                if stopped():
                                    return stats
                                candidate = copy.deepcopy(root)
                                node = list(candidate.iter())[index]
                                full = parents[index] @ _matrix(node)
                                try:
                                    shift = np.linalg.solve(full[:2, :2], np.eye(2)[axis]*sign*position)
                                except np.linalg.LinAlgError:
                                    continue
                                if tag == 'path':
                                    points = np.array(path_points(node)[0][0], copy=True)
                                    points[endpoint] += shift
                                    node.set('d', 'M %.12g %.12g L %.12g %.12g' % tuple(points.ravel()))
                                else:
                                    for key, delta in zip((f'x{endpoint+1}', f'y{endpoint+1}'), shift):
                                        node.set(key, f'{float(node.get(key,"0"))+delta:.12g}')
                                changed |= evaluate(candidate)
                if not changed:
                    break
        if stats['accepted'] == previous_accepts:
            break
    return stats


def fit_fill_gradients(svg, target, render_fn, consider, *, deadline, session):
    """Fit a single analytic linear fill per native part, using visible alpha.

    Black/white probes recover occlusion coverage; only a geometric gradient
    with two RGB stops is proposed. Raster data is never embedded in the SVG.
    """
    height, width = target.shape[:2]
    stats = dict(proposals=0, accepted=0)
    if time.monotonic() >= deadline or session.reason():
        return stats
    scene = _placement_scene(svg, width, height, deadline=deadline)
    if scene is None:
        return stats
    root, records, _, parents, _, _ = scene
    best = consider(ET.tostring(root, encoding='unicode'))
    if best is None:
        return stats
    yy, xx = np.mgrid[:height, :width]
    reference = target.astype(float)
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import candidate_scope
    namespace = '{http://www.w3.org/2000/svg}'
    for index, shape, points in records:
        if time.monotonic() >= deadline or session.reason():
            break
        if 'line' in shape['kinds']:
            continue
        node = list(root.iter())[index]
        try:
            color = ImageColor.getrgb(node.get('fill', ''))
        except ValueError:
            continue
        if len(color) != 3:
            continue
        probes = []
        for paint in ('#000000', '#ffffff'):
            if time.monotonic() >= deadline or session.reason():
                break
            probe = copy.deepcopy(root)
            list(probe.iter())[index].set('fill', paint)
            try:
                with candidate_scope('intermediate', 'native_fill_probe'):
                    pixels = render_fn(ET.tostring(probe, encoding='unicode'), width, height)
            except (OSError, ValueError):
                break
            if pixels is None:
                break
            probes.append(pixels.astype(float))
        if len(probes) != 2:
            break
        if time.monotonic() >= deadline or session.reason():
            break
        black, white = probes
        alpha = np.clip((white-black).mean(axis=2)/255., 0., 1.)
        visible = alpha > .05
        if np.count_nonzero(visible) < 4:
            continue
        center = points.mean(axis=0)
        design = np.stack((np.ones_like(xx), xx+.5-center[0], yy+.5-center[1]), axis=-1)
        coefficients, _, rank, _ = np.linalg.lstsq(
            (design*alpha[..., None])[visible], (reference-black)[visible], rcond=None)
        if rank < 3 or not np.isfinite(coefficients).all():
            continue
        spatial, _, _ = np.linalg.svd(coefficients[1:], full_matrices=False)
        direction = spatial[:, 0]
        projections = (points-center) @ direction
        lo, hi = float(projections.min()), float(projections.max())
        if hi-lo < 1e-9:
            continue
        slope = direction @ coefficients[1:]
        colors = np.clip([coefficients[0]+lo*slope, coefficients[0]+hi*slope], 0, 255)
        if np.max(abs(colors[1]-colors[0])) < 1.:
            continue
        candidate = copy.deepcopy(root)
        node = list(candidate.iter())[index]
        full = parents[index] @ _matrix(node)
        try:
            endpoints = [np.linalg.solve(full, np.r_[center+value*direction, 1.])[:2]
                         for value in (lo, hi)]
        except np.linalg.LinAlgError:
            continue
        ids = {n.get('id') for n in candidate.iter() if n.get('id')}
        suffix = 0
        while f'native_fill_{suffix}' in ids:
            suffix += 1
        identifier = f'native_fill_{suffix}'
        # Append private defs, preserving the indices of existing native parts.
        definitions = ET.SubElement(candidate, namespace+'defs')
        gradient = ET.SubElement(definitions, namespace+'linearGradient', id=identifier,
            gradientUnits='userSpaceOnUse', **dict(zip(('x1','y1','x2','y2'),
            (f'{v:.12g}' for v in np.asarray(endpoints).ravel()))))
        for offset, rgb in zip(('0', '1'), colors):
            ET.SubElement(gradient, namespace+'stop', offset=offset,
                          **{'stop-color': '#%02x%02x%02x' % tuple(np.rint(rgb).astype(int))})
        node.set('fill', f'url(#{identifier})')
        stats['proposals'] += 1
        loss = consider(ET.tostring(candidate, encoding='unicode'))
        if loss is not None and np.isfinite(loss) and loss < best-1e-12:
            root, best = candidate, loss
            stats['accepted'] += 1
    return stats
