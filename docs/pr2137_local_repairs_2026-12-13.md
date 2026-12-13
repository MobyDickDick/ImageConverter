# PR 2137: vorhandene Fehlerberichte und lokale Korrekturen

Untersucht: [PR 2137](https://github.com/MobyDickDick/ImageConverter/pull/2137),
Head `f5f6611ad283fb4747b61e561d20f9bfac9060aa`.
Lokaler Branch `codex/pr2137-local-repairs`, Änderungen uncommittet.

Der einmal gelesene Berichtssnapshot enthält 15 abgeschlossene rote Jobs
mit 20 unterschiedlichen fehlgeschlagenen Testvarianten. Mehrere Fehler
erscheinen in unterschiedlichen Workflows und auf beiden Betriebssystemen.
Andere Jobs waren beim Lesen noch aktiv; sie wurden nicht abgewartet.
Die vollständige Zuordnung mit Joblinks und Fehlermeldungen steht in
`pr2137_failure_audit_2026-12-13.json`. Dies ist keine endgültige CI-Bilanz.

## Lokal bearbeitete Ursachen

| Befund | Ursache und Änderung |
| --- | --- |
| Fremder alter SVG-Start wird vor seinem Ausschluss gerendert | Die Ausnahme für bestehende Starts umging die Inventarprüfung. Starts mit nicht beschriebenen Zusatzteilen werden vor der Topologieinitialisierung entfernt; die Inventarprüfung gilt auch für bestehende/unreparierte Kandidaten. Unvollständige Starts ohne Fremdteile bleiben möglich. Bestehende Regression bleibt unter `rest`. |
| Scherungsfall erkennt einen sichtbaren Spalt nicht | Die Geometrieauswertung liess das geschert dargestellte Rechteck ganz weg, weil es keine rechten Winkel mehr hatte. Es bleibt nun als allgemeines Polygon sichtbar. Dadurch kann es Kontakte schützen, ohne als korrektes Rechteck zertifiziert zu werden. |
| Freie Strategie bei komplexen Vorlagen ohne tatsächliche Bewertungen | Unabhängige Teileverschiebungen scheitern an der Topologie. Ein begrenzter Teil der freien Versuche verändert nun die gesamte native Baugruppe gemeinsam. Hintergrund, Definitionen und Metadaten bleiben ausserhalb. Unabhängige Konstruktionen konkurrieren weiterhin; es werden keine Zähler künstlich erhöht. |
| `gleichschnkligen` führt im bestehenden Test zu `StopIteration` | Die Schreibweise wird inzwischen normalisiert. Der Test sucht nun das normalisierte Attribut und prüft weiterhin die unveränderte ursprüngliche Textstelle, Mengenreferenz und Formpflicht. |
| Exporttest erwartet trotz nicht besserem unabhängigen Raster die neue Datei | Der isolierte Test simulierte nur einen der inzwischen zwei Renderer. Er simuliert jetzt beide. Byteverschiedene Dateien mit gleichen Messwerten ersetzen die Vorlage nicht; nur bessere Werte beider Renderer dürfen dies. Fehlende Geometrie bleibt ein Ausschlussgrund. |
| Seedtest fordert exakt eine Bewertung und eine zweite Workerdatei | Die Vorlagensuche kann selbst fortsetzen oder vor einem zweiten Worker fertig werden. Der Test prüft positive tatsächliche Arbeit, korrekten Seed, Budget, bestandene Qualität und weiterhin pixelidentisches Ergebnis. |
| GUI-Test erwartet zwingend `geometric-draft.json` | Der reale Bericht der Vorlagenfortsetzung steht in `sample_report.continuation`; bei vollständig geprüftem frühem Erfolg ist kein zweiter Worker nötig. Bestandenes Ergebnis und exakte Rastertreue bleiben Pflicht. Die direkten Suchtests verlangen weiterhin beide tatsächlich bewerteten Strategien. |
| Generischer Runtime-Test erhält keinen Evolutionsbericht | Der automatische Dispatcher darf inzwischen vollständige native Modelle vorher prüfen. Der gezielt generische Test fordert nun ausdrücklich `primitive_exploration=True`; alle bisherigen Render-, Qualitäts-, Budget- und Suchabdeckungsprüfungen bleiben bestehen. |
| Eingefrorene Walkthrough-Dateien fehlen in CI | Nur das Manifest war versioniert. Die elf lokalen Originaldateien stimmen mit sämtlichen Manifesthashes überein. Gezielte `.gitignore`-Ausnahmen machen genau diese Belege für den finalen Benutzercommit sichtbar. Es wurden keine historischen Ergebnisse neu erzeugt oder Hashes angepasst. |

## Noch offen

Für drei tatsächlich rote Testvarianten ist anhand des gelesenen Logs kein
weiterer belastbarer Fix nachgewiesen:

- `test_general_element_search.py::test_real_gui_worker_preserves_and_searches_both_elements[17422043362057672654]`: vollständiger beschrifteter Kreis, aber unabhängige Rasterqualität unter den bestehenden Grenzwerten (unter anderem IoU ca. 0.79 auf beiden Systemen).
- `test_variation_optimization_audit.py::test_anonymous_original_through_real_gui_worker`: vollständiger Entwurf, unabhängige Qualitätsprüfung weiter rot (IoU ca. 0.801). Keine Toleranzen gelockert.
- `test_image_composite_converter.py::test_ac08_regression_suite_preserves_previously_good_variants[AC0837_L-semantic_ok]`: unübersetzte Symmetrie im Beschreibungs-/Vererbungspfad. Die allgemeine Achsenprüfung bleibt aktiv; der Befund wurde nicht durch Entfernen der Aussage übergangen.

Auch für alle bearbeiteten Ursachen ist eine erfolgreiche Prüfung auf der
neuen lokalen Revision noch ausstehend. Insbesondere die Strategieänderung
ist kein Nachweis einer Qualitätsverbesserung der beiden offenen Rasterfälle.
Die schon vorher vorhandene uncommittete Restfehler-Skalierung ist Bestandteil
des Arbeitsverzeichnisses, aber nicht Ursache der untersuchten historischen
CI-Berichte. Nutzeränderungen an XML-Dateien und die bereits vorhandene
Löschung von `run_test_rest.bat` wurden nicht überschrieben.

## Manuelle Abnahme

Nur die neu angelegte Datei `tests/test_pr2137_repairs.py` steht unter `new`.
Sie sichert das sichtbare geschert dargestellte Viereck, seinen verlorenen
Kontakt, vollständige native Baugruppenänderungen unter mehreren Seeds und
die getrennte normalisierte/originale Wortherkunft. Alle bestehenden
geänderten Testfälle sowie die vorherige Restfehler-Testdatei bleiben `rest`.

Keine Tests, Testkonvertierungen, Benchmarks oder CI-Läufe gestartet oder
abgewartet. Nur vorhandene Logs gelesen, Manifestdateien statisch gehasht,
Python-AST/JSON gelesen und Diff auf Leerraumfehler geprüft.
Ausstehend: Benutzer startet `run_tests_new.bat`, bei Grün
`run_tests_rest.bat`; pro Test fünf Minuten einschliesslich Setup/Teardown,
Blockaden protokollieren und übrige Tests fortsetzen. Keine zusätzlichen
Plan-B-/Archivläufe angehängt. Finalen Commit führt der Benutzer nach Prüfung aus.
