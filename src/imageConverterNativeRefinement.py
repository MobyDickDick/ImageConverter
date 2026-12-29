"""Pixel-sized, coupled edits of native gradients, borders and straight bands.

These are proposals only. Callers retain their raster, inventory and topology
gates; no catalogue identity or reconstruction of an unrelated motif is used.
"""
from collections import defaultdict
import math
import re
import time
from xml.etree import ElementTree as ET

import numpy as np


def _matrix(value):
    from src.iCCModules.imageCompositeConverterArrowAssertions import _transform
    a,b,c,d,e,f = _transform(value)
    return np.array([[a,c,e],[b,d,f],[0.,0.,1.]])


def _number(value):
    value = str(value).strip()
    result = float(value.removesuffix('%'))/(100 if value.endswith('%') else 1)
    if not math.isfinite(result):
        raise ValueError('nonfinite native parameter')
    return result


def _paint(nodes, attribute, delta):
    from PIL import ImageColor
    for node, value in nodes:
        rgb = ImageColor.getrgb(value)
        if len(rgb) != 3:
            raise ValueError('unsupported native color')
        node.set(attribute, '#'+''.join(f'{max(0,min(255,round(v+delta*8))):02x}' for v in rgb))


def _clip_band(points, delta, operation):
    """Move the two long half-planes, retaining every original end-cut plane."""
    edges = np.roll(points,-1,axis=0)-points
    lengths = np.linalg.norm(edges,axis=1)
    longest = set(np.argsort(lengths)[-2:])
    following = np.roll(points,-1,axis=0)
    orientation = np.sign((points[:,0]*following[:,1]-points[:,1]*following[:,0]).sum())
    normals = orientation*np.column_stack((-edges[:,1],edges[:,0]))/lengths[:,None]
    center = points.mean(axis=0)
    reference = normals[min(longest)]
    margin = max(float(np.ptp(points,axis=0).max())*4, abs(delta)*4, 1.)
    lo,hi = points.min(axis=0)-margin,points.max(axis=0)+margin
    polygon = np.array([[lo[0],lo[1]],[hi[0],lo[1]],[hi[0],hi[1]],[lo[0],hi[1]]])
    for i,(normal,anchor) in enumerate(zip(normals,points)):
        bound = float(normal@anchor)
        if i in longest:
            if operation == 'band_width':
                bound -= delta/2
            elif operation == 'band_shift':
                bound += float(normal@reference)*delta
            else:
                angle = delta/max(lengths)
                rotation = np.array([[math.cos(angle),-math.sin(angle)],
                                     [math.sin(angle),math.cos(angle)]])
                normal = rotation@normal
                bound = float(normal@center)+float(normals[i]@(anchor-center))
        clipped = []
        for a,b in zip(polygon,np.roll(polygon,-1,axis=0)):
            da,db = float(normal@a-bound),float(normal@b-bound)
            if da >= -1e-9:
                clipped.append(a)
            if (da >= 0) != (db >= 0):
                clipped.append(a+(b-a)*da/(da-db))
        # A vertex exactly on a clip plane can be emitted twice. Keep the
        # resulting contour usable as a native strip on the next descent step.
        unique = []
        for point in clipped:
            if not unique or np.linalg.norm(point-unique[-1]) > 1e-8:
                unique.append(point)
        if len(unique)>1 and np.linalg.norm(unique[0]-unique[-1]) <= 1e-8:
            unique.pop()
        polygon = np.asarray(unique)
        if len(polygon) < 3:
            raise ValueError('collapsed native band')
    return polygon


