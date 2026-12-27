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
