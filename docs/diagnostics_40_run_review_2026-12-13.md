# Prüfung des ausgeführten 40-Bilder-Laufs

Quelle: `.tmp/diagnostics-40/20261213-105021-a4aaca29`. Auswertung ausschliesslich vorhandener Berichte; keine Tests oder Konvertierungen gestartet.

## Ergebnis

40/40 Diagnosemessungen sind technisch abgeschlossen, 3/40 Exporte bestehen die gespeicherten MuPDF-/librsvg- und Runtime-Beschreibungsprüfungen. 37/40 scheitern. Erfolgreich sind AC0521_L.jpg, GE9001_2M.jpg und z_200.jpg. Das ist keine unabhängige vollständige Fachinventar- oder Freitextabnahme und keine neue Gesamtkatalogquote. Es wurde nichts in den Produktivkatalog übernommen.

Bei 30/40 Exporten meldet mindestens ein Renderer zusätzlich description_mismatch. Häufige konkrete Gründe sind missing_described_object_inventory, falsche Objektzahlen und unaufgelöste Beziehungen. Ein Prüfkonflikt beweist noch nicht, ob Text, Parser, SVG oder Prüfer falsch ist. Die aktuellen Detailfehler stehen je Bild unten.

## Belegte Wirkung und Grenzen der Vorlagenreparaturen

Der allgemeine native Grössenoperator wurde in acht gespeicherten Vorlagenfortsetzungen eingesetzt; sieben melden übernommene Verbesserungen. AC0100_L weist beispielsweise 341 native_resize-Versuche und fünf Übernahmen aus, AC0202_M_sia 195 und zehn. Die Funktion wird also tatsächlich erreicht. Numerische Verbesserungen ergeben aber noch keinen vollständigen Erfolg.

AC0100_L: MuPDF-Vordergrund-IoU 0,86094, librsvg 0,77424. AC0881_M: MuPDF 0,89785, librsvg 0,81622. Beide verfehlen im unabhängigen Renderer die unveränderte Grenze 0,85, obwohl die GUI Pixelpass meldet. Dies ist keine Grundlage, die Grenze zu lockern.

AC0552_1_L verarbeitet weiterhin den Wiederverweis „Wie AC0551: Wie AC0150 …“ ohne prüfbares Inventar. GE1000_L meldet logical_object_count:square:1:0. AC0202_M_sia hat weiterhin unresolved_triangle_attribute_scope; seine Beschreibung nennt sowohl gleichseitige als auch anders geschriebene gleichschenklige Dreiecke. Diese Eingabe-/Übersetzungsfragen sind vor weiterer Feinsuche zu klären. Beschreibungen wurden hier nicht geändert.

## Korrigierte Berichterstattung

Der bisherige Runner meldete completed und Exitcode 0 auch bei fehlgeschlagener Qualität. completed bedeutet lediglich eine abgeschlossene Messung. Künftig stehen Messstatus und quality_status getrennt in Konsole, JSON und CSV. Erfolg verlangt ausdrücklich Resultate beider Renderer; fehlende oder fehlerhafte Messungen gelten als unverified, fehlender Export als no_export. Eine GUI-Erfolgsmeldung kann den unabhängigen Befund nicht ersetzen.

Batch-Abschlusscodes: 0 = alle Exporte bestehen die vorhandenen Prüfungen; 1 = Messung blockiert/fehlerhaft; 2 = Messungen abgeschlossen, aber mindestens ein Ergebnis besteht nicht. Alte Originalberichte bleiben erhalten. Eine rein lesende Neuauswertung mit separater review.json ist über --review möglich.

Die Runtime und Qualitätsgrenzen wurden nicht geändert. Diese Korrektur verbessert die Aussage des Diagnoseberichts; sie behauptet keinen zusätzlichen Konvertierungserfolg.

## Testnachweise und offene Prüfung

