"""Assert pixel acceptance separately from complete description approval."""


def assert_measured_export(result):
    assert result['status'] == 'done' and result['result'], result
    evidence = result['export_quality']
    assert evidence['pixel_status'] == 'passed', evidence
    for name in ('mupdf', 'librsvg'):
        assert evidence['renderers'][name]['satisfactory'] is True, evidence
    approved = evidence['description_contract']['overall_approval']
    assert evidence['status'] == ('passed' if approved else 'draft'), evidence
    assert result['quality'] == ('passed' if approved else 'warning'), result
    assert result['export_draft'] is (not approved), result
