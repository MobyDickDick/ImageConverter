# GitHub-Checks auf test: gezielte Nachprüfung

## Remote-Stand

Geprüfter Kopf von `test` und [PR 2165](https://github.com/MobyDickDick/ImageConverter/pull/2165): `336fc615a7693f3bcd25e3337d032df6fa9bdd10`.
Die GitHub-API meldet dafür keine Check-Runs, keine Commit-Statusmeldungen und keine Workflow-Läufe. Wegen `[skip ci]` ist dies keine grüne Remote-Abnahme.

Die vorhandenen roten Ergebnisse gehören zum früheren Commit `667f428257b4c457075109fa47cf2a894087100f`. Beide Seiten der Check-API wurden berücksichtigt: insgesamt 113 abgeschlossene Checks, davon 68 erfolgreich, 38 fehlgeschlagen und 7 übersprungen. Auch die erst auf der zweiten Seite sichtbaren Matrixpartitionen wurden untersucht.

## Zuordnung der alten Fehler

| Fehlergruppe | Vorhandene Korrektur / Beleg |
| --- | --- |
| Archivprofil, Dreiecke, Formhistorie, fehlendes Testpaket, eingefrorene Eingaben und CI-Arbeitsverzeichnisse | `49e7481aa`; `github_ci_reparaturen_2027-01-01.md` |
| Windows-Katalog-Hintergrundtests | `944e6934c`; `windows_catalog_background_tests_2027-01-01.md` |
| Journalzählung, nummerierte Überdeckungsgruppen, Viewport-Clips und fehlende Qualitätsbilder | `58c9e3bbe`; vorhandene gezielte Testbelege |
| Enthaltensein, benannte Tiefenordnung, kurze Szenenbudgets, Fallback-Freigabe | `336fc615a`; `offene_ci_fehler_2027-01-01.md` |
| Matrixpartition 6/8: Formhistorie nach Worker-Neustart | Bereits durch `49e7481aa` korrigiert; kein erneuter Matrixlauf |
| Matrixpartition 1/8: AC0881 L/M/S, doppelt gezählter Griff | Bestehende Parserkorrektur; gezielte Nachprüfung der ursprünglichen parametrisierten Testfunktion |
| Matrixpartition 3/8: GE1003_L ohne erzeugte SVG | Haken-Fitter in die aktuelle Modellauswahl eingebunden; ursprüngliche Testfunktion mit genau einem Archivfall besteht |
| Windows-Modellfortsetzung: Pixelpass wurde als vollständige Exportfreigabe erwartet | Testannahme in dieser Änderung korrigiert und eigener Gegenbeleg ergänzt |

Quellen: [ursprünglicher lokaler Abschlusslauf](https://github.com/MobyDickDick/ImageConverter/actions/runs/53117174181), [Windows-Modellfortsetzung](https://github.com/MobyDickDick/ImageConverter/actions/runs/53117174350). Historische fehlgeschlagene Jobs werden durch lokale Korrekturen nicht nachträglich grün.

## Korrektur der Qualitätsprüfung

Der bestehende echte Worker-Test verlangte `quality=passed`, sobald seine Pixelmessung erfolgreich war. Eine vollständige Freigabe erfordert zusätzlich den bestehenden Exportnachweis einschließlich Beschreibungsvertrag. Ein Pixelpass darf deshalb weiterhin als `warning` angezeigt werden. Die Erwartung berücksichtigt jetzt beide Voraussetzungen.

Der neue Test `test_pixel_pass_cannot_clear_an_unapproved_description_warning` belegt ausdrücklich: Trotz erfolgreicher Pixelbewertung und zweier positiver Renderer bleibt ein Entwurf mit fehlender Gesamtfreigabe eine Warnung und weiterhin exportierbar. Produktionslogik und Qualitätsgrenzen wurden nicht geändert.

## Haken-Fitter und unabhängige Auswertung

Der bestehende native Fitter für einen Haken vor einer Kreisscheibe war nur im älteren Geometriepfad eingebunden. Die aktuelle Modellauswahl versuchte ihn nicht; der anschließende Zwei-Eingaben-Modus beendete den Auftrag ohne Ergebnis. Die aus der Beschreibung übersetzte exakte Topologie nimmt jetzt an der regulären Modellauswahl teil. Der Fitter erhält ausschließlich das aktuelle Raster und die beschriebene Geometrie. Objekt-, Pixel- und Exportprüfungen bleiben unverändert. Der bestehende Registrierungsnachweis und das Protokoll zur semantischen Geometrie bleiben erhalten.

Die nun erreichten Variantenprüfungen deckten zusätzlich eine veraltete Annahme der unabhängigen Haken-Auswertung auf: Ihr Objektinventar zählte das Rechteck des exakten Viewport-Clips als zusätzliche Bildform. Ausschließlich ein eindeutiger, unveränderter Clip des intrinsischen Bildrechtecks wird jetzt als Exportmetadatum erkannt. Neue Gegenproben verwerfen kleinere, transformierte, objektbezogene, doppelte und per CSS überschriebene Clips. Die eigentliche Farb-, Topologie-, Schichtungs- und Geometrieprüfung bleibt erhalten.

## Prüfverfahren

Die automatische Planung mit `--base-ref HEAD` war wegen einer Auswahl von 340 Modulen gesperrt. Es wurde kein Gesamtlauf als Ersatz gestartet. Stattdessen liefen ausschließlich die gemeldeten und unmittelbar dazugehörigen Testfunktionen mit allen nicht bereits richtlinienbedingt ausgeschlossenen Parametrisierungen, normaler Testsperre und 300 Sekunden je Test.

Ergebnis: acht neue Regressionen aus drei Funktionen und 41 unterschiedliche bestehende Fälle aus 16 Funktionen sind grün. Die Prüfungen erfolgten in gezielten Schritten: Qualitätsstatus, ursprüngliche Archivfehler und anschließend nur die durch die Haken-Korrektur beziehungsweise die Auswertungsänderung betroffenen Funktionen. Bereits erfolgreiche, davon unabhängige Prüfungen wurden nicht wiederholt. GE1003_L besteht die ursprüngliche vollständige Einzelauftrag-Prüfung ohne Zugriff auf Referenz-SVGs. AC0881 L/M/S sowie GE1003 L/M/S bestehen ihre ursprünglichen parametrisierten Prüfungen. Die letzte Rest-Stufe enthält sechs Fälle der reparierten unabhängigen Auswertung und ist vollständig grün.

Geprüft wurde ein aus Git eingefrorener Stand `336fc615a` mit ausschließlich den eigenen Produkt-, Auswertungs- und Teständerungen. Parallel bearbeitete GUI-/Speicherdateien und deren gemeinsame Testplanung wurden nicht übernommen. Die isolierte New-Liste enthält ausschließlich die drei neu hinzugefügten Testfunktionen; angepasste bestehende Funktionen bleiben in Rest. Der verwendete Plan und die exakte Funktionsauswahl liegen bei den lokalen Belegen.

Lokale Belege: `artifacts/test-evidence/github-check-review-2027-01-01/`. Eine erfolgreiche Gesamt-Testbasis wird aus diesen Teilprüfungen nicht abgeleitet. Keine neue CI, keine Matrix und kein Gesamttest wurden gestartet. Die erneute Remote-Abnahme bleibt ausstehend; der Commit behält `[skip ci]`.
