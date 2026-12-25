# Linienprüfung und gleichschenklige Dreiecke

`gleichschenklig` und `gleichseitig` waren bereits getrennt erkannt. Bei
gleichschenkligen Dreiecken sind Höhe und Basisbreite unabhängige Grössen;
gleichseitige Dreiecke leiten eine davon aus der anderen ab. Die Attribute
werden nun auch im allgemeinen Suchprogramm ausdrücklich weitergeführt.
Ein gleichseitiges Dreieck bleibt mathematisch ein zulässiger Spezialfall
eines gleichschenkligen Dreiecks; es wird aber nicht mehr als feste Form
einer gleichschenkligen Beschreibung behandelt.

Eine allgemeine Importlücke betraf nahezu gleichseitige Vorlagen: Die Wahl der
Spitze allein anhand zweier fast gleich langer Kanten ist instabil. Ein kleiner
Editorfehler konnte eine Basisecke zur Spitze machen. Anschliessende Änderungen
der freien Parameter lösten dann die falschen Lagebeziehungen aus. Die Spitze
wird jetzt unter Berücksichtigung der nativen Kontakte bestimmt, bevor die
Objekte an das allgemeine Parametersystem gebunden werden. Das gilt unabhängig
von Dateiname, SVG-ID und Reihenfolge der Eckpunkte.

Die neuen Tests ändern jeweils genau eine freie Grössenkoordinate im
allgemeinen Programm. Die gemeinsame Spitze wird durch die vorhandene
Relationsprojektion erhalten, während der unbeteiligte Kreis unverändert
bleibt. Das bedeutet nicht, dass überbestimmte oder widersprüchliche Vorgaben
beliebige Änderungen zulassen: Nur freie Parameter können unabhängig geändert
werden, abhängige Koordinaten werden nachgeführt und unlösbare Vorschläge
bleiben verworfen.

Zusätzlich gibt es im Vorlagenpfad gezielte lokale Proportionsvorschläge für
native Dreiecke. Sie erhalten die Kontaktspitze, verändern Höhe/Basisbreite
und bieten gekoppelte Änderungen für symmetrische Paare an. Bestehende
Strukturprüfungen bleiben obligatorisch. Die Kreise werden dabei nicht
anisotrop skaliert. Explizit gleichseitige Dreiecke behalten drei gleich lange
Seiten. Diese Vorschläge ergänzen die allgemeine Suche.

Die vorherige Linienprüfung fand und korrigierte ausserdem:

- fehlende Erkennung sehr kleiner Bilder und gleich heller Farblinien;
- Zusammenfassung verschiedener eng benachbarter Linien;
- Mittelung über teilweise verschwundene Linien;
- Verdeckung einer schwachen Linie durch die Messenergie ihres starken Nachbarn;
- unveränderte Strichattribute bei Überdeckung, Verkleinerung, unsichtbarer
  Darstellung oder Verschiebung aus dem Bild;
- Zusammenfallen zweier verschiedener Linien;
- Umgehung der Strukturprüfung durch eine native Abnahmefunktion;
- fehlenden Schutz expliziter Vorlagen bei leerer Beschreibung im GUI-Export.

Zwei offen gebliebene Regressionen sind ebenfalls korrigiert: Die Messung
berücksichtigt nun die Lokalisierungsunsicherheit von Originalpixeln statt
brauchbare Schriftkanten wegen Subpixelabweichungen zu verwerfen. Beim
Neustart aus einer Beschreibung wird zuerst dasselbe allgemeine Modellportfolio
im bestehenden Bildkontext verwendet. Das vermeidet Prozessstartkosten und
erhält Deadline und Renderzähler. Falls weiterhin ein CLI-Neustart nötig ist,
wird ein zu grosses Standalone-Renderbudget
auf die zulässige CLI-Grenze reduziert und mit unveränderten Zählern und
derselben Deadline übertragen. Es wird kein neues Suchbudget eröffnet.

Die Auswahl in `tools/manual_test_plan.json` enthält nur die neu hinzugefügten
Tests in `tests/test_isosceles_triangle_refinement.py` und
`tests/test_line_evidence_confidence.py`. Frühere Linienfälle
und bestehende, betroffene Module werden als ausgewählte `rest`-Tests geprüft.
Die vollständige Stufe `rest` und eine visuelle Kontrolle des konkreten
Benutzerbilds sind dadurch nicht ersetzt. Änderungen bleiben uncommittet.

Die Profilvarianten werden gebündelt ausgewertet; Karten und Referenzenergien
werden pro Bild vorbereitet statt pro Kandidat erneut berechnet. Eine feine
gemeinsame Translation löst Pixelzentren vor der Farbanpassung auf. Stimmen die
beobachteten Kanten bereits exakt überein, werden auch neutrale Flächenfarben
direkt angepasst, damit ein reiner Farbfehler keine Verschiebung auslöst.
Bereits ausreichend unterstützte Quellenlinien dürfen bei einem späteren
Entwurf nicht verloren gehen, auch wenn dessen Gesamtfehler besser wird.
Innerhalb der zulässigen Linienmessung darf der gewöhnliche Pixelfehler weiter
verbessert werden; die strukturellen Freigabekriterien bleiben wirksam.

Abgeschlossene Prüfung am 15. Dezember 2026: Alle 23 neuen Testfälle sowie
225 gezielt ausgewählte bestehende Tests aus elf Modulen sind bestanden.
Der Quellenfingerabdruck blieb während der abschliessenden Restauswahl
unverändert; es gab keine Protokollierungsfehler. Berichte:
`.tmp/manual-tests/20261215-191838-9ffca6c8/new/` und
`.tmp/manual-tests/20261215-191949-line-triangle-completion/summary.json`.
Die vollständige Restprüfung und die visuelle Kontrolle einer frischen
Konvertierung des konkreten Benutzerbilds bleiben ausstehend.
