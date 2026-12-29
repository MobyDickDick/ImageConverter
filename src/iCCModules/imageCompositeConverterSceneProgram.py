"""Description-declared primitives, with no image-specific geometry or fitters.

The small vocabulary defines objects and relationships, never their measured
positions. The evolutionary engine may start every object anywhere on canvas.
"""
from __future__ import annotations

import math
import re
from xml.etree import ElementTree as ET

import numpy as np

VERSION = 'primitive_scene_program_v7'
KINDS = ('circle', 'ellipse', 'rect', 'square', 'triangle', 'line')
# Each object has centre, size, angle, stroke width, RGB fill/stroke, and a
# second fill stop. Paint is independent of geometry; the last two values select
# fill mode and gradient direction.
STRIDE = 17


def triangle_apex(points, contact_segments=()):
    """Resolve an equal-sided start's ambiguous apex from native contacts."""
    points=np.asarray(points,dtype=float)
    lengths=np.linalg.norm(np.roll(points,-1,axis=0)-points,axis=1)
    differences=np.array([abs(lengths[i]-lengths[(i-1)%3]) for i in range(3)])
    choices=[i for i in range(3) if differences[i]<=differences.min()+max(lengths)*.025]
    def distance(i):
        point=points[i]
        distances=[]
        for a,b in contact_segments:
            delta=b-a
            t=np.clip(float((point-a)@delta)/max(1e-20,float(delta@delta)),0,1)
            distances.append(float(np.linalg.norm(point-a-t*delta)))
        return min(distances,default=0.)
    return min(choices,key=distance)


