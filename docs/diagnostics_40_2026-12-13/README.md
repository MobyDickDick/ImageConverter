# Auswertung der 40 ausgewählten Bilder

Der inzwischen ausgeführte Diagnose-Batch ist separat ausgewertet:
[40 Messungen abgeschlossen, drei Qualitätsprüfungen bestanden](../diagnostics_40_run_review_2026-12-13.md).
Künftige Batch-Abschlusscodes unterscheiden Erfolg (0), Messfehler/Blockade (1)
und abgeschlossene Messungen mit Qualitätsfehlschlägen (2).

Nur gespeicherte Daten gelesen. Keine Konvertierung oder Prüfung gestartet.

Zu den 40 Bildern wurden 759 gespeicherte Aufträge und 454 Entwurfs-/Vorlagenberichte zugeordnet. 28 Bilder besitzen solche Detailberichte; bei zwölf fehlen diese beiden Berichtstypen, jedoch existieren Batch-/Auftragsbelege. Nur bei fünf Bildern ist das ausgewählte Katalog-SVG bytegleich als Ergebnis eines textgleichen GUI-Laufs zugeordnet. Für die übrigen 35 ist seine genaue Entstehung damit nicht nachgewiesen.

Die Auswahl stammt aus dem Katalogsnapshot vom 13.12.2026, nicht aus einer neuen Messung. Je zehn Fälle pro Klasse; reservierte Namen und Byteidentitäten sind ausgeschlossen. Dateistämme dienen nur als Diversitätsmerkmal, nicht als Beweis unabhängiger visueller Familien.

## Befund pro Bild

Die Tabelle beschreibt den jüngsten gespeicherten Auftrag mit identischem Katalogtext. Der dokumentierte Ablehnungsgrund ist belegt; ob Textübersetzung, Kandidat oder Prüfer falsch ist, bleibt ohne unabhängige Gegenprüfung offen. Zeitlimit und Stillstand allein sind keine Ursachen.

