# AC0202_S: ungeprüfte manuelle Vorschau als Ergebnis

## Befund

Im neuesten Auftrag `artifacts/gui/2b9bf9fe22e94f60a1b947fccab15fef` entsprechen `sample.svg` und `result.svg` weiterhin der geladenen M-Vorlage. `manual-preview.svg` enthält dagegen genau die im Screenshot sichtbare entstellte Anordnung: zwei überlagerte Dreiecke links, schräger Griff und gefülltes graues Quadrat rechts. Diese Datei ist als Regressionseingabe unter `tests/fixtures/template_size_adaptation/rejected-manual.svg` gesichert.

In `Jobs.export_file` gab es mehrere Schutzlücken: Eine nicht verfügbare Referenzmessung schaltete den gesamten Vorlagenvergleich ab; die Vorlage wurde dann auch nicht als sichere Rückfallausgabe angeboten. Der Wiederherstellungspfad aus dem Versuchsprotokoll gab seine Auswahl unmittelbar zurück und umging die Kandidatenprüfung. Der direkte `/result`-Endpunkt lieferte darüber hinaus rohe Ergebnisbytes statt der geschützten Auswahl. Welche vorübergehende Messsituation beim Screenshot vorlag, lässt sich aus den gespeicherten Dateien nicht beweisen.

## Korrektur

Eine sicher eingelesene aktive Vorlage bleibt unabhängig vom Erfolg einer Qualitätsmessung geschützt und als Ausgabe verfügbar. Ohne Vergleichsmessung darf ein anderer Kandidat sie nicht ersetzen. Verglichene Kandidaten nutzen dieselbe unabhängige Rendererprüfung wie die Vorschau. Wiederhergestellte Beobachtungen durchlaufen ebenfalls diesen Schutz. `/result` und `/export` verwenden dieselbe geschützte Auswahl; die Anfrage überschreibt keine archivierten Ergebnisse. Aktiv gewählte automatische Vorlagen sind genauso geschützt wie ausdrücklich geladene Dateien.

Die Suchstrategie bleibt unverändert: Varianten und freie Versuche können weiterhin entstehen. Die Änderung verhindert, dass ein ungeprüfter Suchversuch als Ergebnis durchgereicht wird. Vorlagen mit noch offenen Beschreibungsfragen werden dadurch nicht als maschinell bestanden zertifiziert.

## Prüfungen

Vorbereitet unter `tests/test_template_delivery_floor.py`: fehlende Referenzmessung während/nach der Suche, unvollständiges Inventar mit vorhandenem Journal, unabhängiger Renderer als Auswahlbedingung sowie echte lokale HTTP-Aufrufe für beide Ausgabeendpunkte. Eingetragen unter `new` in `tools/manual_test_plan.json`. Die vorhandenen Anpassungs- und Anschlussregressionen bleiben bestehen.

Keine Tests, Server oder Konvertierungen gestartet; die frühere einmalige Testfreigabe galt dem vorherigen Auftrag. Nur AST-/JSON-Syntax und Diff statisch geprüft. Ausstehend: `run_tests.bat new`, bei Grün `run_tests.bat rest`. Zum Aktivieren geänderter Python-Module Webserver neu starten. Änderungen uncommittet; produktive SVGs und bestehende Auftragsdateien unverändert.
