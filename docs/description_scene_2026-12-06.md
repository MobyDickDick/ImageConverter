# DESCRIPTION-SCENE-01 · Gemeinsamer Vertrag, erster Umsetzungsschritt

## Forderungsabgleich

Die [vorrangige Aufgabenfolge](open_tasks.md) enthält die allgemeinen Forderungen
bereits. Die Anfrage betrifft `AC0203_M_sia.jpg`; der frühere Strategie- und
Baselinebericht behandelt ausdrücklich `AC0204_M_sia.jpg`. Diese unterschiedlichen
Eingaben werden weder gleichgesetzt noch als identische Messung ausgegeben.

| Forderung | Dokumentierter Auftrag | Stand dieses Schritts |
| --- | --- | --- |
| Vier Minuten Suchzeit werden nach etwa 20 Sekunden beendet | SEARCH-YIELD-01: gemeinsame Gesamtgrenzen, Teilbudgets und Abbruchgründe; bestehende GUI-Zeitregressionen | Keine neue Ursachenmessung oder Behebung des gemeldeten Laufs behauptet |
| Allgemeine Handlungspalette statt Dateinamenpatch | DESCRIPTION-SCENE-01 und RELATION-FIT-01 | Gemeinsamer native Szenenvertrag; keine Bildnamen oder Referenzkoordinaten in der Runtime |
| Quadrat im richtigen Grössenverhältnis | RELATION-FIT-01, POSITION-COVERAGE-01, regionale Bildprüfung | Bisher nur indirekt festgelegt; ausdrückliches offenes Abnahmekriterium unten ergänzt |
| Vertikale Formsymmetrie | SYMMETRY-CONTRACT-01, ausdrücklich mehrere Achsen und unabhängig von Farbe | Noch offen; unkompilierte Symmetrie bleibt im Teilprogramm sichtbar und blockiert dessen vollständige Freigabe |
| Richtige Strichzahl | DESCRIPTION-SCENE-01, vollständiges Inventar und Zugehörigkeit | Referenzmengen bleiben getrennt von Deklarationen; widersprüchliche Zahlen blockieren Endfreigaben |
| Zwei Dreiecke mit gemeinsamer Spitze | DESCRIPTION-SCENE-01 und RELATION-FIT-01 | Vorhandene Kontaktbeziehungen bleiben in der allgemeinen Suche erhalten; native Endprüfung ohne Vertrauen auf Runtime-IDs oder SVG-Markierungen |

## Implementierter Umfang

`description_assertions` liefert einen serialisierbaren `description_scene_v1`:
Originaltext und SHA-256, stabile Objektidentitäten und Inventar, exakte
Textausschnitte mit Offsets, Zugehörigkeit der beiden Diagonalen bei eindeutigem
Elternobjekt, vorhandene Kontakt-/Griff-/Innenbeziehungen, getrennte Stilvorgaben,
Widersprüche und nicht kompilierte Geometrieaussagen. Implizite Legacy-Erweiterungen
ohne direkte Textstelle bleiben ausdrücklich als solche markiert.

Die generische Inventaranalyse unterstützt Formadjektive am Kellenkopf für
Quadrat, Rechteck, Ellipse und Dreieck, Genitivformen und bestimmte Mengenverweise.
Ein zusätzlich ausdrücklich genannter Kreis bleibt erhalten. Zwei deklarierte
Dreiecke werden durch «die drei Dreiecke» nicht unbemerkt zu drei Objekten;
stattdessen bleibt die deklarierte Menge mit einer Konfliktmeldung erhalten.
Zitierte Beschriftungen und verneinte Elemente erzeugen keine solchen Objekte.

Modellwahl und allgemeiner Suchbericht transportieren diesen Vertrag. Der
allgemeine Suchweg übernimmt vorhandene vollständige Grundformenprogramme samt
Beziehungen und Stilbindung. Zuvor gingen diese beim Neubau eines Programms mit
denselben Objektzahlen verloren. Bei eindeutigem Elternobjekt werden die beiden
Diagonalen aus dessen gegenüberliegenden Ecken konstruiert; eine Verschiebung,
Drehung oder Grössenänderung erzeugt keine abgetrennten Diagonalen.

Die native Endprüfung bindet geometrisch erkannte Objekte injektiv an die
Beziehungen. SVG-Reihenfolge, IDs und `data-primitive-scene` sind kein Nachweis.
Sie prüft auch transformierte native Polygone und lineare Pfade sowie die
gemeinsame Zuordnung mehrerer Beziehungen. Zwei Kopien derselben Diagonale
erfüllen nicht die zwei verschiedenen Diagonalen des Elternobjekts.
Die Endprüfung berücksichtigt die tatsächliche Strichfläche der Elternecken:
Eine auf der inneren Konturkante endende Diagonale bleibt verbunden. Die
Abweichung ist durch die Strichbreite in beiden lokalen Kantenrichtungen
begrenzt und wird mit dem Elternobjekt transformiert; es gibt keine feste
Pixellücke als Freigabe. Die Suche konstruiert weiterhin exakte Eckendpunkte.
Ein gemeinsamer Dreieckseckpunkt setzt keine Gleichschenkligkeit voraus.
Gleichschenkligkeit und Gleichseitigkeit werden nur bei ausdrücklichem
Textbeleg gebunden und dann auch ohne Kontaktbeziehung geprüft. Generische
ungleichseitige native Dreiecke bleiben zulässig; ihre Kontaktpunkte werden
mit derselben gemeinsamen Objektzuordnung geprüft.
Gemischte Deklarationen binden Formadjektive an ihre jeweiligen Instanzen;
ein gleichseitiges Dreieck macht ein daneben deklariertes gleichschenkliges
Dreieck nicht ebenfalls gleichseitig. Ausdrückliche Gesamtgruppenverweise
werden getrennt behandelt; noch unauflösbare Attributbezüge bleiben als
Prüfhindernis sichtbar.
Unbekannte flektierte Beiwörter behalten dabei den Bezug zwischen Artikel,
Menge und Nomen; sie erzeugen keine zusätzliche Deklaration oder erfundene
Formeigenschaft. Die bestehende Gegenprobe mit einem abgetrennten Griff bleibt
unverändert aktiv und wird zusätzlich in der gezielten Vertragsprüfung geführt.
Beschnittene, hohle und zusammengesetzte Diagonalstriche bleiben als noch nicht
migrierte Beziehungen mit ihren bisherigen Prüfern sichtbar. Diese begrenzte
Migration behauptet für solche Darstellungen keine neue Punktrelationsabnahme.
Unkompilierte positive Symmetrie-, Parallelitäts- und Kontaktforderungen
blockieren vollständige Freigaben. Teilprogramme können weiterhin Entwürfe
suchen; ihre Einschränkungen stehen in Programm und Bericht.
Offene Entwürfe bleiben ausdrücklich unvollständig und durchlaufen weiterhin
die bestehenden Inventargrenzen; vollständige Freigaben brauchen alle Prüfungen.

