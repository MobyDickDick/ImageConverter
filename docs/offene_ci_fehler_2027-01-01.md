# Offene CI-Einzelfehler: Korrektur und gezielte Abnahme

Arbeitsbranch: `test`. Der angeforderte Commit `58c9e3bbe` wurde unverändert mit `[skip ci]` nach `MobyDickDick/ImageConverter:test` gepusht. Die folgenden Korrekturen beziehen sich auf die offenen Punkte des [vorherigen Berichts](github_ci_reparaturen_2027-01-01.md).

## Ergebnis

29 neue Regressionen und 72 bestehende Fälle aus 26 gezielt ausgewählten Testfunktionen sind auf Windows grün. Parametrisierte Varianten blieben Teil ihrer jeweiligen Funktion. Dazu gehören vollständige überwachte CLI-Konvertierungen von `fused_05`, `visibility_02`, `visibility_05`, `reference_02` und `reference_05` mit dem ursprünglichen Seed 17 und unverändertem Fünf-Sekunden-Budget. Die Ausgaben bestehen unabhängig gemessene Qualität, native Objektprüfung und lokale Regionsprüfungen; Zugriff auf Referenzvektoren bleibt verboten.

Die acht gespeicherten Ergebnisdatensätze des vorhandenen Fallback-GitHub-Artefakts `18393495805` wurden erneut unabhängig geprüft, ohne neue Konvertierungen oder eine Ablationsmatrix zu starten. Der ursprüngliche Pixelpass mit Status `draft` bleibt ausdrücklich ein nicht freigegebener Entwurf.

## Ursachen und Korrekturen

### Enthaltensein und ausdrücklich benannte Tiefe

Die allgemeine Überdeckungsprüfung verlangte auch von der ausdrücklich vollständig enthaltenen kleinen Form eine partielle Überdeckung. Dadurch wies sie geometrisch korrekte Szenen zurück. Die geschlossene Sichtbarkeitsgrammatik wird jetzt als Bestandteil der gemeinsamen Relation gespeichert. Die Prüfung rekonstruiert Kreise/Rechtecke, Farben, Konturen und Zeichenreihenfolge aus der tatsächlichen SVG-Geometrie, unabhängig von Erzeuger-IDs. Vollständiges Enthaltensein ist ausschließlich über die dazugehörige ausdrückliche Beziehung zulässig. Vertauschte Zeichenreihenfolge bleibt ein Fehler.

### Laufzeit bei kurzen Aufträgen

- Der öffentliche Konverter und sein Legacy-Runtime-Modul importierten Hilfsmodule sämtlicher Verarbeitungspfade bereits beim Start. Unbenutzte Routen werden jetzt erst bei Zugriff geladen. Python übernimmt weiterhin die Importsperre; Attributänderungen und Modul-Dictionaries erreichen das echte Modul. Bestehende Laufzeitbindungen, Renderer-Fehlerpfade und konkurrierende erste Zugriffe sind geprüft.
- Der gemessene Konverterimport sank auf diesem Windows-System von etwa 2,94 Sekunden auf etwa 0,54 Sekunden im abschließenden Beleg; eine frühere Messung des korrigierten Stands lag bei 0,42 Sekunden. Das sind Einzelmessungen der konkreten Ursache, keine allgemeine Laufzeitzusage für alle Systeme.
- Identische Beschreibungstexte werden pro Prozess begrenzt übersetzt und für jeden Aufrufer tief kopiert. Der Cache enthält keine Pixel, angepassten Geometrien oder Katalogzustände. Große Texte umgehen den Cache.
- Verbotene Zeichenreihenfolgen werden vor ihrer Rasterbewertung ausgefiltert. Die Sichtbarkeitsprüfung betrachtet dieselben Überlappungspixel in einem begrenzten Ausschnitt statt Vollbildmasken. Mindeststützung, Farbtoleranz und notwendiger Pixelanteil bleiben unverändert. Ein Vergleich mit dem bisherigen Vollbildverfahren prüft auch beschädigte Überlappungen.
- Bereits geometrisch auf den Bildrand begrenzte native Szenen enthalten den vorhandenen exakten Viewport-Nachweis. Dadurch entfallen redundante erweiterte Randmessungen. Kleinere Clips, CSS-Übersteuerung, doppelte IDs und Transformationen bleiben durch bestehende Gegenproben abgesichert.
- Die analytische Szenenregistrierung verfeinert unsichere Geometrie vor bereits gemessenen Farben, über die vorhandenen Schrittweiten hinweg. Der gewählte Seed bestimmt weiterhin die Reihenfolge innerhalb der Gruppen. Andere Fitter behalten den bisherigen Standardablauf. Zeit-, Render-, Objekt- und Qualitätsgrenzen werden nicht erhöht oder gelockert.

