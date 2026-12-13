# AC0160: Vorlage darf nicht durch ein fast leeres Rechteck ersetzt werden

Auftrag: `9434928fab864bf7ab4895afcd1a77a2`, `AC0160.JPG`, 110×60 Pixel,
ausdrücklich geladene und aktivierte SVG-Vorlage. Vorhandene Protokolle wurden
nur gelesen; keine neue Konvertierung, Renderprüfung oder Testausführung.

## Befund

Der Vorlagenbericht meldet `improved=false` und erhält zunächst die Vorlage.
Er enthält aber den Fehler
`primitive_relation:description_scene:could not convert string to float: '18.6158px'`.
Die Schriftgrösse ist gültiges SVG. Später übernimmt die GUI einen anderen Entwurf,
mit `retained_preview=true`, ohne «dp» und ohne die vier offenen Leitungszüge.

Gespeicherte Werte: Vorlage MSE 0,0113833, Kanten 0,8615; Endentwurf MSE 0,0127983,
Kanten 0,8119. Der Endentwurf verbessert einzelne andere Kennzahlen (insbesondere
IoU), verschlechtert aber diese beiden Werte. Er dominiert die Vorlage also
nicht einmal nach den bestehenden Bildkriterien.

Die Beschreibung wird nur unvollständig in ein Forminventar übersetzt. Die
Vorlagensicherung war unzulässigerweise davon abhängig, dass dieses Inventar
zur Vorlage passt. Dadurch fiel eine ausdrücklich geladene Vorlage aus der
Vergleichsbasis heraus. Die Kontaktprüfung brach wegen `font-size` ebenfalls ab;
mehrteilige offene Pfade wurden von ihr bisher nicht als einzelne Segmente erfasst.

## Allgemeine Korrektur

- Native Textgeometrie verarbeitet Schriftgrössen mit `px`, sowohl in der
  gemeinsamen Geometrieprüfung als auch in der bisherigen Programmprüfung.
- Die Kontaktprüfung kann offene mehrteilige Pfade in ihre Segmente zerlegen.
  Dies ist ein optionaler Modus; bestehende Geometrieprüfungen behalten ihren
  bisherigen Modus. Die Beschriftung wird ausserdem als Inhalt verglichen,
  sodass ein gleich grosses Textobjekt mit anderen Buchstaben kein Ersatz ist.
- Eine gültige ausdrücklich geladene Vorlage bleibt für Vorschau, Download und
  Endauswahl die Bilduntergrenze, auch bei unvollständigem Beschreibungsinventar.
  Die sichere SVG-Prüfung bleibt vorgeschaltet. Die Vorlage ist dann ein
  manueller Entwurf mit offener Beschreibungsprüfung, kein bestätigtes Modell.
- Vorhandene Vorlagen und ihre lokalen Varianten können trotz unvollständiger
  Spracherfassung in die Suche eingehen. Die strukturelle Vorlagensicherung
  bleibt aktiv; freie Fremdformen behalten die normalen Inventarprüfungen.
  Das maschinelle Qualitätsurteil wird dadurch nicht umgangen.

Die bestehende fehlerhafte Ausgabedatei wird in dieser Untersuchung nicht
überschrieben. Nach Serverneustart schützt die aktuelle Auslieferung auch die
Vorschau und den Download eines vorhandenen Auftrags. Ein neuer erfolgreicher
Optimierungslauf ist damit noch nicht nachgewiesen.

## Prüfungen vorbereitet, nicht ausgeführt

`tests/test_incomplete_template_floor.py` steht unter `new`. Eingefrorene SVGs
und Beschreibung liegen unter `tests/fixtures/incomplete_template`.
Vorbereitet sind gültige Pixel-Schriftgrössen, alle acht Leitungssegmente,
verlorene bzw. geänderte Beschriftung sowie Vorlagenvorrang bei Vorschau,
Download und Endauswahl trotz offenem Inventar. Die Auswahlprüfung gibt dem
entstellten Kandidaten absichtlich bessere Messwerte: Die strukturelle
Sicherung muss ihn trotzdem ablehnen.

Zuerst `run_tests.bat new`, bei Grün `run_tests.bat rest`. Je Test fünf Minuten
inklusive Setup/Teardown; Blockaden protokollieren und übrige Tests fortsetzen.
Keine erweiterten Archiv-/Plan-B-Läufe, keine CI. Danach Webserver neu starten.
Der Agent erstellt keinen Commit; Branch `codex/protect-incomplete-description-template`.
Die Anwenderänderung an der bestehenden AC0160-Projekt-SVG bleibt erhalten.