def _actions(svg, width, height):
    from src.iCCModules.imageCompositeConverterCanvas import _dimensions, _mapping
    from src.iCCModules.imageCompositeConverterRepresentation import EXCLUDED, path_points, straight_strip
    from src.iCCModules.imageCompositeConverterSvgStyles import inline_simple_svg_styles
    root = ET.fromstring(inline_simple_svg_styles(svg))
    w,h,view = _dimensions(root,width,height)
    sx,sy,ox,oy = _mapping(root,w,h,view)
    viewport = np.array([[sx,0,ox],[0,sy,oy],[0,0,1.]])
    records = []
    def visit(node,parent,paint,opacity=1.):
        tag = node.tag.rsplit('}',1)[-1]
        if (tag in EXCLUDED or node.get('display') == 'none'
                or node.get('data-svg-component') is not None):
            return
        opacity *= _number(node.get('opacity','1'))
        if opacity <= 0:
            return
        paint = dict(paint)
        for key in ('fill','stroke','stroke-width','visibility','marker-start','marker-mid','marker-end'):
            if node.get(key,'inherit') != 'inherit':
                paint[key] = node.get(key)
        full = parent@_matrix(node.get('transform',''))
        if paint.get('visibility') not in {'hidden','collapse'}:
            if tag == 'rect':
                x,y,rw,rh = (float(node.get(k,'0')) for k in ('x','y','width','height'))
                points = np.array([[x,y],[x+rw,y],[x+rw,y+rh],[x,y+rh]])
                if min(rw,rh) > 0:
                    records.append((node,full,paint,points,True))
            elif tag in {'path','polygon'}:
                paths = path_points(node)
                if len(paths) == 1 and paths[0][1]:
                    records.append((node,full,paint,paths[0][0],False))
        for child in node:
            visit(child,full,paint,opacity)
    visit(root,viewport,dict(fill='black',stroke='none',**{'stroke-width':'1'}))
    families = defaultdict(list)
    frames = []
    gradients = {node.get('id'):node for node in root.iter()
                 if node.tag.rsplit('}',1)[-1] == 'linearGradient' and node.get('id')}
    used = {}
    for node,full,paint,local,is_rect in records:
        points = local@full[:2,:2].T+full[:2,2]
        if not np.isfinite(points).all() or abs(np.linalg.det(full)) < 1e-12:
            continue
        match = re.fullmatch(r'url\(\s*[\"\']?#([^\s\"\')]+)[\"\']?\s*\)',paint['fill'])
        if match and match[1] in gradients:
            gradient = gradients[match[1]]
            # Linked gradients may inherit their stop list and axis attributes.
            chain,seen = [],set()
            while gradient is not None and gradient not in seen:
                seen.add(gradient);chain.append(gradient)
                link = gradient.get('href',gradient.get('{http://www.w3.org/1999/xlink}href',''))
                gradient = gradients.get(link.removeprefix('#'))
            attrs = {}
            for item in reversed(chain):
                attrs.update(item.attrib)
            owner = next((g for g in chain if any(n.tag.rsplit('}',1)[-1]=='stop' for n in g)),None)
            if owner is not None:
                bbox = np.ptp(local,axis=0)
                user = attrs.get('gradientUnits') == 'userSpaceOnUse'
                def coordinate(key,default,axis):
                    value = attrs.get(key,default)
                    return _number(value)*(view[axis+2] if user and value.endswith('%') else 1)
                axis = np.array([coordinate('x2','100%',0)-coordinate('x1','0%',0),
                                 coordinate('y2','0%',1)-coordinate('y1','0%',1)])
                mapping = full@ (np.eye(3) if user else np.diag([*bbox,1.]))
                extent = np.linalg.norm((mapping@_matrix(attrs.get('gradientTransform','')))[:2,:2]@axis)
                if extent > 1e-6:
                    used[owner] = max(used.get(owner,0.),float(extent))
        if is_rect and paint['stroke'] not in {'none','transparent'}:
            # A backing and its separately layered foreground border form one
            # frame. Change their geometry/width/paint together in display units.
            ordered = points[np.lexsort((points[:,1],points[:,0]))]
            # Couple a filled backing only with its coincident outline. Two
            # overlapping panels are independent objects, even when close.
            outline = paint['fill'] in {'none','transparent'}
            lengths = np.linalg.norm(np.roll(points,-1,axis=0)-points,axis=1)
            tolerance = min(1.01,float(min(lengths))*.025)
            def same_frame(group):
                if len(group)!=1 or (group[0][2]['fill'] in {'none','transparent'}) == outline:
                    return False
                other = group[0][0]
                if any(node.get(key,'0')!=other.get(key,'0') for key in ('rx','ry')):
                    return False
                return np.max(abs(group[0][4]-ordered)) <= tolerance
            group = next((g for g in frames if same_frame(g)),None)
            if group is None:
                group = [];frames.append(group)
            group.append((node,full,paint,local,ordered))
        if (not is_rect and paint['fill'] not in {'none','transparent'} and not match
                and paint['stroke'] in {'none','transparent'}
                and all(paint.get(key,'none')=='none' for key in ('marker-start','marker-mid','marker-end'))
                and len(points) >= 4 and straight_strip(points)):
            lengths = np.linalg.norm(np.roll(points,-1,axis=0)-points,axis=1)
            if max(lengths) < 3*min(lengths):
                continue
            for operation in ('band_width','band_shift','band_tilt'):
                def edit(delta,node=node,full=full,points=points,operation=operation):
                    changed = _clip_band(points,delta,operation)
                    local = np.column_stack((changed,np.ones(len(changed))))@np.linalg.inv(full).T
                    values = ' '.join(f'{x:.12g},{y:.12g}' for x,y in local[:,:2])
                    if node.tag.rsplit('}',1)[-1] == 'path':
                        node.set('d','M '+' L '.join(values.split())+' Z')
                    else:
                        node.set('points',values)
                families['band'].append((operation,edit))
            families['band'].append(('band_paint',lambda delta,n=node,p=paint: _paint([(n,p['fill'])],'fill',delta)))
    for gradient,extent in used.items():
        stops = [n for n in gradient if n.tag.rsplit('}',1)[-1]=='stop']
        offsets = [_number(n.get('offset','0')) for n in stops]
        if any(a>b for a,b in zip(offsets,offsets[1:])) or not all(0<=v<=1 for v in offsets):
            continue
        # Adjacent equal-colour stops delimit a plateau: translate both ends
        # together, preserving its width instead of accidentally flattening it.
        groups = []
        for i,stop in enumerate(stops):
            if groups and all(stops[groups[-1][-1]].get(key,default)==stop.get(key,default)
                              for key,default in (('stop-color','black'),('stop-opacity','1'))):
                groups[-1].append(i)
            else:
                groups.append([i])
        for indices in groups:
            def color(delta,indices=indices,stops=stops):
                _paint([(stops[i],stops[i].get('stop-color','black')) for i in indices],'stop-color',delta)
            families['gradient'].append(('gradient_paint',color))
            if 0 in indices or len(stops)-1 in indices:
                continue
            def offset(delta,indices=indices,stops=stops,offsets=offsets,extent=extent):
                shift = delta/extent
                lo,hi = indices[0],indices[-1]
                if offsets[lo]+shift < offsets[lo-1] or offsets[hi]+shift > offsets[hi+1]:
                    raise ValueError('crossing gradient stops')
                for i in indices:
                    stops[i].set('offset',f'{offsets[i]+shift:.12g}')
            families['gradient'].append(('gradient_offset',offset))
            if len(indices)>1 and offsets[indices[-1]]>offsets[indices[0]]:
                def plateau_width(delta,indices=indices,stops=stops,offsets=offsets,extent=extent):
                    lo,hi = indices[0],indices[-1]
                    center = (offsets[lo]+offsets[hi])/2
                    span = offsets[hi]-offsets[lo]
                    factor = 1+delta/(extent*span)
                    values = [center+(offsets[i]-center)*factor for i in indices]
                    if factor<=0 or values[0]<offsets[lo-1] or values[-1]>offsets[hi+1]:
                        raise ValueError('crossing gradient plateau')
                    for i,value in zip(indices,values):
                        stops[i].set('offset',f'{value:.12g}')
                families['gradient'].append(('gradient_plateau_width',plateau_width))
    for group in frames:
        for operation in ('frame_width','frame_inset_x','frame_inset_y','frame_shift_x','frame_shift_y','frame_paint'):
            def edit(delta,group=group,operation=operation):
                for node,full,paint,local,_ in group:
                    if operation == 'frame_paint':
                        _paint([(node,paint['stroke'])],'stroke',delta)
                    elif operation == 'frame_width':
                        # With anisotropic transforms there is no single stroke
                        # pixel scale. Bound the largest visible width change.
                        scale = float(np.linalg.svd(full[:2,:2],compute_uv=False).max())
                        if node.get('vector-effect') == 'non-scaling-stroke':
                            scale = 1.
                        value = float(paint['stroke-width'])+delta/scale
                        if value <= 0:
                            raise ValueError('collapsed frame stroke')
                        node.set('stroke-width',f'{value:.12g}')
                    else:
                        reference_axis = int(operation.endswith('y'))
                        reference = group[0][1][:2,reference_axis]
                        reference = reference/np.linalg.norm(reference)
                        if 'shift' in operation:
                            # Reflected/rotated copies need the same displayed
                            # displacement, not the same signed local x/y edit.
                            local_delta = np.linalg.solve(full[:2,:2],reference*delta)
                            for key,shift in zip(('x','y'),local_delta):
                                node.set(key,f'{float(node.get(key,"0"))+shift:.12g}')
                            continue
                        axes = full[:2,:2]/np.linalg.norm(full[:2,:2],axis=0)
                        alignment = abs(axes.T@reference)
                        axis = int(np.argmax(alignment))
                        if alignment[axis] < 1-1e-6:
                            raise ValueError('incompatible frame axes')
                        shift = delta/np.linalg.norm(full[:2,axis])
                        key,size = ('x','width') if axis == 0 else ('y','height')
                        node.set(key,f'{float(node.get(key,"0"))+shift:.12g}')
                        if 'inset' in operation:
                            value = float(node.get(size,'0'))-2*shift
                            if value <= 0:
                                raise ValueError('collapsed frame')
                            node.set(size,f'{value:.12g}')
            families['frame'].append((operation,edit))
    # Interleave families so a many-stop gradient cannot starve the frame/band.
    actions = []
    for i in range(max(map(len,families.values()),default=0)):
        for family in ('gradient','frame','band'):
            if i < len(families[family]):
                actions.append(families[family][i])
    return root,actions


