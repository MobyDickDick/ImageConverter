# SEARCH-ROUTES-03 · Vollständige Adapterabnahme

## Umfang und Stand

PR [2108](https://github.com/MobyDickDick/ImageConverter/pull/2108) bearbeitet das
gesamte Paket: die verbleibenden 17 Spezialfits des historischen Inventars,
analytische Registrierung, semantische Parameter, Composite-Konturen und
gemeinsame Lokalisierung unveränderlicher SVG-Bauteile. Glocke und axiales
Verlaufsrechteck bleiben mit ihren bereits vorhandenen Modelladaptern angebunden.
SEARCH-ROUTES-03 ist nach der definierten Adapterabnahme abgeschlossen.
Alle elf Actions-Workflows des geprüften Implementierungsstands sind grün;
die Prüfgrenzen der breiten CI stehen ausdrücklich im letzten Abschnitt.

## Native Modellverträge

`NativeRegistration` führt schlechte analytische Fits mit echten gekoppelten
Parameterstarts und anschliessenden Koordinatenproben weiter. Ein bereits
bestandener analytischer Fit bleibt erhalten. Der volle gewählte Seed bestimmt
die zusätzlichen Hypothesen. Namen und Schrittweiten der erlaubten Koordinaten
stehen unmittelbar beim jeweiligen Modell; dessen bisherige Gültigkeits-,
Farb-, Teil- und Inventarprüfungen bleiben verbindlich.

| Modelle | Veränderliche native Grössen und verbindliche Kopplungen |
| --- | --- |
| NestedPanel | Innenrechteck und beide Eckradien; Innenfläche bleibt im Aussenrechteck. |
| RadialDisk | Kreismittelpunkt, ein Radius, radiale BGR-Stopps; helle Mitte, dunkler Rand und runde Kontur. |
| CheckboxCheckmark | Rahmen, beide Schenkel, Knick und Farbe; zusammenhängendes sechseckiges Band und beschriebener Überstand. |
| Checkmark | Ein gemeinsamer Kreisdurchmesser, Schatten-/Strichbreiten und drei Knickpunkte; kreisförmige Scheibe und geordnete Schenkel. |
| ChevronPanel | Rechteckseiten, Dach-/V-Knick, Striche und Farbkorrekturen; Richtung, Palette und Rahmenmodell. |
| GradientArrow | Dreieckspitze/-basis, getrennter Schaft und Farbkorrektur; Richtung und sichtbarer Trennspalt. |
| GradientTube | Vier Aussenkanten und zwei Kappengrenzen; unveränderte gemessene Farben, geordnete Kappen und beide Verlaufsachsen. |
| InteriorMark | Sieben Grenzen des beobachteten Balken-/Stielzeichens; Topologie und vollständiger Einschluss. |
| LabeledSquare | Quadrat, verbundener Griff und native Zeichenlage/-grösse; Buchstabe und Fontmodell bleiben erhalten. |
| SquareStem | Quadratseiten, Konturen, verbundener Griff und gegebenenfalls beschriebene Innenmarkierungen; gemeinsam abgeleitete Quadrat-/Griffgrössen bleiben gesperrt. |
| Pump | Kreis, Kontur, drei Dreieckspunkte und drei Farben; innenliegendes Dreieck und beschriebene Richtung. |
| TriangleStem | Dreieck und getrennter rechteckiger Stiel, fünf Farben; helle Stielmitte und begrenzter Abstand. |
| SineDiagram | Achsen, Amplitude, Frequenz, Phase, Striche und Farben; beschriebener Wellenumfang und Anordnung. |
| StepDiagram | Feld, Kreis, Verbindungen und geordnete Stufenkurve; alle sichtbaren Teile bleiben erforderlich. |
| ThreeWayValve | Drei Ventilflügel, Stiel, Kreuz und Farben; Mittelpunkte und Flügel-/Stielanordnung bleiben gekoppelt. |
| ZigzagPanel | Rahmen, Perioden-/Phasenlage und Farben; beobachtete Strichfortsetzungen erhalten eigene Grenzen, ohne den Rahmen zu strecken. |
| SprayPanel | Gehäuse, Balken, Rahmen, Düsen und Strahlen jeweils mit eigener Maske; späte gekoppelte Strahlenproben dürfen bereits bestandene Teilgates nicht verschlechtern. |

SVG- und Geometry-IR-Renderings verwenden denselben Bildcache und dieselben
Render-/Zeitgrenzen. Native IR-Cacheeinträge sind keine exportierten SVGs und
keine Erfolgsnachweise. Eine unterstützte Beschreibung mit früher analytischer
Ablehnung wird ausdrücklich als `exhausted` statt `unsupported` protokolliert.
Die vorhandenen öffentlichen Ergebniszustände und Ablehnungsgründe bleiben
kompatibel.

Die festen Gegenproben haben drei zusätzliche Registrierungsfehler sichtbar
gemacht: kleine axiale Zusatzstriche verschwanden in einer Perzentilprüfung,
aus dem Rahmen ragende Zickzackstriche streckten fälschlich den Rahmen, und
kurze Beschriftungen konnten ihr Budget vor dem Vergleich einzelner nativer
Zeichen verbrauchen. Die Korrekturen erhalten die beobachtete Markierung,
trennen Rahmen- und Strichgrenzen und reservieren Zeichenverfeinerung im
bestehenden Gesamtbudget. Einzelzeichen müssen weiterhin ihre gemessene
Silhouette, Gross-/Kleinschreibung und vertikale Ausdehnung erhalten.

Sprühstrahlen werden nach Anpassung ihrer gemeinsamen Geometrie nochmals
einzeln geprüft. Nur verbleibende Fehler erhalten zusätzliche native
Strichelungs-, Phasen- und Endpunkthypothesen. Bereits bestandene Teilmasken
werden dabei geschützt. Ändert sich die gemeinsame Basis einer Dreiergruppe,
kompensieren gekoppelte Offsetwerte die Endpunkte der benachbarten Strahlen.
Start-/Endpunkt und Dash-Phase erhalten gemeinsame Hypothesen. Die bisherigen
Offsetgrenzen bleiben erhalten. Frühe Zwischenstufen haben kleinere Zusatzkontingente,
damit auch die produktive CLI ihre vollständige Endprüfung innerhalb derselben
Bilddeadline erreicht; die lokale Endgrenze von 0,002 bleibt verbindlich.

## Weitere Suchfamilien

- Analytische Registrierungen protokollieren Parameterrollen, Schrittweiten,
  Modellbereich, eigene Verlustfunktion und Portfolio-Freigabe. Eine maskierte
  Zwischenstufe erhält dadurch keinen vollständigen Erfolgsnachweis.
- Semantische Parameter verwenden den vollen Bildseed, harte Grenzen, gesperrte
  Parameter und bestehende Arm-/Stielkopplungen. Rundung darf keine harte Grenze
  überschreiten. Alle Rasterproben und Validierungsrunden teilen das Bildbudget.
- Composite-Konturen vergleichen zusätzliche tatsächliche Epsilon-Hypothesen
  im selben Kontext. Beschreibungsprüfungen gelten vor dem Vergleich; bestehende
  Gesamtausgaben werden weiterhin unabhängig geprüft.
- SVG-Bauteile behalten bis zu vier verschiedene lokale Treffer und vergleichen
  deren Kombinationen am geschichteten Gesamtbild in einer begrenzten Beam-Suche.
  Donorbytes, Farben, explizite Positionen und `vor`/`hinter` bleiben verbindlich.
  Zwei gleiche lokale Treffer dürfen nicht stillschweigend zwei Bauteile auf
  dieselbe Stelle legen.

Stillgelegte Restbildsuchen und automatischer Donortransfer werden nicht
wieder aktiviert.

## Feste Vergleiche und Actions-Nachweise

`Search route completion` prüft Windows und Ubuntu. Alle 17 nativen Modelle
erhalten unabhängige positive Raster, unmögliche Eingaben und eine tatsächlich
gerenderte schlechte Startgeometrie. Seeds 17, 18 und 2^64−1 sind enthalten;
gemeinsame Tests prüfen Seed-Wiederholung, andere Geometrien, Cache und Grenzen.
Ein separater Vergleich führt dieselben Raster und Beschreibungen mit demselben
Evaluator zuerst auf dem unveränderten Ausgangsstand
`b943fac955d9b2d24b960ff2110bc5aa81100d17` aus. Je Bild gelten auf beiden Seiten
180 Sekunden und 16.000 Renderings. SHA-256 bindet Raster, Beschreibung,
Evaluatorfixture und ausgegebene SVGs. Bereits bestandene analytische SVG-Bytes
müssen unverändert bleiben; aktuelle Qualitätsfehler bleiben rote Prüfungen.

Die axiale Abnahme behält ihre ursprünglichen 15 Fälle, drei Seeds, 60 Sekunden
und 600 Renderings sowie den früheren Baseline-Commit. Kleine zusätzliche
Markierungen müssen nun abgelehnt werden. Der historische Baseline-Schritt
verlangt genau die drei bekannten Fehlannahmen; die aktuelle Implementierung
muss alle Kontrollen korrekt entscheiden. Es werden keine Qualitätsgrenzen
gelockert oder alte Negativkontrollen umklassifiziert.

Das konservative statische Inventar verlinkt die zugehörigen Verhaltenstests.
Es setzt `behavior_verified` weiterhin nicht allein aufgrund statischer
Erreichbarkeit. JUnit, Vergleichsberichte, Kandidaten und Diagnosen werden als
Actions-Artefakte gespeichert. Der abgeschlossene CI-Stand und die
hashgebundenen Vergleichsmetadaten stehen nachfolgend und im PR.

Es wurden keine lokalen Tests, Testkonvertierungen oder Benchmarks gestartet.
Heruntergeladene Actions-Artefakte wurden ausschliesslich gelesen.

## Nachweis des Implementierungsstands

Geprüfter Runtime-/Test-/Workflow-Commit:
`0280bff6f235cce198c0a9aa29887f3550a64c1e`.
Die [vollständige Adapterabnahme](https://github.com/MobyDickDick/ImageConverter/actions/runs/47398486708)
und die [axiale Abnahme](https://github.com/MobyDickDick/ImageConverter/actions/runs/47398486664)
sind grün. Die folgenden Zahlen zählen Testausführungen je Plattform; ein
Checkbox-Modelltest liegt in zwei Matrixgruppen.

| Prüfung | Ubuntu | Windows |
| --- | ---: | ---: |
| Neue native Modelladapter | 54 | 54 |
| Beschriftungsverträge einschliesslich vier Bildseeds | 29 | 29 |
| Axiale, Glocken-, Dispatcher- und Kontextverträge | 159 | 159 |
| Explorative AP-1/2- und Galerieverträge | 41 | 41 |
| Gemeinsame Suchfamilien und Kontextverträge | 83 | – |
| Testfehler / übersprungene Tests | 0 / 0 | 0 / 0 |
| Feste native Vergleiche | 51/51 | 51/51 |
| Unveränderte vorher erfolgreiche native SVGs | 45/45 | 45/45 |
| Axiale positive SVGs / korrekte Negativentscheidungen | 27/27 / 18/18 | 27/27 / 18/18 |

Damit sind 649 gezielte Testausführungen erfolgreich. Der produktive
CLI-Teilvertrag im
[breiten Lauf](https://github.com/MobyDickDick/ImageConverter/actions/runs/47398486720)
ist ebenfalls grün: 32,434 Sekunden für den bisherigen Sprühnebelvertrag mit
29 abgelehnten Gegenproben sowie 82,451 Sekunden für fein gestrichelte Strahlen
mit 48 abgelehnten Gegenproben. Beide Renderer bestehen jeweils die unabhängige
Gesamt- und Teilprüfung. Dies sind gemessene CI-Läufe, kein allgemeiner
Laufzeitbenchmark. Die breite CI ist ebenfalls vollständig abgeschlossen:
56/56 Jobs sind erfolgreich, darunter alle acht Katalog-Shards mit zusammen
1.783 unterschiedlichen Dateien und 1.783 Prozessabschlüssen ohne Prozessfehler.
Es gibt auf diesem Implementierungsstand keine fehlgeschlagenen oder noch
laufenden Workflow-Prüfungen. Optionale Skip-Grenzen bleiben unten offengelegt.

[Versionierte Lauf-, JUnit- und Artefakthashes](../artifacts/evaluation/search_routes_completion_v1/summary.json)
und [feste Eingaben, SVG-Vergleichshashes und CLI-Gegenproben](../artifacts/evaluation/search_routes_completion_v1/checks.json)
halten den Nachweis fest. Die historischen Baseline-Fehler bleiben in den
Vergleichsmetadaten ausdrücklich erhalten.

## Prüfgrenzen der breiten CI

Die acht erweiterten Test-Shards bestehen mit 8.546 erfolgreichen Tests.
Zusätzlich melden sie 9 Skip-, 32 Xfail- und 21 abgewählte Fälle unter den
vorhandenen Testprofilregeln. Diese Fälle zählen nicht zu den bestandenen Tests.
Die 649 gezielten Adapter-/Familientest-Ausführungen haben dagegen weder
Fehler noch übersprungene Tests. Der zuvor betroffene breite SprayPanel-Shard
wechselt von 818 bestanden, 2 fehlgeschlagen und 14 Xfail auf 820 bestanden,
0 fehlgeschlagen und dieselben 14 Xfail; die beiden Adapterfehler wurden also
behoben und nicht in erwartete Fehlschläge umgewandelt.

`completion-profile` und `batch-artifact-drift-gate` beenden sich entsprechend
ihrem bestehenden optionalen Vertrag mit `SKIP`, weil im frischen Checkout
`artifacts/converted_images/reports/conversion_checkpoint.json` fehlt. Sie
belegen in diesem Lauf keine vollständige Checkpoint-/Artefaktdriftprüfung.
Die schwere Konvertierungssuite meldet 406 bestandene und 3 übersprungene Tests
wegen fehlender AC0811-/AC08-Ankerfixtures. Die separate Satisfactory-Batterie
vergleicht tatsächlich 31 Varianten und meldet keine Qualitätsregression.

Die Katalog-Shards prüfen den Abschluss ihrer CLI-Prozesse. Ein Rückgabecode 0
ist keine Zusage, dass jede Darstellung die Bild-/Beschreibungsprüfung besteht.
Die Berichte enthalten weiterhin Entwürfe und nicht ausreichend beschriebene
Fälle. Solche Eingaben werden durch den Adapterabschluss weder als hochwertige
Konvertierungen umklassifiziert noch durch unbeschriebene Rasterteile ergänzt.

Der anschliessende reine Nachweis-/Dokumentationscommit verwendet entsprechend
dem bisherigen Nachweisverfahren `[skip ci]`. Runtime, Tests und Workflows sind
identisch zum oben geprüften Implementierungscommit. Für den Nachweiscommit
wird kein eigener neuer Testlauf behauptet.
