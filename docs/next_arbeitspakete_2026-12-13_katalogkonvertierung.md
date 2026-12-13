# Nächste Arbeitspakete aus dem 40-Bilder-Lauf

Stand: 13.12.2026. Diese Reihenfolge konkretisiert die vorhandene Roadmap
anhand der [Laufauswertung](diagnostics_40_run_review_2026-12-13.md) und ihrer
[Einzelbefunde](diagnostics_40_run_review_2026-12-13.json).
Alle sechs Pakete sind offen. Hier wird ausschliesslich Arbeit geplant.

## Ausgangspunkt und Reihenfolge

40 Messungen sind abgeschlossen; drei Exporte bestehen beide Renderer und
die vorhandene Runtime-Beschreibungsprüfung: AC0521_L, GE9001_2M und z_200.
37 Exporte scheitern, darunter 30 mit Beschreibungskonflikt. Die übrigen
sieben haben keinen gemeldeten Beschreibungskonflikt und scheitern an
Bildgates. Keine dieser Zahlen zertifiziert die gesamte freie Beschreibung
oder eine Katalogquote. Die 40 Fälle sind inzwischen bekannte Entwicklungsfälle.

| Reihenfolge | Paket | Ziel |
|---|---|---|
| 1 / P0 | KATALOG-01: Verlässliche Qualitätsanzeige | GUI, Diagnose und Exportstatus widersprechen sich nicht mehr |
| 2 / P0 | KATALOG-02: Beschreibungsquellen und Verweise | Prüffähige Eingaben herstellen; offene Angaben ausdrücklich erkennen |
| 3 / P0 | KATALOG-03: SVG-Inventar und Prüfer | Falschen Kandidaten von falscher Objekterkennung unterscheiden und den belegten gemeinsamen Fehler beheben |
| 4 / P0 | KATALOG-04: Beziehungen und Mehrdeutigkeiten | Verstandene Geometrie erhalten, widersprüchliche Aussagen sichtbar behandeln |
| 5 / P1 | KATALOG-05: Verbleibende Rasterfehler | Rendererabweichungen und geometrische Restfehler gezielt beheben |
| 6 / P1 | KATALOG-06: Reale Nutzenabnahme | Zusätzliche erfolgreiche Bilder bei festem Budget nachweisen |

Die Nutzenabnahme wird ab Paket 1 vorbereitet und begleitet jede Runtimeänderung;
Paket 6 bündelt den Abschluss. Paket 5 darf vorher anhand vorhandener Daten
diagnostiziert werden. Seine Implementierung folgt erst auf die erste belegte
Fehlerstufe. Die Reihenfolge begründet keine neue generelle Budgeterhöhung.

## KATALOG-01 · Verlässliche Qualitätsanzeige

**Beleg:** AC0100_L erreicht Vordergrund-IoU 0,86094 mit MuPDF, aber nur
0,77424 mit librsvg; AC0881_M 0,89785 bzw. 0,81622. Die GUI meldet dennoch
Pixelpass. Der Diagnose-Runner meldete bisher auch bei Qualitätsfehlern
`completed` und Abschlusscode 0.

**Auftrag:** Zuerst die bereits vorbereitete Runnerkorrektur prüfen und
übernehmen. Danach vom GUI-Text bis zum ausgewählten Export nachvollziehen,
welche Prüfung welchen Stand bewertet. Messabschluss, Pixelpass je Renderer,
Runtime-Beschreibungsprüfung und unabhängige fachliche Abnahme getrennt führen.
Ist eine Prüfung nicht vorhanden, ihren Status offen lassen. Derselbe SVG-Hash
muss Vorschau, Bewertung und Export miteinander verbinden.

**Lieferung:** Gemeinsame Statusdefinition und deren Anwendung auf GUI,
Diagnosezusammenfassung und Exportmeldung; Fallvergleich für beide oben
genannten Dateien. Kein zweiter konkurrierender Qualitätsprüfer.

**Abnahme:** Die beiden gespeicherten Renderer-Konflikte können keinen
vollständigen Qualitätsstatus „bestanden“ erzeugen. Ein fehlender zweiter
Renderer gilt als ungeprüft, ein fehlender Export als fehlende Ausgabe.
Ein tatsächlich beidseitig bestandener Export bleibt erfolgreich. Die
vorhandenen drei Pässe bleiben als Bestandskontrolle erhalten. Die teilweise
geprüfte Beschreibung darf keine vollständige Fachabnahme suggerieren.

