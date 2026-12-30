"""Run complete native gates on archived rasters without reading their SVGs."""
from pathlib import Path
from xml.etree import ElementTree as ET

import cv2
import numpy as np
import pytest

from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions
from src.iCCModules.imageCompositeConverterModelSelection import ModelSelection
from src.iCCModules.imageCompositeConverterSearchPortfolio import search_configuration, configured_image_search
from src.iCCModules.imageCompositeConverterHouseDisk import fit_house_disk
from src.iCCModules.imageCompositeConverterSineDiagram import fit_sine_diagram
from src.iCCModules.imageCompositeConverterArcShaft import fit_arc_shaft
from src.iCCModules.imageCompositeConverterMotorValve import fit_motor_valve
from src.iCCModules.imageCompositeConverterShortLabelDisk import fit_short_label_disk
from src.iCCModules.imageCompositeConverterLabeledDisk import fit_labeled_disk
from src.iCCModules.imageCompositeConverterFlameDisk import fit_flame_disk
from tools.run_plan_b_variations import render
from tools.deferred_flame_tests import flame_tests_deferred, REASON

ROOT=Path(__file__).resolve().parents[1]
ARCHIVE=ROOT/'artifacts/satisfactory_conversions'


@pytest.mark.parametrize('name,fitter',[
    ('GE0346',fit_house_disk),('GE1411_L',fit_sine_diagram),('GE9023_1M',fit_arc_shaft),
    ('GE9023_2M',fit_arc_shaft),('GE9023_4M',fit_arc_shaft),('GE9023_5M',fit_arc_shaft),
    ('AC0232_L',fit_motor_valve),
    pytest.param('AC0835_L',fit_short_label_disk,marks=pytest.mark.per_test_timeout(60,fail_on_timeout=True)),
    ('AC0881_L',fit_labeled_disk),
    ('AC0881_M',fit_labeled_disk),('AC0881_S',fit_labeled_disk),pytest.param('GE0204_S',fit_flame_disk,
        marks=pytest.mark.skipif(flame_tests_deferred(),reason=REASON)),
])
def test_archived_native_runtime_passes_the_complete_inventory(name,fitter,request):
    image=cv2.imread(str(ARCHIVE/'images'/(name+'.jpg')))
    assert image is not None
    description=next(entry.findtext('beschreibung') for entry in ET.parse(ARCHIVE/'descriptions.xml').getroot()
                     if entry.get('key')==name)
    height,width=image.shape[:2]
    gains = []
    def error(a,b):
        loss=float(np.mean(np.abs(a.astype(float)-b.astype(float)) if name=='GE0204_S'
                           else np.square(a.astype(float)-b.astype(float))))
        if name=='AC0835_L' and np.isfinite(loss) and (not gains or gains[-1]-loss>=max(1e-9,abs(gains[-1])*.01)):
            gains.append(loss)
        return loss
    with search_configuration(mode='portfolio',adaptive=True,seed=0,budget=4096,seconds=30,max_seconds=30,
                              minimum_seconds=30 if name in {'AC0835_L','GE0204_S'} else 0):
        with configured_image_search('anonymous-archive') as session:
            session.bind_reference(image)
            session.description_assertions=description_assertions(description)
            selection=ModelSelection(image,description,render,error_fn=error)
            selected=selection.run([('native',lambda:fitter(width,height,description=description,image=image,
                render_fn=render,error_fn=error),True)])
    assert selected.state=='passed',selection.report()
    assert selected.candidate['selection_quality']['passed']
    if name=='AC0835_L':
        from PIL import ImageColor
        circle=next(e for e in ET.fromstring(selected.candidate['svg']).iter() if e.tag.rsplit('}',1)[-1]=='circle')
        assert np.ptp(ImageColor.getrgb(circle.get('stroke'))) <= 2
        assert len(gains)>=2 and gains[-1]<gains[0]
        request.node.user_properties.extend([
            ('meaningful_measurements',len(gains)),('initial_mse',gains[0]),('final_mse',gains[-1]),
            ('renderings',session.renderings),('render_budget',4096),('global_seconds',30),
        ])


def test_inverted_arc_runtime_checkpoints_the_original_image_before_the_ten_second_deadline():
    import json
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import pixel_quality
    family=next(f for f in json.loads((ROOT/'config/semantic_robustness_families.json').read_text(encoding='utf-8'))['families']
                if f['family']=='arc_shaft')
    image=cv2.imread(str(ARCHIVE/'images'/(family['variant']+'.jpg')))
    description=family['descriptions'][0]
    h,w=image.shape[:2]
    checkpoints=[]
    with search_configuration(mode='portfolio',adaptive=True,seed=17,budget=4096,
                              seconds=10,max_seconds=10,minimum_seconds=10):
        with configured_image_search('anonymous-inverted-arc') as session:
            session.bind_reference(image)
            session.description_assertions=description_assertions(description)
            session.on_validated=lambda candidate,reference,quality:checkpoints.append((candidate,reference,quality))
            result=fit_arc_shaft(w,h,description=description,image=image,render_fn=render,
                                error_fn=lambda a,b:float(np.mean(np.abs(a.astype(float)-b.astype(float)))))
    assert checkpoints
    for candidate,reference,quality in checkpoints:
        np.testing.assert_array_equal(reference,image)
        assert quality['passed'] and pixel_quality(image,render(candidate['svg'],w,h))['passed']
    assert result is not None and pixel_quality(image,result['rendered'])['passed']
