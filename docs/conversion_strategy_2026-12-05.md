# Konvertierungsstrategie nach der Prüfung vom 5.12.2026

Die stockende Konvertierung von `AC0204_M_sia.jpg` hat eine belegbare Ursache
vor der Feinoptimierung: Die allgemeine Suche variiert ein falsches
Forminventar. Mehr Versuche innerhalb dieses Inventars können die verlangte
Konstruktion nicht herstellen. Daneben fehlen im allgemeinen Entwurfspfad
gekoppelte Beziehungen. Die Roadmap priorisiert deshalb gemeinsame
Szenenübersetzung, gültige Konstruktionen und messbaren Suchnutzen.
Dieser Schritt ändert ausschliesslich Dokumentation und Prioritäten.

## Befund für die tatsächlich gemeinte Datei

Das Original ist 40 × 30 Pixel gross. Links sind ein quadratischer Kopf mit
zwei Diagonalen und ein Griff zu sehen; rechts zwei Dreiecke mit gemeinsamer
Spitze am Griffende. Die gespeicherte Beschreibung nennt eine «quadratische
Kelle», «Die Diagonale des Quadrats», zunächst «Zwei gleichschenklige Dreiecke»
und später «die spitzen Ecken der drei Dreiecke». Diese letzte Mengenangabe
ist widersprüchlich beziehungsweise mehrdeutig. Sie sollte als solche
sichtbar werden; sie ist keine belastbare zusätzliche Objektdeklaration.

Die vorhandenen GUI-Dateien wurden nur gelesen, keine neuen Konvertierungen,
Renderings, Tests oder Benchmarks gestartet:

| Gespeicherter Lauf | Suchphase | Renderauswertungen | Übernommene Verbesserungen | Vordergrund-IoU | Freigabe |
| --- | ---: | ---: | ---: | ---: | --- |
| `26f64c1b6c3e4cb6993407671a269da9` | 219,797 s | 3.878 | 29 | 0,38051 | nein |
| `ad671cc67680408a8f454f1c7f24124f` | 219,765 s | 3.795 | 24 | 0,42769 | nein |
| `03d17dd278ad4b42b3d0494a6f8a65c8` | 223,885 s | 2.481 | 32 | 0,37244 | nein |

Quelle: jeweils `artifacts/gui/<Lauf>/geometric-draft.json`, Feld
`pixel_quality.foreground_iou` und `improvement_history`. Die Zeiten betreffen
die Entwurfssuche, nicht den gesamten GUI-Auftrag. Der erste Auftrag meldet
245,4 Sekunden Gesamtdauer. Sein gespeicherter `seed_retry`-Stand nennt neun
Anläufe, den mittleren Tabellenlauf als besten und eine durch Serverende
unterbrochene Fortsetzung. Das ist eine gespeicherte Zustandsmeldung, keine
Aussage über einen jetzt aktiven Prozess. Auch der beste Wert liegt weit
unter der bestehenden IoU-Grenze 0,85. Der unabhängige Renderer meldet für
diesen Stand ebenfalls nur 0,42827.

Im letzten Lauf sind alle 42 protokollierten Modellversuche `unsupported`.
Der vorgeschaltete beschreibungsgebundene Registrierungsweg verwirft neun
Startkandidaten ohne Renderauswertung (`no_valid_candidate`). Danach arbeitet
die allgemeine Suche bis zum Zeitlimit weiter. Das ist eine andere Fehlerstufe
als eine beinahe korrekte Geometrie, die nur noch bessere Farben benötigt.

Die gespeicherte `geometric-draft.svg` enthält **einen Kreis, drei Dreiecke
und eine Linie**, zusätzlich den Hintergrund. Quadrat und beide Diagonalen
fehlen. Dieselbe Konstruktion erscheint bereits im ersten protokollierten
Versuch. Viele Verschiebungen und Farbänderungen daran sind tatsächlich
unterschiedliche Versuche, aber kein Weg zum richtigen Inventar.

Der letzte Bericht enthält 19.459 eingelesene historische Beobachtungen und
2.445 Parameterbeobachtungen dieses Laufs. Fehlende Historiennutzung allein
erklärt den Stillstand also nicht. `distinct_rasters` enthält bereits geladene
Historie und darf nicht als Anzahl neuer Renderings dieses Laufs ausgegeben
werden. Auch die 32 Übernahmen verbessern einen numerischen Rang; sie belegen
keine vollständige Rekonstruktion.

