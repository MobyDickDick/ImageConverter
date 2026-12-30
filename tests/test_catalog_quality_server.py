"""Real report worker, cancellable process tree and local catalog API."""
from http.client import HTTPConnection
from contextlib import contextmanager
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time

from PIL import Image, ImageDraw
import pytest

from src import imageConverterGui as gui
from src.imageConverterCatalog import CatalogError, CatalogQuality, atomic_json
from tools.build_catalog_inventory import build, write_report
from test_catalog_inventory import prepare, quality


@pytest.fixture
def catalog(tmp_path):
    root = tmp_path/'repo'
    prepare(root, archived=True)
    image = Image.new('RGB',(40,40),'white')
    ImageDraw.Draw(image).rectangle((8,8,31,31),fill='#555555')
    image.save(root/'artifacts/images_to_convert/AA0010.jpg')
    # Signature inputs are copied as metadata; the real project module executes.
    (root/'tools').mkdir()
    for name in ('build_catalog_inventory.py','run_plan_b_variations.py',
                 'evaluate_svg_text_baseline.py','evaluate_quality_complexity_gate.py'):
        shutil.copyfile(gui.ROOT/'tools'/name,root/'tools'/name)
    rows, summary, _ = build(root,measure=lambda *args:quality())
    write_report(root,root/'artifacts/catalog_inventory',rows,summary,{})
    manager = CatalogQuality(root,tmp_path/'jobs',gui.stop_process_tree)
    yield manager
    manager.close()


def test_real_cli_worker_publishes_new_complete_report_and_retains_previous(catalog):
    old = catalog.report_folder()/'manifest.json'
    original = old.read_bytes()
    catalog.start()
    catalog.thread.join(timeout=35)
    result = catalog.snapshot()
    assert result['status'] == 'done', result
    assert result['progress']['completed'] == result['progress']['total'] == 1
    assert result['summary']['fresh_conversion_performed'] is False
    assert result['summary']['semantic_revalidation_performed'] is False
    assert old.read_bytes() == original
    assert catalog.report_folder() != old.parent
    assert len(catalog.payload()['rows']) == 1
    previous = catalog.report_folder()
    catalog.start()
    catalog.thread.join(timeout=35)
    assert catalog.snapshot()['status'] == 'done'
    assert catalog.snapshot()['summary']['measurements_reused'] >= 1
    # Keep the static source report intact, but release superseded generated
    # reports after the replacement is complete (KONS-08 storage contract).
    assert not previous.exists()
    assert old.read_bytes() == original
    assert (catalog.report_folder()/'manifest.json').is_file()
    assert len(catalog.payload()['rows']) == 1


def test_xml_correction_replaces_cached_manifest_description_without_measurement(catalog):
    from xml.etree import ElementTree as ET
    first = catalog.payload()
    original_candidates = json.loads(json.dumps(first['rows'][0]['candidates']))
    manifest = (catalog.report_folder()/'manifest.json').read_bytes()
    path = catalog.root/'artifacts/images_to_convert/Finale_Wurzelformen_V3.xml'
    tree = ET.parse(path)
    tree.find('.//beschreibung').text = 'Ein blaues Rechteck ohne Text.'
    tree.write(path,encoding='utf-8')
    updated = catalog.payload()
    row = updated['rows'][0]
    assert row['description']=='Ein blaues Rechteck ohne Text.'
    assert updated['summary']['current_descriptions_applied']
    assert updated['summary']['description_revision'] != first['summary']['description_revision']
    assert row['candidates']==original_candidates
    assert row['archive']['description_matches_catalog'] is False
    assert updated['summary']['archive_description_differences']==1
    assert (catalog.report_folder()/'manifest.json').read_bytes()==manifest
    tree.find('.//entry').remove(tree.find('.//beschreibung'))
    tree.write(path,encoding='utf-8')
    assert catalog.payload()['rows'][0]['description']==''