### Fallback-Zertifikat

Die Auswertung leitete `model_confirmed` allein aus `search_satisfactory` ab. Seit der Trennung von Pixelpass und freigegebener Beschreibung konnte damit ein gespeicherter Entwurf fälschlich als bestätigtes Modell erscheinen; anschließend scheiterte das verlangte `validated`-Zertifikat.

Die Zustände werden jetzt ausdrücklich unterschieden. Ein freigegebenes Modell erfordert passenden Status und Gesamtfreigabe. Ein nativer Pixel-Entwurf bleibt `draft` mit Gesamtfreigabe `false`. Beide nativen Belegarten benötigen unveränderte Bild-/SVG-Hashes und eine positive Anzahl vollständiger Validierungen. Unbestätigte Kompatibilitätsentwürfe behalten ihren separaten Prüfpfad. Die unveränderten unabhängigen Pixel-, Detail-, Objekt- und Referenzzugriffsprüfungen laufen weiterhin. Manipulierte Hashes, Freigaben oder Validierungszahlen werden abgewiesen.

### Testauswahl auf Funktionsebene

Die statische Zuordnung erkennt auch explizit benannte, erst bei Bedarf geladene Module. Eine reine Routen-Deklaration macht dabei keine unbeteiligten Funktionen abhängig; tatsächliche direkte und transitive Aufrufe bleiben erfasst. Eine Regression belegt die Auswahl einer betroffenen Testfunktion bei gleichzeitigem Ausschluss ihres unbeteiligten Nachbarn. Der bestehende echte Testworker führt weiterhin nur die ausgewählten Parametrisierungen aus.

## Prüfverfahren und Belege

Die automatische Planung war mit 377 betroffenen Modulen gesperrt. Es wurde kein Gesamtlauf als Ersatz gestartet. Nach grüner New-Stufe liefen ausschließlich die 26 vorbereiteten Bestandsfunktionen über den normalen manuellen Läufer einschließlich Testsperre, Stufengate und 300 Sekunden je Test. Eine erfolgreiche Gesamt-Testbasis wurde daraus nicht fortgeschrieben. Neue Regressionen stehen im neuen Modul `tests/test_open_ci_failures.py` sowie ausschließlich in der neuen Funktion `tests/detailtests/test_function_impact.py::test_deferred_route_imports_keep_transitive_function_selection` des gemischten bestehenden Moduls.

Quellen und Eingaben wurden für die Tests eingefroren. Der abschließende Hashvergleich bestätigt identische geprüfte eigene Produkt-, Test- und Fixture-Dateien. Währenddessen wurden GUI-Dateien und die gemeinsame `tools/manual_test_plan.json` parallel bearbeitet. Diese fremden Änderungen bleiben unangetastet und werden nicht mitcommittet. Der tatsächlich verwendete Testplan liegt unverändert bei den Belegen; seine Ausschlussregeln stimmen mit der gemeinsamen Liste überein.

Lokale, nicht eingecheckte Belege: `artifacts/test-evidence/open-ci-2027-01-01/`. Enthalten sind endgültige New-/Rest-Ergebnisse, Funktionsauswahl, getesteter Plan, Dateihashes, Importzeitspur, frühe Fehlernachweise und die unabhängig nachgeprüften Fallback-Datensätze samt ursprünglichem GitHub-Artefakt. Zugehörige Fehlereinträge wurden nur bei freien Testsperren geprüft; es waren keine alten passenden Fehlereinträge im Arbeitsverzeichnis zu entfernen. Keine Fehler wurden ersatzweise als bestanden markiert.

Es wurde kein Gesamttest, keine neue Benchmark-/Archivkampagne und kein GitHub-CI-Lauf gestartet. Historische rote GitHub-Jobs werden durch lokale Korrekturen nicht nachträglich grün. Die erneute Remote-Abnahme bleibt ausstehend; der neue Commit behält `[skip ci]`.
