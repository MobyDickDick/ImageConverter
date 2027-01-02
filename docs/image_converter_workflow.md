# ImageConverter workflow

Diese Kurzanleitung bündelt die aktuell empfohlenen lokalen Befehle für den
ImageConverter.

## Gescheiterte erweiterte Plan-B-Aufgaben

Jeder Fehlschlag erhält eine reproduzierbare Ursachenanalyse, mehrere begründete
Lösungshypothesen und einen Vorher-/Nachher-Vergleich bei unveränderten Gates.
Gemeinsame Ursachen werden gebündelt; erfolgreiche Varianten und sinnvolle
Regressionstests bleiben erhalten. Der verbindliche Ablauf und die bereits
umgesetzte begrenzte Suche stehen in
[Aus gescheiterten Plan-B-Aufgaben lernen](plan_b_learning_workflow.md).
Den Zusammenhang zeigen die [UML-Diagramme](conversion_search_uml.md).

## Mehrere verwandte Vorlagen in einer Aufgabe

Bei ähnlicher Formstruktur und ähnlichem Aufbau der Farbverläufe sollen
passende Vorlagen möglichst als Familie bearbeitet werden. Unterschiedliche
Farben und Größen sind dabei vorgesehen. Ein gemeinsamer Algorithmus wird
verbessert; jedes Familienmitglied erhält seine eigene Konvertierung und
Qualitätsprüfung. Dafür genügt eine gemeinsame Aufgabe auf einem Branch.
Der Converter unterstützt Batches für vorhandene Formstrukturen, erkennt
und lernt neue Familien aber noch nicht automatisch aus mehreren Vorlagen.

Auswahl, eigenständige Beschreibungen, unabhängige Varianten und
Abschlussnachweise beschreibt
[Formenfamilien gemeinsam bearbeiten](form_families_workflow.md).

## Verbindlicher Abschluss je Aufgabe

Um zu vermeiden, dass bei Neuerungen einzelne Aspekte verschlechtert werden,
wird vor Abschluss **jeder** Aufgabe mindestens der vollständige Check-Block aus
Schritt 1 ausgeführt. Bei Änderungen an der Konvertierungslogik sollten
zusätzlich die Regression-Checks aus Schritt 3 und Schritt 4 laufen.

Nach Änderungen an Katalogbitmaps, Beschreibungen, gespeicherten SVGs,
Archivdaten oder Runtime außerdem die
[gemeinsame Katalogübersicht](catalog_inventory.md) nachführen:

```powershell
.venv/Scripts/python.exe -m tools.build_catalog_inventory
```

Der Befehl prüft gespeicherte Ausgaben und aktualisiert die vollständige Liste
mit Beschreibungen, Abnahmenachweisen und Rasterqualität. Unveränderte,
prüfsummengebundene Messungen werden wiederverwendet; eine neue
Katalogkonvertierung wird dabei nicht gestartet.

## 1. Syntax- und Test-Checks

```bash
python -m compileall src tests
python -m pytest
python -m src.imageCompositeConverter --help
```

## 2. Interaktive Konvertierung

```bash
python -m src.imageCompositeConverter \
  artifacts/images_to_convert \
  --descriptions-path artifacts/images_to_convert/Finale_Wurzelformen_V3.xml \
  --interactive-range
```

## 3. Regression-Set für AC08 und Schutz der bereits guten Varianten

```bash
python -m src.imageCompositeConverter \
  artifacts/images_to_convert \
  --descriptions-path artifacts/images_to_convert/Finale_Wurzelformen_V3.xml \
  --ac08-regression-set \
  --output-dir artifacts/converted_images
```

Dabei werden die bereits als gut markierten Varianten aus `artifacts/converted_images/reports/successful_conversions.txt` immer mitgeprüft. Die Datei darf beliebige Bild-IDs enthalten. Für AC08 wird daraus automatisch nur der AC08-Teil in das feste Regression-Set und in die Preservation-Checks übernommen. Wenn eine dieser Varianten nicht mehr `semantic_ok` ist, gilt die Anpassung nicht als erfolgreich und muss vor dem nächsten Schritt korrigiert oder verworfen werden.
Der Lauf gibt außerdem das AC08-Success-Gate direkt in der Konsole als
`[INFO] AC08 success gate passed ...` oder `[WARN] AC08 success gate failed ...`
aus, inklusive der fehlgeschlagenen Kriterien und
`mean_validation_rounds_per_file`.

