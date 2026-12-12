# AC0204_S: Suche und manuelle Freigabe

## Änderungen zur Anwenderprüfung

- Vorhandene Starts mit passendem Inventar werden vor dem Bildvergleich nicht
  mehr wegen reparierbarer Beziehungen verworfen. Auch ihr importiertes Modell
  kann den lokalen Optimierer starten; eine Freigabe der Beschreibung folgt daraus nicht.
- Die vertikale Achse der Dreiecksgruppe wird bei nativen Vorschlägen geometrisch
  hergestellt, zusätzlich zur horizontalen Gesamtachse. Kreis und Griff gehören
  nicht zur vertikalen Gruppenachse.
- Vorlage oder exportierbarer Ergebnisstand können über die Oberfläche als gelungen
  bestätigt werden, ohne vorgängigen grünen Konvertierungslauf. Original, SVG und
  Beschreibung werden unter `artifacts/converted_images/approved-conversions`
  gesichert. Die Auswahl ist an den SHA-256-Wert des gespeicherten Original-PNGs
  gebunden und bleibt bei Umbenennung desselben Originals verwendbar.
- Eine ausdrückliche neue Vorlage hat Vorrang. Sonst wird die bestätigte SVG bei
  aktivierter Wiederverwendung für dasselbe Original gewählt. Ausschalten der
  Wiederverwendung bleibt möglich. Die Freigabe kann aufgehoben werden; gesicherte
  Versionen bleiben erhalten. Geänderte Archiv-SVGs werden nicht übernommen.
- Die manuelle Bestätigung ersetzt keine automatische Pixel-/Beschreibungsprüfung.
  Sie trainiert kein Modell und verspricht keine Verbesserung anderer Motive.

## Noch ausstehend

Keine Tests, Konvertierungen, Benchmarks oder CI gestartet. Nur Python-Syntax
statisch gelesen. Prüfungen stehen im manuellen Plan unter `new`.
Zuerst `run_tests.bat new`, bei Grün `run_tests.bat rest` ausführen.

Danach GUI neu starten. AC0204_S.jpg laden, eigene SVG als Vorlage laden und
«Vorlage als gelungen bestätigen» wählen. Dasselbe Original erneut laden, auch
unter anderem Namen: Bei aktivierter Wiederverwendung muss die bestätigte SVG
als Start erscheinen. Eine andere eigene Vorlage muss weiterhin Vorrang haben.
Freigabe aufheben und prüfen, dass sie nicht erneut automatisch ausgewählt wird.
Ergebnisfreigabe separat prüfen. Während einer Suche bleiben die Freigabeknöpfe
inaktiv. Je Prüfung fünf Minuten inklusive Setup/Teardown; blockierte Prüfung
protokollieren und mit den übrigen fortfahren.

Die Konvergenz von AC0204_S ist weiterhin am echten Lauf zu beurteilen. Eine
unveränderte Vorlage als Ergebnis ist kein Nachweis erfolgreicher Optimierung.
Original, Vorlage und Ausgabe vergleichen, insbesondere Kreisgrösse, Griffkontakt,
Dreiecksspitzen und Verlauf. Änderungen bleiben uncommittet.
