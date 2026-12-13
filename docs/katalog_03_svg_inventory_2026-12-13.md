# KATALOG-03: Inventarannotation und begrenzte Kandidatenkorrektur

Branch `codex/katalog-03-svg-inventory`. Änderungen uncommittet, keine Tests,
Konvertierungen, Benchmarks oder CI gestartet. Dieses Paket ist **teilweise
umgesetzt und zur manuellen Prüfung vorbereitet**, keine vollständige Abnahme.
Die offenen Quellen-/Variantenentscheidungen aus KATALOG-02 bleiben offen.

## Drei Inventare und erste belegte Fehlerstelle

Die Originale wurden unmittelbar angesehen, die SVGs als XML gelesen. Das ist
eine nachvollziehbare Agentenannotation, kein unabhängiger menschlicher Audit.
Die folgenden Pfade beziehen sich auf `diagnostics_40_2026-12-13/`.

| Fall / Belegordner | Sichtbares Original | Textliches Soll | Native SVG-Elemente / Transformation | Erste belegte Fehlerstelle |
|---|---|---|---|---|
| [GE1000_L](diagnostics_40_2026-12-13/25-GE1000_L/original.jpg) | Ein umrandetes quadratisches Feld unten im Bild, horizontaler Hell-Dunkel-Verlauf | Ein Quadrat; horizontaler Verlauf links weiss, rechts grau | `selected.svg`: `background_gradient` und `main_rect`, beide `rect`, Breite 17.856, Höhe 14.28; y=16.17 bzw. 14.97. Gemeinsames `translate(-0.021390 0.048763) scale(1.001426)` | Kandidat falsch: ungleiche Seiten und gegeneinander verschobene Füllung/Kontur. Die Meldung `square:1:0` ist berechtigt. |
| [SE0071](diagnostics_40_2026-12-13/09-SE0071/original.jpg) | Ein rechteckiges umrandetes Feld mit „T“ und einer senkrechten Leitung vom unteren Rand nach unten | Referenz AC0811 mit Ersetzung „Kreis viereckig anstatt rund“; keine eindeutige Quadratforderung. Donor enthält den Kreis. Formersetzung ist in KATALOG-02 ausdrücklich offen | `selected.svg`: weiss gefüllter Hintergrund, Verlaufsrechteck und deckungsgleiche Rechteckkontur bei (0.98,1.26), 23.04×36.48; gemeinsame Verschiebung und Rotation 0.0613°. Kein Text und keine Anschlusslinie | Ungeklärte Formersetzung plus tatsächlich unvollständiger Kandidat. Kein Nachweis eines übersehenen nativen Kreises; Kreisprüfung nicht lockern. |
| [AC0820_L](diagnostics_40_2026-12-13/11-AC0820_L/original.jpg) | Ein Kreis mit „CO“ und hochgestellter „2“ | Donor AC0800: grauer Kreis mit Rand und Hintergrund; Zusatzlabel „CO^2“, 2 hochgestellt | `selected.svg`: ein `circle` bei (13.5,17), r=11.5; zwei `text`-Elemente für CO und 2, getrennte Schriftgrössen/Anker, jeweils horizontale Skalierung 0.89 | Mehrere Textknoten bedeuten hier eine Beschriftung. Historisches `all:1:2` beweist keinen zusätzlichen Kreis. Historischen Vertrag, Referenzauflösung und Labelprüfung getrennt beurteilen; keine pauschale Textknotenfusion. |
| [AC0521_L](diagnostics_40_2026-12-13/02-AC0521_L/original.jpg) | Ein hochkantiges umrandetes Verlaufsrechteck mit drei getrennten senkrechten Strichen in einer mittigen Achse | Text nennt zuerst drei horizontale Linien und ersetzt diese durch drei vertikale; historischer Runtimevertrag zählt sechs Linien | Alte `selected.svg`: weisser Hintergrund, 64 schmale gefüllte `rect`-Streifen für den Verlauf, eine Kontur; gemeinsame geringe Rotation/Translation. Neue Ausgabe: Hintergrund, ein Verlaufsrechteck und sechs native `line`-Elemente | Alte Streifen werden als Linien gezählt (`line:6:64`). Das ist eine Darstellungs-/Inventargrenze; der Textvertrag und die neue Ausgabe sind dadurch noch nicht unabhängig fachlich vollständig bestätigt. |

Jeder Ordner enthält `description.txt`, `selected.svg` und `evidence.json` mit
Quellen- und SVG-Hashes. Die [KATALOG-02-Herkunftsketten](katalog_02_source_findings_2026-12-13.json)
halten Referenztexte und Varianten fest. Es wurde kein Originaltext geändert.

