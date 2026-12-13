import json
import threading
from types import SimpleNamespace

from tools import start_web_server as launcher


def test_background_waits_for_green_gate_without_launching_tests(tmp_path, monkeypatch):
    monkeypatch.setattr(launcher.runner, 'OUTPUT', tmp_path)
    stopped = threading.Event()
    stopped.set()
    monkeypatch.setattr(launcher.subprocess, 'Popen', lambda *a, **k: pytest_fail())
    launcher.background_tests(stopped)
    assert json.loads((tmp_path/'background-status.json').read_text())['status'] == 'stopped_before_start'


def pytest_fail():
    raise AssertionError('Kein Testprozess erwartet')


def test_background_uses_rest_resume_and_reports_failure(tmp_path, monkeypatch):
    monkeypatch.setattr(launcher.runner, 'OUTPUT', tmp_path)
    (tmp_path/'latest-new.json').write_text('{}')
    monkeypatch.setattr(launcher.runner, 'fingerprint', lambda: 'current')
    monkeypatch.setattr(launcher.runner, 'green_gate', lambda *a: True)
    commands = []
    def spawn(command, **options):
        commands.append(command)
        return SimpleNamespace(pid=123, returncode=1, poll=lambda: 1)
    monkeypatch.setattr(launcher.subprocess, 'Popen', spawn)
    launcher.background_tests(threading.Event())
    assert commands[0][-3:] == ['rest', '--report', '--resume']
    assert json.loads((tmp_path/'background-status.json').read_text())['status'] == 'failed'


def test_lock_prevents_duplicate_worker(tmp_path):
    first = launcher.acquire_lock(tmp_path/'worker.lock')
    try:
        assert first is not None
        assert launcher.acquire_lock(tmp_path/'worker.lock') is None
    finally:
        first.close()
    again = launcher.acquire_lock(tmp_path/'worker.lock')
    assert again is not None
    again.close()


def test_green_completed_rest_is_reused(tmp_path, monkeypatch):
    monkeypatch.setattr(launcher.runner, 'OUTPUT', tmp_path)
    monkeypatch.setattr(launcher.runner, 'fingerprint', lambda: 'same')
    launcher.runner.write_json(tmp_path/'latest-new.json', dict(stage='new', status='passed',
                              fingerprint='same', fingerprint_after='same'))
    launcher.runner.write_json(tmp_path/'latest-rest.json', dict(status='passed',
                              fingerprint='same', fingerprint_after='same', folder='existing'))
    monkeypatch.setattr(launcher.subprocess, 'Popen', lambda *a, **k: pytest_fail())
    launcher.background_tests(threading.Event())
    assert json.loads((tmp_path/'background-status.json').read_text())['status'] == 'up_to_date'


def test_resume_keeps_completed_results_and_failure_evidence(tmp_path, monkeypatch):
    runner = launcher.runner
    monkeypatch.setattr(runner, 'OUTPUT', tmp_path)
    monkeypatch.setattr(runner, 'fingerprint', lambda: 'same')
    monkeypatch.setattr(runner, 'stage_files', lambda *a: (['tests/test_example.py'], {}))
    old = tmp_path/'old'
    old.mkdir()
    node = 'tests/test_example.py::test_done'
    result = dict(nodeid=node, status='failed', log='old/pytest.log')
    (old/'results.jsonl').write_text(json.dumps(result)+'\n')
    runner.write_json(tmp_path/'latest-new.json', dict(stage='new', status='passed',
                      fingerprint='same', fingerprint_after='same'))
    runner.write_json(tmp_path/'latest-rest.json', dict(status='running', fingerprint='same', folder=str(old)))
    resumed = []
    def fake_file(file, include, exclude, plan, folder, record, *, completed=()):
        resumed.extend(completed)
        record(dict(nodeid='tests/test_example.py::test_remaining', status='passed'))
    monkeypatch.setattr(runner, 'run_file', fake_file)
    assert runner.run_stage('rest', {}, resume=True) == 1
    assert resumed == [node]
    report = json.loads((tmp_path/'latest-rest.json').read_text())
    assert report['counts'] == {'failed': 1, 'passed': 1}
    assert report['results'][0]['log'] == 'old/pytest.log'


def test_locked_byte_read_returns_no_lock_and_closes_handle(tmp_path, monkeypatch):
    class LockedStream:
        closed = False

        def seek(self, offset):
            pass

        def read(self, size):
            raise PermissionError('Byte durch einen anderen Worker gesperrt')

        def close(self):
            self.closed = True

    stream = LockedStream()
    from pathlib import Path
    monkeypatch.setattr(Path, 'open', lambda *a, **k: stream)
    assert launcher.acquire_lock(tmp_path/'worker.lock') is None
    assert stream.closed
