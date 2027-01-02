"""Safe manual cleanup exposed by the GUI."""
from types import SimpleNamespace
import threading
import pytest
from src import imageConverterGui as gui
from src.iCCModules import imageCompositeConverterStorage as storage


@pytest.mark.parametrize('busy', ['idle','conversion','auxiliary','catalog'])
def test_cleanup_http_endpoint_checks_all_active_lanes(tmp_path, monkeypatch, busy):
    from http.client import HTTPConnection
    import json
    monkeypatch.setattr(gui,'ROOT',tmp_path)
    monkeypatch.setattr(storage,'ROOT',tmp_path)
    jobs=gui.Jobs(tmp_path/'jobs')
    server=gui.GuiServer(('127.0.0.1',0),jobs)
    worker=threading.Thread(target=server.serve_forever,daemon=True)
    worker.start()
    calls=[]
    monkeypatch.setattr(jobs,'busy',lambda **kw: busy=='conversion')
    monkeypatch.setattr(server.workbench,'busy',lambda: busy=='auxiliary')
    monkeypatch.setattr(server.catalog_conversion,'snapshot',lambda: dict(status='running' if busy=='catalog' else 'idle'))
    from src import imageConverterTemporary as temporary
    monkeypatch.setattr(temporary,'clean_temporary',lambda *a,**kw: calls.append('clean') or dict(removed_bytes=0))
    monkeypatch.setattr(storage,'compress_results',lambda root: None)
    connection=HTTPConnection(*server.server_address,timeout=5)
    try:
        connection.request('POST','/api/storage/cleanup',body=b'{}',headers={'X-ImageConverter':'1'})
        response=connection.getresponse()
        payload=json.loads(response.read())
        assert response.status==(200 if busy=='idle' else 409),payload
        assert calls==(['clean'] if busy=='idle' else [])
    finally:
        connection.close()
        # Restore idle state before closing the owned server/managers.
        monkeypatch.setattr(jobs,'busy',lambda **kw: False)
        monkeypatch.setattr(server.workbench,'busy',lambda: False)
        server.shutdown();worker.join(timeout=5);server.server_close();jobs.close()


def test_cleanup_preserves_results_and_reports_full_budget(tmp_path, monkeypatch):
    monkeypatch.setattr(gui, 'ROOT', tmp_path)
    monkeypatch.setattr(storage, 'PROJECT_BYTES', 1)
    monkeypatch.setattr(storage, 'compress_results', lambda root: None)
    result = tmp_path / 'artifacts/gui/result.svg'
    result.parent.mkdir(parents=True)
    result.write_text('<svg/>')
    manager = SimpleNamespace(lock=threading.RLock(), busy=lambda: False)
    report = gui.Jobs.clean_auxiliary_data(manager)
    assert result.read_text() == '<svg/>'
    assert report['result_budget_full']
    assert report['saved_bytes'] >= 0


def test_cleanup_refuses_running_conversion():
    manager = SimpleNamespace(lock=threading.RLock(), busy=lambda: True)
    with pytest.raises(gui.RequestError, match='Konvertierungen stoppen'):
        gui.Jobs.clean_auxiliary_data(manager)
