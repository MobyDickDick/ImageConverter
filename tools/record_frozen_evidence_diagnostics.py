"""Record current renderer measurements of sealed evidence on GitHub Actions."""
import json
from pathlib import Path
from tools.evaluate_checkmark_disk_recheck import evaluate as checkmark
from tools.evaluate_gradient_junction_recheck import evaluate as junction

if __name__ == '__main__':
    output = Path('ci-suite/frozen-evidence')
    output.mkdir(parents=True, exist_ok=True)
    for name, evaluate in [('checkmark_disk', checkmark), ('down_gradient_junction', junction), ('right_gradient_junction', junction)]:
        root = Path('artifacts/evaluation')/(name+'_recheck_v1')
        report = evaluate(json.loads((root/'manifest.json').read_text(encoding='utf-8')), root)
        (output/(name+'.json')).write_text(json.dumps(report, indent=2), encoding='utf-8')
