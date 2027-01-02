"""Optional dependency import helpers for the image composite converter."""

from __future__ import annotations

import contextlib
import importlib
import os
import subprocess
import sys
import io
from pathlib import Path

OPTIONAL_DEPENDENCY_ERRORS: dict[str, str] = {}
PREFER_VENDORED_FIRST: set[str] = set()


class DeferredModule:
    """Import an optional route only on use, retaining ordinary module hooks."""
    __slots__ = ('_module_name',)

    def __init__(self, name):
        object.__setattr__(self, '_module_name', name)

    def _module(self):
        # import_module owns Python's per-module lock, including concurrent use.
        return importlib.import_module(self._module_name)

    def __getattr__(self, name):
        return getattr(self._module(), name)

    def __setattr__(self, name, value):
        setattr(self._module(), name, value)

    def __delattr__(self, name):
        delattr(self._module(), name)

    @property
    def __dict__(self):
        return vars(self._module())


def deferred_module(name):
    return DeferredModule(name)


def _snapshot_module_entries(module_name: str) -> dict[str, object]:
    """Capture currently loaded module entries for a package prefix."""
    return {
        name: module
        for name, module in sys.modules.items()
        if name == module_name or name.startswith(f"{module_name}.")
    }


def _restore_module_entries(snapshot: dict[str, object]) -> None:
    """Restore previously loaded module entries after a failed import attempt."""
    for name, module in snapshot.items():
        sys.modules[name] = module


def optional_dependency_base_dir() -> Path:
    """Return the repository root used for vendored dependency discovery."""
    return Path(__file__).resolve().parents[2]


def vendored_site_packages_dirs(*, base_dir_fn=optional_dependency_base_dir) -> list[Path]:
    """Return repo-local site-packages directories that may contain bundled deps."""
    base = base_dir_fn()
    # Compiled wheels are specific to both the OS and the Python ABI. Adding
    # every historical bundle poisoned Windows imports with Linux NumPy/cv2
    # and could mix a loaded package with submodules from another version.
    platform = 'win' if os.name == 'nt' else 'linux'
    version = f'{sys.version_info.major}{sys.version_info.minor}'
    candidates = [base/'vendor'/f'{platform}-py{version}'/'site-packages',
                  base/'vendor'/platform/'site-packages']
    candidates.append(base/'.venv'/'Lib'/'site-packages' if os.name == 'nt' else
                      base/'.venv'/'lib'/f'python{sys.version_info.major}.{sys.version_info.minor}'/'site-packages')

    seen: set[str] = set()
    existing: list[Path] = []
    for candidate in candidates:
        key = str(candidate)
        if key in seen:
            continue
        seen.add(key)
        if candidate.exists():
            existing.append(candidate)
    return existing


def activate_vendored_site_packages(*, vendored_dirs_fn=vendored_site_packages_dirs) -> list[Path]:
    """Expose compatible fallbacks without shadowing the active environment."""
    activated: list[Path] = []
    for site_packages in vendored_dirs_fn():
        path_str = str(site_packages)
        if path_str in sys.path:
            sys.path.remove(path_str)
        sys.path.append(path_str)
        activated.append(site_packages)
    return activated


def clear_partial_module_import(module_name: str) -> None:
    """Discard partially imported package state before the next fallback attempt."""
    for imported_name in [name for name in list(sys.modules) if name == module_name or name.startswith(f"{module_name}.")]:
        sys.modules.pop(imported_name, None)


def describe_optional_dependency_error(module_name: str, exc: BaseException, attempted_paths: list[Path]) -> str:
    detail = f"{type(exc).__name__}: {exc}"
    lower = detail.lower()
    if "add_dll_directory" in lower or ".pyd" in lower:
        return (
            f"{detail}. Repo-local Paket gefunden, aber es wirkt wie ein Windows-Build "
            f"und ist unter dieser Linux-Umgebung nicht ladbar"
        )
    if "elf" in lower or "wrong elf class" in lower:
        return f"{detail}. Repo-lokales Binary ist nicht mit dieser Laufzeit kompatibel"
    if attempted_paths:
        joined = ", ".join(str(path) for path in attempted_paths)
        return f"{detail}. Zusätzliche Importpfade geprüft: {joined}"
    return detail