def sample_parameters(program, svg, width, height, *, project=False):
    """Import a native primitive sample as an optional ordinary-search start.

    No image pixels or catalog identifiers are read. Unsupported encodings
    return None so the caller can use its existing fresh-construction path.
    Projection starts may approximate unsupported gradient paint with its
    mean stop color; the original SVG stays the appearance baseline.
    """
    from PIL import ImageColor
    from src.iCCModules.imageCompositeConverterSvgStyles import inline_simple_svg_styles
    from src.iCCModules.imageCompositeConverterRepresentation import path_points, EXCLUDED
    from src.iCCModules.imageCompositeConverterArrowAssertions import _compose, _transform
    from src.iCCModules.imageCompositeConverterRendering import _resolve_local_gradient_references
    from collections import Counter
    try:
        # Private paint normalization can remove editor stop IDs. Uniqueness
        # must describe the input document, before any such transformation.
        original_root=ET.fromstring(svg)
        id_counts=Counter(node.get('id') for node in original_root.iter() if node.get('id'))
        root=ET.fromstring(_resolve_local_gradient_references(inline_simple_svg_styles(svg)))
    except (ET.ParseError, ValueError):
        return None
    gradients={node.get('id'):node for node in root.iter() if node.tag.rsplit('}',1)[-1]=='linearGradient'}
    found=[]
    imported_ids={}
    def visit(node,parent=(1.,0.,0.,1.,0.,0.),inherited=None):
        tag=node.tag.rsplit('}',1)[-1]
        if tag in EXCLUDED:
            return
        style=dict(inherited or {'fill':'black','stroke':'none','stroke-width':'1',
                                'font-size':'16','font-family':'Arial','font-weight':'400',
                                'text-anchor':'start'})
        for key in style:
            style[key]=node.get(key,style[key])
        matrix=_compose(parent,_transform(node.get('transform','')))
        a,b,c,d,tx,ty=matrix
        def mapped(points):
            return np.asarray(points)@np.array([[a,b],[c,d]])+[tx,ty]
        row=np.full(STRIDE,.5); kind=tag; points=None
        if tag=='circle':
            if not np.isclose(math.hypot(a,b),math.hypot(c,d)) or not np.isclose(a*c+b*d,0):
                raise ValueError('Deformed sample circle')
            center=mapped([[float(node.get('cx','0')),float(node.get('cy','0'))]])[0]
            sx=sy=2*float(node.get('r'))*math.hypot(a,b); angle=0.
        elif tag=='text':
            # Import simple native labels too, so relation-repair proposals
            # retain the supplied text instead of abandoning the entire model.
            # Complex positioned/styled runs and rotated text stay native.
            if not project or abs(b)>1e-7 or abs(c)>1e-7 or min(a,d)<=0:
                raise ValueError('Unsupported sample text transform')
            if len(list(node.iter()))>2:
                raise ValueError('Unsupported multiple sample text runs')
            for child in node.iter():
                if child is node:
                    continue
                if (child.tag.rsplit('}',1)[-1]!='tspan' or
                        any(child.get(key) is not None and child.get(key)!=style[key]
                            for key in style) or
                        any(child.get(key) is not None and child.get(key)!=node.get(key,'0')
                            for key in ('x','y')) or
                        any(child.get(key) is not None for key in ('dx','dy','rotate','transform','textLength','lengthAdjust'))):
                    raise ValueError('Unsupported positioned sample text')
            if any(node.get(key) is not None for key in ('dx','dy','rotate','textLength','lengthAdjust')):
                raise ValueError('Unsupported sample text layout')
            from src.iCCModules.imageCompositeConverterTextGeometry import native_font
            label=''.join(node.itertext())
            size=float(style['font-size'].removesuffix('px'))
            weight=700 if style['font-weight']=='bold' else 400 if style['font-weight']=='normal' else int(style['font-weight'])
            advance=native_font(style['font-family'],weight).text_length(label,fontsize=size)
            if min(size,advance)<=0:
                raise ValueError('Empty sample text')
            shift={'start':.5,'middle':0.,'end':-.5}.get(style['text-anchor'])
            if shift is None:
                raise ValueError('Unsupported sample text anchor')
            center=mapped([[float(node.get('x','0'))+advance*shift,
                            float(node.get('y','0'))-size*.35]])[0]
            sx,sy,angle=advance*a,size*d,0.
            points=label
        elif tag=='line':
            points=mapped([[float(node.get(k,'0')) for k in ('x1','y1')],
                           [float(node.get(k,'0')) for k in ('x2','y2')]])
            center=points.mean(axis=0); direction=points[1]-points[0]
            sx=np.linalg.norm(direction); sy=sx; angle=math.atan2(direction[1],direction[0])
        elif tag in {'polygon','path'}:
            paths=path_points(node)
            if len(paths)!=1 or not paths[0][1]:
                raise ValueError('Unsupported sample path')
            points=paths[0][0]
            if len(points)>3 and np.allclose(points[0],points[-1]):
                points=points[:-1]
            if len(points)!=3:
                raise ValueError('Unsupported sample polygon')
            points=mapped(points); kind='triangle'
            # Program triangles store their apex first. Generic triangles
            # identify it by the two equal edges instead of relying on IDs.
            lengths=np.linalg.norm(np.roll(points,-1,axis=0)-points,axis=1)
            apex=min(range(3),key=lambda i:abs(lengths[i]-lengths[(i-1)%3]))
            tip=points[apex]; base=np.delete(points,apex,axis=0)
            direction=tip-base.mean(axis=0); center=(tip+base.mean(axis=0))/2
            sx=np.linalg.norm(direction); sy=np.linalg.norm(base[0]-base[1])
            angle=math.atan2(direction[1],direction[0])
        elif tag in {'rect','ellipse'}:
            if tag=='rect' and style['stroke']=='none':
                # Canvas paint uses viewBox coordinates, which need not equal
                # the resized root's pixel dimensions. Compare displayed bounds.
                x,y,rw,rh = [float(node.get(k,0)) for k in ('x','y','width','height')]
                corners = mapped([[x,y],[x+rw,y],[x+rw,y+rh],[x,y+rh]])
                canvas_low = np.array([mx*view[0]+ox,my*view[1]+oy])
                canvas_high = canvas_low+np.array([mx*view[2],my*view[3]])
                if (np.allclose(corners.min(axis=0),canvas_low,atol=1e-6) and
                        np.allclose(corners.max(axis=0),canvas_high,atol=1e-6)):
                    return
            if tag=='rect':
                x,y,sx,sy = [float(node.get(k,0)) for k in ('x','y','width','height')]
                points = mapped([[x,y],[x+sx,y],[x+sx,y+sy],[x,y+sy]])
                center = points.mean(axis=0)
            else:
                center = mapped([[float(node.get('cx',0)),float(node.get('cy',0))]])[0]
                sx,sy = 2*float(node.get('rx',0)),2*float(node.get('ry',0))
            u,v = np.array([a,b])*sx,np.array([c,d])*sy
            sx,sy = np.linalg.norm(u),np.linalg.norm(v)
            if min(sx,sy)<=0 or abs(u@v)>1e-6*sx*sy:
                raise ValueError('Unsupported sample shear')
            angle = math.atan2(u[1],u[0])
            if tag=='rect' and np.isclose(sx,sy,rtol=1e-5,atol=1e-5):
                kind='square'
        else:
            for child in node:
                visit(child,matrix,style)
            return
        row[:6]=[* (center/[width,height]),sx/width,sy/height,(angle/(2*math.pi))%1,
                  float(style['stroke-width'])*math.hypot(a,b)/(.1*min(width,height))]
        row[9:12]=0. if style['stroke']=='none' else np.array(ImageColor.getrgb(style['stroke']))/255
        if style['stroke']=='none':
            row[5]=0.
        fill=style['fill']; row[15]=0. if fill=='none' else .5
        gradient=re.fullmatch(r'url\(#([^)]*)\)',fill)
        if gradient:
            node_gradient=gradients[gradient[1]]
            stops=[stop for stop in node_gradient if stop.tag.rsplit('}',1)[-1]=='stop']
            # The parameter model can express only opaque two-stop bounding-box
            # gradients. Decline other encodings without discarding the SVG
            # itself from the independent native-candidate search.
            unsupported=(len(stops)!=2 or node_gradient.get('gradientUnits','objectBoundingBox')!='objectBoundingBox'
                    or node_gradient.get('gradientTransform')
                    or node_gradient.get('spreadMethod','pad')!='pad'
                    or any(float(stop.get('stop-opacity','1'))!=1 for stop in stops))
            if unsupported:
                if not project or not stops or any(float(stop.get('stop-opacity','1'))!=1 for stop in stops):
                    raise ValueError('Unsupported sample gradient')
                row[6:9]=np.mean([ImageColor.getrgb(stop.get('stop-color','black')) for stop in stops],axis=0)/255
                row[12:15]=row[6:9]; row[15]=.5
                found.append((kind,row,points))
                imported_ids[id(row)] = node.get('id')
                return
            offsets=[float(stop.get('offset','0').removesuffix('%'))/
                     (100 if stop.get('offset','0').endswith('%') else 1) for stop in stops]
            if offsets!=[0.,1.]:
                raise ValueError('Unsupported sample gradient stops')
            row[6:9]=np.array(ImageColor.getrgb(stops[0].get('stop-color')))/255
            row[12:15]=np.array(ImageColor.getrgb(stops[-1].get('stop-color')))/255
            def number(key,default):
                value=node_gradient.get(key,default)
                return float(value.removesuffix('%'))/(100 if value.endswith('%') else 1)
            dx=number('x2','1')-number('x1','0'); dy=number('y2','0')-number('y1','0')
            row[16]=(math.atan2(dy,dx)/(2*math.pi))%1; row[15]=1.
        elif fill!='none':
            row[6:9]=np.array(ImageColor.getrgb(fill))/255
        found.append((kind,row,points))
        imported_ids[id(row)] = node.get('id')
    try:
        from src.iCCModules.imageCompositeConverterCanvas import _dimensions,_mapping
        canvas_w,canvas_h,view=_dimensions(root,width,height)
        mx,my,ox,oy=_mapping(root,canvas_w,canvas_h,view)
        visit(root,(mx,0.,0.,my,ox,oy))
        # Equal-sided input has three valid apexes. Choosing one by vertex
        # order can make a subsequent width/height edit detach a real contact.
        # Resolve it after all native parts are known, before binding objects.
        for kind,row,points in found:
            if kind!='triangle':
                continue
            segments=[]
            for other,other_row,other_points in found:
                if other_row is row or other=='text':
                    continue
                if other=='circle':
                    angles=np.linspace(0,2*math.pi,65)
                    outline=other_row[:2]*[width,height]+other_row[2]*width/2*np.column_stack((np.cos(angles),np.sin(angles)))
                    segments.extend(zip(outline[:-1],outline[1:]))
                elif other_points is not None:
                    vertices=np.asarray(other_points)
                    segments.extend(zip(vertices,np.roll(vertices,-1,axis=0)))
            apex=triangle_apex(points,segments)
            tip=points[apex];base=np.delete(points,apex,axis=0)
            direction=tip-base.mean(axis=0);center=(tip+base.mean(axis=0))/2
            row[:5]=[* (center/[width,height]),np.linalg.norm(direction)/width,
                     np.linalg.norm(base[0]-base[1])/height,math.atan2(direction[1],direction[0])/(2*math.pi)%1]
        values={}; imported={}
        # Bind parents, then their actual corner diagonals, then free lines.
        # Drawing order and SVG IDs cannot make a connector steal a diagonal.
        ordered = sorted(program['objects'],key=lambda o:0 if o['kind']!='line' else 1 if o.get('role')=='diagonal' else 2)
        def eligible(obj):
            candidates = [i for i,(kind,row,points) in enumerate(found)
                          if kind==obj['kind'] or obj['kind']=='rect' and kind=='square']
            if obj['kind']=='text':
                candidates=[i for i in candidates if found[i][2]==obj.get('label')]
            if obj.get('role')=='diagonal':
                from src.iCCModules.imageCompositeConverterSceneConstraints import is_parent_diagonal
                relation = next(r for r in program['relations'] if r['kind']=='diagonal' and r['objects'][1]==obj['id'])
                if relation['objects'][0] not in imported:
                    return []
                parent = dict(points=imported[relation['objects'][0]][2])
                candidates = [i for i in candidates if any(is_parent_diagonal(parent,p,relation['corners'])
                              for p in (found[i][2],found[i][2][::-1]))]
            return candidates

        def bind(obj,index):
            imported[obj['id']] = found.pop(index)
            values[obj['id']] = imported[obj['id']][1]

        # Bind usable identities before anonymous fallbacks can consume them.
        # Parents precede diagonals, whose eligibility needs the imported parent.
        for obj in ordered:
            if id_counts.get(obj['id'])==1:
                named=[i for i in eligible(obj) if imported_ids.get(id(found[i][1]))==obj['id']]
                if len(named)==1:
                    bind(obj,named[0])
        for obj in ordered:
            if obj['id'] in imported:
                continue
            candidates=eligible(obj)
            named=([i for i in candidates if imported_ids.get(id(found[i][1]))==obj['id']]
                   if id_counts.get(obj['id'])==1 else [])
            if len(named)==1:
                candidates=named
            if not candidates:
                return None
            bind(obj,candidates[0])
        if found:
            return None
        values=np.array([values[obj['id']] for obj in program['objects']])
        if not np.isfinite(values).all():
            return None
        for claim in program.get('paint_claims',[]):
            if claim['claim']=='equal_stroke':
                indices=[i for i,obj in enumerate(program['objects']) if obj['kind']==claim['kind']]
                values[indices,5]=np.median(values[indices,5])
        return values.ravel()
    except (ValueError,KeyError,TypeError,StopIteration):
        return None


