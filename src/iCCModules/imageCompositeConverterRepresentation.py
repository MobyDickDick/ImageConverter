"""Description-based object limits and native representation simplification.

Simplicity is a shared selection preference, never a reason to pass bad pixels.
Analytic replacements are proposals: callers must render them against the source.
"""
from __future__ import annotations

import copy
import re
from xml.etree import ElementTree as ET

import cv2
import numpy as np

DRAW = {'line', 'rect', 'circle', 'ellipse', 'polygon', 'polyline', 'path', 'text'}
EXCLUDED = {'defs', 'clipPath', 'mask', 'marker', 'pattern', 'symbol', 'metadata'}
NUMBER = r'[-+]?(?:\d*\.\d+|\d+\.?\d*)(?:[eE][-+]?\d+)?'
# SVG coordinates may be rounded when serialized. This is a numerical
# tolerance, not permission to deform a named geometric primitive.
FORM_TOLERANCE = 1e-5


def straight_strip(vertices):
    """A clipped straight band has two parallel sides and straight end cuts."""
    if not cv2.isContourConvex(vertices.astype(np.float32)):
        return False
    edges = np.roll(vertices, -1, axis=0)-vertices
    lengths = np.linalg.norm(edges, axis=1)
    if min(lengths) <= 0:
        return False
    directions = edges/lengths[:, None]
    longest = np.argsort(lengths)[-2:]
    cross = lambda a, b: a[..., 0]*b[..., 1]-a[..., 1]*b[..., 0]
    if abs(cross(*directions[longest])) > FORM_TOLERANCE:
        return False
    # Caps follow the two orthogonal axes of a clipping rectangle, including
    # a rotated one. An unclipped band's two caps are parallel as well.
    other = np.delete(directions, longest, axis=0)
    return bool(np.all((abs(cross(other,other[0])) < FORM_TOLERANCE)
                       | (abs(other @ other[0]) < FORM_TOLERANCE)))


def drawing_nodes(root, path=()):
    for index, node in enumerate(root):
        tag = node.tag.rsplit('}', 1)[-1]
        if tag in EXCLUDED or node.get('display') == 'none':
            continue
        if tag in DRAW:
            yield path+(index,), node
        yield from drawing_nodes(node, path+(index,))


def representation_cost(svg):
    """Charge every shape and its geometric degrees of freedom, regardless of class."""
    nodes = list(drawing_nodes(ET.fromstring(svg)))
    controls = 0
    for _, node in nodes:
        for key in ('d', 'points', 'x', 'y', 'cx', 'cy', 'r', 'rx', 'ry', 'x1', 'y1', 'x2', 'y2', 'width', 'height'):
            controls += len(re.findall(NUMBER, node.get(key, '')))
    generic = sum(n.tag.rsplit('}', 1)[-1] in {'path', 'polyline'} for _, n in nodes)
    return dict(elements=len(nodes), coordinates=controls,
                penalty=len(nodes)*.00005+controls*.000002+generic*.000005)


