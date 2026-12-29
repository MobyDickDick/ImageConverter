"""Compare native and separately positioned glyph models for short disk labels."""
from __future__ import annotations

from src.iCCModules.imageCompositeConverterDescriptionLanguage import normalize_description

from html import escape
import re
from xml.etree import ElementTree as ET

import cv2
import numpy as np

from src.iCCModules.imageCompositeConverterFilledSymbols import _hex, _image, _register_steps
from src.iCCModules.imageCompositeConverterSearchScheduler import drain, schedule_models
from src.iCCModules.imageCompositeConverterSearchPortfolio import progress, ranked_models, store_validated_variant, validated_result
from src.iCCModules.imageCompositeConverterPrimitiveScene import _local_quality
from src.iCCModules.imageCompositeConverterAdaptiveSearch import current_search,pixel_quality


def _prefer_short_label_fit(candidate, incumbent, image, *, script=False):
    if incumbent is None:
        return True
    session = current_search()
    if session is not None and session.is_reference(image):
        # Whole-image pixel error can improve while a supported source stroke
        # deteriorates. Preserve full-scene acceptance before comparing error.
        from src.iCCModules.imageCompositeConverterAdaptiveSearch import vector_candidate_quality
        quality = [vector_candidate_quality(image,result['rendered'],result['svg'])
                   for result in (candidate,incumbent)]
    else:
        check_quality = pixel_quality if session or script else _local_quality
        quality = [check_quality(image,result['rendered']) for result in (candidate,incumbent)]
    passed = [bool(q and q['passed']) for q in quality]
    return passed[0] if passed[0] != passed[1] else candidate['error'] < incumbent['error']


