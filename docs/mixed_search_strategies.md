# Freie Suche und Verfeinerung abwechseln

Die allgemeine Fortsetzung der Einzelkonvertierung nutzt einen gemeinsamen
besten SVG-Entwurf. Sie wechselt zwischen freier Erkundung und lokaler
Verfeinerung. Ein Block umfasst höchstens zwölf Vorschläge beziehungsweise
ungefähr 0,75 Sekunden; eine bereits laufende Auswertung wird noch abgeschlossen.
Zeit- und Renderbudget bleiben über beide Strategien gemeinsam begrenzt.
Auch der Populationsalgorithmus der freien Fünf-/Zehn-Minuten-Profile verwendet
diese Wechselsteuerung; seine lokalen Koordinatendurchläufe sind jetzt bei allen
unterstützten Motiven aktiv. Seine bisherigen Ersetzungs-, Kreuzungs- und
Differenzoperatoren bleiben Teil der freien Blöcke. Die neue Speicherversion
trennt ältere Populationen von diesem geänderten Suchablauf.

Freie Starts behalten die beschriebenen Formarten und Instanzen. Sie variieren
Positionen, Grössen, Winkel und Zeichenreihenfolge unabhängig. Analytische Starts,
breite Änderungen nativer SVGs und neue vollständige Anordnungen werden gemischt.
Ein bekanntes, nicht übersetzbares Inventar erlaubt keinen Ersatz durch beliebige
Ellipsen oder Rechtecke. Die Übersetzung bleibt auf die unterstützten Formarten
begrenzt; ein vorhandener nativer Entwurf kann weiterhin bearbeitet werden.

Die lokale Strategie beginnt bei jedem Vorschlag mit dem besten gefundenen SVG.
Sie verändert dessen native Geometrie- und Farbparameter in mehreren Schrittweiten.
Eine umschliessende Form und ihre nachfolgenden Inhalte können gemeinsam
verschoben und skaliert werden. Damit bleiben gemeinsame Punkte und Innenzeichen
bei solchen Nachbarschaftsvorschlägen verbunden. Diese Gruppierung ist eine
allgemeine SVG-Heuristik; die tatsächlichen Beschreibungsprüfungen bleiben nötig.
Die SVG-Struktur bleibt dabei erhalten. Kreisradien bleiben Kreisradien; eine
veränderte Konstruktion mit fremden Formarten wird vor dem Rendering verworfen.
Graue Vorlagen behalten graue Farben. Beziehungen und vollständige Semantik
werden weiter durch die bestehende Beschreibungsprüfung bewertet.

Beide Strategien vergleichen Inventar, Beschreibung und Bildqualität nach
derselben Reihenfolge. Ein schlechter freier Zweig setzt den gemeinsamen besten
Stand nicht zurück. Die Vorschau hat ebenfalls eine gemeinsame Bestenauswahl;
die Entwurfsphase schreibt nicht mehr direkt über diese Auswahl hinweg.
Alle bisherigen Qualitätsgrenzen bleiben erhalten.

`geometric-draft.json` erfasst Vorschläge, tatsächliche Auswertungen und
Verbesserungen je Strategie sowie die Wechsel mit Renderzahl und Zeit.
Die ersten 256 Wechsel werden einzeln gespeichert; der Gesamtzähler läuft weiter.
Das Versuchsfenster enthält weiterhin geprüfte, aber verworfene Kandidaten.
Ein solcher Versuch ist kein neues bestes Ergebnis.

Die Abnahme läuft ausschliesslich in GitHub Actions. Sie prüft auch 200 absichtlich
schlechte freie Vorschläge, unabhängige Anordnungsvarianz, eine tatsächliche lokale
Verbesserung und den echten GUI-Worker. Messungen an den vier gemeldeten Originalen
prüfen Erhaltung des jeweiligen Starts und tatsächliche Suchmischung. Sie sind
keine pauschale Behauptung, dass alle vier Bilder vollständig rekonstruiert sind.
Die Beschreibungsauswertung und der unterstützte Formenraum bleiben begrenzt.

Neue Worker laden den aktuellen Quellstand. Bereits laufende Worker laden ihn
nicht nach. Bei einem dauerhaft wiederverwendeten Prozess den Webserver nach
Abschluss laufender Aufträge neu starten.