| Bild | Klasse | Belegter Befund | Noch fehlend |
|---|---|---|---|
| [AC0100_L.jpg](01-AC0100_L/evidence.json) | panel_marks | Szenenvertrag offen: [{'code': 'unresolved_diagonal_ownership', 'evidence': [[{'start': 36, 'end': 57, 'text': 'dunkelgraue Diagonale'}, {'start': 141, 'end': 154, 'text': 'Die Diagonale'}]]}]; Modellphase: satisfactory, 1365 Renderings, 102.281 s; Vorlagensuche endet mit native_search_accepted; gespeicherter Katalogkandidat verfehlt weiterhin Pixelgates | aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [AC0521_L.jpg](02-AC0521_L/evidence.json) | panel_marks | Vorlagen-/Beschreibungsprüfung: logical_object_count:line:6:64; Neusuche endet mit models_exhausted nach 2 Renderings / 1.828 s (Limit 119.04159879684448 s); Modellphase: models_exhausted, 2 Renderings, 2.032 s | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [AC0536_1L_sia.jpg](03-AC0536_1L_sia/evidence.json) | panel_marks | Gespeicherter Batchstatus: insufficient_description_no_raster_fallback; Modellphase: models_exhausted, 0 Renderings, 2.593 s | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [AC0552_1_L.jpg](04-AC0552_1_L/evidence.json) | panel_marks | Vorlagen-/Beschreibungsprüfung: missing_described_object_inventory; Neusuche endet mit models_exhausted nach 1 Renderings / 3.375 s (Limit 116.75265574455261 s); Modellphase: models_exhausted, 1 Renderings, 3.75 s | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [AC0722_1_L.jpg](05-AC0722_1_L/evidence.json) | panel_marks | Gespeicherter Batchstatus: description_geometry_ir_no_valid_candidate; Modellphase: models_exhausted, 1 Renderings, 4.89 s | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [AC0901_L.jpg](06-AC0901_L/evidence.json) | panel_marks | Vorlagen-/Beschreibungsprüfung: primitive_relation:description_scene:missing_related_objects; Neusuche endet mit models_exhausted nach 2 Renderings / 1.922 s (Limit 238.5312967300415 s); Modellphase: models_exhausted, 2 Renderings, 2.219 s | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [GE1403_L.jpg](07-GE1403_L/evidence.json) | panel_marks | Vorlagen-/Beschreibungsprüfung: missing_described_object_inventory; Neusuche endet mit models_exhausted nach 1 Renderings / 1.703 s (Limit 238.63167023658752 s); Modellphase: models_exhausted, 1 Renderings, 1.938 s | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [SE0024.jpg](08-SE0024/evidence.json) | panel_marks | Modellphase: models_exhausted, 183 Renderings, 11.921 s; GUI verwirft Ausgabe als leer/ausserhalb der Zeichenfläche | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [SE0071.jpg](09-SE0071/evidence.json) | panel_marks | Vorlagen-/Beschreibungsprüfung: logical_object_count:circle:1:0; Neusuche endet mit models_exhausted nach 1 Renderings / 4.343 s (Limit 118.22874999046326 s); Modellphase: models_exhausted, 1 Renderings, 4.812 s | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [WT_L.jpg](10-WT_L/evidence.json) | panel_marks | Vorlagen-/Beschreibungsprüfung: primitive_relation:description_scene:missing_related_objects; Neusuche endet mit models_exhausted nach 2 Renderings / 1.922 s (Limit 238.59677934646606 s); Modellphase: models_exhausted, 2 Renderings, 2.187 s | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [AC0820_L.jpg](11-AC0820_L/evidence.json) | disk_label | Vorlagen-/Beschreibungsprüfung: wrong_described_labels; Neusuche endet mit models_exhausted nach 44 Renderings / 2.046 s (Limit 118.62102150917053 s); Modellphase: models_exhausted, 44 Renderings, 2.343 s | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [AC0838_L.jpg](12-AC0838_L/evidence.json) | disk_label | Vorlagen-/Beschreibungsprüfung: primitive_relation:description_scene:could not convert string to float: '10.8675px'; Neusuche endet mit models_exhausted nach 2 Renderings / 3.812 s (Limit 117.81970715522766 s); Modellphase: models_exhausted, 2 Renderings, 4.172 s | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [AC0847_L.jpg](13-AC0847_L/evidence.json) | disk_label | Vorlagen-/Beschreibungsprüfung: missing_described_object_inventory; Modellphase: models_exhausted, 1 Renderings, 1.828 s | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [AC0881_M.jpg](14-AC0881_M/evidence.json) | disk_label | Modellphase: satisfactory, 229 Renderings, 5.032 s; Vorlagensuche endet mit quality_target_reached; gespeicherter Katalogkandidat verfehlt weiterhin Pixelgates | aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [AC0914_L.jpg](15-AC0914_L/evidence.json) | disk_label | Vorlagen-/Beschreibungsprüfung: logical_object_count:rect:1:0; Neusuche endet mit models_exhausted nach 2 Renderings / 3.953 s (Limit 118.44593596458435 s); Modellphase: models_exhausted, 2 Renderings, 4.391 s | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [AC0934_L.jpg](16-AC0934_L/evidence.json) | disk_label | Vorlagen-/Beschreibungsprüfung: primitive_relation:description_scene:missing_related_objects; Neusuche endet mit models_exhausted nach 2 Renderings / 4.172 s (Limit 118.37859034538269 s); Modellphase: models_exhausted, 2 Renderings, 4.672 s | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [AR0101.jpg](17-AR0101/evidence.json) | disk_label | Gespeicherter Batchstatus: batch_error; Modellphase: models_exhausted, 1 Renderings, 1.281 s | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [GE0351.jpg](18-GE0351/evidence.json) | disk_label | Vorlagen-/Beschreibungsprüfung: missing_described_object_inventory; Neusuche endet mit models_exhausted nach 1 Renderings / 2.797 s (Limit 110.2390124797821 s); Modellphase: models_exhausted, 1 Renderings, 3.156 s | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [SE0103.jpg](19-SE0103/evidence.json) | disk_label | Gespeicherter Batchstatus: batch_error; Modellphase: models_exhausted, 1 Renderings, 1.5 s | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [SE0124.jpg](20-SE0124/evidence.json) | disk_label | Vorlagen-/Beschreibungsprüfung: missing_described_object_inventory; Neusuche endet mit models_exhausted nach 135 Renderings / 9.485 s (Limit 118.49033784866333 s); Modellphase: models_exhausted, 135 Renderings, 9.953 s | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [btn_neutral.jpg](21-btn_neutral/evidence.json) | panel_plain | Vorlagen-/Beschreibungsprüfung: missing_described_object_inventory; Neusuche endet mit models_exhausted nach 1 Renderings / 1.235 s (Limit 111.40204906463623 s); Modellphase: models_exhausted, 1 Renderings, 1.438 s | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [DLG0002.jpg](22-DLG0002/evidence.json) | panel_plain | Modellphase: models_exhausted, 244 Renderings, 8.047 s; Vorlagensuche endet mit search_complete; gespeicherter Katalogkandidat verfehlt weiterhin Pixelgates | aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [DLG0030.jpg](23-DLG0030/evidence.json) | panel_plain | Modellphase: models_exhausted, 161 Renderings, 2.656 s; Vorlagensuche endet mit search_complete; gespeicherter Katalogkandidat verfehlt weiterhin Pixelgates | aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [GE0035.jpg](24-GE0035/evidence.json) | panel_plain | Gespeicherter Batchstatus: insufficient_description_no_raster_fallback; Modellphase: models_exhausted, 0 Renderings, 1.016 s | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [GE1000_L.jpg](25-GE1000_L/evidence.json) | panel_plain | Vorlagen-/Beschreibungsprüfung: logical_object_count:square:1:0; Neusuche endet mit models_exhausted nach 2 Renderings / 1.469 s (Limit 238.63979244232178 s); Modellphase: models_exhausted, 2 Renderings, 1.75 s | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [GE1312_S.jpg](26-GE1312_S/evidence.json) | panel_plain | Gespeicherter Batchstatus: batch_error; Batch protokolliert TimeoutError; welcher Suchschritt die gültige Lösung verhindert, bleibt offen | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [GE9001_2M.jpg](27-GE9001_2M/evidence.json) | panel_plain | Modellphase: models_exhausted, 191 Renderings, 1.406 s; Vorlagensuche endet mit search_complete; gespeicherter Katalogkandidat verfehlt weiterhin Pixelgates | aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [GE9005_1M.jpg](28-GE9005_1M/evidence.json) | panel_plain | Modellphase: models_exhausted, 200 Renderings, 1.031 s; Vorlagensuche endet mit search_complete; gespeicherter Katalogkandidat verfehlt weiterhin Pixelgates | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [RepAus.jpg](29-RepAus/evidence.json) | panel_plain | Vorlagen-/Beschreibungsprüfung: missing_described_object_inventory; Neusuche endet mit models_exhausted nach 1 Renderings / 1.234 s (Limit 118.64908909797668 s); Modellphase: models_exhausted, 1 Renderings, 1.468 s | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [z_200.jpg](30-z_200/evidence.json) | panel_plain | Gespeicherter Batchstatus: insufficient_description_no_raster_fallback; Modellphase: models_exhausted, 0 Renderings, 1.063 s | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [AC0202_M_sia.jpg](31-AC0202_M_sia/evidence.json) | valve | Vorlagen-/Beschreibungsprüfung: primitive_relation:description_scene:uncompiled_relations:symmetry; Szenenvertrag offen: ['symmetry']; Modellphase: models_exhausted, 1634 Renderings, 99.203 s | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [AC0211_M.jpg](32-AC0211_M/evidence.json) | valve | Gespeicherter Batchstatus: description_geometry_ir_no_valid_candidate; Modellphase: models_exhausted, 1 Renderings, 3.406 s | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [AC0221_L.jpg](33-AC0221_L/evidence.json) | valve | Vorlagen-/Beschreibungsprüfung: logical_object_count:all:2:5; Neusuche endet mit models_exhausted nach 2 Renderings / 4.75 s (Limit 118.2359824180603 s); Modellphase: models_exhausted, 2 Renderings, 5.25 s | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [AC0224_M_sia.jpg](34-AC0224_M_sia/evidence.json) | valve | Jüngster Auftrag wurde abgebrochen; kein vollständiger Suchnachweis | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [AC0242_L.jpg](35-AC0242_L/evidence.json) | valve | Gespeicherter Batchstatus: description_geometry_ir_no_valid_candidate; Modellphase: models_exhausted, 1 Renderings, 3.422 s | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [AR0021.jpg](36-AR0021/evidence.json) | valve | Gespeicherter Batchstatus: description_geometry_ir_no_valid_candidate; Modellphase: models_exhausted, 1 Renderings, 3.766 s | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [AR0041.jpg](37-AR0041/evidence.json) | valve | Gespeicherter Batchstatus: description_geometry_ir_no_valid_candidate; Modellphase: models_exhausted, 1 Renderings, 3.61 s | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [AR0044.jpg](38-AR0044/evidence.json) | valve | Vorlagen-/Beschreibungsprüfung: missing_described_object_inventory; Modellphase: models_exhausted, 1 Renderings, 1.672 s | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [AR0081.jpg](39-AR0081/evidence.json) | valve | Vorlagen-/Beschreibungsprüfung: wrong_described_labels; Neusuche endet mit models_exhausted nach 1 Renderings / 1.984 s (Limit 118.80992865562439 s); Modellphase: models_exhausted, 1 Renderings, 2.343 s | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |
| [AR0084.jpg](40-AR0084/evidence.json) | valve | Vorlagen-/Beschreibungsprüfung: wrong_described_labels; Modellphase: models_exhausted, 1 Renderings, 1.937 s | Herkunft des Katalog-SVGs; aktuelle Laufdiagnose und unabhängiger Fehlervergleich |

