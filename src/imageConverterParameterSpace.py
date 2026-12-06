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
    if key in histories and turn%4!=3:
        return (*histories[key],True)
    entries = list(histories.values())
    weights = np.array([history.total_weight/len(history) for program,history in entries])
    program,history = entries[int(rng.choice(len(entries),p=weights/weights.sum()))]
    return program,history,False


def active_fields(program, grayscale):
    """Exclude derived geometry, retain independent paint and gradient channels."""
    result = []
    for obj in program['objects']:
        kind = obj['kind']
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
        if ('orientation' in obj or fixed_direction) and 4 in fields:
            fields.remove(4)
        if program.get('outline'):
            fields = [f for f in fields if f not in (6,12,15,16)]
        if program.get('no_gradient'):
            fields = [f for f in fields if f not in (12,16)]
        if any(c['kind']==kind and c['claim']=='gradient' for c in program.get('paint_claims',[])):
            fields = [f for f in fields if f!=15]
        if program.get('symmetric_circle_lines'):
            fields = [] if obj['id']=='line_1' else [f for f in fields if not (kind=='line' and f==2)]
        if not grayscale:
            fields += [c for start in (6,9,12) if start in fields for c in (start+1,start+2)]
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
    return p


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


def local_parameter(program,base,turn,grayscale,history,rng):
    fields = active_fields(program,grayscale)
    # Round-robin over objects, with coarse and fine scales present from the
    # first sweep. Each coordinate receives both signs before advancing.
    schedule = [(i,row[j]) for j in range(max(map(len,fields),default=0))
                for i,row in enumerate(fields) if j<len(row)]
    if not schedule:
        return base.copy(),None,None
    coordinate = (turn//2)%len(schedule)
    sweep = turn//(2*len(schedule))
    i,field = schedule[coordinate]
    step = STEPS[(sweep+coordinate)%len(STEPS)]
    sign = -1 if turn%2==0 else 1
    learned = history.proposal(rng,anchor=base,radius=step*.25)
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
