# Phase 0: neuester GitHub-Prüfstand vom 29.12.2026

Bearbeitungsbranch: `test`, Ausgangscommit
`b1d245247c5b15b65111af7053b52aa64c0e0920`.
Die Auswertung betrifft die neuesten PR-Läufe dieses Stands, nicht den
abgebrochenen Hauptlauf #2133 auf dem älteren `main`.

Der Benutzer hat während dieser Aufgabe eigene Test- und CI-Starts wieder
ausdrücklich freigegeben. AGENTS.md wurde entsprechend aktualisiert. Die
Regeln zu getrenntem `new`/`rest`, fünf Minuten je Test, keinen zusätzlichen
Plan-B-/Archivläufen und dem finalen Benutzercommit bleiben bestehen.

## Belegte Fehler und Korrekturen

### Manuelle Vorlage wurde nach der ersten Auswahl ersetzt

Quelle: [Sample and complete search history #314](https://github.com/MobyDickDick/ImageConverter/actions/runs/52543598144).
Windows-Job `162567445234` und Ubuntu-Job `162567445823`: jeweils zwei
fehlgeschlagene und 119 bestandene bestehende Regressionen. Auf beiden
Plattformen scheitern die Varianten `[False]` und `[True]` von
`test_resized_explicit_template_survives_reselection_and_retry`.

Der letzte Merge setzte die Erkennung einer ausdrücklich gewählten Vorlage
in `Jobs.use_best_svg` wieder auf `sample_pending` zurück. Dieses Merkmal wird
nach der ersten Auswahl gelöscht; dadurch konnte beim zweiten Aufruf ein
anderes Projekt-SVG die manuelle Vorlage ersetzen. Die vorhandene Funktion
`explicit_sample_selected` erkennt die dauerhafte Auswahl sowie ältere Jobs
mit der Herkunft `Geladene Vorlage`. Sie wird jetzt wieder verwendet.

Zusätzliche Regression im bestehenden Modul `tests/test_current_svg_reuse.py`:
`test_reloaded_explicit_template_wins_over_saved_and_approved_candidates`.
Sie prüft beide Speicherformen nach einem Neustart und stellt sicher, dass
besser bewertete Projekt-/Freigabekandidaten weiterhin erfasst werden, ohne
die ausdrückliche Auswahl zu überschreiben. Keine Qualitätsgrenze verändert.

### Vergleichsjob konnte vorhandene Katalogberichte nicht auswerten

Quelle: [Adaptive real catalogue #115](https://github.com/MobyDickDick/ImageConverter/actions/runs/52543598094).
Alle sechs Messjobs waren erfolgreich. Beide anschließenden Vergleichsjobs
(`162580998066`, `162580998094`) brachen mit
`ModuleNotFoundError: No module named 'cv2'` ab. Die neue Umfangsbestimmung
für zurückgestellte Fälle verwendet den vorhandenen Beschreibungsparser;
dieser benötigt die Projektabhängigkeiten. In diesen Jobs wurden sie bislang
nicht installiert. Die fehlenden Uploadberichte waren eine Folge dieses
Abbruchs, kein unabhängiger Qualitätsfehler.

Korrektur ausschließlich in `.github/workflows/adaptive-catalogue.yml`:
Der Vergleichsjob installiert vor dem Auswerten `requirements-dev.txt`.
Keine neue Suchfunktion, kein anderer Fallumfang und keine abgeschwächte
Paar-/Qualitätsprüfung. Der laufende lokale Python-Prüfstand bleibt durch
diese Workflowkonfiguration unverändert.

## Bisherige Prüfung der Korrekturen

### Weitere bestätigte Merge-Regressionen

Im neuesten Hauptlauf #2134 bricht Job `162567446105`
(`pytest-profile-matrix (extended, 60, 0, 8)`) bei der Testsammlung ab:
`mask_symbol_construction_lines` wurde beim letzten Merge entfernt, während
`test_symbol_construction_inventory.py` die Funktion weiterhin importiert.
Die vorhandene Funktion und ihre früheren Aufrufe in Szenenübersetzung und
Inventarbestimmung wurden wiederhergestellt. Eine neue kleine Regression
prüft nachfolgende eigenständige Linienverweise samt unveränderten Textbelegen.

Die gezielte Prüfung der benachbarten bestehenden Tests bestätigte zwei
weitere Verluste desselben Merges: die Behandlung nicht malender
Editor-Zweipunktpfade und die native Verfeinerungsphase im Sampleablauf.
Die vorher vorhandene Stil-/Strichprüfung wurde wiederhergestellt;
`imageConverterSample.py` wurde exakt auf seine bereits vorhandene Version
aus `main` zurückgeführt. Keine neue Suche oder gelockerte Prüfung ergänzt.
Danach bestanden alle 64 gezielt ausgewählten bestehenden Fälle in diesen
Bereichen einschließlich der beiden ursprünglichen GUI-Fehler.

### Zusätzlich bestätigter lokaler Hausfehler

Der ältere offene lokale Fall `GE0346-fit_house_disk` wurde erneut geprüft.
Eine instrumentierte Wiederholung legte die vorhandenen Kandidaten und ihre
Qualitätsbilanz ab. Die erste Abweichung war ein Innenbereichsfehler von
0,0388069 bei erlaubten 0,035. Eine zusätzliche Kostenkomponente dafür allein
löste den Fall nicht und wurde wieder entfernt. Die vollständige Bilanz
zeigte anschließend die konkrete Ursache: Der aus dem Quellbild beobachtete
helle Fassadenstreifen war als Abstand zur rechten Hauswand gespeichert.
Eine Anpassung dieser Wand verschob deshalb den Streifen und verletzte die
verbindliche Linienprüfung, obwohl alle regionalen Geometrieprüfungen bestanden.

Die Korrektur erhält die beobachtete Streifenposition in Quellkoordinaten.
Sie wird weiterhin aus dem jeweiligen Bild gemessen; keine Bild-ID,
Referenzgeometrie oder feste Katalogposition wurde hinzugefügt. Die ursprüngliche
Suchkostenfunktion, die 3,5-%-Grenze, die Linienprüfung und das 30-Sekunden-Budget
bleiben unverändert. Eine neue Regression ändert die rechte Wand eines
unabhängigen synthetischen Hauses und prüft, dass der beobachtete Streifen
dabei an derselben Bildposition bleibt.

Danach bestehen der ursprüngliche Archivfall, der ursprüngliche Katalogfall
und beide vorhandenen unabhängigen Fassadenstreifen-Farbkontrollen:
`.tmp/phase-0/latest-github/house-anchor-20261229-195601/summary.json`
meldet vier bestandene Fälle. Die vorherige Familienprüfung hatte 50 bestandene
und zwei fehlgeschlagene Fälle; sie ist kein vollständiger grüner Nachweis für
den abschließenden Stand. Die vollständige Wiederprüfung folgt in `rest`.

Die zwölf bearbeiteten Merge-Fehlereinträge und der Haus-Fehlereintrag wurden
jeweils außerhalb eines Testlaufs aus der Anzeige entfernt und unter
`.tmp/phase-0/latest-github/removed-merge-errors.json` bzw.
`removed-house-error.json` gesichert. Dies markiert keine Prüfung als bestanden.

### Prüfprotokolle

- Aktuelles `new`: fünf neue Fälle bestanden. Bericht:
  `.tmp/manual-tests/20261229-195511-5972d2fd/new/summary.json`.
- Beide ursprünglich auf GitHub fehlgeschlagenen Fälle zusätzlich über den
  manuellen Worker mit fünf Minuten je Test geprüft: beide bestanden.
  Bericht unter `.tmp/phase-0/latest-github/original-regressions-*/summary.json`.
  Dies ersetzt keinen vollständigen Restlauf.
- Die sechs vorhandenen GitHub-Artefakte wurden heruntergeladen, ihre
  SHA-256-Digests geprüft und nur die bereits erzeugten JSON-Zusammenfassungen
  extrahiert. Je Plattform wurde derselbe Vergleichsbefehl wie im Workflow
  mit den installierten Projektabhängigkeiten ausgeführt. Beide Exits 0,
  keine verlorenen Pässe, jeweils ein offen zurückgestellter Flammenfall;
  `ap4_quality_target_met` ist in beiden vorhandenen Messreihen wahr.
  Ergebnisse unter `.tmp/phase-0/latest-github/adaptive-reports/`.
  Keine neuen Konvertierungen oder Benchmarks hierfür gestartet. Dies prüft
  die Auswertung vorhandener Messdaten, nicht die Bildqualität des aktuellen
  lokalen Korrekturstands neu.
- Der zunächst gestartete vollständige Restlauf
  `.tmp/manual-tests/20261229-160726-8ac43da4/rest/` wurde vor den zusätzlichen
  bestätigten Korrekturen gezielt beendet. Er ist als `interrupted` mit 968
  bestandenen und 15 übersprungenen Fällen dokumentiert, nicht als grüner
  Gesamtpass. Kein Prüfergebnis des alten Stands wird auf die weiteren
  Änderungen übertragen.

Die Auswahl in `tools/manual_test_plan.json` enthält ausschließlich die drei
neuen Testfunktionen mit `Datei::Testname`. Die drei vorherigen neuen Tests für die
Flammen-Zurückstellung und alle bestehenden/angepassten Tests gehören zu
`rest`. Die auf anderem Arbeitsauftrag ausdrücklich eingeführte
Flammen-Zurückstellung wird nicht aufgehoben und nicht als bestanden gewertet.

Die ursprünglich fehlgeschlagenen Vorlagenprüfungen wurden real erneut
bestanden; ihre Anzeige enthält danach keine alten Fehlereinträge mehr.
Andere Fehler bleiben unverändert. Keine Fehlerbereinigung während eines
aktiven Laufs und kein manuell eingetragener Pass.

## Weiterhin offen

Der Hauptlauf [Local completion checks #2134](https://github.com/MobyDickDick/ImageConverter/actions/runs/52543598159)
hat inzwischen in den gelesenen Jobprotokollen zusätzlich die hier korrigierten
Sammel-, Vorlagen-, Editorpfad- und Phasenfolgeverluste gemeldet. Die Fehler in
den Extended-Shards 0, 2, 3 und 7 entsprechen diesen Ursachen. Shard 6 scheitert
an der unverstandenen Symbolkonstruktionsrelation in der nativen Vorlage;
deren bestehender Test besteht nach Wiederherstellung der Symbolauswertung
ebenfalls lokal. Ein abgebrochener Job ist keine erfolgreiche Prüfung.
Weitere Ergebnisse des alten GitHub-Stands sind keine Abnahme der lokalen
Korrekturen.

Die Änderungen bleiben uncommittet zur Benutzerprüfung. Eine neue GitHub-CI
kann die Korrekturen erst nach dem finalen Benutzercommit und Push prüfen;
ein erneuter Lauf des alten Commits würde die hier behobenen Fehler erneut
ausführen. Deshalb kein unpassender Wiederholungslauf auf dem alten Stand.
Tor 0 bleibt bis zur vollständigen Abnahme geschlossen.
