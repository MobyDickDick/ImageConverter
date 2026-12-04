# SEARCH-ROUTES-03 · Zweiter Modelladapter: axiales Verlaufsrechteck

Stand: 4. Dezember 2026. Dieses begrenzte Paket setzt nach dem zusammengeführten
Glockenadapter (PR 2106) den nächsten `custom_fitter` im dokumentierten Inventar
um. AP 3 bleibt insgesamt offen; weitere 17 Spezialfits und die übrigen
Suchfamilien stehen aus. Der historische Inventarstand bleibt erhalten.

Der Adapter beschreibt die vier Rechteckgrenzen, zwei beziehungsweise vier
BGR-Farbstopps und bei vier Stopps die zwei inneren Knoten. Unterschiedliche
Schrittweiten berücksichtigen Pixel, relative Stopppositionen und Farbwerte.
Zeichenfläche, Mindestgrösse, beschriebene flache Orientierung, geordnete
Stopps und Farbgrenzen sind verbindlich. Palette, gegebenenfalls beschriebene
Glanz-/Schatten-/Rückkehrzonen und vollständige Pixelgates bleiben erforderlich.
Es entsteht weiterhin genau ein Rechteck ohne Kontur und ohne zusätzliche Objekte.

Bereits erfolgreiche analytische Fits behalten ihren bisherigen Ablauf und ihre
SVG-Bytes. Erst wenn alle bis zu fünf analytischen Proben scheitern, verfeinert
die gemeinsame Registrierung die beste Vier- und Zweistopphypothese. Vier vom
vollständigen 64-Bit-Seed abhängige Starts verschieben gegenüberliegende Seiten
gemeinsam und variieren zulässige innere Knoten. Weitere Koordinatenschritte
verändern Geometrie, Knoten und Farben. Schlechtere Zweige können einen bereits
vollständig bestandenen Kandidaten nicht verdrängen.

Analytische Proben und Registrierung nutzen denselben Bildcache, dieselbe
ursprüngliche Deadline und dasselbe Renderbudget. Die zusätzliche Modellgrenze
liegt bei insgesamt 512 frischen Renderings, höchstens 256 je Farbmodell;
es gibt kein neues Bildbudget. Ein unterstütztes, analytisch unlösbares Bild
wird im produktiven Dispatcher ausdrücklich von einer nicht unterstützten
Beschreibung unterschieden. Adapter und Suchzähler werden über die bestehende
`axial_panel_registration` gespeichert.

## Actions-Abnahme

Der Workflow `Axial panel search adapter` prüft Python 3.10.11 auf Ubuntu 24.04
und Windows. Ein unveränderlicher Vergleichsstand
`0f377f24d3548be1096b5caf077893c52c5ac038` läuft im selben Job mit denselben
Abhängigkeiten und demselben Evaluator, bevor der neue Fitter verglichen wird.
Neun positive und sechs negative Raster-/Beschreibungspaare werden mit Seeds
17, 18 und 2^64−1, 60 Sekunden und 600 Bildrenderings geprüft. Der Vergleich
bindet Raster und Beschreibung per SHA-256 und verlangt unveränderte
erfolgreiche analytische SVG-Bytes. Die Qualitätsgrenzen werden nicht verändert.

Verhaltenstests ergänzen echte Renderings mit absichtlich schlechten
analytischen Farbschätzungen, tatsächlichen anderen Geometrien, identischer
Seed-Wiederholung, Bilddeadline, kleiner Rendergrenze, Cache-Wiederverwendung,
unmöglichen Eingaben und verbotenen Parameterkombinationen. Bestehende
Rechteck-, Glocken-, Dispatcher-, Kontext- und explorative Tests laufen mit.
JUnit und beide Vergleichsberichte werden 30 Tage als Artefakte aufbewahrt.

## Erste Prüfung und Korrektur

Der [erste PR-Lauf](https://github.com/MobyDickDick/ImageConverter/actions/runs/47311002560)
besteht auf beiden Plattformen jeweils 151 Modell-/Kontexttests und 41
explorative Tests. Der feste Vergleich bleibt rot: alle 27 positiven Läufe
bestehen, aber nur 15 von 18 Negativläufen werden abgelehnt. Ein kleiner
schwarzer Zusatzstrich (`mark`) wird bereits vom unveränderten Ausgangsstand
bei allen drei Seeds akzeptiert. Die 95%-Quantilprüfung der orthogonalen
Farbabweichung erfasst diese kleine Störung nicht. Die Kontrollen bleiben
unverändert negativ erwartet; dieser Befund wird nicht durch gelockerte Gates
oder geänderte Testbilder verborgen. Berichtsfelder trennen geerbte und
zusätzliche Fehler, der Prozess bleibt bei jedem Qualitätsfehler erfolglos.

Die separate [CLI-Abnahme](https://github.com/MobyDickDick/ImageConverter/actions/runs/47311002623)
entdeckte eine neue Dispatcherregression: der Import von `panel_contract`
wurde durch den gleichnamigen Vertrag des Rahmenmodells überschrieben.
Die explizite Unterstützungskontrolle wies deshalb alle acht Rechteckfälle
ab. Der axiale Vertrag erhält einen eigenen Importnamen; zwei echte
Dispatcher-/Reflexionstests sichern beide Achsen und die Adapterdiagnose ab.
Die reguläre CI besteht im ersten Lauf 48 abgeschlossene Jobs; acht
Katalog-Shards laufen in dieser Momentaufnahme noch.

Ergebnisse des Korrekturlaufs werden nach Abschluss ergänzt. Es wurden keine
lokalen Tests, Konvertierungen oder Benchmarks gestartet. Actions-Artefakte
wurden lokal ausschliesslich als JSON, SVG-Text und Logs gelesen. Weitere
Spezialfits und allgemeine Katalogqualität werden durch dieses Paket nicht
freigegeben; die kleine Zusatzmarkierung bleibt eine offene Qualitätslücke.
