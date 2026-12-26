# GitHub-Fehler in der laufenden Reparatur

Der Benutzer hat für diese Iteration Tests und CI-Läufe sowie anschliessend
Zwischencommits und Pushes ausdrücklich freigegeben. Die normalen
Qualitätsprüfungen und der Fünf-Minuten-Rahmen je manuellem Test bleiben bestehen.

## GitHub-Momentaufnahme

Quelle: PR #2144, Commit `6aa31e6b7f1079cd6a08c87538309b51baf54d89`.
18 gestartete Workflows, davon in der abgefragten Momentaufnahme sieben
fehlgeschlagen. Die Protokolle enthalten 18 unterschiedliche fehlgeschlagene
Testfälle; viele werden von mehreren Workflows und beiden Betriebssystemen
gemeldet. Laufende Jobs wurden für diese Momentaufnahme nicht abgewartet.
Die einzelnen Meldungen und Lauf-Links stehen in
`github_failure_snapshot_2026-12-19.json`.

## Korrekturen

- Benannte linke/rechte Dreiecke erhalten feste Objektidentitäten; mehrdeutige
  Verweise und widersprüchliche Richtungen bleiben Fehler.
- Der Scheibenpfeil erhält seine gemessene Startfehlergrenze auch beim
  Modellvergleich. Seine analytisch geprüfte Topologie wird mit dem tatsächlichen
  Pixelfehler optimiert, statt diesen zugunsten einer Linienstrafe zu erhöhen.
- Der Griff des Zweiwegventils beginnt geometrisch am Kreisrand. Vorher begann
  er verdeckt am Mittelpunkt und verletzte den gemeinsamen Anschlussvertrag.
- Native Suchschritte lassen den Canvas-Hintergrund stehen, auch bei skaliertem
  `viewBox` und rein geometrischen Identitätsgruppen.
- Vollständige Modellvorschläge erfassen die tatsächlich mitgemessenen Objekte.
  Beschriftungsvorschläge kommen vor dem Ausschöpfen aller Startvarianten zum Zug.
- Wiederholte Rangberechnungen verwenden unveränderte Geometrieprüfungen weiter.
- Bestehende Tests erhalten passende Farb-/Füllungszeugen, die aktuelle
  Fehlermeldung zur logischen Objektzahl und dieselbe unabhängige
  Qualitätsbewertung wie die Suche. Dreiecke werden geometrisch statt nur anhand
  des SVG-Tags `path` gezählt.
- Der AC0849-Test unterscheidet den Eintritt in die Suche von einer vollständigen
  Freigabe: Die globale Symmetrie einer beschrifteten Szene bleibt ungeklärt und
  darf nicht stillschweigend als geprüft gelten.
- Der Reproduzierbarkeitstest verwendet weiterhin feste Render-Arbeitsbudgets,
  aber einen ausreichend grossen Zeitrahmen innerhalb der manuellen Testgrenze.

## Bisherige Prüfung

- 115 Sprach-, Inventar- und neue Dreiecktests bestanden.
- 69 Tests des Pfeil-/Dreiecklaufs bestanden; der dort zusätzlich enthaltene
  AC0849-Vertragsfehler wurde anschliessend getrennt korrigiert und geprüft.
- 44 Scheibenpfeil- und Modellvergleichstests bestanden.
- Vier gezielte Ventilfälle bestanden, einschliesslich der drei GitHub-GUI-Fälle.
- Fünf Hintergrund-/Suchstrategietests bestanden, einschliesslich AC0120_S.
- Der gemischte allgemeine Inventarfall besteht nach der Erfassungskorrektur.
- Standardstufe `new`: **15 bestanden**, Fingerabdruck
  `18d2d975b07f8364525e0e2093de6b6e8f0c0c48287f21901c3b24a3d41c70cf`.
- Standardstufe `rest` läuft mit demselben unveränderten Stand. Der vollständige
  Erfolg ist noch nicht belegt.

## Offen

Die drei allgemeinen Beschriftungssuchen (SE0120, Kreis/R, Rechteck/K) verfehlen
weiterhin mindestens eine unveränderte Qualitätsprüfung. Bei Kreis/R besteht
bereits die unabhängige Ausgabeprüfung; die interne Darstellung erreicht die
erforderliche Übereinstimmung noch nicht. Die übrigen GitHub- und lokalen
Fehlergruppen müssen mit den Ergebnissen des vollständigen Rest-Laufs
abgeglichen werden. Keine Tests werden nur zur Grünfärbung ausgeblendet und
keine Qualitätsgrenzen herabgesetzt.

Frühe direkte Detailtestläufe wurden wegen blockierter Unterprozesse abgebrochen.
Der Standardrunner begrenzt nun jeden Test einschliesslich Setup/Teardown und
setzt danach mit den übrigen Fällen fort. Dessen Ausgabe steht in
`.tmp/iteration-all.log`, die strukturierten Ergebnisse in
`.tmp/manual-tests/latest-rest.json` und dem dort genannten Berichtsordner.
