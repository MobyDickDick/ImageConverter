# KONS-08: Repository-GrÃ¶sse und begrenzte Konverterausgaben

Stand: 30.12.2026, Umsetzung auf `test`, RestprÃ¼fung lÃ¤uft. Kein Update von `main`.
Auftrag: [KONS-08](konvertierung_aufgaben_2026-12-30.md).

## Messgrenze und Ausgangslage

Verbindliche Obergrenze: **200.000.000 Bytes** fÃ¼r den lokalen Projektbestand.
Ausgenommen sind nur `.git` sowie die installierten AbhÃ¤ngigkeiten in `.venv`,
`venv` und `vendor`. Code, Tests, Dokumente, Eingaben, lokale Sicherungen und
sÃ¤mtliche verbleibenden Laufdaten zÃ¤hlen mit. Komprimierte Sicherungen wurden
nicht ausserhalb dieser Messgrenze versteckt.

Die vollstÃ¤ndige Eingangsmessung ergab **514.246.188.055 Bytes** (rund 479 GiB),
mit null Lesefehlern. Davon lagen 510.122.389.109 Bytes unter `artifacts` und
4.070.985.327 Bytes unter `.tmp`. Git-Packdateien lagen separat bei rund 2 GiB.
Die Gegenmessung nach Bereinigung und Protokollkompression ergab
**189.902.278 Bytes** einschliesslich lokaler Sicherungen. Laufende PrÃ¼fungen
kÃ¶nnen durch begrenzt materialisierte Testbelege geringfÃ¼gig schwanken.

Die wichtigsten Ursachen waren 26.544 historische GUI-AuftrÃ¤ge, 10.157
Katalogbericht-Verzeichnisse, vollstÃ¤ndige Beschreibungsdatenbank-Kopien je
Auftrag, kopierte Suchhistorien, eine Suchdatenbank mit 3.739.881.472 Bytes und
nicht freigegebene Test-/Arbeitskopien. Alte AuftrÃ¤ge speicherten zusÃ¤tzlich
umfangreiche generierte SuchverlÃ¤ufe in ihren JSON-Berichten.

## Datenerhalt und Bereinigung

Vor der Bereinigung wurden **5.877 Dateien** aus den Original-, Beschreibungs-,
Vorlagen-, Ergebnis- und Freigabeordnern mit SHA-256 erfasst:
[Schutzinventar](../artifacts/test-evidence/kons08-2026-12-30/protected-files.json).
Die SHA-256-GegenprÃ¼fung aller 5.877 Dateien ergab am 30.12.2026 keine Abweichung.
Die bereits beim Aufgabenbeginn vorhandenen BenutzerÃ¤nderungen an XML/SVGs
werden weder zurÃ¼ckgesetzt noch in den Produktcommit aufgenommen.

Historische GUI-Uploads, manuelle Samples und letzte SVGs liegen unverÃ¤ndert
und nach Inhalt dedupliziert unter `artifacts/preserved_gui/objects/`.
`jobs.jsonl.xz` ordnet sÃ¤mtliche ursprÃ¼nglichen AuftrÃ¤ge/Dateinamen zu und
enthÃ¤lt unverÃ¤nderte Beschreibungen, Seeds und Vorlagenzuordnungen. Ausschliesslich
generierte Suchdetails werden mit Skalaren und ausdrÃ¼cklichen Auslassungszahlen
zusammengefasst; eine solche Zusammenfassung ist keine neue QualitÃ¤tsabnahme.
Verzeichnisse ohne Auftragsmetadaten wurden erhalten.

Ein einzelner Auftrag kann ohne automatischen Workerstart wiederhergestellt
werden:

```bat
.venv\Scripts\python.exe -m tools.reduce_repository_storage --restore-job JOB_ID
```

Uncommittete Ã„nderungen aus sechs alten Arbeitskopien wurden vor deren Abbau
als unverÃ¤nderte Dateien und Git-Patches mit Ausgangscommit gesichert.
GeprÃ¼fte TAR/XZ-/ZIP-Sicherungen unter `artifacts/preserved_checkouts/` erhalten
auch alte Test-/CI-Berichte. Manuelle Freigaben, Originale und vorhandene
Vorlagen sind keine automatischen LÃ¶schkandidaten.

Historische erzeugte Auswertungstabellen, Telemetrie und duplizierte
Beschreibungsprofile aus 183 Studien wurden **bytegetreu** verpackt:
68.109.330 Bytes liegen in 4.009.704 Bytes komprimierten Testdaten vor.
Der Index unter `tests/fixtures/evaluation-metadata/` bindet jeden Originalpfad
an seine unverÃ¤nderte SHA-256. Bilder, SVGs, Manifeste und Siegel bleiben direkt
verfÃ¼gbar. Pytest stellt nur benÃ¶tigte Studien bereit und entfernt unverÃ¤nderte
materialisierte Kopien wieder; auch der manuelle Runner rÃ¤umt sie nach dem
Workerende auf. Assertions, alte Messwerte und QualitÃ¤tsgrenzen bleiben erhalten.
Eine explizite Wiederherstellung startet keine Auswertung:

