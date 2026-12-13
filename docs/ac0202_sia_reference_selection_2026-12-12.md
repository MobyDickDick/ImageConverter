# AC0202_L_sia: aktive Vorlage an allen Ausgabegrenzen

## Befund

Der gespeicherte Auftrag `artifacts/gui/0151b819e72542a992dabf2040c679a6/job.json` enthält `sample=true`, `sample_origin="Geladene Vorlage"`, aber `use_current_svg=false`. Sein Entwurf verfehlte die Rastergates (MSE 0.02295548, IoU 0.44407). Die dort gespeicherten SVGs entsprechen nicht exakt dem aktuellen Screenshot; daraus wird kein neuer gemessener Vergleich abgeleitet.

Der aktuelle Startpfad normalisiert explizite Vorlagen bereits. Die Ausgabeprüfungen verwendeten dagegen weiterhin direkt `use_current_svg`. Dadurch konnten ältere Aufträge oder übernommene Zustände die Vorlagenuntergrenze umgehen. Die Kontaktprüfung allein schützt ausserdem nicht vor Drehungen: Verbundene Formen können gemeinsam oder einzeln verdreht bleiben. Entscheidend bleibt der Bildvergleich gegen die Vorlage.

## Änderung

Eine gemeinsame Auswahlfunktion berücksichtigt explizite Uploads unabhängig von der automatischen Wiederverwendung alter Ergebnisse. Sie wird für Vorschau, Endauswahl, Ergebnisübernahme und Projektausgabe verwendet. Gezielt deaktivierte Vorlagen bleiben deaktiviert; automatische Wiederverwendung bleibt abschaltbar. Bestehende Bildvergleiche in beiden Renderern verlangen weiterhin eine Verbesserung ohne Verschlechterung der vier Bildmerkmale. Freie Suchversuche bleiben möglich, erhalten aber keine Ausnahme an der Ausgabegrenze.

## Vorbereitete Prüfungen

`tests/test_template_contacts.py`: Auswahlzustände einschliesslich alter Upload-Metadaten; Übernahme eines alten Workerberichts bei ausgeschalteter automatischer Wiederverwendung.

`tests/test_incomplete_template_floor.py`: Vorlagenuntergrenze bei Endauswahl, Vorschau und Download jeweils mit automatischer Wiederverwendung an/aus. Beide Module stehen bereits in Stufe `new` des manuellen Testplans.

Keine Tests, Konvertierungen oder Benchmarks ausgeführt. Nur Python-AST, JSON-Syntax und Diff statisch geprüft. Ausstehend: `run_tests.bat new`, bei Grün `run_tests.bat rest`; danach AC0202_L_sia in einer neu gestarteten GUI prüfen. Vorhandene Nutzer-SVGs wurden nicht geändert.
