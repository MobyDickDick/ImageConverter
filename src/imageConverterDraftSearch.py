"""Image-grounded analytic starts and continuing native primitive variations.

Contours only estimate circles, ellipses, rectangles and triangles. They are
never exported as paths. These hypotheses are drafts, not semantic acceptance.
"""
from __future__ import annotations

import hashlib
import json
import copy
import math
import re
import shutil
import subprocess
import time
from pathlib import Path

import cv2
import numpy as np

from src.iCCModules.imageCompositeConverterSceneProgram import STRIDE, VERSION, program_svg
from src.iCCModules.imageCompositeConverterSearchCycle import SearchCycle
from src.imageConverterSearchHistory import SearchHistory
from src.imageConverterParameterSpace import (
    BroadParameters, ParameterVisits, active_fields, anchored_resize, combined_parameter, local_parameter, local_history, local_schedule_key, repair_parameters,
)

KINDS = ('circle', 'ellipse', 'rect', 'square', 'rhombus', 'triangle', 'line')
FONTS = tuple((family, weight) for family in ('Arial', 'Times New Roman', 'Courier New')
              for weight in (400, 700))


def font_neighbor(program, values, turn):
    """Compare discrete typography at the incumbent's measured pose and paint."""
    labels = [i for i,obj in enumerate(program['objects']) if obj['kind']=='text']
    if not labels:
        return None
    index = labels[turn % len(labels)]
    obj = program['objects'][index]
    current = (obj.get('font_family','Arial'),int(obj.get('font_weight',700)))
    alternatives = [font for font in FONTS if font!=current]
    family,weight = alternatives[(turn//len(labels)) % len(alternatives)]
    variant = copy.deepcopy(program)
    variant['objects'][index].update(font_family=family,font_weight=weight)
    return variant,values.copy(),index


def typography_neighbor(program, values, turn):
    """Stable Cartesian schedule, unaffected by changes to the incumbent font."""
    labels = [i for i,obj in enumerate(program['objects']) if obj['kind']=='text']
    if not labels:
        return None
    index = labels[turn%len(labels)]
    slot = (turn//len(labels)) % (len(FONTS)*2)
    family,weight = FONTS[slot%len(FONTS)]
    variant = copy.deepcopy(program)
    variant['objects'][index].update(font_family=family,font_weight=weight,
                                    text_decoration='underline' if slot//len(FONTS) else 'none')
    return variant,values.copy(),index


def restored_typography(program, svg):
    """Retain discrete text variants when importing archived observations."""
    from xml.etree import ElementTree as ET
    nodes = {node.get('id'):node for node in ET.fromstring(svg).iter()
             if node.tag.rsplit('}',1)[-1]=='text'}
    variant = copy.deepcopy(program)
    for obj in variant['objects']:
        node = nodes.get(obj['id'])
        if obj['kind']=='text' and node is not None:
            for field in ('font_family','font_weight','text_decoration'):
                value = node.get(field.replace('_','-'))
                if value is not None:
                    obj[field] = int(value) if field=='font_weight' else value
    return variant


def native_typography(svg, turn):
    from xml.etree import ElementTree as ET
    root = ET.fromstring(svg)
    labels = [node for node in root.iter() if node.tag.rsplit('}',1)[-1]=='text']
    if not labels:
        return None
    stub = dict(objects=[dict(id=str(i),kind='text') for i in range(len(labels))])
    variant,_,index = typography_neighbor(stub,np.zeros((len(labels),STRIDE)),turn)
    for field in ('font_family','font_weight','text_decoration'):
        labels[index].set(field.replace('_','-'),str(variant['objects'][index][field]))
    return ET.tostring(root,encoding='unicode')


def native_combined(svg, observations, losses, turn, *, grayscale=False):
    """Coupled scalar proposals for templates that have no primitive model."""
    from xml.etree import ElementTree as ET
    from src.imageConverterSample import parameters, adjusted, NUMBER
    def vector(source):
        root = ET.fromstring(source)
        fields = [f for f in parameters(root) if not (grayscale and f[2]=='color')]
        locations = {node:i for i,node in enumerate(root.iter())}
        schema = ([(locations[node],attr,kind,index) for node,attr,kind,index in fields],
                  [(node.tag,node.get('id'),node.get('font-family'),node.get('font-weight'),
                    node.get('text-decoration')) for node in root.iter()])
        values = np.array([int(node.get(attr)[1+index*2:3+index*2],16) if kind=='color'
                           else float(NUMBER.findall(node.get(attr))[index])
                           for node,attr,kind,index in fields])
        return root,fields,schema,values
    root,fields,schema,base = vector(svg)
    if len(fields)<2:
        return None
    # Scale geometry and paint separately before the shared regression.
    scales = np.array([1. if kind=='color' else .02 if attr.endswith('opacity')
                       else .5 for _,attr,kind,_ in fields])
    history = SearchHistory()
    for source,loss in zip(observations[-64:],losses[-64:]):
        try:
            _,_,other_schema,values = vector(source)
            if other_schema==schema:
                history.add(values/scales,loss)
        except (ValueError,TypeError,IndexError):
            continue
    from src.imageConverterParameterSpace import combined_vector
    proposal,operator = combined_vector(base/scales,scales=np.ones(len(fields)),
                                       turn=turn,rows=history.rows,losses=history.losses)
    for (node,attr,kind,index),delta in zip(fields,(proposal-base/scales)*scales):
        if abs(delta)>1e-12:
            node.set(attr,adjusted(node.get(attr),kind,index,float(delta),attr))
    return ET.tostring(root,encoding='unicode'),operator


def transfer_object_proposal(incumbent, program, values, index):
    """Fit one proposed object into the measured scene, preserving its peers."""
    if incumbent is None:
        return None
    base,measured=incumbent
    objects={obj['id']:obj for obj in base['objects']}
    if {obj['id']:obj['kind'] for obj in program['objects']}!={key:obj['kind'] for key,obj in objects.items()}:
        return None
    source=program['objects'][index]
    if source.get('label')!=objects[source['id']].get('label'):
        return None
    target=next(i for i,obj in enumerate(base['objects']) if obj['id']==source['id'])
    variant=copy.deepcopy(base)
    # Constraints, layer order and other objects stay with the measured scene.
    # Typography belongs to the proposed label; geometry is repaired and the
    # whole SVG is independently checked by the ordinary measurement path.
    for name in ('font_family','font_weight','text_decoration'):
        if name in source:
            variant['objects'][target][name]=source[name]
        else:
            variant['objects'][target].pop(name,None)
    candidate=measured.copy()
    candidate[target]=values[index]
    return variant,candidate,target


def declared_program(description):
    """Compile a complete inventory, without selecting a symbol family."""
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions
    assertions = description_assertions(description)
    if assertions.get('inventory_error'):
        return None
    from src.iCCModules.imageCompositeConverterSceneProgram import scene_program
    from src.iCCModules.imageCompositeConverterDescriptionScene import scene_search_program
    constrained = scene_program(description)
    if constrained:
        return scene_search_program(assertions['description_scene'], constrained)
    counts = assertions.get('objects', {})
    labels = assertions.get('labels', [])
    if (not counts or assertions.get('inventory_error') or set(counts)-set((*KINDS, 'diagonal', 'text'))
            or counts.get('text', 0) != len(labels)
            or sum(counts.values())+assertions.get('symbol_strokes',0) > 20):
        return None
    objects = [dict(id=f'{kind}_{i}', kind=kind) for kind in KINDS
               for i in range(counts.get(kind, 0))]
    objects.extend(dict(id=f'diagonal_{i}',kind='line',role='diagonal')
                   for i in range(counts.get('diagonal',0)))
    objects.extend(dict(id=f'symbol_{i}',kind='line',role='symbol')
                   for i in range(assertions.get('symbol_strokes',0)))
    objects.extend(dict(id=f'text_{i}', kind='text', label=label) for i, label in enumerate(labels))
    fallback = dict(schema=VERSION, objects=objects, relations=[], paint_claims=[],
                    outline=False, no_gradient=False)
    return scene_search_program(assertions['description_scene'], fallback)


def validate_proposal_geometry(svg, assertions, *, compiled_only=False):
    """Keep structure exact while paint can still improve over several probes."""
    from src.iCCModules.imageCompositeConverterDescriptionScene import validate_scene_relations,validate_known_geometry
    validate_known_geometry(svg,assertions,complete_inventory=True)
    if not compiled_only and assertions.get('description_scene'):
        validate_scene_relations(svg,assertions['description_scene'])


def constrain_search_proposal(svg, program, assertions, width, height, background=(255,255,255)):
    """Project importable native edits, then validate the exact contained SVG."""
    from src.iCCModules.imageCompositeConverterCanvas import contain_svg
    svg = contain_svg(svg,width,height)
    try:
        validate_proposal_geometry(svg,assertions,compiled_only=True)
        return svg, None
    except ValueError as original:
        from src.iCCModules.imageCompositeConverterSceneProgram import sample_parameters
        values = sample_parameters(program,svg,width,height,project=True) if program else None
        if values is None:
            raise original
        values = values.reshape(-1,STRIDE)
        repaired = contain_svg(program_svg(program,values,width,height,background),width,height)
        validate_proposal_geometry(repaired,assertions,compiled_only=True)
        return repaired, (program,values)


def rectangle_rim_geometry(image, bounds, fill, rim, background):
    """Recover centerline edges from the two antialiased sides of a rim."""
    x,y,w,h = bounds
    edges = []
    widths = []
    for axis,start,length,other,span in ((0,x,w,y,h),(1,y,h,x,w)):
        region = image[other+span//4:other+3*span//4] if axis==0 else image[:,other+span//4:other+3*span//4].transpose(1,0,2)
        profile = np.median(region,axis=0).astype(float)
        for side in (-1,1):
            indices = np.arange(max(0,start-2),min(len(profile),start+length+2))
            if side==1:
                indices = indices[::-1]
            indices = indices[:min(len(indices),max(6,length//4))]
            samples = profile[indices]
            darkness = np.linalg.norm(samples-fill,axis=1)
            peak = int(np.argmax(darkness))
            if peak<1 or peak+1>=len(indices):
                return None
            def crossing(a,b,origin,target):
                delta = target-origin
                energy = float(delta@delta)
                if energy<25:
                    return None
                values = ((samples-origin)@delta)/energy
                for i in range(a,b):
                    if values[i]<=.5<values[i+1]:
                        fraction=(.5-values[i])/(values[i+1]-values[i])
                        return indices[i]+.5+fraction*(indices[i+1]-indices[i])
                return None
            outer = crossing(0,peak,background,rim)
            inner = crossing(peak,len(indices)-1,rim,fill)
            if outer is None or inner is None:
                return None
            thickness = abs(inner-outer)
            if not .35<=thickness<=min(w,h)*.15:
                return None
            edges.append((outer+inner)/2)
            widths.append(thickness)
    left,right,top,bottom = edges
    if min(right-left,bottom-top)<=0:
        return None
    return ((left+right)/2,(top+bottom)/2,right-left,bottom-top,float(np.median(widths)))


def hypotheses(image, description, rng):
    """Propose small native inventories from separated raster regions and hints."""
    h, w = image.shape[:2]
    background = np.median(np.concatenate((image[0], image[-1], image[:, 0], image[:, -1])), axis=0)
    mask = (np.max(abs(image.astype(float)-background), axis=2) > 25).astype('uint8')
    proposals = {kind: [] for kind in (*KINDS, 'text')}
    from src.iCCModules.imageCompositeConverterLineEvidence import line_evidence
    detected_lines = line_evidence(image).lines
    foreground = np.argwhere(mask)
    if not len(foreground):
        if not detected_lines:
            return []
        # A faint line may be measurable locally without crossing the global
        # foreground threshold. Do not discard its detection at this gate.
        for evidence in detected_lines:
            a,b = np.rint(evidence['points']).astype(int)
            cv2.line(mask,tuple(a),tuple(b),1,2)
        foreground = np.argwhere(mask)
    y0, x0 = foreground.min(axis=0); y1, x1 = foreground.max(axis=0)+1
    ink = np.percentile(image[mask.astype(bool)], 20, axis=0)[::-1]/255

    def row(cx, cy, sx, sy, angle=0., fill=None):
        p = np.full(STRIDE, .5)
        p[:6] = [cx/w, cy/h, sx/w, sy/h, angle/(2*math.pi) % 1, 1/(min(w,h)*.1)]
        left, right = max(0,int(cx-sx*.35)), min(w,int(cx+sx*.35)+1)
        top, bottom = max(0,int(cy-sy*.35)), min(h,int(cy+sy*.35)+1)
        region = image[top:bottom,left:right]
        p[6:9] = np.median(region.reshape(-1,3),axis=0)[::-1]/255 if fill is None and region.size else (ink if fill is None else fill)
        p[9:12] = ink; p[12:15] = p[6:9]; p[15:17] = [.5, .25]
        return p

    # A filled surface and an antialiased connector can form one contour.
    # Erosion alone may leave the connector attached and shrinks the surface.
    # Openings at several thicknesses remove thin attachments and restore the
    # surviving surface extent. All masks only propose analytic primitives;
    # the original pixels and independent acceptance gates remain unchanged.
    thresholds=[mask,cv2.erode(mask,np.ones((3,3),dtype='uint8'))]
    sizes=sorted({3,5,9,2*round(min(w,h)*.025)+1})
    for size in sizes:
        if 3<=size<=min(w,h):
            thresholds.append(cv2.morphologyEx(mask,cv2.MORPH_OPEN,np.ones((size,size),dtype='uint8')))
    for threshold in thresholds:
        contours = cv2.findContours(threshold, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)[0]
        for contour in sorted(contours, key=cv2.contourArea, reverse=True)[:40]:
            if len(contour) < 3 or cv2.contourArea(contour) < 5:
                continue
            x,y,bw,bh = cv2.boundingRect(contour)
            if min(bw,bh) < 3:
                continue
            hull = cv2.convexHull(contour)
            polygon = cv2.approxPolyDP(hull, .045*cv2.arcLength(hull, True), True)[:,0].astype(float)
            if len(polygon) == 3:
                lengths = np.linalg.norm(np.roll(polygon,-1,axis=0)-polygon,axis=1)
                tip_index = min(range(3), key=lambda i: abs(lengths[i]-lengths[(i-1)%3]))
                tip = polygon[tip_index]; base = np.delete(polygon,tip_index,axis=0)
                direction = tip-base.mean(axis=0); center = (tip+base.mean(axis=0))/2
                proposals['triangle'].append(row(*center, np.linalg.norm(direction),
                    np.linalg.norm(base[0]-base[1]), math.atan2(direction[1],direction[0])))
            elif len(polygon) == 4:
                candidate = row(x+bw/2,y+bh/2,bw,bh)
                # Filled surfaces can dominate a global foreground percentile.
                # Observe the rectangle's own rim rather than seeding it with
                # the fill color or a separate, darker text glyph.
                patch = image[y:y+bh,x:x+bw]
                border = np.ones((bh,bw), dtype=bool)
                band = max(1,min(4,min(bw,bh)//5))
                border[band:-band,band:-band] = False
                rim = patch[border].astype(float)
                fill = candidate[6:9][::-1]*255
                contrast = np.max(abs(rim-fill),axis=1)
                if len(rim) and contrast.max() > 25:
                    core = rim[contrast >= max(25.,float(np.percentile(contrast,75)))]
                    candidate[9:12] = np.median(core,axis=0)[::-1]/255
                    geometry = rectangle_rim_geometry(image,(x,y,bw,bh),fill,
                        candidate[9:12][::-1]*255,background)
                    if geometry is not None:
                        cx,cy,sx,sy,sw = geometry
                        candidate[:4] = [cx/w,cy/h,sx/w,sy/h]
                        candidate[5] = sw/(min(w,h)*.1)
                proposals['rect'].append(candidate)
            if len(contour) >= 5:
                (cx,cy),(sx,sy),angle = cv2.fitEllipse(contour)
                if min(sx,sy) >= 3 and max(sx,sy) < max(w,h)*1.5:
                    kind = 'circle' if abs(sx-sy) < max(2., .15*max(sx,sy)) else 'ellipse'
                    candidate = row(cx,cy,sx,sy,math.radians(angle))
                    boundary = np.zeros((h,w), 'uint8')
                    cv2.drawContours(boundary, [contour], -1, 1, 2)
                    rim = image[boundary.astype(bool)].astype(float)
                    fill = candidate[6:9][::-1]*255
                    contrast = np.max(abs(rim-fill),axis=1)
                    if len(rim) and contrast.max() > 25:
                        core = rim[contrast >= max(25.,float(np.percentile(contrast,75)))]
                        candidate[9:12] = np.median(core,axis=0)[::-1]/255
                    proposals[kind].append(candidate)
    for evidence in detected_lines:
        (x1,y1),(x2,y2) = evidence['points']
        candidate = row((x1+x2)/2,(y1+y2)/2,math.hypot(x2-x1,y2-y1),1,
                        math.atan2(y2-y1,x2-x1))
        # A thin stroke can occupy much less of the source than its backing
        # surface. Observe its local contrast core instead of the global
        # foreground percentile, which mostly measures that surface's paint.
        direction = np.asarray([x2-x1,y2-y1],dtype=float)
        normal = np.asarray([-direction[1],direction[0]])/np.linalg.norm(direction)
        centers = np.asarray([x1,y1])+np.linspace(.15,.85,32)[:,None]*direction
        grid = centers[:,None,:]+np.asarray([-3.,-1.,-.5,0.,.5,1.,3.])[None,:,None]*normal
        patch = cv2.remap(image.astype('float32'),grid[:,:,0].astype('float32'),
                          grid[:,:,1].astype('float32'),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
        backing = (patch[:,0]+patch[:,-1])/2
        core = patch[:,1:-1]
        strongest = np.argmax(np.max(abs(core-backing[:,None,:]),axis=2),axis=1)
        local_ink = np.median(core[np.arange(len(core)),strongest],axis=0)[::-1]/255
        # Sampling an antialiased edge can bias its core slightly toward the
        # backing. Keep a compatible foreground estimate; replace it when the
        # local stroke demonstrates a distinct paint instead of that surface.
        if np.max(abs(local_ink-ink)) > 16/255:
            candidate[9:12] = local_ink
        proposals['line'].append(candidate)
    # Independent contrast components propose text boxes anywhere on the
    # canvas. No enclosing circle, catalog ID or particular letter is assumed.
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    for level in (80, 120, 160, 200):
        count, regions, stats, centers = cv2.connectedComponentsWithStats((gray < level).astype('uint8'))
        for index in range(1, count):
            x,y,bw,bh,area = stats[index]
            if area < 3 or min(bw,bh) < 2 or bw > w*.85 or bh > h*.85:
                continue
            samples=image[regions == index].astype(float)
            contrast=np.max(abs(samples-background),axis=1)
            # Antialiasing pixels are mixtures with the surrounding surface,
            # not a glyph's paint. Observe the strongest-contrast core so a
            # thin label does not start permanently too pale.
            core=samples[np.argsort(contrast)[-max(1,math.ceil(len(samples)*.25)):]]
            color=np.median(core,axis=0)[::-1]/255
            proposals['text'].append(row(x+bw/2,y+bh/2,bw,bh/.72,fill=color))
    # Overlapping inner/outer boundaries are alternative fits of one object.
    for kind, rows in proposals.items():
        unique = []
        for p in rows:
            if not any(np.linalg.norm((p[:2]-q[:2])*[w,h]) < 2
                       and np.linalg.norm((p[2:4]-q[2:4])*[w,h]) < 4 for q in unique):
                unique.append(p)
        proposals[kind] = unique
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import normalize_description
    from src.iCCModules.imageCompositeConverterRepresentation import description_object_limits
    text = normalize_description(description)
    declared = declared_program(description)
    counts = description_object_limits(text)
    if counts and declared is None:
        # Unimplemented inventories are not permission to replace specified
        # shapes. Existing native SVGs can still be explored and refined.
        return []
    kinds = [kind for kind in ('circle','ellipse','rect','square','triangle','line')
             for _ in range(min(6,counts.get(kind,0)))]
    if re.search(r'\bkelle\b', text, re.I):
        if 'circle' not in kinds and 'square' not in kinds:
            kinds.append('circle')
        if 'line' not in kinds:
            kinds.append('line')
    inferred = [kind for kind in ('circle','triangle','rect','ellipse')
                for _ in proposals[kind][:3]]
    inventories = [[obj['kind'] for obj in declared['objects']]] if declared else ([kinds[:10]] if kinds else [])
    if inferred and not declared:
        inventories.append(inferred[:8])
    # A broad analytic proposal still produces a real draft when language and
    # region classification are both inconclusive.
    if not declared:
        inventories.extend([['ellipse'], ['rect']])
    result = []
    for inventory in inventories:
        if not inventory:
            continue
        objects = copy.deepcopy(declared['objects']) if declared else [dict(id=f'object_{i}',kind=kind) for i,kind in enumerate(inventory)]
        program = (copy.deepcopy(declared) if declared else
                   dict(schema=VERSION,objects=objects,relations=[],paint_claims=[],
                        outline=False,no_gradient=False))
        values=[]; used={}
        for kind in inventory:
            options=proposals.get('rect' if kind == 'square' else kind,[])
            index=used.get(kind,0); used[kind]=index+1
            if options:
                p=options[index%len(options)].copy()
            else:
                p=row((x0+x1)/2,(y0+y1)/2,max(3,x1-x0),max(3,y1-y0))
                if len(inventory)>1:
                    p[:2] += rng.uniform(-.2,.2,2)
                    p[2:4] *= .5
            values.append(p)
        values = np.array(values)
        result.append((program, values))
        # Every element gets independent alternative starts. Whole scenes
        # retain all declared objects even when a region has weak evidence.
        for i, kind in enumerate(inventory):
            for alternative in proposals.get('rect' if kind == 'square' else kind,[])[:8]:
                variant = values.copy(); variant[i] = alternative
                result.append((copy.deepcopy(program), variant))
        for family, weight in FONTS if 'text' in inventory else ():
            variant = copy.deepcopy(program)
            for obj in variant['objects']:
                if obj['kind'] == 'text':
                    obj.update(font_family=family, font_weight=weight)
            result.append((variant, values.copy()))
    from src.iCCModules.imageCompositeConverterSceneConstraints import constraint_variants
    return [(variant,values.copy()) for program,values in result for variant in constraint_variants(program)]


def observed_text_starts(pool,width,height,deadline):
    """Try observed glyph boxes without perturbing the seeded layout prefix."""
    from src.iCCModules.imageCompositeConverterTextGeometry import parameters_from_ink_box
    seen = {}
    for program,values in pool:
        for index,obj in enumerate(program['objects']):
            if obj['kind']!='text':
                continue
            boxes = seen.setdefault(obj['id'],set())
            key = tuple(values[index,:4])
            if key in boxes or len(boxes)>=4:
                continue
            boxes.add(key)
            center = values[index,:2]*[width,height]
            extent = values[index,2:4]*[width,height*.72]
            for family,weight in FONTS:
                for margin in (0.,.5):
                    if time.time()>=deadline:
                        return
                    variant = copy.deepcopy(program)
                    variant['objects'][index].update(font_family=family,font_weight=weight)
                    candidate = values.copy()
                    try:
                        candidate[index,:4] = parameters_from_ink_box(obj['label'],
                            [*(center-extent/2-margin),*(center+extent/2+margin)],width,height,family,weight)
                    except ValueError:
                        continue
                    yield variant,candidate,index


def text_matches(image, pool, render, deadline, *, yield_probes=False):
    """Compare native glyph hypotheses across the entire source, per instance.

    Measured ink bounds, rather than nominal font boxes, determine placement.
    Matching proposes poses only; the complete composition decides acceptance.
    """
    h,w = image.shape[:2]
    background = np.median(np.concatenate((image[0],image[-1],image[:,0],image[:,-1])),axis=0)
    target = np.maximum(0,np.mean(background-image.astype(float),axis=2)).astype('float32')
    base, values = pool[0]
    for index, obj in enumerate(base['objects']):
        if obj['kind'] != 'text':
            continue
        sizes = []
        for _, candidate in pool:
            size = candidate[index,2:4]
            if not any(np.allclose(size, old) for old in sizes):
                sizes.append(size.copy())
        for size in sizes[:4]:
            for scale in (.8,1.,1.25):
                for family, weight in FONTS:
                    if time.time() >= deadline:
                        return
                    glyph = dict(obj, font_family=family, font_weight=weight)
                    program = dict(base, objects=[glyph])
                    p = values[index].copy()
                    p[:2] = .5; p[2:4] = np.minimum(size*scale,.7); p[6:9] = 0
                    template = render(program_svg(program,[p],w,h),w,h)
                    if yield_probes:
                        # One font probe must hand control back too. A long
                        # sequence of unmatched probes cannot monopolize a
                        # free block before its first complete-scene proposal.
                        yield None,None,index
                    if template is None:
                        continue
                    ink = np.maximum(0,255-np.mean(template,axis=2)).astype('float32')
                    ys,xs = np.where(ink > 25)
                    if not len(xs):
                        continue
                    left,top,right,bottom = xs.min(),ys.min(),xs.max()+1,ys.max()+1
                    patch = ink[top:bottom,left:right].copy()
                    scores = cv2.matchTemplate(target,patch,cv2.TM_CCOEFF_NORMED)
                    for _ in range(3):
                        _,score,_,position = cv2.minMaxLoc(scores)
                        if not np.isfinite(score) or score < .25:
                            break
                        x,y = position
                        candidate = values.copy()
                        candidate[index] = p
                        candidate[index,:2] += [(x-left)/w,(y-top)/h]
                        region = image[y:y+bottom-top,x:x+right-left]
                        observed = region[patch > 45]
                        if len(observed):
                            candidate[index,6:9] = np.percentile(observed,15,axis=0)[::-1]/255
                        proposed = copy.deepcopy(base)
                        proposed['objects'][index] = glyph
                        yield proposed,candidate,index
                        dx,dy = max(1,(right-left)//2),max(1,(bottom-top)//2)
                        scores[max(0,y-dy):y+dy+1,max(0,x-dx):x+dx+1] = -1


def candidate_rank(svg, quality, assertions):
    """Use the same inventory and image ordering across both strategies."""
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import validate_svg_assertions
    from src.iCCModules.imageCompositeConverterRepresentation import object_limit_excess
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import vector_quality_score
    try:
        if assertions is None:
            raise ValueError('unresolved_description')
        validate_svg_assertions(svg,assertions)
        error = False
    except ValueError:
        error = True
    assertions = assertions or {}
    excess = object_limit_excess(svg,assertions.get('objects',{}),
        complete=assertions.get('objects_complete',False),
        symbol_strokes=assertions.get('symbol_strokes',0)) if assertions.get('objects') else 0
    structural_error = bool(excess)
    scene = assertions.get('description_scene')
    if scene:
        try:
            validate_proposal_geometry(svg,assertions,compiled_only=True)
        except ValueError:
            structural_error = True
    return (structural_error,error or not quality.get('regional_geometry',{}).get('passed',True),not quality['passed'],
            quality.get('selection_score',vector_quality_score(quality)))


def native_neighbor(svg, turn, *, grayscale=False, rng=None, broad=False):
    """Vary native SVG parameters while retaining every existing element.

    Local coordinate passes always start at the shared incumbent. Broad
    proposals change several parameters together and need not be competitive
    immediately; they never become the displayed incumbent merely by existing.
    """
    from xml.etree import ElementTree as ET
    from src.imageConverterSample import parameters, adjusted
    root = ET.fromstring(svg)
    view = [float(v) for v in root.get('viewBox','').replace(',',' ').split()]
    canvas = view if len(view)==4 else (0.,0.,float(root.get('width',64)),float(root.get('height',64)))
    def canvas_backing(node):
        if node.tag.rsplit('}',1)[-1]!='rect' or node.get('stroke','none')!='none':
            return False
        if node.get('data-role')=='background':
            return True
        try:
            return (not node.get('transform') and np.allclose(
                [float(node.get(k,'0')) for k in ('x','y','width','height')],canvas,
                rtol=0.,atol=1e-9))
        except ValueError:
            return False
    # Exporters often wrap the drawing in identity groups. Lift only a leading
    # backing through wrappers that carry no paint, clipping or other context.
    from src.iCCModules.imageCompositeConverterArrowAssertions import _transform
    leading = next((node for node in root if node.tag.rsplit('}',1)[-1] not in
                    {'defs','style','title','desc','metadata'}), None)
    parent, node = root, leading
    while node is not None and node.tag.rsplit('}',1)[-1]=='g':
        if set(node.attrib)-{'transform'} or not np.allclose(_transform(node.get('transform','')), (1,0,0,1,0,0)):
            break
        parent, node = node, next(iter(node), None)
    if node is not None and parent is not root and canvas_backing(node):
        parent.remove(node)
        root.insert(list(root).index(leading),node)
    if broad:
        from src.iCCModules.imageCompositeConverterArrowAssertions import _compose,_transform
        from src.iCCModules.imageCompositeConverterRepresentation import EXCLUDED
        x,y,width,height=canvas
        content=[]
        for node in list(root):
            tag=node.tag.rsplit('}',1)[-1]
            if tag in EXCLUDED or tag in {'title','desc','metadata'}:
                continue
            if canvas_backing(node):
                continue
            content.append(node)
        if not content:
            return None
        if len(content)==1 and content[0].get('data-native-exploration')=='1':
            group=content[0]
        else:
            group=ET.Element('{http://www.w3.org/2000/svg}g',{'data-native-exploration':'1'})
            for node in content:
                root.remove(node);group.append(node)
            root.append(group)
        dx,dy=rng.normal(0,.06,2)*[width,height]
        factor=float(rng.uniform(.8,1.2));cx,cy=x+width/2,y+height/2
        delta=f'translate({dx} {dy}) translate({cx} {cy}) scale({factor}) translate({-cx} {-cy})'
        transform=_compose(_transform(delta),_transform(group.get('transform','')))
        group.set('transform','matrix('+' '.join(f'{v:.12g}' for v in transform)+')')
        return ET.tostring(root,encoding='unicode')
    if (not broad and turn%8 in (0,1)) or (broad and turn%8 in (0,3)):
        # Move a containing form and its following contents together. Shared
        # vertices, inner marks and parallel rails then survive the proposal;
        # changing their unrelated coordinates one by one cannot do that.
        from src.iCCModules.imageCompositeConverterRepresentation import drawing_nodes, path_points
        from src.iCCModules.imageCompositeConverterArrowAssertions import _compose, _transform
        enclosures = []
        for location,node in drawing_nodes(root):
            kind = node.tag.rsplit('}',1)[-1]
            if kind == 'rect':
                x,y,w,h = (float(node.get(k,'0')) for k in ('x','y','width','height'))
                if canvas_backing(node):
                    continue
                bounds = np.array([[x,y],[x+w,y+h]])
            elif kind in {'circle','ellipse'}:
                center = np.array([float(node.get('cx','0')),float(node.get('cy','0'))])
                radius = np.array([float(node.get('r',node.get('rx','0'))),
                                   float(node.get('r',node.get('ry','0')))])
                bounds = np.array([center-radius,center+radius])
            else:
                paths = path_points(node)
                if len(paths)!=1 or not paths[0][1]:
                    continue
                points = paths[0][0]
                bounds = np.array([points.min(axis=0),points.max(axis=0)])
            area = float(np.prod(bounds[1]-bounds[0]))
            enclosures.append((area,location,bounds.mean(axis=0)))
        if enclosures:
            _,location,(cx,cy) = max(enclosures,key=lambda item:item[0])
            parent = root
            for index in location[:-1]:
                parent = parent[index]
            if parent.get('data-native-refinement')=='1':
                group = parent
            else:
                group = ET.Element('{http://www.w3.org/2000/svg}g',{'data-native-refinement':'1'})
                children = list(parent)[location[-1]:]
                for node in children:
                    parent.remove(node); group.append(node)
                parent.append(group)
            sign = -1 if turn%2==0 else 1
            action = (turn//8)%6
            scale = (.005,.0025,.001,.0005)[(turn//40)%4]*sign
            if broad:
                # A broad assembly move preserves its topology. Independent
                # coordinate edits can otherwise make every free proposal of
                # a connected inventory fail before its first rendering.
                width = float(root.get('width',64)); height = float(root.get('height',64))
                dx,dy = rng.normal(0,.06,2)*[width,height]
                factor = float(rng.uniform(.8,1.2))
                delta = f'translate({dx} {dy}) translate({cx} {cy}) scale({factor}) translate({-cx} {-cy})'
            elif action<2:
                delta = f'translate({sign*.5 if action==0 else 0} {sign*.5 if action==1 else 0})'
            elif action==5:
                delta = f'rotate({sign*.5} {cx} {cy})'
            else:
                sx = 1+scale if action in (2,3) else 1
                sy = 1+scale if action in (2,4) else 1
                delta = f'translate({cx} {cy}) scale({sx} {sy}) translate({-cx} {-cy})'
            matrix = _compose(_transform(group.get('transform','')),_transform(delta))
            group.set('transform','matrix('+' '.join(f'{v:.12g}' for v in matrix)+')')
            return ET.tostring(root,encoding='unicode')
    fields = parameters(root)
    groups = []
    colors = {}
    for node, attr, kind, index in fields:
        if kind == 'color' and grayscale:
            if index == 0:
                colors.setdefault(node.get(attr), []).append((node,attr,'gray',0))
        else:
            groups.append([(node,attr,kind,index)])
    groups.extend(colors.values())
    if not groups:
        return None
    if broad:
        selected = rng.choice(len(groups),size=min(len(groups),max(1,len(groups)//5)),replace=False)
    else:
        # Group transforms consume two turns in each block of eight; scalar
        # visits still advance consecutively rather than skipping every fourth
        # parameter on SVGs whose field count is a multiple of four.
        field_turn = turn-2*(turn//8+1) if turn%8>=2 else turn
        selected = [(field_turn//2) % len(groups)]
    for i in selected:
        group = groups[i]
        cycle = turn//(2*len(groups))
        for node,attr,kind,index in group:
            paint = kind in {'gray','color'}
            step = ((2.,1.,.5,.25) if paint else (.5,.25,.125,.0625))[min(cycle,3)]
            if rng is not None:
                step *= float(rng.uniform(.8,1.))
            delta = step*(-1 if turn%2 == 0 else 1)
            if broad:
                delta = float(rng.normal(0,20 if paint else 5))
            value = node.get(attr)
            if kind == 'gray':
                rgb = [int(value[j:j+2],16) for j in (1,3,5)]
                node.set(attr,'#'+''.join(f'{int(np.clip(round(c+delta),0,255)):02x}' for c in rgb))
            else:
                node.set(attr,adjusted(value,kind,index,delta,attr))
    return ET.tostring(root,encoding='unicode')


def search(image, description, *, deadline, seed, consider, progress, initial_svg=None, initial_svgs=(),
           historical_observations=()):
    """Alternate independent exploration and refinement of one shared best."""
    h,w = image.shape[:2]
    rng = np.random.default_rng(seed)
    from src.imageConverterSample import render_svg
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import (
        vector_candidate_quality,vector_quality_score,vector_quality_improves,tracked_renderer,pixel_quality,candidate_identity,raster_identity)
    from src.iCCModules.imageCompositeConverterSearchPortfolio import current_search
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions
    from src.iCCModules.imageCompositeConverterCanvas import contain_svg
    session = current_search()
    assertions = description_assertions(description)
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import validate_search_inventory
    def permitted_start(svg):
        try:
            validate_proposal_geometry(svg,assertions,compiled_only=True)
            return True
        except (ValueError,SyntaxError,TypeError):
            return False
    # Foreign historical parts must neither be rendered nor establish a
    # topology floor that makes all correctly declared constructions fail.
    initial_svg=initial_svg if initial_svg and permitted_start(initial_svg) else None
    initial_svgs=[svg for svg in initial_svgs if permitted_start(svg)]
    executable = shutil.which('rsvg-convert')
    if not executable and Path('C:/msys64/ucrt64/bin/rsvg-convert.exe').is_file():
        executable = 'C:/msys64/ucrt64/bin/rsvg-convert.exe'

    @tracked_renderer
    def independent(svg,width,height):
        try:
            # Keep the independent librsvg check, but reuse its loaded library
            # instead of starting a new process for every improved candidate.
            from src.iCCModules.imageCompositeConverterSystemFonts import render_system_fonts
            pixels = render_system_fonts(svg, width, height)
            if pixels is not None:
                return pixels
            result = subprocess.run([executable,'--format','png','--background-color','white',
                '--width',str(width),'--height',str(height),'-'],input=svg.encode(),
                capture_output=True,check=True,timeout=max(.01,min(2.,deadline-time.time())))
            return cv2.imdecode(np.frombuffer(result.stdout,dtype='uint8'),cv2.IMREAD_COLOR)
        except (OSError,subprocess.SubprocessError):
            return None

    background = np.median(np.concatenate((image[0],image[-1],image[:,0],image[:,-1])),axis=0)[::-1]
    grayscale = bool(np.percentile(np.ptp(image.astype(float),axis=2),99)<10)
    seen = set(); geometries = set(); rasters = set(); rendered_rasters = set(); trace = hashlib.sha256()
    improvement_history = []
    evaluations = improvements = 0
    from src.imageConverterTemplateTopology import TemplateTopology
    topology = TemplateTopology(initial_svg,w,h) if initial_svg else None
    from src.iCCModules.imageCompositeConverterLineEvidence import UnresolvedTemplateLines, line_evidence
    unresolved_lines = UnresolvedTemplateLines(image,initial_svg) if initial_svg else None
    template_svg = template_quality = template_independent = None
    template_rank = template_checked_rank = None
    template_raster = best_raster = None
    template_local_turn = template_local_proposals = template_free_proposals = 0
    best_rank = best_svg = free_best = best_model = None
    best_selection_quality = None
    optimization_model = None
    optimization_loss = float('inf')
    optimization_improvements = 0
    model_histories = {}
    native_history = SearchHistory()
    native_svgs = []
    historical_count = 0
    duplicate_history_observations = 0
    historical_seen = set()
    imported_native_models = 0
    incumbent_refinements = 0
    duplicate_candidates = duplicate_rasters = 0
    rejected_geometry = 0
    from collections import Counter
    rejection_reasons = Counter()
    proposed_parameters, rendered_parameters = ParameterVisits(),ParameterVisits()
    broad_parameters = BroadParameters(rng)
    from src.iCCModules.imageCompositeConverterSceneProgram import scene_program, sample_parameters
    start_program = declared_program(description)

    def record_history(svg, model, loss):
        nonlocal imported_native_models
        native_history.add([len(native_svgs)], loss)
        native_svgs.append(svg)
        if model is None and start_program:
            imported = sample_parameters(start_program,svg,w,h)
            if imported is not None:
                model = (restored_typography(start_program,svg),imported.reshape(-1,STRIDE))
                imported_native_models += 1
        if model is not None:
            program, values = model
            key = json.dumps(program, sort_keys=True)
            if key not in model_histories:
                model_histories[key] = (program, SearchHistory())
            model_histories[key][1].add(values, loss)
    # A fixed source weight makes the optimization objective continuous across
    # Canny/foreground thresholds. Its frontier may cross selection valleys;
    # publication still uses the complete, unchanged acceptance ranking.
    border = np.median(np.concatenate((image[0],image[-1],image[:,0],image[:,-1])),axis=0)
    optimization_weights = 1+5*np.max(abs(image.astype(float)-border),axis=2)/255.
    operators = dict(initial=0,coordinate=0,restart=0,font=0,font_refinement=0,text_match=0,text_probe=0,random_layout=0,incumbent_object_transfers=0,
                     anchored_resize=0,anchored_resize_improvements=0,coordinate_pair=0,learned_direction=0,
                     residual_resize=0,residual_resize_improvements=0,
                     native_resize=0,native_resize_improvements=0)
    resize_actions={}
    native_resize_actions={}
    strategies = {name:dict(proposals=0,evaluations=0,improvements=0) for name in ('free','local')}
    transitions = []
    element_evaluations = {}
    last_notice = time.time()

    def measure(svg, strategy, changed=None, *, existing=False, model=None, allow_unrepaired=False):
        nonlocal template_svg, template_quality, template_independent
        nonlocal template_rank,template_checked_rank
        nonlocal template_raster,best_raster
        nonlocal evaluations,improvements,best_rank,best_svg,best_model,last_notice,best_selection_quality
        nonlocal optimization_model,optimization_loss,optimization_improvements
        nonlocal duplicate_candidates,duplicate_rasters
        try:
            svg, repaired_model = constrain_search_proposal(svg,start_program,assertions,w,h,background)
        except ValueError as exc:
            rejection_reasons['geometry_contract:'+str(exc).split(':')[0]] += 1
            return None
        if repaired_model is not None:
            model = repaired_model
        elif model is not None:
            # Histories describe the exact contained SVG, including fitted
            # stroke widths and projected paint, rather than its raw mutation.
            measured_values = sample_parameters(model[0],svg,w,h,project=True)
            model = ((model[0],measured_values.reshape(-1,STRIDE))
                     if measured_values is not None else None)
        if topology is not None and topology.error(svg):
            rejection_reasons['template_topology'] += 1
            return None
        if unresolved_lines is not None and unresolved_lines.error(svg):
            rejection_reasons['unresolved_template_line'] += 1
            return None
        identity = bytes.fromhex(candidate_identity(svg))
        if identity in seen and not existing:
            duplicate_candidates += 1
            rejection_reasons['duplicate_svg'] += 1
            return None
        seen.add(identity)
        if assertions.get('objects'):
            from src.iCCModules.imageCompositeConverterRepresentation import object_limit_excess
            if object_limit_excess(svg,assertions['objects'],
                    complete=assertions.get('objects_complete',False),
                    symbol_strokes=assertions.get('symbol_strokes',0)):
                # Bad topology is not a rendered search strategy. Incomplete
                # drafts remain possible, but foreign forms never enter the
                # attempt stream or displace the declared inventory.
                rejection_reasons['inventory'] += 1
                return None
        # Starts, native edits and repaired models share the same pre-render gate.
        if assertions:
            try:
                validate_proposal_geometry(svg,assertions,compiled_only=True)
            except ValueError as exc:
                rejection_reasons['geometry_contract:'+str(exc).split(':')[0]] += 1
                return None
        rendered = render_svg(svg,w,h)
        if rendered is None:
            rejection_reasons['render_failure'] += 1
            return None
        if model is not None:
            rendered_parameters.add(model[0],model[1],grayscale)
        raster = rendered[:,:,::-1].copy()
        raster_id = raster_identity(rendered)
        if raster_id in rasters and not existing:
            duplicate_rasters += 1
            # A different parameter vector can land on the same pixel grid.
            # It is not a new image, but remains a measured observation and
            # an actual visit to the changed object in the complete history.
        rasters.add(raster_id)
        rendered_rasters.add(raster_id)
        quality = vector_candidate_quality(image,raster,svg)
        rank = candidate_rank(svg,quality,assertions)
        # This is a search parent, not publication of a replacement template.
        # A repaired semantic contract may need temporarily worse raster scores.
        # Keep the same description-first ordering as the global search.
        if initial_svg and (template_rank is None or rank < template_rank):
            checked = independent(svg,w,h) if executable else None
            checked_quality = vector_candidate_quality(image,checked,svg) if checked is not None else None
            checked_rank = candidate_rank(svg,dict(quality,**checked_quality),assertions) if checked_quality is not None else None
            independent_improves = (checked_rank is not None and
                                    (template_checked_rank is None or checked_rank < template_checked_rank))
            if template_rank is None or independent_improves or not executable:
                template_svg,template_quality,template_independent = svg,quality.copy(),checked_quality
                template_rank,template_checked_rank=rank,checked_rank
                template_raster=raster.copy()
        evaluations += 1; trace.update(identity)
        strategies[strategy]['evaluations'] += 1
        if changed:
            element_evaluations[changed] = element_evaluations.get(changed,0)+1
        elif model is not None:
            # Complete parameter proposals measure every declared object too;
            # they are not unvisited merely because no single object changed.
            for obj in model[0]['objects']:
                element_evaluations[obj['id']] = element_evaluations.get(obj['id'],0)+1
        from xml.etree import ElementTree as ET
        geometry_fields = {'x','y','cx','cy','r','rx','ry','x1','y1','x2','y2','width','height',
                           'points','d','transform','stroke-width','font-size'}
        geometry = [(node.tag,sorted((k,v) for k,v in node.attrib.items() if k in geometry_fields))
                    for node in ET.fromstring(svg).iter()]
        geometries.add(hashlib.sha256(repr(geometry).encode()).digest())
        # A missing detail may remain an honest draft. Extra objects cannot
        # outrank a construction that stays within the declared inventory.
        loss = float(np.mean(np.square(raster.astype(float)-image).mean(axis=2)*optimization_weights)/255**2)
        loss += .1*quality.get('regional_geometry',{}).get('loss',0.)
        lines = quality.get('line_structure',{})
        loss += .1*lines.get('violation',lines.get('loss',0.))
        # Pixel acceptance is a final gate, not a unit penalty on continuous
        # draft fitness: adding one to every unfinished draft erased almost
        # all selection pressure between good and poor historical layouts.
        history_loss = loss + sum(bool(value) for value in rank[:2])
        record_history(svg,model,history_loss)
        if model is not None and (existing or not rank[0]) and loss<optimization_loss:
            optimization_loss,optimization_model = loss,model
            optimization_improvements += 1
        if executable and (best_rank is None or rank < best_rank):
            reference = independent(svg,w,h)
            if reference is None:
                return rank
            checked = vector_candidate_quality(image,reference,svg)
            quality['independent_quality'] = checked
            quality['passed'] = bool(quality['passed'] and checked['passed'])
            quality['selection_score'] = max(rank[-1],vector_quality_score(checked))
            # The SVG and its description checks have not changed. Reuse
            # those predicates instead of parsing the same native scene again.
            rank = (*rank[:2], not quality['passed'], quality['selection_score'])
        if best_rank is None or rank < best_rank:
            from src.iCCModules.imageCompositeConverterAdaptiveSearch import _preserves_supported_lines
            if best_selection_quality and not _preserves_supported_lines(quality,best_selection_quality):
                rejection_reasons['supported_line_regression'] += 1
                return rank
            if len(improvement_history)<256:
                improvement_history.append(dict(evaluation=evaluations,strategy=strategy,
                    previous_rank=best_rank,rank=rank,candidate=identity.hex(),
                    quality=quality.copy()))
            best_rank,best_svg = rank,svg
            best_raster=raster.copy()
            best_model = model
            best_selection_quality = quality.copy()
            improvements += 1
            strategies[strategy]['improvements'] += 1
            consider(svg,quality)
        now = time.time()
        if now-last_notice >= 2:
            last_notice = now
            progress(snapshot('searching'))
        return rank

    cycle = SearchCycle(rng=rng)
    started = time.monotonic()
    def snapshot(reason):
        return dict(template_local_proposals=template_local_proposals, template_free_proposals=template_free_proposals,
                    line_detection=dict(detected_segments=len(line_evidence(image).lines),
                        unresolved_template_lines=unresolved_lines.unresolved if unresolved_lines else []),
                    template_free_probability=.2 if initial_svg else None,
                    template_parent_rank=template_rank,
                    description_scene=assertions.get('description_scene'),
                    stop_reason=reason,evaluations=evaluations,distinct_geometries=len(geometries),
                    distinct_rasters=len(rendered_rasters),improvement_history=improvement_history,
                    historical_raster_identities=len(rasters-rendered_rasters),
                    optimization_loss=optimization_loss if optimization_model is not None else None,
                    optimization_improvements=optimization_improvements,
                    improvements=improvements,trace_sha256=trace.hexdigest(),
                    history_observations=len(native_history),
                    historical_observations=historical_count,
                    duplicate_history_observations=duplicate_history_observations,
                    imported_native_models=imported_native_models,
                    incumbent_refinements=incumbent_refinements,
                    starting_models=len(start_models),
                    duplicate_candidates=duplicate_candidates,duplicate_rasters=duplicate_rasters,
                    rejected_geometry=rejected_geometry,
                    rejection_reasons=dict(rejection_reasons),
                    proposed_parameter_ranges=proposed_parameters.report(),
                    rendered_parameter_ranges=rendered_parameters.report(),
                    parameter_coverage='marginal samples only; no joint space coverage proof',
                    parameter_space_version=6,
                    exploration_probability=.2,
                    refinement_policy='best_incumbent_bounded_neighborhood',
                    coupled_search='signed_pairs_and_local_ridge_directions',
                    typography_variants_per_label=len(FONTS)*2,
                    local_coordinate_units='source_pixels_and_paint_channels',
                    anchored_resize_actions=copy.deepcopy(resize_actions),
                    native_resize_actions=copy.deepcopy(native_resize_actions),
                    parameter_history_observations=sum(len(entry[1]) for entry in model_histories.values()),
                    element_evaluations=element_evaluations,operators=operators,
                    strategy=cycle.phase,strategy_switches=cycle.switches,
                    strategies=strategies,strategy_transitions=transitions)

    # Recheck the previous phase before generating any new start. Its rank and
    # SVG survive the entire run; rejected free branches never reset this state.
    starts = list(dict.fromkeys(([initial_svg] if initial_svg else []) + list(initial_svgs)))
    # Import history incrementally between proposals. An ever-growing journal
    # must not consume the entire image deadline before the first new render.
    # Keep the iterator intact: later unique records remain available, without
    # a cap. Duplicate records must not add selection weight. Imported scores
    # never certify delivery.
    historical = iter(historical_observations)
    history_pending = True
    def import_observation(row):
        nonlocal historical_count,duplicate_history_observations
        try:
            from src.imageConverterSample import prepare_sample
            svg, loss = row['svg'], float(row['mse'])
            if not math.isfinite(loss) or loss < 0:
                return
            svg = prepare_sample(svg.encode('utf-8'),w,h)
            identity = bytes.fromhex(candidate_identity(contain_svg(svg,w,h)))
            if identity in historical_seen or identity in seen:
                duplicate_history_observations += 1
                return
            historical_seen.add(identity)
            from src.iCCModules.imageCompositeConverterDescriptionLanguage import validate_search_inventory, validate_svg_assertions
            validate_search_inventory(svg,assertions)
            validate_proposal_geometry(svg,assertions,compiled_only=True)
            record_history(svg,None,loss)
            seen.add(identity)
            if row.get('raster_sha256'):
                rasters.add(row['raster_sha256'])
            historical_count += 1
        except (ValueError, KeyError, TypeError, SyntaxError):
            return
    start_models = []
    # Only the incumbent is checked up front. Alternative saved starts are
    # interleaved with fresh layouts, instead of consuming the whole deadline.
    deferred_starts = starts[1:]
    rng.shuffle(deferred_starts)
    deferred_starts = iter(deferred_starts)
    for svg in starts[:1]:
        if time.time() >= deadline:
            break
        parameters = sample_parameters(start_program,svg,w,h,project=True) if start_program else None
        imported_native_models += int(parameters is not None)
        model = (restored_typography(start_program,svg),parameters.reshape(-1,STRIDE)) if parameters is not None else None
        measure(svg,'local',existing=True,model=model)
        if model is not None:
            start_models.append(model)
    pool = hypotheses(image,description,rng) if time.time() < deadline else []
    pool = start_models + pool
    if not pool and best_svg is None and len(starts) < 2:
        return snapshot('unsupported_inventory' if assertions.get('objects') else 'blank_source')
    if pool:
        element_evaluations.update({obj['id']:0 for obj in pool[0][0]['objects']})
    @tracked_renderer
    def glyph_render(svg,width,height):
        # Font subproblems are measured work, not complete-scene attempts for
        # the GUI journal. Only full inventories enter that attempt stream.
        import fitz
        from src.iCCModules.imageCompositeConverterRendering import render_svg_to_numpy_inprocess
        pixels = render_svg_to_numpy_inprocess(svg,width,height,
            fitz_module=fitz,np_module=np,cv2_module=cv2,constrain_canvas=True,prefer_standards=True)
        return None if pixels is None else pixels[:,:,::-1].copy()

    def free_candidates():
        def random_layout(program,base):
            values = broad_parameters.proposal(program,base,grayscale)
            # Independent placement, rotation and layer order retain the
            # prescribed shape identities and their associated paint/labels.
            permutation = rng.permutation(len(values))
            variant = dict(program,objects=[program['objects'][i] for i in permutation])
            return variant,values[permutation]
        # A new seed must affect the first free proposal, even when hundreds
        # of deterministic raster hypotheses or archived starts are present.
        for ordinal,index in enumerate(rng.permutation(len(pool))):
            program,values = pool[index]
            variant,placed = random_layout(program,values)
            yield variant,placed,None,'random_layout'
            yield program,values,None,'initial'
            if ordinal==0:
                # Do not exhaust every layout/font start before fitting the
                # first label. Short image budgets otherwise never reach it.
                text_deadline = min(deadline,time.time()+max(.1,(deadline-time.time())*.35))
                for matched,candidate,obj in observed_text_starts(pool,w,h,text_deadline):
                    yield matched,candidate,obj,'text_match'
                for matched,candidate,obj in text_matches(image,pool,glyph_render,text_deadline,yield_probes=True):
                    yield matched,candidate,obj,'text_probe' if matched is None else 'text_match'
        while pool:
            if free_best is not None and rng.random() < .5:
                program,base = free_best[1:]
            else:
                program,base = pool[int(rng.integers(len(pool)))]
            if rng.random() < .35:
                program,values = random_layout(program,base)
                yield program,values,None,'random_layout'
                continue
            values = base.copy()
            index = int(rng.integers(len(values)))
            # Free blocks retain their own promising branches as well as fresh
            # starts; local blocks independently refine the global incumbent.
            for field in active_fields(program,grayscale)[index]:
                values[index,field] += rng.normal(0,.12 if field<6 else .08)
            if program['objects'][index]['kind']=='text' and rng.random()<.2:
                program = copy.deepcopy(program)
                family,weight = FONTS[int(rng.integers(len(FONTS)))]
                program['objects'][index].update(font_family=family,font_weight=weight)
                operator = 'font'
            else:
                operator = 'restart'
            yield program,values,index,operator

    free = free_candidates()
    local_turn = broad_turn = 0
    parameter_turns = {}
    combined_turns = {}
    native_combined_turn = native_font_turn = 0
    font_turns = {}
    resize_turns = {}
    from src.iCCModules.imageCompositeConverterSceneConstraints import InfeasibleSceneProposal
    def measure_program(program,values,strategy,index):
        nonlocal rejected_geometry,last_notice
        p = repair_parameters(program,values,w,h,grayscale)
        proposed_parameters.add(program,p,grayscale)
        try:
            svg = program_svg(program,p,w,h,background)
        except InfeasibleSceneProposal as exc:
            # An inconsistent geometric proposal is rejected, not a reason to
            # end the whole user's remaining search interval.
            rejected_geometry += 1
            rejection_reasons['construction:'+str(exc)] += 1
            if time.time()-last_notice>=2:
                last_notice = time.time()
                progress(snapshot('searching'))
            return None,p
        svg = contain_svg(svg,w,h)
        measured_values = sample_parameters(program,svg,w,h,project=True)
        if measured_values is not None:
            p = measured_values.reshape(-1,STRIDE)
        changed = program['objects'][index]['id'] if index is not None else None
        return measure(svg,strategy,changed,model=(program,p.copy())),p

    previous_strategy = None
    def record_strategy(strategy):
        nonlocal previous_strategy
        if strategy != previous_strategy:
            # Bounded telemetry records the actual interleaving, including the
            # evaluation count at each handoff, rather than just configured intent.
            if len(transitions) < 256:
                transitions.append(dict(strategy=strategy,evaluations=evaluations,
                                        elapsed_seconds=round(time.monotonic()-started,4)))
            previous_strategy = strategy
    def residual_proposal(parent,raster,turn):
        if parent is None or raster is None:
            return False
        from src.imageConverterResidualResize import residual_resize
        try:
            proposal=residual_resize(parent,image,raster,turn)
        except (ValueError,KeyError,TypeError,np.linalg.LinAlgError):
            return False
        if proposal is None:
            return False
        candidate,_=proposal
        operators['residual_resize']+=1
        before=improvements
        measure(candidate,'local',allow_unrepaired=True)
        operators['residual_resize_improvements']+=int(improvements>before)
        return True
    saved_start_turn = 0
    while time.time() < deadline and not (session and session.reason()):
        # Every iteration still proposes new work, even with millions of old
        # records. Check the deadline before requesting another streamed row.
        for _ in range(8):
            if not history_pending or time.time() >= deadline or (session and session.reason()):
                break
            try:
                row = next(historical)
            except StopIteration:
                history_pending = False
                break
            import_observation(row)
        if time.time() >= deadline or (session and session.reason()):
            break
        # Saved alternatives also need measured attempts while a template is
        # active. Neither its local branch nor its restart branch may starve
        # this queue. Interleave one start with three ordinary search turns.
        saved_start_turn += 1
        if saved_start_turn % 4 == 0:
            svg = next(deferred_starts, None)
            if svg is not None:
                parameters = sample_parameters(start_program,svg,w,h,project=True) if start_program else None
                imported_native_models += int(parameters is not None)
                model = (restored_typography(start_program,svg),parameters.reshape(-1,STRIDE)) if parameters is not None else None
                measure(svg,'free',existing=True,model=model)
                operators['initial'] += 1
                if model is not None:
                    pool.append(model)
                continue
        if initial_svg and template_svg is not None:
            strategy = cycle.next(has_incumbent=True,template=True)
            record_strategy(strategy)
            if strategy == 'local':
                template_local_proposals += 1
                if template_local_turn%8==0:
                    candidate = native_typography(template_svg,native_font_turn)
                    if candidate is not None:
                        native_font_turn += 1
                        template_local_turn += 1
                        operators['font_refinement'] += 1
                        operators['font'] += 1
                        strategies['local']['proposals'] += 1
                        measure(candidate,'local',allow_unrepaired=True)
                        continue
                if template_local_turn%4==1:
                    proposal = native_combined(template_svg,native_svgs,native_history.losses,
                                               native_combined_turn,grayscale=grayscale)
                    native_combined_turn += 1
                    if proposal is not None:
                        candidate,operator = proposal
                        template_local_turn += 1
                        operators[operator] += 1
                        strategies['local']['proposals'] += 1
                        measure(candidate,'local',allow_unrepaired=True)
                        continue
                if template_local_turn%8 in (2,6):
                    from src.imageConverterResidualResize import native_resize
                    proposal=native_resize(template_svg,w,h,(template_local_turn//8)*2+int(template_local_turn%8==6),conservative=True)
                    if proposal is not None:
                        candidate,_=proposal
                        action=native_resize_actions.setdefault(str(proposal[1]['part']),dict(proposals=0,improvements=0,min_scale=1.,max_scale=1.))
                        action['proposals']+=1
                        action['min_scale']=min(action['min_scale'],proposal[1]['scale'])
                        action['max_scale']=max(action['max_scale'],proposal[1]['scale'])
                        template_local_turn+=1
                        operators['native_resize']+=1
                        strategies['local']['proposals']+=1
                        before=improvements
                        measure(candidate,'local',allow_unrepaired=True)
                        operators['native_resize_improvements']+=int(improvements>before)
                        action['improvements']+=int(improvements>before)
                        continue
                if template_local_turn%8==4 and residual_proposal(template_svg,template_raster,template_local_turn//8):
                    template_local_turn+=1
                    strategies['local']['proposals']+=1
                    continue
                candidate = native_neighbor(template_svg,template_local_turn,grayscale=grayscale,rng=rng)
                # Repair exact declared relations at the measured template pose,
                # rather than waiting for a random restart to rediscover it.
                if (start_program is not None and (start_program.get('relations') or start_program.get('symmetry_axes'))
                        and template_local_turn%8==3):
                    imported = sample_parameters(start_program,template_svg,w,h,project=True)
                    if imported is not None:
                        try:
                            candidate = program_svg(start_program,imported.reshape(-1,STRIDE),w,h,background)
                        except InfeasibleSceneProposal:
                            pass
                template_local_turn += 1
                strategies['local']['proposals'] += 1
                incumbent_refinements += 1
                if candidate is not None:
                    measure(candidate,'local',allow_unrepaired=True)
                continue
            template_free_proposals += 1
            strategy = 'free'
        else:
            strategy = cycle.next(has_incumbent=best_svg is not None)
        record_strategy(strategy)
        strategies[strategy]['proposals'] += 1
        if strategy == 'local':
            if local_turn%8==4 and residual_proposal(best_svg,best_raster,local_turn//8):
                local_turn+=1
                continue
            if model_histories and best_model is not None:
                frontier = 'selection'
                incumbent = best_model
                if incumbent is not None and local_turn%8==0:
                    key = (tuple(obj['id'] for obj in incumbent[0]['objects'] if obj['kind']=='text'),frontier)
                    turn = font_turns.get(key,0)
                    neighbor = typography_neighbor(*incumbent,turn)
                    if neighbor is not None:
                        font_turns[key] = turn+1
                        program,values,obj = neighbor
                        operators['font_refinement'] += 1
                        operators['font'] += 1
                        incumbent_refinements += 1
                        measure_program(program,values,strategy,obj)
                        local_turn += 1
                        continue
                if incumbent is not None and local_turn%4==2:
                    key=(local_schedule_key(incumbent[0]),frontier)
                    turn,repeats=resize_turns.get(key,(0,0))
                    resized=anchored_resize(*incumbent,turn,grayscale,viewport=(w,h),conservative=True)
                    if resized is not None:
                        values,obj,action=resized
                        before=optimization_improvements if frontier=='pixels' else improvements
                        operators['anchored_resize']+=1
                        action_key=f'{incumbent[0]["objects"][obj]["id"]}:{action["axis"]}:{action["fixed_side"]}'
                        action_report=resize_actions.setdefault(action_key,dict(mode=action['mode'],proposals=0,improvements=0))
                        action_report['proposals']+=1
                        incumbent_refinements+=1
                        measure_program(incumbent[0],values,strategy,obj)
                        changed=(optimization_improvements if frontier=='pixels' else improvements)>before
                        operators['anchored_resize_improvements']+=int(changed)
                        action_report['improvements']+=int(changed)
                        # Follow measured progress at the same edge/scale,
                        # bounded so every other edge keeps getting proposals.
                        resize_turns[key]=(turn,repeats+1) if changed and repeats<1 else (turn+1,0)
                        local_turn+=1
                        continue
                    resize_turns[key]=(turn+1,0)
                operators['coordinate'] += 1
                program,history,focused = local_history(model_histories,incumbent,local_turn,rng)
                incumbent_refinements += int(focused)
                base = history.best
                if incumbent is not None and json.dumps(incumbent[0],sort_keys=True)==json.dumps(program,sort_keys=True):
                    base = incumbent[1]
                cursor = (local_schedule_key(program),frontier)
                if local_turn%4==1:
                    combined_turn = combined_turns.get(cursor,0)
                    combined_turns[cursor] = combined_turn+1
                    proposal = combined_parameter(program,base,combined_turn,grayscale,history,viewport=(w,h))
                    if proposal is not None:
                        values,operator = proposal
                        operators[operator] += 1
                        measure_program(program,values,strategy,None)
                        local_turn += 1
                        continue
                parameter_turn = parameter_turns.get(cursor,0)
                # Separate cursors preserve complete signed sweeps while the
                # cycle gives both frontiers bounded, interleaved local work.
                parameter_turns[cursor] = parameter_turn+1
                values,obj,field = local_parameter(program,base,parameter_turn,grayscale,history,rng,viewport=(w,h),conservative=True)
                measure_program(program,values,strategy,obj)
                local_turn += 1
                continue
            operators['coordinate'] += 1
            parent = best_svg
            if local_turn%8==0:
                candidate = native_typography(parent,native_font_turn)
                if candidate is not None:
                    native_font_turn += 1
                    local_turn += 1
                    operators['font'] += 1
                    operators['font_refinement'] += 1
                    measure(candidate,strategy)
                    continue
            if local_turn%4==1:
                proposal = native_combined(parent,native_svgs,native_history.losses,
                                           native_combined_turn,grayscale=grayscale)
                native_combined_turn += 1
                if proposal is not None:
                    candidate,operator = proposal
                    local_turn += 1
                    operators[operator] += 1
                    measure(candidate,strategy)
                    continue
            candidate = native_neighbor(parent,local_turn,grayscale=grayscale,rng=rng)
            local_turn += 1
            if candidate:
                measure(candidate,strategy)
            continue
        # Alternate native broad moves with independent raster hypotheses.
        # This also explores composites the primitive compiler cannot encode.
        if initial_svg and template_svg is not None and broad_turn%2==0:
            candidate=native_neighbor(template_svg,broad_turn,grayscale=grayscale,rng=rng,broad=True)
            broad_turn+=1;operators['restart']+=1
            if candidate:
                measure(candidate,strategy)
            continue
        if not initial_svg and best_svg is not None and (not pool or (best_model is None and broad_turn % 4 == 3)):
            parent = native_svgs[int(native_history.draw(rng)[0])]
            candidate = native_neighbor(parent,broad_turn,grayscale=grayscale,rng=rng,broad=True)
            broad_turn += 1; operators['restart'] += 1
            if candidate:
                measure(candidate,strategy)
            continue
        broad_turn += 1
        try:
            program,values,index,operator = next(free)
        except StopIteration:
            continue
        if time.time() >= deadline or (session and session.reason()):
            break
        operators[operator] += 1
        if operator == 'random_layout':
            operators['restart'] += 1  # A full independent layout restarts the search too.
        if program is None:
            continue
        if operator=='text_match':
            transferred=transfer_object_proposal(best_model if best_model is not None else optimization_model,
                                                  program,values,index)
            if transferred is not None:
                program,values,index=transferred
                operators['incumbent_object_transfers']+=1
        rank,p = measure_program(program,values,strategy,index)
        if rank is not None and (free_best is None or rank < free_best[0]):
            free_best = rank,program,p.copy()
    return snapshot((session.reason() if session else None) or 'time_limit')
