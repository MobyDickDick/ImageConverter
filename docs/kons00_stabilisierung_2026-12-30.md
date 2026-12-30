# KONS-00: gesicherter Ausgangsstand und Stabilisierung

Stand: 30.12.2026. Branch `test`. Ausgangscommit
`46ae659fac8999debb493c9415b2f003ef36b42f`. Keine Änderungen an `main`.
Auftrag: [KONS-00](konvertierung_aufgaben_2026-12-30.md).

## Ausgangsstand

Der Arbeitsbaum war beim Beginn sauber. Es lagen keine uncommitteten
Produktänderungen vor. Die früheren Phase-0-Berichte beschreiben historische
Zwischenstände; insbesondere ihre Aussagen zum Benutzercommit und zum Verbot
eigener Teststarts sind durch die aktuelle AGENTS.md und den Benutzerauftrag
ersetzt. Die dort genannten Qualitätsanforderungen bleiben bestehen.

Die maschinenlesbare [Baseline](../artifacts/test-evidence/kons00-2026-12-30/baseline.json)
enthält Ausgangscommit, Branch, Runner-Fingerprint, vorherige Berichte,
Katalogbericht-ID sowie SHA-256 aller 26 allgemeinen JSON-Konfigurationen
einschliesslich der manuellen Testauswahl. Der referenzierte Katalogbericht ist
`f1367c263e444b58be70e09bd1995173`; das ist kein neuer Konvertierungslauf.

Historisch letzter `new`-Bericht: ein bestandener Heizelementfall,
`.tmp/manual-tests/20261230-100933-6ef61ec7/new`.
Historisch letzter `rest`-Bericht:
`.tmp/manual-tests/20261230-100940-8774fd70/rest`, mit 1.799 bestandenen und
29 übersprungenen Fällen. Sein gespeicherter Status war `running`, die
Prozesssperre beim Beginn aber frei. Er ist unvollständig und wird nicht als
bestanden umgedeutet. Sein Fingerprint passt nicht mehr zur aktuellen Auswahl.

## Geprüfte Testauswahl

Keine neue Testfunktion wurde in dieser Bestandsaufnahme ergänzt. `new` ist
deshalb leer; alle vorhandenen Regressionen einschliesslich Heizelement,
Vorlagenübergabe, nativer Bewertung und Windows-Prozessabbruch gehören zu `rest`.
Der reguläre Restumfang enthält 495 Module vor der einzelnen Pytest-Sammlung.
Bestehende Plan-B-/Workbench-/Flammenausschlüsse bleiben bestehen. Es werden
keine zusätzlichen Benchmark-, Plan-B- oder Archivkampagnen gestartet.

Bei der Kontrolle des alten Phase-0-Plans fiel auf, dass seine zwei ausdrücklich
ausgeschlossenen synthetischen Deadline-Prüfungen wieder in der aktuellen
Auswahl enthalten waren. Die beiden genauen Knotenausschlüsse wurden in
`tools/manual_test_plan.json` wiederhergestellt:

- `tests/test_native_evaluation_protocol.py::test_late_completed_reply_is_discarded_and_its_process_tree_closed`
- `tests/test_native_evaluation_protocol.py::test_bounded_evaluations_continue_with_other_regions_and_retain_normalized_frontier`

Dies setzt die bestehende Regel gegen künstliche Timeout-Prüfläufe um. Es ist
keine Ausnahme für einen beobachteten Testfehler; beide Fälle waren noch nicht
ausgeführt worden. Der normale isolierte Renderer-Durchlauf und die übrigen
normalen Protokolltests bleiben ausgewählt.

Der zunächst gestartete Restlauf
`.tmp/manual-tests/20261230-112854-55374338/rest` wurde nach 161 bestandenen
Fällen vor diesen Modulen gezielt beendet. Erst nach Freigabe der Prozesssperre
wurde er mit den tatsächlich vorhandenen Ergebnissen als `interrupted`
dokumentiert. Keine Tests wurden dadurch als bestanden eingetragen und keine
Fehlereinträge gelöscht. Anschliessend wurden `new` und `rest` erneut gestartet.

## Unterbrochene Verifikation und geänderter Umfang

`run_tests_new.bat`: bestanden, bewusst null neue Fälle.
Bericht: `.tmp/manual-tests/20261230-113027-bcb0a1bd/new/summary.json`.
Das bestätigt nur die leere Neuauswahl und öffnet den Restlauf.