def description_object_limits(text):
    from src.iCCModules.imageCompositeConverterPartitionedRhombus import partitioned_rhombus_spec, partition_inventory
    partition = partitioned_rhombus_spec(text)
    if partition:
        return partition_inventory(partition)
    from src.iCCModules.imageCompositeConverterThreeWingValve import three_wing_valve_spec
    three_wing = three_wing_valve_spec(text)
    if three_wing:
        return (dict(triangle=3, line=1, circle=1) if three_wing['motor']=='circle'
                else dict(triangle=3, line=1, square=1, diagonal=2))
    from src.iCCModules.imageCompositeConverterTwoWayValve import two_way_valve_spec
    valve = two_way_valve_spec(text)
    if valve:
        inventory = (dict(square=1, diagonal=2, line=1, triangle=2) if valve['motor']=='square'
                     else dict(circle=1, line=1, triangle=2))
        if valve.get('label'):
            inventory['text'] = 1
        return inventory
    from src.iCCModules.imageCompositeConverterDescriptionScene import mask_symbol_construction_lines
    words = re.sub(r'"[^"\n]*"|„[^“\n]*“', '', mask_symbol_construction_lines(text)).casefold()
    from src.iCCModules.imageCompositeConverterDescriptionScene import mask_symmetry_line_references, mask_handle_line_appositions
    words = mask_handle_line_appositions(mask_symmetry_line_references(words))
    from src.iCCModules.imageCompositeConverterDescriptionScene import shared_line_nouns
    for match in reversed(shared_line_nouns(words)):
        end = match.end('first')
        words = words[:end]+' '+match['noun']+words[end:]
    # Keep the fitter's original wording intact; this is an inventory synonym.
    words = re.sub(r'\brechteckig[enrms]*\s+feld\b', 'rechteck', words)
    words = re.sub(r'\brechteckfl(?:ä|ae)che\b', 'ein rechteck', words)
    words = re.sub(r'\brechteckig[enrms]*\s+innenfl(?:ä|ae)che\b', 'ein rechteck', words)
    words = re.sub(r'\brechteckig[enrms]*\s+(?:tür|tuer|fenster)\b', 'rechteck', words)
    # Coordinated adjectives can share the final noun, e.g. the two window
    # cross bars: "einem waagerechten und einem senkrechten Steg".
    article=r'(ein(?:em|er|en|e)?)'
    direction=r'((?:waagerecht|horizontal|senkrecht|vertikal)[enrms]*)'
    words=re.sub(r'\b'+article+r'\s+'+direction+r'\s+und\s+'
                 +article+r'\s+'+direction+r'\s+(steg|strich|linie)\b',
                 r'\1 \2 \5 und \3 \4 \5',words)
    words = re.sub(r'\bsteg\b', 'linie', words)
    words = re.sub(r'\bdreieckig[enrms]*\s+spitze\b', 'dreieck', words)
    words = re.sub(r'\brechteckig[enrms]*\s+(?:(?:horizontal|vertikal|waagerecht|senkrecht)[enrms]*\s+)?(?:schaft|stiel(?:e[n]?)?)\b', 'rechteck', words)
    square_head = bool(re.search(r'\bquadrat\s+(?:anstelle von|statt(?:\s+eines)?)\s+(?:dem\s+|einem\s+)?kreis(?:es)?\b', words))
    if square_head:
        words = re.sub(r'\b(?:anstelle von|statt(?:\s+eines)?)\s+(?:dem\s+|einem\s+)?kreis(?:es)?\b', '', words)
    numbers = dict(ein=1, eine=1, einen=1, einem=1, einer=1, eines=1, eins=1, zwei=2, drei=3, vier=4,
                   fünf=5, sechs=6, sieben=7, acht=8, neun=9, zehn=10, beide=2, beiden=2)
    count = r'('+ '|'.join(numbers)+r'|[0-9]+)'
    adjective = (r'(?:(?:gerad|horizontal|vertikal|waagerecht|waagrecht|senkrecht|diagonal|'
                 r'grau|dunkelgrau|hellgrau|rot|blau|grün|gelb|weiss|weiß|schwarz|'
                 r'durchgehend|gestrichelt|dünn|schmal|breit|klein|gross|groß|ungefüllt|gefüllt|'
                 r'ganz|sehr|fein|hochkant(?:ig)?|hoh|lang)[enrms]*[,\s]+|'
                 r'(?!(?:liegen|stehen|sitzen|verlaufen|enthalten|haben|zeigen|tragen|berühren|'
                 r'zwischen|neben|hinter|unter|über|oder|sowie|untereinander|nebeneinander|'
                 r'der|des|dessen|deren|ein|eine|eines|einer|einem|einen)\b)'
                 r'[a-zäöüß-]+(?:en|er|es|em|e)[,\s]+){0,6}?')
    noun = r'(kreis(?:scheiben?|es|e[n]?)?|rechteck(?:es|s|e[n]?)?|quadrat(?:es|s|e[n]?)?|rauten?|ellipsen?|dreieck(?:es|s|e[n]?)?|geraden?|linien?|diagonalen?|querstriche?|striche?|balken|griff(?:e[n]?)?)'
    limits, covered = {}, []
    quantified_diagonals=False
    for match in re.finditer(r'\b'+count+r'\s+'+adjective+noun+r'\b', words):
        number, form = match.groups()
        covered.append(match.span())
        if re.search(r'\b(?:ohne|nicht|kein[enrms]?)\s*$', words[:match.start()]):
            continue
        # "geraden Rand" is an adjective, not a described straight object.
        if form.startswith('gerad') and re.match(r'\s+(?:rand|kanten?|seiten?|linien?)\b', words[match.end():]):
            continue
        if form.startswith('diagonal') and re.match(r'\s+(?:grau(?:stufen)?|farb|helligkeits)?verlauf\b', words[match.end():]):
            continue  # the gradient direction is an adjective, not another line
        if number in {'beide', 'beiden'} and re.search(r'\bmit\s*$', words[:match.start()]):
            continue  # a referenced component of an unnamed composite, not all scene strokes
        kind = ('circle' if form.startswith('kreis') else 'rect' if form.startswith('rechteck')
                else 'square' if form.startswith('quadrat') else 'diagonal' if form.startswith('diagonale')
                else 'ellipse' if form.startswith('ellipse') else 'triangle' if form.startswith('dreieck')
                else 'rhombus' if form.startswith('raute') else 'bar' if form == 'balken' else 'line')
        value = int(number) if number.isdigit() else numbers[number]
        if kind=='diagonal':
            quantified_diagonals=True
        if number in {'beide', 'beiden'} or re.search(r'\b(?:die|diese|der|den|des|dieser|diesen)\s*$', words[:match.start()]):
            limits[kind] = max(limits.get(kind, 0), value)
        else:
            limits[kind] = limits.get(kind, 0)+value
    bare = (r'\b(?:(?:hochkantig|horizontal|vertikal|waagerecht|senkrecht|grau|dunkelgrau|hellgrau|rot|blau|grün|gelb|'
            r'weiss|weiß|schwarz)[enrms]*\s+)+'+noun+r'\b')
    seen = set()
    for match in re.finditer(bare, words):
        if any(start <= match.start() < end for start, end in covered) or match[0] in seen:
            continue
        covered.append(match.span())
        if re.search(r'\b(?:ohne|kein[enrms]?)\s*$', words[:match.start()]):
            continue
        form = match[1]
        kind = ('circle' if form.startswith('kreis') else 'rect' if form.startswith('rechteck')
                else 'square' if form.startswith('quadrat') else 'diagonal' if form.startswith('diagonale')
                else 'ellipse' if form.startswith('ellipse') else 'triangle' if form.startswith('dreieck')
                else 'rhombus' if form.startswith('raute') else 'bar' if form == 'balken' else 'line')
        if kind in limits and re.search(
                r'\b(?:(?:die|der|das|diese[nrms]?)\s+(?:(?:link|recht|ober|unter|vertikal|horizontal)[enrms]*\s+)*|(?:link|recht|ober|unter)[enrms]+\s+)$',
                words[:match.start()]):
            continue  # a definite reference describes an already counted instance
        limits[kind] = limits.get(kind, 0)+1
        seen.add(match[0])
    # A singular noun also declares an instance without an article, e.g.
    # "Pumpensymbol: Kreis mit einem gefüllten Dreieck". Later references to
    # the same singular shape do not create additional objects.
    for form, kind in (('kreis', 'circle'), ('kreisscheibe', 'circle'), ('rechteck', 'rect'), ('quadrat', 'square'),
                       ('raute', 'rhombus'), ('ellipse', 'ellipse'), ('dreieck', 'triangle'),
                       ('gerade', 'line'), ('linie', 'line'), ('strich', 'line'), ('querstrich', 'line'), ('balken', 'bar'), ('griff', 'line')):
        for match in re.finditer(r'\b'+form+r'\b', words):
            if any(start <= match.start() < end for start, end in covered):
                continue
            if re.search(r'\b(?:ohne|kein[enrms]?)\s+'+adjective+r'$', words[:match.start()]):
                continue
            if form == 'gerade' and re.match(r'\s+(?:rand|kanten?|seiten?|linien?)\b', words[match.end():]):
                continue
            if form == 'griff' and re.search(r'\bmit\s*$', words[:match.start()]):
                limits[kind] = limits.get(kind, 0)+1
                covered.append(match.span())
            else:
                limits.setdefault(kind, 1)
    if not limits and words.strip(' .\n') in {'gerade', 'linie', 'kreis', 'rechteck', 'ellipse', 'dreieck'}:
        limits[dict(gerade='line', linie='line', kreis='circle', rechteck='rect', ellipse='ellipse', dreieck='triangle')[words.strip(' .\n')]] = 1
    if not square_head and re.search(r'\b(?:rand|symmetrieachse|mitte|mittelpunkt)\s+des\s+kreises\b', words):
        limits.setdefault('circle', 1)
    for match in re.finditer(r'\bzickzacklinie\b', words):
        if not re.search(r'\b(?:ohne|kein[enrms]?)\s+'+adjective+r'$', words[:match.start()]):
            limits['zigzag'] = 1
    for pattern, kind in ((r'\b(?:checkbox|kästchen|kaestchen)\b', 'rect'),
                          (r'\bhaken\b', 'checkmark')):
        for match in re.finditer(pattern, words):
            if not re.search(r'\b(?:ohne|kein[enrms]?)\s+'+adjective+r'$', words[:match.start()]):
                limits.setdefault(kind, 1)
    round_point = re.search(r'\brund[enrms]*\s+punkt\b', words)
    if round_point and not re.search(r'\b(?:ohne|kein[enrms]?)\s+'+adjective+r'$', words[:round_point.start()]):
        limits['circle'] = limits.get('circle', 0)+1
    for point in re.finditer(r'\b'+count+r'\s+'+adjective+r'punkte?[n]?\b', words):
        if re.search(r'\b(?:gemeinsam|gleich|selb)[enrms]*\s+punkt\b', point[0]):
            continue  # Several shapes can share a vertex without another disk.
        if re.fullmatch(r'einem\s+punkt', point[0]) and re.search(r'\b(?:in|an)\s*$', words[:point.start()]):
            continue  # A shared contact point is a location, not another disk.
        if re.search(r'\b(?:rund|quadratisch)[enrms]*\s+punkt', point[0]):
            continue  # Explicit shape variants are counted separately.
        if re.search(r'\b(?:ohne|nicht|kein[enrms]?)\s*$', words[:point.start()]):
            continue
        value = int(point[1]) if point[1].isdigit() else numbers[point[1]]
        limits['circle'] = limits.get('circle', 0)+value
    point = re.search(r'\bquadratisch[enrms]*\s+punkt\b', words)
    if point and not re.search(r'\b(?:ohne|kein[enrms]?)\s+'+adjective+r'$', words[:point.start()]):
        limits['square'] = limits.get('square', 0)+1
    # Rectangles and their special cases have two diagonals. "mit Diagonalen"
    # is a complete component claim even without spelling out "zwei".
    if any(limits.get(kind) for kind in ('rect','square','rhombus')) and not quantified_diagonals:
        plural=r'\b(?:mit\s+(?:(?:beiden|den)\s+)?|(?:die|beiden)\s+)'+adjective+r'diagonalen\b'
        if any(not re.search(r'\b(?:nicht|ohne|kein\w*)\b',match[0])
               and not re.search(r'\b(?:nicht|ohne|kein\w*)\s*$',words[:match.start()])
               for match in re.finditer(plural,words)):
            limits['diagonal']=2
        # A parent's component list may put paint/border attributes before
        # the diagonals: "mit einem grauen Rand und dunklen Diagonalen".
        # Only a single parent supplies an unambiguous pair of diagonals.
        coordinated = (r'\bmit\s+[^.;!?\n]{0,160}?\brand(?:es|s)?\s+und\s+'
                       +adjective+r'diagonalen\b')
        if sum(limits.get(kind,0) for kind in ('rect','square','rhombus'))==1 and any(
                not re.search(r'\b(?:nicht|ohne|kein\w*)\b',match[0])
                and not re.search(r'\b(?:nicht|ohne|kein\w*)\s*$',words[:match.start()])
                for match in re.finditer(coordinated,words)):
            limits['diagonal']=2
    # Composite vocabulary expands once; references to the same handle are not
    # additional scene objects. A Kelle is a circular head and a straight stem.
    if (re.search(r'\bkelle\b', words)
            and not re.search(r'\b(?:kein[enrms]?|ohne)\s+(?:eine?\s+)?kelle\b', words)):
        head = 'square' if square_head or ('square' in limits and 'circle' not in limits) else 'circle'
        limits[head] = max(1, limits.get(head, 0))
        if not re.search(r'\b(?:kein[enrms]?|ohne)\s+(?:einen?\s+)?griff\b', words):
            limits['line'] = max(1, limits.get('line', 0))
    from src.iCCModules.imageCompositeConverterDescriptionScene import inventory_analysis
    return inventory_analysis(text, limits)['inventory']


