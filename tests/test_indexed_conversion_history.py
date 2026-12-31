"""Indexed replay, bounded startup, and the user's complete circle description."""
import io
import json
import time
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
import pytest
from PIL import Image

from src.imageConverterHistoryIndex import HistoryIndex
from src.imageConverterPreview import AttemptJournal, PreviewPublisher
from src.imageConverterSample import render_svg
from src.iCCModules.imageCompositeConverterAdaptiveSearch import candidate_identity
from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
from src.iCCModules.imageCompositeConverterSymmetricCircleLines import symmetric_circle_lines_spec

ROOT = Path(__file__).resolve().parents[1]
SVG = ('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64">'
       '<circle cx="32" cy="32" r="20" fill="#bbb"/></svg>')
DESCRIPTION = ('Es ist ein grauer Kreis mit grauem Rand. Im Kreis sind zwei dunkelgraue Linien enthalten, '
               'welches symmetrisch in Bezug auf die vertikale Symmetrieachse des Kreises sind.\n\n'
               'Die geraden Linien berühren den Kreis. Die Linke Linie geht von unten links nach oben rechts.')


def test_unchanged_journals_are_not_opened_and_only_appended_records_are_imported(tmp_path, monkeypatch):
    journal = AttemptJournal(tmp_path)
    for number in range(20):
        journal.append(SVG, number+1)
    with HistoryIndex(tmp_path/'history.sqlite') as history:
        assert history.import_journal('source', journal.records, 'first') == 20
        original = Path.open
        def no_replay(path, *args, **kwargs):
            assert path != journal.records, 'unchanged journal was reopened'
            return original(path, *args, **kwargs)
        with monkeypatch.context() as patch:
            patch.setattr(Path, 'open', no_replay)
            assert history.import_journal('source', journal.records, 'first') == 0
        journal.append(SVG, 42)
        assert history.import_journal('source', journal.records, 'first') == 1
        rows = list(history.observations('source'))
        assert len(rows) == 21 and rows[-1]['number'] == 21
        assert len(list(history.observations('other-source'))) == 0
    with HistoryIndex(tmp_path/'history.sqlite') as reopened:
        assert reopened.import_journal('source', journal.records, 'first') == 0
        assert reopened.find('source', candidate_identity(SVG), None) == dict(job_id='first', number=1)


def test_identity_queries_use_covering_indexes_and_source_range_queries_use_an_index(tmp_path):
    with HistoryIndex(tmp_path/'history.sqlite') as history:
        for column, index in (('candidate', 'history_candidate'), ('raster', 'history_raster')):
            plan = history.connection.execute(f'''EXPLAIN QUERY PLAN
                SELECT job_id, number FROM observations WHERE source=? AND {column}=?
                ORDER BY id LIMIT 1''', ('source', 'hash')).fetchall()
            details = ' '.join(str(row) for row in plan)
            assert f'SEARCH observations USING COVERING INDEX {index}' in details
            assert 'SCAN observations' not in details
        plan = history.connection.execute('''EXPLAIN QUERY PLAN SELECT id, record
            FROM observations WHERE source=? AND id>? AND id<=? ORDER BY id LIMIT 64''',
            ('source', 0, 100)).fetchall()
        assert 'SEARCH observations USING INDEX history_source' in str(plan)


def test_uncommitted_tail_is_ignored_and_rebuilt_index_recovers_from_the_journal(tmp_path):
    journal = AttemptJournal(tmp_path)
    journal.append(SVG, 1)
    with journal.records.open('ab') as stream:
        stream.write((json.dumps(dict(svg=SVG, mse=.2))+'\n').encode())
    with HistoryIndex(tmp_path/'history.sqlite') as history:
        assert history.import_journal('source', journal.records, 'first') == 1
        assert len(list(history.observations('source'))) == 1
        assert history.import_journal('source', journal.records, 'first') == 0
    with HistoryIndex(tmp_path/'rebuilt.sqlite') as rebuilt:
        assert rebuilt.import_journal('source', journal.records, 'first') == 1
        assert rebuilt.find('source', candidate_identity(SVG), None)


def test_new_observations_do_not_extend_an_active_history_iterator(tmp_path):
    with HistoryIndex(tmp_path/'history.sqlite') as history:
        for number in range(130):
            history.add('source', 'old', number+1, dict(svg=SVG, mse=.1))
        rows = history.observations('source')
        assert next(rows)['number'] == 1
        history.add('source', 'new', 1, dict(svg=SVG, mse=.2))
        assert len(list(rows)) == 129
        assert len(list(history.observations('source'))) == 131


def test_committed_offsets_skip_partial_bytes_after_a_worker_crash(tmp_path):
    journal = AttemptJournal(tmp_path)
    journal.append(SVG, 1)
    with HistoryIndex(tmp_path/'history.sqlite') as history:
        assert history.import_journal('source', journal.records, 'first') == 1
        with journal.records.open('ab') as stream:
            stream.write(b'{"interrupted":')
        journal.append(SVG, 2)
        assert history.import_journal('source', journal.records, 'first') == 1
        rows = list(history.observations('source'))
        assert len(rows) == 2 and rows[-1]['mse'] == 2/255**2
    with HistoryIndex(tmp_path/'rebuilt.sqlite') as rebuilt:
        assert rebuilt.import_journal('source', journal.records, 'first') == 2
        assert len(list(rebuilt.observations('source'))) == 2