def fit_short_label_disk(width, height, *, description, image, render_fn, error_fn):
    text = normalize_description(description)
    words = text.casefold()
    labels = re.findall(r'(?:["„])([A-Za-z0-9]{2,4}(?:[\^_][0-9])?)(?:["“])', text)
    # Description constrains the hypothesis; raster evidence determines paint,
    # font and pose. A missing font adjective must not force a preset redraw.
    # Remove explicit negative attachment claims before looking for additions.
    content = re.sub(r'\b(?:kein(?:e[nrms]?)?|ohne)\s+(?:griff|kelle|anschlüsse|anbauteile)\b', '', words)
    detached = ('keine anschlüsse' in words or bool(re.search(
        r'\bkein griff\b.*\bkeine weiteren anbauteile\b', words)))
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions,DescriptionRejected
    assertions = description_assertions(text)
    session = current_search()
    effective = ((getattr(session,'description_assertions',None) or {})
                 if session is not None and session.is_reference(image) else assertions)
    relations = effective.get('description_scene',{}).get('relations',[])
    directions = [r.get('direction') for r in relations if r.get('kind')=='attached'
                  and r.get('objects')==['circle_0','line_0'] and r.get('direction') is not None]
    bound_top = (effective.get('objects')=={'circle':1,'line':1,'text':1}
                 and bool(directions)
                 and all(abs(np.sin(direction)+1)<1e-6 for direction in directions))
    top_stem = bound_top
    bottom_stem = bool(re.search(r'\bgriff\b[^.]*\bnach unten\b',words))
    if bottom_stem:
        content = re.sub(r'\bgriff\b[^.]*\bnach unten\b','',content)
        content = re.sub(r'der griff liegt auf einer symmetrieachse des kreises\.?','',content)
    if top_stem:
        # Admit only the effective, uniquely bound upper handle. Text is never rotated.
        content = re.sub(r'\bgriff(?:e[nrs]?)?\b','',content)
    attached_stem = bottom_stem or top_stem
    stem_sign = -1 if top_stem else 1
    if (len(labels) != 1 or not re.search(r'\b(?:kreis|kreisscheibe)\b', words)
            or ('rand' not in words and not attached_stem) or not (detached or attached_stem) or (detached and attached_stem)
            or not re.search(r'\b(?:text|beschriftung|inneren)\b', words)
            or re.search(r'\bgriff(?:e[nrs]?)?\b',content)
            or any(token in content for token in ('zusätzlich', 'verlauf', 'dreieck', 'ohne beschriftung'))):
        return None
    label = escape(labels[0])
    script = re.fullmatch(r'([A-Za-z0-9]{2,4})([\^_])([0-9])',labels[0])
    paint_claims = list(assertions.get('scoped_paint',[]))
    session = current_search()
    if session is not None and session.is_reference(image):
        # A legacy alias can add a handle without repeating its parent's rim
        # adjective. The effective inherited contract remains binding.
        paint_claims.extend((getattr(session,'description_assertions',None) or {}).get('scoped_paint',[]))
    gray_rim = any(claim.get('kind')=='circle' and claim.get('stroke_family')=='gray'
                   and 0 in claim.get('indices',[]) for claim in paint_claims)
    for claim in assertions.get('counts',[]):
        if claim['kind']=='circle' and claim['count']!=1:
            if current_search():
                raise DescriptionRejected(f"object_count:circle:{claim['count']}:1")
            return None
    pixels = _image(width, height, image)
    if pixels is None:
        return None
    border = np.concatenate((pixels[0],pixels[-1],pixels[:,0],pixels[:,-1]))
    if np.min(np.median(border,axis=0)) < 245:
        return None
    mask = (np.min(pixels, axis=2) < 210).astype(np.uint8)
    contours = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0]
    if not contours:
        return None
    outline = max(contours, key=cv2.contourArea)
    x,y,w,h = cv2.boundingRect(outline)
    if not attached_stem and not .85 < w/h < 1.18:
        return None
    silhouette = np.zeros_like(mask)
    cv2.drawContours(silhouette, [outline], -1, 1, -1)
    if np.count_nonzero(mask & ~silhouette) > max(2, silhouette.sum()*.005):
        return None
    contour = outline[:,0].astype(float)+.5
    if attached_stem:
        body_half = contour[:,1]>y+h-w*.5 if top_stem else contour[:,1]<y+w*.5
        contour = contour[body_half|(np.abs(contour[:,0]-(x+w/2))>w*.2)]
        if len(contour)<12:
            return None
    coef = np.linalg.lstsq(np.c_[2*contour,np.ones(len(contour))],(contour**2).sum(axis=1),rcond=None)[0]
    cx,cy = coef[:2]
    radius = float(np.sqrt(max(0,coef[2]+cx*cx+cy*cy)))
    if radius < 5 or np.abs(np.linalg.norm(contour-[cx,cy],axis=1)-radius).mean() > max(.65,radius*.035):
        return None
    stem_end = stem_width = stem_color = None
    if attached_stem:
        start = 0 if top_stem else int(np.ceil(cy+radius+1))
        stop = int(np.floor(cy-radius-1)) if top_stem else height
        if not 0 <= start < stop <= height:
            return None
        region = mask[start:stop]
        sy,sx = np.where(region)
        if not len(sy):
            return None
        left,right = sx.min(),sx.max()+1
        connected = sy.max()==stop-start-1 if top_stem else sy.min()==0
        if (right-left>radius*.45 or abs((left+right)/2-cx)>radius*.12 or not connected
                or not np.array_equal(np.unique(sy),np.arange(sy.min(),sy.max()+1))
                or region[sy.min():sy.max()+1,left:right].mean()<.85):
            return None
        stem_end = float(sy.min()) if top_stem else float(start+sy.max()+1)
        stem_width = float(right-left)
        stem_color = np.percentile(pixels[start:stop][region.astype(bool)],15,axis=0)
    yy,xx = np.indices((height,width),dtype=float)
    radial = np.hypot(xx+.5-cx,yy+.5-cy)
    body = pixels[(radial > radius*.66)&(radial < radius*.8)]
    if len(body) < 8:
        return None
    fill = np.median(body,axis=0)
    observed = (np.mean(fill-pixels,axis=2)>45)&(radial<radius*.8)
    ys,xs = np.where(observed)
    if len(xs) < 4:
        return None
    gx,gy,gw,gh = xs.min(),ys.min(),xs.max()-xs.min()+1,ys.max()-ys.min()+1
    script_boxes = None
    script_box_models = []
    if script:
        count,components,stats,_ = cv2.connectedComponentsWithStats(observed.astype(np.uint8))
        parts = [i for i in range(1,count) if stats[i,cv2.CC_STAT_AREA]>=2]
        if len(parts)>=2:
            index = max(parts,key=lambda i:stats[i,cv2.CC_STAT_LEFT]+stats[i,cv2.CC_STAT_WIDTH])
            regions = (observed&(components!=index),components==index)
        else:
            # JPEG antialiasing can connect the index to its preceding letter.
            # A bounded right-hand split still needs the declared vertical
            # displacement and the complete rendered-glyph silhouette below.
            splits = []
            for split in range(gx+max(2,int(gw*.55)),gx+gw-1):
                main,index = observed&(xx<split),observed&(xx>=split)
                my,mx = np.where(main); iy,ix = np.where(index)
                if not len(mx) or not len(ix):
                    continue
                mh,ih = my.max()-my.min()+1,iy.max()-iy.min()+1
                displaced = iy.max()<my.max() if script[2]=='^' else iy.min()>my.min()
                if not displaced or ih>mh or ix.max()-ix.min()+1>(mx.max()-mx.min()+1)*.7:
                    continue
                bridges = np.count_nonzero(observed[:,split-1]&observed[:,split])
                splits.append((bridges+abs(ih/mh-.6),main,index))
            if not splits:
                return None
            _,main,index = min(splits,key=lambda item:item[0])
            regions = main,index
        boxes = []
        for region in regions:
            py,px = np.where(region)
            if not len(px):
                return None
            boxes.append((px.min(),py.min(),px.max()-px.min()+1,py.max()-py.min()+1))
        script_boxes = boxes
        script_box_models.append(boxes)
        if len(parts)<2:
            for _,main,index in sorted(splits,key=lambda item:item[0]):
                alternative = []
                for region in (main,index):
                    py,px = np.where(region)
                    alternative.append((px.min(),py.min(),px.max()-px.min()+1,py.max()-py.min()+1))
                if alternative not in script_box_models:
                    script_box_models.append(alternative)
                if len(script_box_models)>=6:
                    break
    # Pixel bounding boxes round outward; allow one source pixel at the limit.
    if gw > radius*1.65+1 or gh > radius*1.6+1:
        return None
    rim = np.percentile(pixels[(radial>radius*.92)&(radial<radius*1.03)],15,axis=0)
    color = np.percentile(pixels[observed],15,axis=0)
    best = None
    attempts = []
    rejected_glyph_models = []
    glyph_diagnostics = {}

    def prefer(candidate, incumbent):
        return _prefer_short_label_fit(candidate,incumbent,np.asarray(image),script=bool(script))

    def validate_glyphs(fitted, blank, positions=None):
        predicted = (np.mean(blank.astype(float)-fitted['rendered'].astype(float),axis=2)>45)&(radial<radius*.8)
        union = np.count_nonzero(predicted|observed)
        overlap = np.count_nonzero(predicted&observed)/max(1,union)
        distance = cv2.distanceTransform((~observed).astype(np.uint8),cv2.DIST_L2,3)
        exposed = (radial<radius*.85)&~cv2.dilate(observed.astype(np.uint8),np.ones((3,3),np.uint8)).astype(bool)
        glyph_diagnostics.clear()
        glyph_diagnostics.update(overlap=float(overlap), minimum_overlap=float(max(.65,1-3/radius)),
            maximum_distance=float(distance[predicted].max()) if predicted.any() else None,
            exposed_error=float(np.percentile(np.max(np.abs(pixels[exposed]-fitted['rendered'][exposed]),axis=1),95))
                if exposed.any() else None, characters=[])
        accepted = (predicted.any() and overlap>=max(.65,1-3/radius)
                    and distance[predicted].max()<=max(1.5,radius*.035) and exposed.any()
                    and np.percentile(np.max(np.abs(pixels[exposed]-fitted['rendered'][exposed]),axis=1),95)<=25)
        if accepted and positions is not None:
            # Global overlap can hide a capital replacing a lowercase letter.
            # Preserve the observed vertical extent of each individual glyph.
            boundaries = [-np.inf, *((positions[:-1]+positions[1:])/2), np.inf]
            count, _, component_stats, _ = cv2.connectedComponentsWithStats(observed.astype(np.uint8))
            boxes = sorted((row for row in component_stats[1:] if row[cv2.CC_STAT_AREA] >= 2), key=lambda row:row[0])
            if len(boxes) == len(positions):
                boundaries = [-np.inf, *((a[0]+a[2]+b[0])/2 for a,b in zip(boxes,boxes[1:])), np.inf]
            for left,right in zip(boundaries,boundaries[1:]):
                region = (xx>=left)&(xx<right)
                rows = [np.where(mask&region)[0] for mask in (observed,predicted)]
                a, b = observed&region, predicted&region
                character_overlap = np.count_nonzero(a&b)/max(1,np.count_nonzero(a|b))
                core = region & (radial<radius*.8)
                signal = np.square(pixels[core]-blank[core].astype(float)).sum()
                residual = np.square(pixels[core]-fitted['rendered'][core].astype(float)).sum()
                relative_error = float(residual/max(1,signal))
                glyph_diagnostics['characters'].append(dict(overlap=float(character_overlap),
                    relative_error=relative_error,
                    observed_rows=[int(rows[0].min()),int(rows[0].max())] if len(rows[0]) else None,
                    rendered_rows=[int(rows[1].min()),int(rows[1].max())] if len(rows[1]) else None))
                if (any(not len(row) for row in rows) or
                        max(abs(rows[0].min()-rows[1].min()),abs(rows[0].max()-rows[1].max()))>max(1,radius*.035)):
                    accepted = False
                    break
                if character_overlap < max(.65,1-4/radius):
                    accepted = False
                    break
                # A similar binary silhouette can still substitute a different
                # letter. Each glyph must explain its own measured ink signal:
                # RMS residual at most half the unlabelled body's residual.
                if relative_error > .25:
                    accepted = False
                    break
        return overlap, bool(accepted)

    def model_steps(separate, weight, script_seed=0):
        if current_search() and current_search().time_reason():
            return None
        model = f'{"separate" if separate else "native"}_{weight}'
        if script:
            model += f'_index_pose_{script_seed}'
        pose_boxes = script_box_models[script_seed] if script else None
        base_geometry_count = (8 if separate else 9)+5*bool(script)
        geometry_count = base_geometry_count+2*attached_stem
        progress('short_label_disk',event='model_started',model=model)

        def build(p, blank=False):
            p = np.asarray(p)
            cx,cy,r,sw,tx,ty,size,spacing = p[:8]
            fill,rim,color = p[geometry_count:geometry_count+9].reshape(-1,3)
            if gray_rim:
                # An explicitly gray rim has one brightness degree of freedom.
                # JPEG tint and independent channel moves cannot add chroma.
                rim = np.full(3, np.mean(rim))
            def glyph(x, value, y=ty, font_size=size, width_scale=None,stroke_width=0.):
                style = f'font-family="Arial" font-weight="{weight}" font-size="{font_size:.4f}" text-anchor="middle" fill="{_hex(color)}"'
                if stroke_width>1e-6:
                    style += f' stroke="{_hex(color)}" stroke-width="{stroke_width:.4f}" stroke-linejoin="round"'
                # A source can use a condensed font. Fit width independently
                # of height instead of compensating with overlapping letters.
                width_scale=p[8] if width_scale is None and not separate else width_scale
                transform = (f' transform="translate({x:.4f} 0) scale({width_scale/100:.6f} 1) translate({-x:.4f} 0)"'
                             if width_scale is not None and abs(width_scale-100)>1e-6 else '')
                return f'<text x="{x:.4f}" y="{y:.4f}" {style}{transform}>{value}</text>'
            if script:
                glyphs = ('' if blank=='main' else glyph(tx,script[1],stroke_width=p[12]))
                glyphs += ('' if blank=='index' else glyph(p[9],script[3],p[10],p[11],p[7],p[13]))
            elif separate:
                glyphs = ''.join(glyph(tx+(i-(len(label)-1)/2)*spacing,char) for i,char in enumerate(label))
            else:
                glyphs = glyph(tx,label)
            return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">'
                    f'<rect width="{width}" height="{height}" fill="#ffffff"/>'
                    +(f'<line x1="{cx:.4f}" y1="{cy+stem_sign*r:.4f}" x2="{cx:.4f}" y2="{p[base_geometry_count]:.4f}" stroke="{_hex(p[-3:])}" stroke-width="{p[base_geometry_count+1]:.4f}"/>' if attached_stem else '')
                    +f'<circle cx="{cx:.4f}" cy="{cy:.4f}" r="{r:.4f}" fill="{_hex(fill)}" stroke="{_hex(rim)}" stroke-width="{sw:.4f}"/>'
                    +('' if blank is True else glyphs)+'</svg>')

        blank_cache = {}
        def render_blank(parameters, part=True):
            content = build(parameters,part)
            if content not in blank_cache:
                if len(blank_cache)>=256:
                    blank_cache.pop(next(iter(blank_cache)))
                blank_cache[content] = render_fn(content,width,height)
            return blank_cache[content]

        p = np.r_[cx,cy,radius-.6,max(.5,radius*.08),gx+gw/2,gy+gh,gh*1.35,gw/len(label),fill,rim,color]
        if not separate:
            p = np.r_[p[:8],100.,p[8:]]
        if script:
            bx,by,bw,bh = pose_boxes[0]
            ix,iy,iw,ih = pose_boxes[1]
            p[4:7] = (bx+bw/2,by+bh,bh*1.35)
            # The smaller index need not share the main word's condensation.
            # Reuse the otherwise unused native-run spacing slot for its width.
            p[7] = 100.
            p = np.r_[p[:9],ix+iw/2,iy+ih,min(ih*1.35,p[6]*.85),0.,0.,p[9:]]
        if attached_stem:
            p = np.r_[p[:base_geometry_count],stem_end,stem_width,p[base_geometry_count:],stem_color]
        p[2] = min(p[2],cx,width-cx,cy,height-cy)-p[3]/2-1e-4
        for _ in range(3):
            for part in (('main','index') if script else (True,)):
                drawn = render_fn(build(p),width,height)
                yield None
                blank = render_blank(p,part)
                yield None
                if drawn is None or blank is None:
                    return None
                ty,tx = np.where(np.max(np.abs(drawn.astype(float)-blank.astype(float)),axis=2)>45)
                if not len(tx):
                    return None
                ox,oy,ow,oh = (pose_boxes[int(part=='index')] if script else (gx,gy,gw,gh))
                pose = (9,10,11) if part=='index' else (4,5,6)
                p[pose[0]] += ox+ow/2-(tx.min()+tx.max()+1)/2
                p[pose[1]] += oy+oh/2-(ty.min()+ty.max()+1)/2
                p[pose[2]] *= oh/(ty.max()-ty.min()+1)
                if part=='index':
                    p[11] = min(p[11],p[6]*.85)
                    p[7] = np.clip(p[7]*ow/(tx.max()-tx.min()+1),60.,140.)
                if part!='index':
                    p[7 if separate else 8] *= ow/(tx.max()-tx.min()+1)

        def valid(p):
            cx,cy,r,sw,tx,ty,size,spacing = p[:8]
            return (np.isfinite(p).all() and r>4 and .15<=sw<=r*.25
                    and 0<=cx-r-sw/2 and cx+r+sw/2<=width and 0<=cy-r-sw/2 and cy+r+sw/2<=height
                    and abs(tx-cx)<r*.35 and cy<ty<cy+r*.9 and 3<=size<r*1.9
                    and (60<=spacing<=140 if script else .5<spacing<r) and (separate or 60<=p[8]<=140)
                    and (not script or (tx<p[9]<cx+r and 1.5<=p[11]<size*.9
                         and 0<=p[12]<=min(.5,size*.08) and 0<=p[13]<=min(.5,p[11]*.08)
                         and (p[10]<ty if script[2]=='^' else p[10]>ty)))
                    and (not attached_stem or ((0<=p[base_geometry_count]<cy-r-.5 if top_stem
                         else cy+r+.5<p[base_geometry_count]<=height)
                         and .3<=p[base_geometry_count+1]<r*.45))
                    and np.all((p[geometry_count:]>=0)&(p[geometry_count:]<=255)))

        semantic_evaluations = 0
        def satisfactory(parameters, measured):
            nonlocal semantic_evaluations
            blank = render_blank(parameters)
            semantic_evaluations += 1
            return blank is not None and validate_glyphs({'rendered':measured[3]},blank)[1]

        def script_loss(original,raster):
            # Registered text must retain its silhouette, even where a slightly
            # paler or displaced glyph lowers whole-image color error. This is
            # a search objective only; the complete glyph/pixel gates below
            # still decide whether the native text may be delivered.
            predicted=(np.mean(fill-raster.astype(float),axis=2)>45)&(radial<radius*.8)
            union=np.count_nonzero(predicted|observed)
            overlap=np.count_nonzero(predicted&observed)/max(1,union)
            return np.mean(np.square(original.astype(float)-raster.astype(float)))+1000*(1-overlap)

        fitted = yield from _register_steps(p,geometry_count,build,valid,np.asarray(image),render_fn,error_fn,'short_label_disk_'+model,
                                           satisfactory_fn=satisfactory,eager_satisfactory=True,reconsider_after=0,
                                           # Four font constructions must leave room for the
                                           # independently localized glyph model below.
                                           max_evaluations=font_render_limit,
                                           loss_fn=(script_loss if script else
                                               lambda a,b:float(np.mean(np.square(a.astype(float)-b.astype(float))))),
                                           standalone_satisfactory=bool(script))
        if fitted is None:
            return None
        fitted['evaluations'] += semantic_evaluations
        blank = render_blank(fitted['parameters'])
        if blank is None:
            return None
        return fitted, blank

    models = ranked_models(tuple((False,weight,seed) for seed in range(len(script_box_models))
        for weight in (400,700)) if script else ((False,400),(False,700),(True,400),(True,700)))
    session = current_search()
    font_render_limit = (max(32, (session.render_budget-session.renderings)//8)
                         if session and not attached_stem and not script else None)
    finish_models_before = session.finish_model_searches if session else False
    schedule_start = len(session.scheduler_history) if session else 0
    if session:
        completed = schedule_models({model: model_steps(*model) for model in models}, session,
                                    source='short_label_disk', emit=progress)
    else:
        completed = ((model, drain(model_steps(*model))) for model in models)
    try:
        for model_key, result in completed:
            separate,weight = model_key[:2]
            model = f'{"separate" if separate else "native"}_{weight}'
            if script:
                model += f'_index_pose_{model_key[2]}'
            if result is None:
                attempts.append(dict(model=model,accepted=False,reason='invalid_fit'))
                continue
            fitted, blank = result
            overlap, accepted = validate_glyphs(fitted, blank)
            attempts.append(dict(model=model,error=fitted['error'],glyph_iou=overlap,accepted=bool(accepted)))
            progress('short_label_disk',event='model_finished',**attempts[-1])
            if accepted:
                store_validated_variant(fitted, image=image, description=text, model=model_key,
                                        quality=(pixel_quality if current_search() else _local_quality)(np.asarray(image),fitted['rendered']))
            if accepted and prefer(fitted, best):
                best = fitted
            elif separate and not accepted:
                rejected_glyph_models.append((weight, fitted))
            if script and not session and accepted and pixel_quality(np.asarray(image),fitted['rendered'])['passed']:
                break
            if accepted and validated_result(fitted,np.asarray(image)):
                from src.iCCModules.imageCompositeConverterAdaptiveSearch import preferred_quality
                if (not session or not session.policy.minimum_seconds
                        or preferred_quality(pixel_quality(image, fitted['rendered']))
                        or session.render_budget-session.renderings<=12
                        or min(session.limit,session.policy.max_seconds)-session.elapsed<=.5):
                    break
                # At the effort floor compare every already running hypothesis.
                # Completion order must not let a weaker font hide a better fit
                # that is still suspended inside its registration generator.
                session.finish_model_searches = True
            if current_search() and separate and accepted:
                rejected_glyph_models.append((weight,fitted))
    finally:
        completed.close()
        if session:
            session.finish_model_searches = finish_models_before
    # Keep established successful fits unchanged. Unequal glyph advances and
    # intermediate stroke weights matter at small sizes; explore them only
    # when none of the original four models passes the same silhouette test.
    if not attached_stem and not script and (best is None or (current_search() and not pixel_quality(image,best['rendered'])['passed'])):
        if session:
            # Completion order is a timing artifact. Refine the strongest
            # measured glyph hypothesis first, rather than the fastest loser.
            rejected_glyph_models.sort(key=lambda item:item[1]['error'])
        refinements = {weight:_refine_glyphs_steps(candidate, width, height, labels[0], weight,
                                                 np.asarray(image), render_fn, error_fn,
                                                 glyph_validator=validate_glyphs, observed_mask=observed, gray_rim=gray_rim)
                       for weight,candidate in rejected_glyph_models}
        refined_models = (schedule_models(refinements, session, source='short_label_glyphs',emit=progress)
                          if session else ((weight,drain(job)) for weight,job in refinements.items()))
        try:
            for weight, refined in refined_models:
                if refined is None:
                    continue
                fitted, blank = refined
                overlap, accepted = validate_glyphs(fitted, blank,np.asarray(fitted['parameters'][4:4+len(labels[0])]))
                model = f'glyph_offsets_{weight}'
                attempts.append(dict(model=model,error=fitted['error'],glyph_iou=overlap,accepted=accepted,
                                     glyph_checks=dict(glyph_diagnostics)))
                progress('short_label_disk',event='model_finished',**attempts[-1])
                if accepted:
                    store_validated_variant(fitted, image=image, description=text, model=('glyph_offsets',weight),
                                            quality=(pixel_quality if current_search() else _local_quality)(np.asarray(image),fitted['rendered']))
                    if prefer(fitted, best):
                        best = fitted
                    if validated_result(fitted,np.asarray(image)):
                        break
        finally:
            refined_models.close()
    if best:
        best['model_attempts'] = attempts
        if session:
            best['model_schedules'] = session.scheduler_history[schedule_start:]
    return best


def _refine_glyphs(candidate, width, height, label, weight, image, render_fn, error_fn):
    return drain(_refine_glyphs_steps(candidate,width,height,label,weight,image,render_fn,error_fn))


def _refine_glyphs_steps(candidate, width, height, label, weight, image, render_fn, error_fn,
                        *, glyph_validator=None, observed_mask=None, gray_rim=False):
    """Refine bounded native glyph positions and stroke weight from a rejected fit."""
    root = ET.fromstring(candidate['svg'])
    texts = [e for e in root.iter() if e.tag.endswith('text')]
    n = len(label)
    if len(texts) != n:
        return None
    base = np.asarray(candidate['parameters'])
    positions = np.array([float(t.get('x')) for t in texts])
    geometry_count = 7+n
    seed = np.r_[base[:4], positions, base[5:7], .2, base[8:]]

    def build(p, blank=False, only=None):
        p = np.asarray(p)
        cx,cy,r,sw = p[:4]
        ty,size,stroke = p[4+n:7+n]
        fill,rim,color = p[geometry_count:].reshape(-1,3)
        if gray_rim:
            rim = np.full(3, np.mean(rim))
        glyphs = ''.join(f'<text x="{p[4+i]:.4f}" y="{ty:.4f}" font-family="Arial" '
                         f'font-weight="{weight}" font-size="{size:.4f}" text-anchor="middle" '
                         f'fill="{_hex(color)}" stroke="{_hex(color)}" stroke-width="{stroke:.4f}" '
                         f'stroke-linejoin="round">{char}</text>' for i,char in enumerate(label)
                         if only is None or only == i)
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">'
                f'<rect width="{width}" height="{height}" fill="#ffffff"/>'
                f'<circle cx="{cx:.4f}" cy="{cy:.4f}" r="{r:.4f}" fill="{_hex(fill)}" '
                f'stroke="{_hex(rim)}" stroke-width="{sw:.4f}"/>'
                +('' if blank else glyphs)+'</svg>')

    def valid(p):
        cx,cy,r,sw = p[:4]
        ty,size,stroke = p[4+n:7+n]
        xs = p[4:4+n]
        return (np.isfinite(p).all() and r>4 and .15<=sw<=r*.25
                and 0<=cx-r-sw/2 and cx+r+sw/2<=width and 0<=cy-r-sw/2 and cy+r+sw/2<=height
                and cy<ty<cy+r*.9 and 3<=size<r*1.9 and 0<=stroke<=size*.08
                and np.all(np.diff(xs)>.5) and np.all(np.abs(xs-positions)<=base[7]*.6)
                and np.all(np.abs(xs-cx)<r*.9)
                and np.all((p[geometry_count:]>=0)&(p[geometry_count:]<=255)))

    blank_cache = {}

    def blank_for(p):
        content = build(p, True)
        if content not in blank_cache:
            if len(blank_cache) >= 128:
                blank_cache.clear()
            blank_cache[content] = render_fn(content, width, height)
        return blank_cache[content]

    def satisfactory(p, measured):
        blank = blank_for(p)
        return bool(blank is not None and glyph_validator is not None and
                    glyph_validator({'rendered': measured[3]}, blank, p[4:4+n])[1])

    starts = []
    if observed_mask is not None:
        count, _, stats, _ = cv2.connectedComponentsWithStats(observed_mask.astype(np.uint8))
        boxes = sorted((row for row in stats[1:] if row[cv2.CC_STAT_AREA] >= 2), key=lambda row: row[0])
        if len(boxes) == n:
            localized = seed.copy()
            blank = blank_for(seed)
            if blank is not None:
                for i, (x, y, w, h, _) in enumerate(boxes):
                    raster = render_fn(build(seed, only=i), width, height)
                    yield None
                    if raster is None:
                        break
                    yy, xx = np.where(np.max(abs(raster.astype(float)-blank.astype(float)), axis=2)>45)
                    if not len(xx):
                        break
                    localized[4+i] += x+w/2-(xx.min()+xx.max()+1)/2
                else:
                    if valid(localized):
                        starts.append(localized)

    # A rejected glyph silhouette is not a valid incumbent. Compare alternative
    # native lettering against the measured unlabelled body; the full pixel
    # and per-glyph gates remain mandatory for every accepted result.
    blank_seed = blank_for(seed)
    error_bound = candidate['error']
    if current_search() and blank_seed is not None:
        error_bound = max(error_bound, float(error_fn(image, blank_seed)))
    def glyph_loss(original, raster):
        yy, xx = np.indices(image.shape[:2])
        core = np.hypot(xx+.5-base[0], yy+.5-base[1]) < base[2]*.8
        predicted = (np.mean(base[8:11]-raster.astype(float), axis=2)>45)&core
        union = np.count_nonzero(predicted|observed_mask)
        overlap = np.count_nonzero(predicted&observed_mask)/max(1,union)
        return float(np.square(original.astype(float)-raster).mean())+1000*(1-overlap)
    fitted = yield from _register_steps(seed,geometry_count,build,valid,image,render_fn,error_fn,
        f'short_label_disk_glyph_offsets_{weight}', initial_error_bound=error_bound,
        satisfactory_fn=satisfactory if glyph_validator is not None and current_search() else None,
        eager_satisfactory=bool(current_search()), initial_candidates=starts, reconsider_after=0,
        loss_fn=glyph_loss if observed_mask is not None else None,
        seeded_order=False if current_search() else True)
    if fitted is None:
        return None
    blank = blank_for(fitted['parameters'])
    return None if blank is None else (fitted,blank)
