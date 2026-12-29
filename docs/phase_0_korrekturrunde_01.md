# Phase 0: erste Fehlerauswertung und Korrekturen

Stand: 29.12.2026. Branch `codex/phase-0-fehlerkorrekturen`.
Status: Korrekturen vorbereitet, erneute Benutzerprüfung ausstehend.
Der Flammenfehler bleibt ausdrücklich offen. Keine grüne Gesamtfreigabe.

## Vorliegende Benutzerergebnisse

`new`: 53/53 bestanden, keine Protokollfehler, identischer Fingerprint vor
und nach dem Lauf: `35bd4121a9cd739ecd0d0503528b12b822617f1a5256b891b1074612cf8985d8`.
Quelle: `.tmp/manual-tests/20261229-144935-19e118c5/new/summary.json`.

Der anschließende `rest`-Lauf wurde noch aktiv angetroffen. Änderungen und
Anzeigebereinigung begannen erst nach Freigabe seiner tatsächlichen Prozesssperre.
Das Journal enthält 1771 bestandene, 29 übersprungene und zwei fehlgeschlagene
Prüfungen; es endet im Modul `test_arrow_pair_runtime.py`. Es ist kein
vollständiger Restlauf. Der gespeicherte Bericht steht weiterhin auf `running`;
er wurde nicht nachträglich als abgeschlossen oder bestanden markiert.
Quelle: `.tmp/manual-tests/20261229-144950-0c140fff/rest/results.jsonl`.

Die 29 Skips betreffen POSIX-Shell-Integrationen im Modul
`tests/detailtests/test_local_completion_checks_tool.py`. Sie werden als unter
Windows nicht ausgeführte Prüfungen ausgewiesen, nicht als bestanden.
Die Fehleranzeige enthielt außerdem drei ältere Fehlschläge aus dem Lauf
`20261229-124925-69281bb4`; diese wurden zusätzlich gelesen und eingeordnet.

## Korrekturen

| Betroffene Prüfung | Ursache und Änderung | Status |
|---|---|---|
| `test_render_svg_to_numpy_never_retries_failed_isolated_render_in_cli` | Der Kurzpfad für kleine Texte umging die aktivierte Prozessisolation bereits vor dem isolierten Renderaufruf. Auf implizite Pytest-Aufrufe begrenzt; normale CLI-Aufrufe benutzen den isolierten Renderer. Kein unsicherer Rückfall nach dessen Fehler. | Produktkorrektur vorbereitet |
| `test_native_path_subsegments_count_as_the_described_plus_symbol_only` | Das vermeintliche zusätzliche Objekt war ein ungefüllter Zweipunktpfad ohne Strich und malte nichts. Die Mutation erhält jetzt einen sichtbaren schwarzen Strich. Sichtbare zusätzliche Linien müssen weiterhin abgelehnt werden; unsichtbare Editorreste bleiben zulässig. | Testeingabe berichtigt, Anforderung unverändert |
| `test_real_sample_run_follows_raster_and_next_attempt_reuses_saved_svg`, beide Varianten | `editable` übernimmt absichtlich eine manuell gewählte Vorlage. Der Test erwartete trotzdem automatische Auswahl. Die automatische Wiederverwendung wird jetzt nach Neustart mit einem frischen Upload desselben Bildinhalts ohne manuelle Vorlage geprüft. Strikte Qualitätsdominanz bleibt erforderlich. Die getrennten Tests für unverändert beibehaltene manuelle Vorlagen bleiben bestehen. | Testszenario berichtigt |

Der neue Test `tests/test_phase0_contract_regressions.py` bereitet vier
CLI-Isolationsfälle mit Doubles und drei Inventarfälle für sichtbare bzw.
nicht malende Pfade vor. Keine echten Renderer, Unterprozesse oder
künstlichen Timeout-Prüfläufe in diesen neuen Regressionen.

Die Teständerungen lockern weder Qualitätsgates noch Erfolgsanforderungen.
Es wurden keine neuen Produktfunktionen ergänzt.

## Flammenfehler: noch nicht behoben

Betroffen:
`tests/test_archived_native_models.py::test_archived_native_runtime_passes_the_complete_inventory[GE0204_S-fit_flame_disk]`.