def complete_object_list(text):
    """Only self-contained lists declare absence of all other object classes."""
    words = re.sub(r'"[^"\n]*"|„[^“\n]*“', '', text).casefold().strip()
    words = re.sub(r'^\s*(?:das (?:bild|motiv) enthält|es gibt)\s+(?:genau\s+)?', '', words)
    term = (r'\b(?:ein(?:e[nmr]?)?|eins|zwei|drei|vier|fünf|sechs|[0-9]+)\s+(?:\w+\s+){0,5}?'
            r'(?:kreise?|rechtecke?|quadrate?|rauten?|ellipsen?|dreiecke?|geraden?|linien?|diagonalen?|striche?)\b')
    rest, count = re.subn(term, '', words)
    return bool(count and not re.sub(r'\b(?:und|sowie)\b|[\s,.;]', '', rest))


def path_points(node):
    """Read linear subpaths, including cubic segments proven collinear."""
    tag = node.tag.rsplit('}', 1)[-1]
    if tag in {'polygon', 'polyline'}:
        values = list(map(float, re.findall(NUMBER, node.get('points', ''))))
        if len(values) < 4 or len(values) % 2:
            return []
        return [(np.array(values).reshape(-1, 2), tag == 'polygon')]
    if tag != 'path':
        return []
    data = node.get('d', '')
    if re.search(r'[^MLHVCZmlhvcz\s,]', re.sub(NUMBER, '', data)):
        return []
    tokens = re.findall(r'[MLHVCZmlhvcz]|'+NUMBER, data)
    if re.sub(r'[MLHVCZmlhvcz\s,]|'+NUMBER, '', data):
        return []
    paths, points, current = [], [], np.zeros(2)
    index, command = 0, None
    try:
        while index < len(tokens):
            if tokens[index].isalpha():
                command = tokens[index]
                index += 1
                if command.upper() == 'Z':
                    if points:
                        paths.append((np.array(points), True))
                        current = np.array(points[0])
                    points, command = [], None
                    continue
            if command is None:
                return []
            kind = command.upper()
            if kind in {'M', 'L'}:
                xy = np.array([float(tokens[index]), float(tokens[index+1])])
                index += 2
                if command.islower():
                    xy += current
                if kind == 'M':
                    if points:
                        paths.append((np.array(points), False))
                    points = []
                    command = 'l' if command.islower() else 'L'
            elif kind in {'H', 'V'}:
                xy = current.copy()
                axis = 0 if kind == 'H' else 1
                xy[axis] = float(tokens[index])+(current[axis] if command.islower() else 0)
                index += 1
            elif kind == 'C':
                controls = np.array([float(value) for value in tokens[index:index+6]]).reshape(3, 2)
                index += 6
                if command.islower():
                    controls += current
                xy = controls[-1]
                direction = xy-current
                length = np.linalg.norm(direction)
                if not np.isfinite(controls).all() or length <= 0:
                    return []
                offsets = controls[:2]-current
                projections = offsets @ direction/length**2
                distances = abs(offsets[:, 0]*direction[1]-offsets[:, 1]*direction[0])/length
                # Exporters may serialize straight edges as cubic Beziers.
                # Curved, reversing or overshooting controls remain unknown.
                if (np.max(distances) > length*FORM_TOLERANCE*10 or
                        not 0 <= projections[0] <= projections[1] <= 1):
                    return []
            else:
                return []
            current = xy
            points.append(xy.copy())
        if points:
            paths.append((np.array(points), False))
    except (ValueError, IndexError):
        return []
    return paths


