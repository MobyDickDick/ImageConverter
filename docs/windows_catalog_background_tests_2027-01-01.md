# Windows-Katalog-Hintergrundtests – 01.01.2027

Die acht Fehler im [vorhandenen Windows-Job](https://github.com/MobyDickDick/ImageConverter/actions/runs/53117174208/job/164483980213) entstanden durch eine unzureichende Synchronisierung der Tests: Nach `thread.join(5)` liefen Hintergrundaufträge noch, teilweise waren erst sieben oder acht der neun erwarteten Versuche abgeschlossen. Die Tests prüften dadurch Zwischenstände.

Ein gemeinsamer Testhelfer wartet jetzt auf das tatsächliche Thread-Ende und damit den gespeicherten Abschluss. Nur ein gestiegener Zähler abgeschlossener Versuche erneuert das Zeitfenster; nach 30 Sekunden ohne solchen Fortschritt schlägt die Prüfung fehl. Das manuelle Limit von 300 Sekunden je Test bleibt bestehen. Die Abfrage liest den Zähler unter der vorhandenen Sperre, statt ständig vollständige Snapshots samt Vorschauen und Protokollen aufzubauen. Die bestehende Fortschrittsprüfung für ungültige Referenzen verwendet denselben Helfer.

Die neue Regression prüft den endgültig gespeicherten JSON-Zustand, den beendeten Thread und die freigegebene Katalogreservierung. Die bestehenden Prüfungen von Reihenfolge, Wiederholungen, Abbruch und Qualitätsentscheidungen bleiben erhalten. Produktcode und Qualitätskriterien wurden nicht geändert.

## Gezielte Prüfung

Eine neue Regression und alle 16 betroffenen bestehenden Testfunktionen sind auf Windows bestanden, einschließlich der acht zuvor roten Fälle. Zuerst lief die Stufe `new`, danach die ausgewählten Bestandsfunktionen. Die Prüfung verwendete eine eingefrorene Kopie der Quellen und Eingaben, weil parallel Vorlagen im Arbeitsverzeichnis bearbeitet wurden. Testdatei und Testplan stimmen bytegleich mit dem geprüften Stand überein.

Die automatische Änderungszuordnung war mit 331 Modulen gesperrt. Statt eines Gesamtlaufs wurden ausschließlich die direkten Aufrufer des geänderten Testhelfers gewählt. Der bestehende reine Unit-Test `test_background_launches_while_workbench_is_busy` wurde separat exakt ausgewählt: Sein Workbench-Zustand ist simuliert; es wurde kein Workbench-Gesamtlauf gestartet. Ein erster Auswahlversuch wurde vom geerbten Namensfilter ausgeschlossen und führte keinen Test aus. Die anschließende gezielte Auswahl bestand. Dauerhafte Ausschlüsse bleiben unverändert.

Lokale Belege liegen unter `.tmp/windows-catalog-tests/`: `final-new.json`, `final-existing-functions.json`, `final-named-unit.json`, `final-named-unit-results.jsonl` und `verified-code.json`. Diese Laufdaten werden nicht eingecheckt. Korrigierte Fehlereinträge wurden nur bei freier Testsperre geprüft; im Arbeitsverzeichnis waren keine zugehörigen alten Fehlereinträge zu entfernen. Der vorübergehende Auswahlfehler der Prüfkopie wurde separat dokumentiert und entfernt, nicht als bestandener Test umgedeutet.

Es gab keinen Gesamttest, keinen zusätzlichen Benchmark und keinen neuen GitHub-CI-Lauf. Die historischen GitHub-Ergebnisse bleiben unverändert; der lokale Commit erhält `[skip ci]`.
