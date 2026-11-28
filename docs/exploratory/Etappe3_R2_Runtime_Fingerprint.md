# Etappe 3, R2: Dateidifferenzen und unveränderliche Laufzeitquellen

**Stand:** 28. November 2026. Aufgabenbranch: `codex/exploratory-r2-fingerprint`.
Basis ist der bereits mit R1 zusammengeführte experimentelle Sammelbranch
`codex/exploratory-ci-triage` (`78c613bba`). Der in der Roadmap vorgesehene
Branch `experimental/explorative-conversion` ist remote noch nicht vorhanden.
Dieses Paket ist für den experimentellen Entwicklungsweg bestimmt.

R2 erklärt den Integritätsabbruch der Sprachrobustheitsmessung und korrigiert
seine nachgewiesene Ursache. Die vollständige Aufnahme aller Dateien unter
`src/` und `config/` bleibt bestehen, einschliesslich unversionierter Dateien;
nur die bisherigen Python-Cacheausnahmen bleiben erhalten.

## Nachgewiesene Ursache

Zuerst wurde ausschliesslich die Diagnose ergänzt. Der
[Actions-Lauf 46147275938](https://github.com/MobyDickDick/ImageConverter/actions/runs/46147275938)
für `cf1aafe8a` enthält neun bestandene Vertragsprüfungen und danach die
vollständige eingefrorene Familie `labeled_disk`: fünf positive Formulierungen
und drei negative Kontrollen, Suchseed 17, zehn Sekunden je Bild.

Der Lauf bleibt zu Recht rot: Die Runtime-Inventare wachsen von 302 auf 310
Dateien. Genau acht neue `src/trace_<pid>.log` werden mit ihren SHA-256-Hashes
benannt. Entfernte oder geänderte Dateien gibt es nicht.
`function_tracer.start()` öffnet diese Protokolle beim Start jedes überwachten
Workers im Quellordner. Dateidiff und Schreibstelle belegen damit dieselbe
Ursache; es wird keine Codeänderung während der Konvertierung behauptet.

Das [Diagnoseartefakt](https://github.com/MobyDickDick/ImageConverter/actions/runs/46147275938/artifacts/15263683197)
enthält beide vollständigen Inventare, Bericht, Eingaben und CLI-Belege.
Die [versionierte kompakte Diagnose](../../artifacts/evaluation/exploratory_r2_2026-11-28/diagnosis.json)
bewahrt Dateinamen, Hashes, ZIP-Hash und Fallbilanz. Schon dieser Ausgangslauf
hat null von fünf positiven Konvertierungen bestanden und drei von drei
Negativkontrollen sicher zurückgewiesen. Der Integritätsfehler verdeckte
somit einen weiterhin negativen Qualitätsstand.

## Korrektur und Prüfvertrag

Die Protokolle entstehen jetzt unter `.tmp/traces/trace_<pid>.log` neben dem
Quellbaum. Das Verzeichnis wird beim Start angelegt. Die Ablaufverfolgung bleibt
aktiv; bestehende historische Dateien werden nicht gelöscht. Der Prüfer
ignoriert keine weiteren Runtime-Dateien und lockert keine Qualitätsgrenze.

`evaluate_semantic_robustness.run()` sichert im `finally`-Block
`runtime-integrity.json`, auch wenn Worker oder Auswertung fehlschlagen.
Hinzugefügte, entfernte und geänderte Dateien erhalten Vorher-/Nachher-Hashes;
bei jeder Differenz bleibt der Lauf ein Fehler mit benannten Dateipfaden.
Ohne Runtime-Differenz bleibt ein ursprünglicher Workerfehler erhalten.

Neue Berichte verwenden `semantic_robustness_run_v2` und binden die separate
Integritätsdatei über ihren Hash. Die unabhängige Wiederprüfung verlangt
identische Vorher-/Nachher-Inventare, einen dazu passenden leeren Dateidiff
und unveränderte Belege. Fehlende oder manipulierte Nachweise werden abgelehnt.
Historische v1-Berichte bleiben für ihre bisherigen Auswertungen lesbar; sie
belegen den neuen Nachher-Inventarvertrag ausdrücklich nicht.

Die Negativkontrollen ändern echte temporäre Dateien unter `src/` oder
`config/` innerhalb des tatsächlichen Messablaufs. Beide Änderungen werden
auch dann abgelehnt und benannt, wenn der Worker gleichzeitig einen Fehler
auslöst. Weitere Kontrollen decken neue/entfernte Dateien, manipulierte
gespeicherte Nachweise, unveränderte Workerfehler und tatsächlich geschriebenen
Trace-Inhalt ohne Runtime-Änderung ab.

## Gezielte Actions-Abnahme

Der Workflow `Runtime fingerprint R2` prüft zuerst auf Ubuntu 24.04 und Windows
die Integritätsverträge und die komplette eingefrorene Diagnosefamilie. Danach
folgen die drei bestehenden Familien `labeled_disk`, `warning_disk` und
`arc_shaft` auf Ubuntu, weiterhin mit Suchseed 17 und zehn Sekunden je Bild.
Jede Familie behält alle fünf positiven und drei negativen Formulierungen.
Die abschliessende unabhängige Prüfung verwendet `--require-all`; ein negativer
Qualitätsstand bleibt ein roter Job. AP 1/2 und die vorhandenen Galerieverträge
werden ebenfalls geprüft. Python ist auf 3.10.11 festgelegt.

Der [abschliessende Actions-Lauf 46147507454](https://github.com/MobyDickDick/ImageConverter/actions/runs/46147507454)
für Implementierungscommit `09e7690101ce1ee205836aee0a52c91cb9835692` ist
vollständig beendet: zwei erfolgreiche Integritäts-/Regressionsjobs und ein
fehlgeschlagener Qualitätsjob. Keine Prüfungen stehen aus oder wurden abgebrochen.

| Prüfung | Ubuntu 24.04 | Windows |
| --- | --- | --- |
| Integrität, Manipulationskontrollen, bestehende Sprachverträge | 86 bestanden; 0,64 s | 86 bestanden; 0,82 s |
| AP 1/2 und Galerieverträge | 41 bestanden; 0,42 s | 41 bestanden; 0,51 s |
| Vollständige Diagnosefamilie und unabhängige Wiederprüfung | Runtime unverändert; 302 Dateien | Runtime unverändert; 302 Dateien |

Direkte Jobs: [Ubuntu](https://github.com/MobyDickDick/ImageConverter/actions/runs/46147507454/job/140986677976),
[Windows](https://github.com/MobyDickDick/ImageConverter/actions/runs/46147507454/job/140986678188).
Je Plattform bestehen somit 127 Tests, ohne übersprungene oder erwartete Fehler.
Der grüne Integritätsjob bescheinigt keine positive Bildqualität: Die Familie
behält auf beiden Plattformen null von fünf positiven Pässen und drei von drei
sicheren negativen Ablehnungen.

Die anschliessenden [drei Familien](https://github.com/MobyDickDick/ImageConverter/actions/runs/46147507454/job/140987476290)
werden vollständig durchlaufen und unabhängig wiedergeprüft. Auch dort bleiben
alle 302 Runtime-Dateien unverändert. Die Qualitätsbilanz ist **0/15 positive
Pässe, 9/9 sichere Negativablehnungen, 0/3 freigegebene Familien**.
`--require-all` beendet den Job deshalb korrekt mit Exit 1. Der Gesamtlauf
bleibt ausdrücklich rot; der ursprüngliche Fingerprint-Abbruch ist behoben.

[Ubuntu-Artefakt](https://github.com/MobyDickDick/ImageConverter/actions/runs/46147507454/artifacts/15264721162),
[Windows-Artefakt](https://github.com/MobyDickDick/ImageConverter/actions/runs/46147507454/artifacts/15264776025)
und [Qualitätsartefakt](https://github.com/MobyDickDick/ImageConverter/actions/runs/46147507454/artifacts/15264592349)
enthalten JUnit beziehungsweise Fallberichte, beide Runtime-Inventare und die
CLI-Belege; Aufbewahrung 14 Tage. [Kompakte versionierte Bilanz](../../artifacts/evaluation/exploratory_r2_2026-11-28/summary.json)
und die drei benachbarten JSON-Dateien bewahren ZIP-/Berichts-/Integritätshashes
und sämtliche Fallentscheidungen.

Der folgende reine Dokumentations-/Evidenzcommit verwendet `[skip ci]`, um bei
der PR-Eröffnung keine grosse Katalogbatterie zu starten. Für seinen HEAD wird
kein neuer Testlauf behauptet; Implementierung, Tests und Workflow bleiben
gegenüber dem oben geprüften Commit unverändert. Es gibt keine lokalen Tests,
Testkonvertierungen oder Benchmarks; vorhandene Actions-Artefakte wurden lokal
nur als ZIP/JSON gelesen.

## Grenzen und nächstes Paket

R2 korrigiert einen technischen Integritätsabbruch und macht zukünftige
Dateiänderungen nachvollziehbar. Daraus folgt keine bessere Konvertierungsqualität
und keine grüne Legacy-Gesamtabnahme. Die in R1 negativen vier Qualitätsproben
bleiben unbehoben. Die Ursache früherer Artefakte ohne Nachher-Inventar wird
nicht rückwirkend als bewiesen ausgegeben; die kontrollierte Reproduktion
belegt die oben genannte Ursache am dokumentierten Ausgangsstand.

R3 bleibt das nächste begrenzte Paket: AC08-Verträge und die beiden zusätzlichen
AC0800-Statusabweichungen unter gleichen Seeds, Reihenfolge, Abhängigkeiten und
Budgets eingrenzen. Der dokumentierte Diagnoseumfang liegt weiterhin bei
ungefähr zwei bis vier Stunden; eine Runtime-Reparatur wird erst anhand des
Befunds geschätzt. AP 3/4, geometrische Qualitätsfälle, Sidecar-Vertrag und
Incumbent-Callback bleiben offen.
