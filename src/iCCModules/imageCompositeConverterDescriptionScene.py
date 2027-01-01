"""Shared, evidence-bearing description scene; no pixels or catalogue identities.

This first migration preserves the existing bounded language validators. It
does not certify arbitrary prose: uncompiled geometry claims remain explicit
and cannot be converted into an unconstrained primitive search program.
"""
from __future__ import annotations

from copy import deepcopy
import hashlib
import math
import re


SCHEMA = 'description_scene_v1'
NUMBERS = dict(ein=1, eine=1, einen=1, einem=1, einer=1, eines=1, eins=1,
               zwei=2, drei=3, vier=4, fünf=5, sechs=6, sieben=7, acht=8,
               neun=9, zehn=10, beide=2, beiden=2)
NOUNS = (r'kreis(?:scheib(?:e|en)|es|en|e)?|rechteck(?:es|s|en|e)?|'
         r'quadrat(?:es|s|en|e)?|ellipse[n]?|dreieck(?:es|s|en|e)?|'
         r'raute[n]?|diagonale[n]?|linie[n]?|(?:quer)?strich(?:es|en|e)?|griff(?:es|s|en|e)?|kelle[n]?')
ADJECTIVE = (r'(?:quadratisch|rechteckig|elliptisch|rund|dreieckig|gleichschenklig|'
             r'gleichseitig|rechtwinklig|grau|dunkelgrau|hellgrau|rot|blau|grün|gelb|'
             r'weiss|weiß|schwarz|gefüllt|ungefüllt|klein|gross|groß|dünn|breit|'
             r'vertikal|horizontal|waagerecht|senkrecht|weiter|zusätzlich)[enrms]*')
# An unfamiliar inflected modifier must not detach a noun from its determiner
# and quantity. Retain its source text without inventing a geometric claim.
NEGATION = r'(?:ohne|nicht|kein(?:e[nrms]?)?)'
MODIFIER_BOUNDARY = (r'(?:'+NOUNS+r'|'+ '|'.join(NUMBERS)+
                    r'|'+NEGATION+r'|und|oder|mit|statt|anstelle|von|in|auf|an|zu|am|im|'
                    r'die|der|das|den|dem|des)\b')
MODIFIER = r'(?:'+ADJECTIVE+r'|(?!'+MODIFIER_BOUNDARY+r')[a-zäöüß]+(?:en|em|er|es|e))'
MENTION = re.compile(r'\b(?:(?P<determiner>die|der|das|den|des|diese[nrms]?|alle|sämtliche)\s+)?'
                     r'(?:(?P<number>'+ '|'.join(NUMBERS)+r'|[0-9]+)\s+)?'
                     r'(?:(?:je|jeweils)\s+)?'
                     r'(?P<attributes>(?:'+MODIFIER+r'\s+)*)'
                     r'(?P<noun>'+NOUNS+r')\b', re.IGNORECASE)


def _kind(noun):
    for stem, kind in (('kreis', 'circle'), ('rechteck', 'rect'), ('quadrat', 'square'),
                       ('ellipse', 'ellipse'), ('dreieck', 'triangle'), ('raute', 'rhombus'),
                       ('diagonal', 'diagonal'), ('kelle', 'composite')):
        if noun.startswith(stem):
            return kind
    return 'line'


def mask_symmetry_line_references(text):
    """An axis used to state symmetry does not declare another painted line.

    Keep offsets and any separately declared physical line unchanged. Requiring
    the symmetry predicate avoids treating ordinary horizontal lines as axes.
    """
    pattern = (r'\bsymmetr\w*\s+(?:bezüglich|in\s+bezug\s+auf|zu)\s+'
               r'(?P<axis>(?:(?:der|die|einer|eine)\s+)?'
               r'(?:horizontal|vertikal|waagerecht|senkrecht)[enrms]*\s+linie)\b')
    chars = list(text)
    for match in re.finditer(pattern,text,re.I):
        start,end = match.span('axis')
        chars[start:end] = ' '*(end-start)
    return ''.join(chars)



def mask_handle_line_appositions(text):
    """A parenthetical line explains the preceding handle, without adding one."""
    chars = list(text)
    pattern = (r'\bgriff\b[^().;!?]{0,80}\(\s*'
               r'(?:(?:eine|als)\s+)?(?:(?:(?:dunkel|hell)?(?:grau|rot|blau|grün|gelb)|'
               r'schwarz|weiss|weiß|gerad|dünn|breit|senkrecht|waagerecht|horizontal|vertikal)[enrms]*\s+){0,4}'
               r'(?P<line>linie)\s+'
               r'(?:(?:hinter|vor)\s+(?:dem|den)\s+kreis|nach\s+(?:oben|unten|links|rechts))\s*\)')
    for match in re.finditer(pattern, text, re.I):
        start, end = match.span('line')
        chars[start:end] = ' '*(end-start)
    # An explicit component definition names the already introduced handle,
    # rather than declaring a second stroke of the same composite.
    definition = (r'\bkelle\b[^.;!?()]{0,80}\bmit\s+(?P<handle>griff)\b'
                  r'[^.;!?()]{0,80}\.\s*(?:die|diese)\s+kelle\s+besteht\s+aus\s+'
                  r'(?:einem|einen|ein)\s+kreis\s+und\s+(?:einer|eine)\s+linie\b')
    for match in re.finditer(definition, text, re.I):
        start, end = match.span('handle')
        chars[start:end] = ' '*(end-start)
    return ''.join(chars)


def mask_symbol_construction_lines(text):
    """Symbol construction bars are not independently declared scene lines.

    Mask only an explicit plus/minus subject and its construction clause.
    Keep offsets and subsequent sentences (including independent lines).
    Run before removing quoted signs, which identify the owning symbol.
    """
    chars = list(text)
    for name, sign, count in (('plus', r'\+', r'(?:zwei|2)'),
                              ('minus', '[−-]', r'(?:einer|einem|einen|eine|ein|1)')):
        symbol = (r'(?:["„]'+sign+r'["“]\s*(?:-?\s*zeichen)?|'+name+
                  r'(?:\s*-?\s*zeichen)?)')
        modifiers = (r'(?:(?:horizontal|vertikal|waagerecht|waagrecht|senkrecht|'
                     r'gerad|dünn|schmal|breit|kurz|lang|abgeschnitten|gezeichnet|'
                     r'grau|dunkelgrau|hellgrau|schwarz|weiß|weiss|rot|blau|grün)[enrms]*\s+){0,6}')
        pattern = (r'\b(?:das|ein|eine|einem|einen)\s+'+symbol+
                   r'\s*,?\s*(?:(?:welches|das)\s+)?'
                   r'(?:besteht\s+aus|bestehend\s+aus|wird\s+aus)\s+'
                   r'(?P<bars>'+count+r'\s+'+modifiers+r'(?:linien|linie|strichen|strich|balken)\b)')
        for match in re.finditer(pattern, text, re.I):
            start, end = match.span('bars')
            chars[start:end] = ' '*(end-start)
    return ''.join(chars)


def shared_line_nouns(text):
    """Keep both quantities in 'two vertical and two horizontal strokes'."""
    count = r'(?:'+ '|'.join(NUMBERS)+r'|[0-9]+)'
    direction = r'(?:horizontal|vertikal|waagerecht|senkrecht)[enrms]*'
    pattern = (r'\b(?P<first>(?P<number>'+count+r')\s+(?P<attributes>'+direction+r'))'
               r'\s+und\s+'+count+r'\s+'+direction+r'\s+(?P<noun>linien|striche)\b')
    return list(re.finditer(pattern, text, re.I))


