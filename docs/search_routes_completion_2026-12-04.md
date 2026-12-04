# SEARCH-ROUTES-03 · Vollständige Adapterabnahme

## Umfang und Stand

PR [2108](https://github.com/MobyDickDick/ImageConverter/pull/2108) bearbeitet das
gesamte Paket: die verbleibenden 17 Spezialfits des historischen Inventars,
analytische Registrierung, semantische Parameter, Composite-Konturen und
gemeinsame Lokalisierung unveränderlicher SVG-Bauteile. Glocke und axiales
Verlaufsrechteck bleiben mit ihren bereits vorhandenen Modelladaptern angebunden.
Der Abschluss bleibt bis zur vollständigen Actions-Abnahme offen.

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
Actions-Artefakte gespeichert. Der endgültige CI-Stand wird nach Abschluss
der laufenden Prüfungen hier und im PR ergänzt.

Es wurden keine lokalen Tests, Testkonvertierungen oder Benchmarks gestartet.
Heruntergeladene Actions-Artefakte wurden ausschliesslich gelesen.
