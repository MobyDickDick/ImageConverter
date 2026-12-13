# KATALOG-04: Beziehungen erhalten, offene Aussagen getrennt ausweisen

Branch `codex/katalog-04-relations`. Umsetzung und neue Tests zur manuellen
Prüfung vorbereitet; Änderungen uncommittet. Keine Tests, Konvertierungen,
Benchmarks oder CI gestartet. Die Gesamtaufgabe bleibt bis zur fachlichen
Quellenklärung und realen Nutzenabnahme offen.

## Relationsbilanz der sieben Entwicklungsfälle

Originale unmittelbar angesehen, gespeicherte SVG-Elemente und Texte gelesen.
Das ist eine Agentenannotation, kein unabhängiger menschlicher Audit.
[Maschinenlesbare Belege](katalog_04_relation_findings_2026-12-13.json) enthalten
die Original-/Text-/SVG-Hashes, Referenzquellen, historischen Fehlermeldungen
und SVG-Elemente mit Transformationsketten. `tools/audit_catalog_relations.py`
liest nur diese gespeicherten Daten; es startet keine Runtimeprüfung.

| Fall | Verstandene Beziehung / Original | Offene oder verletzte Aussage im gespeicherten Stand | Konsequenz |
|---|---|---|---|
| AC0202_M_sia | Links zwei Dreiecke mit gemeinsamer Spitze, rechts Quadrat mit Diagonalen; horizontale Verbindung zur gemeinsamen Spitze | Text verwendet zunächst gleichseitig und später gleichschenklig mit unterschiedlichem Achsenbezug; historisch `unresolved_triangle_attribute_scope`. SVG-Dreiecksspitzen (26.53477,11.12528) und (23.99103,7.03640) stimmen bereits vor ihrer gemeinsamen Transformation nicht überein; die freie Linie liegt bei y=23 | Attributbezug offen lassen; der bekannte gemeinsame Kontakt ist trotzdem verbindlich. Gleichseitig impliziert gleichschenklig: Die Wörter allein beweisen keinen mathematischen Widerspruch. Keine Geometrie aus der unklaren Referenz erfinden. |
| AC0224_M_sia | Links Quadrat mit Diagonalen und Griff nach rechts, rechts drei Dreiecke an einem gemeinsamen Verbindungspunkt | Zwei native Pfade beginnen bei (27.45,15), der dritte bei (28.002411,15). Die Verbindungslinie endet bei (27.508533,14.79112). Historisch `broken_relations` | Ein gemeinsamer exakter Anker ist nicht belegt; Strichüberdeckung ersetzt ihn nicht. Kandidaten-/Importproblem weiterführen, keine Kontakttoleranz erhöhen. |
| AC0722_1_L | Rotes beschriftetes Feld mit T und horizontalem Anschluss nach links | Referenz ersetzt Kreis durch Quadrat und dreht um 90°; Nachsatz nennt weiter die Symmetrieachse des Kreises. Historische Symmetrieübersetzung offen; gespeicherte Feldseiten 22.486 und 23 sind zudem ungleich | Referenz-/Geltungsbereich zuerst klären. Bekannte Feld-Anschluss-Verbindung weiter prüfen, Kreisachse nicht still auf ein Quadrat übertragen. |
| AC0901_L | Oben ein kleines beschriftetes Feld, darunter/seitlich Rahmen mit zwei nach unten laufenden Seiten | Platzhalter nennt generisch Kreis und Griff, die am Original so nicht vorliegen; historische Meldung fehlender Relationsobjekte | Quellenfehler vor Relationssuche behandeln. Kein erfundener Kreis als Reparatur. |
| WT_L | Hochkantiges Rechteck mit einer schrägen Verbindung von links unten nach rechts oben | Derselbe generische Kreis-/Griffnachsatz; historisch fehlende Relationsobjekte | Eigenständigen Rechtecktext fachlich freigeben. Keine Kreisbeziehung aus dem Nachsatz übernehmen. |
| AC0934_L | Kreis mit V und mittigem horizontalem Anschluss nach rechts | Platzhaltertext statt vollständiger Beschreibung; gespeichertes SVG ist ein Verlaufsrechteck ohne diesen Kreis | Sowohl Quelle als auch Kandidat unvollständig. Der historische fehlende Kreis ist kein Prüferfehler. |
| AC0242_L | Zwei vertikal angeordnete Dreiecke mit gemeinsamer Spitze; von dort waagerechte Verbindung zu einem schmalen Rechteck rechts mit schrägem Innenstrich | Platzhalter statt Objekterklärung; gespeichertes SVG enthält nur ein gedrehtes graues Rechteck | Vollständiges Inventar fachlich erstellen, danach Kontakt und Eigentümer prüfen. Kein Relationsfix an einem fehlenden Dreieckspaar vortäuschen. |

