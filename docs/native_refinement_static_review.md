# Kritische statische Durchsicht der nativen Verfeinerung

Keine Tests, Konvertierungen oder Benchmarks ausgeführt. Die Aussagen unten
beruhen auf dem Lesen von Erzeugung, beiden Aufrufpfaden und ihren Prüfungen.

## Gefundene und korrigierte Risiken

- Die zunächst verkürzte Ausrichtungs-/Modellsuche und die eingeschobenen
  Vorschlagsplätze hätten bisherige Optimierungsschritte verdrängen können.
  Die pauschalen Kürzungen und eingeschobenen Entwurfsvorschläge sind
  zurückgenommen. Die reine Nachlaufphase erwies sich allerdings als praktisch
  unerreichbar: Die Entwurfsschleife endet erst bei Bildfrist/Sitzungsabbruch,
  was den Nachlauf ebenfalls sperrt. Unterstützte reine Verlauf/Rahmen/Band-
  Konstruktionen nutzen deshalb die noch freie lokale Spezialfit-Zeit vor
  dieser Schleife. Andere Motivarten behalten ihren früheren Ablauf.
  Explizite SVG-Komponentenbeschreibungen und geschützte
  `data-svg-component`-Teilbäume bleiben aus den neuen Vorschlägen heraus.
- Eine Nähe von einem Pixel allein belegt keinen gemeinsamen Rahmen. Zwei
  gefüllte Rechtecke werden jetzt einzeln behandelt. Gekoppelt werden nur ein
  gefüllter Hintergrund und eine nahe deckungsgleiche Kontur mit gleichen
  Rundungsattributen; die Toleranz berücksichtigt auch die Formgröße.
- Derselbe lokale Versatz bewegt gespiegelte Rahmen in entgegengesetzte
  Richtungen. Der gemeinsame Versatz wird jetzt in Bildkoordinaten bestimmt
  und für jede Kopie separat zurückgerechnet. Einzüge ordnen die passenden
  lokalen Achsen zu, auch bei gedrehten Kopien.
- Unter anisotropen Transformationen begrenzt die größte Streckung jetzt den
  Strichbreitenschritt. Der bisherige geometrische Mittelwert hätte an einer
  Achse größere Schritte als angegeben zugelassen.
- Gleichfarbige Stopps mit unterschiedlicher Deckkraft sind kein konstantes
  Plateau. Die Gruppierung berücksichtigt nun auch `stop-opacity`.
- Das Umschreiben gestrokter Pfade oder von Pfaden mit Markern könnte deren
  Zusatzzeichnung verändern. Die neue Bandbearbeitung beschränkt sich auf
  ungestrokte Füllungen ohne geerbte oder eigene Marker.
- Die Plus-/Minus-Klauselerkennung ließ zunächst beliebige Wörter zwischen
  Zahl und Liniennomen zu. Das hätte zusätzliche Formen in einer solchen
  Klausel verschlucken können. Dort sind jetzt ausschließlich bekannte
  Linienattribute erlaubt; Kreise oder weitere Konstruktionen bleiben sichtbar.

## Weg durch die bestehenden Prüfungen

| Schritt | Strukturelle Voraussetzung | Mögliche berechtigte Ablehnung |
| --- | --- | --- |
| Verlaufposition/-breite | Gleiche SVG-Objekte, gleiche Stoppfolge, gleiche äußere Positionen | Deklarierte Verlauf-/Farbbeziehungen, keine messbare Verbesserung |
| Verlauffarbe | Gleiche Farbkanalverschiebung erhält neutrale Grautöne | Explizite Farbfamilie oder erforderlicher Hell-/Dunkelkontrast verletzt |
| Rahmenbreite/-lage/-einzug | Hinter-/Vorderrahmen gemeinsam; Objektbestand bleibt prüfpflichtig | Kontaktverlust, quadratische Form deformiert, vorgeschriebene gleiche Linienbreiten verletzt |
| Bandbreite/-lage/-neigung | Konvexes gerades Band, zwei parallele Längsgrenzen; ursprüngliche Schnittgeraden bleiben fest | Band zu breit für Linienklassifikation, Verlust notwendiger Kontakte/Parallelitäten, falsche Richtung |