def scene_program(description):
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import normalize_description
    from src.iCCModules.imageCompositeConverterRepresentation import description_object_limits
    normalized = normalize_description(description)
    from src.iCCModules.imageCompositeConverterSymmetricCircleLines import symmetric_circle_lines_spec
    symmetric = symmetric_circle_lines_spec(normalized)
    if symmetric:
        return dict(schema=VERSION, objects=[dict(id='circle_0',kind='circle'),
                    dict(id='line_0',kind='line'),dict(id='line_1',kind='line')],
                    relations=[],paint_claims=[],outline=False,no_gradient=True,
                    symmetric_circle_lines=symmetric)
    # A quoted label belongs to the declared circle, not to a replacement
    # circle-only model. Consume the complete supported sentence before the
    # unsupported-language check, preserving the original letter case.
    label_pattern = (r'\b(?:in der (?:kelle|kreisscheibe)|im kreis|im inneren des kreises|in den kreis) (?:ist|wird) (?:ein )?'
                     r'(?:der buchstabe )?["„]([A-Za-z0-9]+)["“] (?:hinein)?geschrieben[.]?')
    labels = re.findall(label_pattern, normalized, re.IGNORECASE)
    text = re.sub(label_pattern, '', normalized, flags=re.IGNORECASE).casefold()
    if len(labels) > 1 or re.search(r'["„“]', text):
        return None
    from src.iCCModules.imageCompositeConverterScopedPaint import scoped_paint_claims
    paint_claims, text = scoped_paint_claims(text)
    if any(c.get('white_stroke') for c in paint_claims):
        text = re.sub(r'\bmit weiss[enrms]* (?:rand|kontur)\b', '', text)
    # This is a bounded primitive language, not permission to ignore objects.
    unsupported = (r'\b(?:text|beschriftung|buchstabe\w*|schrift\w*|ziffer\w*|stern\w*|'
                   r'pfeil\w*|bogen\w*|spirale\w*|schraff\w*|sinus\w*|raute\w*|'
                   r'diagonale\w*|symmetr\w*|gestrichelt\w*|innerhalb|ausserhalb|außerhalb)\b')
    check = re.sub(r'\b(?:keine|ohne)\s+(?:schriftzeichen|text|beschriftung)\b', '', text)
    if re.search(unsupported, check):
        return None
    counts = description_object_limits(text)
    if not counts or set(counts)-set(KINDS) or not 1 <= sum(counts.values()) <= 10:
        return None
    # Motor contracts carry additional constraints; the existing dedicated path
    # still owns those. Free primitive search must not discard their claims.
    if 'motorgetrieben' in text:
        return None
    # Reject claims outside this compiler's implemented constraints. Existing
    # specialised models remain available through the ordinary profiles.
    if re.search(r'\b(?:parallel\w*|senkrecht\w*|vertikal\w*|horizontal\w*|waagerecht\w*|'
                 r'konzentr\w*|mittig|zentriert|berühr\w*|überlapp\w*|beschrift\w*|'
                 r'dunkelgrau\w*|hellgrau\w*|grau\w*|rot\w*|blau\w*|grün\w*|gelb\w*|'
                 r'schwarz\w*|weiss\w*|weiß\w*)\b', text):
        return None
    objects = []
    from src.iCCModules.imageCompositeConverterDescriptionScene import triangle_claims
    triangle_constraints, triangle_issues = triangle_claims(description,counts.get('triangle',0))
    if triangle_issues:
        return None
    for kind in KINDS:
        for i in range(counts.get(kind, 0)):
            objects.append(dict(id=f'{kind}_{i}', kind=kind,
                                **({key:triangle_constraints[i][key] for key in ('equilateral','isosceles')}
                                   if kind=='triangle' else {})))
    if labels:
        if counts.get('circle') != 1:
            return None
        objects.append(dict(id='label_0', kind='text', label=labels[0]))
    nouns=dict(circle=r'kreis\w*|kelle',ellipse=r'ellipse\w*',rect=r'rechteck\w*',
               square=r'quadrat\w*',triangle=r'dreieck\w*',line=r'linie\w*|gerade\w*|kelle')
    for section in re.finditer(r'\b(links|rechts|oben|unten)\s*:?\s+([^.]+)',text):
        for kind,pattern in nouns.items():
            if re.search(r'\b(?:'+pattern+r')\b',section[2]):
                for obj in objects:
                    if obj['kind']==kind and 'side' not in obj:
                        obj['side']=section[1]
    stem_direction = None
    match = re.search(r'\bgriff\s+(?:(?:nach|gegen)\s+)?(rechts|links|oben|unten)\b', text)
    if match:
        stem_direction = dict(rechts=0., unten=math.pi/2, links=math.pi, oben=-math.pi/2)[match[1]]
    relations = []
    if labels:
        relations.append(dict(kind='inside', objects=['circle_0','label_0']))
    circles = [o['id'] for o in objects if o['kind']=='circle']
    lines = [o['id'] for o in objects if o['kind']=='line']
    triangles = [o['id'] for o in objects if o['kind']=='triangle']
    if 'kelle' in text and len(circles)==len(lines)==1:
        relations.append(dict(kind='attached', objects=[circles[0], lines[0]], direction=stem_direction))
    if re.search(r'(?:gleich\w*|gemeinsam\w*)\s+(?:punkt|spitze)|berühr\w*[^.]*\b(?:punkt|spitze)', text):
        if len(triangles) in {2,3}:
            relations.extend(dict(kind='coincident', objects=[triangles[0],other], anchors=['apex','apex'])
                             for other in triangles[1:])
            if re.search(r'\bgriff\w*\b', text) and len(lines)==1:
                relations.append(dict(kind='coincident', objects=[lines[0],triangles[0]], anchors=['end','apex']))
        else:
            return None  # ambiguous referents cannot silently become constraints
    return dict(schema=VERSION, objects=objects, relations=relations,
                paint_claims=paint_claims,
                isosceles='gleichschenklig' in text,
                outline=bool(re.search(r'\b(?:ungefüllt|ohne füllung|nur umriss)\b', text)),
                no_gradient=bool(re.search(r'\b(?:ohne|kein\w*)\s+(?:farb)?verlauf\b',text)))


