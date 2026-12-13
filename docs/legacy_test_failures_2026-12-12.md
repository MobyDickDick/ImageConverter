# Bereinigung der gespeicherten Testfehler

## Ausgangslage und Aussagegrenze

Benutzerauftrag umfasst ausdrücklich den rest-Lauf vom 10.12.2026 (`20261210-073852-8219cb68`): 7844 bestanden, 59 übersprungen, 50 fehlgeschlagen und 8 nach fünf Minuten blockiert. Hinzu kommen zwei fehlgeschlagene neue Tests vom 12.12. (`20261212-204218-44e6920c`). Alle 58 alten Befunde mit ursprünglichem Logpfad und Zuordnung stehen in `legacy_test_failure_audit_2026-12-12.json`. Keine dieser Zuordnungen ist ein neuer Testnachweis.

## Änderungen dieses Auftrags

- Vollständig beschriebene native Konstruktionen (Ventile, Kreis-/Linien-Szenen, Pfeile, ausgeschnittene Diagonalflächen, Quadratgriffe usw.) dürfen nicht von einer nur teilweise übersetzten generischen Szene verdrängt werden. Der GUI-Dispatcher berücksichtigt vorhandene vollständige Verträge und deklarierte Quadratgriff-IRs. Im CLI konkurrieren vorhandene native Modelle wieder vor einer nur implizit gewählten freien Rekonstruktion. Explizite freie Exploration bleibt verfügbar. Sämtliche Modell-, Inventar- und Rasterprüfungen bleiben erforderlich.
- Ausgeschnittene und doppelt ausgeführte Diagonalen verwenden auch bei Inventar- und Szenenprüfung die bestehende native Prüfung. Deren Linien sind keine vollständigen Ecke-zu-Ecke-Segmente. Die bisherige zusätzliche generische Prüfung erzeugte widersprüchliche Geometrieanforderungen. Noch unübersetzte zusätzliche Aussagen werden weiterhin nicht als bestanden bestätigt.
- Geometrische Entwurfssuchen persistieren das Suchjournal unter `output/search`, und die GUI übernimmt dessen Diagnose auch ohne akzeptierbares SVG. Tests akzeptieren beide tatsächlichen Abschlussereignisse der Worker, statt nur eines Backendnamens.
- Eine bei Ablauf des Suchbudgets abgebrochene Bauteil-Überlappungsmessung verwirft den späten Versuch, ohne die gesamte Zusammenstellung mit einer Ausnahme abzubrechen. Andere Renderfehler werden weiterhin weitergereicht.
- Import-Retry-Test isoliert die beiden simulierten Paketpfade statt auf Windows einen Linux-Bundlepfad als automatisch ladbar vorauszusetzen.
- Orientierungstest erlaubt Farboptimierung, prüft aber weiterhin native Identität, Geometrie, vollständige Beschreibung und Rastergates.
- Zwei echte Registrierungsfälle erschöpften im alten Bericht nach 5.609 bzw. 5.391 Sekunden ihre interne Fünf-Sekunden-Scheibe. Diese Geometrietests erhalten nun 20 Sekunden; alle bestehenden Qualitäts- und lokalen Geometrieanforderungen bleiben unverändert. Das manuelle Fünf-Minuten-Limit bleibt bestehen.
- Der Test für identische Suchtraces verwendet für die zusammengesetzte Szene samt Mindestschriftgrösse einen ausreichend grossen unabhängigen Canvas. Der vorherige 20×24-Canvas verwarf sämtliche zulässigen Vorschläge vor dem ersten Rendering. Die Anforderungen an tatsächliche Renderings, Wiederholbarkeit und verschiedene Seeds bleiben bestehen.
- Ein GUI-Test wartete nur 30 Sekunden auf ein Profil mit 45 Sekunden Maximaldauer. Er wartet nun höchstens 75 Sekunden, bevor er den Abschlusszustand prüft.
- `AC0202_1.svg`: zwei als weiss deklarierte Striche von `#e7e7e7` auf `#ebebeb` korrigiert, entsprechend der bereits bestehenden minimalen Weisshelligkeit 235/255. Geometrie unverändert. Die unabhängigen Rastergates müssen im manuellen Lauf bestätigt werden.

## Zwei aktuelle Fehler

Die vorherige neue Regression hatte einen falschen positiven Prüfling: `tests/fixtures/template_size_adaptation/improved.svg` besitzt zwar bessere Rasterwerte, aber ein unabhängig in Breite/Höhe verändertes Rechteck statt des verlangten exakten Quadrats. Es wird nun ausdrücklich als negative historische Beobachtung geprüft. Der positive Auswahltest verwendet eine unabhängige, exakt definierte kleine Szene mit richtigen Dreiecken, Quadrat, Diagonalen und Griff. Ein versetzter Ausgangspunkt muss gegen die exakte Zielszene verbessert werden; die reale fehlerhafte Beobachtung wird dabei nicht umetikettiert.

## Bereits vorhandene Korrekturen

Der heutige Stand enthält bereits die Pfadsuche in `nonconvertable`, korrigierte Qualitäts-Snapshots und die begrenzte Symmetrieprüfung schräger Linienpaare. Ausserdem begrenzt der frühere explore5-Integrationstest sein Testprofil inzwischen bereits auf 12/18 Sekunden. Der historische Fehlerbericht allein belegt deshalb nicht, dass diese Fehler noch bestehen.

## Noch nicht abgeschlossen

Für drei alte Befunde ist ohne aktuellen Lauf kein weiterer belastbarer Fix ableitbar: allgemeine Suche des beschrifteten Kreises `SE0120`, der Timeout zu `AC0835_S` und die unübersetzte Symmetrie zu `AC0837_L`. Sie sind im Audit ausdrücklich offen markiert. Auch die übrigen Änderungen sind nicht als erfolgreich ausgeführte Tests bestätigt; insbesondere die acht historischen Timeouts müssen neu geprüft werden.

Keine Tests, Testkonvertierungen, Benchmarks oder CI-Läufe gestartet. AST-Syntax, JSON und Diff statisch geprüft. Neue Regressionen stehen ausschliesslich unter `tests/test_legacy_failure_repairs.py` und unter `new`. Bestehende angepasste Tests bleiben unter `rest`. Ausstehend: `run_tests_new.bat`, bei Grün `run_tests_rest.bat`. Änderungen liegen uncommittet auf `codex/fix-reported-legacy-test-failures`.
