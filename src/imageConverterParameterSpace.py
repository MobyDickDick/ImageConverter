"""Native search coordinates and observations; no catalogue or source image IDs."""
import math
import json

import numpy as np

from src.iCCModules.imageCompositeConverterSceneProgram import STRIDE

NAMES = ('x','y','width','height','angle','stroke_width','fill_r','fill_g','fill_b',
         'stroke_r','stroke_g','stroke_b','stop_r','stop_g','stop_b','fill_mode','gradient_angle')
STEPS = (.04,.006,.0005,.015,.002,.000125)


def local_history(histories,incumbent,turn,rng):
    """Reserve refinement for the incumbent, retain other historical basins."""
    key = json.dumps(incumbent[0],sort_keys=True) if incumbent is not None else None
    if key in histories:
        return (*histories[key],True)
    entries = list(histories.values())
    weights = np.array([history.total_weight/len(history) for program,history in entries])
    program,history = entries[int(rng.choice(len(entries),p=weights/weights.sum()))]
    return program,history,False


def active_fields(program, grayscale):
    """Exclude derived geometry, retain independent paint and gradient channels."""
    result = []
    from src.iCCModules.imageCompositeConverterPrimitivePaint import paint_object_ordinal
    ordinals = {}
    for obj in program['objects']:
        kind = obj['kind']
        fallback = ordinals.get(kind, 0)
        ordinal = paint_object_ordinal(obj,fallback,program)
        ordinals[kind] = fallback+1
        if kind=='text':
            fields = [0,1,2,3,6]
        elif obj.get('owner') or obj.get('role')=='diagonal':
            fields = [5,9]
        elif kind=='line':
            fields = [0,1,2,4,5,9]
        else:
            fields = [0,1,2,3,4,5,6,9,12,15,16]
            if kind in {'circle','square'} or obj.get('equilateral'):
                fields.remove(3)
            if kind=='circle':
                fields.remove(4)
        fixed_direction = any(r['kind']=='attached' and r.get('direction') is not None
                              and r['objects'][1]==obj['id'] for r in program.get('relations',[]))
        if ('orientation' in obj or 'tip_direction' in obj or fixed_direction) and 4 in fields:
            fields.remove(4)
        paint = [c for c in program.get('paint_claims', [])
                 if c['kind']==kind and c['claim']=='primitive_paint' and ordinal in c['indices']]
        if any(c['fill']=='outline' for c in paint):
            fields = [f for f in fields if f not in (6,12,15,16)]
        if any(c.get('white_stroke') for c in paint):
            fields = [f for f in fields if f!=9]
        if any(r['kind']=='vertices_on_circle' and r['objects'][1]==obj['id']
               for r in program.get('relations', [])):
            fields = [f for f in fields if f not in (0,1)]
        if program.get('no_gradient'):
            fields = [f for f in fields if f not in (12,16)]
        if any(c['kind']==kind and c['claim']=='gradient' for c in program.get('paint_claims',[])):
            fields = [f for f in fields if f!=15]
        if program.get('symmetric_circle_lines'):
            fields = [] if obj['id']=='line_1' else [f for f in fields if not (kind=='line' and f==2)]
        if not grayscale:
            fields += [c for start in (6,9,12) if start in fields for c in (start+1,start+2)]
        if any(c.get('stroke_family')=='gray' for c in paint):
            fields = [f for f in fields if f not in (10,11)]
        result.append(tuple(fields))
    return result


