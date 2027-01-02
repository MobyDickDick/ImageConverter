"""Trace text claims to the shared scene and saved native geometry.

No catalogue geometry or stored solution is a source of evidence. Unknown
language remains open; this bounded register is not free-text certification.
"""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
import hashlib
from pathlib import Path
import re


def _sha(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def independent_inventory(text, svg):
    """A deliberately separate narrow reader; never takes parser object counts."""
    from src.iCCModules.imageCompositeConverterDescriptionScene import native_scene_geometry
    numbers = {'ein': 1, 'eine': 1, 'einen': 1, 'zwei': 2, 'drei': 3, 'vier': 4}
    nouns = {'kreis': 'circle', 'kreise': 'circle', 'quadrat': 'square', 'quadrate': 'square',
             'rechteck': 'rect', 'rechtecke': 'rect', 'dreieck': 'triangle', 'dreiecke': 'triangle',
             'linie': 'line', 'linien': 'line', 'diagonale': 'diagonal', 'diagonalen': 'diagonal'}
    expected = Counter()
    # Only explicit introductions are counted. Definite references do not add objects.
    colour = r'(?:dunkelgrau|hellgrau|grau|rot|blau|grün|schwarz|weiss|weiß|gelb)(?:e[nrms]?|er|es|en|em)?'
    pattern = r'(?:^|[.;!\n])\s*(?:(ein|eine|einen|zwei|drei|vier|[1-4])\s+)?(?:'+colour+r'\s+)?('+ '|'.join(nouns)+r')\b'
    for match in re.finditer(pattern, text, re.I):
        number = match[1].casefold() if match[1] else ''
        noun = match[2].casefold()
        if not number and noun.endswith(('e', 'en')):
            continue  # An unspecified plural is not a count of one.
        expected[nouns[noun]] += (int(number) if number.isdigit() else numbers[number]) if number else 1
    shapes = native_scene_geometry(svg, ignore_canvas_background=True, split_open_paths=True)
    from xml.etree import ElementTree as ET
    from src.iCCModules.imageCompositeConverterRepresentation import drawing_nodes, path_points
    unknown_encoding = any(node.tag.rsplit('}', 1)[-1] == 'path' and not path_points(node)
                           for _, node in drawing_nodes(ET.fromstring(svg)))
    actual = {kind: sum(kind in shape['kinds'] for shape in shapes) for kind in expected}
    return [dict(kind=kind, expected=count, observed=actual[kind],
                 status='unchecked' if unknown_encoding else 'passed' if count == actual[kind] else 'violated',
                 method='separate_explicit_text_count_vs_native_svg') for kind, count in expected.items()]


def _closed_native_contract(text, svg):
    from src.iCCModules.imageCompositeConverterSymmetricCircleLines import (
        symmetric_circle_lines_spec, validate_symmetric_circle_lines,
    )
    spec = symmetric_circle_lines_spec(text)
    if spec is None or not spec.get('paint_contract'):
        return None  # A geometry-only validator cannot certify colour prose.
    proof = dict(kind='symmetric_circle_lines', coverage='complete_text', conditions=spec, status='passed')
    try:
        validate_symmetric_circle_lines(svg, spec)
    except (ValueError, SyntaxError, KeyError, TypeError) as exc:
        proof.update(status='violated', error=str(exc))
    return proof


def description_contract(text, svg, *, original_text=None, references=(), source='inline', image=None):
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
    from src.iCCModules.imageCompositeConverterDescriptionScene import scene_relation_report
    original_text = text if original_text is None else original_text
    result = dict(schema='description_statement_register_v1', original_text=original_text,
                  effective_text=text, source=source, original_sha256=_sha(original_text),
                  effective_sha256=_sha(text), svg_sha256=_sha(svg), references=list(references),
                  statements=[], overall_approval=False, draft_preserved=True,
                  scope='bounded statements; independent inventory is a separate narrow check')
    try:
        assertions = description_assertions(text)
        scene = assertions['description_scene']
        relation = scene_relation_report(svg, scene)
        independent = independent_inventory(text, svg)
        result.update(relation_check=relation, independent_inventory=independent,
                      search_contract=dict(source_sha256=scene['source']['sha256'],
                          relations=deepcopy(scene['relations']), uncompiled_relations=list(scene['uncompiled_relations']), symmetry_axes=deepcopy(scene.get('symmetry_axes', [])),
                          native_relations=deepcopy(scene.get('native_relations', [])),
                          lifecycle=['initialization', 'mutation', 'ranking', 'final_check'],
                          implementation='shared description_scene / scene_search_program'))
        validation_error = ''
        try:
            validate_svg_assertions(svg, assertions)
        except (ValueError, SyntaxError, KeyError, TypeError) as exc:
            validation_error = str(exc)
        native = _closed_native_contract(text, svg)
        if native is not None:
            result['native_contract'] = native
            if native['status'] != 'passed':
                validation_error = native.get('error', 'native_contract_violated')
        closed_native = native is not None and native['status'] == 'passed'
        result['validation_error'] = validation_error
        # Each sentence retains its own offsets and references into the resolved
        # description. Original/donor texts are kept separately, never relabelled.
        allowed = set(('ein eine einen einer einem eines welche welcher welches gemeinsam gemeinsame gemeinsamer gemeinsamen der die das den dem des es ist sind und oder '
            'von zur zum am im in an auf mit ohne nach gegen oben unten links rechts unteren oberen '
            'linken rechten mitte rand kreisrand inneren führt fuhrt verläuft verläufts setzt '
            'gemeinsam gemeinsame gemeinsamen spitze spitzen berühren beruehren sich punkt '
            'form formen farbe farben symmetrisch formsymmetrie farbsymmetrie spiegelachse '
            'horizontal vertikal waagerecht senkrecht diagonal diagonalen parallel überdeckt '
            'überdeckung überlappen überlappt liegt liegen zwei drei vier fünf beide beiden '
            'kreis kreise kreisscheibe quadrat quadrate rechteck rechtecke dreieck dreiecke '
            'linie linien griff kelle diagonale ellipse ellipsen raute rauten text buchstabe '
            'grau graue grauen rot rote roten blau blaue blauen grün grüne schwarz schwarze '
            'weiss weiß gelb farbverlauf gefüllt ungefüllt gleichschenklig gleichschenklige '
            'gleichseitig gleichseitige abgerundet abgerundete dünn breit genau').split())
        for index, match in enumerate(re.finditer(r'[^.;!\n]+[.;!]?', text)):
            clause = match[0].strip()
            if not clause:
                continue
            objects = [o['id'] for o in scene['objects'] if any(
                e.get('start', -1) < match.end() and e.get('end', -1) > match.start() for e in o.get('evidence', []))]
            relations = [r for r in [*scene['relations'], *[dict(axis, kind='form_symmetry') for axis in scene.get('symmetry_axes', [])]] if any(
                e.get('start', -1) < match.end() and e.get('end', -1) > match.start() for e in r.get('evidence', []))]
            visible = re.sub(r'"[^"\n]*"|„[^“\n]*“', '', clause).casefold()
            unknown = sorted(set(re.findall(r'\b[^\W\d_]+\b', visible))-allowed)
            if closed_native:
                unknown = []  # Full-text grammar, not a permissive keyword match.
                relations.append(dict(kind=native['kind'], conditions=deepcopy(native['conditions']),
                                      objects=[o['id'] for o in scene['objects']], source='closed_native_contract'))
            ambiguous = bool(re.search(r'\b(?:oder|vielleicht|mehrere|einige)\b', visible))
            unsupported_relation = bool(re.search(r'berühr|beruehr|spitze|symmetr|überdeck|überlapp|diagonal|parallel|griff.+(?:nach|zur)', visible)) and not relations
            understood = bool(objects or relations) and not unknown and not ambiguous and not unsupported_relation
            known_validation_failure = (validation_error and not any(c['status']=='unchecked' for c in independent)
                and not any(word in validation_error for word in ('uncompiled', 'unresolved', 'unsupported', 'conflicting')))
            violated = bool(known_validation_failure or any(c['status']=='violated' for c in independent)
                            or relation['geometry_status']=='violated')
            verified = understood and not violated and scene['translation_status']=='bounded'
            result['statements'].append(dict(id=f'statement-{index+1}', text=clause, original_text=clause if clause in original_text else None,
                derivation='verbatim' if clause in original_text else 'resolved_from_explicit_references',
                source=dict(kind='resolved_description', document=source, start=match.start(), end=match.end(), sha256=_sha(text)),
                objects=objects, relations=deepcopy(relations), unknown_terms=unknown, unsupported_relation=unsupported_relation,
                understood='yes' if understood else 'ambiguous' if ambiguous else 'open',
                implemented='yes' if verified else 'violated' if violated else 'unchecked',
                checked='passed' if verified else 'violated' if violated else 'open'))
        result['issues'] = deepcopy(scene['issues'])
        result['uncompiled_relations'] = list(scene['uncompiled_relations'])
        result['overall_approval'] = bool(result['statements'] and independent
            and all(s['checked']=='passed' for s in result['statements'])
            and all(c['status']=='passed' for c in independent) and not validation_error
            and relation['translation_status']=='bounded')
        if not re.search(r'\b(?:grau|rot|blau|grün|schwarz|weiss|weiß|gelb)\w*\b', text, re.I) and image is not None:
            import numpy as np
            pixels = np.asarray(image.convert('RGB')) if hasattr(image, 'convert') else np.asarray(image)
            if pixels.ndim == 3 and pixels.shape[2] >= 3:
                rgb = pixels[:, :, :3]
                background = np.median([rgb[0, 0], rgb[-1, 0], rgb[0, -1], rgb[-1, -1]], axis=0)
                foreground = rgb[np.max(abs(rgb.astype(float)-background), axis=2)>24]
                if len(foreground):
                    result['inferred_paint'] = dict(source='input_pixels', rgb=np.median(foreground, axis=0).round().astype(int).tolist(),
                        method='foreground_median; no text colour invented')
    except (ValueError, SyntaxError, KeyError, TypeError) as exc:
        result['error'] = str(exc)
    result['state'] = 'checked' if result['overall_approval'] else 'needs_review'
    return result


def cli_description_contract(row, *, filename, descriptions_path, svg_path, image, base_name_fn, svg_text=None):
    """Only the explicitly supplied input table; no implicit catalogue lookup."""
    from src.iCCModules.imageCompositeConverterDescriptions import loadDescriptionMappingImpl
    from src.iCCModules.imageCompositeConverterSimilarity import resolve_similarity_description
    original = ''
    try:
        mapping = loadDescriptionMappingImpl(descriptions_path, get_base_name_from_file_fn=base_name_fn)
        lookup = {key.casefold(): value for key, value in mapping.items()}
        stem = Path(filename).stem
        original = lookup.get(stem.casefold(), lookup.get(str(base_name_fn(stem)).casefold(), ''))
        resolved = resolve_similarity_description(original, mapping, base_name=base_name_fn)
        contract = description_contract(resolved.text, svg_text if svg_text is not None else Path(svg_path).read_text(encoding='utf-8'),
            original_text=original, references=resolved.references, source=str(descriptions_path), image=image)
    except (OSError, ValueError, SyntaxError, TypeError) as exc:
        contract = dict(schema='description_statement_register_v1', overall_approval=False,
                        state='needs_review', statements=[], error=str(exc), draft_preserved=True,
                        source=str(descriptions_path), original_text=original, resolution_status='error')
    row['description_contract'] = contract
    row['overall_approval'] = bool(row.get('search_satisfactory') and contract['overall_approval'])
    if not row['overall_approval']:
        row['status'] = 'draft'
    return contract
