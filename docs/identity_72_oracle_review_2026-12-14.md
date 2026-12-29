# Prüfung der Sollwerte und verbleibender Blindstellen der 72er-Matrix

Branch `codex/review-72-case-oracles`, Änderungen uncommittet.
Keine Tests, Konvertierungen, Mutationstests oder pytest-Sammlung gestartet.

## Abgleich der vorhandenen Erwartungen

Die 72 Kombinationen ergeben sich aus 3 Kennungssituationen, 2 Zeichenreihenfolgen,
2 Positionsanordnungen, 3 Verlaufs-Paarungen und 2 Projektionsoptionen.
48 Kombinationen importieren; 24 müssen wegen eines nicht direkt unterstützten
Drei-Stopp-Verlaufs ohne Projektion abgelehnt werden.

Die Erwartungswerte sind mit dem Importvertrag konsistent:

- Roter Kreis: Mittelpunkt (70,30), Durchmesser 18; gespiegelte Position (30,30).
- Blauer Kreis: Mittelpunkt (20,60), Durchmesser 8; gespiegelte Position (80,60).
- Division durch die Zeichenfläche 100 liefert die erwarteten Parameterwerte.
- Unterstütztes Rot: (255,0,0) → (85,0,0), horizontaler Verlauf, Modus 1.
- Unterstütztes Blau: (0,0,204) → (0,0,0), vertikaler Verlauf, Modus 1.
- Drei-Stopp-Projektion: konstantes Rot (170,0,0) bzw. Blau (0,0,102), Modus 0.5.
- Die Positionsspiegelung ändert nur die Mittelpunkte. Sie ist keine SVG-
  Spiegeltransformation und ändert daher die Verlaufsrichtungen nicht.
- Eindeutige Kennungen folgen der Programmdeklaration. Bei fehlender oder
  doppelter `circle_0`-Kennung ergibt dieses konkrete Dokument die neutrale
  Zuordnung in Zeichenreihenfolge. Das ist kein allgemeiner geometrischer
  Identitätsnachweis.

## Verbleibende echte Abdeckungslücke

Alle bisherigen eindeutigen Fälle verwenden dieselbe Kopplung:
`circle_0` ist blau, `circle_1` rot; das Programm listet immer 0 vor 1.
Eine falsche Implementierung „bei eindeutigen Kennungen Blau zuerst“ oder
„Ergebnis immer nach numerischer Kennung sortieren“ könnte deshalb die ganze
72er-Matrix bestehen. Mehr Fälle durch reine Vervielfachung der vorhandenen
Achsen würden diese feste Kopplung nicht aufbrechen.

## Gezielte Ergänzung statt einer weiteren grossen Matrix

`tests/test_identity_import_oracle_independence.py` enthält acht Gegenfälle aus:

- normaler oder vertauschter Farb-Kennungs-Zuordnung;
- normaler oder umgekehrter Programmreihenfolge;
- unterstütztem Zwei-Stopp-Import bzw. frühem Drei-Stopp-Projektionsausgang.

Die Zeichenreihenfolge bleibt bewusst konstant. Pro Parameterzeile werden
Mittelpunkt, Durchmesser, beide Farbwerte und Füllmodus unabhängig von der
Farbkonvention geprüft. Die vorhandene 72er-Matrix kontrolliert weiterhin die
anderen Reihenfolge-/Positions-/Duplikatsituationen.

Statische Gegenprüfung:

| Falsches Verhalten | Erwartete Wirkung |
| --- | --- |
| Bei eindeutigen Kennungen wird Blau als Objekt 0 angenommen | Die vier Fälle mit vertauschter Farb-Kennungs-Zuordnung scheitern. |
| Rückgabe wird stets nach Kennung sortiert, Programmreihenfolge ignoriert | Die vier Fälle mit umgekehrter Programmreihenfolge scheitern. |
| Kennungen werden vollständig ignoriert und nur Quelleinträge verbraucht | Vier Fälle verlangen Blau zuerst, während die Quelle Rot zuerst zeichnet. |
| Richtige Geometrie wird mit der Farbe des anderen Objekts kombiniert | Farbwerte und Geometrie müssen in derselben Zeile zur Deklaration passen. |

Die Prüferwartungen werden nicht aus dem Importer berechnet. Der Test legt
physische Figurenwerte fest, weist ihnen gewählte Kennungen zu und fordert die
Ausgabe genau in der separat vorgegebenen Programmreihenfolge.

## Offene Prüfung und Grenzen

Keine weitere Produktionscodeänderung aus dieser Durchsicht. Nur die acht
neu hinzugefügten Fälle stehen als neue Datei in Stufe `new`; die 72er-Matrix
bleibt in `rest`. Syntaxprüfung und `git diff --check` sind sauber.
Testhistorie und Benutzerprozesse wurden nicht verändert.

Die benannten falschen Verhaltensweisen sind statisch durch Gegenbeispiele
abgedeckt. Die Tests wurden nicht ausgeführt. Eine endliche Menge beweist
weder vollständige Fehlerfreiheit noch die Korrektheit aller übrigen
SVG-Importmöglichkeiten, anderer Grundformen oder der Bildkonvertierung.