Der anschliessende gemeinsame Restlauf wurde nach 4.942 bestandenen und 51
übersprungenen Fällen unterbrochen. Währenddessen hatten sich beide
Beschreibungs-XMLs sowie Vorlagen und Ergebnis-SVGs geändert. Diese Änderungen
wurden nicht zurückgesetzt und werden nicht in diesen Commit aufgenommen.
Der Stand war damit keine unveränderte Gesamtabnahme. Quelle:
[gesicherter Teilbericht](../artifacts/test-evidence/kons00-2026-12-30/interrupted-shared-run.json).

Danach wurde eine isolierte lokale Kopie desselben Branches `test` unter
`.tmp/k0` angelegt, ohne zusätzlichen Aufgabenbranch und ohne Neuinstallation.
Die Bild- und Konfigurationsdateien stimmten vor dem Lauf vollständig mit dem
anfänglichen Dateninventar überein. Nachweis:
[isolierte Ausgangslage](../artifacts/test-evidence/kons00-2026-12-30/isolated-baseline.json).
Auch dort wurden die vorgesehenen Starter `new` und danach `rest` verwendet.
Die Windows-Prüfungen liefen mit funktionsfähigen Prozessrechten; das feste
Limit blieb bei 300 Sekunden einschliesslich Setup/Teardown.

Der Benutzer beanstandete zu Recht die wiederholten Gesamtläufe nach der bereits
erfolgten mehrwöchigen Stabilisierung. Der isolierte Lauf wurde daraufhin
gezielt gestoppt: **2.340 bestanden, 29 übersprungen, eine Sammlungsblockade**.
Quelle: [gesicherter isolierter Teilbericht](../artifacts/test-evidence/kons00-2026-12-30/interrupted-isolated-run.json).
Die historischen Teilberichte bleiben unverändert als unterbrochen ausgewiesen.
Kein Gesamtlauf wird nachträglich als grün markiert. Es läuft kein von Codex
gestarteter Gesamttest mehr.

## Konkrete Prüflücken statt weiterer pauschaler Wiederholung

- Die 29 POSIX-Shell-Integrationen sind unter Windows nicht ausführbar.
- Eine Vier-Minuten-GUI-Abnahme ist ausdrücklich GitHub Actions vorbehalten.
- 18 schwere Konvertierungsfälle sind durch die vorhandene Testpolicy
  zurückgestellt; es wurde keine zusätzliche Serie dafür gestartet.
- Drei weitere Skips im gemeinsamen Lauf entstehen durch historische
  `nonconvertable`-Fixturepfade. Die Bilder AC0811_L/S liegen im normalen
  Eingabeordner vor. Ein Vorschlag zur Pfadkorrektur wurde lokal gesichert,
  aber noch nicht geprüft. Die drei vorbereiteten Teständerungen wurden
  deshalb aus dem zu committenden Stand wieder entfernt. Ihre tatsächliche
  Nachprüfung bleibt offen; die bisherigen Assertions bleiben unverändert.
- Im isolierten Lauf blockierte die Sammlung von
  `tests/test_ac0920_archive_runtime.py` fünf Minuten lang vor dem ersten
  Teststart. Der Runner beendete den Worker und setzte die übrigen Module
  fort. Das Protokoll endet bei `collecting ...`; eine konkrete Ursache ist
  damit nicht bewiesen. Eine gezielte Nachprüfung dieses Moduls bleibt offen.
- Für den lokalen Ausgangscommit wurde kein `push`-Workflowlauf über den
  GitHub-Connector gefunden. Daraus folgt keine Aussage über ältere gültige
  CI-Abnahmen anderer Commits.

## Ergebnis der Bestandsaufnahme

Ausgangsstand, Bericht-ID, Konfigurationen und Dateninventar sind gesichert.
Es wurde kein Produktfehler durch eine fehlgeschlagene Assertion festgestellt
und kein Produktcode geändert. Die einzige übernommene Ausführungsänderung
stellt die zwei bereits dokumentierten Timeout-Ausschlüsse wieder her.
Keine Qualitätsgrenze wurde gelockert und kein Fehler aus der Anzeige entfernt.

Die Bestandsaufnahme von KONS-00 liegt vor; eine neue vollständige Stabilitäts-
oder Produktabnahme wird nicht behauptet. Nächste Arbeit beginnt mit der
Zuordnung bereits vorhandener grüner Belege zum konkreten Code-/Datenstand.
Nur verbleibende konkrete Prüflücken oder tatsächlich geänderte Bereiche werden
gezielt nachgeprüft. Ein erneuter Gesamtlauf folgt nicht allein aus einer neuen
Aufgabe oder einem neuen Dokument. Keine Übernahme nach `main`.
