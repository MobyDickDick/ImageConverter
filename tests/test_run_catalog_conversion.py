import csv
import subprocess
import sys
from pathlib import Path

import pytest

from tools import run_catalog_conversion
from tools.run_catalog_conversion import (
    completed_variants,
    conversion_environment,
    report_failure,
    selected_images,
)


def test_selected_images_partitions_supported_catalog_without_overlap(tmp_path: Path) -> None:
    for name in ("a.jpg", "b.PNG", "c.bmp", "d.jpeg", "ignored.svg"):
        (tmp_path / name).write_text("x", encoding="utf-8")

    shard_zero = selected_images(tmp_path, 0, 2)
    shard_one = selected_images(tmp_path, 1, 2)

    assert {path.name for path in shard_zero}.isdisjoint(path.name for path in shard_one)
    assert {path.name for path in shard_zero + shard_one} == {"a.jpg", "b.PNG", "c.bmp", "d.jpeg"}


def test_completed_variants_reads_resumable_result_csv(tmp_path: Path) -> None:
    report = tmp_path / "catalog_results.csv"
    report.write_text(
        "variant,filename,status,returncode,elapsed_seconds\n"
        "AC0010,AC0010.jpg,completed,0,1.2\n"
        "AC0020,AC0020.png,process_timeout,124,75.0\n",
        encoding="utf-8",
    )

    assert completed_variants(report) == {"AC0010"}


def test_report_failure_emits_github_error_annotation(monkeypatch, capsys) -> None:
    monkeypatch.setenv("GITHUB_ACTIONS", "true")

    report_failure("AC0010", "converter_error", 1)

    captured = capsys.readouterr()
    assert captured.out == (
        "::error title=Catalog conversion failed::"
        "AC0010: converter_error (return code 1)\n"
    )
    assert captured.err == "[CATALOG] ERROR: AC0010: converter_error (return code 1)\n"


def test_conversion_environment_prepends_matching_vendor_bundle(tmp_path: Path, monkeypatch) -> None:
    vendor_site_packages = (
        tmp_path
        / "vendor"
        / f"linux-py{sys.version_info.major}{sys.version_info.minor}"
        / "site-packages"
    )
    vendor_site_packages.mkdir(parents=True)
    monkeypatch.setattr(run_catalog_conversion, "PROJECT_ROOT", tmp_path)
    monkeypatch.setenv("PYTHONPATH", "/existing/packages")

    env = conversion_environment()

    assert env["PYTHONPATH"].split(run_catalog_conversion.os.pathsep) == [
        str(vendor_site_packages),
        "/existing/packages",
    ]


def test_catalog_isolates_renderer_by_default(monkeypatch):
    monkeypatch.delenv('IMAGE_CONVERTER_ISOLATE_SVG_RENDER', raising=False)
    monkeypatch.delenv('IMAGE_CONVERTER_REUSE_RENDER_WORKER', raising=False)
    env = conversion_environment()
    assert env['IMAGE_CONVERTER_ISOLATE_SVG_RENDER'] == '1'
    assert env['IMAGE_CONVERTER_REUSE_RENDER_WORKER'] == '1'


def test_catalog_preserves_explicit_renderer_configuration(monkeypatch):
    monkeypatch.setenv('IMAGE_CONVERTER_ISOLATE_SVG_RENDER', '0')
    monkeypatch.setenv('IMAGE_CONVERTER_REUSE_RENDER_WORKER', '0')
    env = conversion_environment()
    assert env['IMAGE_CONVERTER_ISOLATE_SVG_RENDER'] == '0'
    assert env['IMAGE_CONVERTER_REUSE_RENDER_WORKER'] == '0'


@pytest.mark.parametrize('opt_in', [False, True])
def test_catalog_respects_flame_deferral_before_launch(catalog_run, monkeypatch, opt_in):
    import json

    inputs, report = catalog_run
    for name in ('neutral_L.jpg', 'ordinary.jpg'):
        (inputs/name).write_bytes(b'not converted: subprocess is mocked')
    (inputs/'descriptions.xml').write_text(
        '<forms><entry key="neutral"><beschreibung>Ein Kreis mit einer Flamme.</beschreibung>'
        '</entry><entry key="ordinary"><beschreibung>Ein gefüllter Kreis.</beschreibung>'
        '</entry></forms>', encoding='utf-8')
    if opt_in:
        monkeypatch.setenv('RUN_DEFERRED_FLAME_TESTS', '1')
    else:
        monkeypatch.delenv('RUN_DEFERRED_FLAME_TESTS', raising=False)
    called = []
    def convert(command, **kwargs):
        called.append(command[command.index('--start')+1])
        return subprocess.CompletedProcess(command, 0)
    monkeypatch.setattr(subprocess, 'run', convert)

    assert run_catalog_conversion.main() == 0
    expected = {'neutral_L', 'ordinary'} if opt_in else {'ordinary'}
    assert set(called) == expected
    assert completed_variants(report) == expected
    deferred = json.loads((report.parent/'deferred_cases.json').read_text(encoding='utf-8'))
    assert deferred['deferred_count'] == (0 if opt_in else 1)
    assert [case['variant'] for case in deferred['deferred_cases']] == ([] if opt_in else ['neutral_L'])
    if not opt_in:
        assert deferred['deferred_cases'][0]['status'] == 'deferred'
        assert 'keine bestandene' in deferred['deferred_cases'][0]['reason']


