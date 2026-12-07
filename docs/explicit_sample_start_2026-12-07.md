# Ausdrücklich geladene Sample-SVG als Startpunkt

Branch: `codex/honor-explicit-sample-start`.

Die GUI übergab beim Konvertieren den Zustand von „Aktuelles SVG als
Ausgangspunkt verwenden“. `Jobs.start` übernahm `false` auch bei einer bewusst
geladenen Vorlage. Damit wurden sowohl die Sample-Anpassung als auch deren
Suchstart deaktiviert. Die angezeigte Meldung beschrieb diesen Zustand korrekt,
obwohl die ausdrückliche Dateiauswahl die Verwendung der Vorlage nahelegt.

Eine geladene Vorlage wird jetzt mit `sample_explicit` als bewusste Auswahl
gespeichert. Diese Auswahl hat beim Start und im Worker Vorrang vor der
automatischen Wiederverwendungseinstellung. Sie bleibt beim erneuten Start eines
abgeschlossenen Auftrags erhalten. Vorhandene Aufträge mit noch ausstehender
Vorlage oder Herkunft „Geladene Vorlage“ werden ebenfalls berücksichtigt.

Die GUI zeigt die Vorlage als berücksichtigt an und hält die zugehörige
Startoption aktiv. „Entfernen“ hebt die Auswahl auf. Automatisch gefundene
Projekt- und Historien-SVGs bleiben unabhängig davon abwählbar. Deren Herkunft
wird beim erneuten Sammeln der Startpunkte erhalten, damit sie nicht versehentlich
zu ausdrücklich geladenen Vorlagen werden.

Die vorbereiteten Prüfungen decken gespeicherte ausgeschaltete Einstellungen,
erneute Aufträge, ältere Metadaten, Entfernung und automatische SVGs ab. Die
Worker-Zeugen prüfen sowohl den Sample-Befehl als auch die Übergabe im
Startmanifest an die allgemeine Suche. Dateinamen und einzelne Symbolformen
steuern keine dieser Entscheidungen. Die vorhandenen Qualitäts- und
Beschreibungsprüfungen bleiben erforderlich.

`tests/test_current_svg_reuse.py` und der Python-Starter für
`tests/gui_app.test.cjs` sind in der manuellen Stufe `new` ergänzt. Beide
Testdateien sind bereits im vorhandenen GitHub-Workflow enthalten.

Es wurden keine Tests, Testkonvertierungen oder CI-Läufe gestartet. Die
Änderungen werden statisch geprüft und bleiben uncommittet. Die vorhandenen
benutzerseitigen Dateien `artifacts/samples/SE0082.svg` und
`artifacts/converted_images/converted_svgs/SE0082.svg` werden nicht bearbeitet.
Die Abnahme der neuen Änderung steht aus. Zum Verwenden der Änderung muss der
laufende Webserver neu gestartet und die Browserseite neu geladen werden.
