# AC0203: behaltene Vorlage und ausstehende Abnahme

Branch: `codex/ac0203-versions-rest-followup`. Änderungen bleiben uncommittet.

Der gespeicherte Auftrag `3705491e88484e5f8bff3fc3a84449ce` nutzt die
ausdrücklich geladene Vorlage, Profil `normal`, Seed `8617166183952141615`.
`output/refined.json` belegt 822 Bewertungen. Die letzte protokollierte
Verbesserung liegt bei Bewertung 768, Strategie `local`, Kandidat
`83db7922d25f7f3252c99bbed654c2a83dc11cb614262bec7f9569a162a89581`.
Die Raster-MSE sinkt von 0.03387420 auf 0.02055553, die IoU steigt von
0.48746 auf 0.63867. Das ist weiterhin kein bestandener Qualitätsnachweis.

Der Bericht nennt `primitive_relation:description_scene:uncompiled_relations:contact`.
Die Formulierung „an einem Punkt berühren“ wurde im allgemeinen Szenenvertrag
nicht übersetzt. Sie wird jetzt für die vorhandene Dreiecksverbindung erkannt
und durch denselben unabhängigen Geometrieprüfer kontrolliert. Negation bleibt
ausgeschlossen. Es gibt keine Bild-ID-Abfrage und keine gelockerten Rastergates.
Das Beispiel zeigt daneben eine verzogene Quadratfläche im besten Rasterstand;
die bestehende Quadratpflicht bleibt verbindlich. Die Änderung garantiert daher
noch keine neue akzeptierte Version.

`result.svg`, `sample.svg`, `live-preview.svg` und `manual-preview.svg` sind
im gespeicherten Zustand byteidentisch. `retained_start=true` und die wegen
nicht bestandener Beschreibung übersprungene Projektablage erklären die
ausbleibende neue Projektversion. Das Phasenende `search_complete` ist vom
Ende der Fortsetzung `time_limit` und vom GUI-Gesamtbudget zu unterscheiden.

Der nächste Dokumentationsschritt der Roadmap wurde als rein lesendes Werkzeug
vorbereitet: `.venv\Scripts\python.exe -m tools.explain_conversion_job artifacts/gui/3705491e88484e5f8bff3fc3a84449ce`.
Es zeigt die getrennten Dateihashes, erste/letzte protokollierte Verbesserung,
Beschreibungsfehler, Endgründe und Projektablage. Fehlende Berichte bleiben
sichtbar. Ein Dateisnapshot belegt weder die Chronologie aller Schreibvorgänge
noch die historische Downloadwahl. Eine vollständige GUI-/CLI-Abnahme ist offen.

## Rest-Lauf

Der Zwischenstand von `20261212-210055-4e4cca6f/rest/results.jsonl` ist in
`rest_failure_followup_2026-12-12.json` mit 18 fehlgeschlagenen Fällen gesichert.
Der Abschlussbericht stand beim Lesen noch auf `running`; dies ist keine
vollständige Endbilanz. Der Lauf wurde weder gestartet noch abgewartet.

Die HTTP-Katalogprüfung erwartet bei frisch bestandenen Messungen nun korrekt
`pixel_pass`, auch nach manueller Zustimmung. Das entspricht bereits der
vorhandenen Katalogregel; die gemessene Qualität wird nicht umetikettiert.
Dieser bestehende Test bleibt unter `rest`.

Weitere Fehler bleiben offen: native Kreislinien-Auswahl, farbige symmetrische
Kreislinien, Konstruktionswechsel, Fremdreferenz-Audit und allgemeine
Elementesuche (Rasterqualität, Suchabdeckung, Schriftinventar). Dafür ist mit
dieser Änderung kein erfolgreicher Fix belegt. Details und Logpfade stehen
im Snapshot. Keine Erwartungen oder Qualitätsgrenzen dafür entfernt.

Nur die neu angelegte Datei `tests/test_point_contact_followup.py` steht in
`new`. Frühere Einträge wurden für diese Aufgabe nach `rest` zurückgeführt.
Ausstehend: Benutzer startet `run_tests_new.bat`, bei Grün
`run_tests_rest.bat`; danach GUI neu starten und den Vorlagenlauf beurteilen.
Keine Tests, Testkonvertierungen, Benchmarks oder CI ausgeführt. Syntax und
JSON wurden statisch gelesen; das Diagnosewerkzeug wurde nur auf bestehende
Auftragsdateien angewendet.
