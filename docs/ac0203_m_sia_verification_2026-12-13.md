# AC0203_M_sia: Abbruch und aktuelle Prüfung

Branch: `codex/ac0203-m-sia-hang`; Änderungen bleiben uncommittet.

Die beiden letzten gespeicherten GUI-Aufträge `d4d9f7eec65946d29b707accfc712b6e`
und `d262fec217f64ed6b85905e99b6dd57a` brachen nach 18 bzw. 18,5 Sekunden mit
`local variable 'initial_svg' referenced before assignment` ab. Der lokale
Webserver lief seit 09:52:51, vor dem letzten Korrekturcommit um 10:01:29.
Der aktuelle Compiler verarbeitet dieselbe Beschreibung ohne diesen Fehler.
Nach Prüfung, dass keine GUI-Konvertierung lief, wurde der Server neu gestartet.

Die Wiederverwendung eines laufenden Servers prüfte bislang nur Fähigkeiten,
nicht den geladenen Code. Eine beim Modulimport eingefrorene SHA-256-Kennung
der Python-Quellen wird jetzt über `/api/config` gemeldet. Ein erneuter Start
warnt bei abweichender oder fehlender Kennung ausdrücklich vor inaktiven
Korrekturen und nennt die beiden Neustartbefehle. Laufende Aufgaben werden
dadurch nicht automatisch beendet.

Mit ausdrücklicher Benutzer-Ausnahme selbst ausgeführt:

- Originalquelle, Vorlage und Beschreibung aus dem letzten fehlgeschlagenen
  Auftrag durch `src.imageConverterSample`, 120 Sekunden, identischer Seed
  `7898767389188408802`. Reguläres Ende nach 120,02 Sekunden, Exitcode 0,
  557 Bewertungen, davon 487 in der fortgesetzten Suche; kein Scope-Absturz.
  83 Restfehler-Skalierungsvorschläge, davon keine Verbesserung übernommen.
- Ergebnis vorhanden, aber **Qualitätsabnahme nicht bestanden**:
  `primitive_relation:description_scene:broken_vertical_symmetry`,
  Foreground-IoU 0,5476, Edge-Alignment 0,4942. Dies belegt die behobene
  Ablaufblockade, keine gelungene Bildrekonstruktion.
- Neun gezielte Regressionen bestanden: neue Server-Kennungsfälle,
  `test_search_start_scope.py` und bestehende Server-Warnungsfälle.
- `git diff --check` ohne Fehler.

Unveränderte Testartefakte liegen unter `.tmp/ac0203-check/`: `refined.svg`,
`refined.json`, `console.log`, Beschreibung und Neustartprotokolle. Die
bestätigte Projekt-SVG und die historischen Aufträge wurden nicht ersetzt.

Nur `tests/test_server_source_revision.py` gehört im aktualisierten manuellen
Plan zu `new`. Bestehende Fälle gehören zu `rest`. Ausstehend sind die
vollständigen Benutzerläufe `run_tests_new.bat` und danach bei Grün
`run_tests_rest.bat` sowie die visuelle Qualitätsabnahme. Keine CI ausgelöst.
