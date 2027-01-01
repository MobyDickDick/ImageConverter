"""A supplied template must survive an untranslated statement as a draft."""
import base64
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
from PIL import Image
import pytest

from src.iCCModules.imageCompositeConverterDescriptionLanguage import (
    description_assertions, validate_supported_svg_assertions, validate_svg_assertions,
)

FIXTURE = Path(__file__).parent/'fixtures/open_description_template'
DESCRIPTION = (FIXTURE/'description.txt').read_text(encoding='utf-8')
SVG = (FIXTURE/'template.svg').read_text(encoding='utf-8')


@pytest.mark.parametrize('wording,count', [('Zwei vertikale und zwei horizontale Striche.',4),
    ('Drei vertikale und zwei horizontale Linien.',5), ('2 horizontale und 3 vertikale Striche.',5)])
def test_shared_line_noun_keeps_both_quantities_and_handle(wording,count):
    from src.iCCModules.imageCompositeConverterRepresentation import description_object_limits
    assert description_object_limits('Ein Quadrat mit Griff nach rechts. '+wording)['line'] == count+1


def test_original_template_inventory_is_complete_without_hiding_symbol_strokes():
    from src.iCCModules.imageCompositeConverterDescriptionScene import mentions
    claims = description_assertions(DESCRIPTION)
    assert claims['objects'] == dict(line=5,circle=1,diagonal=1,square=1)
    assert not claims.get('symbol_strokes')
    for mention in mentions(DESCRIPTION):
        evidence = mention['evidence']
        assert DESCRIPTION[evidence['start']:evidence['end']] == evidence['text']
    gaps = validate_supported_svg_assertions(SVG,claims)
    assert any('uncompiled_relations:contact' in gap for gap in gaps)
    with pytest.raises(ValueError,match='uncompiled_relations:contact'):
        validate_svg_assertions(SVG,claims)


@pytest.mark.parametrize('damage',['extra','missing'])
def test_open_contact_never_waives_actual_inventory_errors(damage):
    root = ET.fromstring(SVG)
    if damage == 'extra':
        ET.SubElement(root,'line',x1='45',y1='3',x2='45',y2='9',stroke='black')
    else:
        root.remove(next(n for n in root if n.get('stroke')=='#ffffff'))
    with pytest.raises(ValueError,match='object_count|logical_object_count|broken_relations'):
        validate_supported_svg_assertions(ET.tostring(root,encoding='unicode'),description_assertions(DESCRIPTION))


def test_isolated_native_evaluator_reports_open_contact_instead_of_rejecting_template():
    from src.imageConverterNativeEvaluation import EvaluationContext
    pixels = np.asarray(Image.open(FIXTURE/'source.png').convert('RGB'))
    evaluator = EvaluationContext(dict(width=40,height=20,description=DESCRIPTION,baseline=SVG,
        target=base64.b64encode(pixels.tobytes()).decode('ascii')))
    result = evaluator.evaluate(SVG)
    assert result['status']=='ok' and result['description_gaps']
    assert any('contact' in gap for gap in result['description_gaps'])


def test_search_console_is_bounded_while_terminal_evidence_is_retained(tmp_path,monkeypatch,capsys):
    from src.iCCModules import imageCompositeConverterSearchPortfolio as portfolio
    import src.iCCModules.imageCompositeConverterStorage as storage
    monkeypatch.setattr(storage,'check_runtime_capacity',lambda *a,**kw: None)
    monkeypatch.setattr(portfolio.time,'monotonic',lambda: 10.)
    with portfolio.search_configuration(mode='portfolio',directory=tmp_path):
        for index in range(100):
            portfolio.progress('anonymous',event='model_slice',steps=index,details=['verbose']*100)
        portfolio.progress('anonymous',event='image_search_finished',renderings=100,satisfactory=False)
        portfolio.settings()['journal'].close()
    lines = capsys.readouterr().out.splitlines()
    assert len(lines)==2 and 'image_search_finished' in lines[-1]
    assert 'verbose' not in '\n'.join(lines)
    records = [json.loads(line) for line in (tmp_path/'progress.jsonl').read_text(encoding='utf-8').splitlines()]
    assert any(record.get('details') for record in records)
    assert records[-1]['event']=='image_search_finished'