def mentions(description):
    """Offsets always refer to the supplied text, never a normalized copy."""
    text = str(description or '')
    # Replace quoted labels with spaces so their offsets and case stay intact.
    words = mask_handle_line_appositions(mask_symmetry_line_references(re.sub(
        r'"[^"\n]*"|„[^“\n]*“', lambda m: ' '*len(m[0]), mask_symbol_construction_lines(text))))
    result = []
    for match in MENTION.finditer(words):
        before = words[:match.start()]
        if re.search(r'\b'+NEGATION+r'\s*$', before, re.I):
            continue
        noun = match['noun'].casefold()
        # A diagonal gradient is paint, not a separate stroke.
        if noun.startswith('diagonal') and re.match(r'\s+(?:farb|graustufen)?verlauf\b', words[match.end():], re.I):
            continue
        number = (int(match['number']) if match['number'] and match['number'].isdigit()
                  else NUMBERS.get((match['number'] or '').casefold()))
        reference = bool(match['determiner'] or (match['number'] or '').casefold() in {'beide', 'beiden'})
        if noun == 'griff' and number is None and not reference and re.search(r'\bmit\s*$', before, re.I):
            number = 1
        from src.iCCModules.imageCompositeConverterDescriptionLanguage import normalize_description
        result.append(dict(kind=_kind(noun), noun=noun, count=number,
                           reference=reference, universal=(match['determiner'] or '').casefold() in {'alle','sämtliche'},
                           attributes=normalize_description(match['attributes'].strip().casefold()),
                           evidence=dict(start=match.start(), end=match.end(), text=text[match.start():match.end()])))
    for match in shared_line_nouns(words):
        start, end = match.span('first')
        if re.search(r'\b'+NEGATION+r'\s*$', words[:start], re.I):
            continue
        number = match['number'].casefold()
        result.append(dict(kind='line', noun=match['noun'].casefold(),
            count=int(number) if number.isdigit() else NUMBERS[number], reference=False, universal=False,
            attributes=match['attributes'].casefold(),
            evidence=dict(start=start, end=end, text=text[start:end],
                          shared_noun=dict(start=match.start('noun'),end=match.end('noun'),text=match['noun']))))
    return sorted(result, key=lambda claim: claim['evidence']['start'])


def inventory_analysis(description, legacy_inventory):
    """Reconcile grammatical identities without changing legacy motif contracts.

    Definite references cannot enlarge an earlier declaration. Shape adjectives
    on a composite head and genitive primitive nouns are general constructions,
    independent of a symbol family or a particular sentence.
    """
    description = str(description or '')
    found = mentions(description)
    inventory = dict(legacy_inventory)
    issues, declared = [], {}
    replaced = {_kind(m[2].casefold()) for m in re.finditer(
        r'\b('+NOUNS+r')\s+(?:anstelle von|statt(?:\s+eines)?)\s+(?:dem\s+|einem\s+)?('+NOUNS+r')\b',
        description, re.I)}
    for mention in found:
        kind, count = mention['kind'], mention['count']
        if kind == 'composite' or count is None:
            continue
        if mention['reference']:
            if kind in declared and declared[kind] != count:
                issues.append(dict(code='conflicting_reference_count', kind=kind,
                                   declared=declared[kind], referenced=count, evidence=mention['evidence']))
            # A reference is not an additional declaration, even if it disagrees.
        else:
            declared[kind] = declared.get(kind, 0)+count
    for kind, count in declared.items():
        if any(m['kind'] == kind and m['reference'] and m['count'] is not None for m in found):
            inventory[kind] = count

    composites = [m for m in found if m['kind'] == 'composite' and not m['reference']]
    head_totals = {}
    for mention in composites:
        shapes = {kind for adjective, kind in (('quadratisch', 'square'), ('rechteckig', 'rect'),
                  ('elliptisch', 'ellipse'), ('rund', 'circle'), ('dreieckig', 'triangle'))
                  if re.search(r'\b'+adjective, mention['attributes'])}
        if len(shapes) > 1:
            issues.append(dict(code='conflicting_composite_head', evidence=mention['evidence']))
            continue
        if shapes:
            kind = next(iter(shapes))
            count = mention['count'] or 1
            head_totals[kind] = head_totals.get(kind, 0)+count
            inventory[kind] = max(head_totals[kind]+declared.get(kind, 0), inventory.get(kind, 0))
            # Remove only the circular head implied by the legacy expansion;
            # independently declared circles remain scene objects.
            if kind != 'circle' and not any(m['kind'] == 'circle' and not m['reference'] for m in found):
                inventory.pop('circle', None)
    if head_totals:
        independent_lines = sum(m['count'] or 1 for m in found
                                if m['kind']=='line' and not m['reference'] and not m['noun'].startswith('griff'))
        if re.search(r'\b'+NEGATION+r'\s+(?:einen?\s+)?griff\b', description, re.I):
            if independent_lines:
                inventory['line'] = independent_lines
            else:
                inventory.pop('line', None)
        else:
            inventory['line'] = max(sum(head_totals.values())+independent_lines, inventory.get('line', 0))
    # A genitive identifies a previously declared object, or introduces its
    # identity when it was only described through one of its owned components.
    for mention in found:
        if (mention['kind'] not in {'composite', 'diagonal', 'line'} and mention['reference']
                and (mention['kind'] not in replaced or mention['kind'] in declared)):
            inventory.setdefault(mention['kind'], mention['count'] or 1)
    return dict(inventory=inventory, mentions=found, issues=issues)


def triangle_claims(description, count):
    """Bind adjectives to declared instances, not every object of that kind."""
    if not count:
        return [], []
    declarations, references, issues = [], [], []
    for mention in mentions(description):
        if mention['kind'] != 'triangle':
            continue
        claim = dict(isosceles=bool(re.search(r'\bgleichschenklig', mention['attributes'])),
                     equilateral=bool(re.search(r'\bgleichseitig', mention['attributes'])))
        if mention['reference']:
            references.append((mention,claim))
        else:
            declarations.extend(dict(claim) for _ in range(min(64,mention['count'] or 1)))
            if mention['count'] is None and mention['noun'].endswith(('e','en')) and any(claim.values()) and count>1:
                issues.append(dict(code='unresolved_triangle_attribute_scope', evidence=mention['evidence']))
    if len(declarations)>count and any(any(c.values()) for c in declarations):
        issues.append(dict(code='unresolved_triangle_attribute_scope'))
    claims = declarations[:count]
    claims.extend(dict(isosceles=False,equilateral=False) for _ in range(count-len(claims)))
    for mention, claim in references:
        positive = [key for key,value in claim.items() if value]
        if not positive:
            continue
        if mention['universal'] or mention['count']==count or count==1:
            for obj in claims:
                obj.update({key:True for key in positive})
        else:
            matching = [c for c in claims if all(c[key] for key in positive)]
            if not matching or (mention['count'] is not None and len(matching)!=mention['count']):
                issues.append(dict(code='unresolved_triangle_attribute_scope', evidence=mention['evidence']))
    return claims, issues


def unresolved_contact(description, relations):
    """One understood contact must not suppress unrelated contact clauses."""
    text = re.sub(r'"[^"\n]*"|„[^“\n]*“', lambda m: ' '*len(m[0]), description)
    chars = list(text)
    for relation in relations:
        if relation['kind'] not in {'coincident','vertices_on_circle','attached'}:
            continue
        for evidence in relation.get('evidence', []):
            start,end = evidence['start'],evidence['end']
            chars[start:end] = ' '*(end-start)
    remaining = ''.join(chars)
    for match in re.finditer(r'\bberühr\w*|\bgemeinsam\w*\s+spitze', remaining, re.I):
        if not re.search(r'\b(?:nicht|kein\w*|ohne)\s*$', remaining[:match.start()], re.I):
            return True
    return False


