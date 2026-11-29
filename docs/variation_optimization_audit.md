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
jedoch keine verlässliche Konvergenz. Der gemessene Zwischenstand der Untersuchung
zeigte ausserdem ein Auswahlplateau: Über 2'600 verschiedene Renderbilder und
27 Übernahmen ergaben noch keine bestandene Konvertierung. Ein unabhängiger
vertikaler Kontrollfall verblasste Linien und Rand zugunsten der Flächenüberdeckung.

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

Die allgemeine Suche erhält zusätzlich einen eigenen Optimierungszweig mit
fest gewichteten Pixeldifferenzen. Dieser kann sich auch verbessern, wenn die
diskreten Kanten- und Vordergrundwerte vorübergehend keinen besseren Gesamtrang
ergeben. Zwei getrennte Koordinatendurchläufe verfeinern diesen Zweig und das
beste Gesamtergebnis abwechselnd, bis auf kleinere Subpixelschritte. Die
Veröffentlichung verwendet weiter die vollständige Beschreibungs- und
Qualitätsprüfung. Ein nicht bestandener Stand verdrängt keinen bereits
bestandenen Stand.

Die Regressionen zeigten noch eine allgemeine Lücke bei verbundenen Inventaren:
Die freien Vorschläge konnten alle vor dem Rendering verworfen werden,
während nur die lokale Suche tatsächlich Bilder auswertete. Deshalb enthalten
breite Änderungen nativer SVGs jetzt auch gemeinsame Verschiebungen und
einheitliche Skalierungen einer umschliessenden Form samt Inhalt. Die vorhandene
Abnahme verlangt weiterhin echte Renderauswertungen beider Strategien.

Nach dieser Korrektur bestanden beide unabhängig gezeichneten Kontrollbilder
mit librsvg: Vordergrundüberdeckung 0,99944 und 0,99901. Das Original erreichte
74 Übernahmen bei über 3'700 unterschiedlichen Renderbildern, blieb jedoch
mit Vordergrundüberdeckung 0,82090 unter 0,85. Die Pixelabweichung 0,000381 und
Kantenübereinstimmung 0,96861 bestanden bereits. Dies sind Messungen des
Quellstands `c212843b2` aus [Actions-Lauf 46242698579](https://github.com/MobyDickDick/ImageConverter/actions/runs/46242698579),
keine Qualitätsfreigabe für das Original. Die entsprechende Original-Abnahme
bleibt absichtlich rot, solange die unveränderten Grenzen nicht bestanden sind.

Die anschliessenden 76 Graustufenproben derselben gefundenen Geometrie bestanden
ebenfalls keine Abnahme. Die beste unabhängige Überdeckung blieb 0,82090; beim
anonymen GUI-Ergebnis 0,81915. Das widerlegt die einfache Erklärung, es fehle
nur ein weiterer kleiner Füllfarbschritt. Es beweist weder, dass jede mögliche
Konstruktion scheitern muss, noch dass die Qualitätsbewertung falsch ist.
Die verbliebene Hürde betrifft die gemeinsame Wirkung von JPEG-Fläche,
Geometrie und Überdeckungsmass. Eine erfolgreiche Konvergenz des Originals
ist daher ausdrücklich noch nicht bestätigt.

**Ergebnis der Untersuchung:** Echte Variation und bewertete Optimierung sind
nachgewiesen, ebenso zwei allgemeine Verbesserungen an Suchraum und Auswahl.
Eine pauschale Zusicherung, die Suche erreiche jede gültige Lösung, wäre durch
die Messungen nicht gedeckt. Drei Qualitätsprüfungen des Originals bleiben
fehlgeschlagen: zwei direkte Seeds und der anonyme GUI-Auftrag.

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
- Bei bereits sehr genauer, aber nicht bestandener heller Rekonstruktion:
  `paint-probes.json` prüft unabhängig vom Suchergebnis 76 Graustufen derselben
  Geometrie. Die beste wird zusätzlich mit librsvg geprüft; die Proben ändern
  weder das ausgegebene Suchergebnis noch die Abnahmegrenzen.

Ein begrenzter kalter Populationslauf prüft Variation und Verbesserung; ein
nicht bestandener Endstand wird ausdrücklich nicht als erfolgreiche Konvertierung
gezählt. Die Qualitätsabnahme des Originals verlangt zusätzlich den unabhängigen
Renderer. Auch erfolgreiche Prüfungen belegen keine allgemeine Erfolgsgarantie
für beliebige Beschreibungen oder jedes Zeitbudget.

Die Untersuchung baut auf `codex/free-search-exact-inventory` auf. Der Pull Request
vergleicht gegen diesen Ausgangsbranch, damit frühere, noch nicht in `main`
enthaltene Arbeiten nicht als Teil dieser Korrektur erscheinen.
