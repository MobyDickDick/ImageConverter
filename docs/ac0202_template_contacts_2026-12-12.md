# AC0202: verbundene Vorlage darf nicht auseinanderfallen

Der gemeldete gespeicherte Auftrag ist `bbb28e5b0ff149bd9cefb8f550a12dca`,
Dateiname `AC0202_M_sia.jpg`, 40×30 Pixel. Seine Vorlage ist zusammenhängend;
die Ausgabe löst die Dreiecke voneinander und vom Griff. Die Beschreibung bleibt
mit `uncompiled_relations:symmetry` offen. Die gespeicherten Messungen zeigen
bessere globale Pixelwerte für den entstellten Entwurf; diese Werte beweisen
also nicht den Erhalt der Baugruppe. Der Auftrag wurde nachträglich manuell als
gelungen markiert, bezogen auf die Vorlage, nicht als automatische Abnahme.

## Allgemeine Korrektur

Die bisherige Sicherung verglich Bildwerte und beschriebene Vorgaben. Sie sicherte
noch nicht die tatsächlichen Verbindungen der Vorlage, wenn die Sprache offen
blieb. Zusätzlich konnte im direkten Vorlagenweg eine offene Beschreibungsprüfung
die strenge Bilduntergrenze umgehen. Diese Ausnahme entfällt.

Eine neue native Geometrieprüfung erfasst die Kontakte zwischen den sichtbaren
Grundformen der Originalvorlage. Sie berücksichtigt viewBox, Gruppenbewegungen,
Rotationen und Strichbreiten. Eine Zuordnung nach kompatiblen Formtypen erhält
alle ursprünglichen Kontakte; Namen und SVG-IDs spielen keine Rolle. Gemeinsame
Bewegungen und Grössenänderungen sind weiterhin zulässig. Die freie Suche darf
neue Vorschläge erzeugen, darf aber keine auseinandergefallene Baugruppe als
Verbesserung übernehmen. Suchauswahl, Vorschau, Download, Endauswahl und das
Einsammeln älterer Workerberichte prüfen diese Bedingung. Ein zurückgewiesener
Workerstand fällt auf die ursprüngliche Vorlage zurück und bleibt als Warnung
sichtbar. Nicht unterstützte native Geometrie bleibt bei den bisherigen Inventar-
und Bildprüfungen; die Kontaktprüfung beansprucht keine vollständige Unterstützung
beliebiger SVG-Pfade. Der begrenzte Zuordnungsalgorithmus verwirft nicht eindeutig
nachweisbare Übernahmen konservativ.

Die Schreibvarianten `horiziontal`, `gleichsschenklig`, `quardratisch` und
`brerühren` werden ausserhalb zitierter Beschriftungen normalisiert. Bei
geometrischen Belegen bleiben ursprünglicher Text und Offsets erhalten; nur
Attributdeutung und Achsenerkennung verwenden die korrigierten Begriffe.
Pluralangaben wie «Die gleichschenkligen Dreiecke sind symmetrisch bezüglich
einer vertikalen Symmetrieachse» werden an die Dreiecksgruppe gebunden.

## Prüfung noch offen

Keine Tests, Konvertierungen, Renderprüfungen, Benchmarks oder CI ausgeführt.
Die einmalige Testfreigabe aus der vorigen Aufgabe wird nicht auf diese neue
Aufgabe ausgeweitet. Python-Syntax und Änderungen werden statisch geprüft.

`tests/test_template_contacts.py` ist unter `new` vorbereitet: gemeinsame
Transformationen, geänderte IDs/Reihenfolge, gelöster Griff, getrennte Dreiecke,
die gemeldete Vorlage/Ausgabe als eingefrorene SVGs, Schreibvarianten und die
Auslieferungsgrenzen einschliesslich alter Workerberichte. Bestehende Prüfungen
für AC0204, Symmetrie, Vorlagenhistorie und GUI bleiben im manuellen Plan.

Zuerst `run_tests.bat new`, bei Grün `run_tests.bat rest`. Pro Test fünf Minuten
inklusive Setup/Teardown; blockierte Prüfungen protokollieren und fortfahren.
Keine erweiterten Archiv-/Plan-B-Läufe anhängen. Danach Webserver neu starten
und denselben Vorlagenlauf manuell beurteilen. Kein Erfolg am echten Lauf ist
bereits behauptet. Alle Änderungen bleiben uncommittet. Die vor Aufgabenbeginn
vorhandenen Anwenderänderungen an AC0100_L und AC0204_S bleiben erhalten.
