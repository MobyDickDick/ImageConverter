"""Observe and fit declared primitives; no motif names or catalogue identities.

Each observer measures one kind of object. Relationships bind those independent
measurements, and the existing renderer and full-scene gates judge the assembly.
"""
from copy import deepcopy
import math
import re

import cv2
import numpy as np

from src.iCCModules.imageCompositeConverterFilledSymbols import _image, _register
from src.iCCModules.imageCompositeConverterSceneProgram import STRIDE, geometry, program_svg, validate_program_svg


def assembly_program(description):
    from src.imageConverterDraftSearch import declared_program
    program = declared_program(description)
    if not program or program.get('relation_support')!='bounded':
        return None
    # This assembler observes solid fill and stroke, never gradient stops.
    # Legacy paint requirements may not yet appear in paint_claims.
    if (not program.get('no_gradient')
            and re.search(r'farb(?:verlauf|übergang|uebergang)|gradient',
                          str(description or '').casefold())):
        return None
    if (not program['objects'] or len(program['objects'])>12
            or any(o['kind'] not in {'circle','line','text'} for o in program['objects'])
            or program.get('symmetry_axes') or program.get('paint_claims')
            or program.get('description_scene',{}).get('native_relations')
            or any(r['kind'] not in {'inside','attached','coincident','axial'} for r in program['relations'])):
        return None
    return program


def observe_circles(pixels, mask):
    """Robust circle proposals from contour arcs, ignoring narrow attachments."""
    candidates = []
    rng = np.random.default_rng(0)
    for contour in cv2.findContours(mask.astype('uint8'),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0]:
        points = contour[:,0].astype(float)+.5
        if len(points)<12:
            continue
        best = None
        for _ in range(160):
            selected = points[rng.choice(len(points),3,replace=False)]
            matrix = np.c_[2*selected,np.ones(3)]
            if abs(np.linalg.det(matrix))<1e-6:
                continue
            coefficients = np.linalg.solve(matrix,np.square(selected).sum(axis=1))
            center = coefficients[:2]
            radius = math.sqrt(max(0.,coefficients[2]+center@center))
            if not 3<radius<max(mask.shape):
                continue
            residual = abs(np.linalg.norm(points-center,axis=1)-radius)
            inliers = residual<.65
            score = int(inliers.sum())
            if score<12 or score<radius*3:
                continue
            if best is None or score>best[0]:
                best = score,inliers
        if best is None:
            continue
        arc = points[best[1]]
        coefficients = np.linalg.lstsq(np.c_[2*arc,np.ones(len(arc))],np.square(arc).sum(axis=1),rcond=None)[0]
        center = coefficients[:2]
        outer = math.sqrt(max(0.,coefficients[2]+center@center))
        yy,xx = np.indices(mask.shape)
        distance = np.hypot(xx+.5-center[0],yy+.5-center[1])
        inside = pixels[distance<outer*.78]
        rim = pixels[(distance>outer*.90)&(distance<outer*1.03)]
        if len(inside)<5 or len(rim)<5:
            continue
        fill = np.percentile(inside,75,axis=0)
        stroke = max(.5,outer*.10)
        ink = np.percentile(rim,15,axis=0)
        candidates.append(dict(center=center,size=[2*outer-stroke]*2,angle=0.,stroke=stroke,
                               fill=fill,ink=ink,coverage=distance<outer+1.))
    return candidates


def observe_lines(pixels, mask, surfaces):
    """Straight residual components, measured with principal axes."""
    residual = mask.copy()
    for surface in surfaces:
        residual &= ~surface['coverage']
    count, labels, stats, _ = cv2.connectedComponentsWithStats(residual.astype('uint8'))
    candidates = []
    for index in range(1,count):
        if stats[index,cv2.CC_STAT_AREA]<3:
            continue
        ys,xs = np.where(labels==index)
        points = np.c_[xs+.5,ys+.5]
        center = points.mean(axis=0)
        eigenvalues,eigenvectors = np.linalg.eigh(np.cov((points-center).T))
        if eigenvalues[-1]<max(.3,4*eigenvalues[0]):
            continue
        direction = eigenvectors[:,-1]
        if direction[np.argmax(abs(direction))]<0:
            direction = -direction
        projection = (points-center)@direction
        length = np.ptp(projection)+1
        center += direction*(projection.min()+projection.max())/2
        candidates.append(dict(center=center,size=[length,1.],angle=math.atan2(direction[1],direction[0]),
                               stroke=len(xs)/length,fill=np.zeros(3),ink=np.percentile(pixels[ys,xs],15,axis=0)))
    return candidates


