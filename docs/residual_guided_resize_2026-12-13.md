# Bildrestfehler für örtliche Grössenänderungen nutzen

Branch `codex/residual-guided-assembly-resize`, Änderungen uncommittet.

## Warum das Quadrat stehen bleibt

Der zuletzt gespeicherte Auftrag für `AC0203_M_sia.jpg`,
`f765889f506d43e4b7dd69cb73c85643`, wurde vom Benutzer als gelungen bestätigt.
Sein `output/refined.json` enthält 658 Bewertungen, 721 lokale und 178 freie
Vorlagenvorschläge; Ende `time_limit`. Die Operatoren melden aber
`coordinate=0`, `anchored_resize=0`. 194 Vorschläge scheiterten an der
Vorlagentopologie, 27 an inkonsistenten Konstruktionsbeziehungen.

Die Vorlagenroute hat eine eigene lokale Suche. Sie überspringt die
Parameteroperatoren der freien Suche und verwendet native SVG-Änderungen.
Der Baugruppenoperator wählt dabei die grösste geschlossene Form und ihre
nachfolgenden Geschwister. Eine lokale Anpassung des kleineren unteren
Quadrats mit beiden Diagonalen und nur dem unteren Griffende fehlt.
Unabhängige Änderungen einzelner Koordinaten verletzen leicht die Kontakte.
Das ist eine belegte Lücke im Vorschlagsangebot, kein Beweis, dass eine
konkrete kleinere Quadratversion bereits alle Rastergates bestehen würde.
Aus dem kleinen eingeblendeten Diff wird keine exakte Zielgrösse behauptet.

## Allgemeine Ergänzung

Die Suche verwendet bereits Pixelverluste, räumliche Gewichtung und regionale
Geometriefehler. Die neuen Vorschläge verwenden zusätzlich den signierten
RGB-Restfehler `Original minus gerendertes Ergebnis` zur Vorhersage einer
örtlichen Grössenrichtung. Bildgradienten liefern die lineare Näherung eines
gleichmässigen Skalierungsschritts. Jeder Vorschlag bleibt auf maximal acht
Prozent und eine Pixelbreite Grössenänderung begrenzt. Gleiches Raster oder
fehlende Bildgradienten ergeben keinen Vorschlag. Die Farbcodierung der
Diff-Anzeige wird nicht als neue Messgrundlage zurückgelesen.

Die native SVG bleibt erhalten: Eine geschlossene Form, ihre innenliegenden
Striche und enthaltene Schrift werden gemeinsam transformiert. Bei einem
geraden SVG-Liniensegment auf der Kontur wird nur das angeschlossene Ende
mitgeführt. Die entfernte Verbindung bleibt unverändert. Native Gradienten,
auch `userSpaceOnUse`, bleiben erhalten; es entstehen keine eingebetteten
Rasterbilder. Die Berechnung erfolgt in angezeigten Koordinaten und wird
in die jeweiligen geerbten SVG-Transformationen zurückgerechnet.

Der Operator erhält einen begrenzten Platz in der lokalen Suche mit und
ohne Vorlage. Er verwendet das bereits gemessene Raster des jeweiligen
besten Stands und benötigt für die Richtungsschätzung kein zusätzliches
Rendering. Der vorgeschlagene SVG-Kandidat wird anschliessend normal gerendert
und bewertet. Beschreibungsinventar, bekannte Geometrie, Topologie,
Parallelbeziehungen, bestehende Rangfolge und unabhängige Renderer bleiben
verbindlich. Die Zähler `residual_resize` und
`residual_resize_improvements` zeigen Versuche und übernommene Verbesserungen.
Keine Bildnamen, Katalog-IDs oder festen Objektkoordinaten steuern die Routine.

Die Näherung ist lokal und kann durch JPEG-Rauschen, andere überlappende
Objekte oder Farbfehler eine falsche Richtung vorschlagen. Deshalb ist sie
ein weiterer Vorschlagsoperator, keine automatische Übernahme. Andere
Suchoperatoren und Budgetgrenzen bleiben aktiv. Nicht als einfache
SVG-Linie vorliegende externe Verbinder werden nicht geraten; unzulässige
Änderungen bleiben an den normalen Gates hängen. Es wird nur gleichmässig
skaliert, damit ein Quadrat nicht zu einem Rechteck wird.

## Ausstehende Prüfung

Neue vorbereitete Fälle in `tests/test_residual_resize.py`: Richtung und
Begrenzung bei einem zu grossen Motiv, unverändertes/flaches Raster,
Quadrat mit beiden Diagonalen und Griffende unter Rotation/Skalierung sowie
Erhalt nativer Gradienten. Nur diese neue Datei steht in Stufe `new`;
vorherige neue Fälle gehören für diesen Auftrag zu `rest`.

Keine Tests, Testkonvertierungen, Renderer, Benchmarks oder CI gestartet.
Python-AST, JSON und Diff wurden statisch geprüft. Ausstehend:
`run_tests_new.bat`, bei Grün `run_tests_rest.bat`, danach Webserver neu
starten und den realen Vorlagenlauf bei gleichem Budget beurteilen.
Die bestätigte Nutzer-SVG wurde nicht verändert. Ein kleineres Quadrat
oder ein allgemeiner Qualitätsgewinn im echten Lauf ist noch nicht belegt.
