# Phase 0: Windows-Prozessende nach taskkill

## Warum erneut ein Fehler auftrat

Die frühere Korrektur von `stop_process_tree` war zu streng: Nach einem
fehlgeschlagenen `taskkill` genügte ein einzelnes `process.poll() is None`,
um die ganze Konvertierung als fehlgeschlagen zu melden. Der vorhandene
Race-Test deckte nur einen Prozess ab, dessen Ende `poll()` bereits sieht.

Windows kann aber schon «There is no running instance of the task» melden,
während das Prozess-Handle noch kurz auf das bestätigte Ende wartet. Dieser
Zwischenzustand fehlte in der Regression. Es handelt sich um einen Fehler in
der vorherigen Abbruchkorrektur, nicht um einen neuen Flammenfall.

## Konkrete Belege

Ausgangsstand auf `test`: `3c0eaa50367ba0f12cd5bdb281a77ea6c0e2363a`.

- [Supplied template preview incumbent #280](https://github.com/MobyDickDick/ImageConverter/actions/runs/52614101159):
  Windows meldete 62 bestandene Tests und einen Fehler in
  `test_reported_original_preserves_the_supplied_solution_in_real_gui_worker[normal]`.
  Der gespeicherte Jobstatus enthält `taskkill: 128` und «There is no running
  instance of the task» für Kind- und Elternprozess. Linux bestand denselben Job.
- [Description guided conversion #308](https://github.com/MobyDickDick/ImageConverter/actions/runs/52614100574):
  Der Windows-Job meldete 25 bestandene Tests und einen Fehler in
  `test_reported_valve_has_circle_triangles_gradient_and_native_text[normal-False]`.
  Sein Artefakt enthält exakt dieselbe Art von `taskkill: 128`-Fehler.
- Der neue deterministische Regressionstest reproduzierte den ersten Ablauf
  mit der bisherigen Funktion: `poll()` noch nicht terminal, `wait()` würde
  den abgeschlossenen Prozess bestätigen, trotzdem vorzeitiger `RuntimeError`.
  Vorheriger Nachweis: `.tmp/manual-tests/20261229-221800-66619253/new/summary.json`.

Die vollständigen GitHub-Artefakte liegen unter
`.tmp/phase-0/github-preview-280/`. Es wird keine Änderung der Bildqualität
oder eine abgeschwächte Qualitätsgrenze benötigt.

## Begrenzte Korrektur

Die Funktion benutzt weiter `taskkill /T /F` für den gesamten Prozessbaum
und das bereits vorhandene begrenzte `process.wait(timeout=15)`.
Erst dieser Wartevorgang entscheidet über das bestätigte Prozessende.
Wenn der Prozess weiterhin nicht endet, bleiben ein fehlgeschlagener Abbruch
und die tatsächliche Windows-Fehlermeldung sichtbar. Das Limit wurde nicht
verlängert, kein Elternprozess-Fallback ergänzt und keine Konvertierungslogik
oder Qualitätsprüfung abgeschwächt.

Nur der neue Race-Fall steht in `manual_test_plan.json` unter `new`.
Die angepassten Fehlerfälle und sämtliche vorhandenen Integrationstests gehören
zu `rest`. Die Flammenausschlüsse bleiben unverändert erhalten.

## Verifikation

- Neue deterministische Race-Regression nach Korrektur: **1 bestanden**.
  Bericht: `.tmp/manual-tests/20261229-221822-4ff517e1/new/summary.json`.
- Bestehende Windows-Regressionen: **86 bestanden**. Darin sind alle 63 Fälle
  der betroffenen Preview-CI-Auswahl gemeinsam in einem Worker enthalten,
  zusätzlich echte Prozessabbruch- und Katalogprüfungen. Quellstand vor/nach
  identisch.
  Bericht: `.tmp/phase-0/github-preview-280/existing-20261229-221910/summary.json`.
- Zweite betroffene Windows-CI-Auswahl: **26 bestanden**, einschliesslich des
  zuvor fehlgeschlagenen Ventiltests im Profil `normal`. Quellstand vor/nach
  identisch und derselbe Fingerprint wie bei den 86 vorherigen Fällen.
  Bericht: `.tmp/phase-0/github-preview-280/existing-20261229-222134/summary.json`.
- Zusammen: **112 bestehende Tests und 1 neue Regression bestanden**.
- Vollständiger Restlauf und GitHub-Abnahme des korrigierten Standes bleiben
  ausstehend. Der vollständige lokale Restlauf wird nach diesen grünen
  Nachprüfungen neu gestartet; Status: `.tmp/manual-tests/latest-rest.json`.

Der vorherige lokale Restlauf hatte bis zur Unterbrechung **1533 bestanden,
29 übersprungen und keine Fehler**. Er wurde vor Codeänderungen gezielt beendet
und mit unverändertem Fingerprint als `interrupted` gesichert. Er ist kein
vollständiger grüner Lauf. Die neu erzeugte fehlgeschlagene Race-Regression
wurde nach der Korrektur bei inaktivem Testlauf aus der Anzeige entfernt und
gesichert; erst die tatsächliche Nachprüfung erzeugte den bestandenen Eintrag.
Andere Fehlereinträge wurden nicht gelöscht.

Keine neuen Produktfunktionen, kein Commit, kein Push und kein Merge durch Codex.
Eine neue GitHub-Bestätigung setzt einen später vom Benutzer übernommenen und
gepushten Stand voraus.