def native_refinement(svg,width,height,turn):
    """One deterministic signed proposal; every quantity uses display pixels."""
    try:
        root,actions = _actions(svg,width,height)
        if not actions:
            return None
        action = (turn//2)%len(actions)
        step = (1.,.5,.25,.125)[min(turn//(2*len(actions)),3)]
        name,edit = actions[action]
        edit(step*(-1 if turn%2 == 0 else 1))
        return ET.tostring(root,encoding='unicode'),dict(operator=name,action=action,actions=len(actions))
    except (ValueError,TypeError,OverflowError,np.linalg.LinAlgError):
        return None


def native_refinement_available(svg,width,height):
    """Do not reserve a search phase for motifs without supported parameters."""
    try:
        return bool(_actions(svg,width,height)[1])
    except (ValueError,TypeError,OverflowError,np.linalg.LinAlgError):
        return False


def native_refinement_priority(svg,width,height):
    """Use idle local-fit allowance for gradient/frame/band constructions.

    Circle/triangle/curve/text fitters cannot fit this combination. Do not
    change the schedule of mixed scenes requiring those existing fitters.
    Classification depends on the actual SVG, never the catalogue filename.
    """
    from src.iCCModules.imageCompositeConverterRepresentation import EXCLUDED, path_points, straight_strip
    try:
        root,actions = _actions(svg,width,height)
        names = {name for name,_ in actions}
        if not {'gradient_paint','frame_width','band_width'} <= names:
            return False
        def supported(node,inherited=None):
            tag = node.tag.rsplit('}',1)[-1]
            if tag in EXCLUDED or node.get('display')=='none' or _number(node.get('opacity','1'))<=0:
                return True
            if node.get('data-svg-component') is not None:
                return False
            paint = dict(inherited or {'stroke':'none','marker-start':'none','marker-mid':'none','marker-end':'none'})
            for key in paint:
                if node.get(key,'inherit')!='inherit':
                    paint[key] = node.get(key)
            if tag in {'path','polygon'}:
                paths = path_points(node)
                if (len(paths)!=1 or not paths[0][1] or len(paths[0][0])<4
                        or not straight_strip(paths[0][0]) or paint['stroke'] not in {'none','transparent'}
                        or any(paint[key]!='none' for key in ('marker-start','marker-mid','marker-end'))):
                    return False
            elif tag not in {'svg','g','rect','line','title','desc','style'}:
                return False
            return all(supported(child,paint) for child in node)
        return supported(root)
    except (ValueError,TypeError,OverflowError,np.linalg.LinAlgError):
        return False


def _action_families(actions):
    families = {name:[] for name in ('gradient','frame','band')}
    for name,edit in actions:
        families[name.split('_',1)[0]].append((name,edit))
    # Geometry must get a chance before numerous independent paint values.
    priority = {'gradient_offset':0,'gradient_plateau_width':1,'gradient_paint':2}
    families['gradient'].sort(key=lambda item:priority.get(item[0],3))
    return {name:items for name,items in families.items() if items}


def fit_native_template(svg,width,height,consider,*,deadline,session,initial_loss=None,bounded_evaluations=False,
                        prepare_evaluation=None):
    """Time-accounted coordinate descent with independent family cursors.

    Each present family gets the same allowance. Offer one valid proposal from
    each before revisiting one; thereafter prefer the least time-consuming
    family so cheap work can catch up. The production callback supervises an
    isolated evaluator and receives the minimum of request, family and phase
    deadlines. Plain callbacks remain available for non-rendering callers.
    """
    report = dict(proposals=0,accepted=0,operators={},families={},
                  startup=dict(status='not_started',allocated_seconds=0.,elapsed_seconds=0.,starts=0,released_seconds=0.))
    if time.monotonic() >= deadline or session.reason():
        return report
    try:
        _,actions = _actions(svg,width,height)
        families = _action_families(actions)
    except (ValueError,TypeError,OverflowError,np.linalg.LinAlgError):
        return report
    if not families:
        return report
    # The worker already has rendered/validated pixels for its frontier. Avoid
    # spending the first family shares on an unassigned duplicate baseline.
    if bounded_evaluations and initial_loss is None:
        raise ValueError('Bounded evaluation requires a measured initial loss')
    best = consider(svg) if initial_loss is None else initial_loss
    if isinstance(best,dict):
        svg,best = best.get('svg',svg),best.get('loss')
    if best is None or not math.isfinite(best):
        return report
    remaining_phase = max(0.,deadline-time.monotonic())
    # Reserve startup time until readiness. Then credit every unused second
    # back to the families; a later recovery debits only its actual shared cost.
    startup_allowance = min(10.,remaining_phase*.5) if prepare_evaluation is not None else 0.
    startup = dict(allocated_seconds=startup_allowance,elapsed_seconds=0.,starts=0,
                   status='not_needed',released_seconds=0.)
    reserve_released = False
    allowance = (remaining_phase-startup_allowance)/len(families)
    stats = {name:dict(attempts=0,proposals=0,accepted=0,invalid=0,timeouts=0,errors=0,
                      elapsed_seconds=0.,allocated_seconds=allowance)
             for name in families}
    limits = {name:8*len(items) for name,items in families.items()}
    unavailable = set()
    operators = defaultdict(int)
    while time.monotonic()<deadline and not session.reason():
        pending = [name for name,s in stats.items() if name not in unavailable
                   and s['attempts']<limits[name] and s['elapsed_seconds']<allowance]
        if not pending:
            break
        if prepare_evaluation is not None:
            began = time.monotonic()
            setup_deadline = min(deadline,began+max(0.,startup_allowance-startup['elapsed_seconds']),
                                 began+max(0.,deadline-began)*.5)
            try:
                prepared = prepare_evaluation(deadline=setup_deadline)
            except TimeoutError:
                prepared = dict(status='deadline',started=True)
            startup['elapsed_seconds'] += max(0.,time.monotonic()-began)
            startup['starts'] += int(prepared.get('started',True))
            startup['status'] = prepared.get('status','error')
            if startup['status']=='ready':
                reserve_released = True
            if reserve_released:
                # Recompute from the original phase total. Adding a refund on
                # each readiness check would credit the same time repeatedly.
                allowance = max(0.,remaining_phase-startup['elapsed_seconds'])/len(families)
                startup['released_seconds'] = max(0.,startup_allowance-startup['elapsed_seconds'])
                for region in stats.values():
                    region['allocated_seconds'] = allowance
            if startup['status']!='ready':
                # No repeated two-second cold starts masquerading as proposal
                # evaluations. Report initialization/recovery failure once.
                break
            # A recovery may have reduced a region's remaining entitlement.
            pending = [name for name,s in stats.items() if name not in unavailable
                       and s['attempts']<limits[name] and s['elapsed_seconds']<allowance]
            if not pending:
                break
        family = min(pending,key=lambda name:(stats[name]['proposals']>0,stats[name]['elapsed_seconds']))
        current = stats[family]
        started = time.monotonic()
        turn = current['attempts']
        current['attempts'] += 1
        try:
            root,actions = _actions(svg,width,height)
            items = _action_families(actions).get(family,[])
            if not items:
                unavailable.add(family)
                current['elapsed_seconds'] += max(0.,time.monotonic()-started)
                continue
            name,edit = items[(turn//2)%len(items)]
            step = (1.,.5,.25,.125)[min(turn//(2*len(items)),3)]
            edit(step*(-1 if turn%2==0 else 1))
            candidate = ET.tostring(root,encoding='unicode')
        except (ValueError,TypeError,OverflowError,np.linalg.LinAlgError):
            current['invalid'] += 1
            current['elapsed_seconds'] += max(0.,time.monotonic()-started)
            continue
        if time.monotonic()>=deadline or time.monotonic()-started+current['elapsed_seconds']>=allowance:
            # Discovery/editing consumes the same family's allowance as render
            # and validation; do not start an evaluation after it is spent.
            current['elapsed_seconds'] += max(0.,time.monotonic()-started)
            continue
        current['proposals'] += 1
        operators[name] += 1
        remaining = allowance-current['elapsed_seconds']-(time.monotonic()-started)
        request_deadline = min(deadline,time.monotonic()+remaining,time.monotonic()+2.)
        try:
            result = (consider(candidate,deadline=request_deadline) if bounded_evaluations
                      else consider(candidate))
        except TimeoutError:
            result = dict(status='deadline',loss=None)
        if bounded_evaluations and time.monotonic()>=request_deadline:
            result = dict(status='deadline',loss=None)
        if isinstance(result,dict):
            status = result.get('status','ok')
            if status=='deadline':
                current['timeouts'] += 1
            elif status=='error':
                current['errors'] += 1
            elif status=='invalid':
                current['invalid'] += 1
            loss = result.get('loss') if status=='ok' else None
            candidate = result.get('svg',candidate)
        else:
            loss = result
        if loss is not None and math.isfinite(loss) and loss < best-1e-12:
            best,svg = loss,candidate
            current['accepted'] += 1
        current['elapsed_seconds'] += max(0.,time.monotonic()-started)
    return dict(proposals=sum(s['proposals'] for s in stats.values()),
                accepted=sum(s['accepted'] for s in stats.values()),
                operators=dict(operators),families=stats,startup=startup)
