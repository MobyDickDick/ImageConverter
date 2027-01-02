# Änderungsbezogene Testauswahl

`run_tests_new.bat` prüft nur die neu angelegten Fälle des aktuellen Plans.
Nach Grün prüft `run_tests_rest.bat` standardmässig nur betroffene bestehende
**Testfunktionen**. Die Auswahl verfolgt direkte und transitive Abhängigkeiten
zwischen `src`, `tools` und `tests`: lokale/importierte Funktionen, Testhelfer,
Fixtures und absolute/relative Imports sowie literale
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

Die Zuordnung ist statisch und liefert Selektoren wie
`tests/test_mix.py::TestGroup::test_used`. Unabhängige Funktionen im selben
Testmodul werden nicht mehr automatisch ausgeführt. Der vorhandene Worker
bekommt diese Selektoren über seine Include-Auswahl; parametrische Varianten
der ausgewählten Funktion bleiben erhalten. `plan` und `selected_test_functions`
im Ergebnisbericht zeigen die konkrete Auswahl.

Abhängigkeiten laufen über Testhelfer, Quellfunktionen, Fixtureargumente,
`usefixtures`, lokale/übergeordnete/importierte Fixtures und autouse-Fixtures.
Erkennbare pytest-Hooks und Setup-/Teardown-Methoden werden berücksichtigt.
Der AST-Vergleich markiert die tatsächlich geänderten Funktionen, Methoden und
Konstanten; Aufrufer werden transitiv rückwärts verfolgt. Auch geänderte
Test-Assertions werden auf ihre jeweilige Funktion eingegrenzt. Ohne genaue
Vorher-Definitionen bleibt die Auswahl konservativ. Die erfolgreiche Hashbasis
speichert zusätzlich die Definitionssignaturen.

Für konkrete API-kompatible Änderungen kann `rest_contracts` einzelne
Vertrags-/Integrationstests zuordnen. Jede geänderte Definition benötigt einen
erreichbaren Test und exakt passende Vorher-/Nachher-Signaturen. Weitere Änderungen
machen den Vertrag ungültig; die Modulgrenze wird dadurch nicht aufgehoben.
Unabhängig geänderte Fixtures, Helfer und Setup-Abhängigkeiten behalten die
automatische Zuordnung. Siehe die [begründeten Prüfgruppen](test_assignment_review_2027-01-01.md).

Vollständig berechnete Importnamen, dynamisch erzeugte Tests und implizite
Laufzeitkopplungen lassen sich statisch nicht allgemein beweisen. Für solche
Stellen müssen erkennbare Referenzen beziehungsweise Zuordnungsregeln ergänzt
werden. Gibt es für eine geänderte Datei keine Testfunktionszuordnung, wird
nicht einfach auf Modul- oder Gesamtläufe zurückgefallen. Die 25-Modul-Bremse
bleibt zusätzlich wirksam, auch wenn pro Modul einzelne Funktionen gewählt sind.

## Prüfung der Funktionsauswahl (31.12.2026)

Zwölf neue Fälle prüfen unter anderem gemischte Module, transitive Testhelfer,
Fixtures, autouse, pytest-Hooks, Klassen-Setup und parametrisierte Selektoren.
Ein echter Worker startet ausschliesslich zwei Parameterfälle der ausgewählten
Funktion; der absichtlich fehlschlagende Nachbartest wird nicht ausgeführt.
Bestehende Nachprüfungen beschränken sich auf die von der neuen Analyse selbst
zugeordneten Funktionen in drei Runner-/Auswahlmodulen. Kein Gesamtlauf.

Die Prüfung nutzt eine feste kleine Quell-/Testkopie ohne Bildarchiv. Der bereits
laufende gemeinsame Restlauf wurde weder verändert noch als Nachweis verwendet.

[Nachweise der Funktionsauswahl](../artifacts/test-evidence/function-tests-2026-12-31/verification.json).
[Vorherige Modulprüfung](../artifacts/test-evidence/affected-tests-2026-12-31/verification.json).

Ergebnis: **12 neue und 44 bestehende Fälle bestanden**. Von den 63 vorhandenen
Fällen der drei nachgeprüften Runner-/Auswahlmodule wurden 19 nicht zugeordnete
Fälle ausgelassen. Source-Hashes und unveränderte Fingerprints binden die
Nachweise an den übernommenen Stand.