## Wie dieser Fehler in der allgemeinen Pipeline entsteht

Die Codelektüre passt zu den gespeicherten Ergebnissen:

- [`description_object_limits`](../src/iCCModules/imageCompositeConverterRepresentation.py)
  gewinnt Objekte aus einzelnen Sprachmustern. «quadratische Kelle» und der
  Genitiv «des Quadrats» ergeben hier keinen erkannten Quadratkopf. Ohne
  solchen Beleg wird «Kelle» als Kreis mit Griff erweitert. Die spätere
  bestimmte Referenz auf «drei Dreiecke» erhöht die erkannte Dreieckzahl auf
  drei; der Widerspruch zur ersten Mengenangabe wird nicht aufgelöst.
- [`declared_program`](../src/imageConverterDraftSearch.py) übernimmt diese
  Objektzahlen. Ausser der vorhandenen begrenzten Kreis-/Linienkopplung
  erzeugt dieser Weg ein Programm mit leeren `relations` und `paint_claims`.
  Erkannte Worte sind damit noch kein vollständiger Konstruktionsvertrag.
  Der engere [`scene_program`](../src/iCCModules/imageCompositeConverterSceneProgram.py)
  unterstützt Diagonalen und freie zusammengesetzte Beschreibungen nicht
  allgemein. Der Entwurfspfad kann dennoch mit dem abgeleiteten Inventar
  fortsetzen.
- Die allgemeine Suche variiert Geometrie, Anordnung und Farbe der so
  deklarierten Objekte. Sie hat bereits Rastervorschläge, mehrere Startwerte,
  lokale und breite Änderungen, Verlustoptimierung, Historie und Duplikaterkennung.
  Diese Bausteine reparieren keine falsche Sprachübersetzung. Auch eine
  Objektprüfung gegen dasselbe falsch abgeleitete Inventar erkennt den
  ursprünglichen Verständnisfehler nicht zuverlässig.

Die geringe Auflösung und JPEG-Kanten erschweren zusätzlich das Schätzen
dünner Linien und kleiner Kontaktpunkte. Ihr Anteil an der Laufzeit und am
Restfehler wurde hier nicht isoliert gemessen. Sie erklären nicht, warum das
Quadrat im Suchprogramm durch einen Kreis ersetzt wurde. Eine Aussage, dass
der Fall grundsätzlich unlösbar sei, wäre ebenfalls nicht belegt.

Wichtig für die Einordnung: Der frühere
[Variationsaudit](variation_optimization_audit.md) betrifft `AC0204.jpg`, der
[Vier-Minuten-GUI-Nachweis](gui_full_search_time.md) `AC0204_M.jpg`.
Die dortigen IoU-Werte 0,82090 beziehungsweise etwa 0,73 dürfen nicht als
Fortschritt von `AC0204_M_sia.jpg` gelesen werden. Ähnliche Dateinamen sind
keine identischen Messfälle.

## Ergänzende Prüfung: Abdeckung der Positionssuche

Die Nutzerbeobachtung betrifft eine eigene Schwäche, auch bei richtigem
Inventar: Die allgemeine Suche weist keine systematische Positionsabdeckung
nach. In `free_candidates.random_layout` werden Objektmittelpunkte zufällig
zwischen 8 % und 92 % der Bildbreite/-höhe, Grössen zwischen 6 % und 70 % und
Winkel zufällig gewählt. Weitere Änderungen können diesen Anfangsbereich
verlassen; die Randbereiche sind damit nicht grundsätzlich unerreichbar.
Es gibt aber keinen geplanten Durchgang durch alle zulässigen Ortsbereiche.

Die lokale Suche verändert jeweils eine Koordinate um einen vorhandenen
guten Stand mit sechs Schrittweiten von 0,04 bis 0,000125 des normierten
Parameterbereichs. Vollständige Besuche aller Parameter mit beiden Vorzeichen
sind etwas anderes als vollständige Positionsabdeckung. Rund 80 % der
Strategieentscheidungen entfallen bei vorhandenem Zwischenstand auf lokale
Suche, rund 20 % auf freie Vorschläge; das Verhältnis ist zufällig, keine
garantierte Quote pro Lauf. Mehrere gemeinsam nötige Verschiebungen können
deshalb ausbleiben, wenn jeder einzelne Zwischenschritt zunächst schlechter ist.
Quellen: [`DraftSearch`](../src/imageConverterDraftSearch.py) und
[`SearchCycle`](../src/iCCModules/imageCompositeConverterSearchCycle.py).

