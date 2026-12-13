# KATALOG-05: gespeicherte Rasterfehler und nächste Fehlerstufe

Stand: 13.12.2026. Diagnose vorbereitet, Paketabnahme offen. Branch:
`codex/katalog-05-rasterdiagnose`. Keine Tests, Konvertierungen, Benchmarks
oder CI gestartet. Ausschliesslich vorhandene Berichte und native SVGs gelesen.

## Belege und Ergebnis

Quelle: `.tmp/diagnostics-40/20261213-105021-a4aaca29`.
[Hashgeprüfte Einzelwerte](katalog_05_raster_evidence/review.json) enthalten
Start-/Exportidentitäten, beide gespeicherten Rendererbewertungen und Grenzen.
Die sieben tatsächlichen Exporte sind daneben unverändert gesichert. Die
Originale und Startvorlagen bleiben unter `diagnostics_40_2026-12-13` erhalten.
Die Diagnose betrifft den damaligen Runtime-/Quellenstand, nicht eine neue
Messung nach KATALOG-02–04.

| Fall | Export IoU MuPDF / librsvg | Erste belegte Fehlerstufe und nächster Schritt |
|---|---|---|
| AC0100_L | 0,86094 / 0,77424 | Renderer-Gate-Konflikt bei bytegleichem Start und Export. Beide MSE- und Kantengates bestehen. Transformierter Verlauf, überlagerte Rahmen und schmaler Diagonalpfad sind vorhanden; welcher Teil die Differenz verursacht, ist offen. Zuerst unveränderten Kandidaten regional vergleichen, danach genau eine Darstellung isolieren. |
| AC0881_M | 0,89785 / 0,81622 | Ebenfalls nur librsvg-IoU verletzt. Exporthash geändert, IoU beider Renderer aber exakt unverändert. Kreis, Anschluss und Arial-Beschriftung sind getrennte Elemente. Zuerst Glyphenregion und Kreis-/Anschlussregion getrennt vergleichen; Schriftabweichung ist eine Hypothese, kein bewiesener Fontfehler. |
| SE0024 | 0,73427 / 0,76812 | Beide IoU-Gates verletzt. Original zeigt Quadrat mit rechtem horizontalem Anschluss, Export enthält nur Quadrat und Hintergrund. Workertext lautet „Wie BackBottom: hellgraues Quadrat. … identisch zur Referenz“. Damit liegt vor Feinskalierung eine Quellen-/Inventarlücke vor, obwohl der Export keinen Beschreibungskonflikt meldet. Beschreibung des Anschlusses fachlich bestätigen und über KATALOG-02/03 behandeln. |
| AC0838_L | 0,47556 / 0,47736 | Beide Renderer verletzen alle vier Rastergates. Original zeigt Kreis unten und Griff nach oben; Export enthält einen sehr kurzen rechten Anschluss und mehrfach verschachtelte Dreh-/Skalierungsgruppen um Kreis und VOC. Der Workertext verlangt bereits gegenüberliegende Drehlage und erkennbaren Griff. Zuerst effektive Griffendpunkte und Kontakt nach allen Transformationen gegen das Original prüfen; weitere Farboptimierung löst die belegte Anordnungslücke nicht. |
| DLG0002 | 0,99587 / 0,97494 | Ausschliesslich Kantengate verletzt: 0,41860 / 0,40197 bei Grenze 0,72. Sehr kleine MSE (0,0000358 / 0,0000455) ist kein vollständiger Pass. Breites Verlaufsrechteck mit Rahmen nahe dem Viewportrand und mehreren fast kompensierenden Transformationen. Zuerst vier Randstreifen und Innenverlauf getrennt prüfen; weder Kantenmetrikfehler noch falsche Rahmenlage sind bislang isoliert bewiesen. |
| DLG0030 | 0,73333 / 0,73333 | Beide IoU-Gates verletzt; Kantengates mit 0,99601 / 0,98712 bestanden. Export enthält ein leicht gedrehtes, transformiertes Quadrat mit dunklem Rand und hellem Inneren. Original zeigt kleines zentriertes Quadrat. Zuerst Seiten-/Strichbreite und Innenkontrast getrennt untersuchen; aus hohem Kantenwert folgt keine richtige Fläche. |
| AR0081 | 0,19643 / 0,19640 | Export besteht ausschliesslich aus Hintergrund und M-Text. Original zeigt zusätzlich Kreis, Griff und zwei Ventildreiecke unten. `compilation.json` belegt unverändert „Wie AR0061, mit Text M“, als vollständiges Inventar nur ein Textobjekt. Erste Fehlerstufe ist der unaufgelöste Verweis, nicht Rasterfeinsuche. KATALOG-02-Auflösung mit aktuellem Quellenstand manuell abnehmen, danach Inventar erneut prüfen. |

