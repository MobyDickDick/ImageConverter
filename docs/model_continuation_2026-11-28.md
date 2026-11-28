# SEARCH-ROUTES-02 · Weitere Modelle nach schlechten Entwürfen

Die neue `ModelSelection` vergleicht Modellvorschläge im bestehenden Bildkontext.
Ein gültiges Ergebnis ungleich `None` beendet die Modellliste erst dann, wenn
die vollständigen Beschreibungs- und Pixelprüfungen bestanden sind. Ein schlechter
Entwurf bleibt erhalten, während weitere passende Modelle untersucht werden.

## Verhalten und Umfang

- Ergebniszustände: `passed` für ein vollständig geprüftes Ergebnis, `draft` für
  eine gültige Konstruktion unterhalb der Pixelgrenzen, `exhausted` für einen
  erfolglosen unterstützten Versuch oder ausgeschöpftes Budget, `unsupported`
  für eine nicht unterstützte Modellroute. Die vollständige Beschreibung wird
  vor und nach der Begrenzung auf die Zeichenfläche geprüft.
- Gespeicherte SVG-Bytes werden neu gerendert beziehungsweise aus dem gemeinsamen
  Rendercache gelesen. Vom Modell gemeldete Fehler oder mitgelieferte maskierte
  Raster ersetzen diese Prüfung nicht. Zwischenprüfungen können weder den besten
  Gesamtstand ersetzen noch einen vollständigen Erfolgsnachweis erzeugen.
- Der Vergleich bevorzugt vollständige Pässe und danach die bestehende gemeinsame
  Qualitätsbewertung. Gleichstände erhalten den früheren Stand. Kandidaten werden
  samt Raster und Metadaten kopiert; spätere Modelländerungen überschreiben den
  gespeicherten Stand nicht.
- Jede Verbesserung wird sofort über den bestehenden Artefakt- beziehungsweise
  Vorschaupfad veröffentlicht. Ein späterer Timeout liefert den bisherigen besten
  Stand zurück. Abbruch, ursprüngliche Bilddeadline und Rendergrenze werden vor
  jedem weiteren Modell geprüft. Modellwechsel eröffnen kein neues Budget.
- Angebunden sind die nicht zusammengesetzte Modellliste, vier priorisierte
  Beschreibungsverträge und Quadratregistrierungen, die semantischen Kreis-/
  Beschriftungsmodelle sowie die Modellphase der manuellen GUI-Entwurfssuche.
  Die anschliessende allgemeine Elementsuche mit ihrer bisherigen Profilzeit
  bleibt erhalten. Die explizit ausgewählte primitive Evolutionssuche und die
  übrigen Composite-/Bauteilalgorithmen behalten ihre eigenen Modellverträge.

Legacy-Fitter verwenden `None` sowohl für nicht unterstützte Beschreibungen als
auch für eine frühe erfolglose Analyse. Bei den vier priorisierten Verträgen ist
die Unterstützung ausdrücklich bekannt. Bei übrigen Legacy-Routen wird ein
erfolgloser Versuch mit tatsächlicher Renderarbeit als `exhausted`, ohne solche
Arbeit als `unsupported` protokolliert. Eine vollständige Unterscheidung früher
analytischer Ablehnungen benötigt die modellspezifischen Adapter aus
**SEARCH-ROUTES-03**. Das Protokoll legt diese begrenzte Aussage offen.

Die Zustände stehen in `params.model_selection` beziehungsweise im JSON-Bericht
der GUI-Entwurfssuche; einzelne Versuche erscheinen als `model_outcome` im
gemeinsamen Suchjournal. Bestehende Export-/GUI-Status bleiben kompatibel.
Ein unbekanntes Modell erzeugt keine Ersatzform. Die vorhandene generische
Beschreibungskonstruktion darf weiterhin nur beschriebene Elemente erzeugen.

## Prüfung

Alle Tests und Testkonvertierungen laufen ausschliesslich auf GitHub Actions.
Der Workflow `Model continuation` prüft Ubuntu 24.04 und Windows mit identischen
Verträgen. Neue Gegenproben enthalten reale SVG-Renderings, einen schlechten
ersten und erfolgreichen zweiten Versuch, beide Produktionsdispatcher,
Timeout/Abbruch/Deadline/Rendergrenze, Gleichstände, veränderte Modellpuffer,
maskierte Pässe, falsches Inventar, beschädigte SVGs, abgelehnte Modellgates und
eingebettete Raster. Ein zusätzlicher Vergleich verwendet den unveränderten
analytischen Kreisfitter als zweites Modell mit zwei Seeds.

CI-Nachweise und abschliessender Status werden nach dem GitHub-Lauf ergänzt.
Der erste Implementierungsstand und seine fehlgeschlagenen Versuche bleiben
im [Pull Request #2093](https://github.com/MobyDickDick/ImageConverter/pull/2093)
nachvollziehbar. Keine allgemeine Steigerung der Katalogquote oder Laufzeit wird
aus diesen gezielten Vertragsprüfungen abgeleitet.
