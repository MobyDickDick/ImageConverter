# Kennungszählung und beide Importwege: gezielte Nachprüfung

Branch `codex/review-identity-import-matrix`, Änderungen uncommittet.
Keine Tests, Konvertierungen, Mutationstests oder pytest-Sammlung gestartet.

## Implementierung

Die Kennungen werden am ursprünglichen XML gezählt, bevor Stile und lokale
Gradientenreferenzen aufbereitet werden. Beide späteren Importzweige benutzen
denselben Zähler. Sowohl der normale Ausgang als auch der frühe Ausgang der
expliziten Verlaufsprojektion registrieren die Figurenkennung. Die Zuordnung
berücksichtigt Eindeutigkeit im gesamten ursprünglichen Dokument.
Bei dieser Durchsicht wurde kein weiterer Implementierungsfehler festgestellt.

## Bisherige Abdeckungslücke

Der zuletzt hinzugefügte Fall war zwar mit `project=False` und `project=True`
parametrisiert, enthielt aber einen unterstützten Zwei-Stopp-Verlauf. Beide
Varianten laufen deshalb durch denselben normalen Importzweig. Das allein
prüft den frühen Ausgang der Projektion nicht. Ein separater Drei-Stopp-Test
bestand bereits, kombinierte diesen Ausgang jedoch nicht mit doppelten
Kennungen vor der privaten Aufbereitung.

## Neue vorbereitete Matrix

`tests/test_identity_import_matrix.py`: 12 Kombinationen aus

- eindeutigen, doppelten und fehlenden Figurenkennungen;
- unterstütztem Zwei-Stopp- bzw. nicht direkt unterstütztem Drei-Stopp-Verlauf;
- `project=False` und `project=True`.

Zwei Stopps werden bei beiden Optionen unverändert als Verlauf importiert.
Drei Stopps müssen ohne Projektion abgelehnt werden. Mit Projektion werden sie
im frühen Ausgang auf die konstante mittlere Farbe reduziert. Geprüft werden
Positionszuordnung, beide Farbwerte und Füllmodus, ohne Renderer aufzurufen.

## Statisch nachvollzogene Gegenfälle

| Falsches Verhalten | Erwarteter Testfehler |
| --- | --- |
| Zählung erst nach Entfernen der Farbstoppkennung | Doppelte Kennung erzwingt unzulässig x=[20,70] statt [70,20], im normalen UND im Projektionsweg. |
| Zuordnung nach Kennungen vollständig entfernt | Eindeutige Kennungen liefern x=[70,20] statt [20,70]. |
| Kennung fehlt am frühen Projektionsausgang | Eindeutiger Drei-Stopp-Fall mit Projektion liefert ebenfalls die falsche Reihenfolge. |
| Unterstützte Verläufe werden bei `project=True` unnötig eingeebnet | Zwei-Stopp-Fall verletzt Farb-/Füllmodus-Erwartung. |
| Drei-Stopp-Verlauf ohne Projektion wird angenommen | Erwartetes `None` fehlt. |
| Projektion übernimmt falsche Farbe oder behält den Verlaufsmodus | Erwarteter Mittelwert (170/255,0,0), identischer zweiter Farbwert oder Füllmodus 0.5 stimmt nicht. |

Einzelne Gegenfälle können durch einen anderen Fehler zufällig bestehen;
deshalb enthält die Matrix ausdrücklich positive und negative Kennungskontrollen.
Verhaltensgleiche interne Umstellungen müssen dagegen nicht fehlschlagen.

## Prüfstand

Nur die neu hinzugefügte Matrixdatei steht in der aktuellen Stufe `new`.
Die bisherigen Fälle bleiben in `rest`. AST-Syntaxprüfung der Matrix und des
Importmoduls sowie `git diff --check` sind sauber. Kein Anwendungsmodul wurde
für diese Prüfung importiert; Testhistorie und Benutzerprozesse sind unverändert.
Die Herleitung der Fehlererkennung ist statisch, nicht durch ausgeführte Tests
bestätigt. Ein erfolgreicher SVG-Import ist zudem kein Nachweis einer guten
Bildkonvertierung.
