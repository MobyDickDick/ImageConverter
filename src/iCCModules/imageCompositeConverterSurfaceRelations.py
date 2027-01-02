"""Bounded partial-overlap groups, checked on native silhouettes."""
import re


def overlap_claims(text, objects):
    relations, covered = [], []
    for clause in re.finditer(r'[^.;!]+', text):
        words = clause[0].casefold()
        subject = re.search(r'\b(?:die|alle|diese)\s+(?:inneren\s+)?(formen|rechtecke|kreise|dreiecke)\b', words)
        numbered = re.search(r'\bbilden\s+([1-4])\s+überdeckungsgruppen?\s+sowie\s+([0-4])\s+einzelne\s+form(?:en)?\b', words)
        if not (subject and
                (re.search(r'\b(?:überlappen|überdecken)\s+(?:sich\s+)?teilweise\b', words) or
                 re.search(r'\bteilweisen\s+überdeckungen\b', words) or numbered)):
            continue
        enclosing = bool(re.search(r'\binneren\s+formen\b|\binnerhalb\s+des\s+(?:(?:äusseren|äußeren)\s+)?(?:kreises|rechtecks|quadrats)\b', words))
        kind = {'rechtecke': 'rect', 'kreise': 'circle', 'dreiecke': 'triangle'}.get(subject[1])
        members = [o['id'] for o in objects if o['kind'] in
                   {'circle', 'ellipse', 'rect', 'square', 'rhombus', 'triangle'}
                   and (enclosing or kind is None or o['kind'] == kind)]
        if len(members) < 2:
            continue
        group = re.search(r'\b(zwei|drei|vier|[2-4])\s+getrennte\s+gruppen\b', words)
        count = 1
        if group:
            count = int(group[1]) if group[1].isdigit() else {'zwei': 2, 'drei': 3, 'vier': 4}[group[1]]
        if numbered:
            count = int(numbered[1])
        relations.append(dict(kind='partial_overlap_group', objects=members,
            inner=enclosing, groups=count,
            evidence=[dict(start=clause.start(), end=clause.end(), text=clause[0])]))
        if numbered:
            relations[-1]['isolated'] = int(numbered[2])
        if not enclosing and not numbered:
            from src.iCCModules.imageCompositeConverterDescriptionLanguage import normalize_description
            from src.iCCModules.imageCompositeConverterSceneVisibility import visibility_contract
            visibility = visibility_contract(normalize_description(text))
            if visibility and visibility['relations']:
                relations[-1]['visibility'] = visibility
        isolated = re.search(r'\b(?:eine|1)\s+form\s+liegt\s+getrennt\b', text, re.I)
        if kind is None and not enclosing and isolated:
            relations[-1]['isolated'] = 1
            relations[-1]['evidence'].append(dict(start=isolated.start(), end=isolated.end(), text=isolated[0]))
        covered.append((clause.start(), clause.end()))
    pending = any(not any(a <= match.start() < b for a, b in covered)
                  for match in re.finditer(r'\büberdeck\w*|\büberlapp\w*', text, re.I))
    return relations, pending


