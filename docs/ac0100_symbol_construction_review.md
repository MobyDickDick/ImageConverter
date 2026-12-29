# AC0100: Doppelzählung der Plus-Balken

Untersuchung anhand vorhandener Dateien, ohne Tests oder Konvertierungen.

Im gespeicherten Lauf `artifacts/gui/04c6274bf5a445d4836c5209438393cd`
meldet `console.log`: `Vorlage verworfen: logical_object_count:line:2:0`.
Der anschließende Neuaufbau aus der Beschreibung endet mit
`description_fit_failed`; der separate Entwurf erreicht das Zeitlimit.
Das Beibehalten der Vorlage durch die GUI behebt diesen Fehler im Worker nicht.

Die Beschreibung erklärt die zwei Balken des Pluszeichens ausdrücklich als
Linien. Die Beschreibungserkennung zählt sie als eigenständige Linien,
während die SVG-Inventur dieselben Balken bereits dem Pluszeichen zurechnet.
Deshalb scheitert der Vorlagenvertrag vor der eigentlichen Verfeinerung.

Die gemeinsame Beschreibungserkennung blendet nun explizite
Konstruktionsklauseln für Plus (zwei Balken) und Minus (ein Balken) bei der
Ermittlung eigenständiger Linien aus. Sie erhält Textpositionen und lässt
separat deklarierte Linien sowie abweichende Balkenzahlen unverändert.
Die Korrektur hängt weder von Dateinamen noch von Bildgrößen ab.

Die Regression enthält eine eingefrorene Kopie der tatsächlich verwendeten
Vorlage. Vorbereitet sind Prüfungen für den Vorlagenvertrag, verschiedene
Schreibweisen, unabhängige Linien und die Begrenzung der Maskierung.

Ausstehend: `run_tests_new.bat`, danach bei Grün `run_tests_rest.bat`.
Anschließend muss AC0100_L.jpg manuell erneut konvertiert und visuell geprüft
werden. Eine verbesserte Rasterübereinstimmung ist noch nicht nachgewiesen.

## Eigentliche Optimierung

Die bisherige allgemeine Parametersuche lässt `offset` der Verlaufstopps aus.
Ihre skalaren Schritte sind zudem in lokalen SVG-Einheiten definiert. Ein
Schritt von 0,5 ist in einer 10,58 Einheiten breiten Vorlage auf einem 40-Pixel-
Bild deutlich größer als in einer Vorlage mit Pixelkoordinaten. Einzelne
Pfadkoordinaten können außerdem parallele Bandkanten oder Schnittkanten
verformen. `fit_native_lines` bearbeitet nur SVG-`line`, keine gefüllten Pfade.
Der Vorlagen-Worker reservierte zunächst 75 Prozent der verbleibenden Zeit für
Ausrichtung und danach wiederum 75 Prozent für alternative Modelle; dadurch
blieb für die eigentliche lokale Bearbeitung nur ein kleiner Rest.

`imageConverterNativeRefinement.py` bietet jetzt pixelbezogene, gekoppelte
Vorschläge für die tatsächlich vorhandene SVG:

- Farben und Positionen verwendeter linearer Verlaufstopps. Gleichfarbige
  benachbarte Stopps verschieben sich als Plateau gleicher Breite; ein eigener
  Operator verändert dessen Breite bei festem Mittelpunkt. Reihenfolge
  und äußere Stopppositionen bleiben erhalten; unbenutzte Verläufe entfallen
  aus der Suche. Lokale Gradient-Verweise werden aufgelöst.
- Strichbreite, Farbe, Einzug und Lage von Rahmen. Deckungsgleiche hintere und
  vordere Rahmen werden gemeinsam bearbeitet, auch in verschiedenen Gruppen.
- Breite, Parallelversatz, Neigung und Farbe gerader gefüllter Bänder. Die
  beiden langen Begrenzungsgeraden werden verändert, die ursprünglichen
  Schnittgeraden bleiben fest. Verschachtelte Transformationen und Viewports
  werden für die Umrechnung zwischen Pixeln und lokalen Koordinaten beachtet.

Eine ausschließlich nachgelagerte Restzeitphase erwies sich bei der statischen
Prüfung als nicht tragfähiger Ausführungspfad: `DraftSearch.search` läuft bis
zur Bildfrist oder zu einem Sitzungsabbruch. Dieselben Bedingungen sperren
danach die Zusatzphase. Der gespeicherte AC0100-Entwurf endete mit `time_limit`.

Deshalb erkennt der Worker die Kombination aus verwendetem Verlauf, Rahmen und
geradem gefülltem Band an ihrer Geometrie. Besteht die übrige Zeichnung nur aus
Rechtecken, Linien und unterstützten geraden Bändern, nutzt die Verfeinerung
deren noch freie lokale Suchzeit **vor** der Entwurfssuche. Die spezielle
Linien-, Dreiecks- und Kreis/Dreiecks-Anpassung läuft weiterhin zuerst. Für
die eingefrorene AC0100-Vorlage greifen diese Spezialverfahren nicht: Die
Plus-Balken sind Rechtecke und die Diagonale ist ein gefüllter Pfad; Dreiecke
und Kreise fehlen. Damit bleibt ihr lokaler Zeitanteil normalerweise frei.