def test_secondary_fallback_correction_invalidates_catalog_cache(catalog):
    from xml.etree import ElementTree as ET
    primary = catalog.root/'artifacts/images_to_convert/Finale_Wurzelformen_V3.xml'
    secondary = catalog.root/'artifacts/descriptions/Finale_Wurzelformen_V3.xml'
    secondary.parent.mkdir()
    primary.replace(secondary)
    assert catalog.payload()['rows'][0]['description']=='Graues Rechteck.'
    tree = ET.parse(secondary)
    tree.find('.//beschreibung').text = 'Neue Beschreibung aus der Ersatztabelle.'
    tree.write(secondary,encoding='utf-8')
    assert catalog.payload()['rows'][0]['description']=='Neue Beschreibung aus der Ersatztabelle.'


def wait_for(path, timeout=8):
    end = time.monotonic()+timeout
    while not path.exists() and time.monotonic()<end:
        time.sleep(.02)
    assert path.exists()


def test_delete_moves_all_original_copies_and_persists_the_reduced_catalog(catalog):
    source = catalog.root/'artifacts/images_to_convert/AA0010.jpg'
    original = source.read_bytes()
    copy = source.parent/'nonconvertable'/source.name
    copy.parent.mkdir()
    copy.write_bytes(original)  # Added after the last inventory.
    previous = catalog.report_folder()/'manifest.json'
    previous_bytes = previous.read_bytes()
    result = catalog.delete_images(['AA0010.jpg'])
    assert result['deleted'] == ['AA0010.jpg']
    assert not source.exists() and not copy.exists()
    removed = list((catalog.root/'artifacts/deleted_samples').rglob('*.jpg'))
    assert len(removed) == 2 and all(p.read_bytes() == original for p in removed)
    assert previous.read_bytes() == previous_bytes
    assert (catalog.root/'artifacts/converted_images/converted_svgs/aa0010.svg').is_file()
    assert (catalog.root/'artifacts/satisfactory_conversions/images/AA0010.jpg').is_file()
    assert catalog.payload()['rows'] == []
    summary = catalog.payload()['summary']
    assert summary['catalog_bitmaps'] == summary['archived'] == 0
    assert summary['catalog_statuses'] == {} and summary['geometry_classes']['catalog_bitmaps'] == 0
    restored = CatalogQuality(catalog.root, catalog.directory, gui.stop_process_tree)
    try:
        assert restored.payload()['rows'] == []
        rows, summary, _ = build(catalog.root, measure=lambda *args: pytest.fail('No images left'))
        assert rows == [] and summary['catalog_bitmaps'] == 0
    finally:
        restored.close()


@pytest.mark.parametrize('selection', [None, [], 'AA0010.jpg', [12], ['../AA0010.jpg'],
                                      ['AA0010.jpg', 'missing.jpg']])
def test_delete_rejects_invalid_or_stale_selection_without_removing_files(catalog, selection):
    with pytest.raises(CatalogError):
        catalog.delete_images(selection)
    assert (catalog.root/'artifacts/images_to_convert/AA0010.jpg').is_file()
    assert len(catalog.payload()['rows']) == 1


def test_delete_rejects_busy_reserved_and_untrusted_paths(catalog):
    catalog.conversion_owner = object()
    with pytest.raises(CatalogError, match='stoppen'):
        catalog.delete_images(['AA0010.jpg'])
    catalog.conversion_owner = None
    row = catalog.payload()['rows'][0]
    status = row['status']
    row['status'] = 'reserved'
    with pytest.raises(CatalogError, match='Reservierte'):
        catalog.delete_images(['AA0010.jpg'])
    row['status'] = status
    row['all_source_paths'] = ['artifacts/satisfactory_conversions/images/AA0010.jpg']
    with pytest.raises(CatalogError, match='Unzulässige'):
        catalog.delete_images(['AA0010.jpg'])
    assert (catalog.root/'artifacts/images_to_convert/AA0010.jpg').is_file()


