# Manueller Testablauf in zwei Stufen

Die Anweisung vom 6. Dezember ersetzt für die Agentenarbeit die frühere
CI-Ausführungspflicht: Tests nur vorbereiten, keine Tests oder Benchmarks
starten, keine CI auslösen und nicht auf Testergebnisse warten. Der Benutzer
führt die Tests und anschliessend den finalen Commit selbst aus.

## Bedienung unter Windows

Im Projektordner:

```bat
run_tests.bat new
run_tests.bat rest
```

Mit optionalem Abschlussbericht und offen bleibendem Fenster:

```bat
run_tests.bat new --report
run_tests.bat rest --report
```

`--report` zeigt nach jeder ausgeführten Stufe Status, Zähler, Fehler,
übersprungene Tests samt Gründen und Logpfade. Danach wartet die Batchdatei
auf Tastendruck. Der ursprüngliche Exitcode bleibt erhalten, auch nach einem
Fehler. Die Fensterstarter `run_tests_new.bat` und `run_tests_rest.bat` verwenden
diese Option bereits. `rest` bleibt an die grüne erste Stufe gebunden.

Ohne Argument wird nur `new` gestartet. `rest` benötigt eine abgeschlossene
grüne erste Stufe beim gleichen Stand von Quellcode, Tests, Testplan, Interpreter
und installierten Entwicklungspaketen. Bei Änderungen muss `new` erneut laufen.
`run_tests.bat all` verbindet beide Stufen und startet die zweite nur bei Erfolg
der ersten. `completion` ist ein Kompatibilitätsname für diesen zweistufigen
Ablauf. `run_tests.bat plan` zeigt nur die Auswahl.

Abhängigkeiten werden nicht bei jedem Start neu installiert. Falls nötig,
bereitet der Benutzer sie einmalig mit `run_tests.bat --install new` vor.
Dabei gibt es kein automatisches pip-Upgrade. Bei vorhandener `.venv` benötigen
die regulären Teststarts keinen Installationsschritt und keinen Netzwerkzugriff
des Teststarters. Einzelne bestehende Tests können eigene externe Voraussetzungen
haben; deren Fehler werden protokolliert.

## Auswahl und Protokolle

`tools/manual_test_plan.json` benennt die neuen und direkt betroffenen Tests.
Für diese Änderung sind dies der manuelle Starter, Beschreibungs-/Relations- und
Registrierungsverträge, die bestehenden Griff-/Vorlagengegenproben sowie die
Exploratory-AP1/AP2-Prüfungen einschliesslich des behobenen Adapterbruchs.
Bei zukünftigen Arbeiten wird diese Liste angepasst.
Der anschliessende [Ausbau der allgemeinen Geometriebedingungen](general_scene_constraints_2026-12-06.md)
ergänzt seine Prüfungen ebenfalls in dieser ersten Stufe; auch diese sind nur
vorbereitet und werden vom Benutzer ausgeführt.

Die zweite Stufe führt die übrigen Testmodule aus. Bei einzeln ausgewählten
neuen Testfunktionen bleiben die anderen Funktionen desselben Moduls in `rest`;
neue Funktionen werden dort nicht doppelt ausgeführt.

Ausgeschlossen und im Plan sichtbar sind Dateien mit `plan_b`, `workbench` oder
`timeout` im Namen sowie entsprechend benannte Plan-B-/Workbench-Testfunktionen.
Es werden keine erweiterten Profile, eigenständigen Varianten-/Katalogbenchmarks
oder Archiv-Aktualisierungen angehängt. Vorhandene Heavy-/Archiv-Opt-in-Variablen
werden für den manuellen Worker entfernt. Fachliche Prüfungen der Suchzeit und
gemeinsamer Renderbudgets bleiben enthalten; sie sind keine künstlichen
Hänge-/Timeout-Prüfläufe. Grün bezieht sich auf diese offengelegte Auswahl,
nicht auf die ausgeschlossenen Bereiche. Skips und erwartete Fehlschläge stehen
als eigene Zähler im Bericht; eine vollständig übersprungene Stufe wird nicht grün.

Jeder Start bekommt einen eigenen Ordner unter `.tmp/manual-tests/`:

- `failures.txt`: sofort geschriebene Fehler, Testnamen und Tracebacks;
- `results.jsonl`: fortlaufende Ergebnisse, auch vor dem Laufende lesbar;
- `summary.json` und `summary.txt`: Abschlussstatus und Zähler;
- je Modul/Versuch `pytest.log`, `events.jsonl` und bei regulärem Ende `junit.xml`.