def repair_parameters(program, values, width, height, grayscale):
    p = np.asarray(values,dtype=float).reshape(-1,STRIDE).copy()
    # Wrap before clipping; negative turns and a turn across zero are legal.
    p[:,[4,16]] %= 1.
    upper = np.ones(STRIDE)
    upper[2:4] = [math.hypot(width,height)/width,math.hypot(width,height)/height]
    p = np.clip(p,0.,upper)
    p[:,2:4] = np.maximum(p[:,2:4],.0025)
    if grayscale:
        for start in (6,9,12):
            p[:,start:start+3] = p[:,start:start+3].mean(axis=1)[:,None]
    for obj,row in zip(program['objects'],p):
        if obj['kind'] in {'circle','square'}:
            # Width is the independent size; do not repeatedly take the
            # minimum with an unrelated, stale height coordinate.
            row[3] = row[2]*width/height
        if obj.get('role')=='symbol':
            row[2] = min(row[2],max(width,height)*.24/width)
            row[4] = round(row[4]*4)/4
    from src.iCCModules.imageCompositeConverterScopedPaint import constrain_parameters
    return constrain_parameters(program,p).reshape(-1,STRIDE)


class BroadParameters:
    """Stratify each free coordinate over sixteen starts, without a grid product."""
    def __init__(self,rng):
        self.rng, self.turn, self.columns = rng, 0, {}

    def proposal(self,program,base,grayscale):
        values = base.copy()
        for i,fields in enumerate(active_fields(program,grayscale)):
            for field in fields:
                key = (program['objects'][i]['id'],field)
                if key not in self.columns:
                    self.columns[key] = self.rng.permutation(16)
                value = (self.columns[key][self.turn%16]+self.rng.random())/16
                if field in (2,3):
                    value = .0025+.9975*value
                if field==15:
                    choices = (0.,.5) if program.get('no_gradient') else (0.,.5,1.)
                    value = choices[int(value*len(choices))%len(choices)]
                values[i,field] = value
                if grayscale and field in (6,9,12):
                    values[i,field:field+3] = value
        self.turn += 1
        return values


def local_schedule_key(program):
    """Typography changes do not restart the unchanged geometry/paint sweep."""
    objects = [{k:v for k,v in obj.items() if k not in {'font_family','font_weight','text_decoration'}}
               for obj in program['objects']]
    return json.dumps(dict(program,objects=objects),sort_keys=True)


