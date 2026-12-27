"""Object-bound fill obligations for every supported closed primitive.

Declaration indices identify program objects. Validation uses injective matching
of native geometry, never producer IDs or SVG drawing order.
"""
from __future__ import annotations

import re
import numpy as np

CLOSED = {'circle', 'ellipse', 'rect', 'square', 'rhombus', 'triangle'}
OUTLINE = r'\b(?:ungefüllt[enrms]*|ohne (?:füllung|hintergrund)|nur (?:umriss|randkontur))\b'
FILLED = r'\bgefüllt[enrms]*\b'


def paint_object_ordinal(obj, fallback, program=None):
    """Use canonical declaration IDs only when the full numbering is present."""
    if program is not None:
        peers = [o for o in program['objects'] if o['kind']==obj['kind']]
        canonical = {f"{obj['kind']}_{i}" for i in range(len(peers))}
        if {o.get('id') for o in peers} != canonical:
            return fallback
    match = re.fullmatch(re.escape(obj['kind'])+r'_(\d+)', str(obj.get('id','')))
    return int(match[1]) if match else fallback


def positive_paint_match(pattern, clause):
    for match in re.finditer(pattern,clause):
        if not re.search(r'\b(?:ohne|nicht|kein[enrms]*)\s*$',clause[:match.start()]):
            return True
    return False


def primitive_paint_claims(text):
    from src.iCCModules.imageCompositeConverterDescriptionScene import mentions
    # Preserve offsets while excluding quoted labels from both nouns and paint.
    text = re.sub(r'"[^"\n]*"|„[^“\n]*“', lambda m: ' '*len(m[0]), text).casefold()
    found = mentions(text)
    declarations, bindings = {}, {}
    from src.iCCModules.imageCompositeConverterRepresentation import description_object_limits
    inventory = description_object_limits(text)
    explicit = {}
    for mention in found:
        if not mention['reference'] and mention['count'] is not None:
            explicit[mention['kind']] = explicit.get(mention['kind'],0)+mention['count']
    implicit = {kind:max(0,count-explicit.get(kind,0)) for kind,count in inventory.items()}
    for i, mention in enumerate(found):
        kind = mention['kind']
        if kind not in CLOSED:
            continue
        if not mention['reference']:
            # An unquantified summary may precede the actual declaration.
            # It must not reserve an extra ordinal ahead of "Ein ...".
            count = mention['count']
            if count is None:
                count = min(1,implicit.get(kind,0))
                implicit[kind] = implicit.get(kind,0)-count
            start = declarations.get(kind, 0)
            if start+count > 64:
                return [dict(kind=kind, claim='unresolved_paint_scope')]
            bindings[i] = list(range(start, start+count))
            declarations[kind] = start+count
    claims = []
    for i, mention in enumerate(found):
        kind = mention['kind']
        if kind not in CLOSED:
            continue
        start = mention['evidence']['start']
        end = found[i+1]['evidence']['start'] if i+1 < len(found) else len(text)
        clause = re.split(r'[.!?;\n]', text[start:end], maxsplit=1)[0]
        # Do not inherit paint belonging to a new subject or coordinated noun.
        clause = re.split(r'\b(?:und|aber|während)\s+(?:der|die|das|ein\w*)\b', clause, maxsplit=1)[0]
        outline = bool(re.search(OUTLINE, clause))
        filled = bool(re.search(FILLED, clause)) or any(
            not re.search(r'\b(?:ohne|nicht|kein[enrms]*)\s+(?:[a-zäöüß]+\s+){0,2}$', clause[:m.start()])
            for m in re.finditer(r'\bfüllung\b', clause))
        if re.search(r'\b(?:nicht|keinesfalls)\s+(?:ungefüllt|gefüllt)', clause):
            # Negative predicates have opposite polarity; never match the
            # positive word hidden inside them.
            outline = bool(re.search(r'\bnicht\s+gefüllt', clause))
            filled = bool(re.search(r'\bnicht\s+ungefüllt', clause))
        stroke_gray = positive_paint_match(r'\bgrau[enrms]*\s+(?:rand|kontur)\b', clause)
        fill_red = positive_paint_match(r'\brot[enrms]*\s+(?:füllung|hintergrund)\b', clause)
        white_stroke = positive_paint_match(r'\bweiss[enrms]*\s+(?:rand|kontur)\b', clause)
        if not outline and not filled and not white_stroke and not stroke_gray and not fill_red:
            continue
        indices = bindings.get(i, [])
        if not indices and mention['count'] is None and declarations.get(kind)==1:
            indices = [0]
        universal = mention['universal'] or (mention['count'] is not None and
                    mention['count'] == declarations.get(kind))
        if mention['reference']:
            indices = list(range(declarations.get(kind, 1))) if universal or declarations.get(kind, 1)==1 else []
        if not indices:
            claims.append(dict(kind=kind, claim='unresolved_paint_scope'))
            continue
        entry = dict(kind=kind, claim='primitive_paint', indices=indices,
                     fill='outline' if outline else 'filled' if filled else 'unspecified')
        if outline and filled:
            entry['fill'] = 'conflicting'
        if white_stroke:
            entry['white_stroke'] = True
        if stroke_gray:
            entry['stroke_family'] = 'gray'
        if fill_red:
            entry['fill_family'] = 'red'
            if entry['fill']=='unspecified':
                entry['fill'] = 'filled'
        claims.append(entry)
    return claims


