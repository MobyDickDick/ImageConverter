# Korrekturen zum manuellen Lauf der neuen Tests

## Ausgelesenes Protokoll

`latest-new.json` verweist auf den abgeschlossenen Lauf
`.tmp/manual-tests/20261206-154240-6086ebc6/new/`.
Sein unverändertes `summary.json` meldet 306 bestandene, 29 fehlgeschlagene und
einen übersprungenen Test. Der Quellstand-Fingerabdruck ist vor und nach diesem
Lauf identisch. Die Auswertung verwendet die dort gespeicherten Tracebacks;
sie startet keine Tests und verändert keine bisherigen Ergebnisse.

## Ursachen und lokale Änderungen

- Sechs Fehlschläge bei gedrehten Quadraten: Die logische Inventarprüfung
  unterschied Linien und Diagonalen bisher nach ihrem absoluten Bildwinkel.
  Bei 45 Grad gedrehten Quadraten sind jedoch die beiden echten Diagonalen
  horizontal und vertikal. Bei einer eindeutig erkannten nativen Elternform
  mit zwei vollständigen Diagonalen erfolgt die Zuordnung jetzt anhand ihrer
  gegenüberliegenden Ecken, einschliesslich SVG-Transformationen. Eine freie
  Verbindungslinie wird dadurch auch bei schrägem Verlauf als Linie gezählt.
  Inventar- und Relationsprüfung nutzen denselben geometrischen Eckenvergleich;
  IDs oder Produzentenmarkierungen dienen weiterhin nicht als Nachweis.
- 21 Fehlschläge in Kopf-/Balkenprüfungen: Diese bestehenden Teilproben lassen
  die zwei beschriebenen vertikalen Schäfte absichtlich weg. Sie entfernten
  nur das alte Inventarfeld und liessen den neu gebundenen vollständigen
  Szenenvertrag stehen. Die vier betroffenen Testaufbauten kennzeichnen ihren
  Umfang nun ausdrücklich mit dem vorhandenen `objects_partial`. Die eigenen
  Gegenproben zu Kopfzahl, Richtung und Balkenfarbe bleiben bestehen. Die
  vollständige Produktionsprüfung wird nicht gelockert.
- Ein Fehlschlag der Symmetrie-Gegenprobe: Eine verschobene Dreieckshälfte
  brach den Spitzenkontakt, blieb mit der anderen Hälfte aber um eine
  verschobene Achse spiegelsymmetrisch. Die Gegenprobe verformt nun einen
  einzelnen Eckpunkt bei unverändertem Kontakt, sodass sie tatsächlich eine
  gebrochene Symmetrie prüft.
- Ein Suchabbruch in der freien Population: Ein unlösbarer Vorschlag für
  Lage, Grösse und Verbindungen löste `inconsistent_geometric_constraints`
  aus. Die Konstruktion meldet solche Fälle nun mit einer eigenen
  `InfeasibleSceneProposal`-Ausnahme. Die Suche verwirft die Einzelprobe,
  protokolliert Grund und Operator und zählt `rejected_geometry`, bevor sie
  weitere Vorschläge bearbeitet. Bestehende Kandidaten werden dabei nicht
  ersetzt. Andere Programmfehler bleiben sichtbar. Für den gemeinsamen
  Szenenvertrag entfällt die alte zusätzliche sequenzielle Ankerkorrektur;
  dessen Konstruktor löst die Anker bereits gemeinsam.

## Vorbereitete Nachprüfung

Zusätzliche Gegenproben decken die Inventarzuordnung bei 0, 45 und 90 Grad,
das Fortsetzen nach einer verworfenen Geometrieprobe, das Weiterreichen
anderer Programmfehler und die weiterhin strenge Prüfung vollständiger Szenen ab.
Die drei betroffenen Module stehen bereits
vollständig unter `new` in `tools/manual_test_plan.json`; neue Tests darin
werden ohne weitere Auswahländerung erfasst. Die fehlgeschlagenen Prüfungen
bleiben in der Auswahl, ohne neue Ausschlüsse oder Warte-/Timeout-Tests.

Der Benutzer startet `run_tests.bat new` erneut und bei Grün anschliessend
`run_tests.bat rest`. Die Korrekturen sind uncommittet auf
`codex/fix-new-test-log-errors`. Für diese Korrektur wurden keine Tests,
Konvertierungen, Benchmarks oder CI-Läufe gestartet oder abgewartet.
`git diff --check` ist eine rein statische Prüfung; ein neues grünes
Testergebnis und die Abnahme des ursprünglichen Bildes stehen noch aus.
