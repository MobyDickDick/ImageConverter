# Allgemeine Geometriebedingungen und durchgehende Suche

Lokale Implementierung zur ursprünglichen Beanstandung vom Beispiel
`AC0203_M_sia.jpg`. Keine Laufzeitabfrage nach diesem Namen, kein Austausch
seiner Pixel, Beschreibungen oder SVG-Dateien und keine festen Beispielmasse.
Die Änderungen sind uncommittet; neue und betroffene Tests stehen in
`tools/manual_test_plan.json` unter `new`. Kein Test oder GitHub-Lauf wurde
für diese Änderung gestartet oder abgewartet.

## Suchzeit

Die GUI hatte eine auf höchstens 25 Sekunden begrenzte Modellphase und danach
eine getrennte allgemeine Suche. Unterstützte native Szenen mit globaler
Spiegelachse, eigenen Diagonalen oder den neuen Elternankern gehen direkt in einen durchgehenden
Geometrie-Worker. Er erhält die verbleibende Deadline des gewählten Gesamtprofils;
das Vier-Minuten-Profil hat weiterhin 240 Sekunden. Vorhandene SVGs und eine
gewählte Vorlage bleiben überprüfte Startvorschläge.

Für diese unterstützten Szenen entfällt im Worker ein zusätzlicher Vergleich
der alten analytischen Motivmodelle; die allgemeine Suche erhält direkt das
Restbudget. Andere Beschreibungen behalten ihren bisherigen Modellvergleich,
mit einer zusätzlichen Übergabegrenze zwischen den Modellaufrufen.
Eine widersprüchliche geometrische Einzelprobe wird gezählt und verworfen,
anstatt den Prozess zu beenden. Unbekannte Inventare und leere Quellen werden
mit verschiedenen Gründen berichtet. Gemeinsame Zeit-/Rendergrenzen und
Benutzerabbruch bleiben wirksam.

Die statische Prüfung ersetzt keine Reproduktion des damaligen Abbruchs:
Welcher Prozess damals konkret nach etwa 20 Sekunden endete, ist ohne dessen
vollständiges Laufprotokoll nicht nachgewiesen. Der neue unterstützte Weg ist
nicht mehr an das kleine Modellteilbudget gebunden. Die vorbereitete Gegenprobe
prüft die tatsächliche Kommandoerzeugung mit einer Deadline von 240 Sekunden;
sie erzeugt weder einen wartenden noch einen blockierenden Testprozess.

## Geometrische Handlungspalette

Der gemeinsame Szenenvertrag bindet zusätzlich eine globale vertikale oder
horizontale Formsymmetrie, deklarierte Linienorientierungen und eindeutige
Anbindungen wie «oben am Rechteck befindet sich eine vertikale Linie».
Vorhandene Kontakt-/Griffbeziehungen und die Zugehörigkeit von Diagonalen
bleiben erhalten.

Jede parametrische Probe erzeugt ihre Geometrie auf diesen Beziehungen:
Spiegelpartner teilen geometrische Masse und gespiegelte Posen, auf der Achse
stehende Formen behalten deren Eigen-Symmetrie. Gemeinsame Spitzen und
Eltern-/Linienanker werden zusammen mit den Spiegelbedingungen gelöst.
Diagonalen entstehen anschliessend aus den gegenüberliegenden Elternecken.
Linienbreiten von Spiegelpartnern beziehungsweise gespiegelten eigenen
Diagonalen werden gekoppelt. Farben, Farbstopps und Verläufe werden dabei
nicht vom Partner kopiert.

Die Suche kann sowohl spiegelbildliche Paare als auch mehrere einzeln auf der
Achse stehende Formen vorschlagen. Die diskreten Orbit-Alternativen sind auf
acht begrenzt; dies ist keine Behauptung vollständiger räumlicher Abdeckung.
Die freie Population und die GUI-Grundformensuche verwenden denselben Vertrag.
Eine unabhängige native Endprüfung liest tatsächliche Punkte, Ellipsenachsen,
Linienrichtungen und Transformationen. SVG-IDs oder Produzentenmarkierungen
ersetzen keinen Nachweis.