```bat
.venv\Scripts\python.exe -m tools.evaluation_metadata --restore STUDIE
```

## Dauerhafte Ausgabegrenzen

| Bereich | Grenze / Verhalten |
| --- | --- |
| Lokaler Projektbestand | 200.000.000 Bytes; neue Arbeit wird vor einer Ãœberschreitung abgewiesen |
| Verwalteter Ausgabebestand | 32.000.000 Bytes; vorhandene Benutzerdateien werden nicht verdrÃ¤ngt |
| Normale PNG-Diagnosen | ausgeschaltet; gezielte Aktivierung Ã¼ber `ICC_DIAGNOSTICS=1` |
| Fortschritts-/Debug-/Funktionsjournale | 256.000 Bytes; ganze UTF-8-EintrÃ¤ge, Abschlussbilanz bleibt erhalten |
| GUI-Versuchsjournal inkl. Offsetindex | 1.000.000 Bytes; Vorschau/Bestresultat bleiben unabhÃ¤ngig |
| SQLite-Suchindex | maximal rund 2 MB Datenbank; optionale Beobachtungen stoppen bei voller Datenbank |
| Bericht-Zeitreihen | erste/letzte vier Beobachtungen und ehrliche Auslassungszahlen |
| Katalogberichte | ein aktueller JSON-Bericht; vorheriger erzeugter Bericht wird nach VerÃ¶ffentlichung entfernt |
| Normale GUI-Katalogausgabe | keine zusÃ¤tzliche vollstÃ¤ndige HTML-Kopie; explizite CLI-HTML-Ausgabe bleibt mÃ¶glich |
| Laufarchive | neuester erreichbarer Checkpoint je Lauf; aktueller und ein vorheriger abgeschlossener Lauf |
| BeschreibungsÃ¼bergabe | Originaltext und transitive Textreferenzen statt vollstÃ¤ndiger Datenbankkopie |
| Alle Test-Worker | TemporÃ¤rer Arbeitsbereich ausserhalb des Repositories, maximal 64 MB; Freigabe auch nach Fehler/Abbruch |
| Testdiagnosen | LogauszÃ¼ge maximal 256 KB je Versuch und 8 MB je Stufe; erfolgreiche tmp_path-Daten werden nach jedem Fall freigegeben |
| Freier Plattenplatz | mindestens 64 MB Reserve vor zusÃ¤tzlichem Schreiben |

Die GUI reserviert die **tatsÃ¤chliche normalisierte PNG-GrÃ¶sse**, prÃ¼ft auch
interne Eingabekopien und Ã¼berwacht ihre Worker. Serialisierte Worker-Handoffs
und atomare Dateien werden vor dem Schreiben nach ihrer tatsÃ¤chlichen GrÃ¶sse
geprÃ¼ft. Volle Budgets werden in der GUI als erklÃ¤rter Fehler (HTTP 507) und in
der CLI mit Fehlerstatus behandelt. Originale werden dadurch nicht gelÃ¶scht.
Die Rasterberechnungen fÃ¼r QualitÃ¤tsprÃ¼fungen laufen weiter; unterdrÃ¼ckt werden
zusÃ¤tzliche gespeicherte Diagnosebilder, nicht QualitÃ¤tsprÃ¼fungen.

## PrÃ¼fstand

- `run_tests_new.bat`: **30 bestanden**, Bericht
  `.tmp/manual-tests/20261230-204954-52d46b75/new/summary.json`.
- Der vom Benutzer gestartete Restlauf wurde mit **3.027 bestanden,
  29 Ã¼bersprungen und 147 fehlgeschlagen** kontrolliert unterbrochen.
  Mindestens 127 Fehler waren auf angesammelte Testdaten im Projekt und die
  dadurch korrekt ausgelÃ¶ste 200-MB-Sperre zurÃ¼ckzufÃ¼hren.
- Korrektur: Der Ã¼berwachende Runner besitzt und entfernt begrenzte temporÃ¤re
  Arbeitsbereiche nach jedem Worker, auch bei Fehlern und ProzessabbrÃ¼chen.
  Erfolgreiche temporÃ¤re Falldaten werden bereits nach dem jeweiligen Teardown
  freigegeben. Die Produktbudgets und QualitÃ¤tsgrenzen wurden nicht erhÃ¶ht.