def crossed_strips(vertices):
    """Recognize two bands within 0.1% of the exported outline's extent."""
    if len(vertices) < 12 or cv2.isContourConvex(vertices.astype(np.float32)):
        return None
    edges = np.roll(vertices, -1, axis=0)-vertices
    lengths = np.linalg.norm(edges, axis=1)
    if min(lengths) <= 0:
        return None
    directions = edges/lengths[:, None]
    cross = lambda a, b: a[..., 0]*b[..., 1]-a[..., 1]*b[..., 0]
    # A union exported by an editor can have tiny taper/rounding differences
    # between opposite boundaries. This only classifies the native outline;
    # it neither straightens it nor changes any raster quality threshold.
    export_tolerance = .001
    axes, groups = [], []
    for index in np.argsort(lengths)[::-1]:
        direction = directions[index]
        if any(abs(cross(direction, axis)) <= export_tolerance for axis in axes):
            continue
        group = np.flatnonzero(abs(cross(directions, direction)) <= export_tolerance)
        if len(group) == 4:
            axes.append(direction)
            groups.append(group)
        if len(axes) == 2:
            break
    if len(axes) != 2 or abs(cross(*axes)) < .1:
        return None
    hull = cv2.convexHull(vertices.astype(np.float32))[:, 0].astype(float)
    scale = float(np.ptp(vertices, axis=0).max())
    tolerance = scale*export_tolerance

    def clip(points, normal, bound):
        result = []
        for start, end in zip(points, np.roll(points, -1, axis=0)):
            a, b = start @ normal-bound, end @ normal-bound
            if a <= 0:
                result.append(start)
            if (a <= 0) != (b <= 0):
                result.append(start+(end-start)*a/(a-b))
        return np.array(result).reshape(-1, 2)

    bands = []
    for axis, group in zip(axes, groups):
        normal = np.array([-axis[1], axis[0]])
        offsets = vertices[group] @ normal
        lo, hi = float(min(offsets)), float(max(offsets))
        # Four lateral edges must occupy just two straight, parallel sides.
        if (hi-lo <= tolerance or np.any(np.minimum(abs(offsets-lo), abs(offsets-hi)) > tolerance)
                or np.ptp(vertices @ axis) <= 3*(hi-lo)):
            return None
        band = clip(clip(hull, normal, hi), -normal, -lo).astype(np.float32)
        if len(band) < 3:
            return None
        bands.append(band)
    overlap, _ = cv2.intersectConvexConvex(*bands)
    area = sum(cv2.contourArea(band) for band in bands)-overlap
    original = cv2.contourArea(vertices.astype(np.float32))
    if original <= 0 or abs(area-original) > tolerance*sum(lengths):
        return None
    # Area alone cannot prove coverage for an arbitrary concave outline.
    for point in np.concatenate([vertices, (vertices+np.roll(vertices, -1, axis=0))/2]):
        if all(cv2.pointPolygonTest(band, tuple(map(float, point)), True) < -tolerance for band in bands):
            return None
    for band in bands:
        for point in np.concatenate([band, (band+np.roll(band, -1, axis=0))/2]):
            if cv2.pointPolygonTest(vertices.astype(np.float32), tuple(map(float, point)), True) < -tolerance:
                return None
    return axes


def _vertices(points, closed, epsilon=.01):
    if not np.isfinite(points).all():
        return points
    rounded=points.astype(np.float32)
    simplified=cv2.approxPolyDP(rounded.reshape(-1,1,2),epsilon,closed)[:,0]
    # OpenCV selects existing vertices but returns float32 coordinates. Use
    # their original serialized precision for parallelism and symmetry checks.
    original={tuple(point):precise for point,precise in zip(rounded,points)}
    return np.array([original[tuple(point)] for point in simplified],dtype=float)