def silhouette(shape):
    import cv2
    import numpy as np
    if not shape.get('paint_visible', True) or shape.get('fill_opacity', 1.) < .99:
        raise ValueError('unsupported_overlap_paint')
    fill = shape.get('paint', {}).get('fill', 'none').casefold()
    if fill in {'none', 'transparent'}:
        raise ValueError('unsupported_overlap_paint')
    if fill.startswith('url('):
        if not shape.get('fill_colors'):
            raise ValueError('unsupported_overlap_paint')
    else:
        from PIL import ImageColor
        if ImageColor.getcolor(fill, 'RGBA')[3] < 253:
            raise ValueError('unsupported_overlap_paint')
    if shape.get('_node') is not None and any(shape['_node'].get(k) for k in ('clip-path', 'mask', 'filter')):
        raise ValueError('unsupported_overlap_effect')
    angle = np.arange(256) * (2 * np.pi / 256)
    if 'ellipse_axes' in shape:
        points = np.column_stack((np.cos(angle), np.sin(angle))) @ shape['ellipse_axes'] + shape['center']
    elif 'radius' in shape:
        points = np.column_stack((np.cos(angle), np.sin(angle))) * shape['radius'] + shape['center']
    else:
        points = np.asarray(shape['points'])
        node = shape.get('_node')
        if node is not None and node.tag.rsplit('}', 1)[-1] == 'rect':
            w, h = float(node.get('width')), float(node.get('height'))
            rx = min(w / 2, float(node.get('rx', node.get('ry', '0'))))
            ry = min(h / 2, float(node.get('ry', node.get('rx', '0'))))
            if rx > 0 and ry > 0:
                samples = []
                for cx, cy, start in ((w-rx, h-ry, 0), (rx, h-ry, 90), (rx, ry, 180), (w-rx, ry, 270)):
                    arc = np.deg2rad(np.linspace(start, start+90, 33))
                    samples.extend(np.column_stack((cx+rx*np.cos(arc), cy+ry*np.sin(arc))))
                local = np.asarray(samples)
                points = points[0] + local[:, :1]/w*(points[1]-points[0]) + local[:, 1:]/h*(points[3]-points[0])
    points = np.asarray(points, dtype=np.float32)
    if len(points) < 3 or not cv2.isContourConvex(points):
        raise ValueError('unsupported_overlap_silhouette')
    return points


def validate_overlap_group(shapes, relation):
    import cv2
    polygons = [silhouette(shape) for shape in shapes]
    if relation.get('visibility'):
        return validate_named_visibility(shapes, polygons, relation['visibility'])
    areas = [abs(cv2.contourArea(p)) for p in polygons]
    def intersection(i, j):
        return cv2.intersectConvexConvex(polygons[i], polygons[j])[0]
    members = list(range(len(shapes)))
    if relation['inner']:
        enclosing = [i for i in members if all(i == j or
            abs(intersection(i, j)-areas[j]) <= max(1e-5, areas[j]*1e-5) for j in members)]
        if len(enclosing) != 1:
            return False
        members.remove(enclosing[0])
    if len(members) < 2:
        return False
    edges = {i: set() for i in members}
    for i in members:
        for j in members:
            if j <= i:
                continue
            area = intersection(i, j)
            eps = max(1e-5, min(areas[i], areas[j])*1e-5)
            if eps < area < min(areas[i], areas[j])-eps:
                edges[i].add(j)
                edges[j].add(i)
    isolated = {i for i in members if not edges[i]}
    if len(isolated) != relation.get('isolated', 0):
        return False
    # An isolated object must be disjoint, not fully contained in another.
    if any(intersection(i,j) > max(1e-5,min(areas[i],areas[j])*1e-5)
           for i in isolated for j in members if i != j):
        return False
    unseen, groups = set(members)-isolated, 0
    while unseen:
        pending = [unseen.pop()]
        groups += 1
        while pending:
            new = edges[pending.pop()] & unseen
            unseen.difference_update(new)
            pending.extend(new)
    return groups == relation['groups']


def validate_named_visibility(shapes, polygons, contract):
    """Rebuild typed objects from exported geometry, never producer IDs or fits."""
    import numpy as np
    from PIL import ImageColor
    from src.iCCModules.imageCompositeConverterSceneVisibility import compatible
    scene = []
    for shape, polygon in sorted(zip(shapes, polygons), key=lambda pair: pair[0]['physical']):
        if 'circle' in shape['kinds']:
            kind = 'circle'
        elif shape['kinds'] & {'rect', 'square'}:
            kind = 'rectangle'
        else:
            return False
        fill = shape['paint'].get('fill', 'none')
        if fill.startswith('url('):
            return False  # The bounded named-visibility grammar has flat fills.
        low, high = polygon.min(axis=0), polygon.max(axis=0)
        stroke = shape['paint'].get('stroke', 'none').casefold()
        width = (float(np.sqrt(np.trace(shape['stroke_tensor'])/2))
                 if stroke not in {'none', 'transparent'} and shape['stroke_opacity'] >= .99 else 0.)
        rgb = ImageColor.getcolor(fill, 'RGB')
        scene.append(dict(kind=kind, geometry=[*low, *(high-low), width], fill=rgb[::-1]))
    return compatible(scene, contract)
