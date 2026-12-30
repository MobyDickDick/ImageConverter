from __future__ import annotations

import os
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest


def pytest_configure(config: pytest.Config) -> None:
    # pytest normally retains the last three complete temporary test trees.
    # Own the default directory so failures also release their generated data.
    # An explicitly supplied --basetemp remains under the caller's control.
    if config.option.basetemp is None:
        work = TemporaryDirectory(prefix='imageconverter-pytest-')
        config._imageconverter_temp = work
        config.option.basetemp = str(Path(work.name)/'tests')


@pytest.hookimpl(trylast=True)
def pytest_unconfigure(config: pytest.Config) -> None:
    registry = getattr(config, '_evaluation_metadata_registry', None)
    if registry:
        from tools.evaluation_metadata import release
        release(registry)
    work = getattr(config, '_imageconverter_temp', None)
    if work is not None:
        work.cleanup()


def pytest_collect_file(file_path: Path, parent):
    if file_path.suffix != '.py' or not file_path.name.startswith('test_'):
        return
    requested = [Path(arg.split('::', 1)[0]).resolve() for arg in parent.config.args]
    if not any(file_path.resolve() == path or path.is_dir() and file_path.resolve().is_relative_to(path)
               for path in requested):
        return
    from tools.evaluation_metadata import prepare_for_test
    registry = Path(os.environ.get('ICC_EVIDENCE_REGISTRY') or
                    Path(__file__).resolve().parent / '.tmp/evaluation-metadata' / f'{os.getpid()}.json')
    parent.config._evaluation_metadata_registry = registry
    prepare_for_test(file_path, registry)


HEAVY_TEST_MODULES = {
    "test_image_composite_converter.py",
    "test_satisfactory_regression_battery.py",
    "test_conversion_regression_smoke.py",
}


def _heavy_tests_enabled() -> bool:
    return os.environ.get("RUN_HEAVY_CONVERSION_TESTS", "0") == "1"


def pytest_ignore_collect(collection_path: Path, config: pytest.Config) -> bool:  # type: ignore[override]
    """Keep long-running conversion suites as explicit follow-up tasks.

    Default profile skips collection of heavy conversion modules.
    Run them explicitly with RUN_HEAVY_CONVERSION_TESTS=1.
    """

    if _heavy_tests_enabled():
        return False
    return collection_path.name in HEAVY_TEST_MODULES


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    if _heavy_tests_enabled():
        return

    skip_blocking = pytest.mark.skip(
        reason=(
            "AUFGABE: blocking_conversion separat ausführen "
            "(setze RUN_HEAVY_CONVERSION_TESTS=1)."
        )
    )
    for item in items:
        if item.get_closest_marker("blocking_conversion") is not None:
            item.add_marker(skip_blocking)
