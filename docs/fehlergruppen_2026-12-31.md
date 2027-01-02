# Gemeldete Fehlergruppen vom 31.12.2026

Die übermittelte Liste umfasst zehn fehlgeschlagene Fälle aus fünf
Ursachengruppen. Die gemeinsame Anzeige enthielt zusätzlich zwei frühere
Sammel-/Session-Timeouts. Es wird kein neuer Gesamtlauf zur Bereinigung gestartet.

| Gruppe | Ursache | Korrektur / unveränderte Sicherung |
|---|---|---|
| AC0100-Qualität, drei gemeldete Grössen | Der Test setzte eine pixelmässig gute algorithmische Anpassung mit der neuen vollständigen Beschreibungsfreigabe gleich. | Der Test fordert weiter `search_satisfactory=true`, dieselben Fehlergrenzen und eine unabhängige Pixelprüfung. Der bestlist-Status muss zusätzlich mit `overall_approval` übereinstimmen. Ein fachlich offener Entwurf wird nicht künstlich zu `validated`. Alle vier parametrisierten Grössen werden geprüft. |
| Farbiger Kreis mit symmetrischen Linien, vier Varianten | Das Aussagenregister kannte die vollständige bereits vorhandene native Grammatik nicht; es meldete gewöhnliche Flexionen und die vom Modell verstandenen Kontakte als offen. | Nur eine vollständige Übereinstimmung mit `symmetric_circle_lines_spec` kann den bestehenden nativen SVG-Prüfer als Beleg einbinden. Eine separate Mengenprüfung zählt den einzeln eingeführten Kreis und die zwei farbig bezeichneten Linien. Unbestimmte Plurale gelten nicht als Menge eins. |
| Fremde SVG im Produktionsworker | Die Probe hängte am früheren Renderer-Aufruf. Der aktuelle native Suchweg musste diesen Aufruf nicht verwenden und versuchte daher gar keinen unerlaubten Zugriff. | Die Testprobe versucht das Lesen direkt an der echten Konvertierungsgrenze nach Installation des Produktions-Audithooks. Der Schutz wird nicht gelockert; ein tatsächlich versuchter Zugriff muss weiterhin blockiert und protokolliert werden. |
| Einzelner Q-Archivfall am Renderlimit | Der Test erwartete ausschliesslich den alten semantischen Modellnamen. Der kalte Zwei-Eingaben-Weg protokolliert denselben nativen Fitter unter `non_composite_raster_labeled_disk`. | Beide realen Routennamen sind zulässig; erfolgreicher/erhaltener Entwurf, Budgetreserve, unabhängige Renderqualität und unveränderte Referenzhashes bleiben vorgeschrieben. Nur die gemeldete einzelne Archivkonvertierung wird ausgeführt. |
| Expliziter AC08-Schwachstellenbericht | Die KONS-02-Umstellung lud Katalogdiagnosedaten nicht mehr beim Import. Der ausdrücklich aufgerufene historische Bericht initialisierte sie ebenfalls nicht. | Nur dieser explizite Bericht initialisiert seine Diagnosemetadaten nach Bedarf. Automatischer Import und Bildkonvertierung erhalten dadurch keine zusätzlichen bildspezifischen Eingaben. |

## Keine weicheren Qualitätsgrenzen

Die neue native Einbindung ist kein Keyword-Freibrief. Die vorhandene Grammatik
muss den gesamten Text konsumieren. Ein zusätzlicher unbekannter Begriff, ein
weiteres Objekt oder eine negierte Linienangabe wird nicht übergangen.
Fehlende Linien, falsche Achse und abgelöste Kontakte bleiben verletzt.
Die Farbwörter der geschlossenen Kreis-/Linien-Grammatik werden nun auch als
`paint_contract` an Konstruktion und Prüfer weitergereicht. Ein reiner
Geometrievertrag kann keine Farbbeschreibung zertifizieren.
Die unabhängigen Rasterprüfungen und bisherigen numerischen Grenzen wurden
nicht verändert. Andere nicht verstandene Texte bleiben weiterhin Entwürfe.

