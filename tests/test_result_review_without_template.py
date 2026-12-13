import pytest

from src import imageConverterGui as gui
from src import imageConverterTemplateReview as review


@pytest.fixture
def manager(tmp_path,monkeypatch):
    monkeypatch.setattr(gui,'catalog_descriptions',lambda:{})
    jobs=gui.Jobs(tmp_path/'jobs')
    key='a'*32
    jobs.jobs[key]=dict(id=key,status='done',result=True,sample=False,description='Ein Kreis.')
    jobs.folder(key).mkdir()
    yield jobs,key
    jobs.close()


def test_result_diff_uses_the_exported_vector_without_a_template(manager,monkeypatch):
    jobs,key=manager
    candidate=jobs.folder(key)/'manual-preview.svg'
    candidate.write_text('<svg/>')
    monkeypatch.setattr(jobs,'export_file',lambda job_id:candidate)
    calls=[]
    def compare(source,svg,output,description):
        calls.append((source,svg,output,description))
        return dict(message='Vorlage noch nicht in Ordnung.',passed=False)
    monkeypatch.setattr(review,'review_template',compare)
    result=jobs.review_template(key,'result')
    assert result['kind']=='result'
    assert result['message']=='Ergebnis noch nicht in Ordnung.'
    assert calls==[(jobs.folder(key)/'source.png',candidate,jobs.folder(key)/'result-review','Ein Kreis.')]
    assert not (jobs.folder(key)/'sample.svg').exists()


def test_result_diff_reports_missing_output_and_rejects_unknown_kind(manager,monkeypatch):
    jobs,key=manager
    monkeypatch.setattr(jobs,'export_file',lambda job_id:None)
    with pytest.raises(gui.RequestError,match='Noch kein SVG-Ergebnis'):
        jobs.review_template(key,'result')
    with pytest.raises(gui.RequestError):
        jobs.review_template(key,'../result')