## Häufigkeit der belegten Fehlerstufen

Ein Fall erhält eine Hauptkategorie; weitere Befunde stehen in seiner evidence.json.

- `quality_or_selection_gap`: 6
- `contract_rejection`: 20
- `insufficient_description`: 3
- `no_valid_candidate`: 7
- `empty_output`: 1
- `timeout_without_valid_output`: 1
- `translation_gap`: 1
- `cancelled`: 1

Die Kategorien sind belegte Fehlerstufen historischer Aufträge, keine kausal isolierten Runtimefehler und keine Hochrechnung auf den Gesamtkatalog. Vorhandene Statuswerte wie `models_exhausted` belegen das Ende des geprüften Modellangebots, nicht die Unlösbarkeit des Bildes.

Durchsucht wurden 22.287 direkte GUI-Aufträge unter `artifacts/gui/*/job.json`, ihre Entwurfs-/Vorlagenberichte, beim jüngsten textgleichen Auftrag zusätzlich Batchberichte und Suchjournale sowie direkt benannte CLI-Berichte unter `artifacts/converted_images/reports`. Ein fehlender Beleg bedeutet: in diesem Suchumfang nicht zugeordnet. Historische Objektarchive, CI-Artefakte ausserhalb des Checkouts und ungespeicherte Zustände sind damit nicht als leer bewiesen. GUI-Zuordnung beruht auf Dateiname und Textgleichheit; ein gleiches SVG wird zusätzlich per Bytehash belegt. Die Pixelidentität historischer PNG-Uploads mit heutigen JPEG-Originalen wurde nicht neu geprüft.