def logical_inventory(svg, limits, symbol_strokes=0, diagonal_rails=False):
    from src.iCCModules.imageCompositeConverterSvgStyles import inline_simple_svg_styles
    root = ET.fromstring(inline_simple_svg_styles(svg))
    inventory = dict.fromkeys(limits, 0)
    viewport_matrix = np.eye(2)
    try:
        view = list(map(float, re.split(r'[\s,]+', root.get('viewBox', '').strip()))) if root.get('viewBox') else [0., 0., float(root.get('width', 0)), float(root.get('height', 0))]
        vx, vy, vw, vh = view
        if root.get('preserveAspectRatio','').strip() == 'none' and root.get('viewBox'):
            def viewport_length(key, default):
                value = root.get(key,str(default))
                if not re.fullmatch(NUMBER+r'(?:px)?',value.strip()):
                    raise ValueError('unsupported viewport length')
                return float(value.removesuffix('px'))
            w,h = viewport_length('width',vw),viewport_length('height',vh)
            if not np.isfinite([w,h,vw,vh]).all() or min(w,h,vw,vh) <= 0:
                raise ValueError('invalid viewport')
            # Only the anisotropy matters to form identity. Keeping unit area
            # also preserves the inventory's existing paint-area comparisons.
            ratio = np.sqrt((w/vw)/(h/vh))
            viewport_matrix = np.diag([ratio,1/ratio])
            vx,vy,vw,vh = vx*ratio,vy/ratio,vw*ratio,vh/ratio
        area, narrow = vw*vh, max(3., max(vw, vh)*.025)
    except ValueError:
        vx, vy, vw, vh, area, narrow = 0., 0., 0., 0., 0., 3.
    fields = {}
    for _, n in drawing_nodes(root):
        if n.tag.rsplit('}', 1)[-1] == 'rect' and n.get('fill', 'none') != 'none':
            try:
                fields[n.get('fill')] = max(fields.get(n.get('fill'), 0), float(n.get('width', 0))*float(n.get('height', 0)))
            except ValueError:
                pass
    rectangles = {}
    gradient_rectangles = set()
    checkmark_paths = set()
    rails = []
    visible = list(drawing_nodes(root))
    substantial_rectangles = 0
    for _, n in visible:
        if n.tag.rsplit('}', 1)[-1] == 'rect':
            try:
                substantial_rectangles += min(float(n.get('width', 0)), float(n.get('height', 0))) > narrow
            except ValueError:
                pass
    foreground_count = sum(not (n.tag.rsplit('}', 1)[-1] == 'rect' and n.get('fill', '').lower() in {'white', '#fff', '#ffffff'}
        and n.get('width') == root.get('width') and n.get('height') == root.get('height')) for _, n in visible)
    diagonal_parent = None
    if limits.get('diagonal') and any(limits.get(k) for k in ('rect','square','rhombus')) and not diagonal_rails:
        # The absolute angle is not an object's role: a rotated square has
        # horizontal/vertical diagonals and may have an oblique free connector.
        from src.iCCModules.imageCompositeConverterDescriptionScene import native_scene_geometry
        from src.iCCModules.imageCompositeConverterSceneConstraints import is_parent_diagonal
        try:
            native = native_scene_geometry(svg)
            parents = [s for s in native if s['kinds'] & {'rect','square','rhombus'}]
            if len(parents)==1:
                parent = parents[0]
                lines = [s['points'] for s in native if 'line' in s['kinds']]
                roles = [[i for i,p in enumerate(lines) if any(is_parent_diagonal(parent,q,corners)
                          for q in (p,p[::-1]))] for corners in ([0,2],[1,3])]
                if any(i!=j for i in roles[0] for j in roles[1]):
                    diagonal_parent = parent
        except (ValueError,KeyError,TypeError):
            pass  # Composite/clipped encodings retain their legacy checks.
    def stroke_kind(direction, endpoints=None):
        if diagonal_parent is not None and endpoints is not None:
            original = np.asarray(endpoints) @ np.linalg.inv(viewport_matrix).T
            return ('diagonal' if any(is_parent_diagonal(diagonal_parent,p,corners)
                    for corners in ([0,2],[1,3]) for p in (original,original[::-1])) else 'line')
        return 'diagonal' if 'diagonal' in limits and min(abs(direction)) > 1e-6 else 'line'
    def nozzle(points):
        if not limits.get('nozzle') or points[:,0].min() > vx+vw*.15 or np.ptp(points[:,0]) > vw*.25:
            return False
        if len(points) == 2:
            return abs(points[0,1]-points[1,1]) < 1e-6 and np.ptp(points[:,0]) > 0
        if len(points) != 6:
            return False
        ordered = points[np.lexsort((points[:,1], points[:,0]))].reshape(3,2,2)
        midpoints = ordered.mean(axis=1)
        spans = np.ptp(ordered[:,:,1], axis=1)
        return bool(np.max(abs(np.diff(ordered[:,:,0], axis=1))) < 1e-6
                    and np.ptp(midpoints[:,1]) < 1e-6
                    and np.all(np.diff(midpoints[:,0]) > 0)
                    and spans[0] > spans[1] > 0 and abs(spans[1]-spans[2]) < 1e-6)
    def displayed_matrix(location, node):
        from src.iCCModules.imageCompositeConverterArrowAssertions import _compose, _transform
        parent, transforms = root, [root.get('transform', '')]
        for index in location[:-1]:
            parent = parent[index]
            transforms.append(parent.get('transform', ''))
        matrix = (1., 0., 0., 1., 0., 0.)
        for value in transforms+[node.get('transform', '')]:
            matrix = _compose(matrix, _transform(value))
        a, b, c, d, tx, ty = matrix
        return viewport_matrix @ np.array([[a, c], [b, d]]), viewport_matrix @ np.array([tx, ty])
    for location, node in drawing_nodes(root):
        tag = node.tag.rsplit('}', 1)[-1]
        # A leading neutral backing cannot paint anything on the white canvas,
        # even when a reference variation transforms it away from the edges.
        # Later white rectangles can mask foreground and remain real objects.
        if (visible and node is visible[0][1] and tag == 'rect'
                and node.get('fill', '').lower() in {'white', '#fff', '#ffffff'}
                and node.get('stroke', 'none') == 'none'):
            continue
        kind = tag
        matrix, translation = displayed_matrix(location, node)
        if tag in {'circle', 'ellipse'}:
            try:
                radii = ([float(node.get('r', 0))]*2 if tag == 'circle'
                         else [float(node.get('rx', 0)), float(node.get('ry', 0))])
                center = [float(node.get('cx',0)),float(node.get('cy',0))]
                if not np.isfinite(radii+center).all() or min(radii) <= 0:
                    continue
                axes = np.linalg.svd(matrix @ np.diag(radii), compute_uv=False)
                if not np.isfinite(axes).all() or min(axes) <= 0:
                    continue
                kind = 'circle' if min(axes) > 0 and max(axes)-min(axes) < max(axes)*FORM_TOLERANCE else 'ellipse'
                # A separately painted field and its rim form one body. The
                # field may end within the rim's ink, rather than precisely on
                # its centreline (including reflected editor exports).
                if (limits.get('circle') == 1 and not limits.get('ellipse')
                        and node.get('fill', 'black') != 'none' and node.get('stroke', 'none') == 'none'):
                    field_center = matrix @ center+translation
                    layered = False
                    for other_location, other in visible:
                        if (other.tag.rsplit('}',1)[-1] != 'circle' or other.get('fill','black') != 'none'
                                or other.get('stroke','none') == 'none'):
                            continue
                        rim_matrix, rim_translation = displayed_matrix(other_location, other)
                        scale = np.linalg.norm(rim_matrix[:,0])
                        rim_center = rim_matrix @ [float(other.get('cx',0)),float(other.get('cy',0))]+rim_translation
                        radius = float(other.get('r',0))*scale
                        ink = float(other.get('stroke-width','1'))*scale/2
                        uniform = np.allclose(rim_matrix.T @ rim_matrix,np.eye(2)*scale**2,atol=1e-7)
                        if (uniform and np.linalg.norm(field_center-rim_center)<1e-6
                                and max(abs(axes-radius)) <= ink+1e-6):
                            layered = True
                            break
                    if layered:
                        continue
            except ValueError:
                continue
        if tag == 'line':
            try:
                direction = np.array([float(node.get('x2', 0))-float(node.get('x1', 0)),
                                      float(node.get('y2', 0))-float(node.get('y1', 0))])
                direction = matrix @ direction
                if not np.isfinite(direction).all() or np.linalg.norm(direction) <= 0:
                    continue
                endpoints = np.array([[float(node.get('x1',0)),float(node.get('y1',0))],
                                      [float(node.get('x2',0)),float(node.get('y2',0))]]) @ matrix.T+translation
                if nozzle(endpoints):
                    inventory['nozzle'] = inventory.get('nozzle',0)+1
                    continue
                if symbol_strokes and np.linalg.norm(direction) <= max(vw, vh)*.25:
                    symbol_strokes -= 1
                    continue
                kind = stroke_kind(direction,endpoints)
            except ValueError:
                continue
        if tag == 'rect':
            try:
                width, height = float(node.get('width', 0)), float(node.get('height', 0))
                if not np.isfinite([width,height]).all() or min(width,height) <= 0:
                    continue
                if symbol_strokes and 0 < min(width, height) <= narrow and max(width, height) > 3*min(width, height) and max(width, height) <= max(vw, vh)*.25:
                    symbol_strokes -= 1
                    continue
                x, y = float(node.get('x', 0)), float(node.get('y', 0))
                corners = np.array([[x, y], [x+width, y], [x+width, y+height], [x, y+height]]) @ matrix.T+translation
                edges = np.array([[width, 0], [0, height]]) @ matrix.T
                width, height = np.linalg.norm(edges, axis=1)
                if not np.isfinite(corners).all() or min(width, height) <= 0:
                    continue
                rectangle_key = (*corners[np.lexsort((corners[:, 1], corners[:, 0]))].ravel(), node.get('rx', '0'), node.get('ry', '0'))
                outline = node.get('fill', 'black') == 'none'
                if rectangle_key in gradient_rectangles and 'url(' in node.get('fill', ''):
                    continue  # Independent gradient paints share one native field.
                # The neutral full-canvas backing is not another described rectangle.
                if ((node.get('fill', '').lower() in {'white', '#fff', '#ffffff'} or
                        ('rect' not in limits and 'square' not in limits) or
                        (substantial_rectangles > limits.get('rect', 0) and 'url(' not in node.get('fill', '')))
                        and node.get('stroke', 'none') == 'none'
                        and np.all(corners.min(axis=0) <= np.array([vx, vy])+1e-6)
                        and np.all(corners.max(axis=0) >= np.array([vx+vw, vy+vh])-1e-6)):
                    continue
                if any(old[8:] == rectangle_key[8:] and rectangles[old] != outline
                       and max(abs(a-b) for a, b in zip(old[:8], rectangle_key[:8])) <= 1.01 for old in rectangles):
                    continue  # one field plus its independently layered border
                rectangles[rectangle_key] = outline
                if 'url(' in node.get('fill', ''):
                    gradient_rectangles.add(rectangle_key)
                if ('bar' in limits and node.get('fill', 'black') != 'none'
                        and max(width, height) > 1.5*min(width, height)
                        and ('rect' not in limits or min(width, height) <= max(narrow, min(vw, vh)*.2))):
                    kind = 'bar'
                # A narrow native strip remains a line with gradient paint;
                # its geometry, not the paint server, determines its role.
                elif (node.get('stroke', 'none') == 'none' and node.get('fill', 'black') != 'none'
                        and ('line' in limits or 'diagonal' in limits)
                        and (area <= 0 or width*height < area*.5)
                        and 0 < min(width, height) <= narrow
                        and max(width, height) > 3*min(width, height)):
                    kind = 'line'
                elif abs(np.dot(*edges)) > width*height*FORM_TOLERANCE:
                    kind = 'polygon'
                elif (('square' in limits or 'rhombus' in limits) and min(width, height) > 0 and abs(width-height) < max(width, height)*FORM_TOLERANCE
                      and float(node.get('rx', 0)) == 0 and float(node.get('ry', 0)) == 0):
                    kind = 'square' if 'square' in limits else 'rhombus'
            except ValueError:
                continue
        if tag in {'polygon', 'polyline', 'path'}:
            paths = path_points(node)
            if diagonal_rails and len(paths) == 1 and paths[0][1]:
                points = paths[0][0] @ matrix.T+translation
                if len(points) >= 4:
                    box = cv2.boxPoints(cv2.minAreaRect(points.astype(np.float32)))
                    edges = np.roll(box, -1, axis=0)-box
                    lengths = np.linalg.norm(edges, axis=1)
                    direction = edges[int(np.argmax(lengths))]
                    if (min(lengths) > 0 and max(lengths) > 8*min(lengths)
                            and np.ptp(points[:, 0]) > vw*.5 and np.ptp(points[:, 1]) > vh*.6):
                        if fields.get(node.get('fill', 'none'), 0) < cv2.contourArea(points.astype(np.float32))*4:
                            rails.append(bool(direction[0]*direction[1] > 0))
                        continue
            if not paths:
                # Curves and compound/unknown paths must not disappear from
                # the closed inventory and hide additional painted objects.
                inventory[tag] = inventory.get(tag, 0)+1
            for points, closed in paths:
                if not closed and len(points) == 2:
                    # An unstroked editor centreline paints no area. Resolve
                    # inherited/CSS stroke before counting it as another line.
                    stroke = root.get('stroke', 'none')
                    ancestor = root
                    for index in location:
                        ancestor = ancestor[index]
                        value = ancestor.get('stroke', 'inherit')
                        if value != 'inherit':
                            stroke = value
                    if stroke.strip().lower() == 'none':
                        continue
                points = points @ matrix.T+translation
                if not np.isfinite(points).all():
                    continue
                vertices = _vertices(points, closed, epsilon=max(1e-7, float(np.ptp(points, axis=0).max())*1e-7))
                if nozzle(vertices):
                    inventory['nozzle'] = inventory.get('nozzle',0)+1
                    continue
                if not closed:
                    if ('checkmark' in limits and len(vertices)==3
                            and node.get('fill','none')=='none'
                            and node.get('stroke','none')!='none'
                            and float(node.get('stroke-width',0))>0):
                        left,joint,right=vertices
                        if (left[0]<joint[0]<right[0] and joint[1]>max(left[1],right[1])
                                and np.linalg.norm(right-joint)>1.2*np.linalg.norm(left-joint)):
                            # A wider contour and its coincident inner ink
                            # paint one native two-leg checkmark. A shifted or
                            # additional checkmark retains its own inventory.
                            identity=tuple(vertices.ravel())
                            if identity not in checkmark_paths:
                                checkmark_paths.add(identity)
                                inventory['checkmark']=inventory.get('checkmark',0)+1
                            continue
                    if 'zigzag' in limits and len(vertices) >= 5:
                        deltas = np.diff(vertices, axis=0)
                        # One continuous, monotone zigzag is a described curve,
                        # rather than an arbitrary collection of straight lines.
                        vertical = deltas[:, 1]
                        horizontal = deltas[:, 0]
                        if (np.all(vertical > 0) or np.all(vertical < 0)) and np.all(horizontal[:-1]*horizontal[1:] < 0):
                            inventory['zigzag'] = inventory.get('zigzag', 0)+1
                            continue
                    if symbol_strokes and len(vertices) == 2:
                        direction = vertices[1]-vertices[0]
                        if (0 < np.linalg.norm(direction) <= max(vw, vh)*.25
                                and min(abs(direction)) <= 1e-6):
                            symbol_strokes -= 1
                            continue
                    # A bent polyline cannot certify one straight object.
                    for a, b in zip(vertices, vertices[1:]):
                        kind = stroke_kind(b-a,np.array([a,b]))
                        inventory[kind] = inventory.get(kind, 0)+1
                elif len(vertices) == 3:
                    inventory['triangle'] = inventory.get('triangle', 0)+1
                else:
                    if 'mitred_shaft' in limits and len(vertices) == 5 and cv2.isContourConvex(vertices.astype(np.float32)):
                        edges = np.roll(vertices, -1, axis=0)-vertices
                        following = np.roll(edges, -1, axis=0)
                        lengths = np.linalg.norm(edges, axis=1)
                        right = abs(np.sum(edges*following, axis=1)) <= lengths*np.roll(lengths, -1)*FORM_TOLERANCE
                        if min(lengths) > 0 and 2 <= sum(right) <= 3:
                            inventory['mitred_shaft'] = inventory.get('mitred_shaft', 0)+1
                            continue
                    if len(vertices) == 7 and limits.get('triangle') and limits.get('rect'):
                        edges = np.roll(vertices, -1, axis=0)-vertices
                        following = np.roll(edges, -1, axis=0)
                        turns = edges[:, 0]*following[:, 1]-edges[:, 1]*following[:, 0]
                        lengths = np.linalg.norm(edges, axis=1)
                        right_angles = abs(np.sum(edges*following, axis=1)) <= lengths*np.roll(lengths, -1)*FORM_TOLERANCE
                        # A joined native arrow still has its declared rectangular
                        # shaft and triangular head, with exactly two shoulders.
                        if (sorted((int(sum(turns > 0)), int(sum(turns < 0)))) == [2, 5]
                                and sum(right_angles) == 4 and min(lengths) > 0):
                            inventory['rect'] = inventory.get('rect', 0)+1
                            inventory['triangle'] = inventory.get('triangle', 0)+1
                            continue
                    if 'checkmark' in limits and len(vertices) == 6:
                        edges = np.roll(vertices, -1, axis=0)-vertices
                        following = np.roll(edges, -1, axis=0)
                        turns = edges[:, 0]*following[:, 1]-edges[:, 1]*following[:, 0]
                        if sorted((int(sum(turns > 0)), int(sum(turns < 0)))) == [1, 5]:
                            concave = int(np.argmin(turns) if sum(turns > 0) == 5 else np.argmax(turns))
                            joint = (concave+1) % 6
                            left, right = sorted((vertices[(joint-1) % 6], vertices[(joint+1) % 6]), key=lambda p: p[0])
                            middle = vertices[joint]
                            if (left[0] < middle[0] < right[0] and middle[1] > max(left[1], right[1])
                                    and np.linalg.norm(right-middle) > np.linalg.norm(left-middle)*1.2):
                                inventory['checkmark'] = inventory.get('checkmark', 0)+1
                                continue
                    crossed = crossed_strips(vertices) if node.get('fill', 'black') != 'none' and 'diagonal' in limits else None
                    if crossed is not None:
                        for direction in crossed:
                            kind = stroke_kind(direction)
                            inventory[kind] = inventory.get(kind, 0)+1
                        continue
                    if len(vertices) >= 4 and ('line' in limits or 'diagonal' in limits):
                        _, spans, _ = cv2.minAreaRect(vertices.astype(np.float32))
                        # A native clipped stroke is still a line when its
                        # width exceeds three pixels. Long, thin geometry is
                        # scale-independent evidence; the absolute threshold
                        # remains useful for short marks.
                        if (0 < min(spans) <= max(narrow,max(spans)*.1) and max(spans) > 3*min(spans)
                                and straight_strip(vertices)):
                            # A strip repainted with the surrounding field is
                            # negative geometry inside a hollow stroke.
                            if fields.get(node.get('fill', 'none'), 0) < cv2.contourArea(vertices.astype(np.float32))*4:
                                direction = np.linalg.svd(vertices-vertices.mean(axis=0), full_matrices=False)[2][0]
                                kind = stroke_kind(direction)
                                inventory[kind] = inventory.get(kind, 0)+1
                            continue
                    rectangle = False
                    if len(vertices) == 4:
                        edges = np.roll(vertices, -1, axis=0)-vertices
                        lengths = np.linalg.norm(edges, axis=1)
                        rectangle = bool(min(lengths) > 0 and np.max(abs(np.sum(edges*np.roll(edges, -1, axis=0), axis=1))
                            /np.maximum(1e-9, lengths*np.roll(lengths, -1))) < FORM_TOLERANCE)
                    if rectangle and 'square' in limits and max(lengths)-min(lengths) < max(lengths)*FORM_TOLERANCE:
                        kind = 'square'
                    elif (len(vertices) == 4 and 'rhombus' in limits and min(lengths) > 0
                          and max(lengths)-min(lengths) < max(lengths)*FORM_TOLERANCE
                          and cv2.isContourConvex(vertices.astype(np.float32))):
                        kind = 'rhombus'
                    else:
                        kind = 'rect' if rectangle and 'polygon' not in limits else 'polygon'
                    inventory[kind] = inventory.get(kind, 0)+1
            continue
        inventory[kind] = inventory.get(kind, 0)+1
    if rails:
        # Exactly one split diagonal (two rails) and one solid diagonal.
        # Extra long strokes remain extra inventory rather than disappearing.
        count = 2 if len(rails) == 3 and len(set(rails)) == 2 else len(rails)
        inventory['diagonal'] = inventory.get('diagonal', 0)+count
    return inventory


