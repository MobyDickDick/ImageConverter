# KATALOG-01: Umsetzung zur manuellen Prüfung

Branch: `codex/katalog-01-quality-status`. Änderungen uncommittet.

Die vorbereitete Runnerkorrektur bleibt erhalten. GUI-Export und Diagnose
verwenden jetzt dieselbe Statusdefinition und die vorhandenen beiden
Renderer samt unveränderten Diagnosegates. Ein bekannter Fehler bedeutet
`failed`, eine fehlende/fehlerhafte Renderermessung `unverified`, eine
fehlende Ausgabe `no_export`. Nur zwei bestandene Prüfungen ergeben `passed`.
Dies ist keine unabhängige vollständige Fachabnahme.

Der GUI-Snapshot bewertet die tatsächlich durch `export_file` ausgewählte
Datei, einschliesslich Vorlage oder Seed-Wiederholung. Er liefert
`export_quality`, `export_sha256` und `preview_sha256`. Abweichende Hashes
kennzeichnen unterschiedliche Stände; ein alter GUI-Erfolg wird bei nicht
bestandener Exportprüfung als Warnung angezeigt. Die Bewertung wird pro
SVG-Inhalt, Quellbildinhalt und Beschreibung im laufenden Prozess gecacht.
Die Suchbewertung und ihre Budgets bleiben unverändert. Die erste Anzeige
eines neuen Exportstands kostet zusätzlich zwei Renderermessungen; dieser
Aufwand muss bei der späteren Nutzenabnahme mitgezählt werden.

## Vorhandener Fallvergleich (keine neuen Messungen)

| Fall | MuPDF-IoU | librsvg-IoU | gemeinsamer Status |
|---|---|---|---|
| AC0100_L | 0,86094 | 0,77424 | failed |
| AC0881_M | 0,89785 | 0,81622 | failed |

Quelle: `diagnostics_40_run_review_2026-12-13.md`. Grenze unverändert 0,85.
AC0521_L, GE9001_2M und z_200 bleiben Bestandskontrollen; ihre bisherigen
Ergebnisse werden nicht verändert oder als neue Messungen ausgegeben.

## Ausstehend

Keine Tests, Konvertierungen, Benchmarks oder CI gestartet. Zuerst
`run_tests_new.bat`, bei Grün `run_tests_rest.bat` durch den Benutzer.
Neue Policytests sind in `new`; bestehende Runner-/GUI-Tests bleiben `rest`.
Die vorbereitete Runnerkorrektur ist weiterhin nicht abgenommen.
GUI-Vorschau und heruntergeladene SVG manuell anhand der Hashes vergleichen,
einschliesslich Vorlagenexport, Ergebnisexport und Seed-Wiederholung.
Fehlenden librsvg-Renderer sowie fehlende Ausgabe kontrollieren.

KATALOG-06 bleibt offen: gepaarte Wiederholungen, zusätzliche vorab
festgelegte zulässige Familien, vollständige Herkunft und Gesamtzeitmessung
sind hier noch nicht implementiert. Kein realer Qualitätsgewinn oder
vollständiger Paketabschluss behauptet.
