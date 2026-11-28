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

Die [abschliessende GitHub-Actions-Abnahme](https://github.com/MobyDickDick/ImageConverter/actions/runs/46185152646)
für Implementierungscommit `5b34039cb22ab6f86e09b13315ae44df25b4afe4` ist
vollständig abgeschlossen: **vier erfolgreiche Jobs, keine ausstehenden oder
abgebrochenen Jobs dieses Workflows**.

| Plattform | Neue Verträge und gemeinsamer Kontext | Bestehende Regressionen | Unveränderte Basis |
| --- | --- | --- | --- |
| Ubuntu 24.04 | 32 bestanden, keine Fehler/Überspringungen | 111 bestanden, 1 fehlgeschlagen, 2 xfail | dieselben Ergebnisse |
| Windows | 32 bestanden, keine Fehler/Überspringungen | 112 bestanden, 2 fehlgeschlagen | dieselben Ergebnisse |

Die Vergleichsjobs bestätigen **keine zusätzlichen Fehler oder neuen
Überspringungen**. Die einzelnen vorbestehenden Fehler bleiben fehlgeschlagene
Tests:

- Beide Plattformen: `test_catalog_correction_and_neutral_filename_declare_the_same_full_inventory`
  erwartet einen anderen Wortlaut als der versionierte Katalog.
- Windows zusätzlich: `test_real_gui_worker_converts_anonymous_upload_without_template`
  beendet seinen bisherigen Warte-/Qualitätsvertrag nicht erfolgreich.
- Ubuntu: dieser GUI-Test und
  `test_real_worker_with_neutral_filename_creates_an_honestly_rated_svg`
  bleiben durch die bestehende 30-Sekunden-Regel `xfail`; das sind keine
  bestandenen GUI-Abnahmen.

Die zusätzlichen regulären GUI-/Browserjobs sind auf beiden Plattformen
erfolgreich. Ihre breitere `gui-regression-comparison` läuft im folgenden
Snapshot noch. [Maschinenlesbarer CI-Snapshot, Vergleichsentscheidungen und
Artefakthashes](../artifacts/evaluation/model_continuation_2026-11-28/summary.json)
halten die genaue Zuordnung fest; JUnit und `comparison.json` stehen in den
vier Workflow-Artefakten für 14 Tage bereit.

**Die breite CI ist nicht grün.** Snapshot 2026-11-28 20:23:10 UTC: ausserhalb
des gezielten Vier-Job-Workflows 21 erfolgreiche,
19 fehlgeschlagene und 13 ausstehende/laufende Jobs.
Diese Fehler wurden nicht in diesem Paket als behoben oder pauschal als geerbt
eingestuft.

Fehlgeschlagen: `distinct-raster-preparation`, `fallback-structure`, `same-paint-overlap`, `dot-panel-registration`, `svg-text-baseline`, `visible-primitive-scenes`, `rounded-composition`, `clipped-rectangular-gradient-parent`, `clipped-gradient-parent`, `named-scene-references`, `component-value`, `mixed-overlap-composition`, `full-heavy-conversion-suite`, `fused-primitive-scenes`, `regression-checks`, `layered-primitive-scenes`, `component-splits`, `semantic-wording-robustness`, `rounded-gradient-scenes`.

Noch ausstehend/laufend: `gui-regression-comparison`, `pytest-profile-matrix (extended, 60)`, `batch-artifact-drift-gate`, `full-catalog-conversion (1)`, `completion-profile`, `full-catalog-conversion (4)`, `full-catalog-conversion (5)`, `full-catalog-conversion (2)`, `safe-baseline`, `full-catalog-conversion (3)`, `full-catalog-conversion (0)`, `full-catalog-conversion (7)`, `full-catalog-conversion (6)`.

Die vorausgehenden fehlgeschlagenen CI-Läufe bleiben im
[Pull Request #2093](https://github.com/MobyDickDick/ImageConverter/pull/2093)
erhalten. Vier erste Vertragsfehler betrafen das irrtümlich mitgezählte
Erzeugen des Testreferenzbilds; die Budgetgrenzen wurden nicht geändert.
Der dabei aufgedeckte produktive Rückschritt der Timeout-Meldung wurde
korrigiert und mit den unveränderten Beschreibungstests nachgeprüft.

Aufgabenliste und Paketplan führen **SEARCH-ROUTES-03** als nächsten Schritt.
Der abschliessende Dokumentations-/Evidenzcommit verwendet `[skip ci]`;
Runtime, Tests und Workflow entsprechen dem oben geprüften Commit.
Für den Dokumentations-HEAD wird kein zusätzlicher Testlauf behauptet.
Keine allgemeine Steigerung der Katalogquote oder Laufzeit wird aus diesen
gezielten Vertragsprüfungen abgeleitet.
