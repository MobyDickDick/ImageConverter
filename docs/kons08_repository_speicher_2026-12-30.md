# KONS-08: Repository-Grösse und begrenzte Konverterausgaben

Stand: 30.12.2026, Umsetzung auf `test`, Restprüfung läuft. Kein Update von `main`.
Auftrag: [KONS-08](konvertierung_aufgaben_2026-12-30.md).

## Messgrenze und Ausgangslage

Verbindliche Obergrenze: **200.000.000 Bytes** für den lokalen Projektbestand.
Ausgenommen sind nur `.git` sowie die installierten Abhängigkeiten in `.venv`,
`venv` und `vendor`. Code, Tests, Dokumente, Eingaben, lokale Sicherungen und
sämtliche verbleibenden Laufdaten zählen mit. Komprimierte Sicherungen wurden
nicht ausserhalb dieser Messgrenze versteckt.

Die vollständige Eingangsmessung ergab **514.246.188.055 Bytes** (rund 479 GiB),
mit null Lesefehlern. Davon lagen 510.122.389.109 Bytes unter `artifacts` und
4.070.985.327 Bytes unter `.tmp`. Git-Packdateien lagen separat bei rund 2 GiB.
Die Gegenmessung nach Bereinigung und Protokollkompression ergab
**189.902.278 Bytes** einschliesslich lokaler Sicherungen. Laufende Prüfungen
können durch begrenzt materialisierte Testbelege geringfügig schwanken.

Die wichtigsten Ursachen waren 26.544 historische GUI-Aufträge, 10.157
Katalogbericht-Verzeichnisse, vollständige Beschreibungsdatenbank-Kopien je
Auftrag, kopierte Suchhistorien, eine Suchdatenbank mit 3.739.881.472 Bytes und
nicht freigegebene Test-/Arbeitskopien. Alte Aufträge speicherten zusätzlich
umfangreiche generierte Suchverläufe in ihren JSON-Berichten.

## Datenerhalt und Bereinigung

Vor der Bereinigung wurden **5.877 Dateien** aus den Original-, Beschreibungs-,
Vorlagen-, Ergebnis- und Freigabeordnern mit SHA-256 erfasst:
[Schutzinventar](../artifacts/test-evidence/kons08-2026-12-30/protected-files.json).
Die SHA-256-Gegenprüfung aller 5.877 Dateien ergab am 30.12.2026 keine Abweichung.
Die bereits beim Aufgabenbeginn vorhandenen Benutzeränderungen an XML/SVGs
werden weder zurückgesetzt noch in den Produktcommit aufgenommen.

Historische GUI-Uploads, manuelle Samples und letzte SVGs liegen unverändert
und nach Inhalt dedupliziert unter `artifacts/preserved_gui/objects/`.
`jobs.jsonl.xz` ordnet sämtliche ursprünglichen Aufträge/Dateinamen zu und
enthält unveränderte Beschreibungen, Seeds und Vorlagenzuordnungen. Ausschliesslich
generierte Suchdetails werden mit Skalaren und ausdrücklichen Auslassungszahlen
zusammengefasst; eine solche Zusammenfassung ist keine neue Qualitätsabnahme.
Verzeichnisse ohne Auftragsmetadaten wurden erhalten.

Ein einzelner Auftrag kann ohne automatischen Workerstart wiederhergestellt
werden:

```bat
.venv\Scripts\python.exe -m tools.reduce_repository_storage --restore-job JOB_ID
```

Uncommittete Änderungen aus sechs alten Arbeitskopien wurden vor deren Abbau
als unveränderte Dateien und Git-Patches mit Ausgangscommit gesichert.
Geprüfte TAR/XZ-/ZIP-Sicherungen unter `artifacts/preserved_checkouts/` erhalten
auch alte Test-/CI-Berichte. Manuelle Freigaben, Originale und vorhandene
Vorlagen sind keine automatischen Löschkandidaten.