def test_delete_rolls_back_originals_when_report_publication_fails(catalog, monkeypatch):
    import tools.build_catalog_inventory as inventory
    previous = catalog.report_folder()
    def fail(*args, **kwargs):
        raise OSError('Disk full')
    monkeypatch.setattr(inventory, 'write_report', fail)
    with pytest.raises(CatalogError, match='nicht gelöscht'):
        catalog.delete_images(['AA0010.jpg'])
    assert (catalog.root/'artifacts/images_to_convert/AA0010.jpg').is_file()
    assert catalog.report_folder() == previous
    assert len(catalog.payload()['rows']) == 1


def test_cancel_kills_worker_and_child_keeps_prior_list_and_allows_restart(catalog,monkeypatch,tmp_path):
    worker = tmp_path/'slow_worker.py'
    worker.write_text('''import pathlib, subprocess, sys, time
folder=pathlib.Path(sys.argv[1])
child="import pathlib,sys,time; p=pathlib.Path(sys.argv[1]); (p/'child-ready').touch(); time.sleep(1.5); (p/'child-finished').touch()"
subprocess.Popen([sys.executable,'-c',child,str(folder)])
(folder/'ready').touch()
time.sleep(60)
''',encoding='utf-8')
    old = catalog.report_folder()/'manifest.json'
    original = old.read_bytes()
    monkeypatch.setattr(catalog,'command',lambda folder,*args:[sys.executable,str(worker),str(folder)])
    first = catalog.start()
    folder = catalog.directory/first['id']
    wait_for(folder/'child-ready')
    with pytest.raises(CatalogError,match='bereits'):
        catalog.start()
    assert catalog.cancel()['status'] in {'cancelling','cancelled'}
    catalog.thread.join(timeout=5)
    assert catalog.snapshot()['status'] == 'cancelled'
    assert catalog.process is None
    assert old.read_bytes() == original
    assert not (catalog.directory/'current.json').exists()
    time.sleep(1.7)
    assert not (folder/'child-finished').exists()
    second = catalog.start()
    assert second['id'] != first['id']
    catalog.cancel()
    catalog.thread.join(timeout=5)
    assert catalog.snapshot()['status'] == 'cancelled'


def test_failed_worker_cannot_publish_incomplete_report(catalog,monkeypatch):
    previous = catalog.report_folder()
    monkeypatch.setattr(catalog,'command',lambda *args:[sys.executable,'-c','raise SystemExit(3)'])
    catalog.start(); catalog.thread.join(timeout=5)
    assert catalog.snapshot()['status'] == 'error'
    assert catalog.report_folder() == previous


@pytest.mark.parametrize('failures', [1,5])
def test_windows_progress_replacement_conflict_does_not_abort_measurement(tmp_path,monkeypatch,failures):
    from tools import build_catalog_inventory as inventory
    path=tmp_path/'progress.json'
    path.write_text('{"completed":0}',encoding='utf-8')
    real_replace=Path.replace
    attempts=[]
    def replace(source,target):
        attempts.append(1)
        if len(attempts)<=failures:
            raise PermissionError('Windows polling reader has file open')
        return real_replace(source,target)
    monkeypatch.setattr(Path,'replace',replace)
    monkeypatch.setattr(inventory.time,'sleep',lambda seconds:None)
    assert inventory.publish_progress(path,dict(completed=1)) == (failures<5)
    assert json.loads(path.read_text())['completed'] == (1 if failures<5 else 0)
    # A later UI tick publishes the current value after the reader releases it.
    assert inventory.publish_progress(path,dict(completed=2))
    assert json.loads(path.read_text())['completed'] == 2


@pytest.mark.parametrize('fail', [False,True])
def test_inventory_work_owns_and_releases_power_scope(catalog,tmp_path,monkeypatch,fail):
    from tools import build_catalog_inventory as inventory
    from src.iCCModules import imageCompositeConverterPower as power
    events=[]
    @contextmanager
    def awake():
        events.append('acquired')
        try:
            yield
        finally:
            events.append('released')
    class Worker:
        def measure(self,*args):
            if fail:
                raise RuntimeError('intentional measurement failure')
            return quality()
        def close(self):
            events.append('worker_closed')
    monkeypatch.setattr(power,'conversion_awake',awake)
    monkeypatch.setattr(inventory,'QualityWorker',Worker)
    monkeypatch.setattr(inventory,'runtime_signature',lambda root:('fixture',{}))
    monkeypatch.setattr(sys,'argv',['inventory','--root',str(catalog.root),'--output',str(tmp_path/'fresh-report')])
    if fail:
        with pytest.raises(RuntimeError,match='intentional'):
            inventory.main()
    else:
        assert inventory.main() == 0
    assert events == ['acquired','released','worker_closed']


