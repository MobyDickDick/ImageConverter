"""Invalid historical paint must not freeze a faulty model output."""
import pytest
from tools.evaluate_native_routes import analytic_bytes_changed


def test_semantically_invalid_baseline_does_not_freeze_wrong_paint():
    before = dict(quality={'passed': True}, description_valid=False,
                  description_error='missing_related_objects', svg_sha256='old-tinted-rim')
    after = dict(quality={'passed': True}, description_valid=True, svg_sha256='correct-grey-rim')
    assert not analytic_bytes_changed(before, after)


def test_valid_historical_outputs_still_require_identical_bytes():
    before = dict(quality={'passed': True}, description_valid=True, svg_sha256='accepted')
    assert not analytic_bytes_changed(before, dict(before))
    assert analytic_bytes_changed(before, dict(before, svg_sha256='changed'))
    unverified = dict(quality={'passed': True}, svg_sha256='accepted')
    with pytest.raises(ValueError, match='semantic validation'):
        analytic_bytes_changed(unverified, dict(before))


def test_inventory_negative_requires_specific_rejection_not_any_semantic_failure():
    from tools.evaluate_native_routes import description_outcome
    description = 'Ein Dreieck, dessen Spitze nach oben zeigt.'
    correct = '<svg xmlns="http://www.w3.org/2000/svg" width="30" height="30"><polygon points="15,3 3,25 27,25" fill="red"/></svg>'
    assert description_outcome(correct, description)['description_contract_passed']
    # A direction failure alone cannot prove an undeclared extra object.
    wrong_direction = correct.replace('15,3 3,25 27,25', '3,15 25,3 25,27')
    assert not description_outcome(wrong_direction, description)['description_contract_passed']
    assert not description_outcome(wrong_direction, description, 'unexpected_described_objects')['description_contract_passed']
    assert not description_outcome(correct, description, 'unexpected_described_objects')['description_contract_passed']
    extra = correct.replace('</svg>', '<rect x="1" y="1" width="3" height="4" fill="black"/></svg>')
    outcome = description_outcome(extra, description, 'unexpected_described_objects')
    assert outcome['description_contract_passed'] and not outcome['description_valid']
    assert not description_outcome(extra, description)['description_contract_passed']
