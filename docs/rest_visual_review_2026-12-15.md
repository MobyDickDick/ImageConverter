# Vollständige Restprüfung und frische Konvertierungen

Die Ausführung der Tests und der Beispielkonvertierungen wurde ausdrücklich
vom Benutzer freigegeben. Arbeitsbranch: `codex/complete-rest-visual-review`.
Änderungen bleiben uncommittet. Die bereits vorhandene Änderung an
`artifacts/converted_images/converted_svgs/AC0204_1.svg` gehört nicht zu dieser Aufgabe.

## Gefundene und korrigierte Fehler

Die aktuelle Beschreibung von AC0203 nennt einen Kreis, zwei den Rand
berührende Linien, ihre Annäherungsrichtung und eine Symmetrieachse. Diese
vollständige Konstruktion wurde bisher nicht als Kontaktvertrag übersetzt.
Der Parser unterstützt sie jetzt unabhängig von Dateinamen, für beide
Symmetrieachsen und die vier passenden Annäherungsrichtungen. Zusätzliche
Objekte, verneinte Kontakte und widersprüchliche Richtungen werden nicht
als vollständig übersetzte Konstruktion akzeptiert.

Ein ungültiger Nachbarvorschlag konnte ausserdem im Vorlagenpfad eine
ungefangene Beschreibungsprüfung auslösen und die Konvertierung abbrechen.
Er wird jetzt verworfen; der letzte gültige Entwurf bleibt erhalten.

## Visuelle Kontrolle

Die Konvertierungen verwenden die aktuelle Katalogbeschreibung, Seed 0 und
jeweils 60 Sekunden im regulären Vorlagenworker `src.imageConverterSample`.
Die bestehenden Vorlagen und veröffentlichten Ergebnisse wurden nicht
überschrieben. Arbeitsdaten: `.tmp/visual-review-20261215/`.

| Quelle und Ausgangspunkt | Ergebnis | Pixelfehler vorher / nachher |
| --- | --- | --- |
| AC0202_L.jpg, passende Kreisvorlage AC0202_L.svg | Bestanden, keine Beschreibungsfehler | 0.001414 / 0.001287 |
| AC0202_L.jpg, daraus konstruierter gleichseitiger Start | Bestanden, keine Beschreibungsfehler | 0.005296 / 0.001425 |
| AC0203.jpg, AC0203.svg | Bestanden, keine Beschreibungsfehler | 0.014592 / 0.000329 |

Die Gegenüberstellung wurde mit dem regulären Renderweg der Anwendung
erstellt und visuell gelesen. Beide Dreieckskonturen bleiben vollständig,
die Verbindung zum Kreis sichtbar und der Kreis rund. Beim bewusst
gleichseitigen Start ändern sich die Seitenlängen von jeweils etwa 26.046
auf 24.849 / 21.998 / 24.849 Bildkoordinaten: zwei gleich lange Schenkel,
eine unabhängig angepasste Basis. AC0203 behält beide vollständigen schrägen
Innenlinien mit Randkontakt und vertikaler Symmetrie.

Eine direkte PyMuPDF-Kontrollabbildung ohne die vorhandenen Renderadapter
liess zunächst Polygonabschlusskanten aus. Der reguläre Renderweg schliesst
diese Kanten bereits korrekt; daraus entstand keine zusätzliche Codeänderung.
Die ähnlich benannte Vorlage AC0202_L_sia.svg enthält rechts ein Quadrat
und wurde bei der anfänglichen Zuordnung korrekt als unpassend abgewiesen.

Kontrollbilder:

- `.tmp/visual-review-20261215/comparison.png`
- `.tmp/visual-review-20261215/equilateral-comparison.png`

## Teststand

Die zehn neuen Regressionstests in
`tests/test_converging_circle_line_contract.py` sind bestanden.
Frühere neue Tests gehören in dieser Aufgabe wieder zu `rest`.
Der erste Restlauf wurde für die vorstehende Fehlerkorrektur unterbrochen;
anschliessend wurde die vollständige Reststufe neu gestartet.
Das endgültige Ergebnis wird nach Abschluss des Laufs ergänzt.