## 4. AC08-Success-Gate als expliziter Regression-Check (CI-/Shell-tauglich)

```bash
python - <<'PY'
from pathlib import Path
import csv
import sys

metrics_path = Path("artifacts/converted_images/reports/ac08_success_metrics.csv")
if not metrics_path.exists():
    raise SystemExit("ac08_success_metrics.csv fehlt – zuerst --ac08-regression-set ausführen.")

metrics = {}
with metrics_path.open("r", encoding="utf-8", newline="") as f:
    for row in csv.DictReader(f, delimiter=";"):
        metrics[row["metric"]] = row["value"]

required = (
    "criterion_no_new_batch_aborts",
    "criterion_no_accepted_regressions",
    "criterion_validation_rounds_recorded",
    "criterion_regression_set_improved",
    "criterion_stable_families_not_worse",
    "overall_success",
)
failed = [name for name in required if metrics.get(name, "0") != "1"]
print("AC08-Gate:", "PASS" if not failed else "FAIL")
if failed:
    print("Fehlgeschlagene Kriterien:", ", ".join(failed))
    sys.exit(1)
PY
```

## 5. Ketten-Telemetrie-Drift-Gate prüfen

Nach Batchläufen, die `chain_phase_telemetry_summary.txt` erzeugen, ist die
konfigurierte Drift-Grenze als eigener, Shell-/CI-tauglicher Gate-Check
auszuführen:

```bash
python tools/check_chain_telemetry_drift_gate.py artifacts/converted_images/reports/chain_phase_telemetry_summary.txt
```

Der Check akzeptiert nur ein Summary mit `drift_status=pass` und beendet sich
dann mit Exit `0`. Warnungen, fehlende Artefakte oder ein fehlender
`drift_status` liefern Exit `1` mit stabilen Reason-Codes, damit
Batch-Artefakte nicht nur erzeugt, sondern auch automatisiert gegen die
dokumentierte Drift-Grenze abgesichert werden.

## 6. Gebündeltes lokales Abschlussprofil

Für reguläre Arbeitspakete kann der verbindliche lokale Abschlussblock als
ein ausführbares Sammelprofil gestartet werden:

```bash
./tools/run_local_completion_checks.sh
```

Das Skript führt zuerst die Image-ID-Hardcoding-Nullprüfung aus, danach `compileall`,
die Pytest-Suite, den CLI-Help-Smoke und – sofern
ein `chain_phase_telemetry_summary.txt` vorhanden ist – den
Ketten-Telemetrie-Drift-Gate-Check aus. Im Standardprofil ist dieser Drift-Schritt
bewusst nur beratend: fehlende Summaries werden übersprungen und vorhandene
Warn-Summaries werden ausgegeben, ohne Code-only-Abschlussprofile fehlschlagen
zu lassen. Wenn ein Batchlauf zwingend ein Summary erzeugen und bestehen muss,
wird die Drift-Artefaktprüfung mit `--require-drift-summary` verbindlich gemacht.
Für abweichende Artefaktpfade kann der Summary-Pfad mit `--summary` explizit
gesetzt werden:

```bash
./tools/run_local_completion_checks.sh --require-drift-summary
./tools/run_local_completion_checks.sh --summary artifacts/converted_images/reports/chain_phase_telemetry_summary.txt --require-drift-summary
```

## 7. Automatisierter CI-Aufruf

Das lokale Abschlussprofil ist zusätzlich in GitHub Actions verdrahtet. Der
Workflow `.github/workflows/local-completion-checks.yml` startet auf Pull
Requests, Pushes auf die Hauptarbeitszweige und manuell per `workflow_dispatch`
denselben Sammelbefehl. Der eigenständige Job `image-id-hardcoding-ratchet`
führt die Nullprüfung außerdem als direkt sichtbares Pflichtsignal aus. Vor dem
Sammelprofil und allen weiteren Test- und Konvertierungsjobs installiert der
Workflow die Abhängigkeiten aus `requirements-dev.txt`: `pytest`, NumPy,
OpenCV (`opencv-python-headless`, Import `cv2`), Pillow und PyMuPDF (Import
`fitz`). Damit stehen auch bei der Testsammlung und den erweiterten Archivprüfungen
auf einem frischen `actions/setup-python`-Runner alle benötigten Module bereit:

```bash
python -m pip install -r requirements-dev.txt
./tools/run_test_evidence.sh \
  --name completion-profile \
  --log artifacts/test-evidence/completion-profile.log \
  --summary artifacts/test-evidence/completion-profile-summary.md \
  -- ./tools/run_local_completion_checks.sh
```