Bei kontinuierlichen Positionen gibt es unendlich viele Möglichkeiten. Selbst
ein vollständiges Pixelraster für mehrere unabhängig bewegte Objekte wächst
kombinatorisch; Winkel, Grössen und Farbe kommen hinzu. Die Anforderung lautet
deshalb: **den zulässigen Suchraum bei ausgewiesener Auflösung systematisch
abdecken und die verbleibenden Lücken offenlegen**. Eine zufällige Wolke oder
ein Parameter-Rundlauf darf nicht als vollständige Suche bezeichnet werden.
Unzureichende Abdeckung ist auch kein Beweis, dass keine passende Lösung existiert.

## Ergänzende Prüfung: Formsymmetrie unabhängig von Farbe und Achsenzahl

Die Angabe «die Form ist bezüglich einer horizontalen Symmetrieachse
symmetrisch» ist bisher keine allgemein durchgesetzte Szeneneigenschaft.
Es gibt begrenzte Unterstützung für Kreis-/Linienkonstruktionen mit wenigen
vollständigen Satzmustern und für bestimmte am Rechteck verankerte Linien.
Der engere Szenenübersetzer weist andere Symmetrieangaben zurück; der
allgemeine Entwurfspfad kann danach mit Objektzahlen und leeren Beziehungen
weiterarbeiten. Auch das spezialisierte Zweiwegventil besitzt einen eigenen
engen Beschreibungsvertrag. Daraus folgt keine allgemeine Unterstützung
dieser Angabe bei beliebigen Formen. Ein erkanntes Wort allein genügt nicht.

Künftig wird eine horizontale Achse `y = a` als verbindliche Geometriebeziehung
geführt: Jeder Punkt `(x, y)` besitzt das Spiegelbild `(x, 2a - y)`.
Die Achsenlage wird aus Beschreibung und Raster bestimmt, nicht pauschal
auf die Bildmitte gesetzt. Eine Form kann sich selbst spiegeln oder einen
Partner besitzen; es dürfen dadurch keine zusätzlichen Objekte entstehen.
Bei links/rechts angeordneten Ventildreiecken kann jedes Dreieck selbst
horizontal symmetrisch sein. Ein als horizontal beschriebener Griff auf der
gemeinsamen Achse bleibt dort, während Länge und gemeinsame Lage variieren.

Diese Beziehungen müssen bereits Startvorschläge, gemeinsame Verschiebungen,
lokale Optimierung und Vorlagenänderungen erhalten. Eine zulässige Hälfte
beziehungsweise die unabhängigen Parameter werden optimiert, die abhängigen
Punkte daraus abgeleitet. Die ausgegebene native Geometrie wird unabhängig
auf Spiegelung geprüft.

**Formsymmetrie verpflichtet ausschliesslich die beschriebene Geometrie.**
Füllfarben, Verlaufsrichtung, Farbstopps und Transparenz werden separat aus
Beschreibung und Raster bestimmt. Ein asymmetrischer Verlauf braucht keine
zusätzliche Ausnahme von der Formsymmetrie. Beispielsweise kann ein Quadrat
vier geometrische Spiegelachsen besitzen und trotzdem einen Verlauf von
dunkel oben links zu hell unten rechts tragen. Die Form muss spiegelgleich
bleiben, das farbige Renderbild muss es dabei nicht sein. Farbsymmetrie wird
nur bei einer entsprechenden ausdrücklichen Aussage als eigene Beziehung
verbindlich; mehrdeutige Aussagen werden sichtbar behandelt.

