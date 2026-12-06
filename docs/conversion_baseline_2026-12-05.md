# CONVERSION-BASELINE-01 · Eingefrorene reale Ausgangsmessung

Das Diagnosepaket implementiert eine reproduzierbare Messung vor jeder
Änderung der Konvertierungsruntime. Eine Verbesserung der Konvertierungen
wird damit nicht behauptet. Die fachlichen Folgepakete für gemeinsame
Szenenübersetzung, allgemeine Formsymmetrie und Positionsabdeckung bleiben offen.

## Vorab festgelegter Umfang

Der [Manifeststand](../artifacts/evaluation/conversion_baseline_v1/manifest.json)
bindet 283 Python-Runtimedateien des Ausgangscommits
`b5308d78e092e03c2c7a42375c20c1117cd16ec0`, die unveränderten Originaldateien,
die vollständige damalige Beschreibungstabelle, Budgets und Annotationen.
Die Tabellenkopie wird aus Git gelesen; bestehende uncommittete Benutzeränderungen
werden weder eingefroren noch überschrieben.

| Verwendung | Familien und Fälle | Ausführung |
| --- | --- | --- |
| Entwicklung | Zweiweg-Aktuator: AC0204_M/L_sia; Quadrat mit Griff: AC0701_M/L; Kreis mit zwei Sehnen und T: AC0411_M/L | Sechs Originale, echte CLI und echter GUI-Worker, je drei Wiederholungen |
| Offengelegte Regression | Alle 33 AP4-Originale | CLI, je drei Wiederholungen; kein neuer Holdout |
| Aktive prospektive Reserve | Gesamte visuelle Unterklassen eigenständige Dreiecke, Zifferblätter und Kalender, insgesamt 21 Originale | Keine Konvertierung durch Messharness oder allgemeinen Katalogtestläufer; eigener Quellen-/Hashvertrag |

Die aktive Sperre steht in
[`real_composition_holdout_conversion_baseline.json`](../config/real_composition_holdout_conversion_baseline.json).
Alle dort verzeichneten Grössen- und Geometrieverwandten bleiben auf der
Reserveseite; neue Ableitungen müssen diese Familienzugehörigkeit übernehmen.
Namen und Bytehashes schützen zusätzlich umbenannte unveränderte Kopien.
Eine automatische Erkennung unbekannter neu beschnittener/umgezeichneter
Ableitungen wird nicht behauptet. Die Sperre trennt zugängliche Daten von
Reserven. AP4-Regressionen sind eine eigene Berichtsgruppe auf der zugänglichen
Seite, kein unabhängiger Split gegenüber den Entwicklungsfamilien.
Die aktive Reserve ist von beiden Gruppen getrennt. Historische Katalog-/Batchverwendung kann nicht
ausgeschlossen werden; dies ist kein blinder oder nachweislich nie zuvor
gesehener Holdout. HC0010, Rail und frühere Reserven bleiben unverändert gesperrt.

Der unveränderte Messmanifest enthält die ursprünglichen Reservekandidaten.
Beim vollständigen Quellenaudit wurde entdeckt, dass `AC0512_S.jpg` aus der
Drei-Balken-Familie bereits in `test_sample_frame_inset.py` verfeinert und
hochgeladen wird. Diese Familie ist bekannte Regression und wird nicht als
neue unabhängige Reserve ausgegeben. Die Kalenderfamilie ersetzt sie im
aktiven Freigabevertrag, vor jeder Änderung der Runtime und ausschliesslich
aufgrund des Quellenabgleichs, ohne Auswahl nach Konvertierungsqualität.
Alle 21 aktiven Familienmitglieder sind bytegebunden; der ursprüngliche
Messmanifest und die 39 ausgeführten Fälle wurden dabei nicht umgeschrieben.
Der Harness hat auch die ursprünglichen Kandidaten nicht konvertiert.