def geometry(program, parameters, width, height):
    """Interpret independently placed primitives; no raster is read here."""
    values = np.asarray(parameters, dtype=float).reshape(len(program['objects']), STRIDE)
    result = {}
    for obj, p in zip(program['objects'], values):
        cx,cy = p[:2]*[width,height]
        sx,sy = p[2:4]*[width,height]
        angle = p[4]*2*math.pi
        direction = np.array([math.cos(angle),math.sin(angle)])
        normal = np.array([-direction[1],direction[0]])
        center = np.array([cx,cy])
        kind=obj['kind']
        if kind=='circle':
            sx=sy=min(sx,sy)
        if kind=='square':
            sx=sy=min(sx,sy)
        if kind=='triangle':
            if obj.get('equilateral'):
                sy=2*sx/math.sqrt(3)
            # Apex, then the two base ends: always exactly isosceles.
            points=np.array([center+direction*sx/2,center-direction*sx/2+normal*sy/2,
                             center-direction*sx/2-normal*sy/2])
        elif kind=='rhombus':
            points=np.array([center+direction*sx/2,center+normal*sy/2,
                             center-direction*sx/2,center-normal*sy/2])
        elif kind=='line':
            points=np.array([center-direction*sx/2,center+direction*sx/2])
        else:
            points=np.array([center-direction*sx/2-normal*sy/2,center+direction*sx/2-normal*sy/2,
                             center+direction*sx/2+normal*sy/2,center-direction*sx/2+normal*sy/2])
        result[obj['id']]=dict(kind=kind,center=center,points=points,size=(sx,sy),
                              angle=angle,stroke=max(.35,p[5]*min(width,height)*.1),paint=p[6:])
    from src.iCCModules.imageCompositeConverterSceneConstraints import constrain_geometry
    constrain_geometry(program,result)
    # The chord endpoints depend on the final circle pose. Generic symmetry
    # projection must not detach them or replace the circle-centered mirror.
    if program.get('symmetric_circle_lines'):
        from src.iCCModules.imageCompositeConverterSymmetricCircleLines import constrain_circle_lines
        constrain_circle_lines(result,program['symmetric_circle_lines'])
    for relation in program.get('relations', []):
        if relation['kind'] == 'diagonal':
            parent, child = (result[key] for key in relation['objects'])
            child['points'] = parent['points'][relation['corners']].copy()
            child['center'] = child['points'].mean(axis=0)
            direction = child['points'][1]-child['points'][0]
            child['size'] = (float(np.linalg.norm(direction)), child['size'][1])
            child['angle'] = math.atan2(direction[1], direction[0])
    return result