def observe_text(pixels, background, parent=None, excluded=None):
    """Locate contrast for a known string without guessing its characters."""
    h,w = pixels.shape[:2]
    yy,xx = np.indices((h,w))
    region = np.ones((h,w),bool)
    if excluded is not None:
        region &= ~excluded
    if parent is not None:
        center = parent['center']; radius = parent['size'][0]/2
        region &= np.hypot(xx+.5-center[0],yy+.5-center[1])<radius*.82
        background = parent['fill']
    mask = (np.max(abs(pixels-background),axis=2)>45)&region
    ys,xs = np.where(mask)
    if len(xs)<3:
        return None
    return dict(center=np.array([(xs.min()+xs.max()+1)/2,(ys.min()+ys.max()+1)/2]),
                size=[xs.max()-xs.min()+1,ys.max()-ys.min()+1],angle=0.,stroke=0.,
                fill=np.percentile(pixels[mask],15,axis=0),ink=np.zeros(3))


def _select(candidates, obj):
    if not candidates:
        return None
    axis = 0 if obj.get('side') in {'links','rechts'} else 1
    sign = -1 if obj.get('side') in {'rechts','unten'} else 1
    index = min(range(len(candidates)),key=lambda i:sign*candidates[i]['center'][axis])
    return candidates.pop(index)


def observed_assembly(program, pixels):
    """Compose independently observed objects using only declared relations."""
    border = np.concatenate((pixels[0],pixels[-1],pixels[:,0],pixels[:,-1]))
    background = np.median(border,axis=0)
    mask = np.max(abs(pixels-background),axis=2)>45
    circles = observe_circles(pixels,mask) if any(o['kind']=='circle' for o in program['objects']) else []
    surfaces = list(circles)
    lines = observe_lines(pixels,mask,surfaces) if any(o['kind']=='line' for o in program['objects']) else []
    observed = {}
    for obj in program['objects']:
        if obj['kind']=='text':
            continue
        found = _select(circles if obj['kind']=='circle' else lines,obj)
        if found is None:
            return None
        observed[obj['id']] = found
    for obj in program['objects']:
        if obj['kind']!='text':
            continue
        parent = next((observed[r['objects'][0]] for r in program['relations']
                       if r['kind']=='inside' and r['objects'][1]==obj['id']),None)
        excluded = np.zeros(mask.shape,'uint8')
        for other in program['objects']:
            if other['id'] not in observed:
                continue
            shape = observed[other['id']]
            if shape is parent:
                continue
            if 'coverage' in shape:
                excluded |= shape['coverage'].astype('uint8')
            elif other['kind']=='line':
                vector = np.array([math.cos(shape['angle']),math.sin(shape['angle'])])*shape['size'][0]/2
                start,end = np.rint([shape['center']-vector-.5,shape['center']+vector-.5]).astype(int)
                cv2.line(excluded,tuple(start),tuple(end),1,max(1,int(math.ceil(shape['stroke']))))
        found = observe_text(pixels,background,parent,excluded.astype(bool))
        if found is None:
            return None
        observed[obj['id']] = found
    # Coverage excluded the attachment's hidden first pixels. Measure the free
    # endpoint and restore the declared anchor without moving the parent.
    for relation in program['relations']:
        if relation['kind']!='attached':
            continue
        parent,child = [observed[key] for key in relation['objects']]
        direction = relation.get('direction')
        if direction is None:
            direction = math.atan2(*(child['center']-parent['center'])[::-1])
        unit = np.array([math.cos(direction),math.sin(direction)])
        start = parent['center']+parent['size'][0]/2*unit
        half = np.array([math.cos(child['angle']),math.sin(child['angle'])])*child['size'][0]/2
        end = max((child['center']-half,child['center']+half),key=lambda p:(p-start)@unit)
        length = (end-start)@unit
        child.update(center=start+unit*length/2,size=[length,1.],angle=direction)
    return observed,background


