"""Child-only progress journal for the manually started Windows/Unix runner."""
import json
import os
from pathlib import Path
import shutil
import time

import pytest

from tools.manual_test_runner import matches_selector, excluded_node


def emit(event, **values):
    with Path(os.environ['MANUAL_TEST_EVENTS']).open('a', encoding='utf-8') as stream:
        stream.write(json.dumps(dict(event=event, **values), ensure_ascii=False)+'\n')


def pytest_collection_modifyitems(config, items):
    selection = json.loads(Path(os.environ['MANUAL_TEST_SELECTION']).read_text(encoding='utf-8'))
    missing = [p for p in selection['include'] if not any(matches_selector(item.nodeid,p) for item in items)]
    if missing:
        detail = 'Neue Testauswahl fehlt: '+', '.join(missing)
        emit('collection_error', nodeid='', detail=detail)
        raise pytest.UsageError(detail)
    kept, removed = [], []
    for item in items:
        allowed = (not selection['include'] or any(matches_selector(item.nodeid, p) for p in selection['include']))
        excluded = (item.nodeid in selection['done'] or
                    any(matches_selector(item.nodeid, p) for p in selection['exclude']) or
                    excluded_node(item.nodeid, selection['policy']))
        (kept if allowed and not excluded else removed).append(item)
    if 'history' in selection:
        from tools.cyclic_tests import order_key
        kept.sort(key=lambda item: order_key(item.nodeid, selection['history']))
    items[:] = kept
    if removed:
        config.hook.pytest_deselected(items=removed)
    emit('collected', nodes=[item.nodeid for item in kept], deselected=len(removed))


def pytest_collectreport(report):
    if report.failed:
        emit('collection_error', nodeid=report.nodeid, detail=str(report.longrepr))


_reports = {}
_temporary_paths = {}


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    yield
    if call.when == 'setup' and item.funcargs and item.funcargs.get('tmp_path') is not None:
        _temporary_paths[item.nodeid] = Path(item.funcargs['tmp_path'])


def report_details(reports):
    details = []
    for report in reports:
        if not (report.failed or report.skipped or hasattr(report, 'wasxfail')):
            continue
        text = f'{report.when}: {report.longrepr or getattr(report,"wasxfail","")}'
        if report.failed:
            for label, field in (('stdout', 'capstdout'), ('stderr', 'capstderr')):
                value = getattr(report, field, '')
                if value:
                    text += f'\nCaptured {label} (tail):\n' + value[-8192:]
        details.append(text)
    return '\n\n'.join(details)


def pytest_runtest_logreport(report):
    _reports.setdefault(report.nodeid, []).append(report)


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_protocol(item, nextitem):
    started = time.monotonic()
    emit('start', nodeid=item.nodeid)
    try:
        yield
    finally:
        reports = _reports.pop(item.nodeid, [])
        failed = [r for r in reports if r.failed]
        if failed:
            status = 'failed'
        elif any(r.skipped and hasattr(r, 'wasxfail') for r in reports):
            status = 'xfailed'
        elif any(r.skipped for r in reports):
            status = 'skipped'
        elif any(r.when == 'call' and r.passed and hasattr(r,'wasxfail') for r in reports):
            status = 'xpassed'
        elif any(r.when == 'call' and r.passed for r in reports):
            status = 'passed'
        else:
            status = 'error'
        temporary = _temporary_paths.pop(item.nodeid, None)
        workspace = os.environ.get('ICC_TEST_WORKSPACE')
        if status == 'passed' and temporary is not None and workspace:
            root = Path(workspace).resolve()
            if temporary.resolve().is_relative_to(root) and temporary.resolve() != root and not temporary.is_symlink():
                try:
                    shutil.rmtree(temporary)
                except OSError as exc:
                    emit('retention_deferred', nodeid=item.nodeid, detail=str(exc))
        emit('finish', nodeid=item.nodeid, status=status,
             seconds=round(time.monotonic()-started, 3),
             detail=report_details(reports))
