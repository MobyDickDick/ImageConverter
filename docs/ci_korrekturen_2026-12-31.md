# GitHub-Fehler: Korrekturen und begrenzte Nachprüfung

Ausgangspunkt ist `test` bei `63b6d118e1dcda84ac21d762b23ebfa8bb52fbfd`.
Von den 18 zugehörigen PR-Workflows waren sechs erfolgreich und zwölf rot.
Mehrere Jobs meldeten dieselben Ursachen erneut, teilweise unter beiden
Betriebssystemen. Die [abgerufenen GitHub-Ergebnisse](../artifacts/test-evidence/ci-repairs-2026-12-31/github-runs.json)
halten diesen Ausgangsstand fest.

## Korrigierte Ursachen

| Ursache | Änderung |
| --- | --- |
| Auswertung findet eingefrorene XML-Eingaben nach der Archivierung nicht | `evaluation_metadata.ensure_file` stellt genau die angeforderte, hashgebundene Datei wieder her. Vorhandene lokale Änderungen werden erhalten und weiterhin durch die Manifestprüfung erkannt. Keine Neuerzeugung aus aktuellen Benutzerbeschreibungen. |
| Testprofil verändert vor der Prüfung sein eigenes Referenzarchiv | `run_pytest_profile` aktualisiert das Archiv nicht mehr automatisch und aktiviert keine vollständige Archivkonvertierung. Der vorhandene Archivstand bleibt die Referenz. |
| Wiederhergestellter Zwischenstand verliert die Beschreibungsfreigabe | Bereits der Worker-Checkpoint führt das Aussagenregister mit. Wiederherstellung bewahrt die Entwurfskennzeichnung. `pixel_pass_count` und `validated_count` werden getrennt ausgewiesen; eine ausdrücklich offene Gesamtfreigabe zählt als Entwurf. |
| Teilweise überlappende Formen werden trotz vorhandener Geometrie vollständig verworfen | Begrenzte Gruppenangaben werden mit Quellenstellen kompiliert und an nativen Silhouetten geprüft. Trennung, blosse Berührung, vollständige Enthaltenheit und falsche Gruppenzahl bestehen diese Prüfung nicht. |
| Nicht übersetzte Aussagen vernichten sonst brauchbare Kandidaten | Modellvergleich darf einen Entwurf mit ausdrücklich gespeicherten `description_gaps` behalten. Er erhält dadurch keine Modellfreigabe. Die übrigen Inventar-, Farb-, Geometrie- und Relationsprüfungen bleiben wirksam. |
| Farbausnahme in einer Formsymmetrie wird als zusätzliche Farbsymmetrie gelesen | Derselbe begrenzte Klammerparser wie bei der geometrischen Achse bestimmt den Aussagebereich. Eine echte Farbsymmetrie bleibt eine gesonderte, offene Bedingung. |
| Alttests erwarten Pixelpass als Gesamtfreigabe oder benutzen den falschen Betriebsmodus | Gemeinsame Testhilfe verlangt weiterhin bestandene Messungen beider Renderer und prüft zusätzlich die korrekte Entwurfs-/Freigabekennzeichnung. Historientest und Tests zusätzlicher Qualitätsdurchgänge wählen den unterstützten Modus ausdrücklich. |
| Prozess-Dummy passt nicht zur Speicherkontrolle | Dummy unterstützt `poll` und kurze `wait`-Intervalle. Das vollständige Bildbudget wird an den Workerargumenten geprüft. |
| Historische Berichtsfunktion verwendet noch nicht geladene Metadaten | Nur der ausdrückliche Aufruf der historischen Übersicht lädt diese Daten und synchronisiert die Berichtsbasis. Die automatische Konvertierung bleibt bei Bild und Beschreibung. |
| Kumulierte CI-Testverzeichnisse belasten das Produktions-Ergebnisbudget | Die temporären Verzeichnisse der Profilmatrix liegen unter `runner.temp`; JUnit-Berichte bleiben im bisherigen Berichtsordner. |

Der AC0812-Regressionstest besitzt jetzt eine vollständige Beschreibung seiner
Prüfgeometrie. Er hängt nicht mehr von der inzwischen geänderten Benutzerformulierung
mit einer noch nicht unterstützten relativen Drehung ab. Der Algorithmus wird
weiterhin am echten Raster geprüft. Native Modellzustände werden semantisch
geprüft, nicht über einen überholten Modellnamen im Protokoll.

