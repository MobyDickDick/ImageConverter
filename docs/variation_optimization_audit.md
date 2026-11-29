# Variation und Optimierung am Fall AC0204

Die Untersuchung unterscheidet drei Fragen: Werden unterschiedliche Bilder
gerendert? Verbessert die Auswahl den bisherigen besten Stand? Enthält der
Suchraum die beschriebenen gültigen Konstruktionen in einer praktisch
optimierbaren Form? Erst die dritte Frage erklärt diesen Fall.

## Befund vor der Änderung

Der Populationspfad enthält Zufallsstarts, Kreuzungen, Differenzmutation,
Objektaustausch und lokale Koordinatenschritte. Die allgemeine Entwurfssuche
wechselt zwischen unabhängigen Vorschlägen und Verfeinerung des besten Standes.
Die Verfahren sind tatsächlich Variation mit bewerteter Auswahl. Daraus folgt
jedoch keine verlässliche Konvergenz.

Der vollständige Originaltext von `AC0204.jpg` wurde vom begrenzten freien
Übersetzer abgewiesen. Im allgemeinen Entwurfspfad blieb das Inventar Kreis plus
zwei Linien erhalten, aber die drei Objekte wurden unabhängig platziert.
Die bisherige spezielle Symmetrieprüfung erkannte diesen Wortlaut nicht.
Die Optimierung musste Randkontakt und exakte Spiegelung zufällig herstellen;
das konnte sie ausserdem durch den nächsten unabhängigen Koordinatenschritt
wieder verlieren. Eine grosse Zahl verschiedener Versuche war hier kein
ausreichender Beleg für eine zielführende Suche.

## Allgemeine Korrektur

Die Beschreibung wird zu überprüfbaren Beziehungen übersetzt. Der Kreis und
eine Gerade bleiben variabel. Die Schnittpunkte der Geraden mit dem Innenrand
und die Spiegelung bilden die beiden Linien. Die zweite Linie hat keine
unabhängigen lokalen Suchparameter. Kreisgrösse, Position, Linienabstand,
Neigung, Breiten und Farben können weiterhin verändert werden. Die geforderte
Öffnungsrichtung bleibt erhalten. Derselbe Mechanismus unterstützt horizontale
und vertikale Achsen sowie beide Öffnungsrichtungen, ohne Dateinamen im
Laufzeitcode. Alte Suchspeicher werden über die Schemaänderung getrennt.

Die endgültige SVG-Prüfung kontrolliert Objektzahl, Spiegelung, Randkontakt und
Öffnungsrichtung auch nach späteren Bearbeitungen. Zusätzliche Textbehauptungen
werden vom begrenzten Übersetzer weiterhin nicht stillschweigend verworfen.
Die bisherigen Pixelgrenzen bleiben bestehen.

## Nachprüfbarkeit ohne Codelektüre

Der Workflow **Variation and optimization audit** liefert im Artefakt
`variation-optimization-evidence`:

- `comparison.png`: Original, unabhängige librsvg-Darstellung, Differenzbild.
- `report.json`: unterschiedliche gerenderte Bilder, unterschiedliche Geometrien,
  tatsächliche Bewertungen beider Strategien und eine Folge strikt besserer
  übernommener Stände mit alter/neuer Bewertung.
- `memory/*/candidates.jsonl`: echte Populationsversuche mit Operator, Parametern,
  Geometrieidentität, Bewertung und Gültigkeit.
- JUnit-Ergebnisse für Original, anonymen GUI-Upload, unabhängige Achsen und
  vorhandene Regressionsfälle.

Ein begrenzter kalter Populationslauf prüft Variation und Verbesserung; ein
nicht bestandener Endstand wird ausdrücklich nicht als erfolgreiche Konvertierung
gezählt. Die Qualitätsabnahme des Originals verlangt zusätzlich den unabhängigen
Renderer. Auch erfolgreiche Prüfungen belegen keine allgemeine Erfolgsgarantie
für beliebige Beschreibungen oder jedes Zeitbudget.

Die Untersuchung baut auf `codex/free-search-exact-inventory` auf. Der Pull Request
vergleicht gegen diesen Ausgangsbranch, damit frühere, noch nicht in `main`
enthaltene Arbeiten nicht als Teil dieser Korrektur erscheinen.
