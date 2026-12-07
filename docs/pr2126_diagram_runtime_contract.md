# PR 2126: Diagrammvertrag und falsche Diagonalen-Zuordnung

Der vorhandene [Job 146860146279](https://github.com/MobyDickDick/ImageConverter/actions/runs/47885153490/job/146860146279?pr=2126)
meldet **einen Fehler, 952 bestandene und vier ausgelassene Tests**.
Fehlgeschlagen ist `test_runtime_is_rename_invariant_and_bypasses_sample_and_embedding`.
Die Prüfung erwartet den Diagramm-Fitter, erhält aber `primitive_evolution`.

Die Beschreibung erweitert „Diagrammfeld mit Stufenkurve“ in eine native
Teileliste. Der bisherige Szenencompiler deutete das eine ergänzte Rechteck
und die zwei schrägen Teilstriche automatisch als Rahmen mit Eckdiagonalen.
Dadurch erhielt die Konstruktion erfundene Verbindungen und wurde vorzeitig
in die allgemeine Grundformensuche umgeleitet.

Auf `codex/fix-diagram-runtime-contract` führt ein ausschliesslich aus der
Teileerweiterung stammender Elternkörper nicht mehr zu dieser geometrischen
Zuordnung. Der Vertrag protokolliert die noch nicht allgemein übersetzte
Zuordnung als `legacy_expanded_parent`. Der vorhandene native Modellpfad kann
damit die tatsächlich beschriebenen Teile prüfen. Explizit beschriebene
Grundformen mit Diagonalen behalten ihre bisherigen Bedingungen.

Der bisherige Test behält seine strikte Erwartung an den Diagramm-Fitter,
die Unabhängigkeit vom Dateinamen und die Verbote von Sample-/Rastereinbettung.
Zusätzlich werden die ausgegebene SVG gegen die Beschreibung und ihre
tatsächliche Bildqualität geprüft. Neue Zeugen sichern die Unterscheidung
zwischen ergänztem Elternkörper und erklärter Geometrie; der gemeldete
Integrationstest ist gezielt in `new` ergänzt. Weitere Plan-B-, Archiv- oder
Timeout-Läufe werden nicht angehängt.

Es wurden nur der vorhandene Job-Bericht gelesen und Syntax, Diff sowie
Testauswahl statisch geprüft. **Keine Tests, Konvertierungen oder CI-Läufe
wurden gestartet.** Die Änderungen sind uncommittet; eine erfolgreiche neue
Abnahme steht aus. Andere Jobs dieses Workflow-Laufs wurden nicht als grün
bestätigt.