def description_scene(description, assertions, program=None):
    """One serializable contract consumed by selection, search and export.

    Legacy assertions remain attached as named checks, not reinterpreted as
    proof that every sentence has been translated. This explicit migration
    boundary is part of the report.
    """
    description = str(description or '')
    inventory = assertions.get('objects', {})
    analysis = inventory_analysis(description, inventory)
    objects, groups, relations = [], [], []
    if sum(inventory.values()) > 64:
        return dict(schema=SCHEMA, source=dict(text=description,
                    sha256=hashlib.sha256(description.encode('utf-8')).hexdigest()), objects=[], inventory=dict(inventory),
                    groups=[], relations=[], paint_claims=[], issues=[dict(code='inventory_too_large')],
                    uncompiled_relations=[], translation_status='needs_review', coverage='inventory limit')
    triangle_constraints, triangle_issues = triangle_claims(description,inventory.get('triangle',0))
    paint_modes, paint_issues = {}, []
    for claim in assertions.get('scoped_paint', []):
        if claim['claim'] == 'unresolved_paint_scope':
            paint_issues.append(dict(code='unresolved_paint_scope', kind=claim['kind']))
        if claim['claim'] == 'primitive_paint':
            for index in claim['indices']:
                if claim['fill'] != 'unspecified':
                    paint_modes.setdefault((claim['kind'],index), set()).add(claim['fill'])
    if any(len(modes)>1 or 'conflicting' in modes for modes in paint_modes.values()):
        paint_issues.append(dict(code='conflicting_paint_claims'))
    for kind, count in inventory.items():
        evidence = [m['evidence'] for m in analysis['mentions'] if m['kind'] == kind]
        if kind == 'text':
            evidence = [dict(start=m.start(), end=m.end(), text=m[0])
                        for m in re.finditer(r'"[^"\n]*"|„[^“\n]*“', description)
                        if m[0][1:-1] in assertions.get('labels', [])]
        if not evidence:
            evidence = [m['evidence'] for m in analysis['mentions'] if m['kind'] == 'composite']
        for index in range(count):
            obj = dict(id=f'{kind}_{index}', kind=kind, evidence=deepcopy(evidence),
                       evidence_status='direct' if evidence else 'legacy_expansion')
            if kind == 'triangle':
                obj.update(triangle_constraints[index])
            objects.append(obj)
    # Ownership is only unambiguous with a single declared parent. Multiple
    # candidates are recorded as unresolved instead of choosing by raster fit.
    parents = [o for o in objects if o['kind'] in {'square', 'rect', 'rhombus'}]
    diagonals = [o for o in objects if o['kind'] == 'diagonal']
    words = re.sub(r'"[^"\n]*"|„[^“\n]*“', '', description).casefold()
    deferred = []
    encoded_strokes = bool(re.search(r'\b(?:abgeschnitten|beschnitten|begrenzt|doppellinie|hohl)\w*\b', words)
                           or assertions.get('hollow_cross_panel') or assertions.get('partitioned_rhombus'))
    if diagonals:
        if len(parents)==1 and len(diagonals)==2 and parents[0]['evidence_status']=='legacy_expansion':
            # A composite's expanded parts are not a statement that its two
            # sloping strokes join opposite corners of the expanded frame.
            # Keep that boundary explicit; the composite's native fitter owns
            # these parts, without forcing a fictitious corner construction.
            deferred.append(dict(kind='diagonal_ownership',
                objects=[parents[0]['id'],*[o['id'] for o in diagonals]],
                reason='legacy_expanded_parent',evidence=deepcopy([e for o in diagonals for e in o['evidence']])))
        elif len(parents) == 1 and len(diagonals) == 2:
            for index, diagonal in enumerate(diagonals):
                diagonal['owner'] = parents[0]['id']
                relation = dict(kind='diagonal', objects=[parents[0]['id'], diagonal['id']],
                                corners=[index, index+2], evidence=diagonal['evidence'])
                if encoded_strokes:
                    deferred.append(dict(relation, reason='legacy_clipped_or_composite_stroke'))
                else:
                    relations.append(relation)
            groups.append(dict(id='diagonal_group_0', owner=parents[0]['id'],
                               objects=[o['id'] for o in diagonals]))
    if program:
        # Map by kind and occurrence, not incidental ordering of dictionaries.
        indices, mapping = {}, {}
        for obj in program['objects']:
            kind = obj['kind']; index = indices.get(kind, 0); indices[kind] = index+1
            mapping[obj['id']] = f'{kind}_{index}'
            if obj.get('side'):
                target = next((o for o in objects if o['id']==mapping[obj['id']]),None)
                if target is not None:
                    target['side'] = obj['side']
        for relation in program['relations']:
            relations.append(dict(deepcopy(relation), objects=[mapping[k] for k in relation['objects']],
                                  evidence=[dict(start=0, end=len(description), text=description)]))
    triangles = [o['id'] for o in objects if o['kind']=='triangle']
    from src.iCCModules.imageCompositeConverterDescriptionClauses import subject_clauses
    for clause in subject_clauses(description):
        text = re.sub(r'"[^"\n]*"|„[^“\n]*“', '', clause['text']).casefold()
        if (len(triangles) in {2,3} and re.search(r'\bdreieck\w*', text)
                and re.search(r'\bgemeinsam\w*\s+spitze|\bspitz\w*[^.]*berühr\w*|\bberühr\w*[^.]*spitz\w*|\b(?:an|in)\s+einem\s+punkt\s+berühr\w*', text)
                and not re.search(r'\b(?:nicht|kein\w*|ohne)\b', text)):
            for other in triangles[1:]:
                if not any(r['kind']=='coincident' and r['objects']==[triangles[0],other] for r in relations):
                    relations.append(dict(kind='coincident', objects=[triangles[0],other], anchors=['apex','apex'],
                                          evidence=[dict(start=clause['start'],end=clause['end'],text=clause['text'])]))
    issues = analysis['issues']+triangle_issues+paint_issues
    if diagonals and (len(parents) != 1 or len(diagonals) != 2):
        issues.append(dict(code='unresolved_diagonal_ownership', evidence=[o['evidence'] for o in diagonals]))
    from src.iCCModules.imageCompositeConverterSceneConstraints import symmetry_axes, orientations, corner_attachment, unresolved_symmetry, axial_relations
    axes = symmetry_axes(description,objects)
    issues.extend(orientations(description,objects))
    if any(o.get('tip_direction_conflict') for o in objects):
        issues.append(dict(code='conflicting_tip_direction'))
    relations.extend(corner_attachment(description,objects))
    relations.extend(axial_relations(description,objects))
    # Interior writing and a rim attachment describe relationships between
    # primitives, independently of paint vocabulary or a symbol family.
    circles = [o for o in objects if o['kind']=='circle']
    triangles_in_circle = [o for o in objects if o['kind']=='triangle']
    contact_text = re.sub(r'"[^"\n]*"|„[^“\n]*“', lambda m: ' '*len(m[0]), description)
    triangle_contacts = [m for m in re.finditer(
        r'(?i:(?:die|alle) (?:drei )?(?:spitzen|ecken) des dreiecks? berühren den kreisrand'
        r'|\bim kreis eingeschrieben ist (?:ein )?dreieck\b'
        r'|\bdreieck\s*,?\s*(?:welches|das)\s+den kreisrand mit den (?:drei )?(?:spitzen|ecken) berührt\b)',
        contact_text) if not re.search(r'\b(?:nicht|kein\w*)\s*$', contact_text[:m.start()], re.I)]
    if triangle_contacts and len(circles) == len(triangles_in_circle) == 1:
        relations.append(dict(kind='vertices_on_circle',
                              objects=[circles[0]['id'], triangles_in_circle[0]['id']],
                              evidence=[dict(start=m.start(),end=m.end(),text=m[0]) for m in triangle_contacts]))
    lines = [o for o in objects if o['kind']=='line']
    labels = [o for o in objects if o['kind']=='text']
    handle = re.search(
        r'(?i:\bvon der gemeinsam\w* spitze führt\b[^.]*?\bgriff\b[^.]*?'
        r'\bzur (linken|rechten|oberen|unteren) seite\b[^.]*?\b(?:kreisscheibe|kreis)\b)', description)
    if handle and len(circles)==len(lines)==1 and len(triangles) in {2,3}:
        evidence=[dict(start=handle.start(),end=handle.end(),text=handle[0])]
        direction=dict(linken=math.pi,rechten=0.,oberen=-math.pi/2,unteren=math.pi/2)[handle[1].casefold()]
        relations.append(dict(kind='attached',objects=[circles[0]['id'],lines[0]['id']],
                              direction=direction,evidence=evidence))
        relations.append(dict(kind='coincident',objects=[lines[0]['id'],triangles[0]],
                              anchors=['end','apex'],evidence=evidence))
    box_handle = re.search(
        r'(?i:\bvon der gemeinsam\w* spitze führt\b[^.]*?\bgriff\b[^.]*?'
        r'\bzur (linken|rechten|oberen|unteren) seite\b[^.]*?\b(quadrat\w*|rechteck\w*)\b)',description)
    if box_handle and not re.search(r'\b(?:kein\w*|ohne|nicht)\b',box_handle[0],re.I):
        kind = 'square' if box_handle[2].casefold().startswith('quadrat') else 'rect'
        parents = [o for o in objects if o['kind']==kind]
        if len(parents)==len(lines)==1 and len(triangles) in {2,3}:
            side = dict(linken='left',rechten='right',oberen='top',unteren='bottom')[box_handle[1].casefold()]
            evidence = [dict(start=box_handle.start(),end=box_handle.end(),text=box_handle[0])]
            relations.append(dict(kind='coincident',objects=[parents[0]['id'],lines[0]['id']],
                                  anchors=[side,'start'],evidence=evidence))
            relations.append(dict(kind='coincident',objects=[lines[0]['id'],triangles[0]],
                                  anchors=['end','apex'],evidence=evidence))
    attachment = re.search(r'(?i:\bdie linie setzt (rechts|links|oben|unten) am kreisrand an\b)', description)
    if attachment and (len(circles)!=1 or len(lines)!=1):
        issues.append(dict(code='unresolved_circle_attachment_scope'))
    if labels and len(circles)!=1 and re.search(r'(?i:im (?:inneren des kreises|kreis)|in den kreis|in der kelle)',description):
        issues.append(dict(code='unresolved_interior_text_scope'))
    if len(circles)==1:
        for match in re.finditer(r'(?i:im (?:inneren des kreises|kreis)|in den kreis|in der (?:kelle|kreisscheibe)) (?i:ist|wird) '
                                 r'(?:(?i:ein |der buchstabe ))?["\u201e]([^"\u201c]+)["\u201c] (?i:(?:hinein)?geschrieben)', description):
            index = next((i for i,label in enumerate(assertions.get('labels',[])) if label==match[1]),None)
            if index is not None and index<len(labels):
                relation = dict(kind='inside',objects=[circles[0]['id'],labels[index]['id']])
                if not any(all(r.get(k)==v for k,v in relation.items()) for r in relations):
                    relations.append(dict(relation,evidence=[dict(start=match.start(),end=match.end(),text=match[0])]))
        if len(lines)==1:
            directions = dict(rechts=0.,links=math.pi,oben=-math.pi/2,unten=math.pi/2)
            claims = []
            if attachment:
                claims.append((attachment,directions[attachment[1].casefold()]))
            # Expand the composite noun once in the description compiler, even
            # when paint qualifiers prevent the minimal scene grammar matching.
            kelle = re.search(r'(?i:\bkelle\b)',description)
            directed_handle = re.search(
                r'(?i:\bgriff\b[^.()]{0,55}?\b(?:nach|gegen)\s+(rechts|links|oben|unten)\b)', description)
            if kelle or (directed_handle and not any(
                    r['kind']=='attached' and r['objects']==[circles[0]['id'],lines[0]['id']]
                    for r in relations)):
                handle = directed_handle or re.search(r'(?i:\b(?:griff|linie)\s+(?:(?:nach|gegen)\s+)?(rechts|links|oben|unten)\b)',description)
                claims.append((handle or kelle,directions[handle[1].casefold()] if handle else None))
            for match,direction in claims:
                relation = dict(kind='attached',objects=[circles[0]['id'],lines[0]['id']],direction=direction)
                if not any(all(r.get(k)==v for k,v in relation.items()) for r in relations):
                    relations.append(dict(relation,evidence=[dict(start=match.start(),end=match.end(),text=match[0])]))
    from src.iCCModules.imageCompositeConverterScopedFrames import parallel_frame_claims,unresolved_parallel
    frame_claims=parallel_frame_claims(description,objects)
    from src.iCCModules.imageCompositeConverterSceneConstraints import _axis_scope_text
    paint_scope_words = _axis_scope_text(description)
    from src.iCCModules.imageCompositeConverterSurfaceRelations import overlap_claims
    overlap, pending_overlap = overlap_claims(description, objects)
    relations.extend(overlap)
    uncompiled = []
    for name, pattern in (('symmetry', r'\bsymmetr\w*|\bformsymmetrie\b|\bspiegelachse\w*'), ('parallel', r'\bparallel\w*'),
                          ('contact', r'\bberühr\w*|\bgemeinsam\w*\s+spitze'),
                          ('occlusion', r'\büberdeck\w*|\büberlapp\w*'),
                          ('paint_symmetry', r'\b(?:farbe|farbgebung)\b[^.;]*\bsymmetr\w*|\bfarbsymmetrie\b')):
        pending=(pending_overlap if name=='occlusion' else bool(re.search(pattern, paint_scope_words)) if name=='paint_symmetry' else
                 unresolved_symmetry(description,axes,relations) if name=='symmetry' else
                 unresolved_parallel(description,frame_claims) if name=='parallel' else unresolved_contact(description,relations))
        if pending and not (
                name == 'symmetry' and assertions.get('symmetric_circle_lines') or
                name == 'symmetry' and assertions.get('anchor_relations', {}).get('symmetry') or
                name == 'parallel' and assertions.get('hollow_cross_panel') or
                name == 'contact' and assertions.get('symmetric_circle_lines', {}).get('touches_rim')):
            uncompiled.append(name)
    from src.iCCModules.imageCompositeConverterDescriptionClauses import half_turn_variant_span
    half_turn = half_turn_variant_span(description)
    if half_turn:
        for relation in relations:
            if (relation['kind']=='attached' and relation.get('direction') is not None
                    and relation.get('evidence')
                    and all(e['end']<=half_turn[0] for e in relation['evidence'])):
                # Compile the final pose, just as the native renderer does.
                # Claims stated after the variant directive are already final.
                relation['direction'] = (relation['direction']+math.pi) % (2*math.pi)
    return dict(schema=SCHEMA, source=dict(text=description,
                sha256=hashlib.sha256(description.encode('utf-8')).hexdigest()),
                objects=objects, inventory=dict(inventory), groups=groups, relations=relations, symmetry_axes=axes,
                paint_claims=deepcopy(assertions.get('scoped_paint', [])), issues=issues,
                uncompiled_relations=uncompiled, deferred_relations=deferred,native_relations=frame_claims,
                native_hollow_cross=assertions.get('hollow_cross_outline','diamond') if assertions.get('hollow_cross_panel') else None,
                translation_status='needs_review' if issues or uncompiled or deferred else 'bounded',
                coverage='native inventory and listed relations; legacy style validators remain required')


