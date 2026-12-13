"""Search parents may cross image-score valleys to repair semantic geometry."""
from types import SimpleNamespace

import numpy as np

from src import imageConverterDraftSearch as draft
from src import imageConverterSample as sample
from src.iCCModules import imageCompositeConverterAdaptiveSearch as adaptive
from src.iCCModules import imageCompositeConverterSearchPortfolio as portfolio


def test_repaired_template_becomes_search_parent_despite_worse_scores_on_both_renderers(monkeypatch):
    baseline = ('<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40" data-state="baseline">'
                '<circle cx="20" cy="20" r="10" fill="gray"/></svg>')
    repaired = baseline.replace('baseline','repaired').replace('cx="20"','cx="21"')
    parents=[]
    tick=[0.]

    def clock():
        tick[0]+=.001
        return tick[0]

    def quality(image,pixels,*args):
        loss=.2 if pixels[0,0,0] else .1
        return dict(normalized_mse=loss,foreground_mse=loss,
                    foreground_iou=1-loss,edge_alignment=1-loss,passed=False)

    def render(svg,*args):
        return np.full((40,40,3),int('repaired' in svg),dtype=np.uint8)

    def neighbor(svg,*args,**kwargs):
        parents.append(svg)
        return repaired

    monkeypatch.setattr(draft,'time',SimpleNamespace(time=clock,monotonic=clock))
    monkeypatch.setattr(draft,'declared_program',lambda _:None)
    monkeypatch.setattr(draft,'hypotheses',lambda *args:[])
    monkeypatch.setattr(draft,'native_neighbor',neighbor)
    monkeypatch.setattr(draft,'candidate_rank',lambda svg,q,a:
                        ('repaired' not in svg,'repaired' not in svg,True,q['normalized_mse']))
    monkeypatch.setattr(draft.shutil,'which',lambda _: 'independent-renderer')
    monkeypatch.setattr(draft.subprocess,'run',lambda *args,**kwargs:
                        SimpleNamespace(stdout=bytes([int(b'repaired' in kwargs['input'])])))
    monkeypatch.setattr(draft.cv2,'imdecode',lambda data,*args:np.full((40,40,3),int(data[0]),dtype=np.uint8))
    monkeypatch.setattr(sample,'render_svg',render)
    monkeypatch.setattr(adaptive,'vector_candidate_quality',quality)
    monkeypatch.setattr(adaptive,'pixel_quality',quality)
    monkeypatch.setattr(portfolio,'current_search',lambda:None)
    report = draft.search(np.zeros((40,40,3),dtype=np.uint8),'Ein Kreis.',
                          deadline=.5,seed=7,initial_svg=baseline,
                          consider=lambda *args:None,progress=lambda _:None)
    assert any('repaired' in svg for svg in parents)
    assert report['template_parent_rank'][:2]==(False,False)
    assert report['operators']['native_resize']>0