Ausrichtung und Modellportfolio behalten jeweils ihre bisherigen 75 Prozent
der verbleibenden Zeit, die lokale Phase ihre bisherige Grenze bei 85 Prozent
der anschließend verbleibenden Zeit. Die Bildfrist wird nicht verlängert.
Die Entwurfssuche bekommt bei diesen passenden Konstruktionen entsprechend
weniger Restzeit; diese begrenzte Konkurrenz ist erforderlich, damit die neuen
Schritte vor ihrer Endlosschleife überhaupt laufen können. Gemischte Motive
mit Kreis, Dreieck, Kurve, Text oder geschützten Komponenten behalten den
bisherigen Ablauf. Es gibt keine Dateinamen-Sonderbehandlung.

Die laufende und finale JSON-Ausgabe enthält `template_refinement.phase`:
`local_gradient_frame_band` für diesen ausführbaren lokalen Pfad,
`unused_time_after_legacy_search` für eine optionale spätere Restzeitphase,
`not_run` falls kein Aufruf stattfand. `proposals`, `accepted` und `operators`
zeigen anschließend die tatsächlich versuchten bzw. angenommenen Schritte.
Diese Werte liegen für einen neuen AC0100-Lauf noch nicht vor. Erfolgreich
abgeschlossene Suchpfade, eine bereits ausgeschöpfte Frist oder ein früher
Sitzungsabbruch können weiterhin weitere Arbeit verhindern.

Innerhalb der Verfeinerung erhalten die vorhandenen Bereiche `gradient`,
`frame` und `band` gleiche Anteile der noch verfügbaren Zeit. Eigene Cursor
verhindern, dass viele Verlaufstopps die Rahmen- oder Bandparameter nach hinten
schieben. Zuerst erhält jeder Bereich einen auswertbaren Vorschlag; danach
kommt jeweils der Bereich mit der geringsten bislang verbrauchten Zeit dran.
Ungültige Änderungen verbrauchen ebenfalls dessen Anteil, blockieren aber
keinen anderen Bereich. Verlaufposition und Plateaubreite kommen vor einzelnen
Verlauffarben, Rahmen- und Bandbreite jeweils zuerst. Ein Bereich erhält keinen
weiteren Versuch, wenn sein Anteil verbraucht ist. Nicht verbrauchte Anteile
werden nicht vorab einem anderen Bereich zugeschlagen.

Die bereits gemessene Ausgangsgüte wird wiederverwendet, statt vor dieser
Verteilung noch einmal die ganze Vorlage zu rendern. Unter
`template_refinement.families` stehen pro Bereich `attempts`, `proposals`,
`accepted`, `invalid`, `allocated_seconds` und `elapsed_seconds`. Vorschläge
zählen Aufrufe der gemeinsamen Prüf-/Bewertungsfunktion, keine bestandenen
Tests oder garantierten Übernahmen. `timeouts` und `errors` ergänzen diese
Zähler um abgebrochene bzw. technisch gescheiterte Bewertungen.

Die zusätzliche native Bewertung läuft jetzt in einem separaten, über mehrere
Anfragen wiederverwendbaren Prozess. Die zunächst gemeinsam auf zwei Sekunden
begrenzte Initialisierung und Bewertung war unter Windows riskant: Pythonstart,
NumPy/OpenCV/MuPDF-Importe, Beschreibung, Topologie und Linienreferenz konnten
den ersten Vorschlag verdrängen. Ein abgebrochener Prozess hätte bei jedem
folgenden Bereich erneut dieselben Kaltstartkosten verursacht.

Jetzt gibt es zuerst eine eigene `prepare`-Anfrage ohne Rendern. Sie lädt die
Auswertungsbibliotheken und unter Windows zusätzlich die vorhandenen
Gradient-/Schrift-DLLs. Der Worker bestätigt seine Bereitschaft, bevor ein
Vorschlag geschickt wird. Dafür wird ein gemeinsames Start-/Wiederherstellungs-
budget von höchstens zehn Sekunden und höchstens der Hälfte der aktuell
verfügbaren lokalen Zeit reserviert. Zunächst bleibt mindestens die andere
Hälfte für die Optimierungsbereiche verfügbar. Sobald Bereitschaft bestätigt
ist, wird die ungenutzte Reserve sofort gleichmäßig an diese Bereiche
zurückgeführt. Deren gemeinsamer Anspruch ist dann die ursprüngliche freie
Phasenzeit abzüglich ausschließlich der tatsächlich verbrauchten Startzeit.
Beispiel: Bei 18 Sekunden freier Phase, neun Sekunden Reserve und drei Sekunden
tatsächlichem Start erhalten Verlauf, Rahmen und Band je fünf statt drei
Sekunden.

