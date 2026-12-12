"""Protect the frozen diagnostic inputs without rendering or converting them."""
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as ET


EVIDENCE = Path(__file__).resolve().parents[1] / 'artifacts/evaluation/failed_sample_walkthrough_2026-12-12'


def test_frozen_walkthrough_evidence_is_intact_and_does_not_claim_runtime_revision():
    manifest = json.loads((EVIDENCE / 'manifest.json').read_text(encoding='utf-8-sig'))
    assert manifest['historical_runtime_revision'] is None
    assert len(manifest['captured_from_revision']) == 40
    for entry in manifest['files']:
        path = (EVIDENCE / entry['path']).resolve()
        assert EVIDENCE.resolve() in path.parents
        assert hashlib.sha256(path.read_bytes()).hexdigest() == entry['sha256']


def test_walkthrough_distinguishes_successful_alignment_from_unconfirmed_draft():
    aligned = json.loads((EVIDENCE / 'ac0030/report.json').read_text(encoding='utf-8-sig'))
    draft = json.loads((EVIDENCE / 'ac0204/geometric-draft.json').read_text(encoding='utf-8-sig'))
    assert aligned['initial_quality']['passed'] is False
    assert aligned['final_quality']['passed'] is True
    assert aligned['stop_reason'] == 'sample_alignment_accepted'
    assert draft['result'] is True and draft['passed'] is False
    assert draft['model_confirmed'] is False and draft['stop_reason'] == 'time_limit'
    first = json.loads((EVIDENCE / 'ac0204/first-attempt.json').read_text(encoding='utf-8-sig'))
    root = ET.fromstring(first['svg'])
    assert len(root.findall('.//{*}circle')) == 1
    assert len(root.findall('.//{*}polygon')) == 3
    assert not [node for node in root.findall('.//{*}rect') if node.get('data-role') != 'background']