def test_duplicate_lookup_survives_publisher_and_job_restarts_without_journal_replay(tmp_path, monkeypatch):
    pixels = render_svg(SVG, 64, 64)
    source = tmp_path/'source.png'
    Image.fromarray(pixels).save(source)
    monkeypatch.setenv('ICC_GUI_HISTORY_DATABASE', str(tmp_path/'shared.sqlite'))
    monkeypatch.setenv('ICC_GUI_SOURCE_SHA256', 'same-source')
    for name in ('first', 'second'):
        folder = tmp_path/name
        folder.mkdir()
        publisher = PreviewPublisher(source, folder/'live-preview.svg', description='Ein Kreis.')
        try:
            publisher.consider(SVG, pixels, bgr=False)
        finally:
            publisher.close()
    first = AttemptJournal(tmp_path/'first').read(1)
    second = AttemptJournal(tmp_path/'second').read(1)
    assert not first['duplicate']
    assert second['duplicate'] and second['duplicate_of'] == dict(job_id='first', number=1)
    monkeypatch.setenv('ICC_GUI_SOURCE_SHA256', 'different-source')
    folder = tmp_path/'third'
    folder.mkdir()
    publisher = PreviewPublisher(source, folder/'live-preview.svg', description='Ein Kreis.')
    try:
        publisher.consider(SVG, pixels, bgr=False)
    finally:
        publisher.close()
    assert not AttemptJournal(folder).read(1)['duplicate']


def test_large_history_cannot_prevent_new_renders_and_checks_the_deadline(monkeypatch):
    from src import imageConverterDraftSearch as search_module
    from src.imageConverterSample import prepare_sample
    consumed = []
    delivered = []
    def endless():
        while True:
            consumed.append(1)
            yield dict(svg=SVG, mse=.1)
    image = render_svg(SVG, 64, 64)[:, :, ::-1].copy()
    report = search_module.search(image, 'Ein Kreis.', deadline=time.time()+1,
        seed=17, initial_svg=prepare_sample(SVG.encode(),64,64), historical_observations=endless(),
        consider=lambda *args: delivered.append(len(consumed)), progress=lambda *args: None)
    assert delivered and delivered[0] == 0
    assert report['evaluations'] > 1
    assert report['historical_observations'] == 0
    assert report['duplicate_history_observations'] > 0
    assert report['stop_reason'] == 'time_limit'


def test_complete_description_keeps_both_lines_contact_and_direction():
    spec = symmetric_circle_lines_spec(DESCRIPTION)
    assert spec == dict(axis='vertical', touches_rim=True, narrower='oben')
    assert description_assertions(DESCRIPTION)['objects'] == dict(circle=1, line=2)
    for suffix in (' Ein zusätzliches Dreieck.', ' Ohne Kreis.', ' Die Linien sind nicht symmetrisch.'):
        assert symmetric_circle_lines_spec(DESCRIPTION+suffix) is None


@pytest.mark.parametrize('seed', [17, 42])
@pytest.mark.per_test_timeout(80, fail_on_timeout=True)
def test_real_anonymous_worker_with_complete_user_description(tmp_path, monkeypatch, seed):
    from src import imageConverterGui as gui
    monkeypatch.setattr(gui, 'catalog_descriptions', lambda: {})
    jobs = gui.Jobs(tmp_path/'jobs')
    jobs.project_directory = tmp_path/'project'
    try:
        uploaded = jobs.upload('anonymous.jpg', (ROOT/'artifacts/images_to_convert/AC0201.jpg').read_bytes())
        started = jobs.start(uploaded['id'], DESCRIPTION, 'quick', seed=seed, use_current_svg=False)
        jobs.threads[-1].join(65)
        result = jobs.snapshot(started['id'])
        assert result['status'] == 'done', result
        folder = jobs.folder(result['id'])
        svg = (folder/'result.svg').read_text(encoding='utf-8')
        validate_svg_assertions(svg, description_assertions(DESCRIPTION))
        assert len([node for node in ET.fromstring(svg).iter() if node.tag.endswith('line')]) == 2
        assert result['attempt_count'] > 0
        measured = gui.saved_svg_quality(folder/'source.png', folder/'result.svg')
        assert measured['normalized_mse'] < .01, measured
        # A bounded search may retain a draft before independent acceptance.
        # Geometry and low pixel error must not promote it to certified quality.
        if result.get('geometric_draft'):
            assert result['quality'] == 'warning'
            assert not result.get('description_error'), result
            assert not result.get('known_geometry_error'), result
        else:
            assert result['quality'] == ('passed' if measured['passed'] and
                result['export_quality']['status'] == 'passed' else 'warning')
        (tmp_path/'result.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    finally:
        jobs.close()
