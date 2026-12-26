# AC0843_L: Beschreibung und freie Suche

## Befund aus Quellcode und vorhandenen Dateien

Die aktuelle Beschreibung nennt einen Kreis mit Text und eine von oben
berührende Linie auf der Kreisachse. Der bisherige Übersetzer erkennt nur engere
Formulierungen wie „Die Linie setzt oben am Kreisrand an“. Die aktuelle relative
Formulierung bleibt als `uncompiled_relations:symmetry,contact` offen. Auch der
Schreibfehler „Symmetriechase“ ist darin enthalten. Der Hinweis im Screenshot
entspricht dieser Übersetzungslücke; bessere Pixelwerte allein beheben sie nicht.

Bei nativen SVGs gibt der breite Suchoperator bisher nach einer Transformation
der gesamten Zeichnung sofort zurück. Die darunter vorhandene breite Änderung
einzelner Parameter ist dadurch unerreichbar. Solche Vorschläge korrigieren Lage
und Gesamtmassstab, aber keine inneren Proportionen. SVG-Gruppen verhindern die
Parameterbearbeitung selbst nicht: Die Parametersammlung durchläuft alle Kinder.

## Änderungen

- Allgemeine Übersetzung der gerichteten Kreisberührung entlang einer Kreisachse
  für oben, unten, links und rechts, einschliesslich der vorliegenden Schreibweise.
  Mehrdeutige Objektzahlen und verneinte Formulierungen bleiben unübersetzt.
  Die Kreisachse fordert keine Spiegelung der Beschriftung.
- Breite native Vorschläge wählen zusätzlich mit gleicher Wahrscheinlichkeit
  Änderungen mehrerer Elementparameter innerhalb vorhandener Gruppen. Die
  bisherigen gemeinsamen Transformationen bleiben verfügbar. Ein erkannter
  Zeichenflächenhintergrund wird bei Parameteränderungen ausgespart.
- Fortschrittsmeldungen unmittelbar vor und nach dem Aufbau der anfänglichen
  Geometrievorschläge. Dies liefert ein früheres Lebenszeichen; es belegt keine
  Verkürzung der Rechenzeit und garantiert keine laufende Ausgabe innerhalb
  eines einzelnen aufwendigen Arbeitsschritts.

Die bestehenden Annahmeprüfungen bleiben massgeblich. Grössere Vorschläge sind
keine Zusage einer grösseren oder besseren übernommenen Änderung.

## Ausstehende Prüfung

Keine Tests, Konvertierungen oder Benchmarks ausgeführt. Die neuen Regressionen
stehen allein in Stufe `new` des manuellen Testplans. Bestehende Tests verbleiben
in `rest`. Zuerst `run_tests_new.bat`, bei Grün `run_tests_rest.bat` ausführen.
Anschliessend AC0843_L in der Oberfläche erneut prüfen, besonders die
Beschreibungsprüfung, die ersten Fortschrittsmeldungen und Änderungen an Kreis,
Linie und Schrift. Die Ursache und Dauer des gemeldeten Stillstands sind ohne
erneuten Lauf noch nicht abschliessend geklärt.