Die IR führt deshalb geometrische Symmetrie und Farb-/Verlaufsbedingungen
getrennt. Eine Spiegelung der Geometrie darf Verlauf, Farbstopps und deren
Koordinatensystem nicht automatisch mitspiegeln oder durch symmetrische Farben
ersetzen. Je nach beobachteter beziehungsweise beschriebener Farbgestaltung
bleiben ein gemeinsamer durchgehender Verlauf oder getrennte Objektverläufe
erhalten. Ein blosses Spiegeln einer komplett eingefärbten SVG-Gruppe wäre
dafür kein allgemeiner Konstruktionsmechanismus. Die Symmetrieprüfung bewertet
native Konturen, Positionen und die betroffenen geometrischen Beziehungen;
Farbe und Verlauf behalten ihre eigene Raster-/Stilprüfung. Ein Spiegelvergleich
des vollständigen Farbrasters darf einen geometrisch symmetrischen Fall mit
korrektem asymmetrischem Verlauf nicht als Formfehler zurückweisen.

**Mehrere genannte Achsen gelten gleichzeitig.** Die vorhandenen begrenzten
Wege verwenden dagegen einen einzelnen `axis`-/`symmetry`-Wert. Im
[Rechteck-Relationsparser](../src/iCCModules/imageCompositeConverterRelations.py)
wählt ein `if`/`elif` zwischen horizontal und vertikal; eine zweite erkannte
Richtung wird dadurch nicht zu einer zweiten gleichzeitig geltenden Achse.
Auch der [Kreis-/Linienvertrag](../src/iCCModules/imageCompositeConverterSymmetricCircleLines.py)
beschreibt nur eine Achse. Das ist keine allgemeine Mehrfachsymmetrie.

Der gemeinsame Vertrag braucht eine Menge von Achsen je betroffener Form
oder Gruppe, jede mit Lage und Richtung. Horizontale, vertikale und schräge
Achsen sind zulässig. Für dieselbe begrenzte Form müssen die Achsen und alle
daraus folgenden Spiegelungen gemeinsam geometrisch konsistent sein. Eine
Änderung muss die gesamte Beziehung erhalten, statt abwechselnd eine Achse zu
reparieren und dabei die andere zu verletzen. Bei mehreren Achsen derselben
begrenzten Form wird ihr gemeinsamer Mittelpunkt mitgeführt; verschiedene
Teilformen können jeweils eigene Achsen und Mittelpunkte besitzen.

Zwei senkrechte Achsen erzeugen vier zusammengehörige Punktlagen; ein Punkt
auf einer Achse oder im Schnittpunkt wird dabei nicht mehrfach angelegt.
Bei mehr Achsen werden die durch wiederholte Spiegelungen zusammengehörigen
Punkte beziehungsweise Objekte als gemeinsame Gruppe behandelt. Daraus
entsteht keine Erlaubnis, zusätzliche beschriebene Objekte zu erfinden.
Die Beschreibung von zwei Achsen verlangt deren Einhaltung, nicht das Fehlen
weiterer Achsen. Ein Kreis besitzt sogar unendlich viele geometrische
Spiegelachsen; das wird über seine analytische Form ausgedrückt und nicht
durch endloses Aufzählen von Spiegelungen. Widersprüchliche oder noch nicht
unterstützte Achsenkombinationen werden ausdrücklich ausgewiesen.

Bei fehlender Unterstützung oder unklarer Zuordnung wird das ausdrücklich
gemeldet. Die Symmetrie darf weder still verschwinden noch als beliebig
überstimmbarer Pixelbonus behandelt werden. Diese Einschränkung reduziert
zugleich die Zahl unnötiger frei kombinierter Positionsversuche.

## Was das für die bisherige Roadmap bedeutet

Die bisherigen Pakete haben echte Infrastrukturprobleme behoben: sichtbare
Ausgaben, fortgesetzte Suche, gemeinsame Budgets, Erhalt guter Vorlagen,
Adapter und dauerhafte Historie. Das sind funktionale Fortschritte. Die
vollständige Konvertierungsleistung wächst dadurch nicht automatisch.

Die [reale AP4-Messung](adaptive_catalogue_2026-12-05.md) bestätigt diese
Grenze: In allen drei Armen bestehen dieselben 8/22 zusätzlichen Prüffälle
und 8/11 bekannten Regressionen. Es gibt keinen zusätzlichen Erfolg und
keinen allgemeinen Zeitgewinn. Im bekannten Bestand kostet die gelernte Suche
gegenüber AP1 auf Ubuntu rund 14 % und auf Windows rund 4 % mehr CLI-Zeit;
das Training kommt hinzu. Die neuen Prüffamilien benutzen den begrenzten
Kreis-Pfeil-Formmodellvergleich nicht. Dessen weitere Verbreitung allein wäre
deshalb keine hinreichend begründete Antwort auf die hier beobachtete Ursache.

