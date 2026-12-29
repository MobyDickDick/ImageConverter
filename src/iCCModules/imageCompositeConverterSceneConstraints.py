"""Generic geometric constraints; paint and catalogue identities are unrelated.

The bounded compiler handles a whole-scene horizontal OR vertical mirror axis.
Other scopes/axes remain explicit unsupported claims in the description scene.
"""
import math
import re

import numpy as np


class InfeasibleSceneProposal(ValueError):
    """This pose/size proposal cannot satisfy the declared geometry."""


def is_parent_diagonal(parent, points, corners, tolerance=.01):
    """Compare against the parent's opposite corners, in displayed space."""
    for j,corner in enumerate(corners):
        delta = points[j]-parent['points'][corner]
        if np.linalg.norm(delta)<=tolerance:
            continue
        axes = parent.get('corner_ink_axes')
        if axes is None:
            return False
        try:
            components = np.linalg.solve(axes[corner].T,delta)
        except np.linalg.LinAlgError:
            return False
        if np.max(abs(components))>1+tolerance/np.min(np.linalg.norm(axes[corner],axis=1)):
            return False
    return True


def _positive_axis_claim(text):
    claim = re.search(r'\b(?:spiegel|achsen)?symmetr\w*|\bformsymmetrie|\bspiegelachse',text)
    if claim is None:
        return False
    before = text[:claim.start()]
    after = text[claim.end():]
    return not (re.search(r'\b(?:nicht|ohne|kein[enrms]*)\s+(?:(?:vertikal\w*|horizontal\w*|senkrecht\w*|waagerecht\w*)\s+)?$',before)
                or re.match(r'\s+(?:ist\s+)?nicht\b',after))


def _axis_scope_text(clause):
    """A paint exception names paint recipients, not the geometric scope.

    Keep the original clause as evidence. Only remove bounded parenthetical
    paint exceptions from the text used to resolve the form's mirror axis.
    Geometric exceptions still need a scoped compiler and remain unresolved.
    """
    text = re.sub(r'"[^"\n]*"|„[^“\n]*“', '', clause).casefold()
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import normalize_description
    text = normalize_description(text)

    def exception(match):
        content = match[1].strip()
        paint_only = (re.match(r'(?:bis\s+auf|abgesehen\s+von|ausgenommen|mit\s+ausnahme\s+von)\s+'
                              r'(?:(?:den|dem|die|der|das)\s+)?(?:farb\w*|transparen\w*)\b',content)
                      and not re.search(r'\b(?:position\w*|lage\w*|winkel\w*|gr[öo]ss\w*|größ\w*|'
                                        r'breit\w*|dick\w*|länge\w*|höhe\w*|abstand\w*|kontakt\w*|'
                                        r'achse\w*|spitz\w*|eck\w*|kontur\w*|geometr\w*|form\w*|r[aä]nd\w*)\b',content))
        return ' ' if paint_only else match[0]

    return re.sub(r'\(([^()]*)\)',exception,text)


def has_native_model_contract(description):
    """Prefer a complete existing constructor over a partial generic scene."""
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions
    try:
        assertions=description_assertions(description)
    except ValueError:
        return False
    if any(assertions.get(key) for key in (
        'partitioned_rhombus','three_wing_valve','two_way_valve',
        'symmetric_circle_lines','hollow_cross_panel','arrow_heads',
        'disk_arrow_direction','repeated_line_panel','anchor_relations')):
        return True
    from src.iCCModules.imageCompositeConverterCrossedGradientPanel import crossed_panel_contract
    if crossed_panel_contract(description):
        return True
    from src.iCCModules.imageCompositeConverterThreeWayValve import three_way_valve_contract
    if three_way_valve_contract(description):
        return True
    from src.iCCModules.imageCompositeConverterGeometryIr import buildGeometryIrFromDescriptionImpl
    geometry=buildGeometryIrFromDescriptionImpl(description)
    return len(geometry)==1 and geometry[0].get('kind') in {
        'LeftRotatedSquareKelleTGlyph','Rotated180SquareKelleGlyph',
        'UprightSquareKelleGlyph','RightStemSquareKelleGlyph',
        'MainDiagonalMirroredSquareKelleGlyph'}


