# Gezielte Nachprüfung von Rückimport, Weiterleitung und Testwirksamkeit

Branch `codex/verify-import-dispatch-coverage`; Änderungen uncommittet.
Keine Tests, Testkonvertierungen, Benchmarks, CI-Läufe oder pytest-Sammlung
wurden gestartet. Auch die unten beschriebenen Gegenfälle wurden nur anhand
der Quellpfade nachvollzogen, nicht ausgeführt.

## Rückimport

Der bestehende Test in `test_review_coverage_and_lock.py` ist für den ursprünglichen
Fehler wirksam: Das SVG enthält nach Umordnung erst `circle_1` bei x=75, dann
`circle_0` bei x=25. Ohne die Kennungszuordnung würde der Import in der
Programmreihenfolge x=[75,25] liefern; die Erwartung x=[25,75] scheitert.
Die getrennte Prüfung der Füllungsmodi verhindert, dass lediglich die Positionen
richtig erscheinen, während gefüllt/ungefüllt vertauscht werden.

Eine neue Lücke war noch vorhanden: Eindeutigkeit wurde nur in der jeweils
verbleibenden Kandidatenliste geprüft. Wenn ein früherer Import eine von zwei
Figuren mit derselben Kennung verbrauchte, erschien die Kennung danach fälschlich
eindeutig. Jetzt zählt der Import Kennungen einmal im gesamten SVG-Dokument.
Eine mehrfach vorkommende Kennung wird nie als Zuordnungshilfe verwendet.

Der neue Gegenfall hat drei Kreise in Reihenfolge x=[70,20,40]; erster und
letzter tragen beide `circle_1`. Ohne die neue globale Prüfung würde die
zweite Deklaration nach Verbrauch des ersten Kreises fälschlich x=40 wählen:
Ergebnis [70,40,20]. Erwartet ist die neutrale Reihenfolge [70,20,40].

Weitere vorbereitete Gegenfälle prüfen fehlende Kennungen, falsche Kennungen
an verschiedenen Grundformen und den frühen Rückgabepfad bei projektierten,
im Parametermodell nicht direkt darstellbaren Drei-Stopp-Verläufen. Dieser
Pfad muss die Kennung ebenfalls behalten. Ohne Projektion bleibt ein solcher
Verlauf unverändert nicht importierbar. IDs überschreiben keine Form-, Text-
oder Diagonalbedingungen und sind weiterhin kein Geometrienachweis.

## Weiterleitung

Der grüne Katalogfall wird bereits über den tatsächlichen Runtime-Einstieg
geprüft. Die ModelSelection ist ersetzt und kontrolliert den ersten angebotenen
nativen Fitter. Eine falsche allgemeine Suche darf den Test nicht einfach
anderweitig erfolgreich beenden.

Der bestehende Fall wurde zusätzlich isoliert: Übernommene Suchportfolios und
Sessions werden im Test ausgeschaltet; bereits Rasterinitialisierung und
Rasterhypothesen sind verboten. Damit kann ein falscher Weg nicht erst echte
Rasteranalyse betreiben, bevor der Populations-Spy fehlschlägt.

Neu ist der positive Gegenfall für AC0301_1M_sia: Der Runtime-Einstieg muss die
allgemeine Suche erreichen, mit einem Programm aus genau Kreis und Dreieck und
explizitem Randkontakt. Die Initialisierung liefert feste Testparameter, die
Populationsfunktion beendet mit einer eindeutigen Prüfexception; native
Modellauswahl, Rasterhypothesen, Renderer und Pixelbewertung sind gesperrt.
Wenn die allgemeine Weiterleitung versehentlich wegfällt, schlägt dieser Test
am verbotenen nativen Weg fehl. Ein lediglich immer `None` liefernder
Weiterleitungshelfer kann also nicht beide Fälle bestehen.

## Dateien und Prüfstand

Neue Fälle nur in `tests/test_import_dispatch_guards.py`; nur diese neue Datei
steht für diese Aufgabe in Stufe `new`. Der verstärkte bestehende grüne
Runtime-Fall bleibt in `rest`, ebenso die bisherigen positiven Rückimportfälle.
Beide Stufen sind nötig, um die komplementären Eigenschaften zusammen zu prüfen.

AST-Syntaxprüfung aller geänderten/neuen Python-Dateien und `git diff --check`
sind sauber. Es wurden keine Anwendungsmodule für die Prüfung importiert.
Die Testhistorie und laufende Benutzerprozesse wurden nicht verändert.

Die Tests haben damit nachvollziehbare Fehlerauslöser und dürfen die
beschriebenen Fehler nicht durch einen beliebigen anderen erfolgreichen
Rückgabepfad verdecken. Ihre tatsächliche Ausführung und der Konvertierungserfolg
bleiben ausdrücklich unbestätigt.