def test_restart_marks_interrupted_job_and_preserves_report(catalog):
    atomic_json(catalog.directory/'job.json',dict(status='running',id='a'*32))
    restored = CatalogQuality(catalog.root,catalog.directory,gui.stop_process_tree)
    try:
        assert restored.snapshot()['status'] == 'interrupted'
        assert len(restored.payload()['rows']) == 1
    finally:
        restored.close()


def test_csv_and_assets_are_limited_to_published_inventory(catalog):
    text = catalog.export_csv().decode('utf-8-sig')
    assert 'AA0010.jpg' in text and 'pixel_pass' in text
    assert 'semantic_revalidated' in text
    assert catalog.asset('artifacts/images_to_convert/AA0010.jpg').is_file()
    with pytest.raises(CatalogError):
        catalog.asset('../../README.md')
    with pytest.raises(CatalogError):
        catalog.asset('tools/build_catalog_inventory.py')
    with pytest.raises(CatalogError):
        catalog.start(force='yes')


def test_new_reservations_override_old_published_inventory_without_measurement(catalog):
    assert catalog.payload()['rows'][0]['status'] == 'pixel_pass'
    config=catalog.root/'config'
    config.mkdir()
    atomic_json(config/'real_composition_holdout_new.json',dict(
        evaluation_policy=dict(status='sealed_unrun'),cases=[dict(file='AA0010.jpg')]))
    payload=catalog.payload()
    assert payload['rows'][0]['status'] == 'reserved'
    assert payload['rows'][0]['selected'] is None and not payload['rows'][0]['candidates']
    assert payload['summary']['catalog_statuses'] == {'reserved':1}
    assert payload['summary']['groups']['AA']['statuses'] == {'reserved':1}
    assert payload['summary']['archived_current_pixel_pass'] == 0
    with pytest.raises(CatalogError):
        catalog.asset('artifacts/images_to_convert/AA0010.jpg')