Historische erzeugte Auswertungstabellen, Telemetrie und duplizierte
Beschreibungsprofile aus 183 Studien wurden **bytegetreu** verpackt:
68.109.330 Bytes liegen in 4.009.704 Bytes komprimierten Testdaten vor.
Der Index unter `tests/fixtures/evaluation-metadata/` bindet jeden Originalpfad
an seine unveränderte SHA-256. Bilder, SVGs, Manifeste und Siegel bleiben direkt
verfügbar. Pytest stellt nur benötigte Studien bereit und entfernt unveränderte
materialisierte Kopien wieder; auch der manuelle Runner räumt sie nach dem
Workerende auf. Assertions, alte Messwerte und Qualitätsgrenzen bleiben erhalten.
Eine explizite Wiederherstellung startet keine Auswertung:

```bat
.venv\Scripts\python.exe -m tools.evaluation_metadata --restore STUDIE
```

## Dauerhafte Ausgabegrenzen

| Bereich | Grenze / Verhalten |
| --- | --- |
| Lokaler Projektbestand | 200.000.000 Bytes; neue Arbeit wird vor einer Überschreitung abgewiesen |
| Verwalteter Ausgabebestand | 32.000.000 Bytes; vorhandene Benutzerdateien werden nicht verdrängt |
| Normale PNG-Diagnosen | ausgeschaltet; gezielte Aktivierung über `ICC_DIAGNOSTICS=1` |
| Fortschritts-/Debug-/Funktionsjournale | 256.000 Bytes; ganze UTF-8-Einträge, Abschlussbilanz bleibt erhalten |
| GUI-Versuchsjournal inkl. Offsetindex | 1.000.000 Bytes; Vorschau/Bestresultat bleiben unabhängig |
| SQLite-Suchindex | maximal rund 2 MB Datenbank; optionale Beobachtungen stoppen bei voller Datenbank |
| Bericht-Zeitreihen | erste/letzte vier Beobachtungen und ehrliche Auslassungszahlen |
| Katalogberichte | ein aktueller JSON-Bericht; vorheriger erzeugter Bericht wird nach Veröffentlichung entfernt |
| Normale GUI-Katalogausgabe | keine zusätzliche vollständige HTML-Kopie; explizite CLI-HTML-Ausgabe bleibt möglich |
| Laufarchive | neuester erreichbarer Checkpoint je Lauf; aktueller und ein vorheriger abgeschlossener Lauf |
| Beschreibungsübergabe | Originaltext und transitive Textreferenzen statt vollständiger Datenbankkopie |
| Alle Test-Worker | Temporärer Arbeitsbereich ausserhalb des Repositories, maximal 64 MB; Freigabe auch nach Fehler/Abbruch |
| Testdiagnosen | Logauszüge maximal 256 KB je Versuch und 8 MB je Stufe; erfolgreiche tmp_path-Daten werden nach jedem Fall freigegeben |
| Freier Plattenplatz | mindestens 64 MB Reserve vor zusätzlichem Schreiben |

Die GUI reserviert die **tatsächliche normalisierte PNG-Grösse**, prüft auch
interne Eingabekopien und überwacht ihre Worker. Serialisierte Worker-Handoffs
und atomare Dateien werden vor dem Schreiben nach ihrer tatsächlichen Grösse
geprüft. Volle Budgets werden in der GUI als erklärter Fehler (HTTP 507) und in
der CLI mit Fehlerstatus behandelt. Originale werden dadurch nicht gelöscht.
Die Rasterberechnungen für Qualitätsprüfungen laufen weiter; unterdrückt werden
zusätzliche gespeicherte Diagnosebilder, nicht Qualitätsprüfungen.

## Prüfstand

- `run_tests_new.bat`: **30 bestanden**, Bericht
  `.tmp/manual-tests/20261230-204954-52d46b75/new/summary.json`.
- Der vom Benutzer gestartete Restlauf wurde mit **3.027 bestanden,
  29 übersprungen und 147 fehlgeschlagen** kontrolliert unterbrochen.
  Mindestens 127 Fehler waren auf angesammelte Testdaten im Projekt und die
  dadurch korrekt ausgelöste 200-MB-Sperre zurückzuführen.
- Korrektur: Der überwachende Runner besitzt und entfernt begrenzte temporäre
  Arbeitsbereiche nach jedem Worker, auch bei Fehlern und Prozessabbrüchen.
  Erfolgreiche temporäre Falldaten werden bereits nach dem jeweiligen Teardown
  freigegeben. Die Produktbudgets und Qualitätsgrenzen wurden nicht erhöht.
