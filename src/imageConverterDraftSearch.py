"""Image-grounded analytic starts and continuing native primitive variations.

Contours only estimate circles, ellipses, rectangles and triangles. They are
never exported as paths. These hypotheses are drafts, not semantic acceptance.
"""
from __future__ import annotations

import hashlib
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

KINDS = ('circle', 'ellipse', 'rect', 'square', 'triangle', 'line')
FONTS = tuple((family, weight) for family in ('Arial', 'Times New Roman', 'Courier New')
              for weight in (400, 700))


def declared_program(description):
    """Compile a complete inventory, without selecting a symbol family."""
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions
    assertions = description_assertions(description)
    counts = assertions.get('objects', {})
    labels = assertions.get('labels', [])
    if (not counts or assertions.get('inventory_error') or set(counts)-set((*KINDS, 'text'))
            or counts.get('text', 0) != len(labels) or sum(counts.values()) > 20):
        return None
    objects = [dict(id=f'{kind}_{i}', kind=kind) for kind in KINDS
               for i in range(counts.get(kind, 0))]
    objects.extend(dict(id=f'text_{i}', kind='text', label=label) for i, label in enumerate(labels))
    return dict(schema=VERSION, objects=objects, relations=[], paint_claims=[],
                outline=False, no_gradient=False)