## Gemeinsame Ursachen und Implementierungsentscheidung

Zwei Fälle haben einen Renderer-Gate-Konflikt; das beweist keinen gemeinsamen
Rendererdefekt. Zwei Fälle besitzen belegte fehlende Geometrie bei unzureichendem
historischem Textinventar (SE0024, AR0081). AC0838 besitzt einen Anordnungsbefund;
DLG0002 und DLG0030 unterschiedliche Restgates. Es gibt daher noch keine belegte
gemeinsame Rasterursache, deren Runtimekorrektur seriös umgesetzt werden könnte.
Die vorhandene Verweisauflösung aus KATALOG-02 wird nicht nochmals implementiert.
Keine Objektzahl, Rastergrenze oder Suchzeit wurde geändert.

Die gespeicherten Berichte enthalten Gesamtbildwerte, aber keine Rasterbilder
beider Renderer, regionalen Masken, isolierten Änderungsarme oder lückenlose
Kandidatenrangfolge mit unabhängigen Messungen. Deshalb bleiben regionale
Ursache, Rangfolgeverlust, einzelne abgelehnte Vorschläge und Übertragung auf
einen zweiten Fall offen. Übernommene native Grössenänderungen beweisen deren
Erreichbarkeit, jedoch keine Fehlerbehebung. Ein neuer Fitter ist nicht begründet.

Der nächste begründete Runtime-Schritt ist erst nach der manuellen
Quellen-/Inventarprüfung von SE0024 und AR0081 sowie der isolierten regionalen
Messung möglich. AC0100 und AC0881 sollen dabei denselben unveränderten Export
in beiden Renderern verwenden; erst danach eine einzelne Darstellungsänderung.
Alle Vergleiche bleiben beim bisherigen Budget und den bisherigen Grenzen.
Die drei bekannten Pässe AC0521_L, GE9001_2M und z_200 bleiben Verlustkontrollen.
Zusätzliche reale Pässe und Nutzenabnahme werden hier nicht behauptet.

## Vorbereitete Prüfung

`tools/review_saved_raster_evidence.py` liest ausschliesslich vorhandene
`quality-comparison.json` und prüft die SVG-Bytes gegen den gespeicherten Hash.
Fehlende/geänderte Dateien und fehlende Renderer bleiben ungeprüft; Startvorlage
und Export werden getrennt geführt. Renderer-Gate-Konflikt und gemeinsame
Ablehnung sind Befundgruppen, keine automatischen Ursachenzuschreibungen.
Das Werkzeug importiert keine Renderer und startet keine Unterprozesse.

Nur das neue Modul `tests/test_saved_raster_evidence.py` steht in `new`.
Die bisherige Auswahl `tests/test_interior_circle_label.py` gehört zu `rest`.
Benutzer startet `run_tests_new.bat`, bei Grün `run_tests_rest.bat` (Alias
`run_test_rest.bat`). Fünf Minuten pro Test einschliesslich Setup/Teardown,
Blockaden protokollieren und übrige Tests fortsetzen. Keine zusätzlichen
Plan-B-/Archivläufe. Testausführung, regionale Rendererprüfung, Quellenfreigabe,
Runtimekorrektur und reale Nutzenabnahme bleiben offen. Änderungen uncommittet.
