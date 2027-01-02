"""Normal phase completion must leave the established search schedule intact.

Prepared worker orchestration regressions: stage doubles advance a logical
clock without sleeping, fitting geometry or invoking a raster renderer.
"""
from types import SimpleNamespace
from xml.etree import ElementTree as ET

import numpy as np
from PIL import Image
import pytest

from src import imageConverterSample as sample


@pytest.mark.parametrize('supported,priority,stop_after_search',[
    (True,False,False),(False,False,False),(True,False,True),
    (True,True,False),(True,True,True),
])
def test_native_dispatch_preserves_legacy_phases_and_reaches_matching_constructions(
        tmp_path,monkeypatch,supported,priority,stop_after_search):
    from src import imageConverterNativeRefinement as native
    from src import imageConverterDraftSearch as draft
    from src import imageConverterSampleTriangles as triangles
    from src import imageConverterSampleTranslation as translation
    from src import imageConverterSampleCircleTriangle as circle_triangle
    from src.iCCModules import imageCompositeConverterAdaptiveSearch as adaptive
    from src.iCCModules import imageCompositeConverterSearchPortfolio as portfolio
    from src.iCCModules import imageCompositeConverterDescriptionLanguage as language
    from src.iCCModules import imageCompositeConverterSimilarity as similarity
    from src.iCCModules import imageCompositeConverterStrokeConstraints as strokes
    from src.iCCModules import imageCompositeConverterCanvas as canvas
    from src.iCCModules import imageCompositeConverterSampleAlignment as alignment
    from src.iCCModules import imageCompositeConverterLineEvidence as lines
    from src.iCCModules import imageCompositeConverterNonCompositeRuntime as runtime
    from src.iCCModules import imageCompositeConverterModelSelection as models
    from src import imageConverterTemplateTopology as topology

    clock = SimpleNamespace(now=0.,reason=None)
    events = []
    session = SimpleNamespace(evaluations=0,bind_reference=lambda _:None,
        reason=lambda:clock.reason,measured=lambda *a,**k:None,report=lambda:{})
    monkeypatch.setattr(sample,'time',SimpleNamespace(monotonic=lambda:clock.now,time=lambda:1000+clock.now))
    monkeypatch.setattr(adaptive,'current_search',lambda:session)
    monkeypatch.setattr(portfolio,'settings',lambda:dict(seed=0))
    monkeypatch.setattr(similarity,'resolve_catalog_similarity_description',lambda text,*a:SimpleNamespace(text=text))
    monkeypatch.setattr(language,'description_assertions',lambda _: {})
    monkeypatch.setattr(language,'validate_svg_assertions',lambda *a:None)
    monkeypatch.setattr(sample,'repair_sample_contract',lambda svg,*a:svg)
    monkeypatch.setattr(strokes,'constrain_stroke_width',lambda svg,*a:svg)
    monkeypatch.setattr(canvas,'contain_svg',lambda svg,*a:svg)
    monkeypatch.setattr(topology,'TemplateTopology',lambda *a:SimpleNamespace(error=lambda _:''))
    monkeypatch.setattr(lines,'UnresolvedTemplateLines',lambda *a:SimpleNamespace(error=lambda _:'',unresolved=[]))
    monkeypatch.setattr(lines,'line_evidence',lambda _:SimpleNamespace(lines=[],measure=lambda _:dict(violation=0.)))
    pixels = np.full((80,40,3),200,dtype=np.uint8)
    monkeypatch.setattr(sample,'render_svg',lambda *a:pixels.copy())
    quality = dict(passed=False,normalized_mse=.02,foreground_mse=.03,
                   foreground_iou=.8,edge_alignment=.7)
    monkeypatch.setattr(adaptive,'pixel_quality',lambda *a:dict(quality))
    monkeypatch.setattr(adaptive,'vector_candidate_quality',lambda *a:dict(quality))

    def align(root,target,render_fn,*,deadline,initial,**kwargs):
        events.append(('alignment',clock.now,deadline))
        clock.now += 10
        return dict(svg=ET.tostring(root,encoding='unicode'),rendered=initial,
                    error=.02,evaluations=1,accepted=0,transform=None)
    monkeypatch.setattr(alignment,'align_sample',align)

    def model(*args,**kwargs):
        events.append(('model',clock.now))
        clock.now += 20
        return None
    monkeypatch.setattr(runtime,'scene_reconstruction_fitters',lambda:[(model,'ordinary_model')])
    class Selection:
        def __init__(self,*args,**kwargs):
            self.stop_fn = kwargs['stop_fn']
        def stopped(self):
            return self.stop_fn()
        def attempt(self,name,propose):
            propose()
            return SimpleNamespace(candidate=None)
        def report(self):
            return {}
    monkeypatch.setattr(models,'ModelSelection',Selection)

    def stage(name):
        def complete(*args,deadline,**kwargs):
            events.append((name,clock.now,deadline))
            clock.now += 5
        return complete
    monkeypatch.setattr(lines,'fit_native_lines',stage('lines'))
    placements = []
    monkeypatch.setattr(translation,'fit_translations',
                        lambda *args,deadline,**kwargs: placements.append((clock.now,deadline)))
    monkeypatch.setattr(triangles,'fit_triangles',stage('triangles'))
    monkeypatch.setattr(circle_triangle,'fit_template',stage('circle_triangle'))
    def search(*args,deadline,**kwargs):
        events.append(('draft',clock.now,deadline))
        clock.now += 5
        if stop_after_search:
            clock.reason = 'quality_target_reached'
        return dict(stop_reason='schedule_complete')
    monkeypatch.setattr(draft,'search',search)
    def prioritize(*args):
        events.append(('native_priority',clock.now))
        return priority
    monkeypatch.setattr(native,'native_refinement_priority',prioritize)
    def available(*args):
        events.append(('native_availability',clock.now))
        return supported
    monkeypatch.setattr(native,'native_refinement_available',available)
    def refine_tail(*args,deadline,**kwargs):
        events.append(('native',clock.now,deadline))
        clock.now += 5
        return dict(proposals=0,accepted=0,operators={})
    monkeypatch.setattr(native,'fit_native_template',refine_tail)

    source,template,output = (tmp_path/name for name in ('source.png','sample.svg','result.svg'))
    Image.fromarray(np.full((80,40,3),210,dtype=np.uint8)).save(source)
    original = ('<svg xmlns="http://www.w3.org/2000/svg" width="40" height="80">'
                '<rect x="2" y="2" width="36" height="76" fill="silver" stroke="gray"/></svg>')
    template.write_text(original,encoding='utf-8')
    report = sample._refine(source,template,output,'Ein Rechteck.',100,seed=0)

    # Alignment/models/specialized fitters retain their original allowances.
    # A matching scene uses idle local allowance before the full draft loop.
    expected = ['alignment','model','lines','triangles','circle_triangle','draft']
    legacy = [e for e in events if e[0] in expected]
    assert [e[0] for e in legacy]==expected
    assert legacy[0]==('alignment',0.,75.)
    assert placements == [(30., pytest.approx(50.825))]
    assert legacy[2]==('lines',30.,44.875)
    assert legacy[3]==('triangles',35.,62.25)
    assert legacy[4]==('circle_triangle',40.,89.5)
    assert legacy[5]==('draft',50. if priority else 45.,1100.)
    assert events[5]==('native_priority',45.)
    additional = [e for e in events[6:] if e[0]!='draft']
    if priority:
        assert additional==[('native',45.,89.5)]
        assert report['template_refinement']['phase']=='local_gradient_frame_band'
    elif stop_after_search:
        assert additional==[]
        assert report['template_refinement']['phase']=='not_run'
    elif supported:
        assert additional==[('native_availability',50.),('native',50.,100.)]
        assert report['template_refinement']['phase']=='unused_time_after_legacy_search'
    else:
        assert additional==[('native_availability',50.)]
        assert report['template_refinement']['phase']=='not_run'
    assert template.read_text(encoding='utf-8')==original
    assert output.is_file() and report['result']
    assert ET.canonicalize(output.read_text(encoding='utf-8'))==ET.canonicalize(
        sample.prepare_sample(original.encode(),40,80))
    assert report['final_mse']==pytest.approx(report['initial_mse'])