## Testumfang und Nachweise

- **23 neue Fälle und 145 bestehende Fälle:** jeweils letzter gespeicherter
  Testfallbefund grün. Das ist eine inkrementelle Funktionsprüfung, keine
  Gesamtabnahme des Projekts und keine Aussage über alle erfolgreichen Katalogbilder.
- `run_tests_new.bat` vor den betroffenen Restprüfungen verwendet. In `manual_test_plan.json`
  steht ausschliesslich das neue Modul `test_ci_entry_regressions.py` unter `new`.
- Die automatische Auswahl meldete 327 betroffene Module und wurde gesperrt.
  Statt eines Gesamtlaufs wurden die Fehlerfunktionen und ihre unmittelbar
  betroffenen Prüfpfade ausdrücklich zugeordnet. Die JSON-Auswahllisten und
  `run_selected.py` verwenden den bestehenden Rest-Runner, seine Sperre und
  fünf Minuten je Fall. Sie schreiben keine vollständige Erfolgsbasis fort.
- Nach Korrekturen wurden nur die noch betroffenen Funktionen erneut geprüft.
  Ein einzelner gemeldeter Überlappungsfall lief zusätzlich als CLI-Regression
  mit unabhängiger Geometrieprüfung und beiden Renderern. Keine Variationsmatrix,
  kein Gesamtlauf, keine zusätzliche Archiv- oder Benchmarkkampagne.
- Der reale Windows-Abbruchtest scheiterte zunächst an Prozessrechten im Sandboxlauf
  und bestand anschliessend mit normalen lokalen Prozessrechten.
- Die Prüfkopie enthält auch die vorrangig verwendeten, ausdrücklich referenzierten
  SVG-Bauteile. Ein Zwischenbefund mit unvollständiger Bibliothekskopie ist durch
  die erneute Prüfung mit vollständigen Eingaben ersetzt, ohne Produktionsschwellen
  zu lockern.

[Maschinenlesbare Übersicht und Dateihashes](../artifacts/test-evidence/ci-repairs-2026-12-31/verification.json).
[Gespeicherte letzte Testfallbefunde](../artifacts/test-evidence/ci-repairs-2026-12-31/cycle-history.json).
Die bestehende Aufbewahrungsregel hat ältere Stufenordner entfernt. Deshalb
sind der letzte Zyklusbefund sowie die noch vorhandenen neuesten Stufenberichte
gesichert; frühere fehlgeschlagene Läufe werden nicht nachträglich zu grünen Läufen erklärt.

Die bestehende Ausschlusspolitik lässt den Profiltest in `test_pytest_timeouts.py`
und den Handoff-Test mit `plan_b` im Namen aus. Der erfolglose Auswahlversuch der
ausgeschlossenen Datei bleibt im Nachweis sichtbar und zählt nicht als bestandener
Test. Die Profiländerung ist durch den neuen isolierten Test abgesichert;
der ausgeschlossene Handoff-Fall wurde nicht zusätzlich gestartet.

## Grenzen und verbleibende KONS-Arbeit

Die neue Flächenprüfung umfasst teilweise überlappende, deckend gefüllte native
konvexe Formen und ausdrücklich gezählte Gruppen. Masken, Filter und nicht
übersetzte Überdeckungsbedingungen bleiben offen; daraus entsteht keine
Gesamtfreigabe. Vollständige gerichtete Überdeckung und allgemeine Farbsymmetrie
sind damit nicht als erledigt erklärt. Die offene Relationsaufgabe von KONS-03
bleibt offen.

Die parallelen Änderungen der Benutzerbeschreibungen und die neu angelegten
manuellen SVG-Vorlagen gehören nicht zu diesem Commit. Die Prüfung verwendete
eingefrorene Eingaben; diese Benutzeränderungen wurden weder zurückgesetzt noch
in die Korrektur aufgenommen.

Der Reparaturcommit verwendet `[skip ci]`, damit sein Push nicht die gesamte
PR-Matrix erneut startet. Für den neuen Commit wird deshalb kein grüner
GitHub-Gesamtlauf behauptet. `main` bleibt unverändert.
