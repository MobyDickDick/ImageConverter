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
| Neue prospektive Reserve | Gesamte visuelle Unterklassen eigenständige Dreiecke, Zifferblätter und drei Balken | Null Konvertierungen, Fits oder Beschreibungsübersetzungen in diesem Paket |

Alle bekannten Grössen- und Geometrieverwandten der sechs ausgewählten
visuellen Unterklassen bleiben jeweils im selben Split, einschliesslich
zukünftiger Ableitungen. Die neue Reserve ist von den Entwicklungsfamilien
und den AP4-Fällen getrennt. Historische Katalog-/Batchverwendung kann nicht
ausgeschlossen werden; dies ist kein blinder oder nachweislich nie zuvor
gesehener Holdout. HC0010, Rail und frühere Reserven bleiben unverändert gesperrt.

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

Auf Ubuntu und Windows entstehen jeweils 135 Einzelmessungen, insgesamt 270.
Pro Plattform und Shard werden 51 Protokoll-/Prüfertests ausgeführt. Der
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

Exportierte Revisionen werden alle 0,2 Sekunden beobachtet und nach dem Lauf
geprüft. Die erste später vollständig bestätigte Revision liefert eine
obere Schranke für die Zeit bis zur ersten erfolgreichen Ausgabe. Interne
nicht exportierte Zwischenstände sind nicht nachträglich zeitlich zertifizierbar.
Ohne vollständigen Pass bleibt der Wert unbekannt; er wird nicht durch das
Zeitbudget ersetzt. Vorbereitung, kalte Worker-Ausführung, Prüfung und
Gesamtzeit sowie Median/p95 werden getrennt erhalten. Einmalige Initialisierung
der Messtools wird pro Shard zusätzlich ausgewiesen; Training findet nicht statt.

Die Fehlerbilanz benennt die früheste belegte Verletzung. Ein falsches
Textinventar bleibt sichtbar, auch wenn später das Budget endet. Wo eine
fehlende Ausgabe keine eindeutige Trennung zwischen nicht unterstütztem Modell
und ungeeigneter Startgeometrie erlaubt, lautet der Befund entsprechend
eingeschränkt. Eine kausale Einzelablation wird nicht vorgetäuscht.

## Abnahmezustand

Implementierung und Eingaben sind vorbereitet. Die Actions-Messung und die
vollständige Projekt-CI stehen vor dem ersten Lauf noch aus. Das Paket bleibt
bis zur geprüften vollständigen Bilanz offen. Ergebnisse und direkte Links
werden nach der GitHub-Abnahme ergänzt; lokale Tests, Konvertierungen,
Renderings und Benchmarks wurden nicht ausgeführt.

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
