# Änderungsbezogene Testauswahl

`run_tests_new.bat` prüft nur die neu angelegten Fälle des aktuellen Plans.
Nach Grün prüft `run_tests_rest.bat` standardmässig nur betroffene bestehende
**Testmodule**. Die Auswahl verfolgt direkte und transitive Abhängigkeiten
zwischen `src`, `tools` und `tests`: absolute/relative Imports, literale
Importlib-/Monkeypatch-Ziele und Python-Skriptaufrufe. Erkennbare Ressourcen-
und Dateinamenverweise werden ebenfalls berücksichtigt. Kurze Modulnamen
in gewöhnlichen Kommentaren gelten nicht als Import.

## Aufrufe

- `run_tests.bat plan`: zeigt Auswahl und Grund, startet keine Tests.
- `run_tests_new.bat`, danach `run_tests_rest.bat`: normaler Ablauf.
- `run_tests.bat plan --base-ref HEAD~1`: Auswahl seit dem letzten Commit ansehen.
- `run_tests_rest.bat --base-ref HEAD~1`: denselben Vergleich ausdrücklich prüfen.
- `run_tests_rest.bat --full`: vollständigen Restumfang ausdrücklich anfordern.
  Dies ist kein automatischer Ersatz für eine unklare Auswahl und benötigt
  einen entsprechenden Benutzerauftrag.

Fehlt eine gespeicherte Basis, wird mit Git `HEAD` verglichen: uncommittete,
neue und gelöschte Dateien zählen. Dafür ist **kein anfänglicher Gesamtlauf**
erforderlich. Bereits committete Änderungen werden mit `--base-ref` gegen
ihren Vorgänger verglichen. Git ist hier eine Änderungsbasis, keine Behauptung,
dass der übrige Stand grün sei.

Nach einer erfolgreichen stabilen Änderungsprüfung speichert der Runner die
Dateihashes unter `.tmp/manual-tests/last-successful-state.json`. Folgende
Aufrufe vergleichen damit unabhängig von zwischenzeitlichen Commits.
Fehlgeschlagene, blockierte, unterbrochene und reine Fehlernachprüfungen
verschieben diese Basis nicht. Ein grüner new-Lauf allein ebenfalls nicht.
Die bestehende Basis erfasst Quell-/Test-/Tooldateien, Startskripte,
Projekt-Rootkonfiguration, Requirements und Eingabebestände unter artifacts.
Generierte Berichte und Bytecode zählen nicht. Die Liste neuer Tests wird beim
Basisvergleich normalisiert; Ausschlussänderungen bleiben testrelevant.

## Schutz vor überraschenden Gesamtläufen

- Keine automatische Vollauswahl mehr: fehlende/beschädigte Zuordnung,
  Syntaxfehler, veränderte Testumgebung oder nicht zuordenbarer Quellcode
  führen zu `selection_blocked` und Exitcode 2; es startet kein Worker.
- Eine fehlende Hashbasis nutzt den beschriebenen Git-Vergleich. Ohne beides
  bleibt die Auswahl gesperrt.
- Gemeinsame Testkonfiguration wie conftest/Requirements wird nicht heimlich
  durch die gesamte Suite geprüft. Ihr Umfang muss ausdrücklich gewählt werden.
- Mehr als 25 betroffene Module sperren die automatische Ausführung ebenfalls.
  Die Grenze steht als `MAX_AUTOMATIC_MODULES` in `tools/test_impact.py`.
- Fünf Minuten pro Test, die gemeinsame Laufsperre und new-vor-rest bleiben.
  Bestehende Tests, auch angepasste, gehören zu rest.

Berichte nennen den Auswahlgrund, Vergleichsbezug, Umfang und eine ausdrückliche
Vollanforderung (`full_requested`). Ein grüner Änderungsbericht gibt nur diese
Auswahl frei; er ersetzt keine Gesamtfreigabe oder Genehmigung für main.

Die Zuordnung ist statisch und arbeitet auf **Modulebene**, nicht anhand eines
beobachteten Aufrufprofils jeder einzelnen Testfunktion. Dadurch können innerhalb
eines betroffenen Testmoduls zusätzliche Fälle laufen. Vollständig berechnete
Importnamen, Plugins oder implizite Laufzeitkopplungen lassen sich nicht allgemein
beweisen. Für solche Stellen müssen erkennbare Referenzen beziehungsweise
Zuordnungsregeln ergänzt werden. Unzugeordnete geänderte Quellen werden gesperrt.

## Prüfung dieser Änderung

Sechs neue Regressionen und 63 bestehende Fälle aus genau drei betroffenen
Runner-/Auswahlmodulen sind bestanden. Keine Bildkampagne, kein Gesamtlauf.
Der gemeinsame Restlauf eines anderen Chats wurde nicht verwendet oder verändert;
verifiziert wurde in einer kleinen festen Quell-/Testkopie ohne Bildarchiv.
Die zwei beim Umbau gefundenen Fehler (fehlende Mengensperre und ungesicherte
Leerauswahl) wurden behoben; die anschliessenden echten Nachprüfungen sind grün.

[Maschinenlesbare Nachweise](../artifacts/test-evidence/affected-tests-2026-12-31/verification.json).