def strict_declared_scene_program(description, assertions=None):
    """A completely compiled painted assembly needs one shared search contract."""
    if assertions is None:
        from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions
        assertions = description_assertions(description)
    from src.iCCModules.imageCompositeConverterCrossedGradientPanel import crossed_panel_contract
    if crossed_panel_contract(description):
        return None
    from src.iCCModules.imageCompositeConverterThreeWayValve import three_way_valve_contract
    if three_way_valve_contract(description):
        return None
    scene = assertions.get('description_scene', {})
    if (assertions.get('inventory_error') or scene.get('translation_status')!='bounded'
            or not scene.get('relations') or not scene.get('paint_claims')):
        return None
    # Do not replace native color models with a search contract that only
    # understands a subset of their explicitly described fill colors.
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import normalize_description
    words = re.sub(r'"[^"\n]*"|„[^“\n]*“','',normalize_description(description)).casefold()
    fill_colors = re.findall(r'\b((?:hell|dunkel)?(?:grau|rot|blau|grün|gelb|weiss|schwarz|orange|violett))[enrms]*'
                             r'\s+(?:füllung|hintergrund)\b',words)
    if any(color!='rot' for color in fill_colors):
        return None
    # Bounded translation is not proof that the generic constructor can
    # project a dedicated model's extra topology, labels or native relations.
    dedicated = ('two_way_valve','three_wing_valve','partitioned_rhombus',
                 'symmetric_circle_lines','anchor_relations','svg_component_description')
    if (scene.get('native_relations') or scene.get('native_hollow_cross')
            or any(assertions.get(key) for key in dedicated)
            or any(r['kind'] not in {'coincident','attached','axial','diagonal','vertices_on_circle'}
                   for r in scene['relations'])
            or any(a.get('scope','scene')!='scene' and a.get('kind')!='triangle'
                   for a in scene.get('symmetry_axes', []))):
        return None
    from src.imageConverterDraftSearch import declared_program
    return declared_program(description)


def continuous_program(description):
    """Shared GUI/CLI dispatch for newly supported native scene constraints."""
    strict = strict_declared_scene_program(description)
    if strict is not None:
        return strict
    if has_native_model_contract(description):
        return None
    from src.imageConverterDraftSearch import declared_program
    program = declared_program(description)
    if program is None:
        return None
    relations = program.get('relations',[])
    # Some scoped axes are validated on native model output but do not yet
    # have a generic parameter projection. Keep those with the native fitters.
    projected_axes = [a for a in program.get('symmetry_axes',[]) if a.get('scope','scene')=='scene'
                      or a.get('kind')=='triangle']
    native_constraints = projected_axes or any(r['kind']=='diagonal' or
        any(a in {'top','bottom','left','right'} for a in r.get('anchors',[])) for r in relations)
    if native_constraints or program.get('relation_support')=='partial' and relations:
        return program
    return None


