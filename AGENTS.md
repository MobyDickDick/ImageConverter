# Arbeitsregeln

- Jede neue Aufgabe erhält einen eigenen Branch (standardmässig `codex/…`).
- Keine Tests, Testkonvertierungen oder Benchmarks selbst starten; auch keine
  CI-Läufe auslösen oder auf Tests warten. Tests ausschliesslich vorbereiten.
- Neue/zugehörige Prüfungen in `tools/manual_test_plan.json` für Stufe `new`
  eintragen. Der Benutzer startet `run_tests.bat new` und danach bei Grün
  `run_tests.bat rest` selbst. Keine erweiterten Plan-B-/Archivläufe anhängen.
- Einzelne Tests erhalten im manuellen Ablauf fünf Minuten einschliesslich
  Setup/Teardown. Blockierte Tests protokollieren, übrige Tests fortsetzen.
  Keine künstlichen Timeout-Prüfläufe in diesen Ablauf aufnehmen.
- Änderungen uncommittet zur Prüfung bereitstellen; der Benutzer führt nach
  grünen Tests den finalen Commit aus. Ausstehende Prüfungen ausdrücklich nennen.
