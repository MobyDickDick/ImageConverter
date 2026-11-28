"""Image-grounded analytic starts and continuing native primitive variations.

Contours only estimate circles, ellipses, rectangles and triangles. They are
never exported as paths. These hypotheses are drafts, not semantic acceptance.
"""
from __future__ import annotations

import hashlib
import math
import re
import time

import cv2
import numpy as np

from src.iCCModules.imageCompositeConverterSceneProgram import STRIDE, VERSION, program_svg


def hypotheses(image, description, rng):
    """Propose small native inventories from separated raster regions and hints."""
    h, w = image.shape[:2]
    background = np.median(np.concatenate((image[0], image[-1], image[:, 0], image[:, -1])), axis=0)
    mask = (np.max(abs(image.astype(float)-background), axis=2) > 25).astype('uint8')
    proposals = {kind: [] for kind in ('circle', 'ellipse', 'rect', 'triangle', 'line')}
    foreground = np.argwhere(mask)
    if not len(foreground):
        return []
    y0, x0 = foreground.min(axis=0); y1, x1 = foreground.max(axis=0)+1
    ink = np.percentile(image[mask.astype(bool)], 20, axis=0)[::-1]/255

    def row(cx, cy, sx, sy, angle=0., fill=None):
        p = np.full(STRIDE, .5)
        p[:6] = [cx/w, cy/h, sx/w, sy/h, angle/(2*math.pi) % 1, 1/(min(w,h)*.1)]
        ix, iy = int(np.clip(cx, 0, w-1)), int(np.clip(cy, 0, h-1))
        p[6:9] = image[iy, ix, ::-1]/255 if fill is None else fill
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
    counts = description_object_limits(text)
    kinds = [kind for kind in ('circle','ellipse','rect','square','triangle','line')
             for _ in range(min(6,counts.get(kind,0)))]
    if re.search(r'\bkelle\b', text, re.I):
        if 'circle' not in kinds and 'square' not in kinds:
            kinds.append('circle')
        if 'line' not in kinds:
            kinds.append('line')
    inferred = [kind for kind in ('circle','triangle','rect','ellipse')
                for _ in proposals[kind][:3]]
    inventories = [kinds[:10]] if kinds else []
    if inferred:
        inventories.append(inferred[:8])
    # A broad analytic proposal still produces a real draft when language and
    # region classification are both inconclusive.
    inventories.extend([['ellipse'], ['rect']])
    result = []
    for inventory in inventories:
        if not inventory:
            continue
        objects = [dict(id=f'object_{i}',kind=kind) for i,kind in enumerate(inventory)]
        program = dict(schema=VERSION,objects=objects,relations=[],paint_claims=[],
                       outline=False,no_gradient=False)
        values=[]; used={}
        for kind in inventory:
            options=proposals.get(kind,[])
            index=used.get(kind,0); used[kind]=index+1
            if options:
                p=options[index%len(options)].copy()
            else:
                p=row((x0+x1)/2,(y0+y1)/2,max(3,x1-x0),max(3,y1-y0))
                if len(inventory)>1:
                    p[:2] += rng.uniform(-.2,.2,2)
                    p[2:4] *= .5
            values.append(p)
        result.append((program,np.array(values)))
    return result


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
    background=np.median(np.concatenate((image[0],image[-1],image[:,0],image[:,-1])),axis=0)[::-1]
    grayscale=bool(np.percentile(np.ptp(image.astype(float),axis=2),99)<10)
    seen=set(); geometries=set(); evaluations=0; improvements=0
    best_rank=None; best=None; trace=hashlib.sha256()

    def measure(program,values):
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
        geometries.add(hashlib.sha256(np.round(p[:,:6],5).tobytes()).digest())
        rank=(not quality['passed'],vector_quality_score(quality))
        if best_rank is None or rank<best_rank:
            best_rank=rank; best=(program,p.copy()); improvements+=1
            consider(svg,quality)
        now=time.time()
        if now-last_notice_state[0]>=2:
            last_notice_state[0]=now
            progress(dict(evaluations=evaluations,distinct_geometries=len(geometries),
                          improvements=improvements,trace_sha256=trace.hexdigest()))
        return rank,p

    last_notice_state=[0.]
    for program,values in pool:
        if time.time()>=deadline:
            break
        measured=measure(program,values)
        if measured:
            values[:]=measured[1]
    turn=0
    while time.time()<deadline and not (session and session.time_reason()):
        turn+=1
        if best is not None and rng.random()<.7:
            program,values=best[0],best[1].copy()
        else:
            program,base=pool[int(rng.integers(len(pool)))]; values=base.copy()
        # Fine coordinate changes alternate with broad, coupled restarts.
        if turn%5:
            obj=int(rng.integers(len(values))); field=int(rng.integers(STRIDE))
            scale=float(rng.choice([.002,.006,.02,.07,.2]))
            values[obj,field]+=rng.normal(0,scale)
            if field==4 and rng.random()<.2:
                values[obj,field]=rng.integers(4)/4
        else:
            obj=int(rng.integers(len(values)))
            values[obj,:6]+=rng.normal(0,.12,6)
            values[obj,6:]+=rng.normal(0,.08,STRIDE-6)
        measure(program,values)
    return dict(stop_reason='time_limit',evaluations=evaluations,
                distinct_geometries=len(geometries),improvements=improvements,trace_sha256=trace.hexdigest())
