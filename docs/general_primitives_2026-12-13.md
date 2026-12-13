# Kreis, Linie und Text als allgemeine Bausteine

Branch: `codex/general-circle-line-text`. Änderungen bleiben uncommittet.

## Aufbau

`imageCompositeConverterPrimitiveAssembly.py` verarbeitet das gemeinsame
Szenenprogramm. Es enthält keine Katalognummern, Dateinamen oder Erkennung einer
vollständigen Motivbeschreibung. Separate Beobachter messen Kreise, gerade
Linien und den Kontrastbereich einer bereits bekannten Zeichenkette.
Linien werden nach dem Vermessen der Flächen aus den übrigen Bildpixeln
vorgeschlagen. Kreisvorschläge verwenden robuste Kreisbögen; Konturen werden
nicht als SVG-Pfade exportiert.

Der Beschreibungscompiler expandiert „Kelle“ zu Kreis und angesetzter Linie.
Die Aussage „Die Linie setzt rechts/links/oben/unten am Kreisrand an“ erzeugt
dieselbe Anschlussbeziehung. „Im Inneren des Kreises ist … geschrieben“ erzeugt
eine Innenbeziehung auch dann, wenn zusätzliche Farbangaben den minimalen
Szenenparser ausschliessen. Mehrdeutige Eltern werden als ungelöst markiert.
Eine rechts platzierte Linie allein wird nicht als Anschluss interpretiert.

Der gemeinsame Renderer erzeugt native SVG-Elemente. Bei bekanntem Text werden
Arial, Times New Roman und Courier New in normaler und fetter Schrift bei
vergleichbarer beobachteter Grösse verglichen. Lage, Breite, Höhe und Farben
werden anschliessend gemeinsam mit der Geometrie angepasst. Anschlüsse folgen
dem aktuellen Kreisrand; der Kreis wird dabei nicht zum Linienvorschlag bewegt.

Die unabhängige Relationsprüfung berücksichtigt tatsächliche Glyphengrenzen,
Textanker, Schriftfamilie, Schriftgewicht und Transformationen. Sie prüft Text
innerhalb des Kreises anhand der transformierten Ecken dieser Grenzen.
Schriftausgabe und Prüfung teilen sich dieselben nativen Fontmetriken.

Der allgemeine Weg steht vor den bisherigen Modellen sowohl im semantischen
Dispatcher als auch im gemeinsamen Szenenregister. Andere bestehende Modelle
bleiben als Alternativen erhalten. Die für AC0849 ergänzte Sonderbehandlung
für rechte Griffe und die vollständige Beschreibung wurde aus `LabeledDisk`
entfernt. Für neue Kombinationen der unterstützten Bausteine ist kein weiteres
Motivmodell erforderlich.

## Kontrollierte Einzelkonvertierung

Nur AC0849_M wurde wie ausdrücklich erlaubt selbst konvertiert. Eingabe und
Beschreibung wurden für den CLI-Lauf in ein isoliertes Verzeichnis kopiert.
Die beiden Katalogbeschreibungen nennen jetzt den ausdrücklichen Anschluss;
die unzutreffende Symmetriebehauptung über die gesamte Form mit Text wurde
nach Bestätigung des Benutzers entfernt.

Der vollständige Lauf unter `artifacts/primitive_assembly_review/cli_final`
meldet `selected model = primitive_assembly`, `state = passed` und
`satisfactory = true`. Er erreichte keinen der alten Motivkonverter.
Der Dateizugriffsschutz blockierte keine Referenz-SVG-Leseversuche; es wurde
kein Referenz-SVG gelesen. Das erzeugte SVG wurde visuell am Original geprüft.

Die erneute Messung des tatsächlich gespeicherten SVG ergibt:

| Kriterium | Messwert | Grenze |
| --- | ---: | ---: |
| Vordergrund-IoU | 0.920705 | mindestens 0.85 |
| Kantenausrichtung | 0.902117 | mindestens 0.72 |
| Normalisierter MSE | 0.001062 | höchstens 0.01 |
| Vordergrund-MSE | 0.002789 | höchstens 0.04 |

Kreis, Linie und „rH“ bleiben native Vektorelemente. Das SVG enthält keine
eingebetteten Rasterdaten. Das Standardergebnis unter
`artifacts/converted_images/converted_svgs/AC0849_M.svg` wurde aktualisiert.
Vorschau, Szenenprogramm, Qualitätswerte und Laufbelege liegen unter
`artifacts/primitive_assembly_review`.

## Ausstehende Prüfungen und Grenzen

Es wurden keine Tests, Benchmarks oder CI-Läufe gestartet. Python-Syntax und
Diff wurden statisch geprüft. `tests/test_primitive_assembly.py` enthält neue
Regressionstests für einzelne Bausteine, mehrere Kreise, vier Griffrichtungen,
mehrere Zeichenketten, unabhängige Beobachter, native Textgrenzen, kaputte
Beziehungen und Auswahl ohne alte Motivkonverter.

Der manuelle Plan wählt ausschliesslich dieses neue Testmodul für `new` aus.
Die angepassten bestehenden Tests gehören zu `rest`. Der Benutzer startet
`run_tests_new.bat`, bei Grün danach `run_tests_rest.bat`.

Die allgemeine Anpassung arbeitet zunächst mit erkennbaren Kreisbögen,
geraden separierbaren Linien und bekannten Zeichenketten. Verdeckte oder
gekreuzte Linien, beliebige Freitextbeschreibungen und mehrdeutige Zuordnungen
sind damit nicht allgemein gelöst. Nicht unterstützte Inventare und ungelöste
Beziehungen werden nicht durch Weglassen einzelner Objekte akzeptiert.

Während der Arbeit parallel entstandene Änderungen an der freien Suche und
ihrem Versuchsgedächtnis wurden nicht zurückgesetzt.
