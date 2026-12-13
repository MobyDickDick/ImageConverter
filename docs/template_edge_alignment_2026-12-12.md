# Gerade Kanten und echte Linienkappen bei Vorlagenanpassung

Branch `codex/ac0203-m-connected-template`, Änderungen uncommittet.

Der Auftrag `cd66eac6b90c41e88762e96399ea2d50` dokumentiert die gemeldete
Verformung. Die äusseren Dreieckskanten der Vorlage sind parallel zum Griff.
Im gelieferten SVG sind sie gegensinnig gekippt; globale Spiegelsymmetrie
allein verhindert das nicht. Der Griff beginnt zudem unterhalb der Spitzen.
Die vorhandene Kontaktprüfung erlaubte wegen ihrer pauschalen Strichradien
auch bei geraden SVG-Linienenden einen unsichtbaren runden Überstand.

Die allgemeine Vorlagenprüfung erhält jetzt zusätzlich die Anzahl exakt
paralleler gerader Kanten zwischen je zwei zugeordneten Bauteilen. Die
Zuordnung bleibt unabhängig von IDs, Elementreihenfolge und Bildnamen.
Referenzparallelität wird bei normalisiertem Kreuzprodukt <= 1e-6 erfasst;
Kandidaten erhalten eine Winkeltoleranz mit Sinus <= 0.01 (etwa 0.57 Grad).
Eine gemeinsame affine Transformation erhält Parallelität. Einzelne vorher
parallele Kanten dürfen dagegen nicht gegeneinander verkippen. Dies bindet
die Anpassung aktiver Vorlagen stärker; es ist keine neue Einschränkung
für freie Rekonstruktionen ohne Vorlage. Kreise und Ellipsen liefern keine
geraden Kanten für diese Regel. Auch exakte zufällige Parallelbeziehungen
einer Vorlage werden erhalten; eine fachlich falsche Vorlage muss deshalb
gezielt deaktiviert oder korrigiert werden.

Linien mit `butt`- und `square`-Kappen verwenden für die Kontaktprüfung ihre
transformierte Strichfläche. Für `butt` wird die Fläche am Endpunkt beendet.
Runde Kappen behalten den bisherigen Distanzansatz. Geerbtes `stroke-linecap`
wird von der allgemeinen SVG-Geometrie gelesen. Die bestehenden Prüfstellen
in Suche, Vorschau und Export verwenden dieselbe Vorlagenprüfung.

Die begrenzte Wortnormalisierung versteht zusätzlich „gleichschnklig“.
Damit geht eine verlangte gleichschenklige Form bei dieser Schreibweise
nicht verloren. Beschriftungen in Anführungszeichen bleiben unangetastet.
Diese Ergänzung allein würde die Kantenausrichtung nicht absichern.

Auch die gemeldete Schreibweise „gleichschnkliche“ wird erkannt. Die
Beschreibungsprüfung liefert bekannte Wortinterpretationen mit Original,
Vorschlag und Textposition unter `wording_hints` zurück. Die GUI zeigt sie
als Hinweis zur Schreibweise, auch wenn die Rasterprüfung das Motiv nicht
erkennt. Der Benutzertext wird dabei nicht überschrieben. Zitate bleiben
ausgenommen. Die Hinweise folgen dem bestehenden begrenzten Wortnormalisierer;
sie sind keine allgemeine Rechtschreibprüfung und erfinden keine Vorschläge
für unbekannte Wörter. Neue vorbereitete Prüfungen dazu stehen in
`tests/test_description_wording_hints.py`, ebenfalls unter `new`.

Neue vorbereitete Regressionen: gerade/runde/quadratische Linienkappen,
Rotation und anisotrope Skalierung, Scherung, Kontakt an der Elternkontur,
gekippte Aussenkanten trotz erhaltener Kontakte, Schreibweise und gesicherte
SVG-Beobachtung. Nur `tests/test_line_cap_contacts.py` steht unter `new`;
die vorherige neue Testdatei gehört für diesen Auftrag zu `rest`.

Keine Tests, Konvertierungen, Renderer oder Benchmarks ausgeführt; Syntax
und JSON statisch gelesen. Ausstehend: `run_tests_new.bat`, bei Grün
`run_tests_rest.bat`, anschliessend GUI neu starten und die echte Anpassung
beurteilen. Die aktuelle Nutzerdatei im Konvertierungsordner wurde nicht
überschrieben. Eine erfolgreiche neue Konvertierung wird nicht behauptet.