**Einordnung:** Fortsetzung der vorbereiteten Berichtskorrektur und von
GUI-CONSTRAINT-STATUS-01. Die Runneränderung ist schon vorhanden und noch
nicht abgenommen; sie wird nicht erneut implementiert.

## KATALOG-02 · Beschreibungsquellen und Verweise

**Beleg:** Unter anderem AC0552_1_L verarbeitet einen verschachtelten Verweis
„Wie AC0551: Wie AC0150 …“ ohne prüfbares Inventar. Weitere Fälle wie
AC0536_1L_sia, btn_neutral und RepAus besitzen Platzhaltertexte. Ein fehlendes
Inventar ist belegt; sein Grund darf nicht pauschal dem Optimierer zugeordnet werden.

**Auftrag:** Alle 30 Fälle mit Beschreibungskonflikt zunächst lesend nach
Quellenfehler, nicht aufgelöstem Verweis, nicht unterstützter Formulierung,
mehrdeutiger Aussage oder möglichem SVG-/Prüferfehler aufteilen. Originaltext,
Quelltabelle, Variantenüberschreibung und tatsächlich verwendeten Workertext
festhalten. Variantenänderungen beim Auflösen von Referenzen erhalten;
Textinhalt in Beschriftungen nicht versehentlich ändern. Fehlende Ziele,
Zyklen und nicht geometrisch beschreibende Platzhalter ausdrücklich ausweisen.

**Lieferung:** Befundliste für die 30 Fälle, Herkunftskette je Verweis und
allgemeine Korrektur der nachgewiesenen Auflösungslücke. Für echte Datenlücken
eine gesonderte Liste konkreter Beschreibungsvorschläge zur fachlichen Prüfung.
Keine stillschweigende Erfindung von Objekten aus dem Dateinamen.

**Abnahme:** AC0552_1_L besitzt eine nachvollziehbare vollständige Referenzkette
oder eine präzise Meldung zur ersten offenen Stelle. Eigene Variantenangaben
und zitierte Beschriftungen bleiben erhalten. Äquivalente Formulierungen und
mehrstufige Verweise werden gemeinsam behandelt; unauflösbare Verweise und
Platzhalter können keinen vollständigen Beschreibungsvertrag erhalten.
GUI und CLI protokollieren ihre tatsächlich verarbeiteten Texte samt Hash.

**Einordnung:** Konkreter Teil von DESCRIPTION-SCENE-01 und
SCENE-CLAIM-COVERAGE-01. Ein Parserfix ist von einer fachlichen Textkorrektur
zu trennen; die Häufigkeit `description_mismatch` allein entscheidet das nicht.

## KATALOG-03 · SVG-Inventar und Prüfer

**Beleg:** GE1000_L meldet `logical_object_count:square:1:0`, SE0071 einen
fehlenden Kreis und AC0820_L eine abweichende Gesamtzahl. Bei AC0521_L wurde
die Vorlage historisch wegen `logical_object_count:line:6:64` abgelehnt,
während die neue Ausgabe inzwischen beide Rendererprüfungen besteht.
Diese Meldungen beweisen eine Abweichung, aber noch keinen fehlerhaften Prüfer.

**Auftrag:** Für jeden gewählten Entwicklungsfall drei Inventare gegenüberstellen:
sichtbares Soll am Original, aus dem Text abgeleitetes Soll und aus dem
nativen SVG erkanntes Ist. Zugehörige SVG-Elemente und Transformationen
zuordnen. Bei Gleichwertigkeit von Pfad und Grundform dieselbe sichtbare
Geometrie erkennen; Zeichenbefehle und geometrische Objekte nicht gleichsetzen.
Nur den nachgewiesenen gemeinsamen Fehler in Import, Erkennung oder
Kandidatenerzeugung beheben.

**Lieferung:** Unabhängig nachvollziehbare Inventarannotation für GE1000_L,
SE0071 und AC0820_L; Gegenüberstellung der alten und neuen AC0521_L-Ausgabe;
allgemeine Korrektur samt präzise benanntem Darstellungsumfang.

