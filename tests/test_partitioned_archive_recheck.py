import json

import pytest

from tools import recheck_satisfactory_archive as archive_tool
from tools.recheck_satisfactory_archive import recheck,recheck_partitioned
from tools.deferred_flame_tests import partition_flame_cases


@pytest.mark.parametrize('failing_variant', [None, 'beta_S'])
@pytest.mark.parametrize('concurrent_workers', [1, 3])
def test_partitioning_keeps_families_and_preserves_quality_failures(tmp_path, monkeypatch, failing_variant, concurrent_workers):
    archive = tmp_path/'archive'
    archive.mkdir()
    cases = [{'variant': name, 'execution_mode': 'semantic-only', 'image': name+'.jpg', 'svg': name+'.svg'}
             for name in ('alpha_M', 'alpha_S', 'beta_M', 'beta_S', 'gamma')]
    original = json.dumps({'case_count': len(cases), 'cases': cases})
    (archive/'index.json').write_text(original, encoding='utf-8')
    (archive/'descriptions.xml').write_text('<root/>', encoding='utf-8')
    workers = []

    def recheck(snapshot, output):
        index = json.loads((snapshot/'index.json').read_text(encoding='utf-8'))
        workers.append([case['variant'] for case in index['cases']])
        assert (snapshot/'descriptions.xml').read_text(encoding='utf-8') == '<root/>'
        for case in index['cases']:
            assert case['image'] == str((archive/(case['variant']+'.jpg')).resolve())
        results = [{'variant': case['variant'], 'passed': case['variant'] != failing_variant}
                   for case in index['cases']]
        return {'cases': results, 'case_count': len(results),
                'passed': sum(case['passed'] for case in results), 'higher_mean_delta2': []}

    monkeypatch.setattr(archive_tool, 'recheck', recheck)
    report = archive_tool.recheck_partitioned(archive, tmp_path/'output', 2, workers=concurrent_workers)
    assert sorted(workers) == [['alpha_M', 'alpha_S'], ['beta_M', 'beta_S'], ['gamma']]
    assert report['case_count'] == 5
    assert report['passed'] == (5 if failing_variant is None else 4)
    assert (archive/'index.json').read_text(encoding='utf-8') == original


def test_partitioning_rejects_lost_results(tmp_path, monkeypatch):
    archive = tmp_path/'archive'
    archive.mkdir()
    (archive/'index.json').write_text(json.dumps({'cases': [
        {'variant': 'alpha', 'execution_mode': 'semantic-only', 'image': 'input.jpg', 'svg': 'output.svg'}]}))
    (archive/'descriptions.xml').write_text('<root/>')
    monkeypatch.setattr(archive_tool, 'recheck', lambda *args: {
        'cases': [], 'case_count': 0, 'passed': 0, 'higher_mean_delta2': []})
    with pytest.raises(ValueError, match='lost or duplicated'):
        archive_tool.recheck_partitioned(archive, tmp_path/'output', 2)


@pytest.mark.parametrize('max_cases', [1, 2])
def test_partitioning_retains_cross_family_compatibility_context(tmp_path, monkeypatch, max_cases):
    archive = tmp_path/'archive'
    archive.mkdir()
    cases = [{'variant': name, 'execution_mode': mode, 'image': name+'.jpg', 'svg': name+'.svg'}
             for name, mode in [('alpha', 'standard'), ('beta', 'semantic-only'),
                                ('gamma', 'standard'), ('zeta', 'semantic-only')]]
    (archive/'index.json').write_text(json.dumps({'cases': cases}))
    (archive/'descriptions.xml').write_text('<root/>')
    workers = []

    def recheck(snapshot, output):
        rows = json.loads((snapshot/'index.json').read_text())['cases']
        workers.append([case['variant'] for case in rows])
        return {'cases': [{'variant': case['variant'], 'passed': True} for case in rows],
                'case_count': len(rows), 'passed': len(rows), 'higher_mean_delta2': []}

    monkeypatch.setattr(archive_tool, 'recheck', recheck)
    assert archive_tool.recheck_partitioned(archive, tmp_path/'output', max_cases)['passed'] == 4
    assert workers == ([['beta', 'zeta'], ['alpha', 'gamma']] if max_cases == 2 else
                       [['beta'], ['zeta'], ['alpha', 'gamma']])