Im Worker durchläuft jeder neue Vorschlag `validate_svg_assertions`,
`TemplateTopology.error` und `UnresolvedTemplateLines.error` vor dem Rendern.
`save_checkpoint` prüft zusätzlich bekannte Geometrie und die vollständige
Vektorqualität. Eine bessere Suchverlustzahl allein veröffentlicht kein SVG:
die Qualitätsdominanz gegenüber der Ausgangsvorlage und die Erhaltung
gestützter Linien bleiben erforderlich.

Die Entwurfssuche enthält keine eingeschobenen nativen Vorschlagsplätze mehr.
Ihre bisherige Auswahl und Reihenfolge bleibt unverändert. Bei passenden
Verlauf/Rahmen/Band-Konstruktionen startet sie nach der lokalen Zusatzsuche mit
entsprechend weniger Restzeit, aber derselben Bildfrist. Die vorbereitete
Prüfung der Entwurfsvorbereitung bleibt als zusätzlicher Vertragsvergleich
erhalten. Im Produkt laufen die passenden Zusatzvorschläge bereits vor der
Entwurfsschleife und hängen damit nicht von deren Rückkehr mit Restzeit ab.

Die neuen Schritte werden somit nicht pauschal von einer Typ- oder
Parameterprüfung ausgeschlossen. Das beweist jedoch nicht, dass ein bestimmter
Vorschlag auf AC0100 alle Prüfungen tatsächlich besteht oder die Rasterziele
dominiert. Insbesondere dürfen die vorhandenen Kontakt- und Qualitätsprüfungen
Verbesserungen des reinen Pixelfehlers weiterhin zurückweisen. Auch verknüpfte
Verläufe bleiben bei expliziten Verlaufbehauptungen von den bisherigen
Einschränkungen des Validators abhängig; diese wurden nicht gelockert.

## Vorbereitete, noch ausstehende Regressionen

Die zuerst nur verschachtelte Parameterliste bot noch keine Laufzeitfairness:
beide Vorzeichen eines Verlaufparameters konnten vor dem ersten Rahmen- und
Bandversuch laufen. Jetzt haben die vorhandenen Bereiche gleiche eigene
Zeitanteile und Cursor; nach einem gültig erzeugten Vorschlag erhält zunächst
jeder noch unberücksichtigte Bereich eine Gelegenheit. Danach wird nach bislang
verbrauchter Zeit ausgewählt. Vorschlagserzeugung und gescheiterte Änderungen
werden demselben Bereich zugerechnet wie seine Bewertungsaufrufe. Nach Verbrauch
des Anteils gibt es dort keinen weiteren Versuch. Die schon gemessene
Ausgangsgüte spart im Worker eine unzugeordnete zusätzliche Rasterauswertung.

`test_native_refinement_fairness` bereitet normale, unterschiedlich teure
Bewertungsaufrufe auf einer logischen Uhr vor: Viele teure Verlaufparameter
dürfen Rahmen und Band nicht verdrängen; ein ungültiger erster Rahmenschritt
darf die anderen Bereiche nicht blockieren. Ein allein vorhandener Bereich
erhält den gesamten Anteil. Es gibt kein Schlafen, keinen blockierten Renderer,
keine Konvertierung und keine Timeout-Ausnahme in diesen Ablaufprüfungen.
Die Zahlen pro Bereich werden im Ergebnis unter `template_refinement.families`
ausgegeben. Die zunächst noch synchrone Zusatzbewertung ist inzwischen in
`imageConverterNativeEvaluation` isoliert. Die Frist pro Anfrage ist höchstens
zwei Sekunden und nie größer als das restliche Bereichs-/Bildbudget. Auf
Fristablauf wird der gesamte Bewertungs-Prozessbaum beendet; es gibt keinen
unbegrenzten Fallback. Windows Job Objects bzw. eigene POSIX-Prozessgruppen
erfassen auch mögliche Unterprozesse der Zeichenflächenmessung.

