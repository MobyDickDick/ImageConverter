"""GitHub-only diagnostic runner for conservative fitter rejection sites."""
from __future__ import annotations

import json
from pathlib import Path
import sys


def main():
    import pytest
    observed = {}
    modules = {'imageCompositeConverterAxialPanel.py', 'imageCompositeConverterHollowCrossPanel.py',
               'imageCompositeConverterLabeledSquare.py', 'imageCompositeConverterSquareStem.py',
               'imageCompositeConverterPairedLinePanel.py', 'imageCompositeConverterNestedPanel.py',
               'imageCompositeConverterCrossedGradientPanel.py', 'imageCompositeConverterInteriorMark.py'}

    def describe(value):
        if value is None or isinstance(value, (str, bool, int, float)):
            return value if not isinstance(value, str) else value[:300]
        if hasattr(value, 'shape'):
            if value.size <= 32:
                return value.tolist()
            return dict(shape=list(value.shape), dtype=str(value.dtype))
        if isinstance(value, dict):
            return {str(k): describe(v) for k, v in value.items() if k not in {'svg', 'rendered'}}
        if isinstance(value, (list, tuple)) and len(value) < 25:
            return [describe(v) for v in value]
        return type(value).__name__

    def trace(frame, event, value):
        nonlocal observed
        filename = Path(frame.f_code.co_filename).name
        if filename == 'imageCompositeConverterModelSelection.py' and event == 'call' and frame.f_code.co_name == 'record':
            outcome = frame.f_locals.get('outcome')
            if outcome is not None and outcome.state in {'exhausted', 'draft'}:
                print('[model-diagnostic] '+str(outcome.model)+' '+str(outcome.state)+' '+str(outcome.reason)+' '+str((outcome.candidate or {}).get('selection_quality')), flush=True)
        if filename not in modules:
            return None
        if event == 'return' and ('fit' in frame.f_code.co_name or 'observe' in frame.f_code.co_name) and observed.get(filename, 0) < 40:
            observed[filename] = observed.get(filename, 0)+1
            record = dict(file=filename, function=frame.f_code.co_name, line=frame.f_lineno,
                          returned=describe(value), locals={k: describe(v) for k, v in frame.f_locals.items()
                          if not callable(v) and not k.startswith('__')})
            print('[fit-diagnostic] '+json.dumps(record, default=str), flush=True)
        return trace

    arguments = list(sys.argv[1:])
    runtime_only = '--runtime-only' in arguments
    if runtime_only:
        arguments.remove('--runtime-only')

    class RuntimeDiagnostics:
        def pytest_collection_modifyitems(self, config, items):
            if not runtime_only:
                return
            selected, remaining = [], []
            for item in items:
                target = selected if any(word in item.name for word in (
                    'runtime', 'dispatch', 'insufficient', 'small_pale', 'small_gray',
                    '22x44-probe_07', '22x40-probe_09')) else remaining
                target.append(item)
            items[:] = selected
            config.hook.pytest_deselected(items=remaining)

    sys.settrace(trace)
    try:
        return pytest.main(['-q', '-s', *arguments], plugins=[RuntimeDiagnostics()])
    finally:
        sys.settrace(None)


if __name__ == '__main__':
    raise SystemExit(main())
