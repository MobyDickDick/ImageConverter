"""Compiler and start-filter scope regressions without a renderer."""
import numpy as np
import pytest

from src import imageConverterDraftSearch as draft


def test_declared_program_compiles_without_search_start_variables():
    program = draft.declared_program('Ein Quadrat.')
    assert program is not None
    assert [obj['kind'] for obj in program['objects']] == ['square']


@pytest.mark.parametrize('allowed', [True, False])
def test_search_filters_starts_before_topology(monkeypatch, allowed):
    from src import imageConverterTemplateTopology as topology
    checked = []

    def validate(svg, assertions, *, compiled_only):
        assert compiled_only
        assert assertions['objects'] == {'square': 1}
        checked.append(svg)
        if not allowed:
            raise ValueError('foreign inventory')

    class ReachedSetup(Exception):
        pass

    def construct(svg, width, height):
        assert allowed and svg == 'primary'
        assert checked == ['primary', 'alternative']
        raise ReachedSetup

    def compile_program(description):
        assert not allowed
        assert checked == ['primary', 'alternative']
        raise ReachedSetup

    monkeypatch.setattr(draft, 'validate_proposal_geometry', validate)
    monkeypatch.setattr(topology, 'TemplateTopology', construct)
    monkeypatch.setattr(draft, 'declared_program', compile_program)
    with pytest.raises(ReachedSetup):
        draft.search(np.full((8, 8, 3), 255, dtype=np.uint8), 'Ein Quadrat.',
                     deadline=float('inf'), seed=1, initial_svg='primary',
                     initial_svgs=['alternative'], consider=lambda *args: None,
                     progress=lambda report: None)