Die jüngsten gefundenen manuellen new-Protokolle gehören anderen Paketen (zuletzt tests/test_server_source_revision.py). Der jüngste rest-Ordner 20261213-102031-46d0776b enthält beim Lesen 1.676 abgeschlossene Einträge (1.647 passed, 29 skipped), aber keine summary.json. Daraus wird keine vollständige Restabnahme abgeleitet. Für tests/test_forty_image_diagnostics.py wurde kein new-Protokoll gefunden. Die vorliegende vollständige Ausführung ist der Diagnose-Batch, nicht eine dokumentierte neue Unit-Testabnahme.

Drei neue vorbereitete Regressionen prüfen die unabhängige Rendererablehnung trotz GUI-Erfolgsmeldung, einen fehlenden zweiten Renderer und einen fehlenden Export. Nur diese neuen Funktionen stehen in new; die bisherigen Tests stehen in rest. Ausstehend: Benutzer startet run_tests_new.bat, bei Grün run_tests_rest.bat. Keine erneute komplette Diagnosekonvertierung ist zur Prüfung der reinen Berichtskorrektur nötig; die vorhandenen Ergebnisse konnten ohne Rendering neu ausgewertet werden.

## Einzelbilanz

| Bild | Qualitätsstatus | Beschreibungsfehler im exportierten Ergebnis |
|---|---|---|
| AC0100_L.jpg | failed | Keiner gemeldet |
| AC0521_L.jpg | passed | Keiner gemeldet |
| AC0536_1L_sia.jpg | failed | missing_described_object_inventory |
| AC0552_1_L.jpg | failed | missing_described_object_inventory |
| AC0722_1_L.jpg | failed | primitive_relation:description_scene:uncompiled_relations:symmetry |
| AC0901_L.jpg | failed | primitive_relation:description_scene:missing_related_objects |
| GE1403_L.jpg | failed | missing_described_object_inventory |
| SE0024.jpg | failed | Keiner gemeldet |
| SE0071.jpg | failed | logical_object_count:circle:1:0 |
| WT_L.jpg | failed | primitive_relation:description_scene:missing_related_objects |
| AC0820_L.jpg | failed | logical_object_count:all:1:2 |
| AC0838_L.jpg | failed | Keiner gemeldet |
| AC0847_L.jpg | failed | missing_described_object_inventory |
| AC0881_M.jpg | failed | Keiner gemeldet |
| AC0914_L.jpg | failed | logical_object_count:rect:1:0 |
| AC0934_L.jpg | failed | primitive_relation:description_scene:missing_related_objects |
| AR0101.jpg | failed | logical_object_count:all:2:3 |
| GE0351.jpg | failed | missing_described_object_inventory |
| SE0103.jpg | failed | missing_described_object_inventory |
| SE0124.jpg | failed | missing_described_object_inventory |
| btn_neutral.jpg | failed | missing_described_object_inventory |
| DLG0002.jpg | failed | Keiner gemeldet |
| DLG0030.jpg | failed | Keiner gemeldet |
| GE0035.jpg | failed | missing_described_object_inventory |
| GE1000_L.jpg | failed | logical_object_count:square:1:0 |
| GE1312_S.jpg | failed | logical_object_count:diagonal:1:0 |
| GE9001_2M.jpg | passed | Keiner gemeldet |
| GE9005_1M.jpg | failed | logical_object_count:square:1:0 |
| RepAus.jpg | failed | missing_described_object_inventory |
| z_200.jpg | passed | Keiner gemeldet |
| AC0202_M_sia.jpg | failed | primitive_relation:description_scene:unresolved_triangle_attribute_scope |
| AC0211_M.jpg | failed | missing_described_object_inventory |
| AC0221_L.jpg | failed | logical_object_count:all:2:5 |
| AC0224_M_sia.jpg | failed | primitive_relation:description_scene:broken_relations |
| AC0242_L.jpg | failed | primitive_relation:description_scene:missing_related_objects |
| AR0021.jpg | failed | logical_object_count:triangle:1:3 |
| AR0041.jpg | failed | logical_object_count:triangle:1:3 |
| AR0044.jpg | failed | missing_described_object_inventory |
| AR0081.jpg | failed | Keiner gemeldet |
| AR0084.jpg | failed | wrong_described_labels |