def constrain_primitive_paint(program, values, claims):
    modes = {}
    for claim in claims:
        if claim['claim'] == 'unresolved_paint_scope':
            raise ValueError('scoped_paint:unresolved_scope')
        indices = {}
        for i,obj in enumerate(program['objects']):
            if obj['kind']==claim['kind']:
                indices[paint_object_ordinal(obj,len(indices),program)] = i
        for ordinal in claim['indices']:
            if ordinal not in indices:
                raise ValueError('scoped_paint:missing_objects')
            row = indices[ordinal]
            mode = claim['fill']
            key = (claim['kind'], ordinal)
            if mode != 'unspecified':
                modes.setdefault(key, set()).add(mode)
            if claim['fill'] == 'conflicting' or len(modes.get(key, set())) > 1:
                raise ValueError('scoped_paint:conflicting_fill')
            if mode != 'unspecified':
                values[row,15] = 0. if mode=='outline' else max(.15, values[row,15])
            if claim.get('white_stroke'):
                values[row,9:12] = 1.
            for field,channel in (('fill_family',6),('stroke_family',9)):
                if field in claim:
                    values[row,channel:channel+3] = project_color_family(values[row,channel:channel+3],claim[field])
                    if field=='fill_family':
                        values[row,12:15] = project_color_family(values[row,12:15],claim[field])
    return values


def validate_primitive_paint(svg, claims):
    from src.iCCModules.imageCompositeConverterDescriptionScene import native_scene_geometry
    if not claims:
        return
    if any(c['claim']=='unresolved_paint_scope' for c in claims):
        raise ValueError('scoped_paint:unresolved_scope')
    shapes = native_scene_geometry(svg, ignore_canvas_background=not any(
        c['kind'] in {'rect','square','rhombus'} for c in claims))
    obligations = {}
    for claim in claims:
        for index in claim['indices']:
            obligations.setdefault((claim['kind'],index), []).append(claim)


    choices = [[i for i,s in enumerate(shapes) if all(primitive_paint_accepts(s,c) for c in bundle)]
               for bundle in obligations.values()]
    # Augmenting paths provide one consistent injective assignment even when
    # several equal primitives are drawn in a different order.
    assigned = {}
    def match(obj, visited):
        for candidate in choices[obj]:
            if candidate in visited:
                continue
            visited.add(candidate)
            if candidate not in assigned or match(assigned[candidate], visited):
                assigned[candidate] = obj
                return True
        return False
    if not all(match(obj,set()) for obj in range(len(choices))):
        raise ValueError('scoped_paint:primitive_obligation')


def primitive_paint_accepts(shape, claim):
    from PIL import ImageColor
    if claim['kind'] not in shape['kinds'] or not shape['paint_visible']:
        return False
    paint = shape['paint']
    visible_fill = (paint['fill'] not in {'none','transparent'} and shape['fill_opacity'] > 0)
    visible_stroke = (paint['stroke'] not in {'none','transparent'} and
                      shape['stroke_opacity'] > 0 and np.max(np.linalg.eigvalsh(shape['stroke_tensor'])) > 0)
    if claim['fill']=='conflicting':
        return False
    if claim['fill']=='filled' and not visible_fill:
        return False
    if claim['fill']=='outline' and (visible_fill or not visible_stroke):
        return False
    for field,attribute in (('fill_family','fill'),('stroke_family','stroke')):
        if field in claim:
            if attribute=='stroke' and not visible_stroke or attribute=='fill' and not visible_fill:
                return False
            try:
                if attribute=='fill' and paint[attribute].startswith('url('):
                    colors=shape.get('fill_colors', [])
                    if not colors or not all(color_family_matches(rgb,claim[field]) for rgb in colors):
                        return False
                else:
                    rgb = np.asarray(ImageColor.getrgb(paint[attribute]),dtype=float)/255
                    if len(rgb)!=3 or not color_family_matches(rgb,claim[field]):
                        return False
            except ValueError:
                return False
    if claim.get('white_stroke'):
        # A nominal white color with tiny width or near-zero alpha does not
        # preserve the described visible white contour. Match the model's
        # minimum native stroke width, in displayed coordinates.
        if (not visible_stroke or shape['stroke_opacity'] < .99
                or np.max(np.linalg.eigvalsh(shape['stroke_tensor'])) < .35**2):
            return False
        try:
            if ImageColor.getrgb(paint['stroke']) != (255,255,255):
                return False
        except ValueError:
            return False
    return True


def project_color_family(rgb, family):
    """Retain tone variation inside the explicitly named color family."""
    import colorsys
    rgb = np.clip(np.asarray(rgb,dtype=float),0.,1.)
    if family=='gray':
        return np.full(3,np.clip(rgb[0],.05,.95))
    if family=='red':
        hue,saturation,value = colorsys.rgb_to_hsv(*rgb)
        # Red spans the wrap at zero; pinkish JPEG reds remain in this cone.
        if 1/12 < hue < 11/12:
            hue = 1/12 if hue<.5 else 11/12
        return np.asarray(colorsys.hsv_to_rgb(hue,max(.25,saturation),max(.2,value)))
    raise ValueError('unsupported_color_family')


def color_family_matches(rgb, family):
    import colorsys
    if family=='gray':
        return np.ptp(rgb)<=2/255 and .04<=rgb.mean()<=.96
    if family=='red':
        hue,saturation,value=colorsys.rgb_to_hsv(*rgb)
        return (hue<=1/12+.012 or hue>=11/12-.012) and saturation>=.22 and value>=.19
    return False