## Alte und neue AC0521-Ausgabe auseinanderhalten

Das eingefrorene `02-AC0521_L/selected.svg` ist die **alte** Ausgabe, SHA-256
`44931c2055f2298d44ee5b43f9bdcc5efde7e5726f2b13b583d73e786347d6ac`.
Ihre alte Messung ist negativ. Die neue Ausgabe aus dem bereits vorhandenen
Lauf `20261213-105021-a4aaca29` wurde unverändert als
[AC0521_L_after.svg](katalog_03_evidence/AC0521_L_after.svg) gesichert,
SHA-256 `365cc5dde8b6f2de92f496f27c2d62f93e5c83f2c77130ff9dfb43cbd0e2288a`.
Der [unverändert kopierte Vergleichsbericht](katalog_03_evidence/AC0521_L_quality_comparison.json)
weist beide Hashes und die bestandenen neuen Runtime-/Rastergates aus.
Der Bericht stammt aus dem früheren Benutzerlauf, nicht aus dieser Umsetzung.
`complete_semantic_certification` ist darin ausdrücklich falsch. Die sechs
Linien der neuen Ausgabe sind keine unabhängige Bestätigung der sichtbaren
drei Striche. Keine Streifen heuristisch zu fehlenden Strichen umdeuten.

## Allgemeine Korrektur und Darstellungsumfang

Der generische Geometry-IR-Panelzweig behandelte „Quadrat“ als Rechteckhinweis
und verwendete unabhängig skalierte Normalbreiten/-höhen. Jetzt erhält ein
eindeutig einzelnes Quadrat ein `shape: square` an Kontur und Verlaufsfeld.
Die gemeinsame Bounding-Box-Auswertung berechnet gleiche Seiten erst in
Ausgabekoordinaten, hält die Mitte fest und passt die Form in die vorhandene
Box ein. Damit bleibt die Form auch nach Boxänderungen und auf rechteckigen
Leinwänden quadratisch. Gemischte Rechteck-/Quadratinventare werden nicht
pauschal umgedeutet. Keine Bildnamen-Ausnahme, keine Gate-/Budgetänderung.

Das repariert die allgemeine Konstruktion eines Quadrat-Panel-Seeds. Es
repariert bestehende importierte falsche SVGs nicht rückwirkend; ihre
unabhängig verschobenen Füll-/Konturboxen bleiben ein eigener Fehler. Eine
unabhängige Mutation beider Boxen wird nicht zu einer Kontaktbindung erklärt.

Der vorhandene Prüfer unterstützt native `rect`, `circle`, `ellipse` sowie
lineare geschlossene Pfade/Polygone und nachgewiesen kollineare kubische
Segmente mit ihren Transformationen. Vier einzelne Linien werden nicht als
Quadrat zusammengesetzt. Allgemeine Kreis-Bézier-/Bogenpfade und unbekannte
Kurven werden nicht als analytisch geprüfte Kreise zertifiziert. Diese
Umsetzung erweitert den Prüfer nicht um unbelegte Formerkennung.

## Vorbereitete Prüfung und offene Abnahme

`tests/test_catalog_svg_inventory.py` enthält ausschliesslich neue Fälle:
Quadratkonstruktion auf drei Leinwandformaten mit/ohne Verlauf und nach
Boxänderung; gemischte/negierte Quadrattexte; transformierte Rechteck- und
Pfadquadrate mit fehlenden/doppelten Gegenproben; getrennte Linien/unbekannte
Kurven; nativer transformierter Kreis und anisotrope Beschädigung.
Nur dieses neue Modul steht in `new`. Sämtliche früheren Tests, auch die
Hintergrundlauncher-Korrektur, gehören jetzt zu `rest`.

Der Benutzer startet `run_tests_new.bat`, danach bei Grün `run_tests_rest.bat`
(oder die vorhandene Webserver-Hintergrundaufsicht). Fünf Minuten je Test
inklusive Setup/Teardown; blockierte Fälle protokollieren, übrige fortsetzen.
Keine zusätzlichen Plan-B-/Archivläufe.

Offen bleiben die Ausführung dieser Tests, unabhängige menschliche Annotation,
die Variantenentscheidung für SE0071, vollständige Label-/Hochstellungsabnahme,
die geometrisch belegte Behandlung alter Verlaufsstreifen sowie die reale
GUI-/CLI-Nutzenabnahme bei unveränderten Gates und Budgets. Deshalb bleiben
KATALOG-03 und die übergeordnete Nutzenabnahme offen.
