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

Ein bereits ausreichendes Spezialmodell beendet die manuelle Einzelkonvertierung
nicht vorzeitig. Die gemeinsame Suche nutzt die verbleibende Profilzeit und
behält ein perfektes vorhandenes Ergebnis, wenn kein besserer Kandidat entsteht.
Mit installiertem librsvg vergleicht sie aussichtsreiche Kandidaten zusätzlich
im unabhängigen Renderer. Dessen Prüfung zählt zum gemeinsamen Renderbudget.
Die abschliessende Vorschau darf einen so geprüften Stand nicht durch einen
nur intern bewerteten Zwischenstand ersetzen.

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
Die Textvorschläge verwenden dunkle Beschriftungen auf helleren Flächen.

Die Änderungen und ausschliesslich auf GitHub Actions ausgeführten Prüfungen
werden in [PR #2092](https://github.com/MobyDickDick/ImageConverter/pull/2092)
bereitgestellt. Der geprüfte Implementierungsstand ist
`7a7b9dd77022ab1b87878396058d1dfda485eeb4`.

Der [abgeschlossene gezielte Workflow](https://github.com/MobyDickDick/ImageConverter/actions/runs/46175132498)
hat drei erfolgreiche Jobs, ohne fehlgeschlagene, ausstehende oder übersprungene
Abnahmen innerhalb dieses Workflows:

- Ubuntu 24.04 und Windows bestehen jeweils sechs direkte Prüfungen und zwei
  echte GUI-Läufe, insgesamt je acht Tests. Die normalen GUI-Profile wurden
  nicht verkürzt: je 120,1 beziehungsweise 120,2 Sekunden mit Seed 17 und
  dem ursprünglichen 64-Bit-Seed 17422043362057672654, neutraler Dateiname und
  unveränderter Beschreibungstext.
- Die unabhängige Vordergrund-IoU der gespeicherten GUI-Ergebnisse beträgt
  unter Linux 0,9548 und unter Windows 0,9554. Auch der interne Renderer besteht.
  Kreis und Beschriftung wurden in jedem Lauf jeweils über tausendmal gemessen.
- Ein unabhängig erzeugter Kreis mit „R“ und ein farbiges Rechteck mit „K“
  bestehen ebenfalls beide Renderer. Ein absichtlich unpassendes Fünf-Elemente-
  Inventar prüft die vollständige Kandidatenliste und die tatsächlichen Besuche
  aller Instanzen; daraus wird keine bestandene Bildrekonstruktion abgeleitet.
- 112 bestehende und aktualisierte Vertragsprüfungen bestehen ohne Fehler oder
  Überspringungen. Die perfekte Vorlage bleibt pixelidentisch, obwohl die Suche
  fortgesetzt wird; der ausgewählte Seed erreicht weiterhin den echten Worker.
- Die Bild-ID-Prüfung und der gemeinsame Suchkontext bestehen zusätzlich in der
  breiten CI. Die weiteren automatisch gestarteten breiten Workflows enthalten
  weiterhin Fehler und zum dokumentierten Zeitpunkt laufende Prüfungen.
  Namen, Status und Links stehen vollständig im versionierten Snapshot.

[Messwerte, Dateihashes und CI-Snapshot](../artifacts/evaluation/general_element_search_2026-11-28/summary.json)
sowie das [unverändert aus dem Windows-CI-Lauf übernommene SVG](../artifacts/evaluation/general_element_search_2026-11-28/result.svg)
liegen im Repository. Das SVG ist ein Ergebnisbeleg und keine registrierte Vorlage.
Die Rohartefakte mit Originalen, SVGs, Renderbildern, Worker-Protokollen und JUnit
werden 14 Tage auf GitHub aufbewahrt.

Die GUI kennzeichnet frei konstruierte Ergebnisse weiterhin als Entwurf mit
`quality=warning`: Die bestandene Bildprüfung ersetzt keine allgemeine vollständige
Modellfreigabe. Im lokalen Server läuft noch die automatische Wiederholung des
Benutzers. Zur vollständigen Aktivierung diese beenden und den Webserver neu starten.
Lokal wurden keine Tests, Testkonvertierungen oder Benchmarks ausgeführt.
