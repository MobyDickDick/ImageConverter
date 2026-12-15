# Linienerkennung und Strukturbewertung

Die Rasterquelle wird unabhängig von Dateiname und Katalogeintrag mit dem
OpenCV-Line-Segment-Detector ausgewertet. Die erkannten Segmente liefern sowohl
Linienvorschläge für die allgemeine Suche als auch feste Messbereiche im Original.
Gerade Kanten von Polygonen und offenen Pfaden werden dadurch ebenfalls erfasst.

Kleine Bilder werden für die Erkennung vergrössert; die Messung bleibt in ihren
Originalkoordinaten. Zusätzlich zur mittleren Helligkeit werden die Farbkanäle
untersucht, damit gleich helle, verschiedenfarbige Striche nicht verschwinden.
Nur praktisch identische Detektionen werden zusammengefasst.

Pro Segment werden mehrere Querprofile abgetastet. Eine zwischen den äusseren
Profilpunkten interpolierte Grundhelligkeit wird abgezogen. Der Fehler des
Kandidaten wird durch die gemessene Signalenergie des Originals normiert.
Damit zählt ein schmaler Strich auch auf einer grossen Zeichenfläche. Der
Mittelwert und der schlechteste Segmentfehler gehen in den Suchverlust ein;
für die Freigabe werden zusätzlich einzelne Abschnitte jedes Segments geprüft.
Ein gemeinsamer Suchversatz bis zu einem Originalpixel je lokaler Achse berücksichtigt
Kantenlokalisierung und Antialiasing; einzelne fehlende Abschnitte dürfen sich
nicht unabhängig verschieben. Bei benachbarten parallelen Segmenten wird auch
eine enge lokale Kanten-/Krümmungssignatur gemessen, damit der starke Nachbar
eine entfernte schwache Linie nicht im breiten Querprofil verdeckt.
Eine alternative halbpixelbreite Punktspreizung gleicht unterschiedliche
Antialiasing-Verfahren ab, ohne die exportierten Pixel oder Formen zu verändern.
Fragmente unter drei Originalpixeln bleiben unsicher: Zwei Punkte bestimmen
immer eine Gerade, die Vergrösserung liefert aber keine zusätzliche unabhängige
Information über deren Geradlinigkeit. Solche Fragmente werden berichtet und
als Vorschläge genutzt, sind jedoch kein belastbarer Freigabe- oder Fehlerbeleg.
Entsprechende Vorlagenlinien bleiben deshalb ausdrücklich ungeklärt und geschützt.
Die Messung verwendet die tatsächlich gerenderten Pixel, nicht bloss das
Vorhandensein eines SVG-Linienelements. Unschärfe, Breite, Lage und verblassende
Farbe beeinflussen damit dieselbe Messung.

Die gemeinsame Vektorbewertung, die Vorlagenausrichtung und die lokale Suche
verwenden diese Evidenz. Die unabhängige Rasterkontrolle der Entwurfssuche wird
ebenfalls strukturell bewertet. Ein lokaler Fitter variiert native SVG-Linien
an ihren Endpunkten sowie Strichbreite und Farbe; Beschreibungs- und
Kontaktprüfungen bleiben dabei wirksam.

Kann eine vorhandene Vorlagenlinie keinem erkannten Segment zugeordnet werden,
ist sie ungeklärt. Ihre Farbe, Deckkraft und relative Strichbreite werden
vorläufig erhalten. Überdeckung, Hintergrund, Sichtbarkeit, Position im
Bild und die Grösse relativ zur Szene werden zusätzlich geprüft. Zwei
verschiedene Linien dürfen nicht aufeinander kollabieren. Vollständig
signalfreie Quellen erlauben keine Verkleinerung einer ungeklärten Linie.
Das ist eine konservative Rückfallregel für
fehlende Evidenz, kein aus der Vorlage abgeleiteter Mindestwert für erkannte
Linien. Die Berichte nennen erkannte Segmente und ungeklärte Vorlagenlinien.
Ohne Vorlage werden keine ungeklärten Linien erfunden.

Die Messung ist auf gerade, ausreichend lange und lokal messbare Segmente
begrenzt. Kurven bleiben bei den vorhandenen Konturprüfungen. Detektions- und
Freigabetoleranzen sind allgemeine Messparameter; ihre praktische Eignung,
insbesondere bei sehr kleinen JPEGs, muss noch geprüft werden.

Die Schutzprüfung wird auch an den GUI-Grenzen für Vorschau, Übernahme und
Export verwendet. Ein leerer Beschreibungstext darf eine explizite Vorlage
nicht von ihrem Strukturschutz ausschliessen. Eine externe Abnahmefunktion
darf die Strukturprüfung der nativen Suche nicht überspringen.

Die Fälle stehen in `tests/test_line_evidence.py` und
`tests/test_line_evidence_review.py`. Sie gehören nach Abschluss ihrer
jeweiligen Aufgaben zur Stufe `rest`. Die Tests wurden aufgrund der
ausdrücklichen Ausnahme des Benutzers ausgeführt. Es wurden keine separaten
Testkonvertierungen, Benchmarks oder CI-Läufe gestartet.

Eine lückenlose Erkennung beliebiger Rasterbilder wird nicht behauptet:
Vollständig verlorene Bildinformation ohne brauchbare Vorlage, ungeprüfte
komplexe SVG-Effekte und die begrenzte Segmentauswahl bleiben Grenzen.
