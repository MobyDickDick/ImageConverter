"""Prepared report-protocol checks; no real CLI, renderer or benchmark runs."""
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from tools import run_labeled_description_recheck as runner


def failure_report(folder,reason='no_result',code='NR001'):
    report=folder/'reports/batch_failure_summary.csv'
    report.parent.mkdir(parents=True,exist_ok=True)
    report.write_text('filename;status;reason;report_code;log_file\n'
        f'neutral.jpg;description_geometry_ir_no_valid_candidate;{reason};{code};neutral_worker.log\n',encoding='utf-8')


def test_only_a_documented_old_no_result_can_lack_its_svg(tmp_path):
    before=tmp_path/'before'
    failure_report(before)
    saved,failure=runner.saved_cli_output(before,'neutral','before')
    assert saved is None and failure['reason']=='no_result'
    assert Path(failure['failure_report']).as_posix()=='before/reports/batch_failure_summary.csv'
    with pytest.raises(ValueError,match='Expected one saved CLI SVG'):
        runner.saved_cli_output(before,'neutral','after')
    with pytest.raises(ValueError,match='Expected one saved CLI SVG'):
        runner.saved_cli_output(before,'other','before')
    failure_report(before,reason='crash',code='unexpected')
    with pytest.raises(ValueError,match='Expected one saved CLI SVG'):
        runner.saved_cli_output(before,'neutral','before')


def test_ambiguous_saved_outputs_are_rejected_even_with_a_failure_record(tmp_path):
    folder=tmp_path/'before'
    failure_report(folder)
    for name in ('converted_svgs','converted_svg_failed'):
        (folder/name).mkdir()
        (folder/name/'neutral.svg').write_text('<svg/>',encoding='utf-8')
    with pytest.raises(ValueError,match='Expected one saved CLI SVG'):
        runner.saved_cli_output(folder,'neutral','before')


@pytest.mark.parametrize('after_saved,accepted',[(True,True),(True,False),(False,False)])
def test_old_failure_continues_to_new_run_without_waiving_new_failure(tmp_path,monkeypatch,after_saved,accepted):
    source=tmp_path/'source.jpg'
    source.write_bytes(b'hash-pinned input; subprocesses are stubbed')
    manifest=dict(description='New description.',label='T',provenance=dict(seed=0),cases=[dict(
        case_id='neutral',image=source.name,source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        baseline_description='Old unsupported description.')])
    path=tmp_path/'manifest.json'
    path.write_text(json.dumps(manifest),encoding='utf-8')
    output=tmp_path/'fresh'
    modes=[]; evaluated=[]
    def worker(command,**kwargs):
        assert kwargs['check'] is True
        folder=Path(command[command.index('--output-dir')+1])
        modes.append(folder.name)
        (folder.parent/'reference_access.json').write_text(json.dumps(dict(blocked_svg_reads=[])),encoding='utf-8')
        if folder.name=='after' and after_saved:
            (folder/'converted_svgs').mkdir(parents=True)
            (folder/'converted_svgs/neutral.svg').write_text('<svg/>',encoding='utf-8')
        else:
            failure_report(folder)
        return SimpleNamespace(returncode=0)
    def evaluate(manifest,root):
        evaluated.append(manifest)
        case=manifest['cases'][0]
        assert case['before_svg'] is None and case['baseline_failure']['report_code']=='NR001'
        assert (root/case['after_svg']).is_file()
        return dict(satisfaction_gate=dict(summary={},cases=[dict(satisfactory=accepted)]))
    monkeypatch.setattr(runner.subprocess,'run',worker)
    monkeypatch.setattr(runner,'evaluate',evaluate)
    monkeypatch.setattr(runner.sys,'argv',['recheck',str(path),'--output-dir',str(output)])
    if after_saved:
        assert runner.main()==(0 if accepted else 2)
        assert len(evaluated)==1
    else:
        with pytest.raises(ValueError,match='neutral/after'):
            runner.main()
        assert not evaluated
    assert modes==['before','after']


def test_evaluator_records_unmeasured_old_output_and_measures_only_the_new_svg(tmp_path,monkeypatch):
    from tools import evaluate_labeled_square_recheck as evaluator
    image=tmp_path/'source.jpg'; image.write_bytes(b'input')
    measured=[]
    svg='<svg width="64" height="64"><circle cx="32" cy="32" r="20"/></svg>'
    def measure(image_path,svg_path,*args):
        measured.append(svg_path.name)
        return dict(status='completed',svg=svg,dimensions=dict(width=64,height=64),
            mean_delta2=0.,svg_sha256='new-svg',combined_score=.97,
            metrics=dict(error_per_pixel=.01,edge_alignment=.95,object_mask_iou=.95,semantic_score=1.,dimension_match=1.))
    monkeypatch.setattr(evaluator.cv2,'imread',lambda _:np.zeros((64,64,3),dtype='uint8'))
    monkeypatch.setattr(evaluator,'measure',measure)
    case=dict(case_id='neutral',image=image.name,before_svg=None,after_svg='new.svg',
              baseline_failure=dict(reason='no_result',report_code='NR001'))
    manifest=dict(label='T',provenance=dict(commit='test',seed=0,toolchain={}),cases=[case])
    report=evaluator.evaluate(manifest,tmp_path)
    assert measured==['new.svg']
    assert report['evidence'][0]['before_svg_sha256'] is None
    assert report['evidence'][0]['before_mean_delta2'] is None
    assert report['baseline']['cases']['neutral']['metrics'] is None
    decision=report['satisfaction_gate']['cases'][0]
    assert not decision['baseline_comparable'] and not decision['improved']
    assert decision['satisfactory']