Der Wrapper `tools/run_test_evidence.sh` spiegelt die Testausgabe in ein
Log-Artefakt, schreibt eine Markdown-Zusammenfassung mit `PASS`/`FAIL` und
dem Exit-Code und gibt denselben Exit-Code wieder an den Workflow zurück. Der
Job lädt `artifacts/test-evidence` anschließend als Artefakt
`completion-profile-test-evidence` hoch. Damit hat jeder Pull-Request-/Push-
Commit ein maschinenlesbares Testsignal in GitHub Actions, ohne dass lokale
Abschlusslogs manuell in Commits kopiert werden müssen.

Ein roter Unterprozess ist nicht automatisch ein Produktfehler. Erwartete
Negativpfade behalten `Verdict: FAIL` und ihren tatsächlichen Exit-Code, werden
aber mit `Expectation: MET` als abgedeckt ausgewiesen. Das Gesamturteil wird
ausschließlich aus dem konfigurierten `completion-profile` abgeleitet. Die
verbindlichen Entscheidungsregeln, Metadatenanforderungen und die minimale
Schablone für echte Korrekturaufgaben stehen in
`docs/test_evidence_task_derivation.md`.

Der Workflow enthält zusätzlich den Job `batch-artifact-drift-gate`. Dieser
installiert ebenfalls die Abhängigkeiten aus `requirements-dev.txt`, legt ein repräsentatives
`chain_phase_telemetry_summary.txt` mit `drift_status=pass` an und startet
dasselbe Abschlussprofil mit verpflichtender Drift-Artefaktprüfung:

```bash
./tools/run_local_completion_checks.sh --require-drift-summary
```

**Manueller Windows-Ablauf seit 6. Dezember 2026:** Der Benutzer startet
`run_tests.bat new` und bei Grün anschliessend `run_tests.bat rest`.
Der Agent bereitet Prüfungen nur vor und führt sie nicht aus oder wartet darauf.
Je Test gelten fünf Minuten mit Fehlerprotokoll und Fortsetzung der übrigen
Tests. Auswahl, Ausschlüsse und Rückmeldeprotokolle stehen im
[zweistufigen Testablauf](manual_tests_2026-12-06.md).
Die folgenden Absätze beschreiben die zusätzlich vorhandene CI-Konfiguration;
sie sind kein Auftrag an den Agenten, diese Läufe zu starten.

Damit möglichst wenige längere Testbatterien lokal gestartet werden müssen,
lagert GitHub Actions außerdem die dokumentierten Zusatzprofile in eigene Jobs
aus. Die schnellen Pytest-Profile und die bekannten schweren
Konvertierungsdiagnosen (`safe-baseline`, `regression-checks` und
`full-heavy-conversion-suite`) laufen automatisch für Pull Requests, Pushes auf
die Hauptarbeitszweige und manuelle Starts. Auch die vollständige
Katalogkonvertierung wird automatisch in acht Shards ausgeführt. Dadurch zeigt
GitHub nicht mehr nur sechs von zehn konfigurierten Workflow-Bereichen als
ausgeführt an:

```bash
python tools/run_pytest_profile.py core-green
python tools/run_pytest_profile.py extended
./tools/run_safe_test_baseline.sh
./tools/run_regression_checks.sh
```

Die beiden Shell-Profile laufen bei aktivierter Heavy-Diagnose mit
`RUN_HEAVY_CONVERSION_TESTS=1`, damit explizit ausgelagerte
Konvertierungsregressionen nicht durch das lokale Default-Skip-Gate aus
`conftest.py` ausgeblendet werden.

Der separate CI-Job `satisfactory-regression-battery` delegiert den teuren
Qualitäts-Nachweis für alle gespeicherten zufriedenstellenden Konvertierungen an
GitHub Actions. Er startet die Satisfactory-Batterie mit
`RUN_HEAVY_CONVERSION_TESTS=1` und `SATISFACTORY_REGRESSION_DEBUG_DIR`, so dass
das blockierende Vollprofil nicht Teil des lokalen Defaultprofils ist und der
GitHub-Log fortlaufende Meilensteine ausgibt. Die Batterie konvertiert alle
Varianten aus `artifacts/regression_baseline/satisfactory/variants.txt` neu und
vergleicht die neue `mean_delta2`-Qualität gegen die gespeicherten
Baseline-SVGs:

```bash
./tools/run_satisfactory_regression_battery.sh
```

