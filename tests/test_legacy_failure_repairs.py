"""Prepared regressions for the shared causes in the saved rest report."""
import json
import pytest
from src import imageConverterGui as gui
from src.iCCModules import imageCompositeConverterSceneConstraints as constraints


@pytest.mark.parametrize('contract',[
    'partitioned_rhombus','three_wing_valve','two_way_valve',
    'symmetric_circle_lines','hollow_cross_panel','arrow_heads',
    'disk_arrow_direction','repeated_line_panel','anchor_relations',
])
def test_complete_native_contract_cannot_be_replaced_by_partial_generic_dispatch(monkeypatch,contract):
    from src.iCCModules import imageCompositeConverterDescriptionLanguage as language
    import src.imageConverterDraftSearch as search
    monkeypatch.setattr(language,'description_assertions',lambda text:{contract:True})
    def forbidden(*a):
        raise AssertionError('Do not replace a complete existing model with a partial generic program')
    monkeypatch.setattr(search,'declared_program',forbidden)
    assert constraints.continuous_program('independent scene') is None


def test_generic_scene_without_native_contract_keeps_its_continuous_search(monkeypatch):
    from src.iCCModules import imageCompositeConverterDescriptionLanguage as language
    import src.imageConverterDraftSearch as search
    monkeypatch.setattr(language,'description_assertions',lambda text:{})
    program=dict(relations=[dict(kind='diagonal')],symmetry_axes=[])
    monkeypatch.setattr(search,'declared_program',lambda text:program)
    assert constraints.continuous_program('independent scene') is program


def test_declared_square_handle_uses_its_complete_native_constructor(monkeypatch):
    from src.iCCModules import imageCompositeConverterDescriptionLanguage as language
    from src.iCCModules import imageCompositeConverterGeometryIr as geometry
    monkeypatch.setattr(language,'description_assertions',lambda text:{})
    monkeypatch.setattr(geometry,'buildGeometryIrFromDescriptionImpl',
                        lambda text:[dict(kind='UprightSquareKelleGlyph')])
    assert constraints.has_native_model_contract('independent handle scene')
    assert constraints.continuous_program('independent handle scene') is None


def test_unknown_language_does_not_break_native_dispatch_probe(monkeypatch):
    from src.iCCModules import imageCompositeConverterDescriptionLanguage as language
    def unsupported(text):raise ValueError('unsupported prose')
    monkeypatch.setattr(language,'description_assertions',unsupported)
    assert not constraints.has_native_model_contract('unknown')


def test_failed_draft_keeps_search_diagnostics_even_without_an_svg(tmp_path):
    journal=tmp_path/'output/search';journal.mkdir(parents=True)
    event=dict(event='image_search_context_finished',candidate_evaluations=127,
               stop_reason='time_limit',satisfactory=False,render_sequence_sha256='actual-trace')
    (journal/'progress.jsonl').write_text(json.dumps(event)+'\n',encoding='utf-8')
    job=dict(result=False)
    gui.collect_geometric_draft(tmp_path,job)
    assert job['search_summary']['candidate_evaluations']==127
    assert job['search_summary']['render_sequence_sha256']=='actual-trace'
    assert not job['result']


def test_hollow_native_validator_does_not_silence_unknown_extra_geometry(monkeypatch):
    from src.iCCModules.imageCompositeConverterDescriptionScene import validate_scene_relations
    from src.iCCModules import imageCompositeConverterHollowCrossPanel as native
    def forbidden(*a):raise AssertionError('Unknown geometric claims must remain unresolved')
    monkeypatch.setattr(native,'validate_hollow_cross_panel',forbidden)
    scene=dict(issues=[],uncompiled_relations=['symmetry'],native_hollow_cross='diamond')
    with pytest.raises(ValueError,match='uncompiled_relations:symmetry'):
        validate_scene_relations('<svg/>',scene)
