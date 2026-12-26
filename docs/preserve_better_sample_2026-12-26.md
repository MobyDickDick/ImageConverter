# Vorlage als verbindliche Qualitätsuntergrenze

## Regel

Eine technisch verwendbare Vorlage darf nicht durch eine SVG mit höherem mittlerem Pixelfehler ersetzt werden. Semantik, Kantenwerte, Modellstatus, räumliche Qualitätswerte und die Deaktivierung der Startwiederverwendung können diese Grenze nicht überstimmen. Gleich hoher Fehler ist zulässig; zusätzliche Strukturprüfungen dürfen die Übernahme weiter einschränken. Eine zurückbehaltene Vorlage erhält dadurch keine neue Modellzertifizierung.

## Verfügbarkeit und gemeinsame Prüfung

`src/imageConverterTemplateGuard.py` sichert Originaldatei und Vorlagen vor der Suche in inhaltsgebundenen Kopien. Ein Manifest bindet die Kopien an das konkrete Original. Jeder Vergleich prüft die Bindung und die Fingerabdrücke erneut. Eine fehlende, veränderte oder nicht messbare verpflichtende Vorlage blockiert die Übernahme. Unprüfbare erzeugte SVG-Dateien werden bei der Dateiprüfung mit einer `.blocked-…`-Endung zurückbehalten, statt als Ergebnis veröffentlicht zu werden.

Die Kopien überstehen Eingabeumbenennungen wie `UPLOAD.png`, isolierte Eingabeordner und das spätere Verschieben des Originals ins Archiv. Die GUI reicht den verpflichtenden Manifestpfad auch an Komponenten- und freie Suchworker weiter. Isolierte Stapelworker erhalten eigene Kopien innerhalb ihres Arbeitsverzeichnisses; der Supervisor prüft zusätzlich vor dem endgültigen Dateiaustausch und nach der Rückgabe. Die Einschränkung ihrer übrigen Referenzzugriffe bleibt bestehen.

Vorlagenquellen sind explizit geladene Vorlagen, vorhandene Projekt-/Ausgabedateien, passende Dateien im Eingabeordner unter `samples`, konfigurierte `IMAGE_CONVERTER_SAMPLE_SVG_DIRS` und beim Repository-Eingabeordner `artifacts/samples`. Die GUI sichert zusätzlich ihre ausgewählte, gegebenenfalls auf die Bildgrösse angepasste Vorlage. Geschützte Vergleichskopien werden unabhängig davon mitgeführt, ob sie als Suchstart benutzt werden. Ein vollständig neues Bild ohne vorhandene oder ausgewählte Vorlage kann weiterhin erstmals konvertiert werden.

## Abgesicherte Wege

| Weg | Schutzstellen |
| --- | --- |
| GUI-Einzelkonvertierung und Hintergrundkatalog | Sicherung vor Auswahl/Reparatur; Manifest an alle Worker; Endprüfung der tatsächlichen `result.svg` |
| Vorschau und Export | Gemeinsame Prüfung beim Abruf; bei fehlender Evidenz keine Auslieferung des Kandidaten |
| Projektablage | Endprüfung plus erneuter Vergleich mit der vorhandenen Projektdatei |
| Direkte Vorlagen-, Komponenten- und freie Konvertierung | Kontext mit gesicherten Vorlagen; gemeinsame Prüfung bei atomaren SVG-Schreibvorgängen |
| Wiederaufnahme und inkrementelle Stapelläufe | Sicherung sämtlicher vorhandener Vorlagen und Ergebnisse vor einer Checkpoint-Wiederherstellung; verpflichtende Bindung auch für wiederverwendete Ergebnisse |
| Raster-Ausweichweg bei fehlenden Abhängigkeiten | Mit vorhandener Vorlage blockiert, wenn kein Qualitätsvergleich möglich ist |
| Direkte Iterationspipeline und Stapelkonvertierung | Gemeinsamer Kontext vor Modellwahl; Prüfung beim Artefaktschreiben und nach Alias-/Canvas-Anpassungen |
| Isolierte Worker und Checkpoint-Rückgabe | Explizite Übertragung der Kopien; Prüfung vor dem Dateiaustausch und vor Checkpoint-Übernahme |
| Vorlagenübertragung, Bestliste und Grössenharmonisierung | Harte Grenze vor Übernahme; erneute Prüfung nach nachgelagerten Änderungen und nach Berichtserstellung |
| Isolierter Katalogstarter | Vorlagen vor der Eingabeisolation sichern und Manifest ausdrücklich weitergeben |
| Automatische Seed-Fortsetzung | Geschützter Export und zusätzliche Grenze gegenüber dem eingefrorenen besten mittleren Fehler |

