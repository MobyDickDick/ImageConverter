# Flammensymbol: Bildpruefungen zurueckgestellt

Auf ausdruecklichen Benutzerwunsch bleiben die komplexen Flammenbilder vorerst
aus den regulaeren Tests und CI-Laeufen ausgeschlossen. Die Zurueckstellung
ist kein bestandener Bildtest und keine Aussage ueber erreichte Bildqualitaet.

## Umfang

- Das Bildtestmodul `tests/test_flame_disk_runtime.py` wird uebersprungen.
- Der eingebettete native Archivfall `GE0204_S-fit_flame_disk` wird uebersprungen.
- Die Archiv-Nachpruefung konvertiert `GE0204_L`, `GE0204_M`, `GE0204_S` und
  `b_heating1` nicht. Sie fuehrt diese als `deferred_cases` mit Grund auf;
  `case_count` und `passed` enthalten nur tatsaechlich ausgefuehrte Faelle.
- Der eingefrorene Katalogvergleich stellt `GE0204_L` zurueck: 32 aktive statt
  33 Faelle. Das eingefrorene Manifest, seine Bilder und Beschreibungen bleiben
  unveraendert. Training und Vergleich verwenden denselben aktiven Umfang;
  Berichte weisen die Abweichung ausdruecklich aus.
- Sieben dedizierte Flammen-Workflows (`flame-*.yml` und
  `ge0204-large-single.yml`) haben keinen Push-Ausloeser mehr. Ihre Jobs sind
  auch bei manuellem Aufruf deaktiviert; es laufen keine alten Einzelpruefungen
  mit widerspruechlicher Erwartung an uebersprungene Tests nach.
- Der manuelle Testplan schliesst die beiden direkten Bildtestpfade aus.
- Auch der allgemeine Kataloglauf `tools/run_catalog_conversion.py` stellt
  Flammen anhand ihrer Beschreibungen vor dem Konverterstart zurueck und
  dokumentiert sie in `deferred_cases.json`, ohne sie als bestanden zu zaehlen.

Einfache Text-/Parserpruefungen bleiben bestehen. Produktcode fuer die
Flammenrekonstruktion, Quellen und historische Ergebnisse werden nicht geloescht.
Die Regelauswahl in `manual_test_plan.json` wird je Aufgabe aktualisiert;
nur neu hinzugefuegte Regeltests gehoeren zu `new`, bestehende oder angepasste
Tests bleiben `rest`. Die Regeltests verwenden vorhandene Testmodule, damit
die bestehende CI-Dateiaufteilung stabil bleibt.

## Spaetere Wiederaufnahme

Erst nach einer bewussten Entscheidung zur Wiederaufnahme die zurueckgestellten
Bildtests erneut ausfuehren. Der Test-/Auswertungshelfer erlaubt dazu explizit
`RUN_DEFERRED_FLAME_TESTS=1`; regulaere Laeufe setzen diese Variable nicht.
Dedizierte Workflows muessen zusaetzlich bewusst reaktiviert werden.
Alte gruene Resultate ersetzen keine neue Bildpruefung.

## Nachweise dieser Aenderung

Alle folgenden Pruefungen liefen einzeln unter Windows, ohne Flammen-Fit:

- Vollstaendig zurueckgestelltes Archiv: 1 bestanden in 0,60 s; keine Konvertierung
  gestartet und keine zurueckgestellten Faelle als bestanden gezaehlt.
- Gemischter Archivbatch: 1 bestanden in 1,38 s; Flammenbild gelangt nicht an die CLI.
- Katalogauswahl ohne Aenderung des eingefrorenen Manifests: 1 bestanden in 1,11 s.
- Bestehender Nicht-Flammen-Archivfehler bleibt sichtbar: 1 bestanden in 0,45 s.
- Bestehende Katalog-Regressionspruefung bleibt streng: 1 bestanden in 0,15 s.

Zwei gezielte Ausschlusskontrollen melden jeweils `skipped`, nicht `passed`:
der zuletzt rote Flammenfall `[1-4-#27457b]` und der eingebettete GE0204_S-Fit.
Die sieben dedizierten Workflow-Dateien wurden auf deaktivierte Jobs und
fehlende Push-Ausloeser kontrolliert. Keine vollstaendige lokale Archiv- oder
CI-Serie wurde gestartet. Die neue GitHub-CI bleibt nach dem Push ausstehend.

Bei der urspruenglichen Aenderung wurde die lokale Fehleranzeige nicht bereinigt,
weil noch vier Testprozesse aktiv waren. In der anschliessenden Phase-0-Pruefung
vom 29.12.2026 wurde der alte Fehlereintrag des zurueckgestellten Flammen-
Archivfalls nach Ende aktiver Laeufe separat aus der Anzeige entfernt und
gesichert. Der Fall ist zurueckgestellt, nicht bestanden. Die urspruenglichen
Laufprotokolle bleiben erhalten.
