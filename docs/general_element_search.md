# Allgemeine Elementsuche

Der gespeicherte Benutzerlauf zu `SE0120.jpg` enthielt nach 121 Sekunden nur
eine Ellipse. Die unveränderte Beschreibung lautet:

> Grauer Kreis mit hellgrauem Hintergrund. Im Kreis ist "P" geschrieben.

Zwei Fehler wirkten zusammen: Der gemeinsame Beschreibungsparser erkannte
die Formulierung „Im Kreis ist … geschrieben“ nicht als Beschriftung. Die
allgemeine Bildsuche erzeugte nur Kreise, Ellipsen, Rechtecke, Dreiecke und
Linien. Ein Textelement konnte dort überhaupt nicht gewinnen. Zusätzlich
konkurrierten unvollständige Inventare mit der beschriebenen Szene. Das ist
kein Problem, das zusätzliche Zufallsseeds alleine lösen können.

Die Korrektur erweitert die gemeinsame Suche. Es gibt keine Zuordnung von
Bildnamen oder einzelnen Buchstaben zu einer Konstruktion. Die bestehenden
Spezialmodelle für beschriftete Kreise werden nicht erweitert.

Der Parser liefert die vollständige Elementliste. Für unterstützte Inventare
enthält jede Suchhypothese alle beschriebenen Instanzen. Rasterkonturen liefern
alternative Startparameter für analytische Grundformen; mehrere Kontraststufen
liefern Vorschläge für Textpositionen. Ausgegeben werden native SVG-Elemente.
Konturen werden nicht als Pixelpfade exportiert.

Die Suche vergleicht Position, Ausdehnung, Winkel, Strichbreite, Farben und
Verläufe. Bei Text kommen unabhängige Breite und Höhe sowie drei Schriftfamilien
mit zwei Gewichten hinzu. Wiederholte Koordinatendurchläufe besuchen jedes
Element. Neustarts vergleichen andere Parameterbereiche. Die Auswahl berücksichtigt
die gesamte Beschreibung und den gemeinsamen Bildvergleich, ergänzt um einen
kontrastgewichteten Fehler für kleine dunkle Details. Bessere Gesamtstände
bleiben erhalten, auch wenn nachfolgende Vorschläge schlechter sind.

Das Suchprotokoll nennt gerenderte Varianten, unterschiedliche Geometrien,
Verbesserungen, eingesetzte Operatoren und die tatsächlich gemessenen Änderungen
je Element. Die Tests verlangen zusätzlich vollständige Elementlisten und
einen unabhängigen librsvg-Bildvergleich. Ein positives Besuchsprotokoll alleine
belegt keine ausreichende Bildqualität.

Grenzen: Die allgemeine Suche unterstützt derzeit Kreis, Ellipse, Rechteck,
Quadrat, gleichschenkliges Dreieck, Linie und beschriebene native Beschriftung,
mit höchstens 20 Elementen pro vollständigem Inventar. Sie verwendet den
vorhandenen begrenzten deutschen Beschreibungsparser. Sie garantiert kein
globales Optimum und ersetzt keine allgemeine OCR. Unverstandene Beschreibungen
und nicht bestandene Konstruktionen bleiben als offene Entwürfe gekennzeichnet.

Die Änderungen und ausschliesslich auf GitHub Actions ausgeführten Prüfungen
werden in [PR #2092](https://github.com/MobyDickDick/ImageConverter/pull/2092)
bereitgestellt. CI-Abnahme und Qualitätswerte sind noch offen.