`latest-new.json` und `latest-rest.json` verweisen auf den letzten Stand der
jeweiligen Stufe. Für eine Fehlerrückmeldung genügen zunächst `failures.txt` und
`summary.json`; der angegebene `pytest.log` enthält zusätzliche Ausgaben.

Die [Auswertung des anschliessenden manuellen Laufs mit 29 Fehlschlägen](new_test_log_fixes_2026-12-06.md)
nennt die belegten Ursachen und die dafür vorbereiteten Korrekturen. Sie ist
vom unten beschriebenen älteren, unvollständigen Eingabeprotokoll getrennt.

## Einzelne blockierende Tests

Ein eigener überwachter Python-Prozess führt jeweils ein Testmodul aus. Pro
Test gelten fünf Minuten für Setup, Testaufruf und Teardown zusammen. Auch
Sammlung und Sitzungsabschluss können den Ablauf nicht unbegrenzt festhalten.
Die alten kurzen Unix-Signale und `per_test_timeout`-Marker sind in diesem
manuellen Ablauf deaktiviert; eine Überschreitung wird als Fehler erfasst.

Bei Überschreitung wird nur der eigene Worker samt seinen Unterprozessen
beendet (`taskkill /PID … /T /F` unter Windows, eigene Prozessgruppe unter Unix).
Der blockierte Test wird mit `timeout` protokolliert. Noch offene Tests desselben
Moduls werden in einem neuen Worker fortgesetzt, abgeschlossene ausgelassen.
Gemeinsame Fixtures werden beim Wiederanlauf neu aufgebaut. Normale
Assertion-Fehler stoppen weder das Modul noch die folgenden Module. Abbruch
durch den Benutzer beendet dagegen den Lauf und gibt Stufe zwei nicht frei.

## Untersuchung des eingereichten Protokolls

Die Datei enthält Fortschrittszeilen bis ungefähr 59 Prozent, aber weder die
abschliessende Fehlerliste noch Tracebacks. Die sichtbaren `F` sind echte
Fehlermeldungen: sichtbar sind mindestens 49 Fehlschläge in 13 Modulen.
Sie erlauben jedoch nicht für jeden einzelnen Fall eine
Ursachenbestimmung. Der persistente `lastfailed`-Cache enthält zusätzlich ältere
Einträge und wird nicht als Ergebnis dieses konkreten Laufs ausgegeben.

Gesichert aus Protokoll und statischer Codeprüfung:

1. Das bisherige Standardprofil `completion` startete die gesamte Pytest-Suite
   ohne vorgeschaltete Prüfung der neuen Teile und ohne persistente Sofortlogs.
2. Die bestehende Testsicherung verwendete `SIGALRM` und wurde unter Windows
   vollständig übersprungen. Damit konnte ein hängender Test alles nach ihm
   aufhalten. Das ist ein Fehler des Testablaufs, unabhängig von den einzelnen
   fachlichen Assertion-Fehlern.
3. Der Exploratory-Adapter erzeugt für den mathematischen Geometriekern ein
   Programm nur mit `objects`. Die neue Diagonalschleife griff zwingend auf
   `program['relations']` zu. Dadurch erzeugte jede solche Geometrieauswertung
   einen `KeyError`, auch ohne Beziehungen. Die Schleife akzeptiert jetzt ein
   fehlendes Relationsfeld als leere Liste; eine zusätzliche Adaptergegenprobe
   ist vorbereitet. Diese Ursache passt zu den 17 sichtbaren AP2-Fehlern und
   dem fehlgeschlagenen Exploratory-Demo. Die Korrektur wurde nicht ausgeführt.
4. Die pip-Ausgaben melden Überreste einer früheren Installation (`-ip`/`~ip`).
   Im vorliegenden Log enden Installation und anschliessendes Kompilieren
   erfolgreich; daraus lässt sich keine Ursache der späteren Assertion-Fehler
   ableiten. Der neue Starter aktualisiert pip nicht mehr automatisch.

Weitere sichtbare Fehler betreffen unter anderem Kurvenvorschläge, farbige
symmetrische Kreislinien, GUI-Konvertierung, hohle Kreuzfelder, Formgedächtnis
und allgemeine Elementsuche. Deren Ursache bleibt ohne Tracebacks offen.
`rsvg-convert.exe` ist auf diesem Rechner auffindbar; fehlendes librsvg wird
daher nicht pauschal als Erklärung verwendet. Es wurden keine Erwartungen
dieser fachlichen Tests gelockert und keine eingefrorenen Bildbelege verändert.

Alle neuen Tests und der neue Starter sind nur vorbereitet. Weder lokale Tests
noch CI, Testkonvertierungen, Kompilierungsprüfungen oder Benchmarks wurden für
diese Änderung ausgeführt. Es wurde nicht auf frühere CI-Läufe gewartet.