Der allgemeine Katalogläufer prüft nun alte und neue Sperren vor dem Start
eines Konverters und protokolliert ausgelassene Dateien. Er übergibt je Aufruf
ein frisches Verzeichnis mit genau einer zulässigen Datei: Familienfilter
können dadurch keine reservierten Geschwister und alte Arbeitsordner keine
zurückgebliebenen Bilder mitverarbeiten. Bestehende Regressionstests mit der
bekannten Drei-Balken-Familie bleiben erhalten. Die gezielte Sperrenabnahme
umfasst zusätzlich je 21 Tests unter Ubuntu und Windows.
Der breite Kataloglauf respektiert konservativ auch die ursprüngliche
Kandidatensperre im unveränderten Messmanifest: Die zwölf inzwischen als
bekannte Regression eingeordneten Drei-Balken-Bilder werden dort ebenfalls
ausgelassen. Das ist keine Unabhängigkeitsbehauptung für diese Familie und
keine Abnahme dieser zwölf Bilder durch den Kataloglauf. Ihre direkte
Bestandsprüfung bleibt erhalten; eine spätere Aufnahme in den allgemeinen
Kataloglauf braucht die ausdrücklich versionierte Aufhebung dieser Sperre.

Die visuellen Unterklassen sind genauer als die groben AP4-Klassen, aber keine
perfekte Ontologie. Die manuell geprüften Entwicklungsoriginale bilden drei
verschiedene Konstruktionen. Vorhandene Klassenfehler werden nicht still
durch ergebnisabhängige Neuauswahl korrigiert.

## Messung und Urteil

Die native GUI verwendet das unveränderte Profil `quick` (35/45 Sekunden),
die CLI dieselben Suchzeitangaben und Seed 42. Beide Pfade starten pro Fall
und Wiederholung mit leerer Historie und neutralem Dateinamen. Die CLI erhält
10.000 Renderings als zulässige Obergrenze des regulären Suchwegs. Die GUI behält ihre produktiven
Teilbudgets von 4096 Renderings für die Modellphase und einer Million für
den separaten Entwurfsweg. Das sind zwei getrennte Baseline-Schichten mit
gleicher maximaler Suchzeit, kein Vergleich gleichartiger Suchalgorithmen
unter identischer gemeinsamer Rendergrenze. Ein externer 100-Sekunden-Abbruch
schützt die Messung vor hängenden Prozessen; er ist keine zusätzliche Suchzeit.

Beide Wege erhalten denselben vom vorhandenen `Reflection`-Weg aufgelösten
und normalisierten Text; dieser tatsächliche Text und sein SHA-256 stehen in
jedem Einzelbericht. Der bestehende Weg gibt den Text unter anderem in
Kleinschreibung zurück. Das ist ein kontrollierter Aufruf mit neutralem Namen,
kein bytegleicher Replay des Katalogaufrufs mit ursprünglichem Dateinamen und
unverändertem Texteingabefeld. Besonders bei Schriftinhalt ist dies eine
zusätzliche Prüfgrenze. Die neuen Zahlen sind wegen dieser Eingabeaufbereitung,
anderer Budgets und der anderen Versuchsarme nicht direkt mit den historischen
AP4-Zahlen vergleichbar.

Auf Ubuntu und Windows entstehen jeweils 135 Einzelmessungen, insgesamt 270.
Pro Plattform und Shard werden 63 Protokoll-/Prüfertests ausgeführt. Der
Abschluss verlangt sechs vollständige Messshards und zwei Gesamtauswertungen.
Die breite bestehende Projekt-CI wird zusätzlich durch den Pull Request gestartet.

Die Bilanz unterscheidet das von der Beschreibung abgeleitete Inventar vom
vorab aus Originalpixeln annotierten Inventar. Die externe geometrische
Prüfung verwendet weder Runtime-Objektzahlen noch SVG-IDs. Sie prüft native
Formen und die ausdrücklich annotierten Kontakte, Diagonalen, Sehnen und
T-Verbindungen. Farben und Verläufe bleiben davon unabhängig; vorhandene
unveränderte Raster-/Beschreibungsgrenzen werden mit MuPDF und librsvg geprüft.
Zusätzlich werden feste Teilregionen separat auf Pixelfehler vermessen.

