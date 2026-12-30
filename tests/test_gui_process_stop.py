"""Windows cancellation must preserve process-tree termination errors."""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from src import imageConverterGui as gui


def windows_process(monkeypatch, *, returncode=0, stderr='', stdout=''):
    # Replacing only this module's os binding keeps pathlib portable on Unix.
    monkeypatch.setattr(gui, 'os', SimpleNamespace(name='nt'))
    monkeypatch.setattr(gui.subprocess, 'CREATE_NO_WINDOW', 0x08000000, raising=False)
    run = Mock(return_value=SimpleNamespace(returncode=returncode, stderr=stderr, stdout=stdout))
    monkeypatch.setattr(gui.subprocess, 'run', run)
    process = Mock(pid=4321)
    process.poll.return_value = None
    return process, run


def test_windows_stop_kills_complete_tree_and_waits(monkeypatch):
    process, run = windows_process(monkeypatch)
    gui.stop_process_tree(process)
    run.assert_called_once_with(['taskkill', '/PID', '4321', '/T', '/F'],
        capture_output=True, text=True, errors='replace',
        creationflags=0x08000000, timeout=15, check=False)
    process.wait.assert_called_once_with(timeout=15)
    process.kill.assert_not_called()


@pytest.mark.parametrize('stderr,stdout', [
    ('FEHLER: Der Benutzername oder das Kennwort ist falsch.', ''),
    ('', 'Access denied'),
])
def test_windows_stop_reports_tree_failure_if_process_does_not_exit(monkeypatch, stderr, stdout):
    process, run = windows_process(monkeypatch, returncode=1, stderr=stderr, stdout=stdout)
    process.wait.side_effect = gui.subprocess.TimeoutExpired(['worker'], 15)
    with pytest.raises(RuntimeError) as error:
        gui.stop_process_tree(process)
    assert 'Prozessbaum 4321' in str(error.value)
    assert 'taskkill: 1' in str(error.value)
    assert (stderr or stdout) in str(error.value)
    run.assert_called_once()
    process.wait.assert_called_once_with(timeout=15)
    assert isinstance(error.value.__cause__, gui.subprocess.TimeoutExpired)
    # Killing only the parent would falsely claim that its children were stopped.
    process.kill.assert_not_called()


def test_windows_stop_accepts_process_exiting_during_taskkill(monkeypatch):
    process, run = windows_process(monkeypatch, returncode=128, stderr='Process not found')
    process.poll.side_effect = [None, 0]
    gui.stop_process_tree(process)
    run.assert_called_once()
    process.wait.assert_called_once_with(timeout=15)


def test_windows_stop_waits_for_exit_when_taskkill_reports_no_instance(monkeypatch):
    process, run = windows_process(monkeypatch, returncode=128,
        stderr='ERROR: There is no running instance of the task.')
    # poll can still report running while Windows is finishing termination.
    # Waiting on the process handle confirms the exit; no actual process sleeps.
    process.poll.return_value = None
    process.wait.return_value = 0
    gui.stop_process_tree(process)
    run.assert_called_once()
    process.wait.assert_called_once_with(timeout=15)
    process.kill.assert_not_called()


def test_windows_stop_leaves_already_finished_process_alone(monkeypatch):
    process, run = windows_process(monkeypatch)
    process.poll.return_value = 0
    gui.stop_process_tree(process)
    run.assert_not_called()
    process.wait.assert_not_called()
