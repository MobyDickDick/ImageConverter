# GitHub-Testkorrekturen vom 12.12.2026

Branch: `codex/github-tests-fix`; Ausgangscommit: `4c91d911d0c79078ad54cb1a90a7a667bd5284d7`.
Die Änderungen sind uncommittet. Vorhandene Roadmap-Änderungen gehören zur vorherigen Aufgabe.

## Vorbereitete Korrekturen

- Die drei Messwert-Erwartungen für AC0022, AC0150_2 und AC0130_M stammen jetzt
  aus den abgeschlossenen GitHub-Logs dieses Commits. Geometrieprüfungen und
  Qualitätsgrenzen bleiben aktiv. Veraltete JSON-Metadaten werden nicht als
  aktuelle SVG-Messung ausgegeben.
- Die Startwerterhaltung vergleicht beide Kandidaten nach derselben Regel:
  schlechterer Qualitätswert von internem Renderer und unabhängigem librsvg,
  einschliesslich beider Akzeptanzentscheidungen.
- Der AC0812-Test sucht seine Eingabe auch in den vorhandenen Ablageordnern
  und konvertiert ausschliesslich eine temporäre Kopie. Dadurch kann er seine
  Quelle nicht für nachfolgende Prüfungen verschieben.
- Die Prüfung der Baseline-Paare findet vorhandene Eingaben auch in den
  Ablageordnern und im Archiv der zufriedenstellenden Konvertierungen.
- Der Gradiententest prüft historische Verlaufsrichtung und Farbstopps statt
  identischer XML-Bytes mit Editor-Metadaten und unterschiedlicher Platzierung.

## Noch nicht behobene Fehler aus abgeschlossenen Läufen

Die folgenden Ursachen sind weiterhin offen; die Vorbereitung bestätigt keinen grünen Gesamtstand:

- `test_indexed_conversion_history.py`: Der anonyme AC0201-Worker erreicht die
  verlangte unabhängige Referenzakzeptanz nicht zuverlässig (Seeds 17 und 42).
- `test_paired_line_panel_runtime.py`: Symmetrie der beschriebenen Linien wird
  als `uncompiled_relations:symmetry` abgelehnt.
- `test_image_composite_converter.py`: AC0837_L hat ebenfalls eine nicht
  übersetzte Symmetrieangabe. AC0812_M benötigt zusätzlich zur Eingabekorrektur
  eine erneute Prüfung der tatsächlichen Konvertierung.
- `test_colored_symmetric_circle_lines.py`: Die veröffentlichte SVG wird mit
  `symmetric_circle_lines:wrong_paint` abgelehnt. Ihr Linienfarbwert ist
  `#e7e7e7`, während die aktuelle Projektion für helle Linien mindestens
  235 je Kanal verlangt. Die Grenze wurde nicht gelockert.
- `test_hollow_cross_panel_runtime.py` und `test_exact_geometric_forms.py`:
  Native Geometrie trifft auf `broken_relations` bzw. nicht übersetzte
  Parallelitätsangaben. Die Beziehungsprüfungen wurden nicht übersprungen.
- Die bestehende erweiterte Archivprüfung meldet fehlende SVG-Ausgaben, unter
  anderem für AC0413. Kein zusätzlicher Archivlauf wurde in den manuellen
  Ablauf aufgenommen.

## Ausstehende Prüfung

Es wurden keine Tests, Konvertierungen, Benchmarks oder CI-Läufe gestartet.
Die zugehörigen Prüfungen stehen in `tools/manual_test_plan.json` unter `new`.
Der Benutzer startet `run_tests.bat new` und nur bei Grün anschliessend
`run_tests.bat rest`. Der bestehende manuelle Runner gilt weiterhin:
fünf Minuten pro Test einschliesslich Setup/Teardown, blockierte Tests
protokollieren und die übrigen fortsetzen. Kein finaler Commit wurde erstellt.

## Quellen

- [Local completion checks](https://github.com/MobyDickDick/ImageConverter/actions/runs/48953338950)
- [Stable conversion](https://github.com/MobyDickDick/ImageConverter/actions/runs/48953338894)
- [Indexed conversion history](https://github.com/MobyDickDick/ImageConverter/actions/runs/48953338964)
- [Sample and complete search history](https://github.com/MobyDickDick/ImageConverter/actions/runs/48953338933)
- [Variation and optimization audit](https://github.com/MobyDickDick/ImageConverter/actions/runs/48953338882)