Der begrenzte externe Prüfer unterstützt gerade native Linien, Kreise,
Dreiecke und Rechtecke/Quadrate unter passenden Transformationen. Unbekannte
Kurven, Segmentierungen, Masken, versteckte Geometrie, transparente Striche,
CSS-Klassen oder andere nicht abgedeckte Kodierungen
werden **unverifiziert**, nicht als bewiesen fehlende Objekte bezeichnet.
Ein Runtime-/Rasterpass ohne externe Annotation zählt separat und ergibt
keinen vollständigen Erfolg. Das betrifft die AP4-Regressionen besonders.
Die Annotationen stammen vom implementierenden Agenten; ein menschlicher
Fachinventaraudit liegt nicht vor.

Das Datenfeld `complete_pass` bedeutet hier ausschliesslich: **eingefrorenes
externes Inventar, ausdrücklich gelistete Beziehungen und beide bestehenden
Raster-/Beschreibungsprüfungen bestanden**. Es zertifiziert nicht jede Aussage
im freien Originaltext. Beispielsweise erwähnt `AC0701_L` eine »horizontale
Mittelachse«, während der sichtbare Griff nach unten verläuft. Diese Aussage
ist im allgemeinen Szenenvertrag nicht abschliessend formalisiert; ein Pass
des annotierten unteren Anschlusses klärt diese Sprachfrage nicht. Die
vollständige Freitext-/Semantikabnahme und DESCRIPTION-SCENE-01 bleiben offen.

Exportierte Revisionen werden alle 0,2 Sekunden beobachtet und nach dem Lauf
geprüft. Die erste später vollständig bestätigte Revision liefert eine
obere Schranke für die Zeit bis zur ersten erfolgreichen Ausgabe. Interne
nicht exportierte Zwischenstände sind nicht nachträglich zeitlich zertifizierbar.
Ohne vollständigen Pass bleibt der Wert unbekannt; er wird nicht durch das
Zeitbudget ersetzt. Vorbereitung, kalte Worker-Ausführung, Prüfung und
Gesamtzeit sowie Median/p95 werden getrennt erhalten. Einmalige Initialisierung
der Messtools wird pro Shard zusätzlich ausgewiesen; Training findet nicht statt.

Die native GUI kann ihre erste Modellphase am eigenen Zeitlimit beenden,
bevor der Modellprozess seinen terminalen Kontext schreibt. Der Messharness
beobachtet dazu den unveränderten nativen Prozessbaumabbruch und erhält
Rückgabewert, Prozesskennung und Befehl; Budget und Abbruchmethode bleiben
unverändert. Nur zusammen mit tatsächlichen Modellrenderings, dem separaten
Entwurfsbericht und dem terminalen GUI-Zeitlimit gilt dies als belegter
nativer Abbruch. Der fehlende Kontext bleibt eine ausdrückliche
`observability_gaps`-Angabe. Renderingzahlen sind beobachtete Untergrenzen,
keine erfundenen vollständigen Gesamtzahlen. Ohne diese Belege bleibt ein
fehlender Kontext ein Protokollfehler. Zwölf zusätzliche Gegen-/Beobachtertests
sichern diese Unterscheidung und das unveränderte native Abbruchverhalten.

Die Fehlerbilanz benennt die früheste belegte Verletzung. Ein falsches
Textinventar bleibt sichtbar, auch wenn später das Budget endet. Wo eine
fehlende Ausgabe keine eindeutige Trennung zwischen nicht unterstütztem Modell
und ungeeigneter Startgeometrie erlaubt, lautet der Befund entsprechend
eingeschränkt. Eine kausale Einzelablation wird nicht vorgetäuscht.

