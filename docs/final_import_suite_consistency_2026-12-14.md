> Nachtrag: Die hier dokumentierte lokale Ausweichregel wurde in der Folgeaufgabe durch eine Zweiphasenzuordnung ersetzt. Aktuell gilt [die Teilkennungs-Prüfung](partial_id_mixed_import_and_empty_plan_2026-12-14.md).

# Abschliessender gemeinsamer Abgleich der Import-Gegenfälle

Branch `codex/final-import-suite-consistency`, Änderungen uncommittet.
Keine Tests, Konvertierungen, Mutationstests oder pytest-Sammlung gestartet.
Keine Produktions- oder Testfunktion geändert; keine neuen Fälle angelegt.

## Ergebnis des Konsistenzabgleichs

Zwischen den acht Gegenfällen, der Zwölfermatrix, der 72er-Matrix und den
gezielten Duplikats-/Projektionsfällen wurden keine widersprüchlichen
Sollwerte gefunden. Sie prüfen unterschiedliche Eingaben unter derselben
Regel: passende, global eindeutige Kennungen sind lokale Zuordnungshilfen;
Form-/Text-/Diagonalbedingungen bleiben vorrangig. Ohne passende eindeutige
Kennung wählt der Import einen noch verfügbaren passenden Kandidaten.
Die Rückgabe folgt der Reihenfolge des übergebenen Programms.

Das bedeutet keine globale optimale Identitätsrekonstruktion. Ein früherer
Fallback kann eine Figur verbrauchen, deren Kennung zu einer späteren
Deklaration passt. Die konkreten Duplikatsfälle prüfen bewusst diese bisherige
Ausweichregel, nicht eine zusätzliche Reservierungsregel für spätere Objekte.
Eine solche Regel darf nicht unbemerkt als neue Erwartung eingeführt werden.

## Scheinbare Unterschiede, die keine Widersprüche sind

- Ein Zwei-Stopp-Duplikatsfall verwendet Rot FF→AA und erwartet deshalb den
  Endwert 170/255 im Verlaufsmodus 1.
- Die Zwölfermatrix und die eindeutigen Gegenfälle verwenden Rot FF→55 und
  erwarten den Endwert 85/255 im Verlaufsmodus 1.
- Der projizierte Drei-Stopp-Verlauf FF→AA→55 erwartet in allen betroffenen
  Dateien den konstanten Mittelwert 170/255 und Modus 0.5.
- Blaue Zwei-Stopp-Verläufe CC→00 bleiben mit Endfarben 204/255→0 erhalten;
  CC→66→00 ergibt bei ausdrücklicher Projektion den konstanten Wert 102/255.
- `project=True` erlaubt eine Projektion, erzwingt aber keine Einebnung eines
  bereits unterstützten Zwei-Stopp-Verlaufs.
- Die acht Gegenfälle ändern Programmreihenfolge und Kennungszuordnung, die
  72er-Matrix zusätzlich Zeichenreihenfolge und Positionen. Gemeinsam lösen sie
  die früheren festen Kopplungen von Farbe, x-Position und Objekt 0 auf.

## Gemeinsame Abdeckung der benannten Fehlerbilder

| Fehlerbild | Komplementärer Schutz |
| --- | --- |
| Alle Kennungen werden ignoriert | Positive Fälle mit eindeutigen Kennungen und anderer Zeichenreihenfolge. |
| Doppelte Kennungen werden nach Verbrauch eines Kandidaten eindeutig | Drei-Figuren-Gegenfall. |
| Zählung erst nach privater Farbverlaufsaufbereitung | Doppelte Kennung an Farbstopp und Figur, normaler sowie projizierter Ausgang. |
| Feste Farbzuordnung oder Ignorieren der Programmreihenfolge | Acht Gegenfälle mit unabhängiger Kennungs- und Programmvariation. |
| Farbe/Geometrie werden getrennt falsch umgeordnet | Unterschiedliche Farben, y-Werte, Durchmesser und gemeinsame Zeilenasserts. |
| Unzulässige geometrische Sortierung | Unabhängig variierte Zeichenreihenfolge und Positionsspiegelung. |
| Alle Verläufe werden pauschal eingeebnet oder nie projiziert | Unterstützte, nicht unterstützte und gemischte Verlaufs-Paare mit beiden Optionen. |
| Fehlerhafte Ablehnung wird als Identitätsprüfung ausgegeben | Erfolgreiche Zuordnungsfälle und reine Ablehnungsfälle sind ausdrücklich getrennt beschrieben. |

## Verbleibende Abdeckungsgrenzen

Die benannten Fehlerbilder könnten statisch hergeleitet nicht die gesamte
kombinierte Gruppe bestehen. Einzelne Fälle dürfen dabei trotzdem bestehen.
Eine beliebige falsche Implementierung kann durch eine endliche Testmenge
nicht ausgeschlossen werden.

Diese Matrizen konzentrieren sich auf native Kreise mit einfachen deckenden
linearen Verläufen. Sie belegen insbesondere keine vollständige Zuordnung bei
beliebig teilweise vorhandenen Kennungen, keine globale Lösung konkurrierender
Geometriebedingungen und keine erschöpfende Kombination von Texten, Diagonalen,
Transformationen, Masken, Transparenz oder komplexer Verlaufsvererbung. Einzelne
bestehende Tests anderer Module prüfen Teile davon; die Importmatrizen dürfen
nicht als allgemeiner Nachweis dieser Fähigkeiten bezeichnet werden.

Die Weiterleitungstests beweisen als vorbereitete Vertragsprüfungen nur den
gewählten Einstieg. Sie ersetzen weder den echten Fitter noch die
Bildqualitätsprüfung für AC0301 oder andere Formen.

## Offener Prüfstand

Acht relevante Testmodule wurden statisch gelesen und per AST geparst;
`git diff --check` ist sauber. Keine Anwendungsmodule importiert oder Tests
ausgeführt. Testhistorie, Sperren und Benutzerprozesse bleiben unverändert.
Stufe `new` bleibt leer, weil diese reine Abschlussprüfung keine neuen Fälle
anlegt. Alle bisher vorbereiteten Fälle und ihre tatsächliche Laufzeitwirksamkeit
bleiben zur Benutzerprüfung in `rest` ausstehend.
