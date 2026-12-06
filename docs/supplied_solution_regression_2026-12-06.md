# Korrektur der beiden Fehler beim Erhalt einer Startvorlage

## Ausgelesener Lauf

`.tmp/manual-tests/20261206-175936-f3782d09/new/summary.json` meldet
384 bestandene, zwei fehlgeschlagene und einen übersprungenen Test. Der
Fingerabdruck ist vor und nach dem Lauf gleich. Beide Fehlschläge betreffen
`test_reported_original_preserves_the_supplied_solution_in_real_gui_worker`,
einmal im Profil `quick`, einmal in `explore5`.

Der gespeicherte Traceback belegt eine Bildregression: Der gemeinsame
Vergleichswert beträgt für die Vorlage etwa 0,10025, für die Ergebnisse
etwa 0,24538 beziehungsweise 0,24374. Kleiner ist besser. Die konkrete
Beschreibungsfehlermeldung der Vorlage steht nicht im vorhandenen Traceback;
der Test schreibt künftig zusätzlich einen Vergleichsbericht und zeigt ihn
bei diesem Fehler direkt in der Assertion an.

## Allgemeiner Fehler und lokale Korrektur

`retain_best_preview` schützte die Bildqualität einer Startvorlage nur bei
vollständig bestandener Beschreibungsprüfung. Eine neue oder strengere
Relationsprüfung konnte den Schutz deshalb abschalten. Anschliessend durfte
ein beschreibungskonformer, aber bildlich deutlich schlechterer Entwurf die
Vorlage verdrängen. Die neuen Symmetrieverträge treffen auf diesen alten
Widerspruch zwischen Bild- und Beschreibungstreue.

Im Modus für beschreibungsgeführte Entwürfe wird eine aktivierte und hinsichtlich
des zulässigen Inventars verwendbare Startvorlage nun auch bei einer offenen
Beschreibungsprüfung als Bild-Untergrenze geführt. Ersatz benötigt weiterhin
eine Verbesserung der primären Bildmerkmale und des unabhängigen Renderers.
Die Beschreibungsfehlermeldung bleibt erhalten; die Vorlage bekommt keinen
vollständigen Pass. Die Endprüfung wird nicht gelockert.

Deaktivierte, fehlende oder im Inventar unzulässige Vorlagen erhalten diesen
Schutz nicht. Der strenge Beschreibungsmodus behält seine bisherige Ablehnung
abweichender Vorlagen. Eine bereits im Bild verbesserte und entsprechend
geprüfte Alternative darf weiterhin gewinnen. Die hochgeladene Vorlage wird
bei der abschliessenden Kandidatennormalisierung nicht mehr verändert.

## Vorbereitete Prüfung

Sechs zusätzliche Fälle im bereits vollständig unter `new` ausgewählten
`tests/test_sample_history_contract.py` prüfen die Ergebnisübernahme mit
vorgegebenen Messwerten: schlechtere Bildmerkmale, allein schlechterer
unabhängiger Renderer, tatsächlich besserer Zwischenstand, fremdes Inventar,
deaktivierter Start und strenger Beschreibungsmodus. Beide bisherigen
Integrationstests und ihre Qualitätsgrenzen bleiben bestehen.

Die Änderungen sind uncommittet auf `codex/preserve-supplied-solution`.
Keine Tests, Testkonvertierungen, Benchmarks oder CI-Läufe wurden gestartet
oder abgewartet. Die statische Diffprüfung ersetzt den ausstehenden erneuten
Benutzerlauf nicht: zuerst `run_tests.bat new --report`, bei Grün danach
`run_tests.bat rest --report`.