## Belegte Übersetzungsgrenze

Der aktuelle reale CLI-/GUI-Eingabetext für `AC0204_M_sia` ergibt weiterhin
**drei Dreiecke, eine Linie und einen Kreis**. Vorab am Original annotiert
sind **zwei Dreiecke, drei Linien und ein Quadrat**. Der allgemeine deklarierte
Entwurf enthält keine Beziehungen. Für `AC0204_L_sia` bleibt der aufgelöste
Text ein Kompressor-Wiederverweis ohne prüfbares Forminventar. Diese Befunde
entstehen vor der Positionsoptimierung; zusätzliche zufällige Verschiebungen
korrigieren das falsche Inventar nicht. Die gemeinsame Szenenübersetzung
bleibt deshalb das nächste Paket DESCRIPTION-SCENE-01. Die weiter geplanten
Symmetrie- und Positionspakete behalten ihren vollständigen allgemeinen Umfang.

## Abnahmezustand

Die [vollständige Actions-Messung](https://github.com/MobyDickDick/ImageConverter/actions/runs/47560696259)
für Implementierungscommit `fdc2edad96fe26ebfe5ec46c2981203608ad50bb` ist
bestanden: sechs Messshards mit je 63 bestandenen Protokolltests, 270
ausgeführte Messungen und beide vollständigen Plattformauswertungen.
Null Prozesszeitüberschreitungen, Ausführungs-/Evidenzfehler oder Reserveversuche.
Im abgenommenen Messlauf fehlen keine terminalen Kontexte; die ausdrücklich
abgesicherte native Abbruchvariante bleibt für künftige Messungen erhalten.
Die breite Projekt-CI ist einschliesslich aller 56 Jobs und acht
Katalog-Shards bestanden. Zusammen mit den ergänzenden Workflows sind
alle sieben Workflows und 84 Jobs des Implementierungsstands grün;
es gibt dort keine fehlgeschlagenen oder ausstehenden Prüfungen.
Lokale Tests, Konvertierungen, Renderings und Benchmarks wurden nicht ausgeführt.

Alle acht erweiterten Testshards sind bestanden: zusammen 8648 Pässe,
neun bestehende Skips, 32 erwartete Fehlschläge (Xfail) und 21 ausgeschlossene
Fälle. Die 42 Kerntests sowie die gezielten Paket-/Reservesperrentests haben
keinen Skip/Xfail. Die breite CI enthält weitere getrennte Plattform-/Profilausschlüsse;
ihre Einzelbilanzen bleiben im nachprüfbaren Prüfnachweis erhalten. Ein grüner
CI-Job bedeutet keine vollständige Konvertierung aller darin vermessenen Bilder.

| Actions-Prüfung am Implementierungsstand | Ergebnis |
| --- | --- |
| [Ausgangsmessung und Vollständigkeit](https://github.com/MobyDickDick/ImageConverter/actions/runs/47560696259) | 8/8 Jobs, 270 Messungen |
| [Reservesperre](https://github.com/MobyDickDick/ImageConverter/actions/runs/47560696377) | 2/2 Jobs, je 21 Tests |
| [Breite Projekt-CI](https://github.com/MobyDickDick/ImageConverter/actions/runs/47560696306) | 56/56 Jobs einschliesslich aller acht Katalog-Shards |
| [Suchrouten](https://github.com/MobyDickDick/ImageConverter/actions/runs/47560696346) | 11/11 Jobs |
| [Suchhistorie](https://github.com/MobyDickDick/ImageConverter/actions/runs/47560696337) | 3/3 Jobs |
| [Vorlagenvorschau](https://github.com/MobyDickDick/ImageConverter/actions/runs/47560696333) | 2/2 Jobs |
| [Manuelle Katalogverträge](https://github.com/MobyDickDick/ImageConverter/actions/runs/47560696285) | 2/2 Jobs |

Der dauerhafte [Prüfnachweis](../artifacts/evaluation/conversion_baseline_v1/checks.json)
enthält alle Job-IDs, Statuswerte, verfügbaren Testsummen, Skip-/Xfail-Grenzen,
beide negativen Pilotbefunde und sämtliche acht Katalog-Prozesslisten.
Diese umfassen **1744 unterschiedliche Dateien ohne Prozessfehler/Timeout**.
Von 1783 im Katalogläufer unterstützten BMP-/JPEG-/PNG-Dateien wurden 39
reservierte Namen/Bytekopien ausgelassen; keine der 21 aktiven Reserven
steht in den Prozesslisten. Sieben weitere Dateien im Eingabewurzelverzeichnis
liegen ausserhalb dieses Läuferumfangs, darunter GIFs und Beschreibungstabellen.
Die Katalog-Artefakte belegen Prozessdurchläufe und Reserveschutz, keine
unabhängige vollständige Qualitätsfreigabe dieser 1744 Bilder. Die internen
Qualitätsablehnungen bleiben in den Actions-Berichten erhalten.

Der abschliessende Commit speichert ausschliesslich Bericht, Roadmap und
Ergebnisse mit `[skip ci]`, damit diese Belegsicherung keine identische
vollständige Katalogkonvertierung erneut auslöst. Die verlinkte CI prüft
ausdrücklich Implementierungscommit `fdc2edad96fe26ebfe5ec46c2981203608ad50bb`.
Statischer Git-Abgleich bestätigt unveränderte Runtime, Werkzeuge, Tests,
Konfiguration, Workflows, Abhängigkeitserklärungen und eingefrorene Eingaben.
Für den reinen Dokumentations-/Belegcommit wird kein neuer CI-Lauf behauptet.

Die dauerhafte [Bilanz mit allen 270 Einzelwerten](../artifacts/evaluation/conversion_baseline_v1/summary.json)
enthält auch Eingabe-/Ausgabehashes, beide Rendererprüfungen, regionale Fehler,
sechs konkrete Übersetzungszeugen und die gebundenen Actions-Artefakte.
Die vollständigen Rohjournale/SVGs liegen in den verlinkten Actions-Artefakten
mit 30 Tagen Aufbewahrung; die hier gespeicherte kompakte Bilanz bleibt im Repo.

| Plattform / Entwicklungsweg | Annotierte Pässe je Wiederholung, jeweils von 6 | Median Gesamtzeit | p95 Gesamtzeit |
| --- | --- | --- | --- |
| Ubuntu / CLI | 3 / 3 / 3 | 4,16 s | 6,89 s |
| Ubuntu / GUI | 2 / 2 / 2 | 45,61 s | 45,82 s |
| Windows / CLI | 3 / 3 / 3 | 3,70 s | 16,39 s |
| Windows / GUI | 2 / 2 / 2 | 45,88 s | 46,27 s |

Die Zeiten enthalten Vorbereitung, kalte Konvertierung, Export und unabhängige
Prüfung. Die einmalige Initialisierung beträgt zusätzlich summiert 0,17 s auf
Ubuntu und 0,28 s auf Windows; die Summe der drei Shard-Wandzeiten 1261,19 s
beziehungsweise 1372,95 s. Es findet kein Training statt. Jede Kostenkomponente
und alle Zeiten bis zum ersten zertifizierbaren Export bleiben einzeln erhalten.
Die Plattformzeiten sind keine kontrollierte Hardwaregegenüberstellung.
Python 3.10.11, die tatsächlich installierten Python-Pakete und die jeweiligen
librsvg-Stände sind in der Bilanz erhalten. Die Paketinstallation ist nicht
vollständig gesperrt; spätere gepaarte Vergleiche müssen diese Umgebungen
erhalten oder den Ausgangsarm unter dem neuen Stand erneut messen.

| Originale | CLI, je 3 Wiederholungen auf beiden Plattformen | GUI, derselbe Umfang | Frühester belegter Befund |
| --- | --- | --- | --- |
| AC0204_M/L_sia | Je 0/3, keine Ausgabe | Je 0/3, unvollständige Entwürfe | Textinventar / unaufgelöster Wiederverweis |
| AC0701_M/L | Je 3/3 im annotierten Vertrag | Je 3/3 im annotierten Vertrag | Erste zertifizierbare GUI-Ausgabe bereits nach 6,09–8,84 s; Gesamtende erst nach rund 45,5 s |
| AC0411_M | Je 0/3 | Je 0/3 | Inventar und annotierte Beziehungen bestanden; mindestens ein Renderer verletzt Foreground-IoU 0,85 |
| AC0411_L | Je 3/3 | Je 0/3 | GUI-Inventar/Beziehungen bestanden, aber IoU nur 0,697–0,762; CLI besteht beide Rasterprüfungen |

Bei `AC0411_M` liegt der globale normalisierte MSE in den ausgeführten Wegen
zwischen etwa 0,00049 und 0,00112. Trotzdem bleibt der IoU-Verstoss bestehen:
ein kleiner mittlerer Pixelfehler ist keine vollständige Freigabe. Bei
`AC0204_M_sia` beträgt der GUI-Fehler in der eingefrorenen Anschlussregion
rund 0,0435, im Kopf rund 0,0247 und an den Flügeln rund 0,0210. Diese
Teilregionswerte sind Diagnosen, keine neu eingeführten oder gelockerten Gates.

Die 33 offengelegten AP4-Regressionen haben auf Ubuntu 15/15/15 reine
Rasterpässe, auf Windows 16/16/15. `AC0140_L` hat unter Windows in den ersten
beiden Wiederholungen eine Rasterausgabe, in der dritten keine. Diese Variation
bleibt sichtbar. Ohne externes Fachinventar sind alle 99 Regressionen pro
Plattform **nicht vollständig zertifiziert**; daraus werden weder null
fachlich richtige Bilder noch eine Gesamtkatalogquote abgeleitet. Ihre
mediane Gesamtzeit beträgt 2,62 s / 2,94 s und p95 10,70 s / 10,48 s
(Ubuntu / Windows). Kein Vergleichsarm wurde durch Runtimeänderungen verbessert.

Der [Messstand 3f6eaa747](https://github.com/MobyDickDick/ImageConverter/actions/runs/47559126495)
blieb wegen drei fehlender terminaler Modellkontexte unter Windows negativ.
Die Rohbelege zeigten native GUI-Zeitlimitabbrüche mit weiterlaufender
Entwurfsphase und gespeichertem SVG. Dieser Lauf wird nicht als vollständige
Abnahme verwendet. Der anschliessende Harnessstand beobachtet den tatsächlichen
nativen Abbruch und weist die Protokolllücke ausdrücklich aus; die vollständige
Messung wird damit erneut ausgeführt.

Der [erste unvollständige Messlauf](https://github.com/MobyDickDick/ImageConverter/actions/runs/47552490916)
bestand die ursprünglichen 24 Protokolltests, war aber keine Abnahme: Die CLI
wies die nur für freie Grundformensuche erlaubte Million Renderings bereits
bei der Argumentprüfung zurück. Vor der vollständigen Messung wurde deshalb
für alle regulären CLI-Läufe die zulässige Grenze von 10.000 festgelegt;
es wurde kein anderer Suchalgorithmus aktiviert. Eingaben und Annotationen
bleiben unverändert. Ausserdem bleiben abgelehnte Beschreibungen jetzt als
Eingabebefund erhalten und brechen den Messharness nicht vorzeitig ab. Zusätzliche
Negativkontrollen sichern alle drei Relationsverträge, Gegenbelege zu behaupteten
Erfolgen, ungültige Zeiten und die Bindung des Gesamtergebnisses an Manifest/Commit.
