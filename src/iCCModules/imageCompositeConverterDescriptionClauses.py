"""Bounded subject boundaries with original offsets, independent of punctuation."""
import re

_SCENE = r'gesamtform|gesamtfigur|form|figur|anordnung|geometrie|gesamtbild|gesamtmotiv'
_SHAPE = r'kreis\w*|ellipse\w*|quadrat\w*|rechteck\w*|dreieck\w*|linie\w*|griff\w*|raute\w*'
_SUBJECT = re.compile(
    r'\b(?:(?:die|der|das|ein[enrms]*|alle|sämtliche|beide[n]?)\s+)?'
    r'(?:(?:gesamt\w*|ganz\w*|dargestellt\w*|gleichs+schenklig\w*|gleichseitig\w*|link\w*|recht\w*|ober\w*|unter\w*)\s+)*'
    r'(?P<noun>'+_SCENE+'|'+_SHAPE+r')\s+'
    r'(?P<verb>ist|sind|hat|haben|besitzt|besitzen|zeigt|zeigen|liegt|liegen|verläuft|verlaufen)\b',re.I)


def subject_clauses(description):
    """Split explicit subject/predicate statements, retaining unsupported prose.

    Quotes and parentheses cannot start a new main subject. Missing sentence
    punctuation is tolerated at a recognised subject with a finite verb; an
    unfamiliar sentence remains intact instead of inventing a subject.
    """
    source = str(description or '')
    chars = list(source)
    for quote in re.finditer(r'"[^"\n]*"|„[^“\n]*“',source):
        chars[quote.start():quote.end()] = ' '*(quote.end()-quote.start())
    depth = 0
    stops = {0,len(source)}
    for i,char in enumerate(chars):
        if char=='(':
            depth += 1
        if depth:
            chars[i] = ' '
        if char==')':
            depth = max(0,depth-1)
        if not depth and char in '.;!?':
            stops.add(i+1)
    subjects = {m.start():m['noun'] for m in _SUBJECT.finditer(''.join(chars))}
    stops.update(subjects)
    boundaries = sorted(stops)
    result = []
    for start,end in zip(boundaries,boundaries[1:]):
        while start<end and source[start].isspace():
            start += 1
        while end>start and (source[end-1].isspace() or source[end-1] in '.;!?'):
            end -= 1
        if start==end:
            continue
        subject = subjects.get(start)
        scope = ('scene' if re.fullmatch(_SCENE,subject,re.I) else 'shape') if subject else None
        result.append(dict(start=start,end=end,text=source[start:end],subject=subject,scope=scope))
    return result


def half_turn_variant_span(description):
    """Locate an explicit, positive half-turn variant outside quoted labels."""
    text = re.sub(r'"[^"\n]*"|„[^“\n]*“', lambda m:' '*len(m[0]), description)
    match = re.search(r'\bgeometrische\s+variante\s*:\s*180\s*(?:°|grad)\s+gedreht\b'
                      r'|\b(?:in\s+der\s+)?gegen(?:über|ueber)liegende[nrms]*\s+drehlage\b',text,re.I)
    if match and not re.search(r'\b(?:nicht|ohne|kein\w*)\s*$',text[:match.start()],re.I):
        return match.span()
    return None
