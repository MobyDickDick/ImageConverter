# Erneute Code-/Testdurchsicht und Diagnose des blockierten Teststarters

Branch: `codex/review-and-manual-test-lock`, Änderungen uncommittet.

## Warum `new` mit Exitcode 2 beendet wurde

Die gemeinsame Testsperre war tatsächlich von einem laufenden Prozess gehalten:
PID 6896 mit Interpreter-Kind PID 25064, gestartet am 14.12.2026 um 18:21 Uhr,
`tools.manual_test_runner rest --report --resume`. Es gab aktuelle pytest-Kinder
und fortlaufende Ergebnisse im vorhandenen Laufordner
`.tmp/manual-tests/20261214-182143-574b13f0/rest`.

Das war keine verwaiste Sperrdatei und kein fehlgeschlagener neuer Test.
Der neue Starter verhinderte korrekt einen parallelen Lauf. Die GUI-Statusdatei
`background-status.json` meldete zwar `waiting_for_new`; sie gehörte zu einem
später gestarteten Server und beschrieb diesen älteren Testprozess nicht.

Nach ausdrücklicher Benutzerfreigabe wurde ausschliesslich dieser alte
Testprozessbaum beendet. Eine anschliessende Prozessprüfung fand keinen
Teststarter/pytest-Prozess mehr. Die vorhandene Dateisperre wurde kurz erworben
und wieder freigegeben: Sie ist frei. Die Sperrdatei wurde nicht gelöscht.
Der bisher laufende rest-Bericht wurde als `interrupted` gekennzeichnet;
keine Testergebnisse wurden zu bestanden umgedeutet und kein neuer Lauf gestartet.

Der Starter zeigt bei künftig belegter Sperre zusätzlich die gemeldete aktive
Stufe und den Protokollordner an. Ein Statusbericht allein beweist allerdings
keinen aktiven Prozess; die Prozesssperre bleibt massgebend.

## Weitere echte Lücke und Korrektur

Die bisherigen Tests prüften die korrekte Zeichenreihenfolge bzw. Füllung,
aber nicht deren anschliessenden Rückimport in das Parametermodell. Bei zwei
Objekten gleicher Art konnten dadurch trotz stabiler Ausgabe-Kennungen die
Positionen vertauscht werden: Der Import verwendete nur die Zeichenreihenfolge.

`sample_parameters` berücksichtigt nun eindeutige passende Objektkennungen als
Zuordnungshilfe. Form-, Text- und Diagonalbedingungen werden weiterhin vorher
angewendet. Mehrdeutige oder fehlende Kennungen erzwingen keine Zuordnung.
Unabhängige Szenenvalidierung bleibt erforderlich; Kennungen zertifizieren
keine Geometrie.

## Stärkere Testabdeckung

Neue Datei `tests/test_review_coverage_and_lock.py`:

- Rundlauf Modell → umgeordnetes SVG → Modell mit zwei verschieden gefüllten
  Kreisen; Position und Füllung müssen beim richtigen Objekt bleiben.
- Tatsächlicher `runNonCompositeIterationImpl`-Einstieg mit dem grünen
  Katalogeintrag AC0304_2L_sia. Ein ersetzter ModelSelection-Einstieg prüft die
  erste native Modellwahl und beendet den Test vor Fitter oder Renderer.
  Ein ungewollter Einstieg in die Populationssuche ist ausdrücklich ein Fehler.
- Beide manuellen Stufen mit simuliert belegter Sperre: richtige Diagnose und
  kein Aufruf von `run_stage`. Keine echten konkurrierenden Worker oder
  künstlichen Timeout-Läufe.

Das schliesst zwei Lücken der bisherigen Tests: Sie prüften die native
Weiterleitung nur über eine Hilfsfunktion und den Objektbezug nur vor dem
Rückimport. Die bestehenden Fälle wurden nicht abgeschwächt.

Nur die neue Datei steht in Stufe `new`. Alle früher vorbereiteten Dateien
gehören in dieser Aufgabe zu `rest`.

## Fehleranzeige und offener Prüfstand

In der Historie fand sich ein Timeout des alten AC0304-Runtime-Tests in einem
persistierten `problem`-Eintrag. Die früheren Diagnoseskripte hatten teilweise
nur den obersten `status` berücksichtigt; daraus durfte nicht auf eine leere
Fehleranzeige geschlossen werden.

Nach dem bestätigten Ende aller Testprozesse wurde ausschliesslich der zur
bearbeiteten AC0304-Weiterleitung gehörende Eintrag aus `cycle-history.json`
entfernt. Die anderen 4546 Einträge blieben erhalten. Das ist keine bestandene
erneute Prüfung; der zugehörige Test bleibt ausstehend. Historische Testlogs
und Ergebnisjournale wurden nicht gelöscht.

Ausgeführt wurden nur Lese-/Prozessdiagnose, das freigegebene Beenden des alten
Laufs, eine kurze Sperrprüfung, AST-Syntaxprüfung und `git diff --check`.
Keine Tests, Konvertierungen, Benchmarks oder CI-Läufe gestartet; auch keine
pytest-Sammlung ausgeführt. Die korrigierten Pfade und neuen Erwartungen sind
statisch nachvollzogen, aber noch nicht durch ausgeführte Tests bestätigt.
