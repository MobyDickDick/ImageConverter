# Phase 0: Windows-Prozessabbrüche

## Befund

Die drei Restlauf-Fehler betrafen dieselbe Windows-Abbruchfunktion:

- `test_stop_during_real_refresh_kills_child_and_preserves_last_report`
- `test_cancel_kills_worker_and_child_keeps_prior_list_and_allows_restart`
- `test_stop_command_closes_server_and_both_conversion_processes`

Ein gezielter Nachlauf eines bestehenden Tests mit aufgezeichneter
`taskkill`-Ausgabe reproduzierte den Fehler in der eingeschränkten
Ausführungsumgebung: Exitcode 1, «FEHLER: Der Benutzername oder das Kennwort
ist falsch.» Die bisherige Funktion verwarf diese Meldung und wartete danach
vergeblich auf das Prozessende. Das erklärt auch den fehlgeschlagenen
Serverstopp und die Fehler beim Aufräumen.

Diagnosebeleg: `.tmp/phase-0/process-stop/diagnostic/taskkill.jsonl`.

## Korrektur

`stop_process_tree` behält den vollständigen Windows-Aufruf `/T /F` bei.
Bei einem fehlgeschlagenen Aufruf und weiterhin laufendem Prozess meldet
die Funktion jetzt unmittelbar den Exitcode und die Windows-Fehlermeldung.
Ein zwischenzeitlich bereits beendeter Prozess bleibt ein erfolgreicher
Abbruch. Ein ausschliessliches Töten des Elternprozesses wäre keine
verlässliche Beendigung des gesamten Baums und wurde deshalb nicht ergänzt.

Die ursprüngliche Ursache der drei Integrationsfehler liegt in den
Prozessrechten der Ausführungsumgebung. Die Nachprüfungen und der neue
Restlauf werden deshalb ausserhalb der eingeschränkten Umgebung gestartet.
Es wurden keine Wartezeiten verlängert und keine Fehlerfälle ausgeschlossen.

Die bisherigen `new`-Fälle gehören nun wieder zu `rest`. Nur das neue
Regressionstestmodul ist für `new` ausgewählt. Die bestehenden Ausschlüsse,
einschliesslich der separat zurückgestellten Flammenfälle, bleiben erhalten.

## Verifikation

- Neue Regressionen: **5 bestanden**.
  Bericht: `.tmp/manual-tests/20261229-211205-bec9d516/new/summary.json`.
- Die drei bestehenden Fehlerfälle: **3 bestanden**; tatsächliche
  Unterprozesse, Abbruch, Berichtserhalt und Serverstopp werden durch die
  vorhandenen Integrationstests geprüft.
  Bericht: `.tmp/phase-0/process-stop/existing-20261229-211230/summary.json`.
- Beide Prüfungen haben denselben Quellstand vor und nach dem Lauf:
  `68cce96312ba7c57674c1525588091f2d7ccd58f4ff802ca7884347fe84a65e3`.
- Vollständiger neuer Restlauf: noch ausstehend; aktueller Status unter
  `.tmp/manual-tests/latest-rest.json`.

Die drei bearbeiteten Fehlereinträge wurden vor den Nachprüfungen bei
inaktivem Testlauf aus der Anzeige entfernt und unter
`.tmp/phase-0/process-stop/removed-failures.json` gesichert. Erst die echten
Nachprüfungen haben danach neue bestandene Einträge erzeugt. Andere
Fehlereinträge wurden nicht entfernt. Der vorherige abgebrochene Restlauf
ist mit seinen vorhandenen Ergebnissen als `interrupted` dokumentiert.

Keine neuen Produktfunktionen; keine Commits, kein Push und kein Merge.

## Nachtrag: verzögert bestätigtes Windows-Prozessende

Die unmittelbar nach `taskkill` erfolgende Fehlerprüfung erwies sich bei einem
späteren Windows-CI-Lauf als zu streng. Sie wird durch die Bestätigung am
Prozess-Handle innerhalb des bereits bestehenden 15-Sekunden-Limits ersetzt.
Belege, neue Race-Regression und Abnahme stehen in
`docs/phase_0_windows_exit_race_2026-12-29.md`.
