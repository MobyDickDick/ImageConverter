# AC0204_S: ausstehende manuelle Abnahme

Der gespeicherte Auftrag `82f097b0e1da47f58c32208d32a1161d` endet mit
`primitive_relation:description_scene:uncompiled_relations:symmetry`.
Er verwendet einen bisherigen Ergebnisstand als Vorlage; `sample_report` ist leer.
Das ist kein Beleg für einen erfolgreich durchlaufenen expliziten Musterweg.

Die Beschreibung nennt eine horizontale Achse der Gesamtform und eine vertikale
Achse der Dreiecke. Der Compiler konnte bisher nur die erste übersetzen.
Die Ergänzung bindet die zweite Aussage an sämtliche deklarierten Dreiecke und
prüft deren native Geometrie unabhängig von Kreis, Griff und SVG-Kennzeichnungen.
Andere lokale Formulierungen bleiben ausdrücklich ungeklärt. Die automatische
Geometrieprojektion behält die bisherige Gesamtachse; die zusätzliche Gruppenachse
wird bei der Kandidatenabnahme geprüft. Ein bestandener Bildvergleich ist damit
noch nicht nachgewiesen; die vorhandene Vorlage ist von Hand bearbeitet und kann
weiterhin geometrische Anpassung benötigen.

Keine Tests, Konvertierungen, Benchmarks oder CI ausgeführt. Vorbereitet in
`tools/manual_test_plan.json`, Stufe `new`: Gruppenprüfung mit verformter Gegenprobe,
Originalbeschreibung mit Vorlage sowie der bestehende reale GUI-Vorlagentest.
Manuell zuerst `run_tests.bat new`, bei Grün `run_tests.bat rest` starten.
Anschliessend AC0204_S.jpg mit der gewünschten Vorlage in der GUI prüfen und
Beschreibung, Vorlagenherkunft und Exportstand zusammen beurteilen.
Änderungen bleiben uncommittet.
