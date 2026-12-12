# AC0153_L.svg: Fehler beim Laden als Vorlage

Gemeldet: «Sample konnte nicht geladen werden: not well-formed (invalid token):
line 25, column 533». Untersuchte Datei: `artifacts/samples/AC0153_L.svg`,
5875 Bytes. Sie ist als XML lesbar und enthält reguläre SVG-Formen sowie lokale
Farbverlaufsverweise. Die beiden jüngsten AC0153_L-Aufträge enthalten noch keine
angehängte Vorlage.

## Ursache und Korrektur

`prepare_sample` übernimmt CSS über `inline_simple_svg_styles` und liest dessen
Ausgabe anschliessend erneut als XML ein. Der Stilhelfer schrieb bislang jede
CSS-Eigenschaft als XML-Attribut zurück. Die betroffene SVG enthält in den
Pfaden `path2-7-1` und `text7` die Inkscape-Eigenschaften `-inkscape-stroke` und
`-inkscape-font-specification`. CSS erlaubt diese Namen; XML-Attributnamen dürfen
nicht mit einem Bindestrich beginnen. Die Serialisierung erzeugte dadurch
ungültiges XML, das beim erneuten Einlesen genau zur gemeldeten Fehlerart führt.
Die Zeilenangabe bezieht sich auf die intern serialisierte Fassung, nicht auf
einen Defekt der Originaldatei.

Der Stilhelfer behält CSS-Eigenschaften mit solchen Namen jetzt im `style`-
Attribut. Ihre Kaskadenpriorität einschliesslich `!important` bleibt erhalten.
Normale Farb-, Schrift- und Konturangaben werden weiterhin als SVG-Attribute
übernommen. Ereignis- und Ressourcenbezeichnungen werden ebenfalls nicht aus
CSS zu XML-Attributen befördert. Die eigentliche SVG-Datei bleibt unverändert;
die Korrektur gilt allgemein für entsprechende Inkscape- und CSS-Eigenschaften.

## Noch ausstehende Prüfung

Keine Tests, Konvertierungen oder Renderprüfungen ausgeführt. Die Originaldatei
wurde strukturell gelesen; Python-Syntax und JSON-Testplan werden statisch geprüft.
Eine unveränderte Kopie der SVG liegt als Regression unter
`tests/fixtures/sample_import/inkscape_vendor_properties.svg`.

Stufe `new` enthält die Regression für diese Datei, CSS-Eigenschaften aus
Stylesheets, `!important` sowie die Abgrenzung zu aktiven XML-Attributen. Bestehende
Prüfungen für normale Stile und Farbverlaufsverweise bleiben zugeordnet.
Zuerst `run_tests.bat new`, bei Grün `run_tests.bat rest` starten. Je Test fünf
Minuten inklusive Setup/Teardown; Blockaden protokollieren und übrige Tests
fortsetzen. Keine erweiterten Archiv-/Plan-B-Läufe anhängen.

Danach Webserver neu starten und AC0153_L.svg erneut als Vorlage wählen.
Die Änderungen bleiben uncommittet auf `codex/diagnose-ac0153-template-loading`.
Die bereits vorhandenen Änderungen aus der AC0202-Aufgabe und die Änderungen an
Anwender-SVGs wurden erhalten.