- `run_tests_rest.bat --failed-only` prÃ¼ft die zuvor fehlgeschlagenen FÃ¤lle erneut
  (`20261230-203941-e8c1101a/rest`). Diese Auswahl wird ausdrÃ¼cklich als TeilprÃ¼fung
  ausgewiesen und ersetzt keine vollstÃ¤ndige Restabnahme.
- Die erste Wiederholung bestand 36 FÃ¤lle; ein weiterer Fehler betraf ein durch
  Routinemeldungen gesÃ¤ttigtes Fortschrittsjournal. Innerhalb der unverÃ¤nderten
  256-KB-Grenze ist jetzt Platz fÃ¼r RegistrierungsabschlÃ¼sse und erfolgreiche
  Modellresultate reserviert. Der neue SÃ¤ttigungsregressionstest ist grÃ¼n.
- Alle **147 ursprÃ¼nglich fehlgeschlagenen FÃ¤lle** haben in den Wiederholungen
  bestanden. [Einzelergebnisse](../artifacts/test-evidence/kons08-2026-12-30/failed-case-rechecks.json).
  Ein bestehender Katalogtest prÃ¼ft nun die neue Aufbewahrung: unverÃ¤nderten
  Originalbericht und vollstÃ¤ndigen aktuellen Bericht behalten, Ã¼berholten
  erzeugten Bericht freigeben. Er bleibt als bestehender Test in `rest`.
- Die vollstÃ¤ndige RestprÃ¼fung lÃ¤uft erneut unter
  `.tmp/manual-tests/20261230-205040-cd566bf4/rest`; ihre Abnahme steht aus.
- Gegenmessung wÃ¤hrend dieses Laufs: **190.614.775 Bytes**; alle 5.877 geschÃ¼tzten
  Dateien erneut ohne SHA-256-Abweichung geprÃ¼ft.
- Nur die behobenen Budgetfehler wurden bei freier Testsperre aus der Anzeige
  entfernt, ohne sie als bestanden zu markieren. Andere FehlereintrÃ¤ge bleiben.
- FrÃ¼here Teil-RestlÃ¤ufe und Protokolle liegen SHA-geprÃ¼ft komprimiert in
  `artifacts/preserved_checkouts/completed-test-logs-kons08.tar.xz`;
  aktuelle Protokolle und die Fehlerhistorie bleiben direkt verfÃ¼gbar.
- Keine zusÃ¤tzlichen Benchmark-, Plan-B-, Archiv-Konvertierungs- oder CI-Serien.

Der angeforderte Zwischenstand wurde als `d79e780b8` auf `test` gepusht;
der PrÃ¼fbeleg und die letzte bestehende Testanpassung folgen auf demselben Branch. Die vollstÃ¤ndige
Restabnahme steht aus; `main` wird nicht aktualisiert.

## Korrektur: temporÃ¤re PrÃ¼fkopie blockierte den Konverter

Eine zusÃ¤tzliche PrÃ¼fkopie unter `.tmp/kons02-check` enthielt rund 280 MB
installierte Python-AbhÃ¤ngigkeiten. Der ZÃ¤hler schloss solche Programme bisher
nur im Projektstamm aus. Installationsverzeichnisse werden jetzt auch in
verschachtelten PrÃ¼fkopien ausgenommen; tatsÃ¤chliche temporÃ¤re Daten zÃ¤hlen
weiterhin mit. Der neu hinzugefÃ¼gte Regressionstest prÃ¼ft beide Eigenschaften.

Die ungenutzte PrÃ¼fkopie wurde nach ProzessprÃ¼fung entfernt; ihre 1.296
Quell-/Berichtsdateien sind vorab SHA-geprÃ¼ft komprimiert gesichert. Der eigene
alte Restlauf wurde fÃ¼r die Korrektur unterbrochen (3.406 bestanden,
29 Ã¼bersprungen, zwei fehlgeschlagen, ein Fehler; keine Gesamtabnahme).
Seine Protokolle sind unverÃ¤ndert im lokalen Archiv
`artifacts/preserved_checkouts/interrupted-full-rest-205040.tar.xz` erhalten.
Die Fehlerhistorie wurde nicht bereinigt.

Nach der Bereinigung: 194.493.670 Bytes. Die StartprÃ¼fungen fÃ¼r GUI und CLI mit
zusÃ¤tzlichen 256 KB bestehen wieder. Originale/manuelle Vorlagen wurden nicht
entfernt. `.tmp` enthÃ¤lt entbehrliche Arbeitsdaten; eine Bereinigung setzt voraus,
dass der zugehÃ¶rige Prozess beendet ist. Quellen und Benutzeroriginale gehÃ¶ren
nicht in temporÃ¤re PrÃ¼fkopien. Der neue Test ist grÃ¼n; die vollstÃ¤ndige
RestprÃ¼fung wird auf dem korrigierten Stand neu gestartet.