def symmetry_axes(description, objects):
    if not objects:
        return []
    axes = []
    from src.iCCModules.imageCompositeConverterDescriptionClauses import subject_clauses
    for clause in subject_clauses(description):
        text = _axis_scope_text(clause['text'])
        if not _positive_axis_claim(text):
            continue
        pair = re.fullmatch(
            r'(?:es\s+gibt\s+)?(?:zwei|beide[n]?)\s+(?:schräg[enrms]*|diagonal[enrms]*)\s+linien\s*,?\s+'
            r'(?:(?:welche|die)\s+)?(?:bezüglich|in\s+bezug\s+auf)\s+(?:der|einer)\s+'
            r'(?P<axis>horizontal[enrms]*|waagerecht[enrms]*|vertikal[enrms]*|senkrecht[enrms]*)\s+'
            r'(?:mittellinie|symmetrieachse)\s+(?:der\s+)?symmetrisch\s+(?:ist|sind)', text)
        if pair and sum(o['kind']=='line' for o in objects)>=2:
            direction = 'horizontal' if re.match(r'horizontal|waagerecht',pair['axis']) else 'vertical'
            axes.append(dict(direction=direction,scope='kind',kind='line',selection='oblique',count=2,
                evidence=[dict(start=clause['start'],end=clause['end'],text=clause['text'],subject=clause['subject'])]))
            continue
        if clause['scope']=='shape':
            # A definite plural names all declared triangles, independently
            # of the remaining scene. Keep more complex scopes unresolved.
            match = re.fullmatch(r'(?:die\s+)?(?:(?:gleichschenklige[nrms]*|gleichseitige[nrms]*)\s+)?dreiecke\s+sind\s+symmetrisch\s+(?:in\s+bezug\s+auf|bezüglich)\s+eine[r]?\s+'
                                 r'(vertikale[nrms]?|horizontale[nrms]?)\s+symmetrieachse', text)
            triangles = [o for o in objects if o['kind']=='triangle']
            if match and len(triangles)>=2:
                axes.append(dict(direction='vertical' if match[1].startswith('vertikale') else 'horizontal',
                    scope='kind', kind='triangle', count=len(triangles),
                    evidence=[dict(start=clause['start'],end=clause['end'],text=clause['text'],subject=clause['subject'])]))
            continue
        if re.search(r'farb|verlauf|transparen', text) and not re.search(r'\bform\w*|geometr', text):
            continue
        # A named individual shape/group needs a scoped compiler, not an
        # accidental requirement to mirror every other object as well.
        local = re.search(r'\b(?:kreis\w*|quadrat\w*|rechteck\w*|dreieck\w*|linie\w*)\b',text)
        if local and not re.search(r'\b(?:gesamt\w*|anordnung|alle\s+formen)\b',text):
            continue
        directions = []
        if re.search(r'vertikal|senkrecht', text):
            directions.append('vertical')
        if re.search(r'horizontal|waagerecht', text):
            directions.append('horizontal')
        if len(directions) != 1 or any(o['kind']=='text' for o in objects):
            continue
        if re.search(r'\d|schräg|gedreht',text):
            continue
        direction = directions[0]
        if any(a['direction']!=direction for a in axes if a.get('scope','scene')=='scene'):
            return []
        scene_axis = next((a for a in axes if a.get('scope','scene')=='scene'), None)
        if scene_axis is None:
            axes.append(dict(direction=direction, scope='scene',
                             evidence=[dict(start=clause['start'],end=clause['end'],text=clause['text'],subject=clause['subject'])]))
        else:
            scene_axis['evidence'].append(dict(start=clause['start'],end=clause['end'],text=clause['text'],subject=clause['subject']))
    return axes


def unresolved_symmetry(description, axes, relations=()):
    from src.iCCModules.imageCompositeConverterDescriptionClauses import subject_clauses
    covered = {(e['start'],e['end']) for axis in axes for e in axis.get('evidence',[])}
    covered.update((e['start'],e['end']) for relation in relations if relation['kind']=='axial'
                   for e in relation.get('evidence',[]))
    for clause in subject_clauses(description):
        text = _axis_scope_text(clause['text'])
        if (_positive_axis_claim(text)
                and not (re.search(r'farb|verlauf|transparen',text) and not re.search(r'\bform\w*|geometr',text))
                and (clause['start'],clause['end']) not in covered):
            return True
    return False


def axial_relations(description, objects):
    """Bind a line on its circle/square axis without mirroring unrelated text."""
    from src.iCCModules.imageCompositeConverterDescriptionClauses import subject_clauses
    circles = [o for o in objects if o['kind']=='circle']
    lines = [o for o in objects if o['kind']=='line']
    squares = [o for o in objects if o['kind']=='square']
    if (len(circles)!=1 and len(squares)!=1) or len(lines)!=1:
        return []
    result = []
    for clause in subject_clauses(description):
        text = _axis_scope_text(clause['text'])
        form_axis = re.fullmatch(r'die\s+form\s+ist\s+(?:spiegel|achsen)?symmetrisch\s+'
            r'(?:bezüglich|in\s+bezug\s+auf)\s+eine[r]?\s+'
            r'(horizontal[enrms]*|waagerecht[enrms]*|vertikal[enrms]*|senkrecht[enrms]*)\s+symmetrieachse',text)
        if (form_axis and len(circles)==1 and any(o['kind']=='text' for o in objects)
                and all(o['kind'] in {'circle','line','text'} for o in objects)):
            angle = math.pi/2 if re.match(r'vertikal|senkrecht',form_axis[1]) else 0.
            orientation = lines[0].get('orientation')
            if orientation is not None and abs(math.sin(orientation-angle))<1e-8:
                result.append(dict(kind='axial',objects=[circles[0]['id'],lines[0]['id']],
                    evidence=[dict(start=clause['start'],end=clause['end'],text=clause['text'])]))
        if re.fullmatch(r'(?:der|die)\s+(?:griff|linie)\s+liegt\s+auf\s+einer\s+'
                        r'symmetrieachse\s+des\s+(kreises|quadrats)',clause['text'],re.I):
            noun = re.search(r'(kreises|quadrats)$',clause['text'].strip(),re.I)[1].casefold()
            parents = circles if noun=='kreises' else squares
            if len(parents)!=1:
                continue
            result.append(dict(kind='axial',objects=[parents[0]['id'],lines[0]['id']],
                evidence=[dict(start=clause['start'],end=clause['end'],text=clause['text'])]))
    return result


