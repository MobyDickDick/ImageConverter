# Generalisierungs-Prinzipien für den ImageConverter

## Ziel
Der Konverter soll **allgemeingültig** arbeiten: Aus
1. den aktuellen Bildpixeln und
2. der eigenständigen Bildbeschreibung

wird ein SVG erzeugt. Dateinamen dienen ausschliesslich Verwaltung und
Beschreibungszuordnung, nicht der Ergänzung von Geometrie oder Beschriftung.
Massgeblich ist die [KONS-02-Eingabegrenze](kons02_zwei_eingaben_2026-12-30.md).

## Verbindliche Regeln (No-Insellösungen)
- Keine hartcodierten Symbol-zu-Symbol-Aliaslisten (z. B. `AC0010 -> AC0100`) in Runtime-Modulen.
- Keine per Bild-ID verdrahteten Entscheidungszweige im Konvertierungsfluss.
- Heuristiken müssen regelbasiert und auf Klassen von Fällen anwendbar sein (z. B. Suffix-Normalisierung `_L/_M/_S`), nicht auf einzelne IDs.
- Falls ein Sonderfall unvermeidbar erscheint, muss stattdessen zuerst ein allgemeineres Merkmal/Regel-Set definiert werden.

## Vorlagen sind ausdrücklich zusätzliche Eingaben
- Im automatischen Zwei-Eingaben-Modus keine gespeicherten SVGs, Nachbargrössen,
  Katalogrezepte oder bildgebundenen Suchhistorien laden.
- Eine bewusst gewählte Vorlage oder SVG-Wiederverwendung bleibt als eigener
  Bearbeitungsmodus erhalten. Sie zählt nicht als Zwei-Eingaben-Erfolg.
- Die frühere Erlaubnis einer automatischen Sample-Auswahl über `base_name`
  und Grössensuffixe gilt nicht für automatische Konvertierungen.

## Qualitätskriterium
Jede neue Verbesserung muss mindestens eine der folgenden Eigenschaften haben:
- sie erweitert die Abdeckung für **mehrere** Bildklassen,
- oder sie vereinfacht Regeln bei gleicher/verbesserter Qualität,
- oder sie entfernt bestehenden bildspezifischen Code.