- `run_tests_rest.bat --failed-only` prüft die zuvor fehlgeschlagenen Fälle erneut
  (`20261230-203941-e8c1101a/rest`). Diese Auswahl wird ausdrücklich als Teilprüfung
  ausgewiesen und ersetzt keine vollständige Restabnahme.
- Die erste Wiederholung bestand 36 Fälle; ein weiterer Fehler betraf ein durch
  Routinemeldungen gesättigtes Fortschrittsjournal. Innerhalb der unveränderten
  256-KB-Grenze ist jetzt Platz für Registrierungsabschlüsse und erfolgreiche
  Modellresultate reserviert. Der neue Sättigungsregressionstest ist grün.
- Alle **147 ursprünglich fehlgeschlagenen Fälle** haben in den Wiederholungen
  bestanden. [Einzelergebnisse](../artifacts/test-evidence/kons08-2026-12-30/failed-case-rechecks.json).
  Ein bestehender Katalogtest prüft nun die neue Aufbewahrung: unveränderten
  Originalbericht und vollständigen aktuellen Bericht behalten, überholten
  erzeugten Bericht freigeben. Er bleibt als bestehender Test in `rest`.
- Die vollständige Restprüfung läuft erneut unter
  `.tmp/manual-tests/20261230-205040-cd566bf4/rest`; ihre Abnahme steht aus.
- Gegenmessung während dieses Laufs: **190.614.775 Bytes**; alle 5.877 geschützten
  Dateien erneut ohne SHA-256-Abweichung geprüft.
- Nur die behobenen Budgetfehler wurden bei freier Testsperre aus der Anzeige
  entfernt, ohne sie als bestanden zu markieren. Andere Fehlereinträge bleiben.
- Frühere Teil-Restläufe und Protokolle liegen SHA-geprüft komprimiert in
  `artifacts/preserved_checkouts/completed-test-logs-kons08.tar.xz`;
  aktuelle Protokolle und die Fehlerhistorie bleiben direkt verfügbar.
- Keine zusätzlichen Benchmark-, Plan-B-, Archiv-Konvertierungs- oder CI-Serien.

Der angeforderte Zwischenstand wurde als `d79e780b8` auf `test` gepusht;
der Prüfbeleg und die letzte bestehende Testanpassung folgen auf demselben Branch. Die vollständige
Restabnahme steht aus; `main` wird nicht aktualisiert.

## Korrektur: temporäre Prüfkopie blockierte den Konverter

Eine zusätzliche Prüfkopie unter `.tmp/kons02-check` enthielt rund 280 MB
installierte Python-Abhängigkeiten. Der Zähler schloss solche Programme bisher
nur im Projektstamm aus. Installationsverzeichnisse werden jetzt auch in
verschachtelten Prüfkopien ausgenommen; tatsächliche temporäre Daten zählen
weiterhin mit. Der neu hinzugefügte Regressionstest prüft beide Eigenschaften.

Die ungenutzte Prüfkopie wurde nach Prozessprüfung entfernt; ihre 1.296
Quell-/Berichtsdateien sind vorab SHA-geprüft komprimiert gesichert. Der eigene
alte Restlauf wurde für die Korrektur unterbrochen (3.406 bestanden,
29 übersprungen, zwei fehlgeschlagen, ein Fehler; keine Gesamtabnahme).
Seine Protokolle sind unverändert im lokalen Archiv
`artifacts/preserved_checkouts/interrupted-full-rest-205040.tar.xz` erhalten.
Die Fehlerhistorie wurde nicht bereinigt.

Nach der Bereinigung: 194.493.670 Bytes. Die Startprüfungen für GUI und CLI mit
zusätzlichen 256 KB bestehen wieder. Originale/manuelle Vorlagen wurden nicht
entfernt. `.tmp` enthält entbehrliche Arbeitsdaten; eine Bereinigung setzt voraus,
dass der zugehörige Prozess beendet ist. Quellen und Benutzeroriginale gehören
nicht in temporäre Prüfkopien. Der neue Test ist grün; die vollständige
Restprüfung wird auf dem korrigierten Stand neu gestartet.

