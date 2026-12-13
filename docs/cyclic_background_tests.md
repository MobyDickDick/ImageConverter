# Zyklische Hintergrundtests

`startWebServer.cmd` startet weiterhin einen einzelnen Hintergrunddienst.
Nach grüner Stufe `new` für den aktuellen Quellstand führt dieser die
zugelassenen Resttests wiederholt aus. Vor jeder Runde wird das Gate erneut
geprüft. Ein manueller Restlauf und der Hintergrundlauf teilen eine Sperre.

Die Reihenfolge wird global über alle ausgewählten Module gebildet:
zuerst Testfälle ohne protokollierten Versuch, danach nach aufsteigendem
Abschlusszeitpunkt. Parametrisierte Fälle werden einzeln geführt.
Nach jeder Runde beginnt eine neue Runde. Beim Serverende wird auch der
Testprozess mit seinen Unterprozessen beendet. Nach Neustart haben bislang
unbearbeitete Fälle weiterhin Vorrang.

`.tmp/manual-tests/cycle-history.json` speichert je Testfall das letzte
Ergebnis, den Abschlusszeitpunkt, die Versuchszahl und einen offenen Fehler.
Auch künftig manuell gestartete neue und Resttests aktualisieren den Verlauf.
Vor Einführung dieses Verlaufs abgeschlossene Läufe werden nicht nachträglich
importiert. Die Datei muss erhalten bleiben, damit die Reihenfolge Neustarts
überdauert. Noch nicht gestartete Fälle bleiben vorrangig; fehlgeschlagene und
blockierte Versuche werden regulär weiterrotiert. Das vorhandene Budget von
fünf Minuten inklusive Setup/Teardown bleibt bestehen.

Auf `/catalog` zeigt „Hintergrundtests“ den Dienststatus sowie kopierbare
Testnamen, Fehlerdetails, Zeitpunkte und Logpfade. Die Anzeige wird mit der
Katalogseite aktualisiert. Fehler bleiben auch über Neustarts und spätere
Skips erhalten, bis der betroffene Fall erfolgreich ist. Die Daten werden
als Text angezeigt. `/api/tests/background` liefert ausschliesslich Status;
ein Seitenaufruf startet keine Tests.

Vorbereitet, aber nicht ausgeführt: neue Unit-Tests für globale Reihenfolge,
Rotation nach Fehlern, nicht gestartete Fälle, persistente Fehler samt Skips,
erfolgreiche Wiederholung sowie fehlende/beschädigte Statusdateien.
Offen: `run_tests_new.bat`, danach bei Grün `run_tests_rest.bat` und die
manuelle Sichtprüfung der Webseite beim nächsten regulären Serverstart.
Keine Tests, Testkonvertierungen, Benchmarks oder CI-Läufe durch den Agenten
gestartet. Änderungen bleiben uncommittet.