**Abnahme:** Ein unabhängig korrektes Quadrat, ein Kreis und ein markiertes
Rechteck werden in den tatsächlich unterstützten nativen SVG-Darstellungen
unter Verschiebung, Skalierung und Rotation richtig gezählt. Bewusst fehlende,
zusätzliche oder doppelte Teile werden abgelehnt. Ein geschlossenes Rechteck
aus vier Linien wird nicht ohne geometrischen Nachweis als Quadrat anerkannt.
Unbekannte Darstellungen bleiben ungeprüft. Keine Ausnahmen für Bildnamen,
keine Lockerung der Objektzahl oder Rastergrenzen.

**Abhängigkeit:** Die Solltexte müssen durch Paket 2 geklärt sein. Ein gültiger
Text und ein nachweislich falsches SVG führen zur Kandidatenkorrektur, nicht
zur Anpassung des Prüfers an das falsche Ergebnis.

## KATALOG-04 · Beziehungen und Mehrdeutigkeiten

**Beleg:** AC0202_M_sia meldet `unresolved_triangle_attribute_scope`,
AC0224_M_sia `broken_relations`, AC0722_1_L eine unübersetzte Symmetrie.
Bei AC0901_L, WT_L, AC0934_L und AC0242_L fehlen bezogene Objekte.
AC0202_M_sia nennt unterschiedliche Dreiecksattribute; die beabsichtigte
Eigenschaft darf nicht stillschweigend geraten werden.

**Auftrag:** Nach geklärtem Inventar Textbelege eindeutig den betroffenen
Objekten und Beziehungen zuordnen. Kontakte, Diagonalen, Eigentümerschaft
und Symmetrie in den vorhandenen gemeinsamen Szenenvertrag übertragen.
Verstandene Bedingungen bei Import, Wiederverwendung, Skalierung und Suche
konstruktiv erhalten. Für widersprüchliche oder unbekannte Aussagen getrennt
„mehrdeutig“, „nicht unterstützt“ und „geprüft verletzt“ ausweisen.

**Lieferung:** Nachvollziehbare Relationsbilanz für die genannten Fälle und
allgemeine Korrekturen an den belegten Verluststellen. Fachlich nötige
Textentscheidungen als konkrete Vorschläge dokumentieren.

**Abnahme:** Ein korrekt verbundener Referenzkandidat besteht; eine gelöste
Verbindung, ein falscher Eigentümer oder eine gebrochene bekannte Achse
scheitert unabhängig von SVG-IDs und Reihenfolge. Eine offene Zusatzangabe
darf bereits verstandene Beziehungen nicht aus der Suche entfernen.
Formsymmetrie und Farbverlauf bleiben getrennt. Mehrdeutigkeit blockiert
eine vollständige Freigabe, erzwingt aber keine erfundene Konstruktion.

**Einordnung:** Umsetzungsteile von SCENE-PARENT-ANCHORS-02,
SEARCH-KNOWN-CONSTRAINTS-01, RELATION-FIT-01 und SYMMETRY-CONTRACT-01.
Die neue Liste ersetzt diese allgemeinen Anforderungen nicht.

## KATALOG-05 · Verbleibende Rasterfehler

**Beleg:** AC0100_L, SE0024, AC0838_L, AC0881_M, DLG0002, DLG0030 und
AR0081 scheitern ohne gemeldeten Beschreibungskonflikt an Bildgates.
Die ersten und vierten Fälle zeigen insbesondere Rendererabweichungen.
Der allgemeine Grössenoperator wurde bereits in acht Vorlagenfortsetzungen
eingesetzt und meldet in sieben Übernahmen. Seine blosse Nichterreichbarkeit
ist daher keine allgemeine Erklärung mehr.

**Auftrag:** Für diese sieben Fälle den jeweils ersten relevanten Fehler
zwischen SVG-Darstellung, Renderer, Geometrie, Schrift und Farbe lokalisieren.
Zuerst denselben unveränderten Kandidaten mit beiden Renderern vergleichen,
dann eine einzelne belegte Geometrie- oder Darstellungsänderung untersuchen.
Teilregionen, Kontaktpunkte, Strichbreiten, tatsächliche Vorschläge und deren
Ablehnung bzw. Übernahme ausweisen. Bei geeigneter Konstruktion prüfen, ob
die Rangfolge Kandidaten mit besserem unabhängigem Ergebnis verliert.