def test_http_catalog_routes_downloads_and_origin_protection(catalog,monkeypatch,tmp_path):
    monkeypatch.setattr(gui,'catalog_descriptions',lambda:{})
    jobs = gui.Jobs(tmp_path/'gui')
    server = gui.GuiServer(('127.0.0.1',0),jobs)
    server.catalog.close()
    server.catalog = catalog
    thread = threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    def request(path,method='GET',headers=None,body=None):
        connection=HTTPConnection(*server.server_address,timeout=5)
        try:
            connection.request(method,path,headers=headers or {},body=body)
            response=connection.getresponse()
            return response.status,response.read()
        finally:
            connection.close()
    try:
        for path in ('/catalog','/catalog.js','/catalog.css','/api/catalog','/api/catalog/list','/api/catalog/csv','/api/catalog/json','/api/catalog/conversion'):
            assert request(path)[0] == 200
        assert b'AA0010.jpg' in request('/api/catalog/list')[1]
        assert request('/api/catalog/asset?path=tools/build_catalog_inventory.py')[0] == 403
        # These requests are rejected before body parsing. Do not race a second
        # TCP body packet against Windows closing an intentionally unread body.
        assert request('/api/catalog/start','POST',body=b'')[0] == 403
        assert request('/api/catalog/start','POST',{'X-ImageConverter':'1','Origin':'https://example.org'},b'')[0] == 403
        assert request('/api/catalog/start','POST',{'X-ImageConverter':'1'},b'[]')[0] == 400
        assert request('/api/catalog/start','POST',{'X-ImageConverter':'1'},b'{"force":"false"}')[0] == 400
        assert request('/api/catalog/cancel','POST',{'X-ImageConverter':'1'},b'{}')[0] == 200
        assert request('/api/catalog/conversion/start','POST',body=b'')[0] == 403
        assert request('/api/catalog/conversion/stop','POST',{'X-ImageConverter':'1','Origin':'https://example.org'},b'')[0] == 403
        assert request('/api/catalog/conversion/start','POST',{'X-ImageConverter':'1'},b'[]')[0] == 400
        assert request('/api/catalog/conversion/start','POST',{'X-ImageConverter':'1'},b'{"profile":[]}')[0] == 400
        assert request('/api/catalog/conversion/stop','POST',{'X-ImageConverter':'1'},b'{}')[0] == 200
        assert request('/api/catalog/acceptance','POST',body=b'')[0] == 403
        assert request('/api/catalog/acceptance','POST',{'X-ImageConverter':'1','Origin':'https://example.org'},b'')[0] == 403
        assert request('/api/catalog/acceptance','POST',{'X-ImageConverter':'1'},b'[]')[0] == 400
        assert request('/api/catalog/acceptance','POST',{'X-ImageConverter':'1'},b'{}')[0] == 400
        row = catalog.payload()['rows'][0]
        acceptance = dict(filename=row['filename'], image_sha256=row['image_sha256'],
                          svg_sha256=row['selected']['svg_sha256'], accepted=True)
        assert request('/api/catalog/acceptance','POST',{'X-ImageConverter':'1'},json.dumps(acceptance))[0] == 200
        # Fresh passing measurements retain their measured quality label even
        # when the same image/SVG pair has also been manually accepted.
        assert json.loads(request('/api/catalog/json')[1])['rows'][0]['status'] == 'pixel_pass'
        assert b'pixel_pass' in request('/api/catalog/csv')[1]
        acceptance['accepted'] = False
        assert request('/api/catalog/acceptance','POST',{'X-ImageConverter':'1'},json.dumps(acceptance))[0] == 200
        assert json.loads(request('/api/catalog/list')[1])['rows'][0]['status'] == 'pixel_pass'
        assert request('/api/catalog/delete','POST',body=b'')[0] == 403
        assert request('/api/catalog/delete','POST',{'X-ImageConverter':'1','Origin':'https://example.org'},b'')[0] == 403
        assert request('/api/catalog/delete','POST',{'X-ImageConverter':'1'},b'[]')[0] == 400
        assert request('/api/catalog/delete','POST',{'X-ImageConverter':'1'},b'{"filenames":[]}')[0] == 400
        status, body = request('/api/catalog/delete','POST',{'X-ImageConverter':'1'},b'{"filenames":["AA0010.jpg"]}')
        assert status == 200 and json.loads(body)['deleted'] == ['AA0010.jpg']
        assert json.loads(request('/api/catalog/list')[1])['rows'] == []
    finally:
        server.shutdown();thread.join(timeout=5);server.server_close();jobs.close()


def test_second_server_cannot_share_port_or_read_the_running_servers_jobs(monkeypatch,tmp_path):
    monkeypatch.setattr(gui,'catalog_descriptions',lambda:{})
    jobs = gui.Jobs(tmp_path/'first')
    server = gui.GuiServer(('127.0.0.1',0),jobs)
    def forbidden(*args, **kwargs):
        pytest.fail('A duplicate server must fail before reading or changing persisted jobs')
    monkeypatch.setattr(gui,'Jobs',forbidden)
    try:
        with pytest.raises(OSError):
            gui.GuiServer(server.server_address,directory=tmp_path/'second')
        with pytest.raises(OSError):
            gui.GuiServer(server.server_address,jobs)
        assert not jobs.closed
        assert not (tmp_path/'second').exists()
        if sys.platform == 'win32':
            import socket
            assert server.socket.getsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE) == 1
    finally:
        server.server_close();jobs.close()