Die Zwei-Sekunden-Frist umfasst jetzt ausdrücklich nicht mehr den Kaltstart.
Eine eigene begrenzte Bereitschaftsanfrage lädt Python-Abhängigkeiten,
Bildkontext und Windows-DLLs vor dem ersten Vorschlag. Das gemeinsame
Start-/Wiederherstellungsbudget beträgt maximal zehn Sekunden und maximal
die Hälfte der freien lokalen Phase. Nach erfolgreicher Initialisierung wird
die ungenutzte Reserve sofort gleichmäßig den Bereichen gutgeschrieben.
Ihre Ansprüche werden aus dem ursprünglichen Phasenbudget minus tatsächlich
verbrauchten gemeinsamen Startkosten berechnet. Ein späterer Neustart belastet
diese Ansprüche ausschließlich um seine tatsächlichen Kosten und bleibt auch
auf höchstens die Hälfte der dann verbleibenden Zeit begrenzt. Wiederholte
Bereitschaftsprüfungen können dadurch dieselbe Reserve nicht mehrfach vergeben.
Fehlgeschlagene Initialisierung stoppt die Zusatzphase
mit eigenem `startup.status`, statt jeden Bereich in einen neuen Zwei-Sekunden-
Kaltstart zu schicken. Ein bereiter Prozess wird ohne erneute Referenzübertragung
verwendet. Erst Zeit, die auch nach der Zusatzsuche tatsächlich ungenutzt bleibt,
fällt an die anschließende Suche zurück. `startup.released_seconds` berichtet
den aktuell zurückgegebenen Reserveanteil.

Die Isolation umfasst die komplette teure Auswertung: Zeichenflächenbegrenzung,
Inventur, Beschreibung, bekannte Geometrie, Kontakte, ungeklärte Linien,
Standards-Renderer und Qualitätsmessung. Der Elternprozess prüft danach die
bisherige Qualitätsdominanz und speichert nur die vom Kind vollständig geprüften
Bytes. Dieser Speicherpfad ruft keine weitere Zeichenflächen-/Renderprüfung
auf. Abgebrochene oder verspätete Anfragen dürfen weder Such-Frontier noch
gespeichertes Ergebnis ersetzen. Das Kind hat keinen Ausgabepfad und schreibt
keine Vorschau; jeder Rückgabewert ist einer eindeutigen Anfragenummer zugeordnet.

Vorbereitet sind außerdem Transportvertragsprüfungen, die Ablehnung verspäteter
Antworten, das Fortsetzen mit Rahmen/Band nach einem zurückgegebenen
Fristablaufstatus und die Übernahme der tatsächlich geprüften normalisierten
SVG als Such-Frontier. Das sind unmittelbare Protokoll-/Stufendoubles ohne
Schlafen oder absichtlich blockierte Prozesse. Eine reguläre erfolgreiche
isolierte Bewertung prüft zusätzlich die Pixelgleichheit zum bisherigen
Sample-Renderer und das Schließen des Prozessbaums. Es wurden keine Tests,
Konvertierungen oder künstlichen Timeout-Prüfläufe gestartet. Die vorhandenen
synthetischen Hänger-/Crash-Prüfungen anderer Render-Worker wurden nicht zur
neuen Auswahl hinzugefügt. Die neuen Prozessgrenzen sowie Startkosten bleiben
bis zum manuellen Ablauf unbestätigt.

Neu vorbereitet sind ferner ein normaler Bereitschafts-/Wiederverwendungsvertrag
und Stufendoubles mit drei Sekunden gewöhnlicher Initialisierungsarbeit auf
einer logischen Uhr. Sie müssen nach dem Start für Verlauf, Rahmen und Band
jeweils die reservierten Anteile und eigenständige Zwei-Sekunden-Auswertungen
erhalten. Dabei wird kein Prozess künstlich blockiert und nicht geschlafen.
Der reguläre isolierte Renderer-Vergleich fordert nun zuerst Bereitschaft an
und verwendet erst anschließend die Zwei-Sekunden-Frist. Eine Aussage über
die tatsächliche Windows-Startdauer oder AC0100-Bildverbesserung ist damit
vorbereitet, aber noch nicht gemessen oder bewiesen.

