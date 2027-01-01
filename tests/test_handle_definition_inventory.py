"""A handle and its explicit line explanation denote one physical object."""
import pytest
from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions
from src.iCCModules.imageCompositeConverterDescriptionScene import mask_handle_line_appositions, mentions

@pytest.mark.parametrize('explanation',[
    'mit Griff (dunkelgraue Linie nach unten)',
    'mit Griff (eine graue Linie nach rechts)',
    'mit Griff (graue Linie hinter dem Kreis)',
    'mit Griff nach oben. Die Kelle besteht aus einem Kreis und einer Linie',
])
@pytest.mark.parametrize('extra',[False,True])
def test_handle_explanation_is_not_an_additional_line(explanation,extra):
    text='Eine Kelle '+explanation+'.'
    if extra:text+=' Eine weitere vertikale Linie steht daneben.'
    scene=description_assertions(text)['description_scene']
    assert scene['inventory']['line']==1+int(extra),scene
    masked=mask_handle_line_appositions(text)
    assert len(masked)==len(text)
    for mention in mentions(text):
        evidence=mention['evidence']
        assert text[evidence['start']:evidence['end']]==evidence['text']


@pytest.mark.parametrize('layout,valid', [('separate',True),('connected',False),('contained',False)])
def test_declared_isolated_shape_stays_separate_from_partial_overlap(layout,valid):
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import validate_svg_assertions
    text='Zwei Kreise und ein Rechteck. Die Formen überdecken sich teilweise. Eine Form liegt getrennt.'
    rectangle={'separate':'x="60" y="10" width="10" height="10"',
               'connected':'x="18" y="10" width="18" height="18"',
               'contained':'x="8" y="18" width="2" height="2"'}[layout]
    svg=('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="40">'
         '<circle cx="15" cy="20" r="10"/><circle cx="25" cy="20" r="10"/>'
         '<rect '+rectangle+'/></svg>')
    assertions=description_assertions(text)
    assert assertions['description_scene']['relations'][0]['isolated']==1
    if valid:validate_svg_assertions(svg,assertions)
    else:
        with pytest.raises(ValueError,match='broken_relations'):
            validate_svg_assertions(svg,assertions)
    # Without the explicit exception every shape still has to overlap.
    if layout=='separate':
        with pytest.raises(ValueError,match='broken_relations'):
            validate_svg_assertions(svg,description_assertions(text.split(' Eine Form')[0]))


def test_form_history_summary_survives_regular_journal_saturation(tmp_path,monkeypatch):
    import json
    from src.iCCModules import imageCompositeConverterSearchPortfolio as portfolio
    from src.iCCModules import imageCompositeConverterStorage as storage
    monkeypatch.setattr(storage,'check_runtime_capacity',lambda *a,**kw:None)
    with portfolio.search_configuration(mode='portfolio',directory=tmp_path):
        for n in range(20):
            portfolio.progress('anonymous',event='model_slice',details='x'*20000)
        portfolio.progress('anonymous',event='form_model_comparison_finished',history_policy='learned',history={'status':'ready'})
        portfolio.progress('anonymous',event='image_search_context_finished',renderings=10)
        portfolio.settings()['journal'].close()
    path=tmp_path/'progress.jsonl'
    assert path.stat().st_size<=storage.JOURNAL_BYTES
    events=[json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]
    report=next(e for e in events if e['event']=='form_model_comparison_finished')
    assert report['history_policy']=='learned' and report['history']['status']=='ready'
    assert events[-1]['event']=='image_search_context_finished'


def test_local_export_helpers_win_over_a_foreign_tests_package(tmp_path):
    import json,subprocess,sys
    from pathlib import Path
    foreign=tmp_path/'foreign/tests';foreign.mkdir(parents=True)
    (foreign/'__init__.py').write_text('')
    root=Path(__file__).resolve().parents[1]
    script=('import sys; sys.path.insert(0,'+repr(str(root))+'); '
            'sys.path.append('+repr(str(foreign.parent))+'); '
            'from tests import export_assertions; '
            'print(export_assertions.__file__)')
    completed=subprocess.run([sys.executable,'-c',script],cwd=tmp_path,capture_output=True,text=True,check=True)
    assert Path(completed.stdout.strip()).resolve()==root/'tests/export_assertions.py'