Künftig müssen drei Grössen getrennt bleiben: **ausgeführte Suchaktivität,
vollständige fachliche Rekonstruktion und reale Katalogleistung pro Zeit**.
Grüne Funktionsprüfungen dürfen weiter ihren begrenzten Vertrag bestätigen;
zusätzliche Qualitätsfreigaben benötigen eigene unveränderte Gates.

## Arbeitspakete und Abnahme

Die Tabelle hält den festgelegten Paketumfang fest. CONVERSION-BASELINE-01
ist inzwischen mit [vollständiger Actions-Bilanz](conversion_baseline_2026-12-05.md)
abgenommen; nächstes Paket ist DESCRIPTION-SCENE-01. Die übrigen Pakete
bleiben geplant. Neue Tests, Testkonvertierungen und Benchmarks laufen
ausschliesslich auf GitHub Actions.

| Reihenfolge | Paket | Konkreter Abschluss |
| --- | --- | --- |
| 1 | **CONVERSION-BASELINE-01** | Vor Runtimeänderungen mindestens drei unterschiedliche reale Entwicklungsfamilien und mindestens drei andere reale Prüffamilien mit allen verwandten Varianten trennen. Originale, Beschreibungen, erwartete Inventare/Beziehungen, Ausgangscommit und Budgets einfrieren. GUI und CLI getrennt bis zum Export messen. Jeden Fehler der frühesten belegten Stufe zuordnen: Text/Inventar, Beziehungen, Startgeometrie, Optimierung, Endprüfung oder Budget. Annotationslücken sichtbar lassen. |
| 2 | **DESCRIPTION-SCENE-01** | Die vorhandene Geometry-IR als gemeinsamen Vertrag verwenden: jede verstandene Aussage mit Textbeleg, Objektidentität, Anzahl, Zugehörigkeit, Stil und Relation. Adjektiv-/Genitivformen, bestimmte Wiederverweise und widersprüchliche Mengen allgemein behandeln. Fehlende Unterstützung und Mehrdeutigkeit dürfen keine vollständige Freigabe ergeben. Modellauswahl, GUI-/CLI-Suche und Endprüfung verbrauchen denselben Vertrag. Unabhängig annotierte äquivalente Formulierungen und widersprüchliche Gegenproben prüfen; kein weiterer AC0204-Wortlautpatch als Abschluss. |
| 2a, vor freier Positionsoptimierung | **SYMMETRY-CONTRACT-01** | Formsymmetrie als allgemeine IR-Beziehung an beliebige unterstützte native Inventare binden, unabhängig von Füllfarben, Verlauf und Transparenz; Farbsymmetrie nur bei ausdrücklicher eigener Aussage. Eine Menge gleichzeitig geltender horizontaler, vertikaler oder schräger Achsen mit Lage, Richtung, Geltungsbereich und zusammengehörigen Punkten/Objekten führen. Alle Suchoperatoren und Vorlagenänderungen erhalten sämtliche Achsen konstruktiv; unabhängige native Endprüfung, separate Farb-/Verlaufsprüfung. Gleichbedeutende Sätze, verschobene/gedrehte Achsen, ein Rechteck mit zwei Achsen, ein gleichseitiges Dreieck mit drei, ein Quadrat mit vier und analytische Kreissymmetrie prüfen, jeweils auch mit asymmetrischen Verläufen. Geometrische Gegenproben müssen jeweils gezielt eine der mehreren Achsen verletzen; andere Kontrollen müssen unzulässig gespiegelte oder symmetrisierte Verläufe erkennen. Teilform-/Gesamtformbezug, redundante Achsen und widersprüchliche Angaben an mehreren Familien prüfen. |
| 3a, begleitet RELATION-FIT-01 | **POSITION-COVERAGE-01** | Den aus Beziehungen verbleibenden zulässigen Parameterraum mit Grenzen und Auflösung ausweisen. Deterministische grobe Raum-/Winkelzellen vor gezielter Verfeinerung abdecken, mehrere räumlich verschiedene vielversprechende Zweige und gekoppelte Gruppenbewegungen erhalten. Randlagen einschliessen, soweit der Vertrag sie erlaubt. Vorgeschlagene, vorab verworfene, tatsächlich gerenderte und rasteridentische Versuche getrennt zählen; besuchte Zellen, offene Lücken und budgetbedingten Abbruch protokollieren. Begrenzte kleine Raster vollständig gegen eine unabhängige Aufzählung prüfen; bei grossen Räumen nur die tatsächlich nachgewiesene Abdeckung behaupten. |
| 3 | **RELATION-FIT-01** | Bestehende Rastervorschläge an diese IR anschliessen. Kontaktpunkte, Diagonalen, Parallelität, Symmetrie und Gruppenzugehörigkeit konstruktiv erhalten, soweit tatsächlich beschrieben. Erst Struktur und Anordnung, dann gekoppelte Geometrie, lokale Linien und schliesslich Farbe/Verlauf anpassen. Fehlende Strukturen über begrenzte zulässige Hypothesen untersuchen. Nachweis auf mindestens drei Entwicklungsfamilien; abgelehnte beschädigte Objekte und Beziehungen schützen vollständige native Ausgaben. |
| 4 | **SEARCH-YIELD-01** | Fortschritt je Fehlerregion, Strukturhypothese und Suchweg messen. Bei Plateau begründete alternative Struktur, Startgeometrie oder Parameterskala wählen. Automatische Wiederholungen brauchen einen neuen Ansatz und ein gemeinsames Gesamtbudget. Wenn kein produktiver Zweig bleibt, Erschöpfung beziehungsweise fehlende Fähigkeit offen melden. Profildeadline, Rendergrenzen, Abbruch und der beste vollständig geprüfte Stand bleiben verbindlich; keine versteckte Budgetverkürzung. Nutzen des vorhandenen Gedächtnisses durch einen Kontrollarm isolieren, einschliesslich Lade-/Schreibkosten. |
| begleitend ab 1 | **CATALOGUE-BENEFIT-01** | Echte CLI und GUI-Worker mit identischen Quellen, Beschreibungen, Seeds und Budgets in drei gepaarten Wiederholungen auf Ubuntu/Windows vergleichen. Vollständige Freigaben nach Objekt-/Relations-/Detail-/Rastergates und unabhängigem Renderer zählen. Mindestens drei neu reservierte reale Familien erst zur Transferabnahme öffnen; danach als Regression behandeln. Ein gescheiterter Holdout bleibt negativ, eine weitere Entwicklungsrunde braucht eine neue Reserve. |