def fit_primitive_assembly(width,height,*,description,image,render_fn,error_fn):
    program = assembly_program(description)
    pixels = _image(width,height,image)
    if program is None or pixels is None:
        return None
    proposal = observed_assembly(program,pixels)
    if proposal is None:
        return None
    observed,background = proposal
    from src.iCCModules.imageCompositeConverterLineEvidence import line_evidence
    line_reference=line_evidence(pixels)
    objects = program['objects']; count = len(objects); geometry_count = 6*count
    positions = {obj['id']:i for i,obj in enumerate(objects)}
    pose = []; paint = []
    for obj in objects:
        found = observed[obj['id']]
        pose.extend([*found['center'],*found['size'],found['angle'],found['stroke']])
        paint.extend([*found['fill'][::-1],*found['ink'][::-1]])
    seed = np.r_[pose,paint]

    def parameters(p):
        rows = np.full((count,STRIDE),.5)
        poses = np.asarray(p[:geometry_count]).reshape(count,6).copy()
        for i,obj in enumerate(objects):
            if obj['kind']=='circle':
                poses[i,3] = poses[i,2]
        # Bind dependent line starts to their parent's current boundary.
        for relation in program['relations']:
            if relation['kind']=='attached':
                ai,bi = [positions[key] for key in relation['objects']]
                a,b = poses[ai],poses[bi]
                angle = relation.get('direction')
                if angle is None:
                    angle = b[4]
                unit = np.array([math.cos(angle),math.sin(angle)])
                b[:2] = a[:2]+(min(a[2:4])/2+b[2]/2)*unit
                b[4] = angle
        for i,(obj,pose) in enumerate(zip(objects,poses)):
            rows[i,:6] = [*(pose[:2]/[width,height]),*(pose[2:4]/[width,height]),
                          pose[4]/(2*math.pi)%1,pose[5]/(.1*min(width,height))]
            rows[i,6:12] = np.asarray(p[geometry_count+i*6:geometry_count+(i+1)*6])/255
            rows[i,12:15] = rows[i,6:9]
        return rows.ravel()

    def build(p):
        return program_svg(program,parameters(p),width,height,background[::-1])

    def valid(p):
        poses = np.asarray(p[:geometry_count]).reshape(count,6)
        if (not np.isfinite(p).all() or np.any(poses[:,2:4]<.5)
                or np.any(poses[:,5]<0) or np.any(poses[:,5]>min(width,height)*.25)
                or np.any(np.asarray(p[geometry_count:])<0) or np.any(np.asarray(p[geometry_count:])>255)):
            return False
        try:
            shapes = geometry(program,parameters(p),width,height)
            for obj in objects:
                shape = shapes[obj['id']]
                if obj['kind']=='circle':
                    extent = shape['size'][0]/2+shape['stroke']/2
                    if np.any(shape['center']-extent<0) or np.any(shape['center']+extent>[width,height]):
                        return False
            validate_program_svg(build(p),program)
            return True
        except (ValueError,KeyError):
            return False

    # Fit each known string's pose and compare fonts at equal observed bounds.
    # Letters remain native SVG text, never contours or embedded raster data.
    from src.iCCModules.imageCompositeConverterTextGeometry import FONTS
    for i,obj in enumerate(objects):
        if obj['kind']!='text':
            continue
        target = observed[obj['id']]
        best = None
        for family in FONTS:
            for weight in (400,700):
                obj.update(font_family=family,font_weight=weight)
                candidate = seed.copy()
                for _ in range(3):
                    drawn = render_fn(build(candidate),width,height)
                    blank_program = deepcopy(program)
                    blank_program['objects'][i]['label'] = ''
                    blank = render_fn(program_svg(blank_program,parameters(candidate),width,height,background[::-1]),width,height)
                    if drawn is None or blank is None:
                        break
                    ys,xs = np.where(np.max(abs(drawn.astype(float)-blank.astype(float)),axis=2)>40)
                    if not len(xs):
                        break
                    candidate[i*6:i*6+2] += target['center']-[(xs.min()+xs.max()+1)/2,(ys.min()+ys.max()+1)/2]
                    candidate[i*6+2:i*6+4] *= np.asarray(target['size'])/[xs.max()-xs.min()+1,ys.max()-ys.min()+1]
                raster = render_fn(build(candidate),width,height)
                if raster is None or not valid(candidate):
                    continue
                # Compare lettering at equal observed bounds. Shared body
                # edges must not choose a font by accidental ribbon overlap.
                loss = float(np.square(pixels-raster).mean())
                if best is None or loss<best[0]:
                    best = loss,candidate,family,weight
        if best is None:
            return None
        _,seed,family,weight = best
        obj.update(font_family=family,font_weight=weight)

    def satisfactory(p,measured):
        from src.iCCModules.imageCompositeConverterAdaptiveSearch import pixel_quality
        quality = pixel_quality(image,measured[3])
        return (valid(p) and quality['foreground_iou']>=.90 and quality['edge_alignment']>=.88
                and line_reference.measure(measured[3])['passed'])

    fitted = _register(seed,geometry_count,build,valid,image,render_fn,error_fn,
                       'primitive_assembly_v1',loss_fn=error_fn,satisfactory_fn=satisfactory,
                       eager_satisfactory=True,reconsider_after=0,preserve_initial_error=True,
                       max_evaluations=1400)
    if fitted:
        fitted['program'] = program
    return fitted
