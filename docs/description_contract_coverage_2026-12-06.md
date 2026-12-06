# Warum ein grüner Testlauf noch keine beschreibungstreue Konvertierung belegt

## Konkrete Belege und allgemeine Ursache

Der vom Benutzer ausgeführte neue Testlauf
`.tmp/manual-tests/20261206-155634-7e825aed/new/summary.json` meldet
341 bestandene und einen übersprungenen Test. Er liegt vor den Änderungen
dieses Dokuments. Sein Grün besagt, dass die dort ausgewählten Prüfungen
bestanden wurden. Die folgende Sprach-/Suchkombination war nicht abgedeckt.

Der gespeicherte GUI-Auftrag
`artifacts/gui/20ec367673774c3fb9f60fd35a8c969b/job.json` enthält die vollständige
aktuelle Beschreibung von `AC0202_L_sia.jpg`, einschliesslich
«Die Form ist (bis auf den Farbverlauf in den Dreiecken) symmetrisch in Bezug
auf eine horizontale Symmetrieachse.» Die Beschreibung wurde also übergeben;
ein verlorenes XML-Update ist hier nicht die Erklärung.

Sein `geometric-draft.json` weist nach 177 Bewertungen aus:

- `symmetry_axes: []`, `uncompiled_relations: ["symmetry"]` und
  `translation_status: "needs_review"`;
- Inventar: zwei Dreiecke, ein Quadrat, ein Griffstrich und zwei Diagonalen;
- Beziehungen: zwei eigene Diagonalen und eine gemeinsame Dreiecksspitze;
- **keine** Beziehung zwischen Griff und Quadrat und keine gebundene
  Aussage zur Richtung dieses Griffs;
- `passed: false`, `model_confirmed: false`, aber `result: true`.

Die GUI hat einen Entwurf mit `quality: "warning"` und
`description_error: "primitive_relation:description_scene:uncompiled_relations:symmetry"`
behalten. Das ist kein protokollierter erfolgreicher Gesamtpass. Für den
Benutzer bleibt trotzdem eine Konstruktion sichtbar, die seine Anforderungen
kaum umsetzt. Weitere Aufträge mit derselben Beschreibung enden mit Fehlern;
einzelne Abläufe mit manuellen Abbrüchen werden nicht als vollständige Suche
ausgegeben.

Die Achsenerkennung deutete das Wort «Dreiecken» in der eingeschobenen
**Farbausnahme** als lokalen geometrischen Geltungsbereich. Dadurch blieb die
globale Achse unübersetzt und der direkte durchgehende GUI-Suchweg ungewählt.
Die normale Modellphase lief laut `console.log` mit 25 Sekunden Teilbudget und
meldete nach etwa 1,6 Sekunden keine gültige Konstruktion. Die allgemeine
Suche lieferte einen teilweisen Entwurf. Diese gespeicherten Werte belegen
keine vollständige Ausschöpfung der gewünschten vier Minuten.

Zwei weitere allgemeine Lücken sind im Code sichtbar: Der allgemeine
Programmaufbau kann ein Inventar samt wenigen übersetzten Beziehungen als
`bounded` einstufen, obwohl andere Sätze gar keinen Vertragsdatensatz
erhalten. Ausserdem überspringen `measure` und `candidate_rank` die strenge
Geometrie-Vorprüfung für teilweise übersetzte Verträge. Die vollständige
Endfreigabe bleibt gesperrt, aber verstandene Vorgaben erhalten dann zu wenig
Einfluss auf Vorschläge, Rangfolge und sichtbare Zwischenstände.

## Jetzt lokal korrigierter begrenzter Teil

Die allgemeine Achsenerkennung trennt eingeschobene Farbausnahmen vom
geometrischen Geltungsbereich. Dies gilt unabhängig von Dateinamen, Formmassen
und Achsenrichtung, für Farbe, Farbverlauf und Transparenz. Der ursprüngliche
Text samt Offsets bleibt als Beleg erhalten. Die Farbe des Spiegelpartners
wird nicht kopiert. Eine ausdrücklich lokale Formsymmetrie und geometrische
Ausnahmen werden weiterhin nicht zu globaler Symmetrie umgedeutet.

Vorbereitete Gegenproben in `tests/test_general_scene_constraints.py` behandeln
beide Achsenrichtungen, mehrere Farbausnahmen, unveränderte Textbelege,
unabhängige native Prüfung einer beschädigten horizontalen Spiegelung und
weiterhin unvollständige lokale/geometrische Ausnahmebezüge. Das Modul steht
bereits vollständig in Stufe `new`. Die GUI-Validierungsversion ist erhöht;
der laufende GUI-Server muss neu gestartet werden, damit er den geänderten
Python-Code lädt.

Diese Korrektur bindet nicht automatisch den Griff an das Quadrat. Sie ist
keine Abnahme der gemeldeten Konvertierung und keine allgemeine Lösung der
gesamten Freitextübersetzung. Bilder, Beschreibungstexte und bestehende
Konvertierungsartefakte wurden nicht angepasst.