## Grössen und Strichzahl

Die Bewertung vermisst die sichtbaren Ränder jedes erkannten nativen Objekts
gegen die Kanten des Originals. Eine auf weisser Fläche verlaufende grosse
Quadratkontur bekommt damit eine eigene schlechte Bewertung, auch wenn ein
globaler Mittelwert sie wegen vieler Hintergrundpixel wenig bestraft.
Die Messung berücksichtigt den Abstand zur tatsächlich gerenderten Kontur,
damit eine breite Linie nicht nur wegen ihrer Mittellinie beanstandet wird.
Verdeckte Randteile werden nicht als beobachtete Originalkante erfunden.

Der regionale Fehler beeinflusst die Suchverluste, die gemeinsame
Vektorauswahl, die Modellbewertung, die erneute Bewertung gespeicherter SVGs
und die vollständige Freigabe. Die vorhandenen Pixel-, Inventar-, Relations-,
Darstellungs- und unabhängigen Renderergrenzen bleiben zusätzlich erforderlich.
Der Bericht nennt Objektgrenzen, sichtbare Proben und regionale Fehler.

Bei einem vollständig unterstützten Szenenvertrag werden fehlende oder
zusätzliche Elemente und gebrochene Beziehungen bereits vor dem Rendern einer
neuen Probe zurückgewiesen. Noch nicht passende Farben/Verläufe dürfen dagegen
weiter optimiert werden; ihre endgültigen Stilprüfungen bleiben verbindlich.
Eine strukturell richtige Konstruktion hat Vorrang vor einem widersprüchlichen
alten SVG, auch wenn ihre Farben noch nicht fertig sind. Unvollständige native Zweige bleiben für ausdrücklich
als teilweise unterstützt markierte Beschreibungen getrennt erkennbar.

## Vorbereitete Prüfung und Grenzen

`tests/test_general_scene_constraints.py` enthält unabhängige Inventar-,
Geometrie- und Rastergegenproben, unter anderem:

- Varianten von Position, Winkel und Grösse bei erhaltener Symmetrie,
  gemeinsamer Dreiecksspitze, Elternanker und beiden Diagonalen;
- unterschiedliche Farben/Verläufe bei unveränderter Formsymmetrie;
- horizontale Achsen mit Ellipsen und Rechteck sowie mehrere Formen auf der Achse;
- natives beschädigtes SVG ohne vertrauenswürdige Objekt-IDs;
- übergrosses Quadrat, fehlende und zusätzliche Striche;
- Weitergabe des Vier-Minuten-Budgets an den tatsächlichen GUI-Workeraufruf.

Schräge/mehrere gleichzeitige Achsen, explizite numerische Achsenlagen und
beliebige Teilformbezüge sind weiterhin nicht allgemein kompiliert. Solche
positiven Forderungen bleiben als unvollständig übersetzt sichtbar und dürfen
nicht stillschweigend als erfüllt gelten. Beliebige Kurven-/Textdarstellungen
werden durch die regionale Prüfung nicht zu vollständig unterstützten nativen
Formen erklärt. Die übrige Freitext-/IR-Migration, vollständige Positionsabdeckung
und allgemeine Katalognutzen-Abnahme aus der Roadmap bleiben offen.

Die Umsetzung und ihre synthetischen Gegenproben sind vorbereitet, ihre
Ausführung und die tatsächliche Qualität des beanstandeten Originals sind
noch nicht abgenommen. Es wurden weder lokale Tests, Konvertierungen oder
Benchmarks noch GitHub-Läufe ausgeführt. Der Benutzer startet die beiden
manuellen Teststufen und erstellt nach seiner Prüfung den finalen Commit.
