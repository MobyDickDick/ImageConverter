"""A still-running server must not silently hide source corrections."""
import io
import json

import pytest

from src import imageConverterGui as gui


@pytest.mark.parametrize('revision', [None, 'old-source', 'current-source'])
def test_reused_server_reports_stale_or_unknown_sources(monkeypatch, tmp_path, capsys, revision):
    config = dict(application='imageconverter_gui', api_version=1,
                  project_root=str(gui.ROOT), data_directory=str(tmp_path),
                  parallel_background_conversion=True, source_revision=revision)

    class Opener:
        def open(self, *args, **kwargs):
            return io.BytesIO(json.dumps(config).encode())

    monkeypatch.setattr(gui, 'build_opener', lambda *args: Opener())
    monkeypatch.setattr(gui, 'source_revision', lambda: 'current-source')
    assert gui.existing_gui(8766, tmp_path, warn_outdated=True) == 'http://127.0.0.1:8766'
    assert ('stopWebServer.cmd' in capsys.readouterr().out) == (revision != 'current-source')


def test_source_revision_tracks_nested_converter_changes(monkeypatch, tmp_path):
    monkeypatch.setattr(gui, 'ROOT', tmp_path)
    module = tmp_path / 'src' / 'nested' / 'converter.py'
    module.parent.mkdir(parents=True)
    module.write_text('value = 1', encoding='utf-8')
    before = gui.source_revision()
    assert gui.source_revision() == before
    module.write_text('value = 2', encoding='utf-8')
    assert gui.source_revision() != before