Die vorhandenen Detektionsbausteine werden in Paket 3 praktisch genutzt;
eine neue Netzarchitektur oder ein eigener grosser ImageDetector-Zweig ist
dafür keine Voraussetzung. Neue Formen und Spezialmodelle erst bei einer
über mehrere Fälle belegten Fähigkeitslücke hinzufügen. Produktbereinigung
bleibt nachrangig; die gemeinsame Schnittstelle entsteht in den tatsächlich
benutzten Wegen, nicht durch einen vorgezogenen Komplettumbau.

Die Nutzenbilanz nennt pro Arm vollständige Erfolge und jeden verlorenen
bisherigen Pass, Zeit bis zur ersten vollständigen Freigabe, Gesamtzeit,
Median und p95 der Fallzeiten, Renderings, Teil-/Relationsfehler, Abbrüche
und nicht unterstützte Fälle. Start, Historienladen, Training, Export und
Prüfung werden getrennt erfasst und in den Gesamtvergleich einbezogen;
kalter und wiederholter Betrieb bleiben getrennt. AP4s 22 Fälle dienen als
offengelegte Regression, nicht als neuer unabhängiger Holdout oder Schätzung
der Gesamtkatalogquote. Für eine solche Quote braucht es später eine dafür
geeignete vollständige Erhebung oder Stichprobe.

Das gemeinsame Ziel ist **mehr vollständig bestandene reale Konvertierungen
bei höchstens gleicher Gesamtzeit und ohne verlorene bisherige Erfolge**.
Eine reine Diagnose, eine höhere Versuchszahl, ein kleinerer Pixelfehler ohne
vollständige Freigabe oder eine reine Beschleunigung erfüllt dieses Ziel
nicht. Solche Teilfortschritte bleiben ausdrücklich berichtbar. Scheitert
der Nutzenvergleich, bleibt das Qualitätsziel offen; vor dem nächsten Paket
werden Fehlerstufe und Ansatz neu bewertet. Qualitätsgrenzen werden nicht
zur Erzeugung eines positiven Ergebnisses gelockert.