Der Test schreibt zusätzlich JSONL-Debugdaten in das per
`SATISFACTORY_REGRESSION_DEBUG_DIR` konfigurierte Verzeichnis. GitHub Actions lädt
diese Dateien als Artefakt `satisfactory-regression-debug` hoch; die wichtigsten
Ereignisse erscheinen wegen `-s` auch live im Job-Log.

Für seltene Vollprüfungen enthält der Workflow zusätzlich den durch
`run_heavy_diagnostics` geschützten `workflow_dispatch`-Job
`full-heavy-conversion-suite`. Er sammelt das schwere
`tests/test_image_composite_converter.py`-Modul mit
`RUN_HEAVY_CONVERSION_TESTS=1`, läuft aber bewusst nicht automatisch auf jedem
Pull Request, damit bekannte Langläufer nicht die normale CI-Rückmeldung
blockieren:

```bash
RUN_HEAVY_CONVERSION_TESTS=1 python -m pytest -q -rs tests/test_image_composite_converter.py
```

## Separate Erfolgsübersicht erneut prüfen

`python -m tools.refresh_satisfactory_archive` aktualisiert die separate
Sammlung unter `artifacts/satisfactory_conversions/` aus nachgewiesenen
Abnahmen. Diese Aktualisierung ist ein eigener, ausdrücklich gestarteter Vorgang.
Das Profil `python -m tools.run_pytest_profile extended` verwendet den eingecheckten
Archivstand unverändert. Es setzt `RECHECK_SATISFACTORY_ARCHIVE` nicht mehr selbst.
Nur mit ausdrücklich gesetztem `RECHECK_SATISFACTORY_ARCHIVE=1` werden alle
archivierten Bilder auf Wegwerfkopien erneut konvertiert, einschließlich ihrer
gespeicherten Beschreibungen. Dieser zusätzliche Lauf gehört nicht zur
gezielten Änderungsprüfung.
Die vollständige Archivprüfung hat ein eigenes Testlimit von 35 Minuten:
Beide Konvertierungsmodi haben jeweils bis zu 15 Minuten, gefolgt von den
Qualitätsmessungen. Ein überschrittenes Archivlimit führt zu einem echten
Testfehler. Für das erweiterte Profil stehen in GitHub Actions 60 Minuten zur
Verfügung; `core-green` behält sein Joblimit von 15 Minuten und reguläre Tests
behalten ihr allgemeines 30-Sekunden-Limit.
Der Einzelaufruf lautet:

```bash
python -m tools.recheck_satisfactory_archive --output-dir .tmp/satisfactory-recheck
```

Die unveränderte Reviewgrenze und der Ausschluss von Raster-SVGs sind
verbindlich; erhöhte Fehler gegenüber den gespeicherten Vektoren erscheinen
zusätzlich im Bericht. Die bisherigen strengeren Paketgates und die
31-Fälle-Bestandsschutzbatterie bleiben separate Prüfungen.

## 8. Linux-Vendor-Kommando ausgeben

```bash
python -m src.imageCompositeConverter --print-linux-vendor-command --vendor-dir vendor
```

## 9. VS Code Debugging unter Windows

- Nutze nach Möglichkeit die Workspace-Launch-Konfiguration
  `ImageConverter: convert interactive range`.
- Falls `debugpy` in der geloggten `Command line` nur den Ordner
  `.venv\\Scripts` startet, ist der Interpreter falsch gewählt. In diesem Fall
  in VS Code explizit `.venv\\Scripts\\python.exe` auswählen.

## 10. Sample-Paar-Validierung (N5)

```bash
python -m tools.validate_sample_pairs --strict
python -m tools.validate_sample_pairs --render-missing-jpeg --report-csv artifacts/converted_images/reports/sample_pair_metrics.csv
```

Hinweis: `tools.validate_sample_pairs` lädt `fitz` (PyMuPDF) und `Pillow`
bei Bedarf automatisch auch aus den Repo-`vendor/*/site-packages`-Pfaden.
Wenn diese Pakete im `vendor`-Ordner liegen, ist kein zusätzlicher manueller
`pip install`-Schritt nötig.

## 11. N6-Variationssuite generieren (Basis)

```bash
python -m tools.generate_svg_variation_suite
```

Das Kommando erzeugt deterministische SVG-Szenarien für N6 in
`artifacts/images_to_convert/n6_variations` sowie einen Katalog in
`artifacts/converted_images/reports/n6_variation_catalog.csv`.