## Nachgewiesene allgemeine Verluststellen und Korrekturen

`rebind_inherited_scene` baute Szenen aus dem Varianten-/Zusatztext neu auf.
Bekannte generische Beziehungen des Referenztextes wurden nur dann behalten,
wenn der neue Text oder ein altes Primitive-Programm sie erneut lieferte.
Bei gleichem Inventar werden jetzt die vollständigen Relationsprädikate,
Diagonaleigentümer, Gruppen und Attribute eindeutig geerbter Objekte erhalten.
Textbelege behalten den Hash ihrer ursprünglichen Quelle. Gleiche Objektpaare
mit verschiedenen Ankern behalten beide Bedingungen und werden als mehrdeutiger
Variantenbezug markiert, statt einen der Anker stillschweigend zu wählen. Bei geändertem
Inventar bleibt die Beziehung mit ihrem Beleg zurückgestellt und ausdrücklich
unübersetzt; sie wird nicht an erfundene neue Objekte gebunden.

`scene_search_program` übersetzte generische Beziehungen auf die IDs des
Suchprogramms, hängte Diagonalen aber anschliessend mit den alten Szenen-IDs
an. Jetzt verwenden auch Diagonalen und Eigentümer dieselbe Zuordnung. Die
vorhandene Geometrieprojektion erhält dadurch ihre Eckbindungen bei
Verschiebung, Drehung und Skalierung auch mit anderen Programm-IDs. Es wurde
kein zweiter Fitter eingeführt. Unklar zugeordnete Dreiecksattribute erzwingen
keine Gleichseitigkeit; bekannte Kontakte bleiben im Programm.

Der gemeinsame `scene_relation_report` verwendet den vorhandenen unabhängigen
Relationsprüfer. Er führt `translation_status` (`ambiguous`, `unsupported`,
`bounded`) getrennt von `geometry_status` (`unchecked`, `violated`, `passed`).
Ein unbekannter nativer Darstellungsumfang wird nicht als geprüfte Verletzung
ausgegeben. Eine Mehrdeutigkeit kann gleichzeitig mit einem verletzten
bekannten Kontakt auftreten. Beschreibungshash und SVG-Hash binden den Bericht
an die tatsächlich geprüften Daten. `complete_semantic_certification` bleibt
ausdrücklich falsch; Farbe, Textdarstellung und Rasterqualität sind separate
Prüfungen. Dies vergibt keine vollständige Freitextfreigabe.

Die GUI-Ergebnisübernahme speichert den Bericht als `relation_check` im
Jobprotokoll. Bleibt nach Ablehnung der bisherige Kandidat erhalten, gehört
`relation_check` zu dessen SVG; der verworfene Bericht steht separat unter
`rejected_relation_check`. Bestehende Freigabegates bleiben verbindlich.
Der Bericht ist ein Protokollfeld, keine neue vollständige GUI-Prüfansicht.

## Konkrete Beschreibungsvorschläge zur fachlichen Prüfung

Diese Texte sind Vorschläge aus den angesehenen Originalen. Sie wurden **nicht**
in die Katalogtabellen übernommen. Farben, exakte Abmessungen und Buchstaben
sind bei der Freigabe am Original zu bestätigen.

- **AC0202_M_sia:** „Links zwei Dreiecke mit gemeinsamer Spitze; ihre übrigen
  Ecken liegen oberhalb bzw. unterhalb. Rechts ein Quadrat mit beiden
  Diagonalen. Eine horizontale Linie verbindet die gemeinsame Dreiecksspitze
  mit der Mitte der linken Quadratseite.“ Vor Übernahme entscheiden, ob beide
  Dreiecke gleichseitig sein müssen oder nur gleichschenklig. Die Achsen auf
  das gesamte Motiv bzw. allein das Dreieckspaar beziehen und getrennt benennen.