def orientations(description, objects):
    from src.iCCModules.imageCompositeConverterDescriptionScene import mentions
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import normalize_description
    description = normalize_description(description)
    description = re.sub(r'"[^"\n]*"|„[^“\n]*“', lambda m: ' '*len(m[0]), description)
    triangles = [o for o in objects if o['kind']=='triangle']
    found = mentions(description)
    # Preserve declaration order when individual triangles have names. A pair
    # introduced together can acquire identities from complementary side names.
    def named_side(mention):
        sides = {side for stem, side in (('link', 'links'), ('recht', 'rechts'))
                 if re.search(r'\b'+stem+r'[enrms]*\b', mention['attributes'])}
        if sides:
            return next(iter(sides)) if len(sides)==1 else None
        prefix = description[:mention['evidence']['start']]
        side = re.search(r'\b(oben|unten|links|rechts)\s*:?\s*$',prefix,re.I)
        if side:
            return side[1].casefold()
        if mention['count'] is not None and mention['count']!=1:
            return None
        suffix = description[mention['evidence']['end']:]
        side = re.match(r'\s+(links|rechts)\b',suffix,re.I)
        return side[1].casefold() if side else None

    declared_index = 0
    for mention in found:
        if mention['kind']=='triangle' and not mention['reference']:
            count = mention['count'] or 1
            side = named_side(mention)
            if side and count==1 and declared_index<len(triangles):
                triangles[declared_index].setdefault('side', side)
            declared_index += count
    named = {named_side(m) for m in found if m['kind']=='triangle'}
    if len(triangles)==2 and {'links', 'rechts'} <= named:
        for side in ('links', 'rechts'):
            if not any(o.get('side')==side for o in triangles):
                available = [o for o in triangles if 'side' not in o]
                if available:
                    available[0]['side'] = side
    triangle_index = 0
    issues = []
    for i, mention in enumerate(found):
        if mention['kind']!='triangle':
            continue
        end = found[i+1]['evidence']['start'] if i+1<len(found) else len(description)
        clause = description[mention['evidence']['start']:end].split('.')[0]
        direction = re.search(r'(?i)\b(?:spitze\s+(?:zeigt\s+)?|zeigt\s+)nach\s+(oben|unten|links|rechts)\b', clause)
        count = mention['count'] or 1
        universal = mention['universal'] or mention['count']==len(triangles)
        targets = triangles if len(triangles)==1 or mention['reference'] and universal else (
            triangles[triangle_index:triangle_index+count] if not mention['reference'] else [])
        if not universal and len(triangles)>1 and (mention['reference'] or named_side(mention)):
            side = named_side(mention)
            matching = [o for o in triangles if side and o.get('side')==side]
            targets = matching if len(matching)==count else []
        if direction and not targets:
            issues.append(dict(code='unresolved_tip_direction_scope', evidence=mention['evidence']))
        if direction:
            for obj in targets:
                angle = dict(oben=-math.pi/2, unten=math.pi/2, links=math.pi, rechts=0.)[direction[1].casefold()]
                if 'tip_direction' in obj and obj['tip_direction'] != angle:
                    obj['tip_direction_conflict'] = True
                obj['tip_direction'] = angle
        if not mention['reference']:
            triangle_index += count
    lines = [o for o in objects if o['kind']=='line']
    declarations = [m for m in mentions(description) if m['kind']=='line' and not m['reference']]
    values = []
    for mention in declarations:
        angle = (math.pi/2 if re.search(r'vertikal|senkrecht',mention['attributes']) else
                 0. if re.search(r'horizontal|waagerecht',mention['attributes']) else None)
        values.extend([angle]*(mention['count'] or 1))
    if len(values)==len(lines):
        for obj,value in zip(lines,values):
            if value is not None:
                obj['orientation'] = value
    # A section position belongs to its declaration, not every later object
    # of the same kind in the sentence (which may omit punctuation entirely).
    indices = {}
    batches = set()
    for mention in found:
        if mention['reference']:
            continue
        kind = mention['kind']; count = mention['count'] or 1
        index = indices.get(kind,0); indices[kind] = index+count
        if count>1:
            batches.add(kind)
        if mention['count'] is None and kind in batches:
            continue  # an unquantified side reference cannot consume the next declared object
        side = named_side(mention)
        if side:
            peers = [o for o in objects if o['kind']==kind]
            for obj in peers[index:index+count]:
                obj.setdefault('side',side)
    return issues