@pytest.mark.parametrize('no_browser',[False,True])
def test_start_reuses_matching_server_and_opens_it_without_reading_jobs(monkeypatch,tmp_path,capsys,no_browser):
    monkeypatch.setattr(gui,'catalog_descriptions',lambda:{})
    jobs = gui.Jobs(tmp_path/'first')
    server = gui.GuiServer(('127.0.0.1',0),jobs)
    thread = threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    opened = []
    monkeypatch.setattr(gui.webbrowser,'open',opened.append)
    def forbidden(*args, **kwargs):
        pytest.fail('Opening an existing server must not reload its jobs')
    monkeypatch.setattr(gui,'Jobs',forbidden)
    try:
        args = ['--port',str(server.server_port),'--data-dir',str(jobs.directory)]
        if no_browser:
            args.append('--no-browser')
        assert gui.main(args) == 0
        assert opened == ([] if no_browser else [f'http://127.0.0.1:{server.server_port}'])
        output = capsys.readouterr()
        assert 'läuft bereits' in output.out
        assert not output.err
    finally:
        server.shutdown();thread.join(timeout=5);server.server_close();jobs.close()


def test_start_rejects_server_with_different_data_directory(monkeypatch,tmp_path,capsys):
    monkeypatch.setattr(gui,'catalog_descriptions',lambda:{})
    jobs = gui.Jobs(tmp_path/'first')
    server = gui.GuiServer(('127.0.0.1',0),jobs)
    thread = threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    opened = []
    monkeypatch.setattr(gui.webbrowser,'open',opened.append)
    try:
        assert gui.main(['--port',str(server.server_port),'--data-dir',str(tmp_path/'other')]) == 1
        assert not opened and not (tmp_path/'other').exists()
        assert 'GUI konnte nicht gestartet werden' in capsys.readouterr().err
    finally:
        server.shutdown();thread.join(timeout=5);server.server_close();jobs.close()


def test_stop_command_closes_server_and_both_conversion_processes(monkeypatch,tmp_path,capsys):
    monkeypatch.setattr(gui,'catalog_descriptions',lambda:{})
    jobs = gui.Jobs(tmp_path/'gui')
    server = gui.GuiServer(('127.0.0.1',0),jobs)
    data = tmp_path/'source.png'
    Image.new('RGB',(40,40),'white').save(data)
    options = ({'creationflags':subprocess.CREATE_NO_WINDOW} if sys.platform == 'win32'
               else {'start_new_session':True})
    processes = []
    for background in (False,True):
        uploaded = jobs.upload('test.png',data.read_bytes())
        jobs.jobs[uploaded['id']].update(status='running',started=time.time(),catalog_background=background)
        process = subprocess.Popen([sys.executable,'-c','import time; time.sleep(60)'],**options)
        jobs.processes[uploaded['id']] = process
        processes.append(process)
    def serve():
        try:
            server.serve_forever(poll_interval=.05)
        finally:
            server.server_close()
    thread = threading.Thread(target=serve,daemon=True)
    thread.start()
    try:
        args = ['--stop','--port',str(server.server_port),'--data-dir',str(jobs.directory)]
        assert gui.main(args) == 0
        thread.join(timeout=5)
        assert not thread.is_alive()
        assert jobs.closed
        assert all(process.poll() is not None for process in processes)
        assert all(job['status'] == 'cancelled' for job in jobs.jobs.values())
        assert 'Webserver gestoppt' in capsys.readouterr().out
        # Repeating the stop command is harmless and does not launch a server.
        assert gui.main(args) == 0
        assert 'bereits gestoppt' in capsys.readouterr().out
    finally:
        server.shutdown();thread.join(timeout=5);server.server_close()


def test_stop_command_rejects_another_data_directory(monkeypatch,tmp_path,capsys):
    monkeypatch.setattr(gui,'catalog_descriptions',lambda:{})
    jobs = gui.Jobs(tmp_path/'first')
    server = gui.GuiServer(('127.0.0.1',0),jobs)
    thread = threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    try:
        assert gui.main(['--stop','--port',str(server.server_port),'--data-dir',str(tmp_path/'other')]) == 1
        assert gui.existing_gui(server.server_port,jobs.directory)
        assert not jobs.closed and thread.is_alive()
        assert 'kein passender' in capsys.readouterr().err
    finally:
        server.shutdown();thread.join(timeout=5);server.server_close()


