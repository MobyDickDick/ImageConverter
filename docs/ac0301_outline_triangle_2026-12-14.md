# AC0301_1M_sia: verlorene Dreieckskontur

## Befund aus Quelldateien (kein Konvertierungslauf)

Das bereits vorhandene Ergebnis enthält einen Kreis und ein Dreieck mit den
Punkten `20.98983,16.00114 11.26358,14.64252 30.71607,14.64252`.
Das Dreieck ist auf einen flachen Streifen zusammengeschrumpft; seine Füllung
ist rosa und seine Kontur rot statt weiss. Der Fehler ist somit in der
SVG-Geometrie gespeichert und kein reiner Vorschaufehler.

Die aktuelle Katalogbeschreibung beginnt mit „Kresi“ und verlangt ein
„Dreieck mit weissem Rand ohne Hintergrund mit einer Ecke nach oben“.
Die Normalisierung kannte diese Schreibweise und Füllungsformulierung nicht.
„Im Kreis eingeschrieben“ erzeugte allein noch keine Bindung der Ecken an
den Kreisrand. Die gezielte lokale Kreis-Dreieck-Verfeinerung akzeptierte
zudem nur neutrale Farben und übersprang rote Vorlagen. Ohne Laufprotokoll
lässt sich die genaue Abfolge des damaligen Optimierungslaufs nicht belegen.

## Korrektur

- Begrenzte Normalisierung der gemeldeten Formulierungen; zitierte Texte bleiben erhalten.
- „Im Kreis eingeschrieben ist ein Dreieck“ erzeugt die vorhandene geometrische Randkontaktprüfung.
- Die ungefüllte weisse Dreieckskontur wird als objektbezogene Farbvorgabe geprüft
  und in primitiven Suchvorschlägen erhalten. Die Kreisfüllung bleibt unabhängig.
- Die lokale Verfeinerung parametrisiert RGB-Farben statt ausschliesslich Grautöne.

Die Änderung enthält keine Dateinamenabfrage und kein fest eingebautes Ersatz-SVG.
Vorhandene Nutzeränderungen an Katalog und Ergebnisdateien wurden nicht überschrieben.

## Ausstehende Prüfung

Keine Tests, Konvertierungen, Benchmarks oder CI-Läufe gestartet.
Neue Fälle stehen funktionsgenau in `tools/manual_test_plan.json`.
Zuerst `run_tests_new.bat`, bei Grün `run_tests_rest.bat` durch den Benutzer.
Anschliessend bleibt die erneute Konvertierung und Sichtprüfung von
AC0301_1M_sia.jpg erforderlich. Die vorhandene SVG ist weiterhin das fehlerhafte
Ausgangsartefakt. In der Testhistorie bestehen keine passenden fehlgeschlagenen
Einträge für die hier bearbeiteten Kreis-Dreieck-/Farbtests; nichts bereinigt.
