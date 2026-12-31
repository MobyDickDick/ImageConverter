# Änderungsbezogene Testauswahl

`run_tests_new.bat` prüft ausschliesslich die im aktuellen Plan neu angelegten
Testfälle. Nach Grün führt `run_tests_rest.bat` die betroffenen bestehenden
Testmodule aus. `run_tests.bat plan` zeigt die Auswahl und ihren Grund.

Verglichen wird mit den Datei-Inhalten des letzten erfolgreich geprüften
Stands, gespeichert in `.tmp/manual-tests/last-successful-state.json`.
Commits und Branches beeinflussen den Vergleich nicht. Auch neue, gelöschte
und uncommittete Dateien werden erkannt. Die Basis wird nach einer grünen
Restprüfung mit unverändertem Quellstand atomar aktualisiert. Fehlgeschlagene,
blockierte, abgebrochene und reine Fehlernachprüfungen verändern sie nicht.
Ein grüner `new`-Lauf allein verändert sie ebenfalls nicht.

Python-Imports werden transitiv verfolgt. Zusätzlich werden Modulnamen im Text
berücksichtigt, etwa für Importlib oder Monkeypatches. Geänderte Testdateien
werden direkt ausgewählt. Dokumentation löst keine Produkttests aus.

Änderungen an gemeinsamen Daten, Konfiguration, Abhängigkeiten, Testwerkzeugen,
conftest oder Paketinitialisierung führen vorsichtshalber zur Vollauswahl.
Dasselbe gilt bei fehlender oder beschädigter Basis, geänderter Testumgebung,
Syntaxfehlern und Quellmodulen ohne
erkennbare Testverbindung. Bestehende Ausschlüsse bleiben wirksam.

Diese statische Zuordnung ist kein Nachweis vollständiger Laufzeitabdeckung:
berechnete Importnamen und implizite Laufzeitkopplungen sind nicht immer
erkennbar. Neue solche Kopplungen brauchen explizite Testverweise oder eine
Erweiterung der Auswahlregeln. Die Ergebnisdatei kennzeichnet den Umfang als
`affected_since_last_success`; Grün gilt für diese Auswahl.

Die erste Basis benötigt einmalig eine vollständige grüne Prüfung. Alte
Berichte enthalten keine Datei-Inhalte und werden daher nicht nachträglich
zur Basis erklärt. Danach können isolierte Moduländerungen den kleineren
Umfang nutzen. Die Basis umfasst `src`, `tests`, `tools`, Startskripte,
Projektkonfiguration, Requirements sowie Beschreibungen, Konvertierungseingaben
und Samples unter `artifacts`. Generierte Testberichte und Bytecode zählen
nicht dazu. Änderungen der Liste neuer Tests erzwingen keine Vollauswahl;
Änderungen an Ausschlüssen dagegen schon.