- **AC0224_M_sia:** „Links ein Quadrat mit beiden Diagonalen. Vom Mittelpunkt
  seiner rechten Seite führt eine horizontale Linie zu einem gemeinsamen
  Punkt. Dort berühren sich je eine Spitze dreier gleichschenkliger Dreiecke;
  ihre Grundseiten liegen oben, unten und rechts.“ Die Konstruktion muss
  diesen einen Punkt gemeinsam speichern; kein neuer Text behebt das alte SVG.
- **AC0722_1_L:** „Rechts ein rotes quadratisches Feld mit grauer Umrandung und
  dem hellen Buchstaben T. Von der Mitte der linken Seite führt ein grauer
  horizontaler Anschluss nach links. Die Feld- und Anschlussgeometrie ist
  bezüglich ihrer horizontalen Mittellinie symmetrisch; die Schrift ist von
  dieser Geometrieaussage ausgenommen.“ Quadrat und Symmetrieumfang fachlich
  bestätigen; der bisherige Kreisnachsatz würde vollständig ersetzt.
- **AC0901_L:** „Ein grauer Rahmen aus einer oberen waagerechten Linie und
  zwei seitlich nach unten laufenden Linien. Oben mittig liegt ein kleines
  rechteckiges Feld mit der Beschriftung ΔP. Die unteren Enden des grossen
  Rahmens reichen bis zum Bildrand; eine untere Rahmenlinie ist nicht
  sichtbar.“ Zeichenfolge und Überdeckung des oberen Rahmens bestätigen.
- **WT_L:** „Ein hochkantiges grau umrandetes Rechteck mit hellem
  horizontalem Hell-Dunkel-Verlauf. Ein breiter grauer schräger Strich
  verbindet die linke untere mit der rechten oberen Innenecke. Keine Schrift.“
- **AC0934_L:** „Ein hellgrauer Kreis mit grauem Rand. Im Kreis steht der
  dunkle Buchstabe V. Von seinem rechten Rand führt auf Höhe des Mittelpunkts
  eine graue waagerechte Linie nach rechts bis zum Bildrand.“
- **AC0242_L:** „Links zwei graue Dreiecke, die sich mit je einer Spitze in
  einem gemeinsamen Punkt berühren; ihre Grundseiten liegen oben und unten.
  Von diesem Punkt führt eine horizontale graue Verbindung zur Mitte der
  linken Seite eines schmalen Rechtecks rechts. Im Rechteck verläuft ein
  schräger Strich von links unten nach rechts oben.“ Ob dies eine exakte
  Eckdiagonale ist, am höher aufgelösten Original bestätigen.

## Vorbereitete Abnahme und Grenzen

Nur das neue Modul `tests/test_catalog_relations.py` steht in `new`.
Alle vorherigen Tests, einschliesslich KATALOG-03, gehören zu `rest`.
Vorbereitet sind Vererbung mit Herkunftsbelegen, geändertes Inventar,
unterschiedliche Anker desselben Objektpaares, Diagonaleigentümer und Gruppen,
andere Suchprogramm-IDs, konstruktive Eckbindung bei verschiedenen
Leinwandformaten sowie getrennte Berichte für offene/gebrochene Geometrie.
GUI-Tests prüfen die Bindung des Protokolls an das SVG und an den bei einer
Ablehnung beibehaltenen vorherigen Kandidaten.

Der Benutzer startet `run_tests_new.bat`, bei Grün `run_tests_rest.bat`
(Alias `run_test_rest.bat`, alternativ bestehende Webserver-Hintergrundaufsicht).
Fünf Minuten je Test inklusive Setup/Teardown; Blockaden protokollieren,
übrige Tests fortsetzen. Keine erweiterten Plan-B-/Archivläufe anhängen.

Nur Syntax-/JSON-/Diffkontrollen durch Codex. Offen bleiben die Testausführung,
die Freigabe der vorgeschlagenen Quelltexte, beliebige neue Anker-/Symmetrie-
formulierungen und geänderte Inventare mit eindeutigem Objektmapping sowie
die reale GUI-/CLI-Nutzenabnahme unter beiden Renderern und gleichen Budgets.
Die bisherigen KATALOG-01–03-Abnahmen werden dadurch nicht abgeschlossen.