## Automatische Bereinigung und Arbeitsreserve (31.12.2026)

Die Wartung läuft beim GUI-Start, vor lokalen Kapazitätsprüfungen (höchstens
alle 60 Sekunden, bei Budgetdruck erneut) und nach manuellen Teststufen.

- Alte abgeschlossene Testverzeichnisse werden entfernt. Die jeweils neuesten
  Stufenberichte und alle ungelösten Fehlerwerte bleiben erhalten. Bei gesperrtem
  `rest.lock` wird der gesamte manuelle Testbereich ausgelassen.
- Verwaiste atomare Schreibdateien werden nur bei exklusiv freier Testsperre
  entfernt. Erfolgreiche Historieneinträge behalten Status, Reihenfolge, Datum,
  Versuchszahl und Dauer; überholte Arbeits-/Logpfade werden nicht endlos kopiert.
  Fehler und deren Detailbelege bleiben unverändert.
- Sonstige temporäre Daten werden nach 24 Stunden ohne Änderung bereinigt.
  `.keep`, aktive `.active.lock`-Leases, Git-Arbeitskopien und fremde Links schützen
  ein Verzeichnis. Fertige Prüfkopien mit eigenem abgeschlossenem Restbericht
  werden nach Freigabe ihrer Testsperre direkt entfernt. Eine gemeinsam genutzte
  Python-Installation wird dabei nur ausgehängt, niemals inhaltlich gelöscht.
- Ausschliesslich regenerierbare `.pyc`/`.pyo`-Caches werden freigegeben.
  Unerwartete Dateien in einem Cacheverzeichnis schützen dieses.
- Grosse reine GUI-Katalogberichte werden verlustfrei als `manifest.json.gz`
  gespeichert. Alte unkomprimierte Berichte bleiben lesbar; statische HTML-
  Exporte ändern ihr Format nicht.
- Abgeschlossene Versuchsjournale werden verlustfrei komprimiert. Blättern,
  Bestresultate, Historienimport und eine erneute Fortsetzung bleiben möglich.
  Laufende Aufträge werden dabei ausgelassen.

Die bereits gesicherten 8.514 Original-/Vorlagenobjekte wurden nach vollständiger
SHA-256-Prüfung unverändert in `artifacts/preserved_gui/objects.tar.xz` gepackt.
Die explizite Wiederherstellung über `tools.reduce_repository_storage` liest
beide Speicherformen. Diese Sicherung ist kein automatischer Löschkandidat.

Gegenmessung: **178.451.975 Bytes**, damit **21.548.025 Bytes Arbeitsreserve**
unter der unveränderten 200-MB-Grenze. Die echte GUI-Startreservierung von 1 MB
besteht wieder. Weitere aktive Prüfungen können vorübergehend zusätzlichen
Platz benötigen und bleiben geschützt. Der GUI-Server wurde mit der Wartung
neu gestartet; Konfiguration und Auftragsliste sind erreichbar.

Die abschliessenden **137** gezielten Speicher-/Vorschau-/Historien-/Katalog-
und Runnerprüfungen sind grün. Die letzte Gegenmessung ergab
**175.970.581 Bytes**, entsprechend **24.029.419 Bytes Reserve**. Der
vorgeschriebene neue und anschliessende Restlauf werden mit dem gemeinsamen
Quellstand geprüft; parallele Änderungen können deren Gesamtabnahme ungültig
machen. Es wird keine vollständige Restabnahme aus einem Teiltest abgeleitet.


Nach ausdrücklicher Priorisierung der Speicherbereinigung wurden die parallelen
Prüfläufe kontrolliert gestoppt. Die gemeinsame neue Stufe
`20261231-094405-570362ea/new` bestand **36 Tests**, darunter alle **12 neuen
Bereinigungsfälle**, ohne Quellstandsabweichung. Anschliessend wurde nur die
eigene vorgeschriebene Restprüfung gestartet; keine zusätzliche Projektkopie.
Die Restabnahme bleibt bis zu deren Abschluss ausstehend.
