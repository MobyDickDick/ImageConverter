# AC0849_M: erfolgreiche erneute Konvertierung

Nachtrag: Die nachfolgend dokumentierte Spezialbehandlung wurde durch
[allgemeine Kreis-, Linien- und Textbausteine](general_primitives_2026-12-13.md)
ersetzt. Der neue vollständige CLI-Lauf verwendet `primitive_assembly`.

Branch: `codex/ac0849-m-conversion-fix`. Änderungen bleiben uncommittet.

Die ausdrücklich erlaubte Einzelkonvertierung wurde selbst ausgeführt und
visuell am JPG kontrolliert. Der Kreis-Konverter unterstützt jetzt rechts
angesetzte Linien und mehrstellige Beschriftungen mit erhaltener Schreibweise.
Geometrie und Farben stammen aus den Rasterdaten, ohne Referenz-SVG.

Ein zweiter Blocker war die globale Symmetriebehauptung in beiden
Katalogbeschreibungen. Sie trifft auf den Text „rH“ nicht zu und führte zu
`description_scene:uncompiled_relations:symmetry`. Diese Aussage wurde nur
für AC0849_M entfernt. Die übrige Beschreibung bleibt erhalten.

Der vollständige CLI-Lauf unter `artifacts/ac0849_m_fix_review/cli_fixed`
meldet `satisfactory=true`. Das tatsächlich gespeicherte SVG wurde erneut
vermessen: Vordergrund-IoU 0.92208 (Minimum 0.85), Kantenausrichtung 0.90185
(Minimum 0.72), normalisierter MSE 0.001583 (Maximum 0.01).
Alle Qualitätsgrenzen bestanden. Es enthält native Kreis-, Linien- und
Textelemente, keine eingebetteten Rasterdaten.

Ergebnis: `artifacts/converted_images/converted_svgs/AC0849_M.svg`.
Vorschau und Messwerte: `artifacts/ac0849_m_fix_review/AC0849_M.png`
und `quality.json`. Der erste fehlgeschlagene Lauf bleibt als Diagnose erhalten;
das dabei vom CLI verschobene Original-JPG wurde zurückgelegt.

Neuer Regressionstest vorbereitet, nicht ausgeführt. Der manuelle Plan enthält
nur diesen neuen Testknoten. Bestehende Tests gehören zum Restlauf.
Ausstehend: Benutzer startet `run_tests_new.bat`, bei Grün danach
`run_tests_rest.bat`. Keine Tests, Benchmarks oder CI-Läufe gestartet.