## Vorbereitete Läufe

`run_diagnostics_40.bat` startet ausschliesslich diese 40 Fälle über den echten GUI-Worker mit dem jeweils eingefrorenen Katalog-SVG als expliziter Vorlage, Profil normal und Seed 42. Das prüft auch die jüngsten Vorlagenreparaturen. Es ist ein neuer kontrollierter Diagnoseversuch, kein identischer Replay älterer Seeds und Historien.

`run_diagnostics_40.bat cli` startet separat die CLI-Gegenprobe mit frischem Ausgabeverzeichnis, Seed 42, 120 Sekunden fester Suchzeit und 4096 Renderings. GUI und CLI haben unterschiedliche produktive Renderbudgets; ihre Zeiten und Erfolge werden separat berichtet.

Pro Fall gelten insgesamt fünf Minuten inklusive Vorbereitung und Abschluss. Blockierte Fälle werden protokolliert, danach geht es weiter. Ergebnisse landen in einem neuen Ordner unter `.tmp/diagnostics-40/`; Projekt-SVGs, Beschreibungen, Archiv und Freigaben werden nicht überschrieben. Keine automatische Wiederholung, keine zusätzlichen Archiv-/Plan-B-Läufe.

Einzelne IDs lassen sich mit `run_diagnostics_40.bat gui-template --case 02-AC0521_L` wählen; `--case` ist wiederholbar. `--list` zeigt nur die Auswahl.

Die Eingaben und Runtime sind hashgebunden. Bei Änderungen wird der Lauf blockiert; der Manifest muss dann bewusst neu vorbereitet werden, statt alte Messergebnisse zu vermischen.

Die Startdatei und der neue Runner sind nur statisch geprüft, nicht ausgeführt. Drei vorbereitete Schutztests (kein Worker beim Auflisten, Reservesperre, geänderte eingefrorene Quelle) stehen in `tests/test_forty_image_diagnostics.py` und allein in Stufe `new`. Der Benutzer startet `run_tests_new.bat`, bei Grün `run_tests_rest.bat`. Die Benutzerprüfung der jüngsten Runtimeänderungen und diese Diagnosekonvertierungen stehen aus.
