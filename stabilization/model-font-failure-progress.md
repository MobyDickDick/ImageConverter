# Fortschritt der Modell- und Schriftfehlerbereinigung

Ausgangsbasis: [vollständige eingefrorene Fehlerliste](2026-12-21-frozen-test-baseline.md), Commit `4c7500ab3`.

Die historische Ausgangsliste bleibt unverändert. Statusangaben unten beschreiben gezielte Nachprüfungen; sie ersetzen keinen abschliessenden regulären Gesamtlauf.

| Gruppe | Stand |
|---|---|
| G01 – Gemeinsame Ausrichtung und Erhalt der Vorlagenteile | 37 gezielte Prüfungen grün; erneute CI-Prüfung ausstehend |
| G02 – Vergleich und Auswahl von Vorlagenkandidaten | Gezielter Kreuzpanel-Test lokal grün; ursprünglicher CI-Fehler noch nicht durch neue CI geschlossen |
| G03 – Katalogbeschreibung und veraltete Texterwartungen | offen |
| G04 – CMD-Start/Stop und Python-Testumgebung | 35 Server-Tests lokal grün; eigener Commit, noch nicht gepusht |
| G05 – Startfilter und Topologie-Reihenfolge | offen |
| G06 – GUI-Ausgabe ohne vollständigen Modellnachweis | offen |
| G07 – Flammenmodell und Katalogvergleich | offen |
| G08 – Kurzbeschriftung: Zeitüberschreitung | offen |
| G09 – Quadratische Beschriftung: Zeitüberschreitung | offen |
| G10 – Geometriesuche und zeitabhängige Fortschrittserwartung | offen |
| G11 – Dreiecksbadge und Populationssuche | offen |
| G12 – Radialmodell: Routenvertrag | offen |
| G13 – Radialmodell: fehlender vollständiger Nachweis | offen |
| G14 – GUI-Meldung nach erfolgreicher Vorlagenkorrektur | offen |
| G15 – Zickzack: eingefrorene beschnittene Fälle | offen |
| G16 – Gemischte Strichrollen und Symmetrie beim Suchstart | offen |
| G17 – Referenzen und unabhängige Exportprüfung | offen |
| G18 – Hausmodell: plattformabhängiger vollständiger Nachweis | offen |
| G19 – Archiv-Sammelprüfung im bestehenden CI | offen |
| G20 – Attributions- und Ablationskontrollen | offen |
| G21 – Gemeinsame Strichbreite bei Vorlagen- und Vektorsuche | offen |
| G22 – Dreiwegeventil: Auto-Routing und Suchdauer | offen |
| G23 – Dreiflügel-Kreis: Kontaktrelation und GUI-Abschluss | offen |
| G24 – Anonymer GUI-Upload: unabhängige Bildqualität | offen |

## G01: ursprüngliche Reserve für gemeinsame Ausrichtung wiederhergestellt

Die Verkürzung des Ausrichtungsanteils von 75 auf 50 Prozent liess kurze Suchläufe abbrechen, bevor eine gemeinsame Drehung oder Spiegelung ausreichend angepasst war. Nachfolgende Suchwege konnten dadurch native Vorlagenteile verändern oder die erforderliche Qualität verfehlen. Die ursprünglichen 75 Prozent des verbleibenden Bildbudgets sind wiederhergestellt; die übergeordnete Bildfrist bleibt dieselbe.

Nachprüfung: **27 Tests in `tests/test_sample_orientation.py` und 10 Tests in `tests/test_sample_alignment.py` bestanden**. Darunter sind alle vier G01-Ausgangsfehler, beide realen GUI-Wege und der zuvor im CI gemeldete Kreuzpanel-Vergleich. Alle wurden mit maximal fünf Minuten je Test ausgeführt. Der Quellfingerabdruck vor und nach dieser Prüfung ist identisch: `af162af6be31a4a2670db8248ef4da602c4dc6cda138476ba5b66d5eedb28727`.

Keine neuen Testfälle hinzugefügt; bestehende Fälle gehören zu `rest`. Die vier zugehörigen alten Fehleranzeigen wurden bei inaktivem Testlauf entfernt; danach wurden die bestandenen Ergebnisse ausschliesslich durch die tatsächliche Wiederholungsprüfung eingetragen. Andere Fehleranzeigen bleiben bestehen. Die vollständigen lokalen Nachweise liegen unter `.tmp/group-fixes/G01/`.

Noch ausstehend: neue plattformübergreifende CI-Prüfung für G01/G02, Bearbeitung der übrigen Gruppen und ein abschliessender regulärer Gesamtlauf. Es wird noch kein vollständig grüner Gesamtstand behauptet.

## G04: CMD-Integration verwendet den getesteten Interpreter

Der isolierte Checkout besitzt keine eigene `.venv`. Der CMD-Starttest fiel deshalb auf ein anderes `python` aus `PATH` zurück, dem die geprüften Abhängigkeiten fehlten. Nur die Umgebung dieses bestehenden Integrationstests setzt nun das Verzeichnis von `sys.executable` an den Anfang von `PATH`. Die realen CMD-Start-/Stop-Skripte und sämtliche Serverprüfungen bleiben unverändert.

**Alle 35 Tests in `tests/test_catalog_quality_server.py` bestanden**, darunter tatsächlicher Start und Stopp des Webservers. Quellfingerabdruck vor/nach der Prüfung identisch: `1fca16f224e97059f5723321db991e801ee24018c65d1f2e188b083ea5055143`. Der einzelne korrigierte historische Fehler wurde vor dem Test bei freier Testsperre entfernt; sein neues positives Ergebnis stammt aus dem echten Wiederholungslauf. Keine neuen Testfälle; Auswahl `new` bleibt leer. Lokale Nachweise: `.tmp/group-fixes/G04/`.
