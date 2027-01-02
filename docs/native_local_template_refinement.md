# Lokale Vorlagenanpassung bis zum Suchziel

Die Mindestannahme eines SVGs und das strengere Suchziel sind getrennte
Prüfungen. Die Grenzwerte von `preferred_quality` bleiben unverändert.

Ein bereits akzeptiertes, aber noch nicht ausreichend genaues natives SVG
erhält vor der Suche nach Ersatzmodellen eine begrenzte lokale Anpassung:

- Gleichmäßige Skalierung und Verschiebung geschlossener Teile einschließlich
  enthaltener Linien; die angeschlossenen Linienenden folgen der Transformation.
- Höhen- und Breitenanpassung sowie kleine Drehungen von Dreiecken um ihre
  geometrisch erkannte Anschluss-Spitze. Kreise und Quadrate bleiben unverformt.
- Anpassung expliziter Farben, Strichbreiten und gerader Linienenden.
- Kleine gemeinsame Verschiebungen zur Erhaltung exakter Verbindungsrichtungen.
- Analytische lineare Flächenverläufe mit zwei Farbstopps. Sichtbare Alphaanteile
  werden durch private Schwarz-/Weiß-Proben bestimmt. Rasterbilder, Pixelgitter
  und zusätzliche Motivgeometrie werden nicht erzeugt.

Die Suche folgt dem Pixelfehler. Ein gültiger Suchzwischenstand darf dadurch
einen schlechteren diskreten Kontur-Score haben. Die Übernahme eines Ergebnisses
bleibt unabhängig davon an Beschreibung, bekannte Geometrie, ursprüngliche
Kontakte, erhaltene Linien und die bestehenden Bildqualitätsprüfungen gebunden.
Ein erreichtes strenges Suchziel hat bei der Ergebniswahl Vorrang vor einem
besseren gewichteten Score, der einen der Zielgrenzwerte verfehlt.

Die Anpassung arbeitet im dargestellten Koordinatensystem und rechnet Änderungen
in die jeweiligen SVG-Transformationen zurück. Sie verwendet keine Dateinamen,
Katalognummern, festen Objekt-IDs oder aus einem bestimmten Bild abgeleiteten
Koordinaten. Suchzeit und Abbruchsignale gelten auch für die neuen Vorschläge.

Die Regression zu `AC0221_M_sia.jpg` verwendet einen eingefrorenen, noch nicht
ausreichend genauen Benutzerentwurf. Sie verlangt das unveränderte strenge
Suchziel im vollständigen Konvertierungslauf und beim separat gerenderten
exportierten SVG sowie die Erhaltung des geometrischen Vertrags und der Eingabe.
Weitere Regressionen prüfen gedrehte und skalierte Konstruktionen und die
Rekonstruktion analytischer Verläufe unabhängig von der Bildnummer.