@pytest.mark.skipif(sys.platform != 'win32',reason='Windows CMD launchers')
def test_cmd_launchers_start_and_stop_a_real_server(tmp_path):
    environment = dict(os.environ,PYTHONIOENCODING='utf-8')
    # An isolated checkout may have no local .venv; its PATH fallback must
    # use the interpreter and dependencies running this integration test.
    environment['PATH'] = str(Path(sys.executable).parent)+os.pathsep+environment.get('PATH','')
    process = subprocess.Popen(
        ['cmd.exe','/c',str(gui.ROOT/'startWebServer.cmd'),'--no-browser','--port','0',
         '--data-dir',str(tmp_path/'gui')],cwd=gui.ROOT,env=environment,
        stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',
        creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        first_line = process.stdout.readline().strip()
        assert first_line.startswith('ImageConverter wird gestartet;'), first_line
        first_line = process.stdout.readline().strip()
        assert first_line.startswith('ImageConverter: http://127.0.0.1:'), first_line
        port = first_line.rsplit(':',1)[1]
        stopped = subprocess.run(
            ['cmd.exe','/c',str(gui.ROOT/'stopWebServer.cmd'),'--port',port,
             '--data-dir',str(tmp_path/'gui')],cwd=gui.ROOT,env=environment,
            stdin=subprocess.DEVNULL,capture_output=True,text=True,encoding='utf-8',
            creationflags=subprocess.CREATE_NO_WINDOW,timeout=30)
        assert stopped.returncode == 0, stopped.stdout+stopped.stderr
        assert 'Webserver gestoppt' in stopped.stdout
        assert process.wait(timeout=10) == 0
    finally:
        if process.poll() is None:
            gui.stop_process_tree(process)
        process.communicate(timeout=10)


@pytest.mark.parametrize('config', [dict(application='other'), [],
    dict(application='imageconverter_gui',api_version=1,project_root='elsewhere',data_directory='elsewhere')])
def test_existing_gui_rejects_unrelated_server_metadata(monkeypatch,tmp_path,config):
    import io
    class Opener:
        def open(self,*args,**kwargs):
            return io.BytesIO(json.dumps(config).encode())
    monkeypatch.setattr(gui,'build_opener',lambda *args:Opener())
    assert gui.existing_gui(8766,tmp_path) is None


@pytest.mark.parametrize('parallel', [False, True])
def test_existing_gui_warns_when_reusing_server_without_parallel_slots(monkeypatch,tmp_path,capsys,parallel):
    import io
    config = dict(application='imageconverter_gui', api_version=1,
                  project_root=str(gui.ROOT), data_directory=str(tmp_path),
                  source_revision=gui.source_revision())
    if parallel:
        config['parallel_background_conversion'] = True
    class Opener:
        def open(self,*args,**kwargs):
            return io.BytesIO(json.dumps(config).encode())
    monkeypatch.setattr(gui,'build_opener',lambda *args:Opener())
    assert gui.existing_gui(8766,tmp_path,warn_outdated=True) == 'http://127.0.0.1:8766'
    output = capsys.readouterr().out
    assert ('stopWebServer.cmd' in output) is (not parallel)


def test_service_state_publication_retries_short_windows_file_locks(tmp_path,monkeypatch):
    from src import imageConverterCatalog as module
    destination = tmp_path/'state.json'
    original = Path.replace
    attempts = []
    def replace(source,target):
        attempts.append(1)
        if len(attempts) < 3:
            raise PermissionError('Temporary Windows file lock')
        return original(source,target)
    monkeypatch.setattr(Path,'replace',replace)
    monkeypatch.setattr(module.time,'sleep',lambda seconds:None)
    atomic_json(destination,dict(status='running',completed=1))
    assert json.loads(destination.read_text())['completed'] == 1
    assert len(attempts) == 3
