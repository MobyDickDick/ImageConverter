from __future__ import annotations

import argparse
import builtins
import contextlib
import io
from src.iCCModules.imageCompositeConverterStorage import StorageLimitError
import json
import os
import sys
from functools import lru_cache
from pathlib import Path


def parseArgsImpl(
    *,
    argv: list[str] | None,
    ac08_regression_set_name: str,
    ac08_regression_variants: tuple[str, ...],
    svg_render_subprocess_timeout_sec: float,
) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Verarbeite einen Bildordner entweder im Analysemodus (Bounding-Boxes/JSON) "
            "oder im Konvertierungsmodus (SVG-/Diff-/Report-Ausgaben)."
        ),
        epilog=(
            "Beispiele:\n"
            "  python -m src.imageCompositeConverter artifacts/images_to_convert "
            "--descriptions-path artifacts/images_to_convert/Finale_Wurzelformen_V3.xml "
            "--output-dir artifacts/converted_images --start FIRST --end LAST\n"
            "  python -m src.imageCompositeConverter artifacts/images_to_convert "
            "--mode annotate --output-dir artifacts/annotated --start SAMPLE_A --end SAMPLE_B\n"
            "  python -m src.imageCompositeConverter --print-linux-vendor-command --vendor-dir vendor"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--mode",
        choices=("annotate", "convert"),
        default="convert",
        help="annotate=markiere Kreis/Kellenstiel/Schrift und schreibe Koordinaten; convert=SVG-Konvertierung mit Reports",
    )
    parser.add_argument(
        "folder_path",
        nargs="?",
        default="artifacts/images_to_convert",
        help="Pfad zum Ordner mit den Bildern (Default: artifacts/images_to_convert)",
    )
    parser.add_argument(
        "--input-dir",
        dest="input_dir",
        default=None,
        help="Alias für folder_path (Kompatibilität mit älteren Skriptaufrufen).",
    )
    parser.add_argument(
        "csv_or_output",
        nargs="?",
        default=None,
        help=(
            "Optional: Pfad zur CSV/TSV/XML-Export-Tabelle ODER Ausgabeverzeichnis für konvertierte Dateien. "
            "(Kompatibilität: bisheriger 2. Positionsparameter)"
        ),
    )
    parser.add_argument(
        "iterations",
        nargs="?",
        type=int,
        default=64,
        help="Anzahl der Iterationen (optional, default: 64; für Tiefensuche explizit erhöhen)",
    )
    parser.add_argument(
        "--csv-path",
        "--descriptions-path",
        dest="csv_path",
        default=None,
        help="Expliziter Pfad zur CSV/TSV/XML-Export-Tabelle mit den Beschreibungen",
    )
    parser.add_argument("--output-dir", default=None, help="Explizites Ausgabeverzeichnis")
    parser.add_argument('--search-mode', choices=('legacy', 'portfolio'),
                        default=os.environ.get('ICC_SEARCH_MODE', 'portfolio'),
                        help='portfolio: bei schlechtem Fit verschiedene Suchwege mit Zwischenständen prüfen')
    parser.add_argument('--search-seed', type=int, default=int(os.environ['ICC_SEARCH_SEED']) if 'ICC_SEARCH_SEED' in os.environ else None,
                        help='Seed für wiederholbare alternative Suchwege')
    parser.add_argument('--search-budget', type=int, default=4096,
                        help='Gemeinsame Obergrenze tatsächlicher Renderkandidaten je Bild (32..10000), einschließlich Zwischenstufen')
    parser.add_argument('--primitive-exploration', action='store_true',
                        help='Freie Population aus beschriebenen Grundformen statt vorbereiteten Motivmodellen suchen')
    parser.add_argument('--primitive-memory', type=Path,
                        help='Nur standard: Suchpopulation speichern und bei gleichem Seed fortsetzen; semantic-only startet kalt')
    parser.add_argument('--form-memory', type=Path,
                        help='Nur standard: dauerhaftes Formmodellgedächtnis; semantic-only liest keine frühere Bildhistorie')
    parser.add_argument('--form-history', choices=('learned', 'fixed'), default='learned',
                        help='learned: Strategiereihenfolge lernen und erfolglose Bereiche merken; fixed: feste Modellreihenfolge ohne Historie')
    from src.iCCModules.imageCompositeConverterComponents import BOT_NAMES
    parser.add_argument('--disable-search-bot', action='append', default=[], choices=BOT_NAMES,
                        help='Komponentenvergleich: Bot in der adaptiven Parametersuche abschalten; wiederholbar')
    parser.add_argument('--component-observation', action=argparse.BooleanOptionalAction, default=True,
                        help='Leichte Bot-Arbeitszähler erfassen (Default: aktiv)')
    parser.add_argument('--neural-elements-model', default=None,
                        help='Optionales offline trainiertes Element-CNN (JSON); Standard: analytische Erkennung')
    parser.add_argument('--search-policy',choices=('adaptive','fixed'),default='adaptive',
                        help='adaptive: Erfolg/Stagnation/Fortschritt steuern die Suche; fixed: bisheriges Suchbudget')
    parser.add_argument('--search-seconds',type=float,default=60.,
                        help='Reguläre aktive Suchzeit je Bild für angeschlossene Registrierer (Default 60)')
    parser.add_argument('--search-max-seconds',type=float,default=120.,
                        help='Äußerste aktive Suchzeit bei deutlichem spätem Fortschritt (Default 120)')
    parser.add_argument('--search-min-seconds',type=float,default=30.,
                        help='Mindestaufwand bei schlechtem Fit (Default 30); höchstens --search-seconds, 0 deaktiviert')
    parser.add_argument('--isolate-conversion', action=argparse.BooleanOptionalAction, default=True,
                        help='semantic-only: Bildversuche einschließlich Abschlussprüfung in überwachten Prozessen ausführen')
    parser.add_argument(
        "--execution-mode",
        choices=("standard", "semantic-only"),
        default="semantic-only",
        help=(
            "semantic-only (Default)=erzeugt jede Ausgabe ausschließlich aus dem jeweiligen Bild "
            "und seiner sprachlichen Beschreibung (keine SVG-Donoren, Katalogrezepte oder "
            "gespeicherten Suchpopulationen); standard=Kompatibilitätsmodus mit "
            "vorhandenen Ergebnisartefakten und ausdrücklich ungeprüften geometrischen Entwürfen."
        ),
    )
    parser.add_argument(
        "--iterations",
        dest="iterations_override",
        type=int,
        default=None,
        help="Benannter Alias für die Iterationszahl; überschreibt den optionalen Positionswert",
    )
    parser.add_argument("--start", default=None, help="Start-Referenz (inkl.); wenn nicht gesetzt, erfolgt eine Konsolenabfrage")
    parser.add_argument("--end", default=None, help="End-Referenz (inkl.); wenn nicht gesetzt, erfolgt eine Konsolenabfrage")
    parser.add_argument(
        "--interactive-range",
        action="store_true",
        help=(
            "Fragt auf der Konsole 'Namen von' und 'Namen bis' ab und verarbeitet nur diesen Bereich. "
            "Wenn beide Eingaben keine volle Referenz sind, wird nach ihrem gemeinsamen Teilstring gefiltert "
            "(z. B. gemeinsames Präfix und gekürztes Präfix => alle passenden Dateien)."
        ),
    )
    parser.add_argument(
        "--debug-semantic-focus-dir",
        dest="debug_ac0811_dir",
        default=None,
        help="Optional: Ordner für fokussierte Element-Diff-Dumps pro Runde/Element",
    )
    parser.add_argument(
        "--debug-element-diff-dir",
        default=None,
        help="Optional: Ordner für Element-Diff-Dumps pro Runde/Element für alle Semantic-Badges",
    )
    parser.add_argument(
        "--debug-jpeg-load",
        action="store_true",
        help="Schreibt bei fehlgeschlagenen JPG-Konvertierungen automatisch JPEG-Lade-Diagnosen als JSON in den Report-Ordner.",
    )
    parser.add_argument(
        "--debug-trace",
        nargs="?",
        const="auto",
        default=None,
        metavar="PATH",
        help=(
            "Schreibt eine strukturierte JSONL-Ablaufspur mit Auswahl, Strategie, "
            "Qualitaetswerten und Template-Transfer-Entscheidungen. Ohne PATH wird "
            "reports/conversion_debug_trace.jsonl verwendet."
        ),
    )
    parser.add_argument(
        "--bootstrap-deps",
        action="store_true",
        help=(
            "Installiert fehlende Bild-Abhängigkeiten (numpy, opencv-python-headless) "
            "automatisch via pip vor der Konvertierung."
        ),
    )
    parser.add_argument(
        "--ac08-regression-set",
        action="store_true",
        help=(
            "Verarbeitet genau das feste AC08-Regression-Set ("
            f"{ac08_regression_set_name}: {', '.join(ac08_regression_variants)})"
        ),
    )
    parser.add_argument(
        "--ac08-regression-variant",
        action="append",
        choices=ac08_regression_variants,
        default=[],
        help=(
            "Begrenzt --ac08-regression-set auf eine feste Variante; kann mehrfach "
            "angegeben werden und dient timeout-isolierten Gate-Segmenten."
        ),
    )
    parser.add_argument(
        "--log-file",
        default=os.environ.get("IMAGE_COMPOSITE_CONVERTER_LOG_FILE", ""),
        help=(
            "Optional: Schreibt den kompletten Konsolen-Output zusätzlich in diese Datei "
            "(z. B. --log-file logs/konverter.log). "
            "Wenn nicht gesetzt, wird bei lokalen CLI-Läufen automatisch imageCompositeConverter.local.log verwendet. "
            "Kann alternativ über IMAGE_COMPOSITE_CONVERTER_LOG_FILE gesetzt werden."
        ),
    )
    parser.add_argument(
        "--print-linux-vendor-command",
        action="store_true",
        help=(
            "Gibt einen pip-Aufruf aus, der Linux-kompatible Wheels für numpy/opencv/Pillow/PyMuPDF "
            "in das Vendor-Verzeichnis installiert."
        ),
    )
    parser.add_argument("--vendor-dir", default="vendor", help="Zielordner für vendorte Python-Pakete")
    parser.add_argument(
        "--vendor-platform",
        default="manylinux2014_x86_64",
        help="pip --platform Wert für Linux-Wheels, z. B. manylinux2014_x86_64",
    )
    parser.add_argument(
        "--vendor-python-version",
        default=None,
        help="pip --python-version Wert ohne Punkt, z. B. 311 oder 312",
    )
    parser.add_argument(
        "--isolate-svg-render",
        action="store_true",
        help=(
            "Rendert SVGs in einem isolierten Subprozess, damit native PyMuPDF-"
            "Abstürze den Hauptlauf nicht beenden."
        ),
    )
    parser.add_argument(
        "--isolate-svg-render-timeout-sec",
        type=float,
        default=svg_render_subprocess_timeout_sec,
        help="Timeout pro isoliertem SVG-Render-Aufruf in Sekunden (Default: 20).",
    )
    parser.add_argument(
        "--deterministic-order",
        action="store_true",
        help=(
            "Deaktiviert Shuffle-Schritte bei Dateireihenfolge/Template-Donor-Auswahl "
            "für reproduzierbare Diagnoseläufe."
        ),
    )
    parser.add_argument(
        "--repair-valve-head-bestlist",
        dest="repair_ac0223_bestlist",
        action="store_true",
        help=(
            "Bereinigt einmalig veraltete Valve-Head-Bestlist/Snapshot-Artefakte "
            "(L/M/S ohne Ventilkopf-Metadaten) im Ausgabeverzeichnis und beendet danach."
        ),
    )
    parser.add_argument(
        "--fail-on-batch-failures",
        action="store_true",
        help=(
            "Beendet den CLI-Lauf mit Exitcode 1, wenn einzelne Bilder in "
            "batch_failure_summary.csv protokolliert wurden. Ohne diese Option "
            "gilt ein durchgelaufener Batch als erfolgreich und meldet solche "
            "Einzelfehler nur als Warnung."
        ),
    )
    parser.add_argument(
        "--fail-on-optimization-render-regression",
        action="store_true",
        help=(
            "Aktiviert das Optimierungs-Telemetrie-Gate und beendet den CLI-Lauf mit "
            "Exitcode 1, wenn eine Variante mehr Render-Timeouts oder Renderfehler als "
            "die über ICC_OPTIMIZATION_RENDER_TELEMETRY_BASELINE gewählte Baseline hat."
        ),
    )
    parser.add_argument("--_render-svg-subprocess", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument('--search-context', type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if not 32 <= args.search_budget <= (1000000 if args.primitive_exploration else 10000):
        parser.error('--search-budget muss zwischen 32 und 10000 liegen (freie Grundformensuche: bis 1000000)')
    if args.disable_search_bot and (args.search_mode != 'portfolio' or args.search_policy != 'adaptive'):
        parser.error('--disable-search-bot benötigt --search-mode portfolio --search-policy adaptive')
    if args.neural_elements_model and not Path(args.neural_elements_model).is_file():
        parser.error('--neural-elements-model muss eine vorhandene JSON-Modelldatei sein')
    import math
    if not math.isfinite(args.search_min_seconds) or args.search_min_seconds < 0:
        parser.error('--search-min-seconds muss endlich und nicht negativ sein')
    if (not math.isfinite(args.search_seconds) or not math.isfinite(args.search_max_seconds)
            or not 0 < args.search_seconds <= args.search_max_seconds):
        parser.error('--search-seconds und --search-max-seconds müssen endlich, positiv und aufsteigend sein')
    if args.search_seed is None:
        import secrets
        args.search_seed = secrets.randbits(32)
    if args.input_dir:
        args.folder_path = str(args.input_dir)
    delattr(args, "input_dir")
    if args.iterations_override is not None:
        args.iterations = args.iterations_override
    delattr(args, "iterations_override")
    return args


def autoDetectCsvPathImpl(folder_path: str) -> str | None:
    """Best-effort table lookup for CLI compatibility mode."""
    candidates: list[str] = []
    folder_abs = os.path.abspath(folder_path)
    parent = os.path.dirname(folder_abs)
    roots = [
        folder_abs,
        parent,
        os.path.join(parent, "descriptions"),
        os.path.join(folder_abs, "descriptions"),
    ]

    seen_roots: set[str] = set()
    for root in roots:
        if not root or root in seen_roots or not os.path.isdir(root):
            continue
        seen_roots.add(root)
        for name in sorted(os.listdir(root)):
            lower = name.lower()
            if lower.endswith(".csv") or lower.endswith(".tsv") or lower.endswith(".xml"):
                candidates.append(os.path.join(root, name))
        if candidates:
            break

    if not candidates:
        return None

    preferred = [
        p
        for p in candidates
        if any(
            tag in os.path.basename(p).lower()
            for tag in ("reference", "roundtrip", "export", "mapping", "wurzelformen", "finale")
        )
    ]
    return preferred[0] if preferred else candidates[0]


def resolveCliCsvAndOutputImpl(
    args: argparse.Namespace,
    *,
    auto_detect_csv_path_fn,
    resolve_xml_path_fn,
) -> tuple[str, str | None]:
    """Resolve effective table path and output directory from mixed CLI styles."""
    csv_path = args.csv_path
    output_dir = args.output_dir
    if args.csv_or_output:
        candidate = str(args.csv_or_output)
        if (
            csv_path is None
            and output_dir is None
            and candidate.isdigit()
            and int(candidate) > 0
        ):
            # Compatibility fallback: older local calls sometimes passed only one
            # positional numeric value after ``folder_path`` to set iterations.
            # Since ``csv_or_output`` was introduced, such calls were interpreted
            # as output directory names (e.g. "128"), which made reports/diffs
            # appear "missing" from the expected default output folder.
            args.iterations = int(candidate)
            candidate = ""
        if candidate:
            looks_like_csv = (
                candidate.lower().endswith(".csv")
                or candidate.lower().endswith(".tsv")
                or candidate.lower().endswith(".xml")
            )
            if csv_path is None and looks_like_csv:
                csv_path = candidate
            elif output_dir is None and not looks_like_csv:
                output_dir = candidate
            elif csv_path is None:
                csv_path = candidate

    if csv_path is None:
        csv_path = auto_detect_csv_path_fn(args.folder_path) or ""
    elif str(csv_path).lower().endswith(".xml"):
        csv_path = resolve_xml_path_fn(csv_path) or csv_path

    return csv_path, output_dir


def formatUserDiagnosticImpl(
    exc: BaseException,
    *,
    description_mapping_error_type,
) -> str:
    """Render structured loader/runtime errors into one compact CLI message."""
    if isinstance(exc, description_mapping_error_type):
        span = getattr(exc, "span", None)
        if span is not None:
            return f"{exc.message} Ort: {span.format()}."
        return str(getattr(exc, "message", str(exc)))
    return str(exc)


def promptInteractiveRangeImpl(
    args: argparse.Namespace,
    *,
    shared_partial_range_token_fn,
    extract_ref_parts_fn,
) -> tuple[str, str]:
    """Prompt the user for start/end filters while preserving existing defaults."""
    current_start = str(args.start or "").strip()
    current_end = str(args.end or "").strip()
    prompt_start = f"Namen von [{current_start}]: " if current_start else "Namen von: "
    prompt_end = f"Namen bis [{current_end}]: " if current_end else "Namen bis: "

    start_value = input(prompt_start).strip() or current_start
    end_value = input(prompt_end).strip() or current_end
    if not end_value:
        end_value = start_value

    start_parts = extract_ref_parts_fn(start_value) if start_value else None
    end_parts = extract_ref_parts_fn(end_value) if end_value else None
    if start_parts is not None and end_parts is None and end_value:
        print(
            f"[WARN] Ungültiger Endwert '{end_value}'. Verwende stattdessen '{start_value}' als Endwert."
        )
        end_value = start_value
        end_parts = start_parts
    elif start_parts is None and end_parts is not None and start_value:
        print(
            f"[WARN] Ungültiger Startwert '{start_value}'. Verwende stattdessen '{end_value}' als Startwert."
        )
        start_value = end_value
        start_parts = end_parts

    shared = shared_partial_range_token_fn(start_value, end_value)
    if shared and extract_ref_parts_fn(start_value) is None and extract_ref_parts_fn(end_value) is None:
        print(f"[INFO] Verwende Teilstring-Filter '{shared}' für die Auswahl der Bilder.")
    else:
        print(f"[INFO] Verwende Bereich von '{start_value or '(Anfang)'}' bis '{end_value or '(Ende)'}'.")
    return start_value, end_value


class TeeTextIO(io.TextIOBase):
    """Mirror text writes to multiple streams."""

    def __init__(self, *streams: io.TextIOBase):
        self._streams = streams

    def write(self, s: str) -> int:
        for stream in self._streams:
            if getattr(stream, "closed", False):
                continue
            try:
                stream.write(s)
            except UnicodeEncodeError as exc:
                # Windows consoles in spawned/-I workers can retain CP1252.
                # Escape only that destination; keep the UTF-8 journal exact.
                encoding = getattr(stream, 'encoding', None) or exc.encoding
                stream.write(s.encode(encoding, errors='backslashreplace').decode(encoding))
        return len(s)

    def flush(self) -> None:
        for stream in self._streams:
            if getattr(stream, "closed", False):
                continue
            try:
                stream.flush()
            except ValueError:
                # Some wrapped streams may already be finalized/closed when Python
                # implicitly flushes TextIO objects during interpreter shutdown.
                continue


@contextlib.contextmanager
def optionalLogCaptureImpl(log_path: str):
    """Duplicate stdout/stderr into ``log_path`` if configured."""
    if not log_path:
        yield
        return

    path = Path(log_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    from src.iCCModules.imageCompositeConverterStorage import bounded_journal
    path.write_text("", encoding="utf-8")
    logfile = bounded_journal(path)
    try:
        tee_stdout = TeeTextIO(sys.stdout, logfile)
        tee_stderr = TeeTextIO(sys.stderr, logfile)
        with contextlib.redirect_stdout(tee_stdout), contextlib.redirect_stderr(tee_stderr):
            print(f"[INFO] Schreibe Konsolen-Output nach: {path}")
            yield
    finally:
        logfile.close()


def _hasBatchFailures(reports_out_dir: str) -> bool:
    summary_path = Path(reports_out_dir) / "reports" / "batch_failure_summary.csv"
    if not summary_path.exists():
        return False
    try:
        with open(summary_path, "r", encoding="utf-8", newline="") as handle:
            rows = [line for line in handle.readlines()[1:] if line.strip()]
        return bool(rows)
    except OSError:
        return False


def _hasOptimizationRenderTelemetryRegression(output_dir: str) -> bool:
    comparison_path = Path(output_dir) / "reports" / "optimization_render_telemetry_comparison.json"
    try:
        with comparison_path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except (OSError, json.JSONDecodeError):
        return False
    if not isinstance(payload, dict):
        return False
    gate = payload.get("regression_gate")
    return isinstance(gate, dict) and gate.get("status") == "regression"


@lru_cache(maxsize=1)
def _semanticBadgeFullRange() -> tuple[str, str] | None:
    config_path = (
        Path(__file__).resolve().parents[2] / "config" / "global_converter_config_v1.json"
    )
    try:
        with config_path.open("r", encoding="utf-8") as handle:
            config = json.load(handle)
    except (OSError, json.JSONDecodeError):
        return None
    ranges = config.get("cli_ranges") if isinstance(config, dict) else None
    full_range = ranges.get("semantic_badge_full_range") if isinstance(ranges, dict) else None
    if not isinstance(full_range, dict):
        return None
    start = str(full_range.get("start", "") or "").strip().upper()
    end = str(full_range.get("end", "") or "").strip().upper()
    if not start or not end:
        return None
    return start, end


def _isFullAc08Range(args: argparse.Namespace) -> bool:
    configured_range = _semanticBadgeFullRange()
    if configured_range is None:
        return False
    start = str(getattr(args, "start", "") or "").strip().upper()
    end = str(getattr(args, "end", "") or "").strip().upper()
    return (start, end) == configured_range


def runMainImpl(
    args: argparse.Namespace,
    *,
    run_svg_render_subprocess_entrypoint_fn,
    set_svg_render_subprocess_enabled_fn,
    set_svg_render_subprocess_timeout_fn,
    optional_log_capture_fn,
    build_linux_vendor_install_command_fn,
    prompt_interactive_range_fn,
    resolve_cli_csv_and_output_fn,
    load_description_mapping_fn,
    bootstrap_required_image_dependencies_fn,
    analyze_range_fn,
    convert_range_fn,
    format_user_diagnostic_fn,
    description_mapping_error_type,
    ac08_regression_set_name: str,
    ac08_regression_variants: tuple[str, ...],
    repair_ac0223_bestlist_fn=None,
) -> int:
    if bool(getattr(args, "_render_svg_subprocess", False)):
        return run_svg_render_subprocess_entrypoint_fn()

    render_setting = os.environ.get("IMAGE_CONVERTER_ISOLATE_SVG_RENDER", "").strip().lower()
    auto_enable_isolated_render = (
        render_setting not in {"0", "false", "no", "off"}
        and bool(getattr(args, "ac08_regression_set", False) or _isFullAc08Range(args))
    )
    if bool(args.isolate_svg_render) or auto_enable_isolated_render:
        set_svg_render_subprocess_enabled_fn(True)
        if auto_enable_isolated_render and not bool(args.isolate_svg_render):
            if bool(getattr(args, "ac08_regression_set", False)):
                print(
                    "[INFO] Semantic-Badge-Regression aktiviert isoliertes SVG-Rendering automatisch "
                    "(entspricht --isolate-svg-render)."
                )
            else:
                configured_range = _semanticBadgeFullRange()
                range_label = (
                    f"{configured_range[0]}..{configured_range[1]}"
                    if configured_range is not None
                    else "Semantic-Badge"
                )
                print(
                    f"[INFO] Vollbereich {range_label} aktiviert isoliertes SVG-Rendering automatisch "
                    "(entspricht --isolate-svg-render)."
                )
    set_svg_render_subprocess_timeout_fn(max(1.0, float(args.isolate_svg_render_timeout_sec)))

    log_path = str(args.log_file or "").strip()
    if not log_path:
        under_pytest_runtime = "pytest" in sys.modules or bool(os.environ.get("PYTEST_CURRENT_TEST"))
        if not under_pytest_runtime:
            # Temporary fallback diagnostics for local CLI runs: mirror complete
            # console output into a stable log file in the project root.
            log_path = str(Path.cwd() / "imageCompositeConverter.local.log")
    from src.iCCModules.imageCompositeConverterSearchPortfolio import search_configuration, settings
    with optional_log_capture_fn(log_path), search_configuration(
        mode=getattr(args, 'search_mode', 'legacy'),
        seed=getattr(args, 'search_seed', 0), budget=getattr(args, 'search_budget', 384),
        directory=Path(getattr(args, 'output_dir', None) or 'artifacts/converted_images')/'search',
        allow_memory=getattr(args, 'execution_mode', 'semantic-only') == 'standard',
        compatibility_drafts=getattr(args, 'execution_mode', 'semantic-only') == 'standard',
        adaptive=getattr(args,'search_policy','fixed')=='adaptive',
        seconds=getattr(args,'search_seconds',60.),max_seconds=getattr(args,'search_max_seconds',120.),
        minimum_seconds=getattr(args,'search_min_seconds',30.),
        isolate=getattr(args,'isolate_conversion',True) and getattr(args,'execution_mode','semantic-only')=='semantic-only',
        disabled_bots=getattr(args,'disable_search_bot', ()),
        component_observation=getattr(args,'component_observation', True),
        neural_model=getattr(args, 'neural_elements_model', None),
        handoff=getattr(args, 'search_context', None),
        primitive_exploration=getattr(args, 'primitive_exploration', False),
        primitive_memory=getattr(args, 'primitive_memory', None),
        form_memory=getattr(args, 'form_memory', None) or
            Path(getattr(args, 'output_dir', None) or 'artifacts/converted_images')/'search/form-history.sqlite3',
        form_history=getattr(args, 'form_history', 'learned'),
        two_input_only=getattr(args, 'execution_mode', 'semantic-only') == 'semantic-only',
    ):
        try:
            if args.ac08_regression_set:
                args.start = "AC" "0000"
                args.end = "ZZ9999"

            if args.print_linux_vendor_command:
                print(
                    " ".join(
                        build_linux_vendor_install_command_fn(
                            vendor_dir=args.vendor_dir,
                            platform_tag=args.vendor_platform,
                            python_version=args.vendor_python_version,
                        )
                    )
                )
                return 0

            needs_prompt = bool(args.interactive_range or args.start is None or args.end is None)
            under_pytest_runtime = "pytest" in sys.modules or bool(os.environ.get("PYTEST_CURRENT_TEST"))
            input_fn = getattr(builtins, "input", input)
            input_is_patched = getattr(input_fn, "__module__", "builtins") != "builtins"
            can_prompt = bool(getattr(sys.stdin, "isatty", lambda: False)()) or (under_pytest_runtime and input_is_patched)
            if needs_prompt and can_prompt:
                args.start, args.end = prompt_interactive_range_fn(args)
            elif needs_prompt:
                args.start = str(args.start or "").strip()
                args.end = str(args.end or "").strip() or args.start
                print(
                    "[INFO] Kein interaktives Terminal erkannt; "
                    f"verwende Bereich von '{args.start or '(Anfang)'}' bis '{args.end or '(Ende)'}'."
                )
            else:
                args.start = str(args.start or "").strip()
                args.end = str(args.end or "ZZZZZZ").strip() or args.start

            csv_path, output_dir = resolve_cli_csv_and_output_fn(args)
            settings()['directory'] = Path(output_dir or 'artifacts/converted_images')/'search'

            if bool(getattr(args, "repair_ac0223_bestlist", False)):
                if repair_ac0223_bestlist_fn is None:
                    print(
                        "[ERROR] Valve-Head-Bestlist-Reparatur ist angefordert, "
                        "aber kein repair_ac0223_bestlist_fn-Callback wurde übergeben."
                    )
                    return 2
                target_output_root = str(output_dir or "artifacts/converted_images")
                repair_result = repair_ac0223_bestlist_fn(target_output_root)
                removed = int(repair_result.get("removed_count", 0) or 0)
                variants = ", ".join(str(v) for v in repair_result.get("removed_variants", []))
                print(
                    "[INFO] Valve-Head-Bestlist-Reparatur abgeschlossen: "
                    f"entfernte Varianten={removed}"
                    + (f" ({variants})" if variants else "")
                )
                print(f"\nAbgeschlossen! Ausgaben unter: {target_output_root}")
                return 0

            if args.mode == "convert" and not str(args.folder_path or "").strip():
                print("[ERROR] Input-Contract v1 verletzt: image_path/input-dir fehlt.")
                return 2
            if args.mode == "convert" and not csv_path:
                print(
                    "[ERROR] Input-Contract v1 verletzt: semantic_description fehlt "
                    "(--descriptions-path/--csv-path oder automatisch erkannte Beschreibungstabelle erforderlich)."
                )
                return 2
            if args.mode == "convert" and not os.path.exists(csv_path):
                print(f"[ERROR] Input-Contract v1 verletzt: semantic_description-Datei nicht gefunden: {csv_path}")
                return 2
            if args.mode == "convert" and bool(
                getattr(args, "fail_on_optimization_render_regression", False)
            ):
                baseline_path = os.environ.get(
                    "ICC_OPTIMIZATION_RENDER_TELEMETRY_BASELINE", ""
                ).strip()
                if not baseline_path:
                    print(
                        "[ERROR] --fail-on-optimization-render-regression erfordert "
                        "ICC_OPTIMIZATION_RENDER_TELEMETRY_BASELINE."
                    )
                    return 2
                os.environ["ICC_OPTIMIZATION_RENDER_TELEMETRY_REGRESSION_GATE"] = "1"
            if csv_path and args.mode == "convert":
                load_description_mapping_fn(csv_path)

            if args.bootstrap_deps:
                try:
                    installed = bootstrap_required_image_dependencies_fn()
                except RuntimeError as exc:
                    print(f"[ERROR] {exc}")
                    return 2
                if installed:
                    print(f"[INFO] Installiert: {', '.join(installed)}")

            ac08_regression_variant = list(getattr(args, "ac08_regression_variant", []) or [])
            if ac08_regression_variant and not args.ac08_regression_set:
                print("[ERROR] --ac08-regression-variant erfordert --ac08-regression-set")
                return 2
            selected_variants = None
            if args.ac08_regression_set:
                selected_variants = set(ac08_regression_variant or ac08_regression_variants)
                print(
                    "[INFO] Verwende Semantic-Badge-Regression-Auswahl "
                    f"{ac08_regression_set_name}: {', '.join(sorted(selected_variants))}"
                )

            if args.mode == "annotate":
                out_dir = analyze_range_fn(
                    args.folder_path,
                    output_root=output_dir,
                    start_ref=args.start,
                    end_ref=args.end,
                )
            else:
                out_dir = convert_range_fn(
                    args.folder_path,
                    csv_path,
                    args.iterations,
                    args.start,
                    args.end,
                    args.debug_ac0811_dir,
                    args.debug_element_diff_dir,
                    output_dir,
                    selected_variants,
                    bool(args.deterministic_order),
                    bool(getattr(args, "debug_jpeg_load", False)),
                    getattr(args, "debug_trace", None),
                    getattr(args, "execution_mode", "semantic-only") == "semantic-only",
                )
            print(f"\nAbgeschlossen! Ausgaben unter: {out_dir}")
            if args.mode == "convert" and _hasBatchFailures(str(out_dir)):
                print("[WARN] Mindestens eine Datei konnte nicht erfolgreich konvertiert werden (siehe batch_failure_summary.csv).")
                if bool(getattr(args, "fail_on_batch_failures", False)):
                    print("[ERROR] --fail-on-batch-failures aktiv: Batch-Einzelfehler erzwingen Exitcode 1.")
                    return 1
            if args.mode == "convert" and bool(
                getattr(args, "fail_on_optimization_render_regression", False)
            ) and _hasOptimizationRenderTelemetryRegression(str(out_dir)):
                print(
                    "[ERROR] --fail-on-optimization-render-regression aktiv: "
                    "Optimierungs-Rendertelemetrie erzwingt Exitcode 1."
                )
                return 1
            return 0
        except StorageLimitError as exc:
            print(f"[ERROR] {exc}")
            return 2
        except description_mapping_error_type as exc:
            print(f"[ERROR] {format_user_diagnostic_fn(exc)}")
            return 2


def main(argv: list[str] | None = None) -> int:
    """Compatibility CLI entry point that delegates to the canonical module CLI."""
    import importlib

    app = importlib.import_module("src.imageCompositeConverter")
    return int(app.main(argv))


if __name__ == "__main__":
    raise SystemExit(main())
