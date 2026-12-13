# Neue Tests getrennt von bisherigen Tests

`run_tests_new.bat` startet ausschliesslich die neu hinzugefügten Prüfungen in `tools/manual_test_plan.json`. Die bisherige breite Auswahl bestehender Module wurde entfernt. Der aktuelle Plan enthält vier neue Testmodule und sechs neue Testfunktionen in bestehenden Modulen; die Ermittlung erfolgte statisch gegenüber HEAD, ohne pytest-Collection oder Testausführung.

`run_tests_rest.bat` startet alle übrigen regulären Tests, einschliesslich bestehender angepasster oder direkt betroffener Fälle. Bereits unter `new` ausgewählte Fälle werden dabei ausgeschlossen. `run_test_rest.bat` ist ein Alias auf denselben Aufruf. Die vorhandene Sperre bis zum grünen new-Lauf bei gleichem Quellstand bleibt erhalten. Bestehende explizite Plan-B-/Archiv-/Timeout-Ausschlüsse bleiben unverändert.

Die beiden Starter setzen ihre Stufe nach übergebenen Argumenten, sodass ein zusätzliches Stufenargument sie nicht versehentlich umschaltet. Hilfetext und lokale Arbeitsregeln beschreiben die strikte Trennung. Bei künftigen Aufgaben wird die new-Liste aktualisiert; bei gemischten Modulen werden nur neue Funktionsselektoren eingetragen.

Eine zusätzliche vorbereitete Regression in `tests/detailtests/test_manual_test_runner.py` prüft eine disjunkte und vollständige Aufteilung eines gemischten Moduls einschliesslich parametrisierter Fälle und ähnlich benannter alter Tests. Keine Tests gestartet. AST-/JSON-Syntax und Selektornamen wurden statisch geprüft. Offen: `run_tests_new.bat`, danach bei Grün `run_tests_rest.bat` oder `run_test_rest.bat`. Änderungen bleiben uncommittet.