def validate_object_limits(svg, limits, *, partial=False, complete=False, symbol_strokes=0, text_count=None, diagonal_rails=False):
    actual = logical_inventory(svg, limits, symbol_strokes, diagonal_rails)
    if text_count is not None:
        actual['text'] = text_count
    for kind, expected in limits.items():
        count = actual.get(kind, 0)
        if count > expected or (not partial and count != expected):
            raise ValueError(f'logical_object_count:{kind}:{expected}:{count}')
    if complete and sum(actual.values()) > sum(limits.values()):
        raise ValueError(f'logical_object_count:all:{sum(limits.values())}:{sum(actual.values())}')


def object_limit_excess(svg, limits, complete=False, symbol_strokes=0, diagonal_rails=False):
    actual = logical_inventory(svg, limits, symbol_strokes,diagonal_rails)
    kinds = set(actual) | set(limits) if complete else limits
    return sum(max(0, actual.get(kind, 0)-limits.get(kind, 0)) for kind in kinds)


def simplification_proposals(svg):
    root = ET.fromstring(svg)
    for candidate, origin in consolidation_proposals(svg):
        yield candidate, origin
        # A convex hull can itself have a cheaper analytic representation.
        yield from _single_form_simplifications(candidate)
    yield from _single_form_simplifications(svg)