def test_main_returns_failure_when_a_converter_fails(tmp_path: Path, monkeypatch, capsys) -> None:
    input_dir = tmp_path / "input"
    input_dir.mkdir()
    (input_dir / "AC0010.png").write_bytes(b"image")
    output_dir = tmp_path / "output"
    descriptions_path = input_dir / "descriptions.xml"
    descriptions_path.write_text("<forms/>", encoding="utf-8")
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "run_catalog_conversion.py",
            "--input-dir",
            str(input_dir),
            "--descriptions-path",
            str(descriptions_path),
            "--output-dir",
            str(output_dir),
        ],
    )
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *args, **kwargs: subprocess.CompletedProcess(args[0], returncode=1),
    )

    assert run_catalog_conversion.main() == 1

    report_path = output_dir / "shard-00-of-01" / "catalog_results.csv"
    with report_path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert rows[0]["status"] == "converter_error"
    captured = capsys.readouterr()
    assert "[CATALOG] ERROR: AC0010: converter_error (return code 1)" in captured.err
    assert "[CATALOG] finished=1 failed=1 succeeded=0" in captured.out


@pytest.fixture
def catalog_run(tmp_path: Path, monkeypatch):
    inputs = tmp_path / "input"
    inputs.mkdir()
    output = tmp_path / "output"
    descriptions = inputs / "descriptions.xml"
    descriptions.write_text("<forms/>", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["catalog", "--input-dir", str(inputs),
        "--descriptions-path", str(descriptions), "--output-dir", str(output),
        "--timeout-seconds", "90"])
    return inputs, output / "shard-00-of-01" / "catalog_results.csv"


def test_configured_budget_reaches_converter_and_supervisor(catalog_run, monkeypatch):
    inputs, report = catalog_run
    (inputs / "neutral.JPG").write_bytes(b"image")
    calls = []

    def convert(command, **kwargs):
        calls.append((command, kwargs))
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(subprocess, "run", convert)
    assert run_catalog_conversion.main() == 0
    command, options = calls[0]
    assert command[command.index("--start") + 1] == "neutral"
    assert command[command.index("--end") + 1] == "neutral"
    assert options["env"]["ICC_CONVERSION_TIMEOUT_SEC"] == "90.0"
    assert options["env"]["PYTHONUNBUFFERED"] == "1"
    assert options["timeout"] == 105.0
    assert completed_variants(report) == {"neutral"}


def test_timeout_remains_failure_and_does_not_stop_next_image(catalog_run, monkeypatch, capsys):
    inputs, report = catalog_run
    for name in ("first.jpg", "second.jpg"):
        (inputs / name).write_bytes(b"image")

    def convert(command, **kwargs):
        if command[command.index("--start") + 1] == "first":
            raise subprocess.TimeoutExpired(command, kwargs["timeout"])
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(subprocess, "run", convert)
    assert run_catalog_conversion.main() == 1
    with report.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert [(r["variant"], r["status"], r["returncode"]) for r in rows] == [
        ("first", "process_timeout", "124"), ("second", "completed", "0")]
    assert "finished=2 failed=1 succeeded=1" in capsys.readouterr().out
    assert completed_variants(report) == {"second"}


def test_adaptive_extension_has_separate_nominal_and_hard_process_budgets(catalog_run,monkeypatch):
    inputs,_=catalog_run
    (inputs/'neutral.png').write_bytes(b'image')
    monkeypatch.setattr(sys,'argv',[*sys.argv,'--adaptive-max-seconds','150'])
    calls=[]
    def convert(command,**kwargs):
        calls.append((command,kwargs))
        return subprocess.CompletedProcess(command,0)
    monkeypatch.setattr(subprocess,'run',convert)
    assert run_catalog_conversion.main()==0
    command,options=calls[0]
    assert command[command.index('--search-seconds')+1]=='90.0'
    assert command[command.index('--search-max-seconds')+1]=='150.0'
    assert options['timeout']==165.0
    assert options['env']['ICC_CONVERSION_TIMEOUT_SEC']=='150.0'


@pytest.mark.parametrize("status,returncode", [("process_timeout", 124), ("converter_error", 1), ("completed", 1)])
def test_resume_retries_failures_and_keeps_successes(catalog_run, monkeypatch, status, returncode):
    inputs, report = catalog_run
    for name in ("accepted.jpg", "retry.JPG"):
        (inputs / name).write_bytes(b"image")
    report.parent.mkdir(parents=True)
    report.write_text("variant,filename,status,returncode,elapsed_seconds\n"
        "accepted,accepted.jpg,completed,0,1\n"
        f"retry,retry.JPG,{status},{returncode},75\n", encoding="utf-8")
    called = []

    def convert(command, **kwargs):
        called.append(command[command.index("--start") + 1])
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(subprocess, "run", convert)
    assert run_catalog_conversion.main() == 0
    assert called == ["retry"]
    assert completed_variants(report) == {"accepted", "retry"}
    assert run_catalog_conversion.main() == 0
    assert called == ["retry"]
