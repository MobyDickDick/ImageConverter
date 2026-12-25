# Gemeinsame Regeln für Füllung, Kontur und Geometrie

## Nachgewiesener Stillstand

Im vorhandenen Lauf `artifacts/gui/56efbea825194afe8cf524137efd8868/job.json`
für AC0301_1M_sia stehen 1973 Auswertungen, 0 akzeptierte Verbesserungen und
`primitive_relation:description_scene:uncompiled_relations:contact`.
Der Entwurf blieb deshalb unverändert. Das ist kein Nachweis einer erfolgreichen
Optimierung. Der Lauf wurde vom Benutzer gestartet; für diese Untersuchung
wurden nur seine vorhandenen Dateien gelesen.

## Gemeinsame Lücken und Korrekturen

| Lücke | Änderung |
| --- | --- |
| Eine lokale Angabe „ohne Füllung“ beeinflusste die ganze Szene und deren freie Suchparameter. | Objektbezogene Vorgaben für Kreis, Ellipse, Rechteck, Quadrat, Raute und Dreieck. Der globale Füllungszwang wird nicht mehr angewendet. |
| Farb-/Füllungsvorgaben gingen im allgemeinen Suchprogramm verloren. | Der gemeinsame Szenenvertrag überträgt die Vorgaben an Projektion und Auswahl. Bekannte Vorgaben werden auch bei partiellen Geometrieprüfungen kontrolliert. |
| Ungefüllte und gefüllte Objekte derselben Art konnten unabhängig von ihrer Lage zugeordnet werden. | Eine konsistente injektive Zuordnung prüft Farbe/Füllung und Geometrie zusammen, ohne SVG-IDs oder Zeichenreihenfolge zu vertrauen. Mehrdeutige Referenzen und widersprüchliche Vorgaben bleiben Fehler. |
| Gleiche Rechtecke wurden als `rect`, `polygon` und `path` unterschiedlich geprüft. | Kontur-/Verlaufsprüfungen verwenden denselben nativen Geometrieparser. Effektive Deckkraft einschliesslich Elterntransparenz wird berücksichtigt. |
| Bekannter Randkontakt wurde nur als Ablehnungskriterium geprüft, nicht in Suchvorschlägen hergestellt. | Eingeschriebene native Dreiecke werden um ihren Umkreismittelpunkt auf den Elternkreis skaliert. Alle drei Ecken liegen auf dessen Rand. |
| „Ecke nach oben“ gelangte nicht als verbindliche Spitzenrichtung in den allgemeinen Suchraum. | Die kanonische Spitzenrichtung wird übernommen, projiziert und unabhängig geprüft; widersprüchliche oder mehrdeutige Richtungsangaben werden ausgewiesen. |
| Eine erkannte Berührung konnte andere unbekannte Berührungen pauschal verdecken. | Nur die belegten Quelltextstellen werden als übersetzt verbucht; andere Kontaktangaben bleiben offen. „Alle Ecken“ wird ebenfalls erkannt. |

Für den Kreisrand bleiben Strichbreite und sämtliche RGB-Kanäle frei. Weisse
Dreiecksseiten sind eine Vorgabe am Dreieck; sie sperren die Kreisparameter nicht.
Bereits geladene Python-Prozesse übernehmen geänderte Module nicht zuverlässig.
Die Anwendung muss vor der erneuten Prüfung neu gestartet werden; laufende
Benutzerprozesse wurden nicht angehalten oder verändert.

## Prüfstand

Neue Regressionstests: `tests/test_shared_primitive_paint.py`, parametrisiert
über die sechs geschlossenen Grundformen, verschiedene Formulierungen,
SVG-Darstellungen, Transparenz, Zuordnung, vier Spitzenrichtungen und freie
Kreisrandparameter. Es werden keine Renderer oder Konvertierungsworker für
diese neuen Fälle benötigt.

Nur diese neu hinzugefügte Datei steht in Stufe `new` von
`tools/manual_test_plan.json`. Die zuvor hinzugefügten Kreis-Dreieck-Tests sind
für diese Folgeaufgabe bestehende Tests und laufen in `rest`.

Ausgeführt wurden ausschliesslich statische Syntax- und Diff-Prüfungen.
Keine Tests, Testkonvertierungen, Benchmarks oder CI-Läufe gestartet.
Ausstehend: Benutzer startet `run_tests_new.bat`, danach bei Grün
`run_tests_rest.bat`; anschliessend erneute Konvertierung und Sichtprüfung.
In der gelesenen Testhistorie fanden sich keine fehlgeschlagenen Einträge der
betroffenen Testmodule. Es wurde keine Historie bereinigt.

Der unterstützte Sprachumfang bleibt begrenzt. Diese Änderung garantiert keine
korrekte Interpretation beliebiger Freitexte. Sie vereinheitlicht die oben
genannten Regeln; der tatsächliche Konvertierungserfolg ist noch nicht geprüft.