def _single_form_simplifications(svg):
    root = ET.fromstring(svg)
    for path, node in drawing_nodes(root):
        paths = path_points(node)
        if len(paths) != 1:
            continue
        points, closed = paths[0]
        vertices = _vertices(points, closed, .2)
        if len(vertices) < 2:
            continue
        tag, attrs = None, {}
        if not closed and len(vertices) == 2:
            tag, attrs = 'line', dict(zip(('x1', 'y1', 'x2', 'y2'), vertices.ravel()))
        elif closed and len(vertices) == 4:
            x, y = vertices.min(axis=0)
            X, Y = vertices.max(axis=0)
            corners = np.array([[x, y], [X, y], [X, Y], [x, Y]])
            if max(min(np.linalg.norm(corners-p, axis=1)) for p in vertices) < .01:
                tag, attrs = 'rect', dict(x=x, y=y, width=X-x, height=Y-y)
        elif closed and len(vertices) == 3:
            tag, attrs = 'polygon', dict(points=' '.join(f'{x:g},{y:g}' for x, y in vertices))
        if tag is None and closed and len(vertices) >= 8:
            (cx, cy), radius = cv2.minEnclosingCircle(points.astype(np.float32))
            if np.max(abs(np.linalg.norm(points-[cx, cy], axis=1)-radius)) <= .3:
                tag, attrs = 'circle', dict(cx=cx, cy=cy, r=radius)
            elif len(points) >= 5:
                (cx, cy), (aw, ah), angle = cv2.fitEllipse(points.astype(np.float32))
                if min(aw, ah) > 0:
                    theta = np.deg2rad(angle)
                    rotation = np.array([[np.cos(theta), -np.sin(theta)], [np.sin(theta), np.cos(theta)]])
                    relative = (points-[cx, cy]) @ rotation / [aw/2, ah/2]
                    if np.max(abs(np.linalg.norm(relative, axis=1)-1))*min(aw, ah)/2 <= .3:
                        tag, attrs = 'ellipse', dict(cx=cx, cy=cy, rx=aw/2, ry=ah/2,
                            transform=node.get('transform', '')+f' rotate({angle:g} {cx:g} {cy:g})')
        if tag is None and len(vertices) < len(points):
            tag = 'polygon' if closed else 'polyline'
            attrs = dict(points=' '.join(f'{x:g},{y:g}' for x, y in vertices))
        if tag is None:
            continue
        candidate = copy.deepcopy(root)
        changed = candidate
        for index in path:
            changed = changed[index]
        changed.tag = '{http://www.w3.org/2000/svg}'+tag
        for key in ('d', 'points'):
            changed.attrib.pop(key, None)
        changed.attrib.update({key: str(value) for key, value in attrs.items()})
        result = ET.tostring(candidate, encoding='unicode')
        if representation_cost(result)['penalty'] < representation_cost(svg)['penalty']:
            yield result, 'simplify:'+tag