Die bisher zu starr zurückgehaltene Startreserve ist ebenfalls korrigiert.
Neue reguläre Stufendoubles mit 18 Sekunden Phase und drei Sekunden Start
müssen acht statt nur sechs normale Vorschläge je Bereich zulassen. Eine
zusätzliche reguläre Wiederherstellung mit zwei Sekunden Aufwand muss exakt
einmal gleichmäßig belastet werden; die Summe aus Bereichsansprüchen und
wirklichem Startaufwand darf das ursprüngliche Budget nicht überschreiten.
Die neue Auswahl enthält nur die neu hinzugefügten Reservefälle; die angepasste
bisherige Kaltstartprüfung wird im Restlauf geprüft. Alle Prüfungen bleiben
ausstehend; keine Test- oder Konvertierungsprozesse wurden dafür gestartet.

Die konkrete Vorlage wird für die Prüfung wie im Worker vorbereitet und auf
die Zeichenfläche begrenzt. Als Linienreferenz liegt die unveränderte
`source.png` des gemeldeten Laufs neben der eingefrorenen Vorlage. Für Verlauf,
Rahmen und Band werden gültige Vorschläge sowohl durch die Workerprüfungen als
auch durch die Entwurfsvorbereitung geschickt. Eine Modellreparatur zählt dabei
nicht als erfolgreicher Durchgang des ursprünglichen nativen Vorschlags.

Zusätzlich vorbereitet: unabhängige überlagerte Rechtecke, gespiegelte
Rahmenkopien, anisotrope Strichbreiten, unterschiedliche Stoppdeckkraft,
geschützte Komponenten, Marker und gestrokte Pfade sowie die engere
Symbolklauselerkennung. Zusätzlich bereitet `test_native_refinement_scheduling`
die Prüfung der bisherigen Phasenfolge und Fristen vor. Für passende
Konstruktionen muss der Aufruf der neuen Verfeinerung nach den Spezialfittern
und vor der Entwurfsschleife liegen; eine zweite nachgelagerte Ausführung ist
ausgeschlossen. Für andere Motive bleibt die Phasenfolge unverändert, auch
beim Abschluss durch ein erreichtes Qualitätsziel. Die eingefrorene AC0100-
Vorlage muss die Prioritätsklassifikation nach Aufbereitung und Begrenzung
bestehen; hinzugefügte Kreise, Dreiecke, Kurven oder Texte müssen sie aufheben.
Stufendoubles simulieren normale abgeschlossene
Arbeit ohne Schlafen, Rasterrendering oder echte Konvertierung; es handelt sich
nicht um künstliche Timeout-Prüfläufe. Geprüft werden auch der ursprüngliche
Eingang und das unveränderte Ergebnis bei einer Zusatzphase ohne Verbesserung.
Bestehende Module bleiben in `rest`.

Weiterhin offen sind sämtliche Laufzeitergebnisse. Eine pauschal veränderte
Verteilung des bisherigen Suchbudgets wurde entfernt. Die passende
Verlauf/Rahmen/Band-Familie gibt der neuen lokalen Verfeinerung allerdings
bewusst Vorrang vor der Entwurfsschleife innerhalb des bestehenden lokalen
Zeitanteils. Für sie kann die Entwurfssuche weniger Versuche durchführen.
Schon vorher verbrauchtes Budget oder ein Sitzungsabbruch können auch diese
Zusatzschritte verhindern; der reine Nachlauf ist für AC0100 kein belastbarer
Plan. Die vorhandenen Übernahmeprüfungen bleiben erforderlich.
Es wird weder allgemeine Regressionsfreiheit noch eine bestandene
AC0100-Konvertierung behauptet.