Die gemeinsame Vergleichsmessung ist vom Suchbudget unabhängig; eine erschöpfte Suche schaltet sie nicht ab. Ihre Laufzeit bleibt Teil der verstrichenen Gesamtzeit.

## Historie und gemeldetes Beispiel

`docs/supplied_solution_regression_2026-12-06.md` dokumentiert die frühere Ausnahme für strengen Beschreibungsmodus und fremdes Inventar. Das erklärt eine bisherige Verwerfungslogik, belegt aber keinen persönlichen Benutzerauftrag. Commit `0322bd909` integriert bereits `codex/preserve-supplied-solution`. In der untersuchten Repository-Historie wurde kein Beleg für einen Auftrag gefunden, eine bildlich bessere Vorlage zu verwerfen. Frühere Chatnachrichten wurden nicht ausgewertet.

Ältere gespeicherte GUI-Aufträge zu `AC0531_1S_sia` dokumentieren eine Ablehnung wegen `logical_object_count:circle:1:0` und eine Neusuche aus der Beschreibung. Der Screenshot wurde keinem abgeschlossenen gespeicherten Auftrag eindeutig zugeordnet; der Faktor vier wurde nicht neu vermessen.

## Ausstehende Prüfung

Neue Fälle stehen in `tests/test_template_error_floor.py`, `tests/test_template_guard.py` und der neuen Testfunktion in `tests/test_sample_preview_incumbent.py`. Sie bereiten Prüfungen für vierfach höheren Fehler, fehlende/veränderte Vergleichsdaten, Eingabeumbenennung, Worker-Übergaben, direkte Einstiegspunkte, deaktivierte Startwiederverwendung und nachträgliche Ergebnisänderungen vor. Die neuen Übergabeprüfungen ersetzen Konverter und Messung durch kontrollierte Rückgaben; sie starten keine echten Worker und prüfen keine künstlichen Zeitüberschreitungen.

Bestehende Erwartungen zu den bisherigen Ausnahmen wurden angepasst und bleiben in `rest`. Die Auswahl in `tools/manual_test_plan.json` enthält ausschliesslich neue Testfälle. Keine Tests, Testkonvertierungen, Benchmarks oder CI-Läufe gestartet. Geprüft wurden nur Python-Syntax und Diff. Die spätere Bereinigung der Fehleranzeige ist im folgenden Nachtrag dokumentiert.

Ausstehend: Benutzer startet `run_tests_new.bat`, bei Grün `run_tests_rest.bat` und prüft anschliessend das konkrete Beispiel. Alle Änderungen bleiben uncommittet auf `codex/preserve-better-sample`. Die vollständige Laufzeitabsicherung ist vor diesen Prüfungen noch nicht nachgewiesen.


## Korrektur nach dem Benutzerlauf mit 40 bestandenen und drei fehlgeschlagenen Fällen

Die drei Fehlschläge betrafen denselben Rohtextvergleich. `prepare_sample` bereitet die Vorlage vor der Messung bereits sicher für die Zielzeichenfläche auf; dabei ändern sich XML-Formatierung und SVG-Wurzelattribute. Zusätzlich führte der atomare Schreiber beim Rückfall noch einmal `contain_svg` aus. Diese zweite Anpassung erfolgt jetzt für die bereits gemessene Rückfallvorlage nicht mehr. Die gemeinsame Qualitätsprüfung im atomaren Schreiber bleibt aktiv.

Die drei bestehenden Fälle vergleichen die Ausgabe jetzt exakt mit dem sicher vorbereiteten und gemessenen SVG-Stand und prüfen zusätzlich, dass die ursprüngliche Vorlagendatei unverändert bleibt. Ein neuer Regressionsfall mit überstehender Geometrie stellt sicher, dass beim Speichern kein zweites Canvas-Fitting stattfindet und die Qualitätsprüfung trotzdem einen schlechteren Kandidaten abweist.

Nur dieser neu hinzugefügte Test steht jetzt in `new`. Die bereits vorhandenen Fälle, einschliesslich der drei korrigierten, gehören zu `rest`. Nach Prüfung des abgeschlossenen Laufstatus und unter exklusiver Läufersperre wurden ausschliesslich die drei zugehörigen Fehlereinträge aus `.tmp/manual-tests/cycle-history.json` entfernt. Alle anderen Einträge bleiben bestehen; kein Fall wurde als bestanden markiert. Historische Laufprotokolle bleiben erhalten.

Von Codex wurden keine Tests oder Konvertierungen gestartet. Syntax und Diff sind statisch geprüft. Erneut ausstehend: `run_tests_new.bat`, bei Grün `run_tests_rest.bat`.
