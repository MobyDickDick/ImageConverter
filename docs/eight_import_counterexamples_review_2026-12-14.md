# Reine Gegenprüfung der acht neuen Importfälle

Branch `codex/audit-eight-import-counterexamples`, Änderungen uncommittet.
Kein Produktionscode und keine Testfunktion geändert; keine weiteren Fälle angelegt.
Keine Tests, Mutationstests, Konvertierungen oder pytest-Sammlung gestartet.

## Sollwerte

Die Quelldatei zeichnet stets Rot vor Blau. Die Schleife im Test tauscht nur
Kennungen; Farben und Geometrie bleiben unverändert. Nach Abschluss der Schleife
sind die beiden Figurenkennungen in allen Fällen eindeutig. Die Figurzuordnung
und die gewünschte Zeilenreihenfolge werden getrennt festgelegt.

| Farb-Kennungs-Zuordnung | Reihenfolge im Programm | Figurenreihenfolge der Rückgabe |
| --- | --- | --- |
| normal: Blau=0, Rot=1 | 0,1 | Blau,Rot |
| normal: Blau=0, Rot=1 | 1,0 | Rot,Blau |
| vertauscht: Rot=0, Blau=1 | 0,1 | Rot,Blau |
| vertauscht: Rot=0, Blau=1 | 1,0 | Blau,Rot |

Jede Zeile wird für zwei und drei Farbstopps geprüft, insgesamt acht Fälle.

Rot hat Mittelpunkt (0.7,0.3) und Durchmesser (0.18,0.18), Blau (0.2,0.6)
und (0.08,0.08). Für zwei Stopps bleiben Rotwerte 255→85 und Blauwerte 204→0,
auf 0..1 normiert, mit Modus 1 erhalten. Bei drei Stopps sind die ausdrücklich
vorgegebenen Mittelwerte Rot 170/255 und Blau 102/255 richtig; Start- und Endfarbe
sind dann gleich und der Modus ist 0.5. Die Erwartungen werden nicht aus der
Rückgabe des zu prüfenden Importers abgeleitet.

## Welche Fehler würden die Assertions verletzen?

- Eine feste, von den SVG-Kennungen unabhängige Farbzuordnung Blau=0/Rot=1
  verletzt die vier Fälle mit vertauschter Farb-Kennungs-Zuordnung, auch wenn
  die Programmreihenfolge ansonsten berücksichtigt wird.
- Eine nach Kennung 0,1 sortierte Rückgabe verletzt die vier Fälle mit
  Programmreihenfolge 1,0, auch wenn die Figuren richtig identifiziert werden.
- Eine stets physisch blaue Figur an erster Stelle verletzt die vier Fälle,
  die Rot zuerst verlangen. Das ist ein anderes Fehlerbild als Blau=Objekt 0.
- Eine stets der Quelle folgende Rückgabe Rot,Blau verletzt die vier Fälle,
  die Blau zuerst verlangen.
- Werden ausschliesslich Farben zwischen korrekt platzierten Figuren vertauscht,
  scheitern die Farbasserts in allen acht Fällen. Rot und Blau sind auch nach
  Projektion verschieden und liegen nicht innerhalb der numerischen Toleranz.
- Eine falsche ganze Figur kann nicht durch passende Farbe verdeckt werden:
  x/y und Durchmesser werden in derselben Zeile kontrolliert.

Einzelne Fälle dürfen bei einer falschen Implementierung bestehen. Entscheidend
ist die Kombination aller acht gegensätzlichen Anforderungen. Auch diese Menge
ist kein Beweis gegen jede denkbare falsche oder speziell auf Testdaten
zugeschnittene Implementierung.

## Abgrenzung und Prüfstand

Die acht Fälle prüfen gezielt Zuordnung und Rückgabereihenfolge. Sie ersetzen
nicht die vorhandenen Fälle zu doppelten/fehlenden Kennungen, Ablehnung ohne
Projektion, gemischten Verlaufsarten, Verlaufsrichtungen oder zur tatsächlichen
Bildqualität. Insbesondere wird hier immer mit `project=True` importiert;
Zwei-Stopp-Verläufe nehmen dabei den normalen Importweg, Drei-Stopp-Verläufe
den frühen Projektionsausgang. Andere Projektionsoptionen bleiben in den
bestehenden Matrizen abgedeckt.

Die AST-Syntaxprüfung und `git diff --check` sind sauber. Die Tests wurden nicht
importiert oder ausgeführt. Keine Testhistorie oder Benutzerprozesse verändert.
Da diese reine Folgeprüfung keine neuen Tests hinzufügt, ist Stufe `new` im
manuellen Plan leer; die vorhandenen acht Fälle bleiben, wie alle vorherigen,
unbestätigt in `rest`. Die tatsächliche Fehlererkennung bleibt bis zur
Benutzers Testausführung offen.