def scene_search_program(scene, fallback):
    """Preserve all understood relationships in the general search branch."""
    if any(issue['code'].startswith('conflicting_') for issue in scene['issues']):
        return None
    result = deepcopy(fallback)
    # Scene identity is stable across selection, proposals and validation.
    result['description_scene'] = deepcopy(scene)
    result['paint_claims'] = deepcopy(scene.get('paint_claims', []))
    result['symmetry_axes'] = deepcopy(scene.get('symmetry_axes',[]))
    result['relation_support'] = ('partial' if scene['issues'] or scene['uncompiled_relations']
                                  or scene.get('deferred_relations') else 'bounded')
    ambiguous_triangles = any(issue['code'] == 'unresolved_triangle_attribute_scope'
                              for issue in scene['issues'])
    indices, identifiers = {}, {}
    for obj in result['objects']:
        kind = 'diagonal' if obj.get('role')=='diagonal' else obj['kind']
        index = indices.get(kind,0); indices[kind] = index+1
        identifiers[f'{kind}_{index}'] = obj['id']
        if obj['kind']=='triangle':
            claim = next(o for o in scene['objects'] if o['id']==f'{kind}_{index}')
            obj['equilateral'] = claim.get('equilateral',False) and not ambiguous_triangles
            obj['isosceles'] = claim.get('isosceles',False) and not ambiguous_triangles
        claim = next((o for o in scene['objects'] if o['id']==f'{kind}_{index}'),{})
        if 'orientation' in claim:
            obj['orientation'] = claim['orientation']
        if 'tip_direction' in claim:
            obj['tip_direction'] = claim['tip_direction']
        if 'side' in claim:
            obj['side'] = claim['side']
    for relation in scene['relations']:
        plain = {k:deepcopy(v) for k,v in relation.items() if k != 'evidence'}
        plain['objects'] = [identifiers[key] for key in plain['objects']]
        if plain not in result['relations']:
            result['relations'].append(plain)
    if not any(r['kind'] == 'diagonal' for r in scene['relations']):
        return result
    for claim in scene['objects']:
        if claim.get('owner'):
            target = next(o for o in result['objects'] if o['id'] == identifiers[claim['id']])
            target['owner'] = identifiers[claim['owner']]
    return result