def relation_error(program, shapes, width, height):
    error=0.
    left=[shapes[o['id']]['center'][0] for o in program['objects'] if o.get('side')=='links']
    right=[shapes[o['id']]['center'][0] for o in program['objects'] if o.get('side')=='rechts']
    if left and right:
        error+=max(0.,(max(left)-min(right))/width)**2
    upper=[shapes[o['id']]['center'][1] for o in program['objects'] if o.get('side')=='oben']
    lower=[shapes[o['id']]['center'][1] for o in program['objects'] if o.get('side')=='unten']
    if upper and lower:
        error+=max(0.,(max(upper)-min(lower))/height)**2
    for relation in program['relations']:
        a,b=(shapes[key] for key in relation['objects'])
        if relation['kind']=='inside':
            error+=float(np.square((a['center']-b['center'])/[width,height]).sum())
            error+=max(0.,np.linalg.norm(b['size'])/2-a['size'][0]*.48)**2/min(width,height)**2
        elif relation['kind']=='vertices_on_circle':
            distances = np.linalg.norm(b['points']-a['center'],axis=1)
            error += float(np.square((distances-a['size'][0]/2)/min(width,height)).sum())
        elif relation['kind']=='coincident':
            from src.iCCModules.imageCompositeConverterSceneConstraints import anchor
            pa=anchor(a,relation['anchors'][0]); pb=anchor(b,relation['anchors'][1])
            error+=float(np.square((pa-pb)/[width,height]).sum())
        elif relation['kind']=='diagonal':
            error+=float(np.square((a['points'][relation['corners']]-b['points'])/[width,height]).sum())
        elif relation['kind']=='axial':
            direction=b['points'][1]-b['points'][0]
            offset=a['center']-b['points'][0]
            distance=abs(offset[0]*direction[1]-offset[1]*direction[0])/max(np.linalg.norm(direction),1e-12)
            error+=(distance/min(width,height))**2
        else:
            start=a['center']
            end=b['points'][0]
            radius=a['size'][0]/2
            error+=float(((np.linalg.norm(end-start)-radius)/min(width,height))**2)
            if relation['direction'] is not None:
                desired=np.array([math.cos(relation['direction']),math.sin(relation['direction'])])
                error+=float(np.square((end-start-radius*desired)/[width,height]).sum())
                unit=(b['points'][1]-end)/max(1e-8,np.linalg.norm(b['points'][1]-end))
                error+=float(np.square(unit-desired).sum())*.05
    return float(error)


