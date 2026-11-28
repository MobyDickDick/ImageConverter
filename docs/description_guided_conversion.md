# Geometrische Konvertierung mit unvollständiger Beschreibung

Eine unbestätigte Beschreibung darf einen vorhandenen geometrischen Entwurf
nicht unterdrücken. Der Start bleibt auch mit unbekannten Formulierungen oder
unauflösbaren Ähnlichkeitsreferenzen möglich. Eine erfolgreiche Rekonstruktion
ist dadurch nicht für jedes Motiv garantiert.

Der Ausweichpfad prüft analytische geometrische Modelle innerhalb des vorhandenen
Zeitlimits. Er erzeugt weder eingebettete Rasterbilder noch Pixelstreifen,
Rasterkonturen oder zeilenweise nachgezeichnete Bildflächen. Falls kein Modell
gefunden wird, startet eine allgemeine Suche über native Grundformen. Die
frühere versteckte 15-Sekunden-Grenze ist entfernt: Ungenügende Entwürfe werden
bis zur Deadline des gewählten Profils weiter variiert, auch wenn bereits ein
SVG vorhanden ist. Ein vollständig geprüftes gutes Ergebnis darf früher enden.

Die allgemeine Suche schätzt Kreise, Ellipsen, Rechtecke, Dreiecke und Geraden
aus Bildregionen und vergleicht mehrere kleine Objektinventare. Konturen dienen
nur als Messpunkte für diese analytischen Formen; sie werden nicht als Pfade
exportiert. Neue Positionen, Grössen, Winkel, Strichbreiten, Farben und
Verlaufsparameter werden fortlaufend gerendert und verglichen. Gespeicherte
Entwürfe und die besten Zwischenstände bleiben über schlechtere Versuche und
einen Benutzerabbruch erhalten. Ungeprüfte Rekonstruktionen bleiben ausdrücklich
Entwürfe mit offener vollständiger Modell- und Beschreibungsfreigabe.

Der erste Modellversuch normaler interaktiver Profile erhält höchstens 25
Sekunden beziehungsweise ein Viertel des Gesamtbudgets. Danach verwendet die
Fortsetzung die verbleibende ursprüngliche Deadline. Laufender Fortschritt,
Kandidatenzahlen und unterschiedliche Geometrien werden auch während dieser
Phase gespeichert; ihr Worker-Protokoll erscheint im normalen GUI-Protokoll.
Explizite SVG-Bauteilaufträge behalten ihren separaten Bauteilvertrag, und
Katalog-Hintergrundläufe behalten ihre bisherige strenge Steuerung.

Der zuvor eingeführte Bildflächenpfad war eine Fehlentscheidung: Er kodierte
Rasterzeilen als kleine SVG-Teilflächen. Seine hohen Pixelvergleichswerte waren
kein Nachweis geometrischer Rekonstruktion. Dieser Generator ist entfernt.
Die Import-, Vorschau- und Exportprüfung erkennt seine alte Streifengeometrie
auch ohne Jobmetadaten. Solche Dateien werden nicht erneut als Sample verwendet;
vorhandene Dateien bleiben als Belege gespeichert.

Der vorhandene Zweiwegventil-Ansatz versteht jetzt auch eine native Beschriftung
im Motorkreis und wiederholte, identische Angaben nach Referenzauflösung. Kreis,
gerader Griff, zwei verbundene Dreiecke und ein gemeinsamer linearer Verlauf
werden geometrisch angepasst. Der Buchstabe bleibt ein SVG-Textobjekt. Zusätzliche
unverbrauchte oder widersprüchliche Aussagen erhalten keine vollständige Freigabe.

Die Tests laufen ausschliesslich auf GitHub Actions. Sie prüfen den echten
GUI-Worker mit dem unveränderten Benutzertext und neutralem Dateinamen, die
Wiederholung mit altem Pixelstreifen-Sample, native Elemente statt Pixelkopie,
Neustart, Export und Fälle ohne passendes Modell. Original, SVG, vergrösserte
Vorschau und Protokolle liegen im Artefakt `description-guided-evidence-*`.
CI-Ergebnisse und noch offene allgemeine Prüfungen werden im Pull Request benannt.

[Zeitbudget, gemessene GUI-Abnahme und verbleibende Bildqualitätsgrenzen](gui_full_search_time.md).
