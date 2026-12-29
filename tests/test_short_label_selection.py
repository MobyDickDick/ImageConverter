"""Preserve complete-scene acceptance when comparing native label models."""
from pathlib import Path
import cv2
import numpy as np
from src.iCCModules.imageCompositeConverterAdaptiveSearch import ImageSearch,SearchPolicy,image_search,pixel_quality,vector_candidate_quality
from src.iCCModules.imageCompositeConverterShortLabelDisk import _prefer_short_label_fit
from tools.run_plan_b_variations import render


def test_complete_label_candidate_survives_a_lower_mae_draft():
    root=Path(__file__).resolve().parents[1]
    image=cv2.imread(str(root/'artifacts/satisfactory_conversions/images/AC0838_M.jpg'))
    candidates=[]
    for name in ('complete','lower_mae_draft'):
        svg=(Path(__file__).parent/'fixtures/ac0838_selection'/f'{name}.svg').read_text(encoding='utf-8')
        raster=render(svg,image.shape[1],image.shape[0])
        candidates.append(dict(svg=svg,rendered=raster,error=float(np.abs(image.astype(float)-raster).mean())))
    complete,draft=candidates
    assert draft['error']<complete['error']
    assert all(pixel_quality(image,c['rendered'])['passed'] for c in candidates)
    assert vector_candidate_quality(image,complete['rendered'],complete['svg'])['passed']
    assert not vector_candidate_quality(image,draft['rendered'],draft['svg'])['passed']
    session=ImageSearch(SearchPolicy(),render_budget=4096)
    session.bind_reference(image)
    with image_search(session):
        assert not _prefer_short_label_fit(draft,complete,image)
        assert _prefer_short_label_fit(complete,draft,image)