def corner_attachment(description, objects):
    """An explicit top/bottom/side attachment, with unique referents only."""
    pattern = (r'\b(oben|unten|links|rechts)\s+(?:am|an\s+dem)\s+'
               r'(quadrat\w*|rechteck\w*|kreis\w*|ellipse\w*)[^.;!?]*?\blinie\w*\b')
    result = []
    from src.iCCModules.imageCompositeConverterDescriptionClauses import subject_clauses
    matches = ((clause,m) for clause in subject_clauses(description)
               for m in re.finditer(pattern,clause['text'],re.I))
    for clause,m in matches:
        noun = m[2].casefold()
        kind = next(k for stem,k in [('quadrat','square'),('rechteck','rect'),('kreis','circle'),('ellipse','ellipse')]
                    if noun.startswith(stem))
        parents = [o for o in objects if o['kind']==kind]
        lines = [o for o in objects if o['kind']=='line']
        if len(parents)==len(lines)==1:
            side = dict(oben='top',unten='bottom',links='left',rechts='right')[m[1].casefold()]
            # The closest endpoint is an unordered native line anchor. Its
            # geometric assignment is shared with all other line relations.
            result.append(dict(kind='coincident',objects=[parents[0]['id'],lines[0]['id']],
                anchors=[side,'nearest_'+side], evidence=[dict(start=clause['start']+m.start(),
                    end=clause['start']+m.end(),text=m[0])]))
    return result


def anchor(shape, role):
    if role=='center':
        return shape['center']
    if role in {'start','end','apex','base_left','base_right'}:
        return shape['points'][dict(start=0,end=1,apex=0,base_left=1,base_right=2)[role]]
    if role.startswith('nearest_'):
        side = role[8:]
        axis = 1 if side in {'top','bottom'} else 0
        # Above a parent's top edge, the lower line end is attached, etc.
        scores = shape['points'][:,axis]
        index = int(np.argmax(scores) if side in {'top','left'} else np.argmin(scores))
        return shape['points'][index]
    if role in {'top','bottom','left','right'}:
        center = shape['center']
        low,high = _bounds(shape)
        return dict(top=np.array([center[0],low[1]]),bottom=np.array([center[0],high[1]]),
                    left=np.array([low[0],center[1]]),right=np.array([high[0],center[1]]))[role]
    raise ValueError('unsupported_anchor:'+role)


def _reframe(shape, center, size, angle):
    old = shape['angle']; c,s = math.cos(old),math.sin(old)
    local = (shape['points']-shape['center'])@np.array([[c,-s],[s,c]])
    local *= np.asarray(size)/np.maximum(shape['size'],1e-12)
    c,s = math.cos(angle),math.sin(angle)
    shape.update(points=local@np.array([[c,s],[-s,c]])+center,
                 center=np.asarray(center,dtype=float),size=tuple(size),angle=angle)


def constraint_variants(program):
    """Try distinct mirror orbits, including several objects on the axis."""
    if not any(a.get('scope','scene')=='scene' for a in program.get('symmetry_axes',[])):
        return [program]
    groups = {}
    for obj in program['objects']:
        if not obj.get('owner'):
            groups.setdefault((obj['kind'], obj.get('role')),[]).append(obj['id'])
    variants = [[]]
    for (_, role), keys in groups.items():
        pairs = [keys[i:i+2] for i in range(0,len(keys),2)]
        singles = [[key] for key in keys]
        # Symbol strokes on the symmetry axis are not interchangeable with
        # diagonals, nor must a plus's vertical and horizontal strokes pair up.
        alternatives = ([pairs] if pairs==singles else
                        [singles,pairs] if role=='symbol' else [pairs,singles])
        variants = [prefix+choice for prefix in variants for choice in alternatives][:8]
    return [dict(program,symmetry_groups=orbits) for orbits in variants]