def program_svg(program, parameters, width, height, background=(255,255,255)):
    from src.iCCModules.imageCompositeConverterScopedPaint import constrain_parameters
    parameters=constrain_parameters(program,parameters)
    shapes=geometry(program,parameters,width,height)
    defs,parts=[],[]
    def color(rgb):
        return '#'+''.join(f'{int(c):02x}' for c in np.clip(np.rint(np.asarray(rgb)*255),0,255))
    # Filled parents must be painted before their declared interior glyphs,
    # even when exploration permutes the object list.
    ordered = list(program['objects'])
    interior = [r['objects'] for r in program.get('relations', [])
                if r['kind'] in {'inside','vertices_on_circle'}]
    for _ in ordered:
        moved = False
        for parent,child in interior:
            pi = next((i for i,o in enumerate(ordered) if o['id']==parent),None)
            ci = next((i for i,o in enumerate(ordered) if o['id']==child),None)
            if pi is not None and ci is not None and pi>ci:
                ordered.insert(ci, ordered.pop(pi))
                moved = True
        if not moved:
            break
    else:
        if interior:
            raise ValueError('cyclic_interior_layers')
    for obj in ordered:
        s=shapes[obj['id']]
        paint=s['paint']
        fill=color(paint[:3])
        if paint[9]<.15:
            fill='none'
        elif not program['no_gradient'] and paint[9]>.65:
            gradient=obj['id']+'_paint'
            dx,dy=math.cos(paint[10]*2*math.pi),math.sin(paint[10]*2*math.pi)
            extent=(abs(dx)+abs(dy))/2
            defs.append(f'<linearGradient id="{gradient}" x1="{.5-dx*extent:.6f}" y1="{.5-dy*extent:.6f}" '
                        f'x2="{.5+dx*extent:.6f}" y2="{.5+dy*extent:.6f}">'
                        f'<stop offset="0" stop-color="{fill}"/><stop offset="1" stop-color="{color(paint[6:9])}"/></linearGradient>')
            fill=f'url(#{gradient})'
        attrs=f'id="{obj["id"]}" fill="{fill}" stroke="{color(paint[3:6])}" stroke-width="{s["stroke"]:.5f}" stroke-linejoin="round"'
        cx,cy=s['center']; sx,sy=s['size']; angle=math.degrees(s['angle'])
        if s['kind']=='text':
            # Native text stays upright. A measured font width gives independent
            # width/height parameters without relying on SVG textLength support.
            from src.iCCModules.imageCompositeConverterTextGeometry import native_font
            from xml.sax.saxutils import escape
            label=escape(obj['label'])
            family = obj.get('font_family', 'Arial')
            weight = int(obj.get('font_weight', 700))
            natural=native_font(family,weight).text_length(obj['label'],fontsize=sy)
            part=(f'<text id="{obj["id"]}" x="0" y="0" text-anchor="middle" '
                  f'font-family="{family}" font-weight="{weight}" text-decoration="{obj.get("text_decoration", "none")}" font-size="{sy:.5f}" fill="{color(paint[:3])}" '
                  f'transform="translate({cx:.5f} {cy+sy*.35:.5f}) scale({sx/max(natural,1e-8):.7f} 1)">{label}</text>')
        elif s['kind']=='circle':
            part=f'<circle cx="{cx:.5f}" cy="{cy:.5f}" r="{sx/2:.5f}" {attrs}/>'
        elif s['kind']=='ellipse':
            part=f'<ellipse cx="{cx:.5f}" cy="{cy:.5f}" rx="{sx/2:.5f}" ry="{sy/2:.5f}" transform="rotate({angle:.5f} {cx:.5f} {cy:.5f})" {attrs}/>'
        elif s['kind'] in {'rect','square'}:
            part=f'<rect x="{cx-sx/2:.5f}" y="{cy-sy/2:.5f}" width="{sx:.5f}" height="{sy:.5f}" transform="rotate({angle:.5f} {cx:.5f} {cy:.5f})" {attrs}/>'
        elif s['kind']=='line':
            (x1,y1),(x2,y2)=s['points']
            if program.get('symmetric_circle_lines', {}).get('paint_contract'):
                circle = next(shape for shape in shapes.values() if shape['kind']=='circle')
                if not any('id="chord_interior"' in definition for definition in defs):
                    x,y = circle['center']; radius = circle['size'][0]/2-circle['stroke']/2
                    defs.append(f'<clipPath id="chord_interior"><circle cx="{x:.5f}" cy="{y:.5f}" r="{radius:.5f}"/></clipPath>')
                attrs += ' clip-path="url(#chord_interior)"'
            part=f'<line x1="{x1:.5f}" y1="{y1:.5f}" x2="{x2:.5f}" y2="{y2:.5f}" {attrs}/>'
        else:
            points=' '.join(f'{x:.5f},{y:.5f}' for x,y in s['points'])
            part=f'<polygon points="{points}" {attrs}/>'
        parts.append(part)
    bg='#'+''.join(f'{int(c):02x}' for c in background)
    definitions = '<defs>'+''.join(defs)+'</defs>' if defs else ''
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" data-primitive-scene="1">'
            f'{definitions}<rect width="{width}" height="{height}" fill="{bg}" data-role="background"/>'
            +''.join(parts)+'</svg>')