Das gespeicherte Log meldet nach 517 Registrierungsauswertungen Pixelpass
(`normalized_mse` etwa 0,002905; Vordergrund-IoU etwa 0,97018), aber die
nachfolgende Modellwahl liefert `draft`. Der vorhandene Code prüft dort
zusätzlich regionale Geometrie, Linienstruktur und die tatsächlichen
Ausgabebytes. Der bisherige Testbericht enthält weder diese vollständige
Qualitätsbilanz noch das ausgegebene Kandidaten-SVG. Aus ihm lässt sich die
konkret verletzte Bedingung nicht zuverlässig bestimmen.

Deshalb keine erfundene Ursachenbehebung, kein anderes Budget, kein neuer
Flammenfitter und keine Freigabe eines Entwurfs. Der bestehende Test schreibt
bei einem erneuten Fehlschlag `candidate.svg` und `selection-quality.json`
in sein `tmp_path` unter den Testartefakten. Die JSON-Datei enthält die
vollständige `selection_quality`, insbesondere `regional_geometry` und
`line_structure`. Die harte Forderung `selected.state == 'passed'` bleibt
unverändert. Diese Diagnoseergänzung ist noch keine Fehlerbehebung.

Beim nächsten Benutzerlauf zuerst diese Belege auswerten, falls der Fehler
wieder auftritt. Erst die belegte Fehlerstufe korrigieren. Bis dahin bleibt
der entsprechende Fehlereintrag in der Anzeige erhalten.

## Neue Auswahl und parallele Änderungen

Der Testplan wurde neu zusammengestellt, nicht aus dem vorherigen Lauf kopiert:

- `new`: ausschließlich `tests/test_phase0_contract_regressions.py` sowie
  drei einzeln benannte neue Funktionen im gemischten Modul
  `tests/test_native_evaluation_protocol.py`.
- Die vorherigen 53 Prüfungen und alle bestehenden oder hier angepassten
  Testfunktionen gehören jetzt zu `rest`, auch wenn ihre Dateien noch nicht
  committet sind.
- Statisch: zwei Module in `new`, fünf ausgewählte Testfunktionen vor
  Parametrisierung und 484 Restmoduleinträge. Keine Testsammlung ausgeführt.
- Bisherige zwölf Modulausschlüsse und die beiden ausdrücklich ausgeschlossenen
  künstlichen Deadline-Prüfungen bleiben unverändert. Keine zusätzliche
  Ausnahme zum Grünwerden, keine angehängten Plan-B-/Archivläufe.

Nach der ersten Baseline wurden außerhalb dieser Korrektur außerdem
`imageConverterNativeEvaluation.py`, `imageConverterNativeRefinement.py`,
`imageConverterSample.py`, das Protokolltestmodul und zwei Durchsichtsberichte
geändert. Die drei neuen normalen Protokollfunktionen betreffen Vorbereitung
des Bewertungsprozesses und Budgetverrechnung; sie sind im aktuellen `new`
einzeln erfasst. Diese Änderungen wurden erhalten, nicht rückgängig gemacht.
Die früheren 53 Pässe nehmen diesen neueren Produktstand nicht ab.
Für einen belastbaren nächsten Lauf keine parallelen Änderungen durchführen.

## Bereinigung und nächste Prüfung

Vier zu den vorbereiteten Korrekturen gehörende Fehlereinträge wurden unter
gehaltener Testsperre aus `.tmp/manual-tests/cycle-history.json` entfernt.
Andere Einträge blieben erhalten. Es wurden keine bestandenen Ergebnisse
eingetragen und keine historischen Laufprotokolle verändert. Die entfernten
Einträge sind mit Hinweis „erneute Prüfung ausstehend“ unter
`.tmp/phase-0/correction-01/removed-error-entries.json` dokumentiert.

Codex hat keine Tests, Testkonvertierungen, Benchmarks oder CI gestartet.
Nur Quelltext, Protokolle, Auswahl, Python-Syntax und Diffs wurden statisch geprüft.
Alle Änderungen sind uncommittet.

Der Benutzer startet erneut `run_tests_new.bat`, danach nur bei Grün
`run_tests_rest.bat`, auf unverändertem Code und unverändertem Bildmaterial.
Keine zusätzlichen Läufe erforderlich. Die neuen Diagnoseartefakte entstehen
gegebenenfalls innerhalb des normalen bestehenden Resttests.

Tor 0 bleibt geschlossen: Der Restlauf ist unvollständig, der Flammenfehler
offen und die übrigen Korrekturen noch nicht nachgeprüft. Diese Auswertung
verlängert weder die fünf aktiven Stabilisierungstage noch die Grenze von
drei erfolglosen vollständigen Korrekturrunden automatisch. Der bisherige
unvollständige Lauf ist kein vollständiger grüner oder vollständig roter Zyklus.
