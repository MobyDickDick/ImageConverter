# Kritische Prüfung der Zwölfermatrix auf falsch positive Ergebnisse

Branch `codex/review-matrix-false-positives`, Änderungen uncommittet.
Keine Tests, Mutationstests, Konvertierungen oder pytest-Sammlung gestartet.

## Tatsächliche Grenzen der bisherigen Matrix

Die zwölf Fälle sind nicht zwölf unabhängige Beweise für die Kennungszählung.
Drei Fälle erwarten lediglich die Ablehnung eines Drei-Stopp-Verlaufs ohne
Projektion; diese können auch mit kaputter Kennungszuordnung bestehen.
Die akzeptierten Fälle prüfen einige wichtige Gegenbeispiele, haben aber
identische Farbwerte für beide Figuren und identische y-Koordinaten/Radien.
Eine falsche Farbzuordnung oder ein vertauschter Verlaufsverweis bleibt damit
unsichtbar. Die feste Kopplung von `circle_0` an die kleinere x-Koordinate kann
auch eine falsche geometrische Sortierheuristik verdecken.

## Ergänzte, vorbereitete Gegenfälle

Die neue Datei `tests/test_identity_import_distinct_objects.py` enthält eine
orthogonale Ergänzung mit 72 Parameterkombinationen:

- eindeutige, doppelte oder fehlende Kennungen;
- beide Zeichenreihenfolgen;
- normale oder horizontal gespiegelte Positionen bei unveränderten Kennungen;
- zwei unterstützte Verläufe oder je ein Zwei-/Drei-Stopp-Verlauf in beiden
  Zuordnungen zu den Figuren;
- mit und ohne Projektion.

Die Figuren haben verschiedene x-/y-Koordinaten, Radien, rote bzw. blaue
Farbwerte und horizontale bzw. vertikale Verlaufsrichtungen. Die Erwartung
prüft diese Eigenschaften gemeinsam pro Parameterzeile. Die Mittelwertfarben
sind unabhängig vorgegeben: Rot 170/255, Blau 102/255. Ein unterstützter Verlauf
behält seine beiden Endfarben, Richtung und Füllmodus 1; nur ein ausdrücklich
projizierter Drei-Stopp-Verlauf erhält konstante Farbe und Füllmodus 0.5.

48 Fälle prüfen einen erfolgreichen Import mit korrekter Zuordnung. Die anderen
24 prüfen bewusst nur die erforderliche Ablehnung ohne Projektion. Diese
Ablehnungsfälle werden nicht als Nachweis der Kennungszuordnung ausgegeben.

## Statisch nachvollzogene Fehler, die dadurch sichtbar werden

| Fehler | Warum die Ergänzung fehlschlagen würde |
| --- | --- |
| Beide Figuren übernehmen denselben oder den falschen Verlauf | Rot-/Blauwerte und Richtungen unterscheiden sich; Erwartungen gelten pro Figur. |
| Nur x wird richtig sortiert, die übrigen Felder werden vertauscht | y, Durchmesser, Farben und Füllmodi müssen in derselben Zeile zum Objekt passen. |
| Bei eindeutigen Kennungen wird stets nach x sortiert | Die Spiegelung kehrt die x-Reihenfolge um, nicht die Deklarationsidentität. |
| Bei fehlenden/doppelten Kennungen wird stets geometrisch sortiert | Die erwartete neutrale Zuordnung folgt der Zeichenreihenfolge, die unabhängig variiert wird. |
| Projektion wird fälschlich auf beide Figuren angewendet oder nur eine übernommen | Gemischte Zwei-/Drei-Stopp-Fälle verlangen unterschiedliche Füllmodi und Farben im selben Import. |
| Alle Kennungspräferenzen werden entfernt | Die eindeutigen Fälle verlangen bei umgekehrter Zeichenreihenfolge weiterhin die Deklarationsidentität. |
| Kennungen werden nach dem Entfernen der Stoppkennung gezählt | Die Doppelkennungsfälle ohne umgekehrte Zeichenreihenfolge verlangen die neutrale Zuordnung statt der scheinbaren Identität. |

Eine endliche Testmenge schliesst nicht jede denkbare falsche Implementierung
aus. Insbesondere kann ein einzelner Fall trotz eines Fehlers bestehen. Die
Aussage gilt für die benannten Fehlerbilder und die komplementären Erwartungen,
nicht als allgemeiner Beweis der Korrektheit.

## Prüfstand

Keine weitere Produktionscodeänderung aus dieser Durchsicht. Die bisherige
Zwölfermatrix bleibt in `rest`; nur die neu hinzugefügte Datei steht aktuell in
`new`. AST-Syntaxprüfung aller geänderten/neuen Python-Dateien und
`git diff --check` sind sauber. Die Laufzeitwirksamkeit wurde nicht geprüft.
Testhistorie, Benutzerprozesse und SVG-Artefakte wurden nicht verändert.