**Lieferung:** Sieben Restfehlerdiagnosen, nach gemeinsamer Ursache gruppiert,
und die Korrektur der grössten belegten gemeinsamen Ursache. Die vorhandene
native Teilformskalierung wird weiterverwendet; kein paralleler neuer Fitter
ohne nachgewiesene Lücke.

**Abnahme:** Zusätzliche reale Pässe in der betroffenen Gruppe bei unveränderten
beiden Renderergrenzen und gleichem Suchbudget. Bestätigte Korrekturen müssen
über einen zweiten geeigneten Fall bzw. eine andere zulässige Familie
übertragen werden. Bekannte Pässe dürfen nicht verloren gehen. Liefert die
Diagnose keine gemeinsame Ursache, wird keine pauschale Suchzeitverlängerung
als Lösung ausgegeben; der jeweils nächste begründete Schritt bleibt offen.

## KATALOG-06 · Reale Nutzenabnahme

**Auftrag:** Ab dem ersten Runtimepaket Quelle, Beschreibung, Vorlage,
Historienzustand, Runtime, Rendererumgebung, Seed und Budget versionieren.
Die jetzigen 40 Fälle sind die Entwicklungs-/Regressionsmenge; ihre Ergebnisse
nicht als unbekannte Prüfung ausgeben. Vor weiteren Anpassungen zulässige
andere reale Familien zur Übertragbarkeitsprüfung festlegen. Bestehende
versiegelte Reserven bleiben gesperrt.

**Lieferung:** Vom Benutzer startbarer gepaarter Vorher-/Nachher-Ablauf mit
drei Wiederholungen je Vergleichsfall. GUI mit Vorlage, CLI und eigenständige
Rekonstruktion getrennt bilanzieren; ungleiche Renderbudgets nicht als
identischen Algorithmusvergleich ausgeben. Fehler und fehlende Ergebnisse
bleiben im Nenner. Die drei bisherigen Pässe sind explizite Verlustkontrollen.

**Abnahme:** Mehr beidseitige Raster-/Runtime-Vertragspässe bei höchstens
gleicher Gesamtzeit und ohne verlorene bisherige Erfolge, bestätigt an den
vorab getrennten zulässigen Prüffamilien. Zeit bis zum ersten bestätigten
Export, Gesamtzeit einschliesslich Vorbereitung/Laden sowie Median/p95
getrennt angeben. Unabhängige fachliche Vollständigkeit zusätzlich prüfen
und ihren Umfang benennen. Fehlt ein Beleg, bleibt der entsprechende
Qualitätsgewinn offen. Erst ein später separat vom Benutzer gestarteter
breiter Kataloglauf kann eine neue Gesamtzahl liefern.

**Einordnung:** Konkretisierung von CATALOGUE-BENEFIT-01. Die unveränderte
40er-Baseline bleibt erhalten. Neue Beschreibungen oder reparierte Quellen
bilden einen getrennten Vergleichsarm; ihr Nutzen wird nicht als reiner
Runtimegewinn ausgegeben.

## Durchführung und Prüfstatus

Als nächste Umsetzung KATALOG-01 beginnen; danach KATALOG-02. Für jedes
Paket einen eigenen Branch verwenden und Änderungen uncommittet vorlegen.
Keine Tests, Testkonvertierungen, Benchmarks oder CI durch Codex starten.
Nur neue Testfunktionen des jeweiligen Pakets in `new`, Bestand in `rest`.
Der Benutzer startet `run_tests_new.bat`, bei Grün `run_tests_rest.bat`.
Je Test gelten fünf Minuten inklusive Setup/Teardown; Blockaden protokollieren
und die übrigen fortsetzen. Keine zusätzlichen Plan-B-/Archivläufe anhängen.

Für diesen reinen Planungsauftrag wurden keine Testfälle hinzugefügt;
`new` ist deshalb leer. Die drei noch offenen Berichtskorrekturtests des
vorigen Auftrags bleiben als Bestand in `rest` enthalten. Die Planung
schliesst weder diese Abnahme noch ein Runtimepaket ab. Die bestehenden
uncommitteten Korrekturen bleiben erhalten.
