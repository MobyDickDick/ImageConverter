# AC0202_L_sia: Griff endet am Rand statt im Quadrat

## Reproduzierter Fehler

Echte Eingaben aus Auftrag `d946d1c609444fb6b5a9468bf274377c` liegen unter `tests/fixtures/template_connector`. Die Vorlage ist aktiv (`sample_explicit=true`, `use_current_svg=true`); die vorherige Auswahlkorrektur allein behebt diesen Fall nicht.

Der fehlerhafte Griff reicht im gespeicherten Entwurf bis zur Mitte des Quadrats und wird nach diesem gezeichnet. Der Entwurf gewinnt trotzdem die globale Rasterbewertung: MSE 0.00601962 gegenüber 0.03417329 der Vorlage. Auch der unabhängige Renderer bevorzugt seine Rasterähnlichkeit. Ein Rendererfehler wurde damit nicht nachgewiesen; die Renderer wurden für diesen Fix nicht geändert. Gute globale Rasterwerte beweisen keine korrekten Anschlüsse.

## Allgemeine Korrektur

`TemplateTopology` prüft zusätzlich, welche Linienenden am Rand bzw. deutlich innerhalb geschlossener Formen liegen. Die Strichbreiten und Transformationen werden in dargestellten Pixeln berücksichtigt. Die Zuordnung erfolgt nach Formarten und Geometriebeziehungen, unabhängig von SVG-IDs und Reihenfolge. Ein zuvor aussen/randnah liegendes Griffende kann nicht als inneres Linienende ersetzt werden. Beabsichtigte innere Linienenden aus der Vorlage bleiben zulässig. Die vorhandenen Schutzstellen in Suche, Checkpoints, Vorschau, Endauswahl und Download verwenden dieselbe Prüfung. Verschieben, Drehen und Skalieren der gesamten Anordnung sowie Längenänderungen bei erhaltenem Anschluss bleiben möglich.

Bei den ausgeführten Tests wurde ausserdem ein bestehender Fehler im Beschreibungsparser sichtbar: Die gebeugte Angabe „einer vertikalen Symmetrieachse“ wurde für Dreieckgruppen nicht erkannt. Die Flexion und die bereits unterstützte Schreibvariante „gleichsschenklig“ werden jetzt mit ursprünglichen Belegpositionen verarbeitet.

## Ausgeführte Prüfungen (einmalige Erlaubnis des Benutzers)

- Erster fokussierter Lauf: 21 bestanden, 1 Fehler im Symmetrieparser; korrigiert.
- Angrenzende fünf Testmodule: 130 bestanden, 2 Fehler wegen alter Erwartungen zur Deaktivierung hochgeladener Vorlagen. Die Tests prüfen jetzt ausdrücklich `sample_disabled`, während `use_current_svg=false` nur automatische Wiederverwendung abschaltet.
- Abschliessender fokussierter Lauf inklusive aller korrigierten Fälle, echter SVG-Dateien und Symmetrieprüfungen: **73 bestanden**. JUnit: `artifacts/evaluation/connector_verified_2026-12-12/targeted-tests.xml`.
- Echte isolierte Vorlagenkonvertierung, 15 Sekunden, ursprünglicher Seed: gültiges SVG erzeugt; Anschlussprüfung bestanden; MSE 0.03268559 gegenüber 0.03417329. Kein Rastergate-/Modellfreigabeversprechen. Ergebnis und Kurzbericht im selben Evidenzordner.
- Die GUI-Auswahlregression verwendet echte Rastermessungen: Der alte fehlerhafte Entwurf hat den besseren MSE, wird dennoch vor Vorschau/Download verworfen; bei Endauswahl bleiben die Vorlagenbytes erhalten.

Die Module `tests/test_template_connector.py`, `tests/test_template_contacts.py` und die bereits zugehörigen Vorlagenprüfungen sind in Stufe `new` eingetragen. Gesamte Stufen `new` und `rest` wurden nicht ausgeführt. Änderungen bleiben uncommittet. Produktive Projekt-SVGs und vorhandene Aufträge wurden nicht überschrieben. Ein laufender Server muss zum Übernehmen geänderter Python-Module neu gestartet werden.
