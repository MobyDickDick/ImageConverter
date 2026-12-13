# KATALOG-02 und Hintergrundtests: zur manuellen Prüfung

## Korrektur nach manuellem New-Lauf vom 13.12.2026

Der Benutzerlauf `20261213-130455-d8171023` meldet 11 bestandene und zwei
fehlgeschlagene Tests. Unter Windows scheitert das Lesen eines bereits
gesperrten Bytes mit `PermissionError`; Lesen und Initialisieren der
Lockdatei liegen nun ebenfalls innerhalb der Fehlerbehandlung. Der
konkurrierende Zugriff liefert dadurch `None` und schliesst seinen Handle.
Der zweite Fehler war ein falscher Argumentindex im simulierten Worker des
Wiederaufnahmetests. Er verwendet nun explizit benannte Parameter.

Die aktualisierte Stufe `new` enthält ausschliesslich den neu ergänzten
Regressionstest für den gesperrten Lesezugriff. Alle bisherigen Tests,
einschliesslich der beiden zuvor fehlgeschlagenen Fälle, liegen in `rest`.
Erneut zuerst `run_tests_new.bat`, danach bei Grün `run_tests_rest.bat`
beziehungsweise den Hintergrundlauf verwenden. Diese Korrekturen wurden nur
statisch auf Syntax und Diff-Format geprüft; kein eigener Testlauf.

Branch: `codex/katalog-02-background-tests`. Kein Commit und keine Tests,
Testkonvertierungen, Benchmarks oder CI gestartet.

## Beschreibungsquellen

Die [30 Textbefunde](katalog_02_source_findings_2026-12-13.md) und ihre
[vollständigen Herkunftsdaten](katalog_02_source_findings_2026-12-13.json)
verwenden ausschliesslich die eingefrorenen Tabellen und Workertexte des
40-Bilder-Laufs. Die Kategorien sind vorläufige Fehlerstufen, keine neuen
Bildabnahmen. Das lesende Werkzeug `tools/audit_catalog_description_sources.py`
erstellt diese Dokumentation ohne Converter oder Tests.

Führende `Wie …`-Verweise werden jetzt am gemeinsamen Texteingang aufgelöst.
Exakte Varianten haben Vorrang; Herkunftstext und Hash jeder Referenz bleiben
erhalten. Vollreferenzen behalten auch Kontaktbeschreibungen und zitierte
Beschriftungen. Fehlende Ziele, Zyklen und bekannte Platzhalter erzeugen
einen ausdrücklichen Auflösungsfehler. Drehungen, Formersetzungen und erneut
eingebettete Vollverweise bleiben als offene Variantenänderung ausgewiesen,
statt einen vollständigen Vertrag zu behaupten. Bestehende Aspektreferenzen
verwenden weiterhin ihre begrenzte Form-/Farbprojektion.

Bei AC0552_1_L nennt der Workertext `AC0551: Wie AC0150`; die eingefrorene
AC0551-Familienbeschreibung ist bereits ein ausgeschriebener Rechtecktext.
Die eingebettete zweite Referenz und 90°-Drehung werden deshalb ausdrücklich
als offene Variantenänderung gemeldet. Eine vollständige geometrische
Interpretation dieser Änderung ist noch nicht implementiert.

Die Reflection-Parameter enthalten den tatsächlich aufgelösten Eingangstext
vor Sprachnormalisierung und seinen SHA-256. Der GUI-Vorschauworker erhält
zusätzlich `worker-description.json`; Text und Hash stehen auch im Jobstatus.
Der historische Textaudit wird dadurch nicht nachträglich überschrieben.

### Fachliche Datenlücken

AC0536_1L_sia, AC0901_L, WT_L, AC0914_L, AC0934_L, btn_neutral, RepAus und
AC0242_L enthalten Platzhalter. Vor einem freigegebenen Ersatztext müssen
Grundkörper, Anzahl, Lage der Anbauten, Füllung/Kontur und sichtbare
Beschriftung am jeweiligen Original annotiert werden. Die vorhandenen
generischen Geometrie-Hinweise liefern diese Angaben nicht. Konkrete
bildgetreue Ersatztexte sind noch fachlich zu erstellen; es wurden keine
Objekte aus Namen oder Fehlermeldungen erfunden. AC0846 und AR004 fehlen
als direkte Ziele in der eingefrorenen Tabelle; kein stiller Zielersatz.

## Hintergrundlauf bei StartWebServer

`startWebServer.cmd` startet Webserver und eine Hintergrundaufsicht. Diese
wartet auf ein grünes `run_tests_new.bat` für denselben Quell-/Testplanstand
und startet dann die vorhandene Stufe `rest` mit niedriger Windows-Priorität.
Keine neuen Tests, Paketinstallationen oder erweiterten Archiv-/Plan-B-Läufe
werden automatisch angehängt. Das Startskript wurde während der Umsetzung
nicht ausgeführt.

Status: `.tmp/manual-tests/background-status.json`.
Ausgabe: `.tmp/manual-tests/background.log`.
Einzelbefunde und Artefakte: die dort referenzierten Runnerordner.
Fehler bleiben im Ergebnis sichtbar; nach fünf Minuten blockierte Tests
werden weiterhin protokolliert und die übrigen Tests fortgesetzt.

Beim Serverende beendet die Aufsicht den Testprozessbaum. Beim nächsten
Start setzt `--resume` einen unterbrochenen Restlauf aus dem Ergebnisjournal
fort, sofern sein Fingerprint unverändert ist. Bereits abgeschlossene Tests
einschliesslich ihrer Fehler bleiben erhalten; ein gerade unterbrochener Test
wird erneut begonnen. Code-/Testplan-/Tabellenänderungen erzwingen einen neuen
grünen New-Lauf und einen frischen Restlauf. Mehrere Hintergrundaufsichten
und parallele direkte `rest`-Aufrufe sind durch Dateisperren abgesichert.

## Ausstehende Prüfung

Benutzer startet `run_tests_new.bat`. Bei Grün entweder Webserver geöffnet
lassen beziehungsweise starten oder wie bisher `run_tests_rest.bat` ausführen;
ein bereits aktiver Restlauf wird nicht doppelt gestartet. Die neuen Tests
prüfen Textauflösung, Sperre, Startparameter und Wiederaufnahme mit simulierten
Prozessen. Alle bestehenden Tests, auch der angepasste Literallabeltest, sind
`rest`. Zusätzlich Start/Schliessen/Neustart unter Windows und Statusdateien
manuell kontrollieren. Echte Laufzeit-/Lastabnahme bleibt offen.

KATALOG-02 bleibt bis zu diesen Prüfungen, fachlichen Ersatztexten und der
vollständigen GUI-/CLI-Protokollabnahme offen. Die nachfolgenden SVG-/Prüfer-
und Relationspakete sowie KATALOG-06 werden nicht als erledigt markiert.
