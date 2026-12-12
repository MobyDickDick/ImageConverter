# PR 2127: fehlende SVG des alten Beschreibungslaufs

Der vorhandene [Job 146876581649](https://github.com/MobyDickDick/ImageConverter/actions/runs/47889779524/job/146876581649?pr=2127)
enthält die letzte Korrektur in Commit `efa3581a7`. In diesem Job bestehen
zunächst 42 Tests, einer wird ausgelassen. Danach endet
`run_labeled_description_recheck` mit
`Expected one saved CLI SVG: anonymous_square_00/before`.

Das heruntergeladene vorhandene Artefakt `svg-text-baseline` erklärt den
Abbruch: Alle sechs alten Beschreibungen ergeben keine SVG. Die Worker lehnen
Kandidaten wegen `uncompiled_relations:symmetry` ab. Die alte Beschreibung
ersetzt den Kreis durch ein Quadrat und verweist weiterhin auf eine
Symmetrieachse des Kreises. Die nachfolgende allgemeine Registrierung meldet
null Auswertungen und neun Ablehnungen. `batch_failure_summary.csv` protokolliert
jeden Fall mit `reason=no_result`, `report_code=NR001`. Der CLI-Prozess selbst
endet mit Code 0. Der neue Beschreibungslauf wird bisher gar nicht erreicht.

Auf `codex/fix-labeled-cli-baseline` behandelt der Vergleichsläufer einen
solchen dokumentierten alten Fehllauf als Beobachtung ohne SVG. Das ist nur
für `before`, bei genau passendem strukturiertem Fehlerbericht, erlaubt.
Mehrdeutige Ausgaben, unbelegte fehlende Dateien und fehlende neue SVGs bleiben
Fehler. Prozessabstürze und verbotene SVG-Zugriffe werden weiterhin abgelehnt.

Die alte Baseline enthält dann `status=no_result` und `metrics=null`, samt
Fehlerbeleg und originaler Bildgrösse. Es wird keine alte SVG aus dem Archiv
eingesetzt, kein Null-Score erfunden und keine gemessene Verbesserung behauptet.
Der Bericht kennzeichnet den Vergleich als `not_comparable`. Die neue SVG
muss weiterhin sämtliche absoluten Qualitäts-, Semantik-, Dimensions- und
Komplexitätsprüfungen bestehen. Die anschliessende unabhängige Text- und
Glyphenprüfung des Workflows bleibt unverändert.

Vorbereitete Protokolltests verwenden ausschliesslich simulierte Worker und
Messantworten. Sie verlangen, dass der neue Lauf erreicht wird, dass fehlende
oder abgelehnte neue Ausgaben weiter fehlschlagen und dass alle absoluten
Kandidatengrenzen trotz fehlender Baseline wirksam bleiben. Sie sind unter
`new` und im vorhandenen Diagnoseabschnitt des GitHub-Jobs eingetragen.

Es wurden nur vorhandene Logs und Artefakte gelesen sowie Syntax, Diff und
Testauswahl statisch geprüft. **Keine Tests, Konvertierungen, Benchmarks oder
CI-Läufe wurden gestartet.** Die Änderungen bleiben uncommittet. Ob die frischen
neuen Beschreibungen sämtliche Abnahmen bestehen, ist noch nicht nachgewiesen;
ein grüner Gesamtworkflow wird nicht behauptet.