def test_flame_archive_is_reported_as_deferred_without_conversion(tmp_path,monkeypatch):
    monkeypatch.delenv('RUN_DEFERRED_FLAME_TESTS',raising=False)
    cases=[dict(variant='complex',description='Eine gefuellte Flamme.',execution_mode='semantic-only')]
    active,deferred=partition_flame_cases(cases+[dict(variant='ordinary',description='Ein Kreis.')])
    assert [c['variant'] for c in active]==['ordinary']
    assert len(deferred)==1 and deferred[0]['status']=='deferred'
    archive=tmp_path/'archive';archive.mkdir()
    (archive/'index.json').write_text(json.dumps(dict(cases=cases)))
    def forbidden(*args,**kwargs):
        pytest.fail('A deferred flame must not start conversion')
    monkeypatch.setattr('tools.recheck_satisfactory_archive.subprocess.run',forbidden)
    for name,run in [('single',lambda out:recheck(archive,out)),
                     ('partitioned',lambda out:recheck_partitioned(archive,out,2))]:
        report=run(tmp_path/name)
        assert report['case_count']==report['passed']==0
        assert report['cases']==[]
        assert report['deferred_count']==1 and report['deferred_cases']==deferred
    monkeypatch.setenv('RUN_DEFERRED_FLAME_TESTS','1')
    active,deferred=partition_flame_cases(cases)
    assert active==cases and deferred==[]


def test_mixed_archive_does_not_send_deferred_images_to_cli(tmp_path,monkeypatch):
    from types import SimpleNamespace
    from pathlib import Path
    from tools.refresh_satisfactory_archive import digest
    monkeypatch.delenv('RUN_DEFERRED_FLAME_TESTS',raising=False)
    archive=tmp_path/'archive';archive.mkdir()
    rows=[]
    for name,description in [('complex','Eine Flamme.'),('ordinary','Ein Kreis.')]:
        image=archive/(name+'.jpg');image.write_bytes(b'fixture')
        svg=archive/(name+'.svg');svg.write_text('<svg/>')
        rows.append(dict(variant=name,description=description,execution_mode='semantic-only',
                         image=image.name,svg=svg.name,image_sha256=digest(image),svg_sha256=digest(svg)))
    (archive/'index.json').write_text(json.dumps(dict(cases=rows)))
    def worker(command,**kwargs):
        output=Path(command[command.index('--output-dir')+1])
        inputs=output.parent/'semantic-only-inputs'
        assert {p.name for p in inputs.iterdir()}=={'ordinary.jpg'}
        (output.parent/'reference_access.json').write_text(json.dumps(dict(blocked_svg_reads=[])))
        return SimpleNamespace(returncode=0)
    monkeypatch.setattr('tools.recheck_satisfactory_archive.subprocess.run',worker)
    report=recheck(archive,tmp_path/'out')
    assert report['case_count']==1 and report['passed']==0
    assert report['cases'][0]['variant']=='ordinary'
    assert report['deferred_count']==1


def test_catalogue_deferral_keeps_frozen_manifest_unchanged(monkeypatch):
    from tools.evaluate_adaptive_catalogue import deferred_catalogue_scope
    monkeypatch.delenv('RUN_DEFERRED_FLAME_TESTS',raising=False)
    manifest=dict(cases=[dict(name='complex',description='Eine Flamme.'),
                         dict(name='ordinary',description='Ein Kreis.')],
                  training_names=['complex','ordinary'])
    before=json.dumps(manifest)
    selected,deferred=deferred_catalogue_scope(manifest)
    assert [c['name'] for c in selected['cases']]==['ordinary']
    assert selected['training_names']==['ordinary']
    assert deferred[0]['variant']=='complex' and deferred[0]['status']=='deferred'
    assert json.dumps(manifest)==before