def test_supplied_near_finished_template_produces_viewable_attempts_without_reconstruction(tmp_path,monkeypatch,request):
    import shutil
    from src.imageConverterSample import refine
    from src.imageConverterPreview import AttemptJournal
    from src import imageConverterPreview as preview
    source, sample, output = tmp_path/'input.png',tmp_path/'provided.svg',tmp_path/'out.svg'
    shutil.copyfile(FIXTURE/'source.png',source)
    shutil.copyfile(FIXTURE/'template.svg',sample)
    text = tmp_path/'description.txt'; text.write_text(DESCRIPTION,encoding='utf-8')
    original = hashlib.sha256(sample.read_bytes()).hexdigest()
    monkeypatch.setenv('ICC_GUI_PREVIEW_SOURCE',str(source))
    monkeypatch.setenv('ICC_GUI_PREVIEW_OUTPUT',str(tmp_path/'live-preview.svg'))
    monkeypatch.setenv('ICC_GUI_PREVIEW_DESCRIPTION_FILE',str(text))
    monkeypatch.setenv('ICC_TWO_INPUT_ONLY','1')
    try:
        report = refine(source,sample,output,DESCRIPTION,16.,seed=101)
        assert output.is_file() and report.get('result',True), report
        assert not report.get('restarted_from_description'), report
        assert report['evaluations'] > 1
        assert report['description_error'] and not report['passed']
        journal = AttemptJournal(tmp_path)
        assert journal.count > 1
        assert len({journal.read(n)['svg'] for n in range(1,journal.count+1)}) > 1
        assert hashlib.sha256(sample.read_bytes()).hexdigest() == original
        from src.iCCModules.imageCompositeConverterAdaptiveSearch import vector_quality_score,vector_quality_improves
        assert vector_quality_score(report['final_quality']) <= vector_quality_score(report['initial_vector_quality'])
        fields=('normalized_mse','foreground_mse','foreground_iou','edge_alignment')
        assert (all(report['final_quality'][k]==report['initial_vector_quality'][k] for k in fields)
                or vector_quality_improves(report['final_quality'],report['initial_vector_quality']))
        request.node.user_properties.extend([
            ('initial_mse',report['initial_mse']),('final_mse',report['final_mse']),
            ('attempt_count',journal.count),('template_proposals',report['template_refinement']['proposals']),
            ('template_accepted',report['template_refinement']['accepted']),
            ('result_svg',output.read_text(encoding='utf-8')),
            ('attempt_svgs',json.dumps([journal.read(n)['svg'] for n in sorted({1,max(1,journal.count//2),journal.count})]))])
    finally:
        if preview._publisher is not None:
            preview._publisher.close()
            preview._publisher = None
            preview._configuration = None


def test_alignment_evaluates_variants_with_uncompiled_contact():
    import time
    import xml.etree.ElementTree as ET
    import numpy as np
    from PIL import Image
    from src.imageConverterSample import render_svg
    from src.iCCModules.imageCompositeConverterSampleAlignment import align_sample
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
    target = np.asarray(Image.open(FIXTURE/'source.png').convert('RGB'))
    assertions = description_assertions(DESCRIPTION)
    with pytest.raises(ValueError, match='uncompiled_relations'):
        validate_svg_assertions(SVG, assertions)
    result = align_sample(ET.fromstring(SVG),target,render_svg,deadline=time.monotonic()+3.,
                          initial=render_svg(SVG,40,20),assertions=assertions,seed=101)
    assert result['evaluations'] > 0, result
    assert result['error'] < float('inf'), result
    with pytest.raises(ValueError, match='uncompiled_relations'):
        validate_svg_assertions(result['svg'], assertions)


def test_medium_supplied_template_has_reviewable_variants(tmp_path,monkeypatch,request):
    fixture = Path(__file__).parent/'fixtures/open_description_medium_template'
    monkeypatch.setitem(globals(),'FIXTURE',fixture)
    monkeypatch.setitem(globals(),'DESCRIPTION',(fixture/'description.txt').read_text(encoding='utf-8'))
    test_supplied_near_finished_template_produces_viewable_attempts_without_reconstruction(tmp_path,monkeypatch,request)
