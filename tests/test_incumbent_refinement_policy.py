"""Small seeded neighborhoods and an unbiased 80/20 search policy."""
import json
from types import SimpleNamespace

import numpy as np
import pytest

from src.iCCModules.imageCompositeConverterSearchCycle import SearchCycle
from src.iCCModules.imageCompositeConverterSceneProgram import STRIDE
from src.imageConverterParameterSpace import local_history, local_parameter
from src.imageConverterSearchHistory import SearchHistory


@pytest.mark.parametrize('template', [False, True])
def test_twenty_percent_decision_has_no_forced_free_turn(template):
    draws = iter([.19, .2, .99, .99, .99, .99, .99, .01])
    cycle = SearchCycle(rng=SimpleNamespace(random=lambda: next(draws)))
    assert [cycle.next(has_incumbent=True, template=template) for _ in range(8)] == [
        'free', 'local', 'local', 'local', 'local', 'local', 'local', 'free',
    ]


def test_every_local_turn_uses_the_selected_incumbent_history():
    winner = dict(objects=[dict(id='circle_0', kind='circle')], relations=[])
    other = dict(objects=[dict(id='triangle_0', kind='triangle')], relations=[])
    base = np.full((1, STRIDE), .5)
    histories = {}
    for program, loss in ((winner, 1.), (other, .01)):
        history = SearchHistory()
        history.add(base, loss)
        histories[json.dumps(program, sort_keys=True)] = (program, history)
    for turn in range(40):
        program, _, focused = local_history(histories, (winner, base), turn, np.random.default_rng(7))
        assert program == winner and focused


def test_local_neighborhood_stays_small_after_many_sweeps_and_keeps_paint_mode():
    program = dict(objects=[dict(id='triangle_0', kind='triangle')], relations=[],
                   symmetry_axes=[dict(direction='vertical')])
    base = np.full((1, STRIDE), .5)
    history = SimpleNamespace(proposal=lambda *args, **kwargs: pytest.fail('must keep incumbent'))
    rng = np.random.default_rng(17)
    for turn in range(2400):
        candidate, _, field = local_parameter(
            program, base, turn, False, history, rng, viewport=(80,80), conservative=True)
        assert field not in (4, 15)
        delta = abs(candidate[0, field]-base[0, field])
        limit = (2/255 if 6 <= field < 15 else .5/8 if field == 5 else
                 1/720 if field == 16 else 1/80)
        assert 0 < delta <= limit + 1e-12
        assert candidate[0,15] == base[0,15]


def test_local_jitter_is_seeded_and_never_changes_the_incumbent():
    program = dict(objects=[dict(id='circle_0', kind='circle')], relations=[])
    base = np.full((1, STRIDE), .5)
    def proposals(seed):
        rng = np.random.default_rng(seed)
        return [local_parameter(program,base,t,True,None,rng,
                                viewport=(80,80),conservative=True)[0] for t in range(40)]
    np.testing.assert_array_equal(proposals(17), proposals(17))
    assert not np.array_equal(proposals(17), proposals(43))
    np.testing.assert_array_equal(base, np.full((1, STRIDE), .5))


def test_local_coupled_resizing_never_coarsens_into_large_jumps():
    from src.imageConverterParameterSpace import anchored_resize
    program = dict(objects=[dict(id='circle_0', kind='circle')], relations=[])
    base = np.full((1, STRIDE), .5)
    for turn in range(300):
        proposal = anchored_resize(program,base,turn,False,viewport=(80,80),conservative=True)
        assert proposal is not None
        assert abs(proposal[2]['pixels']) <= .5
