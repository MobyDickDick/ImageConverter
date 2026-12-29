# Prüfung der letzten Korrekturen auf Nebenwirkungen

Arbeitsbranch: `codex/review-search-regressions`, Änderungen uncommittet.
Keine Tests, Testkonvertierungen, Benchmarks oder CI-Läufe gestartet.

## Gefundene und korrigierte Nebenwirkungen

- **Zu breite Umleitung spezialisierter Formen.** `translation_status=bounded`
  beschreibt die Übersetzung und beweist nicht, dass der allgemeine Konstruktor
  zusätzliche native Topologie projizieren kann. Die strikte Umleitung schliesst
  jetzt dedizierte Ventil-/Rahmen-/Komponentenverträge, native Zusatzrelationen,
  nicht projizierte `inside`-Beziehungen und nicht unterstützte scoped Achsen aus.
- **Unvollständig übersetzte Füllungsfarben.** Der allgemeine Farbvertrag kennt
  derzeit Rot als benannte Füllungsfamilie. Beschreibungen mit beispielsweise
  grünem oder hellgrauem Hintergrund erzwingen deshalb nicht den neuen Weg.
  Konkret würde die bisherige Umleitung den bestehenden Test für
  AC0304_2L_sia und dessen erwarteten nativen Kreis-Dreieck-Fitter umgehen.
  Diese Beschreibung behält nun ihre bestehende native Konkurrenzreihenfolge.
  Der vorhandene Test wurde nicht abgeschwächt oder auf einen anderen Fitter
  umgeschrieben.
- **Vertauschte Füllungen nach Permutation gleichartiger Objekte.** Kanonische
  Deklarationskennungen bleiben für Farbvorgaben und freie Parameter stabil.
  Die Inferenz nutzt nur vollständige Nummerierungen; eine beliebige Kennung
  wie `circle_7` bei einem einzigen Objekt wird nicht als achte Deklaration
  missverstanden. Eigene Objektkennungen bleiben unterstützt.
- **Negierte Farben wurden positiv interpretiert.** „Ohne grauen Rand“,
  „mit keinem weissen Rand“ und „keine rote Füllung“ dürfen nicht die gerade
  ausgeschlossene Farbe bzw. eine positive Füllung erzwingen. Die lokale
  Polaritätsprüfung verhindert diese Fehlinterpretation. Das erweitert nicht
  den unterstützten Freitextumfang um beliebige negative Farbverträge.
- **Journalwerte waren unnötig gerundet.** Neue Populationsjournale speichern
  vollständige Parameterwerte. Die nachträgliche Identitätsprüfung soll nicht
  allein an Rundung auf acht Nachkommastellen scheitern. Alte, nicht exakt
  reproduzierbare Beobachtungen bleiben ausgeschlossen.

## Kontrolle der vorbereiteten Tests

Die vorbereiteten Module `test_ac0301_search_path.py`,
`test_ac0301_critical_review.py` und `test_shared_primitive_paint.py` wurden
statisch gelesen: Parameterindizes, Fixtures, Monkeypatches, erwartete
Validatorfehler, GUI-Rückfälle und Modulimporte wurden mit dem Implementierungspfad
abgeglichen. Die neuen bisherigen Fälle verwenden SVG-Konstruktion und Validatoren;
Renderer/Optimierer sind ersetzt oder werden nicht erreicht. Der Suchtest mit
ungültigen Starts ersetzt zusätzlich die Hypothesen und endet ohne Rendering.
Es wurde insbesondere kein `pytest --collect-only` gestartet.

Die neue Datei `tests/test_search_regression_review.py` ergänzt Gegenbeispiele
für andere Formen, dedizierte Verträge, unprojizierte Innenbeziehungen, negierte
Farben, zwei verschieden gefüllte Kreise nach Umordnung, freie Parameter anderer
Grundformen und benutzerdefinierte Objektkennungen. Sie prüft auch den tatsächlichen
Katalogtext von AC0304_2L_sia, ohne dessen Rasterbild zu konvertieren.

Nur diese in der aktuellen Aufgabe neu hinzugefügte Datei steht in Stufe `new`
von `tools/manual_test_plan.json`. Alle zuvor vorbereiteten Fälle gehören zu
`rest`. Die Testhistorie enthielt keine passenden Fehlereinträge; nichts bereinigt.

## Prüfstand und Grenzen

AST-Syntaxprüfung aller 20 geänderten/neuen Python-Dateien und abschliessend
nochmals der hier bearbeiteten Dateien; `git diff --check` ohne Befund.
Keine Anwendungsmodule für diese Syntaxprüfung importiert und keine Tests ausgeführt.

Die bekannten konkreten Nebenwirkungen wurden korrigiert. Eine statische Prüfung
kann die Laufzeitprüfung der geänderten Dispatcher, Suchpfade und GUI-Übernahme
nicht ersetzen. `run_tests_new.bat`, danach bei Grün `run_tests_rest.bat` und die
erneute Konvertierung bleiben ausstehend.
