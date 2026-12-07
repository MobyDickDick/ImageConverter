"""Bounded frame relationships with source evidence and native geometry proof."""
from __future__ import annotations

import re
from xml.etree import ElementTree as ET

import numpy as np

KIND='parallel_enclosure'


def _unquoted(description):
    return re.sub(r'"[^"\n]*"|„[^“\n]*“',lambda m:' '*len(m[0]),str(description or ''))


def parallel_frame_claims(description,objects):
    """Resolve a direct reference to the preceding dashed unfilled rectangle.

    Only two declared rectangles and an immediate, singular antecedent make
    these frame roles unambiguous. Other parallel claims remain unresolved.
    Case-insensitive matching keeps evidence offsets in the original text.
    """
    if sum(obj['kind']=='rect' for obj in objects)!=2:
        return []
    from src.iCCModules.imageCompositeConverterDescriptionScene import mentions
    source=str(description or '')
    clean=_unquoted(source)
    # Preserve original indices even when casefold expands a character (ß).
    pattern=(r'\b(?:Es|Das\s+(?:innere\s+)?Rechteck|Der\s+(?:innere\s+)?Rahmen)\s+'
             r'(?:verläuft|ist)\s+parallel\s+(?:zur|zum|zu\s+(?:der|dem))\s+'
             r'(?:äu(?:ss|ß)eren|ausseren)\s+(?:Gehäusekontur|Kontur|Rahmen|Rechteck)'
             r'(?P<tail>[^.;!?\n]*)')
    result=[]
    for match in re.finditer(pattern,clean,re.I):
        preceding=mentions(clean[:match.start()])
        declarations=[m for m in preceding
                      if m['kind']=='rect' and not m['reference']]
        if len(declarations)!=2 or any(m['count'] not in (None,1) for m in declarations):
            continue
        if preceding[-1] is not declarations[-1]:
            continue  # another named shape makes the immediate antecedent ambiguous
        context=clean[declarations[-1]['evidence']['start']:match.start()]
        parts=re.split(r'[.;!?\n]',context)
        if len(parts)!=2 or parts[-1].strip():
            continue
        if (not re.search(r'\b(?:ungefüllt\w*|ohne\s+füllung)\b',context,re.I)
                or not re.search(r'\bgestrichelt\w*\b',context,re.I)):
            continue
        tail=match['tail'].casefold().strip()
        gaps=[]
        if tail:
            spacing=re.fullmatch(r'und\s+hält\s+([a-zäöü,\s]+?)\s+einen\s+kleinen\s+abstand\s+zu\s+(?:ihr|ihm)',tail)
            if spacing is None:
                continue
            words=re.findall(r'\w+',spacing[1])
            if not words or set(words)-{'oben','unten','links','rechts','und'}:
                continue
            gaps=sorted(set(words)-{'und'})
            if not gaps:
                continue
        result.append(dict(kind=KIND,clearance_sides=gaps,
            evidence=[dict(start=match.start(),end=match.end(),text=source[match.start():match.end()])]))
    return result


def unresolved_parallel(description,claims):
    covered=[(e['start'],e['end']) for claim in claims for e in claim['evidence']]
    return any(not any(start<=match.start()<end for start,end in covered)
               for match in re.finditer(r'\bparallel\w*',_unquoted(description),re.I))


def validate_parallel_frames(svg,claims,tolerance=.01):
    """A visible dashed inner frame must have the stated native relationship.

    IDs, grouping labels and model names cannot supply the proof. The outer
    frame is the largest displayed outlined rectangle; a rail/nozzle cannot
    substitute for a missing housing. Paint/inventory/pixel gates stay separate.
    """
    if not claims:
        return
    from src.iCCModules.imageCompositeConverterCanvas import without_redundant_viewport_crop
    from src.iCCModules.imageCompositeConverterSvgStyles import inline_simple_svg_styles
    from src.iCCModules.imageCompositeConverterDescriptionScene import native_scene_geometry
    content=without_redundant_viewport_crop(inline_simple_svg_styles(svg))
    root=ET.fromstring(content)
    if any(node.get(key,'none')!='none' for node in root.iter() for key in ('clip-path','mask')):
        raise ValueError('unsupported_parallel_frame_clip')
    frames=[s for s in native_scene_geometry(content) if 'rect' in s['kinds'] and s.get('paint_visible')
            and s['paint']['stroke'].casefold() not in {'none','transparent'}
            and float(s['paint']['stroke-width'].removesuffix('px'))>0
            and float(s['paint']['stroke-opacity'].removesuffix('%'))>0]
    def axes(shape):
        points=shape['points']
        edges=points[[1,3]]-points[0]
        lengths=np.linalg.norm(edges,axis=1)
        return edges/lengths[:,None],lengths
    if not frames:
        raise ValueError('missing_parallel_frame_pair')
    outer=max(frames,key=lambda s:float(np.prod(axes(s)[1])))
    basis,_=axes(outer)
    # Polygon/path vertices can start at any corner and run in either direction.
    # Choose displayed right/down axes rather than assigning roles by vertex order.
    horizontal=int(np.argmax(abs(basis[:,0])))
    basis=basis[[horizontal,1-horizontal]].copy()
    if basis[0,0]<0:
        basis[0]*=-1
    if basis[1,1]<0:
        basis[1]*=-1
    bounds=outer['points']@basis.T
    origin=bounds.min(axis=0)
    lengths=np.ptp(bounds,axis=0)
    required={side for claim in claims for side in claim['clearance_sides']}
    for inner in frames:
        paint=inner['paint']
        if inner is outer or paint['fill'].casefold() not in {'none','transparent'}:
            continue
        try:
            dashes=np.array([float(v.removesuffix('px')) for v in re.split(r'[\s,]+',paint['stroke-dasharray'].strip())])
        except ValueError:
            continue
        if not len(dashes) or not np.isfinite(dashes).all() or min(dashes)<=0:
            continue
        local=inner['points']@basis.T-origin
        low,high=local.min(axis=0),local.max(axis=0)
        if np.any(low<-tolerance) or np.any(high>lengths+tolerance):
            continue
        edges=np.roll(local,-1,axis=0)-local
        if np.any(np.min(abs(edges),axis=1)>tolerance):
            continue
        gaps=dict(links=low[0],rechts=lengths[0]-high[0],oben=low[1],unten=lengths[1]-high[1])
        if all(gaps[side]>tolerance for side in required):
            return
    raise ValueError('broken_parallel_frame_relation')