def anchored_resize(program,base,turn,grayscale,*,viewport,conservative=False):
    """Resize geometry against an observed opposite side or outer outline.

    A single centre or size coordinate moves both sides. Coupling them lets
    the search correct a misplaced side without sacrificing an observed one.
    Derived objects retain their owner's geometry; circles/squares retain
    their shared diameter/side length. No raster or catalogue data is used.
    """
    fields=active_fields(program,grayscale)
    schedule=[]
    for i,(obj,free) in enumerate(zip(program['objects'],fields)):
        if obj['kind'] not in {'circle','ellipse','square','rect','rhombus','triangle','line'}:
            continue
        if not {0,1,2}<=set(free):
            continue
        axes=[0,1] if (3 in free or obj['kind'] in {'circle','square'}) else [0]
        schedule.extend((i,axis,fixed) for axis in axes for fixed in (-1,1))
        if obj['kind']!='line' and 5 in free and (3 in free or obj['kind'] in {'circle','square'}):
            schedule.append((i,2,0))  # Trade contour width against both extents.
    if not schedule:
        return None
    i,axis,fixed=schedule[(turn//2)%len(schedule)]
    sweep=turn//(2*len(schedule))
    pixels=(.5,.25,.125,.0625)[min(sweep,3)] if conservative else (.5,1.,.25,2.,.125,4.,.0625,8.)[sweep%8]
    delta=(-1 if turn%2==0 else 1)*pixels
    width,height=viewport
    obj=program['objects'][i]
    if axis==2:
        candidate=base.copy()
        candidate[i,5]+=delta/(.1*min(width,height))
        candidate[i,2]-=delta/width
        if obj['kind'] not in {'circle','square'}:
            candidate[i,3]-=delta/height
        if candidate[i,5]*.1*min(width,height)<.35 or min(candidate[i,2:4])<=.0025:
            return None
        return candidate,i,dict(axis=axis,fixed_side=fixed,pixels=delta,mode='outer_outline')
    field=2 if axis==0 or obj['kind'] in {'circle','square'} else 3
    extent=width if field==2 else height
    candidate=base.copy()
    candidate[i,field]+=delta/extent
    if candidate[i,field]<=.0025:
        return None
    angle=0. if obj['kind']=='circle' else obj.get('orientation',base[i,4]*2*math.pi)
    direction=np.array([math.cos(angle),math.sin(angle)])
    if axis==1:
        direction=np.array([-direction[1],direction[0]])
    candidate[i,:2]-=fixed*delta*.5*direction/[width,height]
    return candidate,i,dict(axis=axis,fixed_side=fixed,pixels=delta,mode='opposite_side')


def local_parameter(program,base,turn,grayscale,history,rng,*,viewport=None,conservative=False):
    fields = active_fields(program,grayscale)
    if conservative:
        # Discrete paint modes and symmetry-preserving half turns are still
        # large visual changes. They belong to the independent exploration.
        fields = [tuple(f for f in row if f != 15 and
                        not (f == 4 and program.get('symmetry_axes'))) for row in fields]
    # Round-robin over objects. Each coordinate receives both signs before
    # advancing; subsequent sweeps vary the resolution.
    schedule = [(i,row[j]) for j in range(max(map(len,fields),default=0))
                for i,row in enumerate(fields) if j<len(row)]
    if not schedule:
        return base.copy(),None,None
    coordinate = (turn//2)%len(schedule)
    sweep = turn//(2*len(schedule))
    i,field = schedule[coordinate]
    step = STEPS[(sweep+coordinate)%len(STEPS)]
    sign = -1 if turn%2==0 else 1
    if viewport is not None:
        width,height = viewport
        # Polish an observed raster in pixel units. Every coordinate sees a
        # usable resolution in the first sweep; a tiny normalized width step
        # must not postpone a one-pixel correction for six complete sweeps.
        # This frontier polishes an already measured pose. Coarsening it again
        # after a successful fine sweep postpones subpixel corrections, while
        # the independent free strategy already owns broad starts.
        pixels = .5*2.**(-min(sweep,3))
        if field in (0,1):
            step = pixels/(width if field==0 else height)
        elif field in (2,3):
            step = 2*pixels/(width if field==2 else height)
        elif field==5:
            step = pixels/(.1*min(width,height))
        elif field in range(6,15):
            step = ((2.,1.,.5,.25)[min(sweep,3)] if conservative else
                    (2.,4.,1.,8.,.5,16.,.5,32.)[sweep%8])/255.
    if conservative:
        if viewport is None:
            step = min(step,.005)
        if field in (4,16):
            step = min(step,1./720.)
        # Bounded stochastic neighborhoods stay anchored to the measured best.
        # No historical donor can drag a local proposal into a distant basin.
        step *= float(rng.uniform(.8,1.))
    # An incumbent's signed finite differences share the same measured anchor.
    # Historical basins still compete through local_history; random movement
    # belongs to their explicit restarts and the independent free strategy.
    learned = base if conservative or viewport is not None else history.proposal(rng,anchor=base,radius=step*.25)
    values = base.copy()
    values[i,field] = learned[i,field]+step*sign
    obj = program['objects'][i]
    if field==15:
        choices = (0.,.5) if program.get('no_gradient') else (0.,.5,1.)
        current = min(range(len(choices)),key=lambda j:abs(base[i,field]-choices[j]))
        values[i,field] = choices[(current+sign)%len(choices)]
    if field==4 and program.get('symmetry_axes'):
        groups = program.get('symmetry_groups')
        single = (any(g==[obj['id']] for g in groups) if groups is not None else
                  sum(o['kind']==obj['kind'] and not o.get('owner') for o in program['objects'])==1)
        if single:
            quantum = .125 if obj['kind']=='square' else .5 if obj['kind']=='triangle' else .25
            values[i,field] = base[i,field]+sign*quantum
    if grayscale and field in (6,9,12):
        values[i,field:field+3] = values[i,field]
    return values,i,field


def combined_parameter(program, base, turn, grayscale, history, *, viewport):
    """Alternate signed coordinate pairs and locally learned descent directions.

    Fit at most 32 nearby observations in pixel/channel units. The dual ridge
    fit bounds matrix size independently of the number of scene coordinates.
    Discrete paint modes and constrained angles stay with their own schedules.
    """
    width,height = viewport
    coordinates = [(i,f) for i,fields in enumerate(active_fields(program,grayscale))
                   for f in fields if f!=15 and not (f==4 and program.get('symmetry_axes'))]
    if len(coordinates)<2:
        return None
    scales = np.array([(.5/width if f==0 else .5/height if f==1 else
                        1/width if f==2 else 1/height if f==3 else
                        .5/(.1*min(width,height)) if f==5 else
                        2/255. if 6<=f<15 else .002) for _,f in coordinates])
    anchor = np.array([base[i,f] for i,f in coordinates])
    cyclic = [j for j,(_,f) in enumerate(coordinates) if f in (4,16)]
    proposal,operator = combined_vector(anchor,scales=scales,turn=turn,
        rows=[np.array([row[i,f] for i,f in coordinates]) for row in history.rows[-64:]],
        losses=history.losses[-64:],cyclic=cyclic)
    candidate = base.copy()
    for (i,field),value in zip(coordinates,proposal):
        candidate[i,field] = value
        if grayscale and field in (6,9,12):
            candidate[i,field:field+3] = value
    return candidate,operator


def combined_vector(anchor, *, scales, turn, rows, losses, cyclic=()):
    """Bounded local regression interleaved with a complete signed pair sweep."""
    direction = None
    if turn%2 and len(rows)>=3:
        delta = np.asarray(rows)-anchor
        if cyclic:
            delta[:,cyclic] = (delta[:,cyclic]+.5)%1.-.5
        delta = delta/scales
        nearest = np.argsort(np.linalg.norm(delta,axis=1))[:32]
        x = delta[nearest]
        y = np.asarray(losses)[nearest]
        x = x-x.mean(axis=0)
        y = y-y.mean()
        gradient = x.T @ np.linalg.solve(x@x.T+np.eye(len(x))*.01,y)
        norm = np.max(np.abs(gradient))
        if np.isfinite(norm) and norm>1e-12:
            direction = -gradient/norm
    operator = 'learned_direction' if direction is not None else 'coordinate_pair'
    if direction is None:
        # Enumerate unordered pairs without materializing their quadratic list.
        cursor = turn//2
        size = len(anchor)
        pair = (cursor//4) % (size*(size-1)//2)
        first = 0
        while pair>=size-first-1:
            pair -= size-first-1
            first += 1
        second = first+1+pair
        direction = np.zeros(size)
        direction[first] = -1 if cursor%4<2 else 1
        direction[second] = -1 if cursor%2==0 else 1
    return anchor+direction*scales,operator


class ParameterVisits:
    """Marginal sampled ranges, not a claim of joint spatial coverage."""
    def __init__(self):
        self.rows = {}

    def add(self,program,values,grayscale):
        for obj,row,fields in zip(program['objects'],values,active_fields(program,grayscale)):
            target = self.rows.setdefault(obj['id'],{})
            for field in fields:
                value = float(row[field])
                entry = target.setdefault(NAMES[field],dict(samples=0,minimum=value,maximum=value,bins=set()))
                entry['samples'] += 1
                entry['minimum'] = min(entry['minimum'],value)
                entry['maximum'] = max(entry['maximum'],value)
                entry['bins'].add(min(15,max(0,int(value*16))))

    def report(self):
        return {key:{name:dict(samples=v['samples'],minimum=v['minimum'],maximum=v['maximum'],
                              marginal_bins=len(v['bins'])) for name,v in row.items()}
                for key,row in self.rows.items()}