def validate_program_svg(svg, program, tolerance=.01):
    """Recheck relationships on actual exported points, including template edits."""
    root=ET.fromstring(svg)
    if program.get('symmetric_circle_lines'):
        from src.iCCModules.imageCompositeConverterSymmetricCircleLines import validate_symmetric_circle_lines
        validate_symmetric_circle_lines(svg,program['symmetric_circle_lines'])
    from src.iCCModules.imageCompositeConverterScopedPaint import validate_scoped_paint
    validate_scoped_paint(svg,program.get('paint_claims'))
    if program.get('description_scene'):
        from src.iCCModules.imageCompositeConverterDescriptionScene import validate_scene_relations
        validate_scene_relations(svg, program['description_scene'], tolerance)
        # The native checker already validates every relation without trusting
        # producer IDs and understands cardinal/nearest endpoint anchors too.
        return
    # Export uses native primitives in source coordinates. A later common
    # transform is handled by the representation parser's matrix helpers.
    from src.iCCModules.imageCompositeConverterArrowAssertions import _compose, _transform
    shapes={}
    def visit(node,parent=(1.,0.,0.,1.,0.,0.)):
        matrix=_compose(parent,_transform(node.get('transform','')))
        a,b,c,d,tx,ty=matrix
        def mapped(points):
            return np.asarray(points)@np.array([[a,b],[c,d]])+np.array([tx,ty])
        identifier=node.get('id')
        kind=node.tag.rsplit('}',1)[-1]
        if identifier:
            if kind=='text':
                size=float(node.get('font-size','0').removesuffix('px'))
                import fitz
                label=''.join(node.itertext())
                width=fitz.Font('hebo').text_length(label,fontsize=size)
                shapes[identifier]=dict(center=mapped([[0,-size*.35]])[0],label=label,
                    size=np.array([width*math.hypot(a,b),size*math.hypot(c,d)]))
            elif kind=='circle':
                shapes[identifier]=dict(center=mapped([[float(node.get('cx')),float(node.get('cy'))]])[0],
                                        radius=float(node.get('r'))*math.hypot(a,b))
            elif kind=='line':
                shapes[identifier]=dict(points=mapped([[float(node.get('x1')),float(node.get('y1'))],
                                                      [float(node.get('x2')),float(node.get('y2'))]]))
            elif kind=='polygon':
                points=np.array([float(x) for x in re.findall(r'-?\d+(?:\.\d+)?',node.get('points',''))]).reshape(-1,2)
                shapes[identifier]=dict(points=mapped(points))
        for child in node:
            visit(child,matrix)
    visit(root)
    for shape in shapes.values():
        if 'center' not in shape:
            shape['center']=shape['points'].mean(axis=0)
    left=[shapes[o['id']]['center'][0] for o in program['objects'] if o.get('side')=='links' and o['id'] in shapes]
    right=[shapes[o['id']]['center'][0] for o in program['objects'] if o.get('side')=='rechts' and o['id'] in shapes]
    if left and right and max(left)>=min(right):
        raise ValueError('primitive_relation:wrong_left_right_order')
    upper=[shapes[o['id']]['center'][1] for o in program['objects'] if o.get('side')=='oben' and o['id'] in shapes]
    lower=[shapes[o['id']]['center'][1] for o in program['objects'] if o.get('side')=='unten' and o['id'] in shapes]
    if upper and lower and max(upper)>=min(lower):
        raise ValueError('primitive_relation:wrong_top_bottom_order')
    for rel in program['relations']:
        if any(key not in shapes for key in rel['objects']):
            raise ValueError('primitive_relation:missing_objects')
        a,b=(shapes[key] for key in rel['objects'])
        if rel['kind']=='inside':
            expected=next(o['label'] for o in program['objects'] if o['id']==rel['objects'][1])
            if b.get('label')!=expected or np.linalg.norm(b['center']-a['center'])+np.linalg.norm(b['size'])/2>a['radius']+tolerance:
                raise ValueError('primitive_relation:label_outside_circle')
        elif rel['kind']=='coincident':
            pa=a['points'][1 if rel['anchors'][0]=='end' else 0]
            pb=b['points'][1 if rel['anchors'][1]=='end' else 0]
            if np.linalg.norm(pa-pb)>tolerance:
                raise ValueError('primitive_relation:disconnected_endpoints')
        else:
            start,end=b['points']
            if abs(np.linalg.norm(start-a['center'])-a['radius'])>tolerance:
                raise ValueError('primitive_relation:detached_handle')
            if rel['direction'] is not None:
                direction=np.array([math.cos(rel['direction']),math.sin(rel['direction'])])
                if (np.linalg.norm(start-a['center']-a['radius']*direction)>tolerance
                        or np.linalg.norm((end-start)-np.linalg.norm(end-start)*direction)>tolerance):
                    raise ValueError('primitive_relation:wrong_handle_direction')