## Verbindliche nächste Aufgaben

Die Forderungen sind in DESCRIPTION-SCENE-01, SYMMETRY-CONTRACT-01 und
RELATION-FIT-01 bereits enthalten. Die folgenden ausführbaren Teilpakete
konkretisieren deren bisher zu grobe Abschlusskriterien. Sie bleiben offen.

1. **SCENE-CLAIM-COVERAGE-01 (P0, nächster Schritt):** Jede positive fachliche
   Aussage erhält Textbeleg, Bezugsobjekte, Übersetzungsstatus und zuständigen
   Prüfer. Dies betrifft ausdrücklich auch Besitz/Zugehörigkeit, Richtung,
   Farbe und den Unterschied zwischen Form- und Farbsymmetrie. Nicht
   verstandene Aussagen bleiben als offen sichtbar; ein vollständiges
   Inventar reicht nicht für `bounded`. Beginnen mit zusammengesetztem
   Elternobjekt plus Griff sowie getrennt formulierten Richtungs- und
   Farbsätzen. Abnahme: unabhängige Kompositionen und gleichbedeutende
   Formulierungen erzeugen dieselben Beziehungen; jeder absichtlich
   ununterstützte Zusatz verhindert eine fälschlich vollständige Übersetzung.
2. **SCENE-PARENT-ANCHORS-02 (P0):** Eltern-/Kindzugehörigkeit und seitliche
   Anbindung allgemein kompilieren, einschliesslich «besteht aus», «mit» und
   Wiederverweisen wie «der Griff der … geht nach …». Rechteck, Quadrat,
   Kreis und Ellipse verwenden gemeinsame geometrische Anker, keine neuen
   Motivfitter. Lage und Länge bleiben Bild-/Suchparameter. Abnahme: vier
   Richtungen, gedrehte/verschobene Kompositionen und unterschiedliche
   Elternformen; abgetrennter Griff, falsche Seite und falscher Eigentümer
   werden unabhängig abgelehnt. Bei mehreren möglichen Eltern nicht raten.
   Ein zusätzlicher Kontakt des freien Griffendes wird nur bei entsprechendem
   Beleg gefordert, nicht aus einem bekannten Beispiel erfunden.
3. **SEARCH-KNOWN-CONSTRAINTS-01 (P0):** Alle verstandenen Bedingungen auch
   dann konstruktiv erhalten und unabhängig prüfen, wenn andere Aussagen
   noch offen sind. Gleiches Verhalten für neue Parameter, importierte SVGs,
   Historie, Vorlagen, analytische Starts und sichtbare Zwischenstände.
   Offene Aussagen blockieren weiterhin den vollständigen Pass. Abnahme:
   Eine bekannte Achse plus unübersetzte Zusatzrelation darf niemals eine
   gebrochene Achse als besseren gültigen Entwurf auswählen; fehlende oder
   zusätzliche Elemente und gelöste Kontakte bleiben unterscheidbar.
4. **GUI-CONSTRAINT-STATUS-01 (P0):** Erfüllte, verletzte und noch nicht
   verstandene Anforderungen verständlich anzeigen. «Symmetrie noch nicht
   verstanden» von «Symmetrie geprüft und verletzt» unterscheiden. Ein
   Entwurf mit verletzter bekannter Geometrie darf keinen geometrisch
   konformen Zwischenstand verdrängen. Nicht übersetzte Benutzeraussagen
   nicht pauschal als falsche Beschreibung erklären. Abnahme über echte
   GUI-Ergebnisübernahme und Wiederladen, einschliesslich alter Warnentwürfe.
5. **SCENE-COMPOSITION-ACCEPTANCE-01 (P0, Abschluss der obigen Pakete):**
   Mindestens drei unabhängig entworfene generische Kompositionen mit
   verschiedenen Elternformen und Achsen; je Textvarianten, asymmetrische
   Farben sowie gezielte Beschädigungen jeder einzelnen Vorgabe. Gemeinsamen
   Vertrag von GUI/CLI über Konstruktion und Rangfolge bis zur tatsächlichen
   Ergebnisdatei prüfen. Regionale Grössenfehler und vollständigen
   Vorher-/Nachher-Abgleich aller Anforderungen berichten. Das beanstandete
   Original ist danach eine offengelegte Regression, kein Ersatz für die
   unabhängigen Kompositionen. Reale Qualitätsabnahme bleibt offen, bis diese
   vom Benutzer ausgeführt und geprüft wurde.

## Arbeits- und Prüfstatus

Branch: `codex/description-contract-coverage`. Änderungen bleiben uncommittet.
Keine Tests, Testkonvertierungen, Benchmarks oder CI-Läufe gestartet oder
abgewartet. Der Benutzer führt zuerst `run_tests.bat new` und bei Grün
`run_tests.bat rest` aus. Keine zusätzlichen Plan-B- oder Timeout-Testläufe.
Die neuen Testfälle sind vorbereitet; ein grüner Lauf dieses Standes und eine
erfolgreiche Konvertierung des Originals werden nicht behauptet.