def hypotheses(image, description, rng):
    """Propose small native inventories from separated raster regions and hints."""
    h, w = image.shape[:2]
    background = np.median(np.concatenate((image[0], image[-1], image[:, 0], image[:, -1])), axis=0)
    mask = (np.max(abs(image.astype(float)-background), axis=2) > 25).astype('uint8')
    proposals = {kind: [] for kind in (*KINDS, 'text')}
    foreground = np.argwhere(mask)
    if not len(foreground):
        return []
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

    # Erosion splits thin connections without ever emitting their outlines.
    for threshold in (mask, cv2.erode(mask, np.ones((3,3), 'uint8'))):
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
                proposals['rect'].append(row(x+bw/2,y+bh/2,bw,bh))
            if len(contour) >= 5:
                (cx,cy),(sx,sy),angle = cv2.fitEllipse(contour)
                if min(sx,sy) >= 3 and max(sx,sy) < max(w,h)*1.5:
                    kind = 'circle' if abs(sx-sy) < max(2., .15*max(sx,sy)) else 'ellipse'
                    proposals[kind].append(row(cx,cy,sx,sy,math.radians(angle)))
    edges = cv2.Canny(image,40,120)
    lines = cv2.HoughLinesP(edges,1,np.pi/180,threshold=max(3,min(w,h)//5),
                            minLineLength=max(3,min(w,h)//6),maxLineGap=2)
    if lines is not None:
        for x1,y1,x2,y2 in lines[:,0][:24]:
            proposals['line'].append(row((x1+x2)/2,(y1+y2)/2,math.hypot(x2-x1,y2-y1),1,
                                         math.atan2(y2-y1,x2-x1)))
    # Independent contrast components propose text boxes anywhere on the
    # canvas. No enclosing circle, catalog ID or particular letter is assumed.
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    for level in (80, 120, 160, 200):
        count, regions, stats, centers = cv2.connectedComponentsWithStats((gray < level).astype('uint8'))
        for index in range(1, count):
            x,y,bw,bh,area = stats[index]
            if area < 3 or min(bw,bh) < 2 or bw > w*.85 or bh > h*.85:
                continue
            color = np.median(image[regions == index],axis=0)[::-1]/255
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
    # A composite inventory is still an inventory. Unsupported owned parts
    # (diagonals, subdivisions, symbols) cannot authorize unrelated primitives.
    # Its native model remains responsible for proposing the construction.
    if counts and declared is None:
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
        program = dict(schema=VERSION,objects=objects,relations=[],paint_claims=[],
                       outline=False,no_gradient=False)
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
    return result


def text_matches(image, pool, render, deadline):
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
        for family, weight in FONTS:
            for size in sizes[:4]:
                for scale in (.8,1.,1.25):
                    if time.time() >= deadline:
                        return
                    glyph = dict(obj, font_family=family, font_weight=weight)
                    program = dict(base, objects=[glyph])
                    p = values[index].copy()
                    p[:2] = .5; p[2:4] = np.minimum(size*scale,.7); p[6:9] = 0
                    template = render(program_svg(program,[p],w,h),w,h)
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


def search(image, description, *, deadline, seed, consider, progress):
    """Keep exploring genuinely different geometries until the shared deadline."""
    h,w=image.shape[:2]
    rng=np.random.default_rng(seed)
    pool=hypotheses(image,description,rng)
    if not pool:
        return dict(stop_reason='blank_source',evaluations=0,distinct_geometries=0)
    from src.imageConverterSample import render_svg
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import vector_candidate_quality,vector_quality_score
    from src.iCCModules.imageCompositeConverterSearchPortfolio import current_search
    session=current_search()
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
    assertions = description_assertions(description)
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import tracked_renderer, pixel_quality
    executable = shutil.which('rsvg-convert')
    if not executable and Path('C:/msys64/ucrt64/bin/rsvg-convert.exe').is_file():
        executable = 'C:/msys64/ucrt64/bin/rsvg-convert.exe'

    @tracked_renderer
    def independent(svg,width,height):
        try:
            result = subprocess.run([executable,'--format','png','--background-color','white',
                '--width',str(width),'--height',str(height),'-'],input=svg.encode(),
                capture_output=True,check=True,timeout=max(.01,min(2.,deadline-time.time())))
            return cv2.imdecode(np.frombuffer(result.stdout,dtype='uint8'),cv2.IMREAD_COLOR)
        except (OSError,subprocess.SubprocessError):
            return None
    background=np.median(np.concatenate((image[0],image[-1],image[:,0],image[:,-1])),axis=0)[::-1]
    grayscale=bool(np.percentile(np.ptp(image.astype(float),axis=2),99)<10)
    seen=set(); geometries=set(); evaluations=0; improvements=0
    best_rank=None; best=None; trace=hashlib.sha256()
    element_evaluations = {obj['id']: 0 for obj in pool[0][0]['objects']}
    operators = dict(initial=0, coordinate=0, restart=0, font=0, text_match=0)
    contrast = np.max(abs(image.astype(float)-background[::-1]),axis=2)/255

    def measure(program,values, changed_element=None):
        nonlocal evaluations,improvements,best_rank,best
        p=np.clip(values,0.,1.).copy()
        p[:,2:4]=np.clip(p[:,2:4],.025,.95)
        p[:,5]=np.clip(p[:,5],.01,.8)
        p[:,4]%=1
        if grayscale:
            for offset in (6,9,12):
                p[:,offset:offset+3]=p[:,offset:offset+3].mean(axis=1)[:,None]
        for obj,row in zip(program['objects'],p):
            if obj['kind'] in {'circle','square'}:
                diameter=min(row[2]*w,row[3]*h)
                row[2:4]=[diameter/w,diameter/h]
        from src.iCCModules.imageCompositeConverterCanvas import contain_svg
        svg=contain_svg(program_svg(program,p,w,h,background),w,h)
        identity=hashlib.sha256(svg.encode()).digest()
        if identity in seen:
            return None
        seen.add(identity)
        rendered=render_svg(svg,w,h)
        if rendered is None:
            return None
        raster=rendered[:,:,::-1].copy()
        if session and session.time_reason():
            return None
        quality=vector_candidate_quality(image,raster,svg)
        evaluations+=1; trace.update(identity)
        if changed_element is not None:
            key = program['objects'][changed_element]['id']
            element_evaluations[key] = element_evaluations.get(key,0)+1
        geometries.add(hashlib.sha256(np.round(p[:,:6],5).tobytes()).digest())
        try:
            validate_svg_assertions(svg, assertions)
            description_error = False
        except ValueError:
            description_error = True
        # Contrast weighting gives a small glyph a voice next to a large body.
        residual = np.mean((image.astype(float)-raster.astype(float))**2,axis=2)/255**2
        loss = float(np.mean(residual*(1+8*contrast)))
        rank=(description_error, not quality['passed'], vector_quality_score(quality)+loss)
        if executable and (best_rank is None or rank < best_rank):
            reference = independent(svg,w,h)
            if reference is None:
                return None
            checked = pixel_quality(image,reference)
            ref_residual = np.mean((image.astype(float)-reference.astype(float))**2,axis=2)/255**2
            ref_loss = float(np.mean(ref_residual*(1+8*contrast)))
            quality['independent_quality'] = checked
            quality['passed'] = bool(quality['passed'] and checked['passed'])
            rank = (description_error, not quality['passed'],
                    max(rank[2],vector_quality_score(checked)+ref_loss))
        if best_rank is None or rank<best_rank:
            best_rank=rank; best=(program,p.copy()); improvements+=1
            consider(svg,quality)
        now=time.time()
        if now-last_notice_state[0]>=2:
            last_notice_state[0]=now
            progress(dict(evaluations=evaluations,distinct_geometries=len(geometries),
                          improvements=improvements,trace_sha256=trace.hexdigest(),
                          element_evaluations=element_evaluations, operators=operators))
        return rank,p

    last_notice_state=[0.]
    for program,values in pool:
        if time.time()>=deadline:
            break
        measured=measure(program,values)
        operators['initial'] += 1
        if measured:
            values[:]=measured[1]
    text_deadline = min(deadline, time.time()+max(.1,(deadline-time.time())*.35))
    for program,values,index in text_matches(image,pool,render_svg,text_deadline):
        if time.time() >= deadline or (session and session.time_reason()):
            break
        operators['text_match'] += 1
        measure(program,values,changed_element=index)
    turn=0
    # Repeated coordinate passes visit every element and each relevant field,
    # while restarts and font changes compare different basins. The best whole
    # composition survives every rejected local proposal.
    fields = {'text': (0,1,2,3,6), 'line': (0,1,2,4,5,9),
              'circle': (0,1,2,5,6,9,12,15,16), 'square': (0,1,2,4,5,6,9,12,15,16)}
    object_fields = [fields.get(obj['kind'],(0,1,2,3,4,5,6,9,12,15,16))
                     for obj in pool[0][0]['objects']]
    if not grayscale:
        object_fields = [tuple(active)+tuple(channel for start in (6,9,12) if start in active
                                             for channel in (start+1,start+2))
                         for active in object_fields]
    schedule = [(i, active[field], step, sign) for step in (.04,.015,.006,.002)
                for field in range(max(map(len,object_fields)))
                for i,active in enumerate(object_fields) if field < len(active)
                for sign in (-1,1)]
    while time.time()<deadline and not (session and session.time_reason()):
        turn+=1
        if best is not None and turn%13:
            program,values=best[0],best[1].copy()
        else:
            program,base=pool[int(rng.integers(len(pool)))]; values=base.copy()
        if turn%13:
            obj,field,step,sign = schedule[(turn-1)%len(schedule)]
            if obj >= len(values):
                continue
            values[obj,field] += step*sign
            if field == 2 and program['objects'][obj]['kind'] in {'circle','square'}:
                values[obj,3] = values[obj,2]*w/h
            if field in (6,9,12) and grayscale:
                values[obj,field+1:field+3] = values[obj,field]
            operators['coordinate'] += 1
        else:
            obj=int(rng.integers(len(values)))
            values[obj,:6]+=rng.normal(0,.12,6)
            values[obj,6:]+=rng.normal(0,.08,STRIDE-6)
            operators['restart'] += 1
        measure(program,values,changed_element=obj)
        if turn%len(schedule) == 0 and best:
            for i,obj in enumerate(best[0]['objects']):
                if obj['kind'] != 'text':
                    continue
                for family, weight in FONTS:
                    if time.time() >= deadline or (session and session.time_reason()):
                        break
                    variant = copy.deepcopy(best[0])
                    variant['objects'][i].update(font_family=family,font_weight=weight)
                    operators['font'] += 1
                    measure(variant,best[1])
    return dict(stop_reason='time_limit',evaluations=evaluations,
                distinct_geometries=len(geometries),improvements=improvements,trace_sha256=trace.hexdigest(),
                element_evaluations=element_evaluations,operators=operators)
