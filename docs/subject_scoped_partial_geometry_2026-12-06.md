# Eigene Subjekte und bekannte Geometrie bei Teilübersetzungen

## Umgesetzter Umfang

Die Diagnose des gespeicherten Auftrags zu `AC0222.jpg` zeigte eine leere
Achsenliste und die offenen Forderungen `symmetry,contact`. Ein fehlender
Punkt vor «Die Form ist …» verband die globale Aussage mit dem vorherigen
Linienbezug. Die anschliessende Teilübersetzung übersprang die geometrische
Vorprüfung. Die folgenden Änderungen enthalten keine Abfragen nach diesem
Dateinamen, keine festen Bildmasse und keine angepassten Bild-/SVG-Belege.

`subject_clauses` trennt explizite Subjekt-/Prädikataussagen mit unterstützten
Subjekten auch ohne Satzzeichen. Vorher genannte Linien bestimmen damit nicht
den Geltungsbereich einer anschliessenden Aussage über die Gesamtform.
Lokale Formsubjekte, Negationen, zitierte Beschriftungen und eingeschobene
Ausnahmen bleiben getrennt. Die originale Textstelle und ihre Offsets werden
als Beleg bewahrt; der Achsenbeleg nennt auch sein Subjekt. Eine eigene
globale Aussage und eine weitere lokale, noch nicht übersetzte Forderung
werden nicht länger zu einer einzigen Achsenaussage vermischt.
Dieselbe Abgrenzung schützt die bereits unterstützten Dreieckskontakte und
Elternanker davor, mit einer nachfolgenden Aussage oder deren Negation
vermischt zu werden.

Dies ist eine begrenzte grammatische Erweiterung mit bekannten Subjekten und
finiten Verben. Unbekannte Satzkonstruktionen, lokale Achsenbezüge, mehrere
gleichzeitige Achsen und geometrische Ausnahmen werden dadurch nicht als
allgemein gelöst ausgegeben. Die übrigen vollständigen Aussage-Datensätze aus
SCENE-CLAIM-COVERAGE-01 bleiben offen.

## Gemeinsame Prüfung der bekannten Bedingungen

`validate_known_geometry` prüft Inventarobergrenzen und bereits übersetzte
Beziehungen, Achsen, Richtungen und Formeigenschaften unabhängig von noch
offenen Aussagen. Die native Relationsprüfung kann dafür ausdrücklich nur
den kompilierten Teil prüfen. Ihr Standardmodus und die vollständige
Beschreibungsprüfung weisen offene Beziehungen weiterhin zurück.

Mehrdeutig zugeordnete Dreiecksattribute werden dabei nicht erfunden:
Die Teilprüfung bindet sie nicht zusätzlich an beliebige Dreiecke.
Unabhängig verstandene Achsen und Kontakte bleiben trotzdem aktiv.
Widersprüchliche Mengen-/Vertragsangaben blockieren weiterhin die Prüfung.
Vorhandene spezielle Kreis-/Linien-Geometrieverträge bleiben ebenfalls aktiv.
Eine vollständige Migration sämtlicher Legacy-Stil-/Motivprüfer ist damit
nicht behauptet.

Die gemeinsame Teilprüfung wird verwendet für:

- neue native Vorschläge vor der Rasterbewertung, auch bei `partial`;
- die strukturelle Rangfolge gegenüber besseren Pixelwerten eines
  widersprüchlichen Vorschlags;
- den direkten GUI-/CLI-Suchweg mit ganzem Restbudget für bekannte Achsen,
  Diagonalen und die bereits unterstützten Anker, auch bei offenen Zusätzen;
- die freie Population sowie die Übernahme analytischer Entwürfe;
- wieder geladene Vorschau-Zwischenstände und die Veröffentlichung neuer
  manueller Vorschauen;
- die GUI-Übernahme normaler, Vorlagen- und geometrischer Ergebnisse sowie
  die Auswahl von Journal-/Vorschaukandidaten.

Historische Versuche bleiben erhalten. Ihre bekannte Geometrie wird getrennt
vom vollständigen Pass gewichtet; alte Rasterwerte oder gespeicherte Flags
ersetzen keine neue Prüfung. Ein geometrisch passender Zwischenstand wird
beim Eintreffen eines Vorschlags mit gebrochener bekannter Bedingung erhalten.
`known_geometry_error` und `rejected_known_geometry_error` unterscheiden den
aktuellen Stand von einem verworfenen Kandidaten.

Die zuletzt korrigierte Bild-Untergrenze einer ausdrücklich wiederverwendeten
Startvorlage bleibt erhalten. Eine solche Vorlage kann bei verletzter
Beschreibung als gekennzeichneter Warn-/Vergleichsstand erhalten bleiben;
sie wird nicht als neuer geometrisch konformer Erfolg zertifiziert.
Neue widersprüchliche Vorschläge dürfen sie nicht als gültige Verbesserung
ersetzen. Das ist keine automatische Reparatur alter Ergebnisdateien.

## Offene Kontaktforderung

Die in der Diagnose gemeldete freie Randkontaktformulierung wird durch diese
Änderung nicht automatisch übersetzt oder durch eine Dateinamenkorrektur
umgangen. Eine nun verstandene globale Achse darf deshalb trotzdem nicht
mehr verloren gehen. Die offene Kontaktforderung bleibt sichtbar und
verhindert weiterhin die vollständige Freigabe. Neue Kontakttypen und die
allgemeine Stil-/Subjektmigration bleiben eigene offene Aufgaben.

## Vorbereitete Prüfung und Status

`tests/test_partial_geometry_contract.py` enthält unabhängige Kompositionen
mit beiden Achsen, mehreren Satztrennern einschliesslich fehlendem Punkt,
lokalen/negierten/zitierten Aussagen, Textbelegen und gezielt gebrochener
Geometrie. Eine offene Kontakt- beziehungsweise Parallelitätsforderung darf
eine bekannte Achse oder Dreiecksspitze nicht deaktivieren. Alle vier
GUI-Übernahmewege werden mit vorgegebenen Messwerten geprüft, einschliesslich
eines unveränderten geometrisch passenden Vorstands. Die manuellen
Vorschautests protokollieren schlechte Versuche, ohne sie zu veröffentlichen.
Die neuen Gegenproben verwenden keine Katalogbilder und starten keine Worker.

Das neue Modul und direkt betroffene bestehende Prüfungen stehen in
`tools/manual_test_plan.json` unter `new`. Die GUI-Validierungsversion ist 19.
Den GUI-Server vor Verwendung des geänderten Codes neu starten.

Branch: `codex/subject-scoped-partial-constraints`. Alles bleibt uncommittet.
Keine Tests, Testkonvertierungen, Benchmarks oder CI gestartet oder abgewartet.
Eine erfolgreiche neue Konvertierung des gemeldeten Originals wird deshalb
nicht behauptet. Der Benutzer führt zuerst `run_tests.bat new --report` und
bei Grün danach `run_tests.bat rest --report` aus.