def consolidation_proposals(svg):
    """Fit one whole shape to same-paint fragments, always subject to rendering."""
    root = ET.fromstring(svg)
    geometry = {'id', 'x', 'y', 'width', 'height', 'cx', 'cy', 'r', 'x1', 'y1', 'x2', 'y2', 'd', 'points', 'rx', 'ry'}
    groups = {}
    for path, node in drawing_nodes(root):
        tag = node.tag.rsplit('}', 1)[-1]
        if tag not in {'line', 'polygon', 'polyline', 'path', 'rect', 'circle', 'ellipse'} or node.get('transform'):
            continue
        if node.get('id') and (f'url(#{node.get("id")})' in svg or f'href="#{node.get("id")}"' in svg):
            continue
        style = tuple(sorted((k, v) for k, v in node.attrib.items() if k not in geometry))
        points, closed = None, False
        try:
            if tag == 'line':
                points = np.array([[float(node.get('x1', 0)), float(node.get('y1', 0))],
                                   [float(node.get('x2', 0)), float(node.get('y2', 0))]])
            elif tag == 'rect' and node.get('fill', 'black') != 'none':
                x, y, w, h = (float(node.get(k, 0)) for k in ('x', 'y', 'width', 'height'))
                points, closed = np.array([[x, y], [x+w, y], [x+w, y+h], [x, y+h]]), True
            elif tag in {'circle', 'ellipse'}:
                cx, cy = float(node.get('cx', 0)), float(node.get('cy', 0))
                rx, ry = (float(node.get('r', 0)),)*2 if tag == 'circle' else (float(node.get('rx', 0)), float(node.get('ry', 0)))
                angles = np.linspace(0, 2*np.pi, 32, endpoint=False)
                points, closed = np.c_[cx+rx*np.cos(angles), cy+ry*np.sin(angles)], True
            else:
                paths = path_points(node)
                if len(paths) == 1:
                    points, closed = paths[0]
        except ValueError:
            continue
        if points is not None and np.isfinite(points).all():
            groups.setdefault((path[:-1], closed, style), []).append((path, node, points))
    for (parent_path, closed, _), parts in groups.items():
        if len(parts) < 3:
            continue
        points = np.concatenate([p for _, _, p in parts])
        attrs, tag = {}, None
        if closed:
            hull = cv2.convexHull(points.astype(np.float32))[:, 0]
            if len(hull) >= 3:
                tag, attrs = 'polygon', dict(points=' '.join(f'{x:g},{y:g}' for x, y in hull))
        else:
            center = points.mean(axis=0)
            axis = np.linalg.svd(points-center, full_matrices=False)[2][0]
            distance = abs((points-center) @ np.array([-axis[1], axis[0]]))
            try:
                width = float(parts[0][1].get('stroke-width', '1'))
            except ValueError:
                width = 1.
            if max(distance) <= max(2., width*2):
                along = (points-center) @ axis
                a, b = center+min(along)*axis, center+max(along)*axis
                tag, attrs = 'line', dict(zip(('x1', 'y1', 'x2', 'y2'), np.r_[a, b]))
        if tag is None:
            continue
        candidate = copy.deepcopy(root)
        parent = candidate
        for index in parent_path:
            parent = parent[index]
        replacement = copy.deepcopy(parts[0][1])
        replacement.tag = '{http://www.w3.org/2000/svg}'+tag
        for key in geometry-{'id'}:
            replacement.attrib.pop(key, None)
        replacement.attrib.update({key: str(value) for key, value in attrs.items()})
        for path, _, _ in sorted(parts, key=lambda p: p[0], reverse=True):
            del parent[path[-1]]
        parent.insert(min(p[0][-1] for p in parts), replacement)
        result = ET.tostring(candidate, encoding='unicode')
        if representation_cost(result)['penalty'] < representation_cost(svg)['penalty']:
            yield result, 'simplify:consolidate_'+tag
