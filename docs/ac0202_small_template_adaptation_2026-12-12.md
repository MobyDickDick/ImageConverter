# AC0202_M als Vorlage für AC0202_S

## Gespeicherter Befund

Auftrag `c5c3fc9de926411bbdb52fa283bc3d1d`, Name `AC0202_S_sia.jpg`, Ziel 25 × 20 Pixel, explizite Vorlage `AC0202_M_sia.svg`. Die Suche war aktiv: 779 unterschiedliche Geometrien und 766 unterschiedliche Rasterdarstellungen sind im gespeicherten Fortsetzungsbericht dokumentiert. Der Worker lieferte eine Verbesserung aller vier Rastermerkmale:

| Merkmal | Vorlage | Worker-Ergebnis |
|---|---:|---:|
| MSE | 0.03285316 | 0.02732845 |
| Vordergrund-MSE | 0.05081102 | 0.04303908 |
| IoU | 0.42857143 | 0.48734177 |
| Kanten | 0.53138471 | 0.59239650 |

Die GUI verwarf die Variante dennoch mit `unexpected_described_objects` und stellte die Startlösung wieder her. Der erneute Auftrag `2ff7f9c6e8b74746b5ef6e3dfb3e1650` zeigt denselben Fehler.

## Ursachen und Änderungen

1. In einer Komponentenliste wie „Ein Quadrat mit einem grauen Rand und dunkelgrau gezeichneten Diagonalen“ wurden die beiden Diagonalen nicht gezählt. Die begrenzte Inventargrammatik erkennt diese Koordination jetzt für einen eindeutig bestimmten einzelnen rechteckigen Elternkörper. Negierte Aussagen bleiben ausgeschlossen.
2. „Symmetrisch bezüglich einer horizontalen Linie“ deklarierte zusätzlich eine gezeichnete Linie. Solche Achsenbezüge werden nun bei beiden Inventarauswertungen ausgeblendet, ohne Belegpositionen oder gesondert beschriebene echte Linien zu verändern.
3. Die vorherige Anschlussregel verlangte identische Endpunktrollen. Jetzt darf ein vorhandener innerer Endpunkt bis zum Rand verkürzt werden. Nur zusätzliche sichtbare innere Endpunkte werden abgewehrt. Linien unter später gezeichneten deckenden Flächen werden für Kontaktbeziehungen an deren Füllkontur abgeschnitten. Dadurch entsteht keine Pflicht, unsichtbare Kontakte mit den darüber gezeichneten Diagonalen beizubehalten. Transparente Flächen verdecken keine Linien; Gradienten und nicht sicher deckende Farben werden konservativ behandelt.

Die vier Rastermerkmale und der unabhängige Renderer bleiben Auswahlkriterien. Der Schutz vor sichtbarem Überzeichnen des Quadrats bleibt erhalten. Unübersetzte Teile der Originalbeschreibung (z.B. die Ausnahme „Formverlauf“) werden nicht stillschweigend als vollständig geprüft bestätigt; ein verbesserter Entwurf darf mit entsprechender Warnung angezeigt werden.

## Vorbereitete Prüfungen

`tests/test_template_size_adaptation.py` mit echten Eingabedateien und dem bereits gespeicherten verbesserten Worker-SVG unter `tests/fixtures/template_size_adaptation`: vollständiges Inventar, abstrakte Achsen, Endauswahl und Export mit echten Qualitätsmessungen, erlaubte Reparatur eines zu langen Griffs, verborgene Überlappung unter deckenden Flächen, transparente Flächen sowie Negationen. Die bestehenden Kontakt-/Überzeichnungsregressionen bleiben ebenfalls unter `new`.

Keine Tests oder Konvertierungen für diesen Auftrag gestartet. Die einmalige Ausführungserlaubnis wurde für den vorherigen Auftrag genutzt. Nur AST-/JSON-Syntax und Diff statisch geprüft. Ausstehend: `run_tests.bat new`, bei Grün `run_tests.bat rest`. Danach Webserver neu starten und M→S erneut konvertieren. Änderungen bleiben uncommittet; bestehende Aufträge und produktive SVGs wurden nicht verändert.
