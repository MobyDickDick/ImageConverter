"""Prepared offline evidence checks; no renderers or conversions involved."""
import hashlib

from tools.review_saved_raster_evidence import summarize_comparison


def candidate(tmp_path, *, mupdf=True, librsvg=False):
    svg = tmp_path/'candidate.svg'
    svg.write_text('<svg/>', encoding='utf-8')
    return dict(path=str(svg), sha256=hashlib.sha256(svg.read_bytes()).hexdigest(),
        renderers=dict(mupdf=dict(satisfactory=mupdf), librsvg=dict(satisfactory=librsvg)))


def test_saved_disagreement_does_not_claim_renderer_bug(tmp_path):
    result = summarize_comparison(dict(cases=[candidate(tmp_path)]), project_root=tmp_path)
    assert result['candidates'][0]['group'] == 'renderer_gate_disagreement'
    assert result['cause_proven'] is False
    assert result['regional_evidence'] == 'not_recorded'


def test_changed_svg_cannot_reuse_saved_metrics(tmp_path):
    case = candidate(tmp_path)
    (tmp_path/'candidate.svg').write_text('<svg>changed</svg>', encoding='utf-8')
    result = summarize_comparison(dict(cases=[case]), project_root=tmp_path)
    assert result['candidates'][0]['identity'] == 'changed'
    assert result['candidates'][0]['group'] == 'unverified'


def test_missing_svg_and_renderer_remain_unverified(tmp_path):
    case = candidate(tmp_path)
    del case['renderers']['librsvg']
    result = summarize_comparison(dict(cases=[case]), project_root=tmp_path)
    assert result['candidates'][0]['group'] == 'unverified'
    (tmp_path/'candidate.svg').unlink()
    assert summarize_comparison(dict(cases=[case]), project_root=tmp_path)['candidates'][0]['identity'] == 'missing'


def test_byte_identical_export_is_distinct_from_new_improvement(tmp_path):
    case = candidate(tmp_path, librsvg=True)
    result = summarize_comparison(dict(cases=[case, case]), project_root=tmp_path)
    assert result['initial_equals_export'] is True
    assert result['export_count'] == 1
    assert result['candidates'][-1]['group'] == 'passed'


def test_initial_only_is_not_an_export(tmp_path):
    result = summarize_comparison(dict(cases=[candidate(tmp_path)]), project_root=tmp_path)
    assert result['export_count'] == 0
    assert result['initial_equals_export'] is None