def rebind_inherited_scene(description, assertions, parent_assertions):
    """Rebind alias overrides after merging inventories, retaining source IDs."""
    scene = description_scene(description, assertions, assertions.get('primitive_program'))
    rotation_override = re.search(r'\b(?:90|180|270)\s*°?[^.]{0,35}\bgedreht\b', description, re.I)
    if rotation_override and re.search(r'\b(?:nicht|ohne|kein\w*)\s*$', description[:rotation_override.start()], re.I):
        rotation_override = None
    parent = parent_assertions.get('description_scene')
    if parent:
        scene['inherited_sources'] = [deepcopy(parent['source']), *deepcopy(parent.get('inherited_sources', []))]
        previous = {o['id']:o for o in parent['objects']}
        for obj in scene['objects']:
            if not obj['evidence'] and obj['id'] in previous:
                obj['evidence'] = [dict(deepcopy(e), source_sha256=e.get('source_sha256',parent['source']['sha256']))
                                   for e in previous[obj['id']]['evidence']]
                obj['evidence_status'] = 'inherited'
        for relation in scene['relations']:
            previous_relation = next((r for r in parent['relations'] if
                {k:v for k,v in r.items() if k != 'evidence'} ==
                {k:v for k,v in relation.items() if k != 'evidence'}), None)
            if previous_relation:
                relation['evidence'] = [dict(deepcopy(e), source_sha256=e.get('source_sha256',parent['source']['sha256']))
                                        for e in previous_relation['evidence']]
        scene['uncompiled_relations'] = sorted(set(scene['uncompiled_relations']+parent['uncompiled_relations']))
        # Rebuilding from an override's text cannot rediscover relationships
        # stated only in the donor. Preserve their full predicates and source
        # evidence when the inventory still identifies the same objects.
        stable_inventory = scene['inventory'] == parent['inventory']
        for relation in parent['relations']:
            inherited = deepcopy(relation)
            for evidence in inherited.get('evidence', []):
                evidence.setdefault('source_sha256', parent['source']['sha256'])
            if not stable_inventory:
                scene.setdefault('deferred_relations', []).append(dict(
                    inherited, reason='changed_inherited_inventory'))
                scene['uncompiled_relations'] = sorted(set(
                    scene['uncompiled_relations'] + ['inherited_' + relation['kind']]))
            else:
                predicate = {k:v for k,v in inherited.items() if k != 'evidence'}
                incompatible = [r for r in scene['relations'] if r['kind'] == inherited['kind']
                                and r['objects'] == inherited['objects']
                                and any(r.get(key) is not None and inherited.get(key) is not None
                                        and r[key] != inherited[key]
                                        for key in ('anchors', 'corners', 'direction'))]
                if (incompatible and inherited['kind']=='attached'
                        and rotation_override):
                    # An explicit quarter-turn override owns the new handle
                    # direction; other inherited predicates remain binding.
                    continue
                if incompatible:
                    scene['issues'].append(dict(code='conflicting_inherited_relation',
                        inherited=deepcopy(inherited), overrides=deepcopy(incompatible)))
                if not any({k:v for k,v in r.items() if k != 'evidence'} == predicate
                           for r in scene['relations']):
                    scene['relations'].append(inherited)
        if stable_inventory:
            for obj in scene['objects']:
                if obj['evidence_status'] == 'inherited':
                    for key in ('owner', 'isosceles', 'equilateral', 'orientation', 'side'):
                        if key in previous[obj['id']]:
                            obj[key] = deepcopy(previous[obj['id']][key])
            for group in parent.get('groups', []):
                if group not in scene['groups']:
                    scene['groups'].append(deepcopy(group))
            scene['deferred_relations'] = [r for r in scene.get('deferred_relations', []) if not (
                r.get('reason') == 'legacy_expanded_parent' and
                all(any(known['kind'] == 'diagonal' and known['objects'] == [r['objects'][0], child]
                        for known in scene['relations']) for child in r['objects'][1:]))]
        scene.setdefault('deferred_relations', []).extend(deepcopy(parent.get('deferred_relations', [])))
        from src.iCCModules.imageCompositeConverterScopedFrames import KIND
        for relation in parent.get('native_relations',[]):
            if relation['kind']!=KIND:
                continue
            if scene['inventory']!=parent['inventory']:
                scene['uncompiled_relations']=sorted(set(scene['uncompiled_relations']+['parallel']))
            else:
                inherited=deepcopy(relation)
                for evidence in inherited['evidence']:
                    evidence.setdefault('source_sha256',parent['source']['sha256'])
                scene.setdefault('native_relations',[]).append(inherited)
        if parent.get('symmetry_axes'):
            if scene['inventory']==parent['inventory']:
                scene['symmetry_axes'] = deepcopy(parent['symmetry_axes'])
                for axis in scene['symmetry_axes']:
                    for evidence in axis['evidence']:
                        evidence.setdefault('source_sha256',parent['source']['sha256'])
            else:
                # The inherited axis names the parent's objects. A changed
                # inventory needs scoped inheritance, not an invented global
                # axis over newly added labels/objects.
                scene['uncompiled_relations'] = sorted(set(scene['uncompiled_relations']+['symmetry']))
        scene['issues'].extend(deepcopy(parent['issues']))
        scene['translation_status'] = ('needs_review' if scene['issues'] or scene['uncompiled_relations']
                                       or scene.get('deferred_relations') else 'bounded')
    return scene


