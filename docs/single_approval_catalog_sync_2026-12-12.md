# Einzel-Freigaben und Gesamtübersicht synchronisieren

## Bisherige Lücke

«Vorlage/Ergebnis als gelungen bestätigen» speicherte das Original/SVG-Paar unter
`approved-conversions`, ohne den Katalog-Nachtragsdienst zu informieren. Dieser
berücksichtigte nur maschinell bestandene Konvertierungen mit Ergebnisdatei.
Eine handbestätigte Vorlage konnte daher im Katalog weiterhin als nicht bestanden
erscheinen. Beide Stellen hatten getrennte Freigabespeicher.

## Änderung

Die Einzel-Freigabe meldet das genaue gesicherte Paar nun an denselben asynchronen
Nachtragsdienst. Auch eine Vorlage ohne erfolgreichen Konvertierungslauf ist
zulässig. Der Dienst ordnet das Katalogoriginal nach Dateinamen und tatsächlichen
normalisierten Pixeln zu; nur gleiche Namen reichen nicht. Reservierte Bilder und
Quellkonflikte bleiben geschützt. Das bestätigte SVG wird unveränderlich als
Katalogkandidat abgelegt und mit beiden vorhandenen Renderern gemessen.

- Bestehen beide Rasterprüfungen, zeigt die Übersicht «Rastergates erfüllt».
- Andernfalls zeigt sie «Manuell bestanden», samt unverändertem Messbefund.
  Auch eine fehlgeschlagene Messung löscht das menschliche Urteil nicht.
- Die Freigabe gilt ausschliesslich für die geprüften Original-/SVG-Prüfsummen.
  Der Bestätigungszeitpunkt aus der Einzelansicht bleibt erhalten.
- Die Rücknahme in der Einzelansicht invalidiert die Katalogmarkierung sofort
  über den gemeinsamen Freigabezeiger. Die Rücknahme in der Übersicht entfernt
  auch den zugehörigen Einzel-Zeiger. Neue spätere Freigaben werden dabei nicht
  durch eine ältere Rücknahme gelöscht.
- Vor dem Veröffentlichen einer noch laufenden Messung wird erneut geprüft, ob
  genau diese Freigabe noch aktuell ist. Zurückgenommene/ersetzte Entscheidungen
  können nicht nachträglich wiederhergestellt werden.
- Bestehende Einzel-Freigaben werden beim Serverstart nachgetragen. Die Übersicht
  behält einen Rücknahmeknopf auch dann, wenn das bestätigte Paar bereits alle
  Rastergates erfüllt. Das maschinelle Urteil des Einzeljobs wird durch die
  menschliche Bestätigung nicht künstlich geändert.

Die Synchronisierung läuft im Hintergrund. Ihr Stand erscheint bei der
Einzelkonvertierung als Statusnachricht; ein Gesamt-Neulauf ist nicht nötig.

## Ausstehende Prüfungen

Keine Tests, Konvertierungen, Qualitätsmessungen oder CI durch den Agenten
ausgeführt. Python-/JavaScript-Syntax und JSON-Testplan werden nur statisch geprüft.
Die Anwendung führt die gezielte Rastermessung erst bei Benutzung der Freigabe
oder beim Nachtragen vorhandener Freigaben aus.

Vorbereitet unter `new`: `tests/test_catalog_updates.py` und
`tests/test_catalog_manual_acceptance.py`. Die neuen Fälle decken das Bestätigen
vor/nach Dienststart, beide bestandenen Rastergates, verfehlte Gates, Messfehler,
Serverneustart, Rücknahme in beiden Ansichten und Rücknahme während einer noch
laufenden Messung ab. Bestehende Prüfungen für Quellabweichungen und gleichzeitige
Katalogberichte bleiben erhalten.

Zuerst `run_tests.bat new`, bei Grün `run_tests.bat rest`. Je Test fünf Minuten
inklusive Setup/Teardown; Blockaden protokollieren und übrige Tests fortsetzen.
Keine zusätzlichen Archiv-/Plan-B-Läufe. Danach Webserver neu starten und beide
Ansichten neu laden. Der Agent erstellt keinen Commit. Arbeitsbranch:
`codex/sync-single-approval-to-catalog`; vorherige Anwenderänderungen bleiben erhalten.