## Abnahme und Grenzen

Der separat in PR 2117 geprüfte Implementierungsstand
`fded6de9e9a84a4737b3f3a34254794b797d5f44` besteht
[je 166 Vertragsprüfungen auf Ubuntu/Windows](https://github.com/MobyDickDick/ImageConverter/actions/runs/47628422372)
ohne Skip oder Xfail. Alle elf gezielten Workflows sind grün, einschliesslich
[echter GUI-Worker](https://github.com/MobyDickDick/ImageConverter/actions/runs/47628422491),
[Suchhistorie und Wiederverwendung](https://github.com/MobyDickDick/ImageConverter/actions/runs/47628422369),
[CLI-Prozess-/Exportprüfungen](https://github.com/MobyDickDick/ImageConverter/actions/runs/47628422388)
und [Suchrouten](https://github.com/MobyDickDick/ImageConverter/actions/runs/47628422341).
Die breite Projekt-CI war in diesem Snapshot noch ausstehend; keine grüne
Gesamtabnahme wird daraus abgeleitet.

Der anschliessende Nachtrag bindet unterschiedliche Formadjektive an einzelne
Instanzen und ergänzt Gesamtgruppenverweise. Er wurde nach dem Merge von
PR 2117 erstellt und wird zusammen mit der separat geprüften Registrierungskorrektur
aus PR 2118 in einem eigenen Integrations-PR gegen `main` bereitgestellt.
Die obigen Belege gelten für den genannten Implementierungsstand; die Kombination
und die zusätzlichen Attributprüfungen benötigen den neuen Actions-Lauf.

Neue unabhängige Sprach-/Geometriezeugen und bestehende Integrationen werden
ausschliesslich in GitHub Actions unter Ubuntu und Windows ausgeführt. Der neue
Workflow `Description scene contract` erzeugt JUnit-Artefakte für die
Vertragsprüfungen. Vorhandene Such-, Vorlagen-, Historien-, GUI- und breite
CI-Workflows übernehmen ihre bestehenden Integrationsprüfungen; diese werden
im neuen Workflow nicht zusätzlich dupliziert. Der erste Actions-Lauf zeigte Grenzen bei vererbten
Belegen und bei beschnittenen Strichdarstellungen sowie geänderte Diagnosefelder;
diese wurden in den nachfolgenden Implementierungsständen korrigiert.
Es wurden keine lokalen Tests, Renderings, Konvertierungen oder
Benchmarks ausgeführt. `git diff --check` ist ausschliesslich eine statische
Formatprüfung. Die vorgefundenen Benutzeränderungen an SVG/XML bleiben
ausserhalb dieses Arbeitspakets.

DESCRIPTION-SCENE-01 bleibt offen. Dieser Schritt ersetzt noch nicht sämtliche
Legacy-Geometry-IR-Erzeuger und Sprachprüfer. `bounded` kennzeichnet lediglich
den dokumentierten nativen Umfang, keine vollständige Freitextübersetzung.
Fehlende allgemeine Symmetrie-/Parallelitätskompilierung und mehrdeutige
Diagonalzugehörigkeit bleiben sichtbar. Eine allgemeine neue Erfolgsquote oder
erfolgreiche Rekonstruktion des gemeldeten Originals ist nicht nachgewiesen.

Nächste Abnahme innerhalb DESCRIPTION-SCENE-01: präzise Objekt-/Teilformreferenzen
auch bei mehreren möglichen Eltern, vollständige Migration der geometrischen
Startvorschläge auf denselben Vertrag und gepaarte reale GUI-/CLI-Abnahme auf den
bereits getrennten Entwicklungsfamilien. Die reservierten Familien bleiben
gesperrt. Danach folgen SYMMETRY-CONTRACT-01 und POSITION-COVERAGE-01 gemäss
Roadmap.

Für RELATION-FIT-01 gilt ausdrücklich als ergänzter offener Abschluss: Grössen
und Grössenverhältnisse jedes beschriebenen Objekts regional gegen das Original
prüfen, fehlerhafte Eltern-/Kindgrössen gezielt verändern und übergrosse Quadrate
als beschädigte Gegenproben ablehnen. Eine gute globale Pixelmetrik allein ist
dafür kein Nachweis. Das ergänzt die bestehende Forderung, ohne feste Masse aus
einem einzelnen Beispiel zu übernehmen.
