from __future__ import annotations

from pathlib import Path
import json
import shutil
from xml.etree import ElementTree as ET

import pytest
import src.imageCompositeConverter as converter


INPUT_DIR = Path("artifacts/images_to_convert")
DESCRIPTIONS = INPUT_DIR / "Finale_Wurzelformen_V3.xml"


def test_ac08_regression_smoke_run_creates_expected_outputs(tmp_path: Path) -> None:
    """Run a tiny conversion slice to detect regressions in the conversion pipeline early."""
    output_dir = tmp_path / "converted"
    inputs = tmp_path/'inputs'
    inputs.mkdir()
    shutil.copyfile(INPUT_DIR/'AC0800_M.jpg', inputs/'AC0800_M.jpg')

    exit_code = converter.main(
        [
            str(inputs),
            "--descriptions-path",
            str(DESCRIPTIONS),
            "--output-dir",
            str(output_dir),
            "--start",
            "AC0800_M",
            "--end",
            "AC0800_M",
        ]
    )

    assert exit_code == 0
    assert (output_dir / "converted_svgs" / "AC0800_M.svg").exists()
    assert (output_dir / "reports" / "Iteration_Log.csv").exists()


@pytest.fixture
def algorithmic_heat_inputs(tmp_path: Path):
    """Own the model contract; live user descriptions may request other topology."""
    inputs = tmp_path/'inputs'
    inputs.mkdir()
    description = ('graues Rechteck, Plus-Zeichen oben links, Farbverlauf horizontal '
                   'dunkel-hell-dunkel graue Diagonale oben rechts nach unten links')
    root = ET.Element('forms')
    for variant in ('AC0010', 'AC0100_L', 'AC0100_M', 'AC0100_S'):
        shutil.copyfile(INPUT_DIR/f'{variant}.jpg', inputs/f'{variant}.jpg')
        entry = ET.SubElement(root, 'entry', key=variant)
        ET.SubElement(entry, 'beschreibung').text = description
    descriptions = tmp_path/'description.xml'
    ET.ElementTree(root).write(descriptions, encoding='utf-8')
    return inputs, descriptions


@pytest.mark.parametrize('variant', ('AC0010', 'AC0100_L', 'AC0100_M', 'AC0100_S'))
@pytest.mark.per_test_timeout(300, fail_on_timeout=True)
def test_ac0100_quality_uses_algorithmic_elementwise_fit(tmp_path: Path, algorithmic_heat_inputs, variant) -> None:
    """Each size must fit the fixed single-frame contract without template transfer."""
    output_dir = tmp_path / "ac0100"
    inputs, descriptions = algorithmic_heat_inputs

    variants = (variant,)
    for variant in variants:
        exit_code = converter.main(
            [
                str(inputs),
                "--descriptions-path",
                str(descriptions),
                "--output-dir",
                str(output_dir),
                "--start",
                variant,
                "--end",
                variant,
                "--deterministic-order",
                "--search-seed", "17",
            ]
        )
        assert exit_code == 0

    bestlist = (output_dir / "reports" / "conversion_bestlist.csv").read_text(encoding="utf-8")
    rows = [line.split(";") for line in bestlist.splitlines()[1:] if line.strip()]
    assert {row[0] for row in rows} == set(variants)
    results = json.loads((output_dir/'reports/conversion_result_map.json').read_text(encoding='utf-8'))
    for row in rows:
        record = results[row[0]+'.jpg']
        assert record['search_satisfactory'] is True  # This case measures the algorithmic fit.
        assert row[2] == ('validated' if record['overall_approval'] else 'draft')
        assert record['overall_approval'] == record['description_contract']['overall_approval']
    for row in rows:
        best_error = float(row[4])
        mean_delta2 = float(row[6])
        quality_limits = {
            "AC0010": (25.0, 3000.0),
            "AC0100_L": (18.0, 1800.0),
            "AC0100_M": (18.0, 1600.0),
            "AC0100_S": (18.0, 1600.0),
        }
        max_best_error, max_mean_delta2 = quality_limits[row[0]]
        assert best_error < max_best_error
        assert mean_delta2 < max_mean_delta2

    for variant in variants:
        log = (output_dir / "reports" / f"{variant}_element_validation.log").read_text(encoding="utf-8")
        # The final validation log can be rewritten after native refinement.
        # The search journal retains the actual model's successful acceptance.
        events = [json.loads(line) for line in (output_dir/'search/progress.jsonl').read_text(
            encoding='utf-8').splitlines() if line.strip()]
        assert any(event.get('event') == 'model_outcome'
                   and event.get('model') == 'non_composite_raster_heat_panel'
                   and event.get('state') == 'passed' for event in events)
        assert "status=non_composite_plan_b_sample_svg_selected" not in log
        assert "template_transfer" not in log
        import cv2
        from tools.run_plan_b_variations import measure_quality
        svg = (output_dir/'converted_svgs'/f'{variant}.svg').read_text(encoding='utf-8')
        assert measure_quality(cv2.imread(str(INPUT_DIR/f'{variant}.jpg')), svg)['satisfactory']
