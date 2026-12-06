# Namensraumunabhängige Prüfung des erhaltenen SVG-Kreises

Der gespeicherte Benutzerlauf
`.tmp/manual-tests/20261206-190945-d168bb6d/new/summary.json` meldet
442 bestandene, drei fehlgeschlagene und einen übersprungenen Test bei
unverändertem Quellstand-Fingerabdruck. Die 35 Fälle in
`test_partial_geometry_contract.py` sind darin bestanden.

Alle drei Fehlschläge betreffen die normale, die Vorlagen- und die
Vorschauübernahme in
`test_description_mismatch_can_retain_an_actual_geometric_draft`.
Die im Traceback enthaltene Ergebnisdatei besitzt genau den erwarteten Kreis
mit `cx=16`, `cy=12`, `r=7` und Füllung `#285078`. ElementTree hat jedoch
`<ns0:circle>` mit `xmlns:ns0="http://www.w3.org/2000/svg"` geschrieben.
Die bisherige Textsuche nach `<circle` erkannte dieses gültige Element nicht.

Die Prüfung liest nun das XML und vergleicht den vollständigen SVG-Namensraum,
die Kreiszahl, Mittelpunkt, Radius und Füllung. Die drei Übernahmewege werden
zusätzlich mit Standardnamensraum und explizitem Präfix vorbereitet geprüft.
Eine zweite gleichartige Textsuche im Pixelkopie-Ablehnungstest desselben
Moduls wurde ebenfalls ersetzt. Die Ablehnung von Pixelkopien bleibt erhalten.
Runtime, Konvertierungslogik und Ergebnisdateien wurden hierfür nicht verändert.

Der betroffene parametrisierte Test steht bereits unter `new`; beide
Namensraumvarianten werden automatisch erfasst. Der zweite Test bleibt in
seiner bisherigen Auswahl für `rest`. Keine neuen Ausschlüsse oder Skips.

Branch: `codex/fix-svg-namespace-assertion`. Änderungen bleiben uncommittet.
Keine Tests, Konvertierungen oder CI-Läufe selbst gestartet oder abgewartet.
Der neue Stand muss vom Benutzer mit `run_tests.bat new --report` und bei
Grün anschliessend `run_tests.bat rest --report` geprüft werden.