## Automatische Bereinigung und Arbeitsreserve (31.12.2026)

Die Wartung lÃ¤uft beim GUI-Start, vor lokalen KapazitÃ¤tsprÃ¼fungen (hÃ¶chstens
alle 60 Sekunden, bei Budgetdruck erneut) und nach manuellen Teststufen.

- Alte abgeschlossene Testverzeichnisse werden entfernt. Die jeweils neuesten
  Stufenberichte und alle ungelÃ¶sten Fehlerwerte bleiben erhalten. Bei gesperrtem
  `rest.lock` wird der gesamte manuelle Testbereich ausgelassen.
- Verwaiste atomare Schreibdateien werden nur bei exklusiv freier Testsperre
  entfernt. Erfolgreiche HistorieneintrÃ¤ge behalten Status, Reihenfolge, Datum,
  Versuchszahl und Dauer; Ã¼berholte Arbeits-/Logpfade werden nicht endlos kopiert.
  Fehler und deren Detailbelege bleiben unverÃ¤ndert.
- Sonstige temporÃ¤re Daten werden nach 24 Stunden ohne Ã„nderung bereinigt.
  `.keep`, aktive `.active.lock`-Leases, Git-Arbeitskopien und fremde Links schÃ¼tzen
  ein Verzeichnis. Fertige PrÃ¼fkopien mit eigenem abgeschlossenem Restbericht
  werden nach Freigabe ihrer Testsperre direkt entfernt. Eine gemeinsam genutzte
  Python-Installation wird dabei nur ausgehÃ¤ngt, niemals inhaltlich gelÃ¶scht.
- Ausschliesslich regenerierbare `.pyc`/`.pyo`-Caches werden freigegeben.
  Unerwartete Dateien in einem Cacheverzeichnis schÃ¼tzen dieses.
- Grosse reine GUI-Katalogberichte werden verlustfrei als `manifest.json.gz`
  gespeichert. Alte unkomprimierte Berichte bleiben lesbar; statische HTML-
  Exporte Ã¤ndern ihr Format nicht.
- Abgeschlossene Versuchsjournale werden verlustfrei komprimiert. BlÃ¤ttern,
  Bestresultate, Historienimport und eine erneute Fortsetzung bleiben mÃ¶glich.
  Laufende AuftrÃ¤ge werden dabei ausgelassen.

Die bereits gesicherten 8.514 Original-/Vorlagenobjekte wurden nach vollstÃ¤ndiger
SHA-256-PrÃ¼fung unverÃ¤ndert in `artifacts/preserved_gui/objects.tar.xz` gepackt.
Die explizite Wiederherstellung Ã¼ber `tools.reduce_repository_storage` liest
beide Speicherformen. Diese Sicherung ist kein automatischer LÃ¶schkandidat.

Gegenmessung: **178.451.975 Bytes**, damit **21.548.025 Bytes Arbeitsreserve**
unter der unverÃ¤nderten 200-MB-Grenze. Die echte GUI-Startreservierung von 1 MB
besteht wieder. Weitere aktive PrÃ¼fungen kÃ¶nnen vorÃ¼bergehend zusÃ¤tzlichen
Platz benÃ¶tigen und bleiben geschÃ¼tzt. Der GUI-Server wurde mit der Wartung
neu gestartet; Konfiguration und Auftragsliste sind erreichbar.

Die abschliessenden **137** gezielten Speicher-/Vorschau-/Historien-/Katalog-
und RunnerprÃ¼fungen sind grÃ¼n. Die letzte Gegenmessung ergab
**175.970.581 Bytes**, entsprechend **24.029.419 Bytes Reserve**. Der
vorgeschriebene neue und anschliessende Restlauf werden mit dem gemeinsamen
Quellstand geprÃ¼ft; parallele Ã„nderungen kÃ¶nnen deren Gesamtabnahme ungÃ¼ltig
machen. Es wird keine vollstÃ¤ndige Restabnahme aus einem Teiltest abgeleitet.


Nach ausdrücklicher Priorisierung der Speicherbereinigung wurden die parallelen
Prüfläufe kontrolliert gestoppt. Die gemeinsame neue Stufe
`20261231-094405-570362ea/new` bestand **36 Tests**, darunter alle **12 neuen
Bereinigungsfälle**, ohne Quellstandsabweichung. Anschliessend wurde nur die
eigene vorgeschriebene Restprüfung gestartet; keine zusätzliche Projektkopie.
Die Restabnahme bleibt bis zu deren Abschluss ausstehend.