## Quellenbindung und Prüfgrenzen dieser Analyse

Die lokalen GUI-Belege sind bestehende Benutzerdaten, kein neuer CI-Lauf und
keine vollständige Abnahme des aktuellen Runtime-Stands. Ein gespeicherter
Auftrag kann noch `running` melden, obwohl sein Entwurfsbericht bereits am
Zeitlimit endet. Daraus wird hier kein Prozesszustand abgeleitet. Runtimecode,
Originale, Beschreibungen, SVGs und laufende Aufträge wurden nicht verändert.

Zur Zuordnung der gelesenen Dateien sind ihre SHA-256-Werte festgehalten:

| Datei | SHA-256 |
| --- | --- |
| `artifacts/images_to_convert/AC0204_M_sia.jpg` | `7a481d64ef2590000026bbf2e2931b1c1782d70bbf641b76d87f103afa11dede` |
| erster Lauf, `job.json` | `f0b40c8999532e6230d6bc3b06b12c5c5435d0265d9d1e7e509eef8fdcd8452e` |
| erster Lauf, `geometric-draft.json` | `e11400d90d5c49ddfe8afc195c01a3299aef0f655bd60ef6c3a4e51ff0f0daa6` |
| bester Tabellenlauf, `geometric-draft.json` | `aaafeb938502a0bf6c0fdabef19cb43bd75aee06e96f1a546b545d4fb9f03d9e` |
| letzter Tabellenlauf, `geometric-draft.json` | `2fdc01c2c75df70c549a795040bdb03c9d6c59aa0bd06956015c769a137e5f38` |
| letzter Tabellenlauf, `geometric-draft.svg` | `9a8d777efa25d83d808ccb06dcb0aa0ecbc4ae3ecc76b070f63bc60e48427e7f` |

Die Laufdateien liegen unter den oben genannten lokalen GUI-Verzeichnissen
und werden mit diesem Dokument nicht veröffentlicht. Die Aufträge nennen
denselben Quellpixel-Fingerprint
`00bf4628ddf49e0be4307250cd91ff09bf9c703de0bdce2e2fa6d8b8b1d92e05`.
Dieser ist kein Hash der JPEG-Dateibytes. Die PNG-Quelldateien des ersten und
letzten Laufs haben identische Dateibytes, SHA-256
`3d3e23ef785f34617058efb1351766a6038baeac5590f7101cfb53ffa946c489`.
Die Zuordnung stützt sich zusätzlich auf Dateiname, Masse, Beschreibung und
Sichtprüfung des Katalogbildes; es wurde keine neue Pixelabnahme ausgeführt.

Der verifizierte externe Leistungsnachweis bleibt der
[abgeschlossene AP4-Actions-Lauf](https://github.com/MobyDickDick/ImageConverter/actions/runs/47533121478)
am Messcommit `e9af2838db5ca93ddceba28612c4241da44bfccb`. Seine acht grünen
Jobs bestätigen die vollständige Messung, nicht das verfehlte Qualitätsziel.
Am Basis-HEAD `a4061adf26eadb0fe3a4e1268da403e4fc3b540e` sind inzwischen
auch die [breite Projekt-CI](https://github.com/MobyDickDick/ImageConverter/actions/runs/47537863151),
[Adapterabnahme](https://github.com/MobyDickDick/ImageConverter/actions/runs/47537863163),
[Katalogmessung](https://github.com/MobyDickDick/ImageConverter/actions/runs/47537863135),
[Suchhistorie](https://github.com/MobyDickDick/ImageConverter/actions/runs/47537863133)
und [Vorlagenerhaltung](https://github.com/MobyDickDick/ImageConverter/actions/runs/47537863213)
erfolgreich abgeschlossen. Die dokumentierten Skip-/Xfail-Grenzen der breiten
CI bleiben bestehen.
Die CI für diese Dokumentationsänderung ist separat in deren Pull Request
zu beurteilen; sie weist keine neue Konvertierungsverbesserung nach.