def constrain_geometry(program, shapes):
    """Project every proposal onto its geometric manifold, preserving paint."""
    objects = {o['id']:o for o in program['objects']}
    for key,obj in objects.items():
        if 'orientation' in obj:
            shape = shapes[key]
            _reframe(shape,shape['center'],shape['size'],obj['orientation'])
    for relation in program.get('relations',[]):
        if relation['kind']=='attached' and relation.get('direction') is not None:
            child = shapes[relation['objects'][1]]
            _reframe(child,child['center'],child['size'],relation['direction'])
    for spec in program.get('symmetry_axes',[]):
        if spec.get('scope')=='kind' and spec['kind']=='triangle':
            members = [o for o in program['objects'] if o['kind']=='triangle']
            # Isosceles triangles on the group's axis retain their independent
            # top/bottom positions; mirroring them as a pair would swap ends.
            constrain_geometry(dict(objects=members, relations=[],
                symmetry_axes=[dict(spec, scope='scene')],
                symmetry_groups=[[o['id']] for o in members]),
                {o['id']:shapes[o['id']] for o in members})
    axes = [a for a in program.get('symmetry_axes',[]) if a.get('scope','scene')=='scene']
    pairs, singles = [], []
    reflection = np.eye(2)
    if axes:
        axis = 0 if axes[0]['direction']=='vertical' else 1
        reflection[axis,axis] = -1
        offset = float(np.mean([s['center'][axis] for key,s in shapes.items()
                               if not objects[key].get('owner')]))
        shift = np.zeros(2); shift[axis] = 2*offset
        groups = program.get('symmetry_groups')
        if groups is None:
            groups = constraint_variants(program)[0]['symmetry_groups']
        for keys in groups:
            for i in range(0,len(keys)-1,2):
                ka,kb = keys[i:i+2]; a,b = shapes[ka],shapes[kb]
                size = (np.asarray(a['size'])+b['size'])/2
                if any(objects[k].get('equilateral') for k in (ka,kb)):
                    size[1] = 2*size[0]/math.sqrt(3)
                direction = np.array([math.cos(a['angle']),math.sin(a['angle'])])
                direction += reflection@np.array([math.cos(b['angle']),math.sin(b['angle'])])
                angle = a['angle'] if np.linalg.norm(direction)<1e-9 else math.atan2(direction[1],direction[0])
                center = (a['center']+reflection@b['center']+shift)/2
                _reframe(a,center,size,angle)
                # Keep colors/gradients independent; stroke width is geometry.
                reflected = reflection@np.array([math.cos(angle),math.sin(angle)])
                b.update(points=a['points']@reflection+shift,center=reflection@a['center']+shift,
                         size=tuple(size),angle=math.atan2(reflected[1],reflected[0]))
                a['stroke'] = b['stroke'] = (a['stroke']+b['stroke'])/2
                pairs.append((ka,kb))
            if len(keys)%2:
                key = keys[-1]; s = shapes[key]
                center = s['center'].copy(); center[axis] = offset
                angle = s['angle']
                if s['kind']!='circle':
                    step = math.pi/4 if s['kind']=='square' else math.pi/2
                    angle = round(angle/step)*step
                    if s['kind']=='triangle':
                        angle = (math.pi/2 if axis==0 else 0.)+(math.pi if math.cos(angle-(math.pi/2 if axis==0 else 0.))<0 else 0.)
                _reframe(s,center,s['size'],angle)
                singles.append(key)
        owners = {}
        for key,obj in objects.items():
            if obj.get('owner'):
                owners.setdefault(obj['owner'],[]).append(key)
        for children in owners.values():
            parent = shapes[objects[children[0]]['owner']]['points']
            reflected = parent[[0,2]]@reflection+shift
            other = parent[[1,3]]
            if min(np.max(np.linalg.norm(reflected-other,axis=1)),
                   np.max(np.linalg.norm(reflected-other[::-1],axis=1)))<1e-7:
                stroke = float(np.mean([shapes[key]['stroke'] for key in children]))
                for key in children:
                    shapes[key]['stroke'] = stroke
    keys = list(shapes); positions = {key:i for i,key in enumerate(keys)}
    rows, targets = [], []
    def equation(parts,target):
        row = np.zeros(2*len(keys))
        for key,coordinate,value in parts:
            row[2*positions[key]+coordinate] += value
        rows.append(row); targets.append(target)
    for ka,kb in pairs:
        for coordinate in range(2):
            equation([(ka,coordinate,1),(kb,coordinate,-reflection[coordinate,coordinate])],0.)
    for key in singles:
        equation([(key,axis,1)],0.)
    for rel in program.get('relations',[]):
        if rel['kind']=='axial':
            ka,kb = rel['objects']; a,b = shapes[ka],shapes[kb]
            direction = b['points'][1]-b['points'][0]
            length = np.linalg.norm(direction)
            if length<=1e-12:
                raise InfeasibleSceneProposal('zero_length_axis_line')
            normal = np.array([-direction[1],direction[0]])/length
            equation([(ka,0,-normal[0]),(ka,1,-normal[1]),
                      (kb,0,normal[0]),(kb,1,normal[1])],float((a['center']-b['center'])@normal))
            continue
        if rel['kind'] not in {'coincident','attached'}:
            continue
        ka,kb = rel['objects']; a,b = shapes[ka],shapes[kb]
        if rel['kind']=='coincident':
            pa,pb = (anchor(shapes[key],role) for key,role in zip(rel['objects'],rel['anchors']))
        else:
            direction = rel.get('direction')
            vector = b['points'][0]-a['center'] if direction is None else np.array([math.cos(direction),math.sin(direction)])
            vector = vector/max(np.linalg.norm(vector),1e-12)
            pa = a['center']+a['size'][0]/2*vector; pb = b['points'][0]
        for coordinate in range(2):
            equation([(ka,coordinate,1),(kb,coordinate,-1)],pb[coordinate]-pa[coordinate])
    # Shared anchors move objects before their relative placement is known.
    # Activate side inequalities against that connected pose, not the unrelated
    # input positions, which can introduce contradictory equality constraints.
    connected_delta = np.zeros((len(keys), 2))
    if rows:
        connected_delta = np.linalg.lstsq(np.asarray(rows), np.asarray(targets), rcond=None)[0].reshape(-1, 2)
    for coordinate,first,second in ((0,'links','rechts'),(1,'oben','unten')):
        for ka,oa in objects.items():
            for kb,ob in objects.items():
                if oa.get('side')==first and ob.get('side')==second:
                    gap = max(1e-6,min(shapes[ka]['size'][coordinate],shapes[kb]['size'][coordinate])*.05)
                    ca = shapes[ka]['points'].mean(axis=0) if shapes[ka]['kind']=='triangle' else shapes[ka]['center']
                    cb = shapes[kb]['points'].mean(axis=0) if shapes[kb]['kind']=='triangle' else shapes[kb]['center']
                    difference = ca[coordinate]-cb[coordinate]
                    connected_difference = (difference + connected_delta[positions[ka], coordinate]
                                            - connected_delta[positions[kb], coordinate])
                    if connected_difference>=-gap:
                        equation([(ka,coordinate,1),(kb,coordinate,-1)],-gap-difference)
    if rows:
        matrix = np.asarray(rows); rhs = np.asarray(targets)
        if not np.isfinite(matrix).all() or not np.isfinite(rhs).all():
            raise InfeasibleSceneProposal('nonfinite_geometric_constraints')
        try:
            delta = np.linalg.lstsq(matrix,rhs,rcond=None)[0]
        except np.linalg.LinAlgError as exc:
            raise InfeasibleSceneProposal('unsolved_geometric_constraints') from exc
        if np.max(abs(matrix@delta-rhs))>1e-7:
            raise InfeasibleSceneProposal('inconsistent_geometric_constraints')
        for key,move in zip(keys,delta.reshape(-1,2)):
            shapes[key]['center'] += move
            shapes[key]['points'] += move
    for obj in objects.values():
        if 'tip_direction' in obj:
            shape = shapes[obj['id']]
            _reframe(shape, shape['center'], shape['size'], obj['tip_direction'])
    for rel in program.get('relations', []):
        if rel['kind'] != 'vertices_on_circle':
            continue
        circle, triangle = (shapes[key] for key in rel['objects'])
        if circle['kind'] != 'circle' or triangle['kind'] != 'triangle':
            raise InfeasibleSceneProposal('unsupported_inscribed_primitives')
        sx, sy = triangle['size']
        if min(sx,sy) <= 1e-12:
            raise InfeasibleSceneProposal('degenerate_inscribed_triangle')
        # Circumcentre of the native isosceles triangle, in its local frame.
        # Scaling around it puts all three vertices on the parent circle.
        offset = -sy*sy/(8*sx)
        circumradius = sx/2-offset
        scale = (circle['size'][0]/2)/circumradius
        direction = np.array([math.cos(triangle['angle']), math.sin(triangle['angle'])])
        center = circle['center']-offset*scale*direction
        _reframe(triangle, center, np.asarray(triangle['size'])*scale, triangle['angle'])
    return shapes