def native_scene_geometry(svg, viewport=None, *, ignore_canvas_background=False, split_open_paths=False, include_nodes=False,
                          include_canvas_background=False):
    """Read native displayed primitives, including inherited SVG transforms."""
    import math
    import numpy as np
    from xml.etree import ElementTree as ET
    from src.iCCModules.imageCompositeConverterArrowAssertions import _compose, _transform
    from src.iCCModules.imageCompositeConverterRepresentation import EXCLUDED, path_points, _vertices
    from src.iCCModules.imageCompositeConverterSvgStyles import inline_simple_svg_styles

    root = ET.fromstring(inline_simple_svg_styles(svg))
    from PIL import ImageColor
    gradient_colors = {}
    for gradient in root.iter():
        if gradient.tag.rsplit('}',1)[-1] not in {'linearGradient','radialGradient'}:
            continue
        colors = []
        try:
            for stop in gradient:
                if stop.tag.rsplit('}',1)[-1]=='stop':
                    opacity = stop.get('stop-opacity','1')
                    if float(opacity.removesuffix('%')) <= 0:
                        colors = []
                        break
                    rgb = ImageColor.getrgb(stop.get('stop-color','black'))
                    if len(rgb)!=3:
                        colors = []
                        break
                    colors.append(np.asarray(rgb,dtype=float)/255)
        except (ValueError,TypeError):
            colors = []
        gradient_colors[gradient.get('id')] = colors
    mapping = (1.,0.,0.,1.,0.,0.)
    view = None
    if viewport is not None:
        from src.iCCModules.imageCompositeConverterCanvas import _dimensions, _mapping
        width,height,view = _dimensions(root,*viewport)
        sx,sy,ox,oy = _mapping(root,width,height,view)
        mapping = (sx,0.,0.,sy,ox,oy)
    shapes = []
    def visit(node, parent=(1., 0., 0., 1., 0., 0.), inherited=None, opacity=1.):
        tag = node.tag.rsplit('}', 1)[-1]
        if tag in EXCLUDED or node.get('display')=='none':
            return
        style = dict(inherited or {'fill':'black', 'stroke':'none', 'stroke-width':'1',
                                  'stroke-dasharray':'none','stroke-opacity':'1','fill-opacity':'1','visibility':'visible',
                                  'stroke-linecap':'butt','font-size':'16','font-family':'Arial',
                                  'font-weight':'400','text-anchor':'start'})
        for key in style:
            if node.get(key,'inherit')!='inherit':
                style[key]=node.get(key)
        value=node.get('opacity','1')
        opacity*=float(value.removesuffix('%'))/(100 if value.endswith('%') else 1)
        if not math.isfinite(opacity):
            raise ValueError('invalid_opacity')
        if opacity<=0:
            return
        matrix = _compose(parent, _transform(node.get('transform', '')))
        a,b,c,d,tx,ty = matrix
        before = len(shapes)
        def mapped(points):
            result = np.asarray(points, dtype=float) @ np.array([[a,b],[c,d]]) + [tx,ty]
            if not np.isfinite(result).all():
                raise ValueError('nonfinite_geometry')
            return result
        if tag == 'circle':
            center = mapped([[float(node.get('cx', 0)), float(node.get('cy', 0))]])[0]
            radius = float(node.get('r', 0))*math.hypot(a,b)
            if not math.isfinite(radius) or radius <= 0:
                raise ValueError('invalid_circle')
            if abs(math.hypot(a,b)-math.hypot(c,d)) > 1e-7 or abs(a*c+b*d) > 1e-7:
                raise ValueError('deformed_circle')
            shapes.append(dict(kinds={'circle'}, center=center, radius=radius))
        elif tag == 'ellipse':
            center = mapped([[float(node.get('cx',0)),float(node.get('cy',0))]])[0]
            rx,ry = float(node.get('rx',0)),float(node.get('ry',0))
            if not math.isfinite(rx+ry) or min(rx,ry)<=0:
                raise ValueError('invalid_ellipse')
            axes = np.array([[rx*a,rx*b],[ry*c,ry*d]])
            lengths = np.linalg.norm(axes, axis=1)
            circular = abs(lengths[0]-lengths[1]) < 1e-7 and abs(np.dot(*axes)) < 1e-7
            shapes.append(dict(kinds={'ellipse', 'circle'} if circular else {'ellipse'}, center=center,
                               ellipse_axes=axes, **({'radius': float(lengths[0])} if circular else {})))
        elif tag == 'text':
            from src.iCCModules.imageCompositeConverterTextGeometry import text_bounds
            size = float(style['font-size'].removesuffix('px'))
            label = ''.join(node.itertext())
            weight = style['font-weight']
            weight = 700 if weight=='bold' else 400 if weight=='normal' else int(weight)
            x0,y0,x1,y1 = text_bounds(label,size,style['font-family'],weight,style['text-anchor'])
            corners = mapped(np.array([[x0,y0],[x1,y0],[x1,y1],[x0,y1]])+
                             [float(node.get('x',0)),float(node.get('y',0))])
            center = corners.mean(axis=0)
            shapes.append(dict(kinds={'text'},label=label,center=center,corners=corners,
                               radius=float(np.linalg.norm(corners-center,axis=1).max())))
        elif tag in {'line', 'rect', 'path', 'polygon', 'polyline'}:
            neutral_background = node.get('fill', '').casefold() in {'white', '#fff', '#ffffff'}
            # An undeclared full-canvas backing is not motif geometry. Its
            # measured JPEG color may be off-white; including it would move
            # a translated motif's mirror axis to the canvas centre.
            canvas_background = (ignore_canvas_background
                                 and float(node.get('x', '0')) == 0
                                 and float(node.get('y', '0')) == 0)
            background = (tag == 'rect' and (neutral_background or canvas_background)
                          and node.get('width') == root.get('width') and node.get('height') == root.get('height')
                          and style['stroke'] == 'none')
            if tag=='rect' and view is not None and style['stroke']=='none' and (neutral_background or ignore_canvas_background):
                x,y,w,h = [float(node.get(key,0)) for key in ('x','y','width','height')]
                background |= x<=view[0] and y<=view[1] and x+w>=view[0]+view[2] and y+h>=view[1]+view[3]
            if not background or include_canvas_background:
                paths = path_points(node)
                if tag == 'line':
                    paths = [(np.array([[float(node.get(k, 0)) for k in ('x1','y1')],
                                        [float(node.get(k, 0)) for k in ('x2','y2')]]), False)]
                elif tag == 'rect':
                    x,y,w,h = [float(node.get(k, 0)) for k in ('x','y','width','height')]
                    paths = [(np.array([[x,y],[x+w,y],[x+w,y+h],[x,y+h]]), True)]
                for points, closed in paths:
                    local_points = _vertices(np.asarray(points,dtype=float), closed)
                    points = _vertices(mapped(points), closed)
                    if split_open_paths and not closed and len(points)>2:
                        for start,end in zip(points,points[1:]):
                            segment=np.array([start,end])
                            shapes.append(dict(kinds={'line','diagonal'},points=segment,center=segment.mean(axis=0)))
                        continue
                    kinds = set()
                    if not closed and len(points) == 2:
                        kinds = {'line', 'diagonal'}
                    elif closed and len(points) == 3:
                        kinds = {'triangle'}
                    elif closed and len(points) == 4:
                        edges = np.roll(points, -1, axis=0)-points
                        lengths = np.linalg.norm(edges, axis=1)
                        if min(lengths) > 0:
                            unit = edges/lengths[:,None]
                            if abs(unit[0]@unit[1]) < 1e-5 and np.max(abs(unit[:2]+unit[2:])) < 1e-5:
                                kinds = {'rect'}
                                if np.ptp(lengths) < 1e-5:
                                    kinds.add('square')
                            if np.ptp(lengths) < 1e-5:
                                kinds.add('rhombus')
                    if closed and len(points)>=3 and not kinds:
                        # Retain a sheared quadrilateral for connectivity,
                        # without certifying it as a geometric rectangle.
                        kinds={'polygon'}
                    if kinds:
                        shape = dict(kinds=kinds, points=points, center=points.mean(axis=0))
                        if ('rect' in kinds and max(lengths)>3*min(lengths)
                                and style['fill'].casefold() not in {'none','transparent'}):
                            # A painted rectangular strip is also a straight
                            # shaft. Keep its footprint and physical identity;
                            # relation matching may use its longitudinal axis.
                            short = int(np.argmin(lengths))
                            shape['line_points'] = np.array([
                                (points[short]+points[(short+1)%4])/2,
                                (points[(short+2)%4]+points[(short+3)%4])/2])
                        if kinds & {'rect','square'} and style['stroke'].casefold() not in {'none','transparent'}:
                            half = float(style['stroke-width'].removesuffix('px'))/2
                            if math.isfinite(half) and half>0:
                                # A diagonal can end on the inner ink edge of
                                # the parent's corner, rather than its stroke
                                # centreline. Use that actual local footprint,
                                # transformed with the parent, not a pixel gap.
                                axes = []
                                for i, corner in enumerate(local_points):
                                    adjacent = local_points[[(i-1)%4,(i+1)%4]]-corner
                                    unit = adjacent/np.linalg.norm(adjacent,axis=1)[:,None]
                                    axes.append(half*unit@np.array([[a,b],[c,d]]))
                                shape['corner_ink_axes'] = axes
                        shapes.append(shape)
        width = float(style['stroke-width'].removesuffix('px'))
        if not math.isfinite(width) or width<0:
            raise ValueError('invalid_stroke_width')
        linear = np.array([[a,b],[c,d]])
        for shape in shapes[before:]:
            if node.get('data-residual-key') is not None:
                shape['residual_key']=node.get('data-residual-key')
            shape['stroke_tensor'] = width**2*linear.T@linear
            shape['paint']=dict(style)
            match = re.fullmatch(r'url\(#([^)]*)\)', style['fill'])
            if match:
                shape['fill_colors'] = gradient_colors.get(match[1], [])
            if include_nodes:
                shape['_node'] = node
            fill_opacity=style['fill-opacity']
            shape['fill_opacity']=opacity*float(fill_opacity.removesuffix('%'))/(100 if fill_opacity.endswith('%') else 1)
            stroke_opacity=style['stroke-opacity']
            shape['stroke_opacity']=opacity*float(stroke_opacity.removesuffix('%'))/(100 if stroke_opacity.endswith('%') else 1)
            shape['paint_visible']=style['visibility'] not in {'hidden','collapse'}
        for child in node:
            visit(child, matrix, style, opacity)
    visit(root,mapping)
    return shapes