`description_contract.native_contract` nennt den vollständigen Textumfang,
seine Bedingungen und den tatsächlichen geometrischen Prüferfolg. Die
Aussageneinträge nennen diesen nativen Beleg statt eines erfundenen generischen
Kontaktbeweises. Die getrennte Mengenprüfung verwendet keine Objektzahlen aus
dem Beschreibungsparser.

## Zusätzlich gefundener Windows-Logfehler

Die erste gezielte Nachprüfung fand beim Q-Fall einen weiteren tatsächlichen
Fehler: Ein gespawnter Worker unter `-I` konnte einen CP1252-Ausgabestrom behalten.
Die neue Pfeilnotation „→“ löste beim Spiegeln der Ausgabe einen
`UnicodeEncodeError` aus, bevor das fertige SVG veröffentlicht wurde.
`TeeTextIO` ersetzt jetzt nur für den betroffenen Legacy-Ausgabestrom nicht
darstellbare Zeichen durch lesbare Escape-Sequenzen. Das UTF-8-Journal behält
den vollständigen Originaltext. Andere I/O-Fehler werden nicht verschluckt.
Eine kleine echte CP1252-Schreibprobe enthält Pfeile und chinesische Zeichen.

## Begrenzter Prüfablauf

Neue Auswahl: nur `tests/test_failure_group_regressions.py` (elf kleine Fälle).
Bestehende Auswahl: die gemeldeten Funktionen mit ihren Parametern, direkte
negative Gegenprüfungen, die vorher blockierten Sammelstellen und die vorhandenen
Registerprüfungen. Der Runner erhält einzelne `Datei::Funktion`-Selektoren, keine
unbeschränkte Modulauswahl. Künstlich hängende Timeout-Tests sind nicht enthalten.

Der Planaufruf hat die breite Auswahl wegen der zentralen CLI-Datei korrekt
gesperrt: kein automatischer Gesamtlauf. Der begrenzte Fehlernachprüfplan steht
vollständig in den Nachweisen. Für stabile Inhalte wird eine kleine geschützte
Quellkopie mit sechs benötigten Eingabebildern verwendet. Das vorhandene Archiv
wird lokal verknüpft und nicht als weiterer Bestand kopiert. Es gibt keine
zusätzliche Archivkampagne, keinen Benchmark und keinen CI-Gesamtlauf.

Die zwei historischen Sammel-/Session-Timeouts haben keinen belegten neuen
Produktfehler als Ursache. Ihre konkrete Sammlung und die ausdrücklich gewählten
Funktionen werden frisch geprüft; daraus wird keine vollständige Suitefreigabe
abgeleitet. Alte Fehlereinträge werden nur bei freier gemeinsamer Testsperre
entfernt, nach tatsächlich bestandener Nachprüfung und ohne künstliche Pässe.

[Nachweise und konkrete Auswahl](../artifacts/test-evidence/failure-groups-2026-12-31/verification.json).

Die erste bestehende Auswahl lieferte 58 Pässe und den jetzt erklärten Q-
Logfehler. Nach dessen Behebung und der zusätzlichen Farbbindung wurde nur die
direkt betroffene Teilmenge erneut geprüft; die übrigen bestandenen Funktionen
wurden nicht nochmals gestartet. Die Nachweise behalten beide Phasen und ihre
tatsächlichen Quellhashes bei. Ein erster fehlgeschlagener Bericht wird nicht
nachträglich in einen grünen Gesamtlauf umgeschrieben.

Ein bereits laufender Webserver lädt geänderte Python-Module nicht automatisch
neu. Nach Abschluss laufender GUI-Konvertierungen den Webserver neu starten.

## Verbindliches Ergebnis

**Elf neue und 62 unterschiedliche bestehende Fälle bestanden.** Alle zehn
übermittelten Fehlerfälle haben eine tatsächliche bestandene Nachprüfung.
Die beiden früheren Sammel-/Session-Blockaden sind bei frischer Sammlung und
gezielter Ausführung nicht erneut aufgetreten. Die entsprechenden zwölf alten,
unverändert gebliebenen Fehl-/Blockeinträge wurden unter freier gemeinsamer
Testsperre entfernt; es wurden keine Pässe künstlich in die Anzeige geschrieben.
Keine vollständige Suite- oder main-Freigabe.