def _bounds(shape):
    if 'radius' in shape:
        return shape['center']-shape['radius'],shape['center']+shape['radius']
    if 'ellipse_axes' in shape:
        extent = np.sqrt(np.sum(np.square(shape['ellipse_axes']),axis=0))
        return shape['center']-extent,shape['center']+extent
    if shape.get('kind') in {'circle','ellipse'}:
        sx,sy = shape['size']; angle = shape['angle']
        extent = (np.array([sx,sx])/2 if shape['kind']=='circle' else
                  np.array([math.hypot(sx*math.cos(angle),sy*math.sin(angle)),
                            math.hypot(sx*math.sin(angle),sy*math.cos(angle))])/2)
        return shape['center']-extent,shape['center']+extent
    return shape['points'].min(axis=0),shape['points'].max(axis=0)


def validate_symmetry(shapes, axes, tolerance):
    """Native unordered geometry, without SVG IDs, scene markers or colors."""
    if axes and not shapes:
        raise ValueError('missing_symmetric_geometry')
    all_shapes = shapes
    for spec in axes:
        shapes = ([s for s in all_shapes if spec['kind'] in s['kinds']]
                  if spec.get('scope')=='kind' else all_shapes)
        if spec.get('selection')=='oblique':
            shapes = [s for s in shapes if 'points' in s and len(s['points'])==2
                      and np.min(abs(s['points'][1]-s['points'][0]))>tolerance]
        if not shapes or (spec.get('scope')=='kind' and len(shapes)!=spec['count']):
            raise ValueError('missing_symmetric_geometry')
        coordinate = 0 if spec['direction']=='vertical' else 1
        bounds = [_bounds(s) for s in shapes]
        offset = (min(low[coordinate] for low,high in bounds)+max(high[coordinate] for low,high in bounds))/2
        reflection = np.eye(2); reflection[coordinate,coordinate] = -1
        shift = np.zeros(2); shift[coordinate] = 2*offset
        def matches(a,b):
            if not a['kinds'] & b['kinds'] or np.linalg.norm(a['center']@reflection+shift-b['center'])>tolerance:
                return False
            if np.max(abs(reflection@a['stroke_tensor']@reflection-b['stroke_tensor']))>tolerance:
                return False
            if 'radius' in a:
                return 'radius' in b and abs(a['radius']-b['radius'])<=tolerance
            if 'ellipse_axes' in a:
                if 'ellipse_axes' not in b:
                    return False
                scale = max(1.,np.linalg.norm(a['ellipse_axes']),np.linalg.norm(b['ellipse_axes']))
                return np.max(abs(reflection@a['ellipse_axes'].T@a['ellipse_axes']@reflection-
                        b['ellipse_axes'].T@b['ellipse_axes']))<=tolerance*scale
            if 'points' not in b or len(a['points'])!=len(b['points']):
                return False
            points = a['points']@reflection+shift
            # Rectangles, triangles and lines all have distinct vertices.
            return all(min(np.linalg.norm(p-q) for q in b['points'])<=tolerance for p in points)
        choices = [[j for j,b in enumerate(shapes) if matches(a,b)] for a in shapes]
        matched = {}
        def assign(i,seen):
            for j in choices[i]:
                if j not in seen:
                    seen.add(j)
                    if j not in matched or assign(matched[j],seen):
                        matched[j] = i
                        return True
            return False
        if not all(assign(i,set()) for i in range(len(shapes))):
            raise ValueError('broken_'+spec['direction']+'_symmetry')