def validate_known_geometry(svg, assertions, *, complete_inventory=False):
    """Check only compiled geometry, without granting a complete scene pass."""
    if not assertions:
        return
    if assertions.get('inventory_error'):
        raise ValueError(assertions['inventory_error'])
    if complete_inventory and assertions.get('objects'):
        from src.iCCModules.imageCompositeConverterRepresentation import validate_object_limits
        validate_object_limits(svg,assertions['objects'],complete=True,
                               symbol_strokes=assertions.get('symbol_strokes',0),
                               text_count=len(assertions['labels']) if assertions.get('labels') else None)
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import validate_search_inventory
    validate_search_inventory(svg,assertions)
    from src.iCCModules.imageCompositeConverterScopedPaint import validate_scoped_paint
    validate_scoped_paint(svg, assertions.get('scoped_paint'))
    if assertions.get('description_scene'):
        validate_scene_relations(svg,assertions['description_scene'],compiled_only=True)
    if assertions.get('symmetric_circle_lines'):
        from src.iCCModules.imageCompositeConverterSymmetricCircleLines import validate_symmetric_circle_lines
        validate_symmetric_circle_lines(svg,assertions['symmetric_circle_lines'])


def scene_relation_report(svg, scene):
    """Describe translation gaps and compiled checks using the shared validator.

    A passed compiled subset never certifies free prose, paint, or raster
    quality. Translation ambiguity and a geometric violation can coexist.
    """
    ambiguities = [deepcopy(issue) for issue in scene['issues'] if
                   issue['code'].startswith(('conflicting_', 'unresolved_'))]
    unsupported = [dict(code='uncompiled_relation', kind=kind)
                   for kind in scene['uncompiled_relations']]
    unsupported.extend(dict(code='deferred_relation', relation=deepcopy(relation))
                       for relation in scene.get('deferred_relations', []))
    unsupported.extend(deepcopy(issue) for issue in scene['issues'] if
                       not issue['code'].startswith(('conflicting_', 'unresolved_')))
    report = dict(scope='compiled_scene_relations_only', source_sha256=scene['source']['sha256'],
                  svg_sha256=hashlib.sha256(svg.encode('utf-8')).hexdigest(),
                  conditions=dict(relations=deepcopy(scene['relations']),
                                  symmetry_axes=deepcopy(scene.get('symmetry_axes', [])),
                                  native_relations=deepcopy(scene.get('native_relations', []))),
                  ambiguities=ambiguities, unsupported=unsupported,
                  translation_status='ambiguous' if ambiguities else 'unsupported' if unsupported else 'bounded',
                  geometry_status='unchecked', geometry_error='', complete_semantic_certification=False)
    ambiguous_triangles = any(issue['code'] == 'unresolved_triangle_attribute_scope' for issue in ambiguities)
    checks = (scene['relations'] or scene.get('symmetry_axes') or scene.get('native_relations')
              or scene.get('native_hollow_cross') or any(
                  ((obj.get('isosceles') or obj.get('equilateral')) and
                   not (ambiguous_triangles and obj['kind'] == 'triangle'))
                  or 'orientation' in obj or 'tip_direction' in obj or 'side' in obj
                  for obj in scene['objects']))
    if checks:
        try:
            validate_scene_relations(svg, scene, compiled_only=True)
        except (ValueError, KeyError, TypeError, SyntaxError) as exc:
            code = str(exc)
            report['geometry_error'] = code
            unknown_paths = False
            if code.startswith(('broken_', 'missing_')):
                from xml.etree import ElementTree as ET
                from src.iCCModules.imageCompositeConverterRepresentation import drawing_nodes, path_points
                unknown_paths = any(node.tag.rsplit('}', 1)[-1] == 'path' and not path_points(node)
                                    for _, node in drawing_nodes(ET.fromstring(svg)))
            if code.startswith(('broken_', 'missing_')) and not unknown_paths:
                report['geometry_status'] = 'violated'
            # Unsupported encodings, assignment limits and conflicting input
            # leave the geometry unchecked instead of calling it incorrect.
        else:
            report['geometry_status'] = 'passed'
    return report