Startkosten werden keinem einzelnen Bereich zugeschlagen. Ein später nötiger
Neustart bleibt durch die noch zulässigen Startkosten und höchstens die Hälfte
der dann übrigen Bildzeit begrenzt. Seine tatsächlichen Kosten reduzieren die
Bereichsansprüche erneut gleichmäßig. Die Berechnung geht stets vom festen
ursprünglichen Phasenbudget aus; wiederholte Bereitschaftsprüfungen erzeugen
keine mehrfachen Zeitgutschriften. Weder Phase noch Bildfrist werden verlängert.

Erst für Vorschläge an den bereiten Worker gilt die kürzeste Frist aus zwei
Sekunden, dem noch freien Bereichsanteil und der lokalen Bildfrist. Kommunikation,
Begrenzung der Zeichenfläche, Vertrags-/Kontaktprüfungen, Rendern und
Qualitätsmessung liegen innerhalb dieser Bewertung.
Nach Fristablauf beendet der Elternprozess den Bewertungsprozess einschließlich
seiner Unterprozesse: unter Windows über ein Job Object mit
`KILL_ON_JOB_CLOSE`, auf anderen Plattformen über die eigene Prozessgruppe.
Das Einsammeln bereits beendeter Prozesse blockiert keinen folgenden Bereich.
Ohne funktionierende Isolation wird ein Fehler gemeldet; es gibt keinen
unbegrenzten Render-Fallback im Elternprozess.

Der Bewertungsprozess erhält ausschließlich Eingaben und veröffentlicht weder
Vorschau noch Ergebnis. Verspätete Antworten und Antworten mit einer fremden
Anfragenummer werden verworfen. Nur erfolgreich begrenzte, erneut vollständig
geprüfte SVG-Bytes und die zugehörigen Pixel/Qualitätswerte gelangen zur
bisherigen Qualitätsauswahl im Elternprozess. Die Aufnahme verlangt weiterhin
Qualitätsdominanz und die Erhaltung gestützter Linien. Speicherung und finaler
Export dieser geprüften Bytes lösen dort kein erneutes Rendern aus. Auch der
Such-Frontier übernimmt bei Erfolg die tatsächlich geprüfte normalisierte SVG.
Damit bleibt eine abgebrochene Bewertung ohne Wirkung auf das behaltene SVG;
der nächste Bereich kann mit einem frischen Bewertungsprozess fortsetzen.

Unter `template_refinement.startup` stehen jetzt `allocated_seconds`,
`elapsed_seconds`, `starts` (Startversuche), `released_seconds` und `status`.
`released_seconds` ist der aktuell zurückgeführte Reserveanteil; bei einer
Wiederherstellung sinkt er um deren tatsächliche Kosten. Ein misslungener
Start beendet die Zusatzphase ausdrücklich als Initialisierungsproblem,
statt erneut Kaltstarts als einzelne Bewertungsversuche zu verbuchen. Ohne
bereiten Prozess gibt es keine scheinbaren Verlaufs-/Rahmen-/Bandbewertungen.

Die Prozessgrenzen und Startkosten sind noch nicht praktisch vermessen. Bei
sehr kleiner lokaler Restzeit oder besonders langsamem Windows-Start kann auch
das getrennte Startbudget zu klein sein. Es gibt daher keine Zusage, dass die
Optimierung auf diesem Rechner schon erfolgreich ausgeführt wurde. Die neuen
Vorbereitungs-/Wiederverwendungsprüfungen und der normale Renderer-Vergleich
mit zwei Sekunden Auswertungsfrist nach Bereitschaft sind weiterhin offen.

Die neuen Reserve-Regressionen bereiten zusätzliche reguläre Vorschläge nach
einem schnellen Start und die korrekte gemeinsame Belastung eines späteren
Neustarts vor. Die angepasste bisherige Kaltstartprüfung gehört zu `rest`;
die neu hinzugefügten Rückvergütungsfälle allein zu `new`. Es wurden weder
Tests noch Konvertierungen für diese Prüfung gestartet.

Bestehende Raster-, Beschreibungs-, Kontakt- und Linienprüfungen entscheiden
weiterhin über die Übernahme. Die Zusatzsuche rekonstruiert keine beliebigen
Pfade: Sie beschränkt Bandvorschläge auf erkannte gerade, konvexe Streifen.
Komplexe Kurven und nicht interpretierbare Parameter bleiben bei den übrigen
Suchverfahren. Neue Regressionen prüfen insbesondere Verlaufplateaus,
Referenzen, gekoppelte Rahmen über unterschiedliche SVG-Skalierungen, feste
Schnittkanten sowie die Rasterverbesserung einer bekannten Verlaufverschiebung.

Nur statisch geprüft: Python-Syntax und Änderungsdiff. Kein Test, keine
Testkonvertierung, kein Benchmark und kein CI-Lauf wurden gestartet. Die
praktische Wirksamkeit und mögliche Regressionen bleiben manuell zu prüfen.
