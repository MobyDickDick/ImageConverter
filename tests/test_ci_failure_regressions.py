"""Small witnesses for causes observed in existing GitHub job artifacts."""
import json
from copy import deepcopy

import numpy as np
import pytest


def test_bounded_search_journal_accounts_for_omitted_renderings(tmp_path, monkeypatch):
    from src.iCCModules import imageCompositeConverterStorage as storage
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import tracked_renderer
    from src.iCCModules.imageCompositeConverterSearchPortfolio import configured_image_search, search_configuration
    from tools.evaluate_shared_search_context import journal, SEED

    monkeypatch.setattr(storage, 'bounded_journal', lambda path, **kw:
                        storage.BoundedTextLog(path, limit=12000, reserve=6000))
    @tracked_renderer
    def render(svg, width, height):
        return np.zeros((height, width, 3), dtype=np.uint8)
    with search_configuration(directory=tmp_path, seed=SEED, budget=32):
        with configured_image_search('source') as session:
            for i in range(32):
                render(f'<svg><rect width="{i+1}"/></svg>', 2, 2)
    path = tmp_path/'progress.jsonl'
    events = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]
    finished = next(e for e in events if e['event'] == 'image_search_context_finished')
    assert finished['renderings'] == session.renderings == 32
    assert finished['journal_renderings_omitted'] > 0
    assert path.stat().st_size <= 12000
    assert journal(path)[0]['renderings'] == 32
    finished['renderings'] += 1
    path.write_text('\n'.join(json.dumps(e) for e in events)+'\n', encoding='utf-8')
    with pytest.raises(AssertionError):
        journal(path)


def test_component_inputs_are_available_without_historical_run_reports(tmp_path):
    from tools import run_component_value as value
    from tools import run_anytime_benchmark as anytime
    cases = value.prepare_cases(tmp_path)
    assert len(cases) == 9
    assert [cases[i]['label'] for i in (0, 1, 8)] == ['M', 'rF', 'Lux']
    for case in cases:
        assert anytime.digest(tmp_path/case['image']) == case['input_sha256']
    assert cases[0]['provenance'] == 'scheduler_search_v1/neutral_01'
    assert cases[-1]['provenance'] == 'bot_search_v1/anonymous_05'


@pytest.mark.parametrize('family', ['rounded', 'clipped', 'groups'])
def test_numbered_inner_overlap_groups_validate_independent_geometry(family):
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
    if family == 'rounded':
        from tools.evaluate_rounded_parent import make_cases
    elif family == 'clipped':
        from tools.evaluate_clipped_rectangular_parent import make_cases
    else:
        from tools.evaluate_mixed_overlap import make_cases
    case = make_cases(718293)[0]
    assertions = description_assertions(case['description'])
    scene = assertions['description_scene']
    assert 'occlusion' not in scene['uncompiled_relations']
    relation = next(r for r in scene['relations'] if r['kind'] == 'partial_overlap_group')
    validate_svg_assertions(case['svg'], assertions)
    from src.iCCModules.imageCompositeConverterCanvas import observed_viewport_crop
    bounded = observed_viewport_crop(case['svg'], case['width'], case['height'])
    validate_svg_assertions(bounded, assertions)
    from xml.etree import ElementTree as ET
    clipped = ET.fromstring(bounded)
    clip = next(n for n in clipped.iter() if n.tag.rsplit('}', 1)[-1] == 'clipPath')
    clip[0].set('width', str(case['width']/2))
    with pytest.raises(ValueError, match='unsupported_overlap_effect'):
        validate_svg_assertions(ET.tostring(clipped, encoding='unicode'), assertions)
    styled = ET.fromstring(bounded)
    css = ET.SubElement(styled, 'style')
    css.text = f'clipPath rect {{ width: {case["width"]/2}px; }}'
    with pytest.raises(ValueError, match='unsupported_overlap_effect'):
        validate_svg_assertions(ET.tostring(styled, encoding='unicode'), assertions)
    damaged = deepcopy(assertions)
    changed = next(r for r in damaged['description_scene']['relations'] if r['kind'] == 'partial_overlap_group')
    changed['groups'] = relation['groups']+1
    with pytest.raises(ValueError):
        validate_svg_assertions(case['svg'], damaged)


def test_clipped_overlap_scene_exports_through_supervised_cli(tmp_path):
    from tools.run_plan_b_variations import write_cases, run_case
    from tools.evaluate_layered_scene import check_objects
    from tools.evaluate_clipped_rectangular_parent import make_cases
    case = make_cases(718293)[0]
    write_cases([case], tmp_path)
    # This integration witness checks publication and independent acceptance.
    # The existing five-second CI cohort remains a separate, unchanged gate.
    result = run_case(case, tmp_path, timeout=30, iterations=64, extra_cli_args=(
        '--search-seed', '17', '--search-seconds', '15', '--search-max-seconds', '15',
        '--search-min-seconds', '0'))
    assert result['satisfactory'], result
    assert result['blocked_svg_reads'] == []
    svg = (tmp_path/result['output_svg']).read_text(encoding='utf-8')
    assert check_objects(svg, case['expected_objects'])['passed']