def load_optional_module(module_name: str, *, vendored_dirs_fn=vendored_site_packages_dirs, import_module_fn=importlib.import_module):
    """Import optional dependencies, including repo-vendored site-packages."""
    attempted_paths: list[Path] = []
    baseline_modules = _snapshot_module_entries(module_name)
    candidate_paths = vendored_dirs_fn()
    if module_name not in PREFER_VENDORED_FIRST:
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                return import_module_fn(module_name)
        except Exception as exc:  # pragma: no cover - exercised only in dependency-missing envs
            last_exc: BaseException = exc
            clear_partial_module_import(module_name)
            _restore_module_entries(baseline_modules)
    else:
        last_exc = ModuleNotFoundError(module_name)

    for site_packages in candidate_paths:
        attempted_paths.append(site_packages)
        path_str = str(site_packages)
        added = False
        if path_str not in sys.path:
            sys.path.insert(0, path_str)
            added = True
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                module = import_module_fn(module_name)
            # Keep the vendored site-packages path active after a successful
            # import so transitive runtime imports (e.g. cv2 -> numpy) keep
            # resolving from the same bundle.
            if added and path_str in sys.path:
                sys.path.remove(path_str)
                sys.path.insert(0, path_str)
            return module
        except Exception as exc:  # pragma: no cover - exercised only in dependency-missing envs
            last_exc = exc
            clear_partial_module_import(module_name)
            _restore_module_entries(baseline_modules)
        finally:
            if added and path_str in sys.path and module_name not in sys.modules:
                with contextlib.suppress(ValueError):
                    sys.path.remove(path_str)

    OPTIONAL_DEPENDENCY_ERRORS[module_name] = describe_optional_dependency_error(module_name, last_exc, attempted_paths)
    return None


def import_with_vendored_fallback(
    module_name: str,
    *,
    vendored_dirs_fn=vendored_site_packages_dirs,
    import_module_fn=importlib.import_module,
):
    """Import a module, retrying with repo-vendored site-packages on sys.path."""
    baseline_modules = _snapshot_module_entries(module_name)
    candidate_paths = vendored_dirs_fn()
    if module_name not in PREFER_VENDORED_FIRST:
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                return import_module_fn(module_name)
        except Exception as exc:
            last_exc: BaseException = exc
            clear_partial_module_import(module_name)
            _restore_module_entries(baseline_modules)
    else:
        last_exc = ModuleNotFoundError(module_name)

    for site_packages in candidate_paths:
        path_str = str(site_packages)
        added = False
        if path_str not in sys.path:
            sys.path.insert(0, path_str)
            added = True
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                module = import_module_fn(module_name)
            if added and path_str in sys.path:
                sys.path.remove(path_str)
                sys.path.insert(0, path_str)
            return module
        except Exception as exc:
            last_exc = exc
            clear_partial_module_import(module_name)
            _restore_module_entries(baseline_modules)
        finally:
            if added and path_str in sys.path and module_name not in sys.modules:
                with contextlib.suppress(ValueError):
                    sys.path.remove(path_str)

    if module_name in PREFER_VENDORED_FIRST:
        with contextlib.redirect_stderr(io.StringIO()):
            return import_module_fn(module_name)

    raise last_exc


def missingRequiredImageDependenciesImpl(cv2_module, np_module) -> list[str]:
    """Return pip package names for currently missing image runtime dependencies."""
    missing: list[str] = []
    if cv2_module is None:
        missing.append("opencv-python-headless")
    if np_module is None:
        missing.append("numpy")
    return missing


def ensureConversionRuntimeDependenciesImpl(cv2_module, np_module, fitz_module) -> None:
    """Raise a stable runtime error when required conversion dependencies are unavailable."""
    missing_modules: list[str] = []
    if cv2_module is None:
        missing_modules.append("cv2")
    if np_module is None:
        missing_modules.append("numpy")
    if missing_modules:
        raise RuntimeError(
            "Required image dependencies are missing: " + ", ".join(missing_modules) + ". "
            "Install dependencies before running the conversion pipeline."
        )
    if fitz_module is None:
        raise RuntimeError(
            "Required SVG renderer dependency is missing: fitz (PyMuPDF). "
            "Install PyMuPDF before running the conversion pipeline."
        )


def bootstrapRequiredImageDependenciesImpl(
    *,
    missing: list[str],
    sys_executable: str,
    run_fn=subprocess.run,
    print_fn=print,
    load_cv2_fn=None,
    load_np_fn=None,
    set_modules_fn=None,
) -> list[str]:
    """Install and re-import missing image dependencies into the current process."""
    if not missing:
        return []

    cmd = [sys_executable, "-m", "pip", "install", *missing]
    print_fn(f"[INFO] Fehlende Bild-Abhängigkeiten gefunden: {', '.join(missing)}")
    print_fn(f"[INFO] Installiere via: {' '.join(cmd)}")
    try:
        run_fn(cmd, check=True)
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(
            "Automatische Installation fehlgeschlagen. "
            "Bitte Abhängigkeiten manuell installieren oder Proxy/Netzwerk prüfen."
        ) from exc

    loaded_cv2 = load_cv2_fn() if "opencv-python-headless" in missing and callable(load_cv2_fn) else None
    loaded_np = load_np_fn() if "numpy" in missing and callable(load_np_fn) else None

    if callable(set_modules_fn):
        set_modules_fn(cv2_module=loaded_cv2, np_module=loaded_np)

    return missing
    if module_name in PREFER_VENDORED_FIRST:
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                return import_module_fn(module_name)
        except Exception as exc:  # pragma: no cover - exercised only in dependency-missing envs
            last_exc = exc
            clear_partial_module_import(module_name)
            _restore_module_entries(baseline_modules)