def validate_scene_relations(svg, scene, tolerance=.01, *, compiled_only=False):
    """Independent geometry and one consistent injective relation assignment."""
    import math
    import numpy as np
    ambiguous_triangles = any(issue['code']=='unresolved_triangle_attribute_scope' for issue in scene['issues'])
    if not compiled_only and any(i['code']=='unresolved_tip_direction_scope' for i in scene['issues']):
        raise ValueError('unresolved_tip_direction_scope')
    if ambiguous_triangles and not compiled_only:
        raise ValueError('unresolved_triangle_attribute_scope')
    if scene['uncompiled_relations'] and not compiled_only:
        raise ValueError('uncompiled_relations:'+','.join(scene['uncompiled_relations']))
    if any(issue['code'].startswith('conflicting_') for issue in scene['issues']):
        raise ValueError('conflicting_scene_claims')
    if scene.get('native_hollow_cross'):
        # Clipped/twin diagonal rails and the central outline have a complete
        # native validator. They are not full corner-to-corner line segments.
        from src.iCCModules.imageCompositeConverterHollowCrossPanel import validate_hollow_cross_panel
        validate_hollow_cross_panel(svg,scene['native_hollow_cross'])
        if scene.get('symmetry_axes'):
            from src.iCCModules.imageCompositeConverterSceneConstraints import validate_symmetry
            validate_symmetry(native_scene_geometry(svg),scene['symmetry_axes'],tolerance)
        return
    if ambiguous_triangles:
        # Unbound triangle attributes are not known constraints. Keep other
        # independent relations/axes without assigning the ambiguous adjective.
        scene = dict(scene,objects=[{k:v for k,v in obj.items() if k not in {'isosceles','equilateral'}}
                                   if obj['kind']=='triangle' else obj for obj in scene['objects']])
    relations = scene['relations']
    from src.iCCModules.imageCompositeConverterScopedFrames import KIND,validate_parallel_frames
    validate_parallel_frames(svg,[r for r in scene.get('native_relations',[]) if r['kind']==KIND],tolerance)
    shape_claims = {o['id'] for o in scene['objects'] if o.get('isosceles') or o.get('equilateral') or 'orientation' in o or 'tip_direction' in o or 'side' in o}
    from src.iCCModules.imageCompositeConverterPrimitivePaint import primitive_paint_accepts
    paint_by_object = {}
    for claim in scene.get('paint_claims', []):
        if claim['claim'] == 'unresolved_paint_scope':
            raise ValueError('scoped_paint:unresolved_scope')
        if claim['claim'] == 'primitive_paint':
            for index in claim['indices']:
                paint_by_object.setdefault(f"{claim['kind']}_{index}", []).append(claim)
    shape_claims |= set(paint_by_object)
    if not relations and not shape_claims and not scene.get('symmetry_axes'):
        return
    # Keep declared rectangles in relation matching. Only scenes without a
    # rectangular object may discard a colored canvas-sized backing.
    if any(rel['kind'] == 'partial_overlap_group' for rel in relations):
        from xml.etree import ElementTree as ET
        from src.iCCModules.imageCompositeConverterSvgStyles import inline_simple_svg_styles
        from src.iCCModules.imageCompositeConverterCanvas import without_redundant_viewport_crop
        # Publication may spell out the intrinsic viewport crop. It changes
        # no native silhouette; arbitrary clips, masks and filters still fail.
        surface_svg = inline_simple_svg_styles(svg)
        surface_root = ET.fromstring(surface_svg)
        if not any(node.tag.rsplit('}', 1)[-1] == 'style' for node in surface_root.iter()):
            surface_root = ET.fromstring(without_redundant_viewport_crop(surface_svg))
        surface_nodes = list(surface_root.iter())
        if any(any(node.get(key) for key in ('clip-path', 'mask', 'filter')) or
               re.search(r'(?:clip-path|mask|filter)\s*:', node.get('style', '')) for node in surface_nodes):
            raise ValueError('unsupported_overlap_effect')
        for node in surface_nodes:
            if node.tag.rsplit('}', 1)[-1] == 'stop':
                opacity = node.get('stop-opacity', '1')
                if float(opacity.removesuffix('%')) / (100 if opacity.endswith('%') else 1) < .99:
                    raise ValueError('unsupported_overlap_paint')
    shapes = native_scene_geometry(svg, ignore_canvas_background=not any(
        obj['kind'] in {'rect', 'square'} for obj in scene['objects']), include_nodes=True)
    if scene.get('symmetry_axes'):
        from src.iCCModules.imageCompositeConverterSceneConstraints import validate_symmetry
        validate_symmetry(shapes,scene['symmetry_axes'],tolerance)
    variants = []
    for physical, shape in enumerate(shapes):
        shape = dict(shape, physical=physical)
        points = shape.get('points')
        if points is not None and len(points) == 2:
            variants.extend([shape, dict(shape, points=points[::-1])])
        elif 'triangle' in shape['kinds']:
            lengths = np.linalg.norm(np.roll(points, -1, axis=0)-points, axis=1)
            # A generic triangle has three possible named vertices. Its
            # connected vertex need not be the apex of an isosceles triangle.
            # Equal-side restrictions apply only when the description says so.
            variants.extend(dict(shape, points=np.roll(points, -i, axis=0),
                                 isosceles=abs(lengths[i]-lengths[(i-1)%3]) <= tolerance,
                                 equilateral=np.ptp(lengths) <= tolerance) for i in range(3))
        else:
            variants.append(shape)
        if 'line_points' in shape:
            line = dict(shape,kinds={'line','diagonal'},points=shape['line_points'])
            variants.extend([line,dict(line,points=line['points'][::-1])])
    shapes = variants
    objects = {o['id']:o for o in scene['objects']}
    required = {key for rel in relations for key in rel['objects']} | shape_claims
    if any(key not in objects for key in required):
        raise ValueError('scoped_paint:missing_objects')
    def tip_matches(shape, angle):
        points = shape['points']
        vector = points[0]-(points[1]+points[2])/2
        direction = np.array([math.cos(angle),math.sin(angle)])
        return (vector@direction > 0 and abs(vector[0]*direction[1]-vector[1]*direction[0]) <= tolerance
                and abs((points[2]-points[1])@direction) <= tolerance)

    choices = {key:[i for i,s in enumerate(shapes) if objects[key]['kind'] in s['kinds']
                    and all(primitive_paint_accepts(s,c) for c in paint_by_object.get(key, []))
                    and ('tip_direction' not in objects[key] or tip_matches(s,objects[key]['tip_direction']))
                    and (not objects[key].get('isosceles') or s.get('isosceles'))
                    and (not objects[key].get('equilateral') or s.get('equilateral'))
                    and ('orientation' not in objects[key] or
                         abs((s['points'][1,0]-s['points'][0,0])*np.sin(objects[key]['orientation'])-
                             (s['points'][1,1]-s['points'][0,1])*np.cos(objects[key]['orientation']))<=tolerance)] for key in required}
    if any(not possible for possible in choices.values()):
        raise ValueError('missing_related_objects')

    def anchor(shape, role):
        from src.iCCModules.imageCompositeConverterSceneConstraints import anchor as geometric_anchor
        return [geometric_anchor(shape,role)]

    overlap_cache = {}
    def satisfied(rel, assigned):
        if rel['kind'] == 'partial_overlap_group':
            from src.iCCModules.imageCompositeConverterSurfaceRelations import validate_overlap_group
            members = [shapes[assigned[key]] for key in rel['objects']]
            identity = (tuple(sorted(s['physical'] for s in members)), rel['inner'], rel['groups'], rel.get('isolated', 0),
                        tuple(tuple(r) for r in rel.get('visibility', {}).get('relations', ())))
            if identity not in overlap_cache:
                overlap_cache[identity] = validate_overlap_group(members, rel)
            return overlap_cache[identity]
        first, second = (shapes[assigned[key]] for key in rel['objects'])
        kind = rel['kind']
        if kind == 'axial':
            direction = second['points'][1]-second['points'][0]
            length = np.linalg.norm(direction)
            offset = first['center']-second['points'][0]
            return length>0 and abs(offset[0]*direction[1]-offset[1]*direction[0])/length<=tolerance
        if kind == 'coincident':
            return any(np.linalg.norm(a-b) <= tolerance
                       for a in anchor(first, rel['anchors'][0]) for b in anchor(second, rel['anchors'][1]))
        if kind == 'diagonal':
            from src.iCCModules.imageCompositeConverterSceneConstraints import is_parent_diagonal
            return is_parent_diagonal(first,second['points'],rel['corners'],tolerance)
        if kind == 'inside':
            if 'corners' in second:
                return bool(np.all(np.linalg.norm(second['corners']-first['center'],axis=1)<=first['radius']+tolerance))
            return np.linalg.norm(first['center']-second['center'])+second['radius'] <= first['radius']+tolerance
        if kind == 'vertices_on_circle':
            # A filled parent painted afterwards would hide the glyph while
            # leaving its mathematical geometry apparently correct.
            if (first['paint']['fill'] not in {'none','transparent'}
                    and first['fill_opacity'] >= .99 and first['physical'] > second['physical']):
                return False
            # The description names the visible rim, not its mathematical
            # centreline. A vertex within the painted stroke still touches it.
            tensor = first.get('stroke_tensor', np.zeros((2, 2)))
            rim = .5*math.sqrt(max(0., float(np.linalg.eigvalsh(tensor).max())))
            return bool(np.all(np.abs(np.linalg.norm(second['points']-first['center'], axis=1)
                                      - first['radius']) <= tolerance+rim))
        if kind == 'attached':
            radius = first['radius']
            direction = rel.get('direction')
            points = second['points']
            start, end = points
            tensor = first.get('stroke_tensor',np.zeros((2,2)))
            visible_rim = (first.get('paint',{}).get('stroke','none').casefold() not in {'none','transparent'}
                           and first.get('stroke_opacity',1.)>0)
            rim = .5*math.sqrt(max(0.,float(np.linalg.eigvalsh(tensor).max()))) if visible_rim else 0.
            contact_tolerance = tolerance+rim
            if abs(np.linalg.norm(start-first['center'])-radius) > contact_tolerance:
                return False
            if direction is None:
                return True
            unit = np.array([math.cos(direction), math.sin(direction)])
            return (np.linalg.norm(start-first['center']-radius*unit) <= contact_tolerance
                    and np.linalg.norm(end-start-np.linalg.norm(end-start)*unit) <= tolerance)
        raise ValueError('unsupported_relation:'+kind)

    ordered = sorted(required, key=lambda key:len(choices[key]))
    attempts = 0
    def assign(index, assigned, used):
        nonlocal attempts
        attempts += 1
        if attempts > 10000:
            raise ValueError('ambiguous_relation_assignment')
        if index == len(ordered):
            for axis,first,second in ((0,'links','rechts'),(1,'oben','unten')):
                left = [shapes[assigned[key]]['center'][axis] for key in assigned if objects[key].get('side')==first]
                right = [shapes[assigned[key]]['center'][axis] for key in assigned if objects[key].get('side')==second]
                if left and right and max(left)>=min(right):
                    return False
            return True
        key = ordered[index]
        for candidate in choices[key]:
            physical = shapes[candidate]['physical']
            if physical in used:
                continue
            assigned[key] = candidate
            if (all(satisfied(rel, assigned) for rel in relations if all(k in assigned for k in rel['objects']))
                    and assign(index+1, assigned, used | {physical})):
                return True
            assigned.pop(key)
        return False
    if not assign(0, {}, set()):
        raise ValueError('broken_relations')
