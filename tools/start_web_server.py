"""Start the GUI; background regression work requires explicit opt-in."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import threading

from tools import manual_test_runner as runner


def acquire_lock(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    stream = path.open('a+b')
    try:
        # Windows byte-range locks also deny reads by competing handles.
        stream.seek(0)
        if not stream.read(1):
            stream.write(b'0')
            stream.flush()
        stream.seek(0)
        if os.name == 'nt':
            import msvcrt
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        stream.close()
        return None
    return stream


def background_tests(stopped):
    lock = acquire_lock(runner.OUTPUT/'background.lock')
    if lock is None:
        print('Bestehender Hintergrund-Testlauf bleibt aktiv.', file=sys.stderr, flush=True)
        return
    process = None
    status = runner.OUTPUT/'background-status.json'
    log_path = runner.OUTPUT/'background.log'
    try:
        runner.write_json(status, dict(status='waiting_for_new', log=str(log_path)))
        print('Hintergrundtests warten auf grüne neue Tests. Status: '+str(status), file=sys.stderr, flush=True)
        observed = None
        while not stopped.is_set():
            try:
                gate = (runner.OUTPUT/'latest-new.json').read_bytes()
                if gate != observed:
                    observed = gate
                    if runner.green_gate(json.loads(gate), runner.fingerprint()):
                        break
            except (OSError, ValueError):
                pass
            stopped.wait(5)
        if stopped.is_set():
            runner.write_json(status, dict(status='stopped_before_start', log=str(log_path)))
            return
        options = (dict(creationflags=subprocess.CREATE_NO_WINDOW | subprocess.BELOW_NORMAL_PRIORITY_CLASS)
                   if os.name == 'nt' else dict(start_new_session=True))
        current = runner.fingerprint()
        try:
            previous = json.loads((runner.OUTPUT/'latest-rest.json').read_text(encoding='utf-8'))
        except (OSError, ValueError):
            previous = {}
        if (previous.get('status') == 'passed'
                and previous.get('fingerprint') == current
                and previous.get('fingerprint_after') == current):
            runner.write_json(status, dict(status='up_to_date', log=str(log_path),
                                           folder=previous.get('folder')))
            return
        with log_path.open('ab') as log:
            process = subprocess.Popen(
                [sys.executable, '-u', '-m', 'tools.manual_test_runner',
                 'rest', '--report', '--resume'],
                cwd=runner.ROOT, stdout=log, stderr=subprocess.STDOUT, **options)
            runner.write_json(status, dict(status='running', pid=process.pid, log=str(log_path)))
            while process.poll() is None and not stopped.wait(1):
                pass
            if process.poll() is None:
                runner.stop_worker(process)
                result = 'stopped'
            else:
                result = ('passed' if process.returncode == 0 else
                          'waiting_for_new' if process.returncode == 2 else
                          'incomplete' if process.returncode == 3 else 'failed')
            runner.write_json(status, dict(status=result, returncode=process.returncode,
                                           log=str(log_path)))
    except Exception as exc:
        runner.write_json(status, dict(status='error', detail=str(exc), log=str(log_path)))
        print('Hintergrundtests konnten nicht ausgeführt werden: '+str(exc), file=sys.stderr, flush=True)
    finally:
        if process is not None and process.poll() is None:
            runner.stop_worker(process)
        lock.close()


def main(argv=None):
    stopped = threading.Event()
    server = subprocess.Popen([sys.executable, '-m', 'src.imageConverterGui',
                               *(sys.argv[1:] if argv is None else argv)], cwd=runner.ROOT,
                              stdout=subprocess.PIPE, text=True, encoding='utf-8',
                              env=dict(os.environ, PYTHONIOENCODING='utf-8'))
    # Manual stages are user-started. Background rest runs require opt-in.
    worker = (threading.Thread(target=background_tests, args=(stopped,), name='existing-tests')
              if os.environ.get('IMAGE_CONVERTER_BACKGROUND_TESTS')=='1' else None)
    try:
        for line in server.stdout:
            print(line, end='', flush=True)
            if worker is not None and line.startswith('ImageConverter: http://') and worker.ident is None:
                worker.start()
        return server.wait()
    except KeyboardInterrupt:
        runner.stop_worker(server)
        return 130
    finally:
        stopped.set()
        if worker is not None and worker.ident is not None:
            worker.join()


if __name__ == '__main__':
    raise SystemExit(main())
