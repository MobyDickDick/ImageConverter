# GitHub-Checks auf test – 01.01.2027

Geprüfter Remote-Stand: `667f428257b4c457075109fa47cf2a894087100f`, PR 2165. Die vorhandenen Checks wurden gelesen, nicht neu gestartet. Beim letzten Abgleich: 63 erfolgreich, 34 fehlgeschlagen, neun noch laufend. Die Zahlen beziehen sich auf diesen früheren Commit und sind kein Ergebnis der unten beschriebenen Korrekturen.

## Korrigierte Ursachen

- Griff und erklärende Linie wurden doppelt gezählt. Richtungsangaben in Klammern und die ausdrückliche Zerlegung einer Kelle in Kreis und Linie bezeichnen jetzt dasselbe Bauteil. Weitere unabhängige Linien bleiben gezählt; Textbelege behalten ihre ursprünglichen Offsets.
- Die Überdeckungsprüfung übersah „Eine Form liegt getrennt“. Die Silhouettenprüfung fordert jetzt genau das deklarierte isolierte Objekt sowie die verbleibende Überdeckungsgruppe. Vollständiges Enthaltensein gilt nicht als Trennung. Ohne ausdrückliche Ausnahme bleibt die bisherige strenge Überdeckungspflicht bestehen.
- Ein fremdes installiertes Paket namens `tests` konnte lokale Export-Helfer verdecken. Die lokalen Tests sind nun ein explizites Paket; bisherige unqualifizierte Helferimporte funktionieren weiterhin.
- Form-Historienberichte gingen bei ausgeschöpftem Detailjournal verloren. Diese Abschlüsse nutzen jetzt den bereits vorhandenen reservierten Journalbereich. Die Größenbegrenzung bleibt bestehen.
- Ein alter Profiltest erwartete eine automatische Archiv-Neuerzeugung. Er prüft jetzt das tatsächlich gewünschte Verhalten: unverändertes Archiv, kein impliziter Neubau und keine implizite Gesamtrekonvertierung.
- Der [Katalogvergleich](https://github.com/MobyDickDick/ImageConverter/actions/runs/53117174331/job/164483980821) scheiterte schon vor dem Training am 100-MB-Temporärbudget: Ein kompletter Vergleichscheckout lag in `.tmp`. Die CI richtet den unveränderten gepinnten Stand jetzt als abgetrennten Worktree unter `runner.temp` ein. Die Speichergrenzen werden nicht erhöht und die Checkout-Authentifizierungsbereinigung bleibt unverändert.
- Die [Baseline-Messung](https://github.com/MobyDickDick/ImageConverter/actions/runs/53117174189/job/164483980454) verwendete geänderten Runtime-Code statt des eingefrorenen Entwicklungsstands. Nach den Protokolltests stellt die CI ausschließlich `src` aus der im Manifest angegebenen Revision wieder her. Aktueller Messcode, eingefrorene Eingaben und Hash-/Revisionsprüfungen bleiben bestehen. Der deklarierte Git-Stand stimmt mit allen 283 eingefrorenen Python-Quelldateien überein.

## Gezielte Prüfung

13 neue Regressionen und 18 bestehende Fälle sind im abschließenden unveränderlichen Prüfstand grün. Dazu zählen vollständige Dreiecks-/Kellenszenen mit beiden vorhandenen Seeds, Form-Historie über echte CLI-Neustarts, Archivprofil, ursprüngliche Vorlageninventare, begrenzte Protokolle, Überdeckungsgruppen, Baseline-Integrität und Katalognachführung. Die parametrierten Varianten der ausgewählten Funktionen wurden beibehalten.

Die ersten Prüfungen im gemeinsam bearbeiteten Arbeitsverzeichnis meldeten trotz bestandener Testfunktionen `source_state`, weil sich parallel Beschreibungen änderten. Für den abschließenden New-/Rest-Lauf wurden Quellen und Eingaben deshalb kopiert und eingefroren. Die geprüften Produkt-/Testdateien stimmen bytegleich mit dem zu committenden Arbeitsstand überein. Eine vollständige Testbasis wurde nicht fortgeschrieben. Die automatische Auswahl war mit 367 Modulen gesperrt; es gab keinen Gesamtlauf als Ersatz.

Die Workflow-Python-Schritte wurden kompiliert. Ein winziges lokales Git-Testrepository bestätigte den externen abgetrennten Vergleichs-Worktree und unveränderte Dateiinhalte. Der Speicherfehler wurde mit einer kleinen, entsprechend verkleinerten Testgrenze reproduziert. Kein neuer Trainings-, Katalog- oder Baseline-Benchmark wurde ausgeführt.

## Noch offen – keine Gesamtfreigabe

Die zwei gespeicherten Fehlerfälle des [fused-Checks](https://github.com/MobyDickDick/ImageConverter/actions/runs/53117174181/job/164483980559) wurden einzeln aus dem vorhandenen CI-Artefakt nachgespielt: `fused_02` wird nach der Korrektur unabhängig akzeptiert. `fused_05` erreicht lokal die unveränderte Fünf-Sekunden-Grenze und bleibt unbestätigt. Qualitätskriterien und Budgets wurden nicht gelockert.

Weitere vorhandene rote Checks, unter anderem Windows-Katalog-Hintergrundtests, Shared-Search-Zähler, fehlende Component-Value-Belege und unterschiedliche unabhängige SVG-Akzeptanzfälle, sind mit diesem Commit nicht vollständig erledigt. Historische bzw. noch laufende GitHub-Jobs werden durch einen lokalen Fix nicht grün. Eine erneute gezielte Remote-Prüfung der korrigierten Ursachen steht aus. Es wurde weder eine CI-Matrix noch ein Gesamttest erneut gestartet; der Commit behält `[skip ci]`.

Lokale Rohbelege und Auswahl: `.tmp/github-check-review/` (`final-new.json`, `final-rest.json`, `verified-code.json`, `workflow-validation.json`, `github-status.json` und gespeicherte CI-Artefakte). Diese Laufdaten werden nicht in Git aufgenommen.

## Nachtrag: Windows-Katalog-Hintergrundtests

Die zuvor offenen acht Windows-Hintergrundfehler sind lokal gezielt korrigiert und geprüft: eine neue Regression und 16 betroffene Bestandsfunktionen sind grün. Ursache, Auswahl und Belege stehen im [separaten Prüfbericht](windows_catalog_background_tests_2027-01-01.md). Die übrigen oben genannten offenen Punkte und historischen Remote-Ergebnisse bleiben davon unberührt.
