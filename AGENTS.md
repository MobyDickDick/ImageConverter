# Arbeitsregeln

- Es gibt ausschliesslich die dauerhaften Branches `main` und `test`.
  Neue Aufgaben und Korrekturen werden auf `test` bearbeitet; keine weiteren
  Aufgabenbranches anlegen. `main` wird erst nach grünen Tests und ausdrücklicher
  Benutzerfreigabe mit dem geprüften Stand aktualisiert.
- Tests und CI-Läufe dürfen wieder selbst gestartet und ausgewertet werden.
  Zuerst neue Regressionen prüfen, danach bei Grün die übrigen Tests.
  Keine zusätzlichen Benchmarks oder erweiterten Plan-B-/Archivläufe anhängen.
- Ausschliesslich neu hinzugefügte Testfälle in `tools/manual_test_plan.json`
  für Stufe `new` eintragen. Bestehende, auch direkt betroffene oder angepasste
  Tests gehören zu `rest`. Bei gemischten Modulen nur die neuen Testfunktionen
  mit `Datei::Testname` eintragen, niemals das ganze bestehende Modul.
  Die Auswahl bei jeder Aufgabe aktualisieren; alte Einträge nicht ungeprüft übernehmen.
  `run_tests_new.bat` und danach bei Grün `run_tests_rest.bat`
  (Alias `run_test_rest.bat`) verwenden. Codex darf diese Läufe starten.
- Einzelne Tests erhalten im manuellen Ablauf fünf Minuten einschliesslich
  Setup/Teardown. Blockierte Tests protokollieren, übrige Tests fortsetzen.
  Keine künstlichen Timeout-Prüfläufe in diesen Ablauf aufnehmen.
- Codex startet Tests und CI-Läufe selbstständig und wertet sie aus.
  Abgeschlossene Änderungen committet Codex selbstständig auf `test`, bei
  Produktänderungen nach grünen vorgeschriebenen Tests. Reine Dokumentations-
  und Regeländerungen benötigen passende Dokumentprüfungen statt Produktläufen.
  Ausstehende oder blockierte Prüfungen ausdrücklich nennen. Die Übernahme nach
  `main` benötigt weiterhin grüne Tests und ausdrückliche Benutzerfreigabe.
- Nach jeder Korrektur fehlgeschlagener Tests die bearbeiteten Fehlereinträge
  aus der Anzeige entfernen (zugehörige Einträge in
  `.tmp/manual-tests/cycle-history.json`). Andere Fehlereinträge beibehalten.
  Nicht während eines aktiven Testlaufs bereinigen und die entfernten Einträge
  nicht als bestandene Tests markieren. Die erneute Testprüfung bleibt ausstehend.

- Restprüfungen standardmässig nur über die direkte/transitive Änderungszuordnung
  ausführen. Vorab `run_tests.bat plan` ansehen. Bei `selection_blocked` oder zu
  grosser Auswahl die Zuordnung klären; keinen Gesamtlauf als Ersatz starten.
  `--full` nur nach ausdrücklichem Benutzerauftrag verwenden. Eine fehlende
  Hashbasis rechtfertigt keinen Gesamtlauf; Git-Vergleich mit `--base-ref` nutzen.

- Die automatische Änderungszuordnung liefert einzelne Testfunktionen. Diese
  Include-Selektoren beibehalten; nicht durch ganze Module ersetzen. Zugeordnete
  Fixture-, Helfer- und Setup-Abhängigkeiten zählen ebenfalls. Parametrisierte
  Varianten einer gewählten Funktion bleiben Teil ihrer Prüfung.
