"""Seeds change measured sample geometry, including on acceptance plateaus."""
import json
import random
import time
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
import pytest
from PIL import Image

from src.imageConverterSample import prepare_sample, render_svg
from src.iCCModules.imageCompositeConverterAdaptiveSearch import (
    candidate_identity, pixel_quality, raster_identity,
)
from src.iCCModules.imageCompositeConverterSampleAlignment import align_sample
from src.iCCModules.imageCompositeConverterSearchPortfolio import standalone_image_search


ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.per_test_timeout(60, fail_on_timeout=True)
SVG = ('<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64">'
       '<circle id="motif" cx="32" cy="32" r="20" fill="#bbbbbb" stroke="#555555" stroke-width="2"/></svg>')


def alignment(svg, target, seed, budget, *, plateau=False):
    h, w = target.shape[:2]
    initial = render_svg(svg, w, h)
    requests, rasters = [], []

    def renderer(candidate, width, height):
        pixels = initial.copy() if plateau else render_svg(candidate, width, height)
        requests.append(candidate_identity(candidate))
        rasters.append(raster_identity(pixels))
        return pixels

    with standalone_image_search('sample-seed-regression', seconds=60, seed=seed,
                                 render_budget=budget) as session:
        result = align_sample(ET.fromstring(svg), target, renderer,
                              deadline=time.monotonic()+60, initial=initial, seed=seed)
        assert session.renderings == len(requests) <= budget
    return result, requests, rasters


def test_short_sample_budget_replays_and_changes_actual_geometry_and_pixels():
    target = render_svg(SVG.replace('r="20"', 'r="12"'), 64, 64)
    a, requests_a, pixels_a = alignment(SVG, target, 17, 32)
    random.seed(999)
    np.random.seed(999)
    replay, requests_replay, pixels_replay = alignment(SVG, target, 17, 32)
    b, requests_b, pixels_b = alignment(SVG, target, 18, 32)
    assert len(requests_a) == len(requests_b) == 32
    assert requests_replay == requests_a and pixels_replay == pixels_a
    assert replay['svg'] == a['svg']
    # The first measured geometry already changes; comparing sets also rules
    # out a mere permutation of the same probes or seed metadata in a trace.
    assert requests_a[0] != requests_b[0]
    assert set(requests_a) != set(requests_b)
    assert set(pixels_a) != set(pixels_b)
    initial = render_svg(SVG, 64, 64)
    baseline = float(np.square(initial.astype(float)-target).mean()/255**2)
    assert a['error'] <= baseline and b['error'] <= baseline


def test_passing_plateau_gets_new_proposals_throughout_complete_sweeps():
    initial = render_svg(SVG, 64, 64)
    target = initial.copy()
    target[initial < 255] -= 1
    assert pixel_quality(target, initial)['passed']
    a, proposals_a, _ = alignment(SVG, target, 17, 2048, plateau=True)
    b, proposals_b, _ = alignment(SVG, target, 2**64-1, 2048, plateau=True)
    assert a['search_control']['seeded_proposals'] >= 7
    assert b['search_control']['seeded_proposals'] >= 7
    assert set(proposals_a) != set(proposals_b)
    # Equally good candidates must not displace the incumbent for variety.
    assert candidate_identity(a['svg']) == candidate_identity(b['svg']) == candidate_identity(SVG)
    assert a['accepted'] == b['accepted'] == 0
    assert len(proposals_a) < 2048 and len(proposals_b) < 2048


def test_better_seeded_branch_can_win_without_moving_the_coordinate_anchor():
    initial = render_svg(SVG, 64, 64)
    target = render_svg(SVG.replace('r="20"', 'r="12"'), 64, 64)
    requests = []

    def renderer(candidate, width, height):
        requests.append(candidate)
        return target.copy() if len(requests) == 1 else initial.copy()

    with standalone_image_search('sample-branch-selection', seconds=60, seed=17,
                                 render_budget=32):
        result = align_sample(ET.fromstring(SVG), target, renderer,
                              deadline=time.monotonic()+60, initial=initial, seed=17)
    assert result['error'] == 0 and result['accepted'] == 1
    assert result['svg'] == requests[0]
    assert candidate_identity(result['svg']) != candidate_identity(SVG)
    assert np.array_equal(result['rendered'], target)


def test_reported_ac0100_sample_has_seed_specific_rendered_variants(tmp_path):
    source = ROOT/'artifacts/images_to_convert/AC0100_M.jpg'
    sample = ROOT/'artifacts/samples/AC0100_M.svg'
    original = sample.read_bytes()
    with Image.open(source) as opened:
        target = np.asarray(opened.convert('RGB'))
    h, w = target.shape[:2]
    svg = prepare_sample(original, w, h)
    results = []
    for seed in (17, 18):
        result, requests, rasters = alignment(svg, target, seed, 32)
        assert len(requests) == 32
        assert result['search_control']['seeded_proposals'] > 0
        (tmp_path/f'seed-{seed}.svg').write_text(result['svg'], encoding='utf-8')
        results.append((result, requests, rasters))
    assert set(results[0][1]) != set(results[1][1])
    assert set(results[0][2]) != set(results[1][2])
    from tools.evaluate_svg_text_baseline import render_librsvg
    reference = render_librsvg(svg, w, h)
    baseline = float(np.square(reference.astype(float)-target[:, :, ::-1]).mean()/255**2)
    evidence = []
    images = [target, reference[:, :, ::-1]]
    for seed, (result, requests, rasters) in zip((17, 18), results):
        pixels = render_librsvg(result['svg'], w, h)
        error = float(np.square(pixels.astype(float)-target[:, :, ::-1]).mean()/255**2)
        assert error <= baseline + .0002
        images.append(pixels[:, :, ::-1])
        evidence.append(dict(seed=seed, report=result['search_control'],
                             independent_mse=error, geometry_identities=requests,
                             raster_identities=rasters))
    Image.fromarray(np.concatenate(images, axis=1)).resize((w*24, h*6)).save(tmp_path/'comparison.png')
    (tmp_path/'seed-evidence.json').write_text(json.dumps(dict(
        independent_baseline_mse=baseline, runs=evidence), indent=2), encoding='utf-8')
    assert sample.read_bytes() == original
