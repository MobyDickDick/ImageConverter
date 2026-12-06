# Parameterraum, Wiederverwendung und sichtbarer Testbericht

## Prüfung der tatsächlich gespeicherten Suche

Der vorhandene abgeschlossene Auftrag
`artifacts/gui/766f66525ca449e1ae2d36ab7e0728c0/geometric-draft.json`
enthält 172 Bewertungen, 154 verschiedene Geometrien, 104 SVG-Duplikate,
19 unlösbare Geometrieproben und 13 vollständige Zufallslayouts.
61 freie Vorschläge lieferten 30 Bewertungen, 240 lokale Vorschläge 142.
Diese Werte stammen aus einem schon vorhandenen Lauf, nicht aus einem neu
gestarteten Test. Sie zeigen begrenzte Variation; daraus lässt sich kein
Anteil am vollständigen kontinuierlichen Parameterraum berechnen.

Der frühere Zähler von 1482 Rasteridentitäten enthielt auch alte Historie.
Er war kein Nachweis von 1482 neu erzeugten Varianten. Die neue Telemetrie
trennt im laufenden Suchbericht tatsächlich gerenderte Raster von alten
Identitäten und nennt Gründe für verworfene Vorschläge getrennt.

## Allgemeine lokale Änderungen

Die native Suche in `imageConverterDraftSearch` nutzt nun eine gemeinsame
Parameterdefinition (`imageConverterParameterSpace`):

- Breite Starts verwenden die ganze normierte Bildbreite/-höhe statt
  lediglich 8 bis 92 Prozent. Jede freie Koordinate wird über 16 Starts
  geschichtet variiert, statt für jede Probe dieselbe enge Verteilung zu
  verwenden. Dies ist keine vollständige kombinatorische Raumabdeckung.
- Die Startgrössen reichen von 0,25 bis 100 Prozent der jeweiligen
  Bildabmessung statt 6 bis 70 Prozent. Die Reparatur erlaubt Längen bis zur
  Bilddiagonale und entfernt die alte 2,5-/95-Prozent-Grössengrenze.
  Die Bild-/Geometrieprüfung entscheidet weiterhin über die Verwendbarkeit.
- Winkel und Verlaufsrichtungen werden vor einer sonstigen Begrenzung
  zyklisch behandelt. Negative Winkel werden nicht mehr auf null geklemmt.
- Bei Quadrat/Kreis steuert eine Grösse beide Dimensionen. Eine Vergrösserung
  wird nicht mehr durch den unveränderten alten Höhenwert rückgängig gemacht.
- Lokale Vorschläge verwenden von Beginn an unterschiedliche Schrittweiten.
  Für diskrete Füllarten und durch Symmetrie diskrete Winkel gibt es echte
  Zustandswechsel, die nicht unter der Umschaltschwelle stecken bleiben.
- Aus Elternecken abgeleitete Diagonalen verbrauchen keine freien
  Positions-/Winkelkoordinaten. Ihre sichtbare Strichfarbe und -breite bleiben
  Suchparameter. Auf Farbbildern bleiben die RGB-Kanäle unabhängig.

Symmetrie, Mengen und Kontakte bleiben Bedingungen. Die Varianten unterscheiden
sich innerhalb des vorhandenen nativen Formenprogramms; neue willkürliche
Formklassen oder konturkopierende Bildpfade werden nicht eingeführt.

`proposed_parameter_ranges` und `rendered_parameter_ranges` zeigen je Objekt
und aktivem Feld Anzahl, Minimum, Maximum und besuchte marginale Bänder.
`rejection_reasons`, `imported_native_models`, `starting_models` und
`incumbent_refinements` ergänzen die Diagnose. `parameter_space_version: 1`
kennzeichnet den neuen Bericht. Diese Werte belegen weder unabhängige
Freiheitsgrade nach allen Kopplungen noch vollständig besuchte Raumzellen.

## Gute Konfigurationen müssen weitere Läufe beeinflussen

Zwei konkrete Brüche wurden korrigiert:

1. Die automatische Seed-Fortsetzung rief bisher ausdrücklich
   `use_current_svg=False` auf. Sie fordert nun Wiederverwendung an. Der
   eingefrorene bisherige Sieger `seed-best.svg` gehört ebenfalls zu den
   quellgleichen Startkandidaten. Ein neuer Seed verändert die zusätzliche
   Exploration, statt den bisherigen brauchbaren Stand absichtlich abzuwählen.
2. Der Parameterimport wies Rechtecke, Quadrate und Ellipsen bislang zurück.
   Er übernimmt nun native Formen mit unterstützten Transformationen und
   ordnet eigene Diagonalen geometrisch ihren Elternecken zu. Dadurch kann
   eine solche gespeicherte Konfiguration zum parametrischen Ausgangspunkt
   werden, statt nur als unverbundene SVG-Datei in der Historie zu liegen.

Gespeicherte Starts werden nach ihrem bereits ermittelten Rang vorgeordnet und
zuerst erneut geprüft. Ihre vorbereitende Bewertung bekommt einen Teil des
Restbudgets, damit sehr viele alte Dateien nicht die ganze neue Suche verbrauchen.
Die vollständige indizierte Historie wird weiterhin schrittweise importiert.
Die meisten lokalen Schritte verfeinern tatsächlich den gewählten aktuellen
Beststand; andere historische Zweige behalten einen Anteil. Die beste gültige
Ausgabe bleibt durch die bestehende gemeinsame Rangfolge und den eingefrorenen
Sieger geschützt. Geänderte Beschreibung oder Pixel können einen bisherigen
Stand ungültig machen; gespeicherte Erfolgsflags ersetzen keine neue Prüfung.

Für unterstützte native Programme verwendet die automatische Fortsetzung die
durchgehende Suche. So wird eine bereits gute Vorlage weiter variiert, statt
jeden neuen Versuch sofort mit derselben Vorlage abzuschliessen. Bewusst
deaktivierte Vorlagen und die bisherigen Grenzen nicht unterstützter
SVG-Darstellungen bleiben erkennbar. Der separate Population-/Checkpointmotor
erhält durch diesen Schritt keine allgemeine Migration seiner Suchkoordinaten.

## Optionaler sichtbarer Testabschluss

```bat
run_tests.bat new --report
run_tests.bat rest --report
```

`--report` zeigt den Bericht des gerade ausgeführten Laufs einschliesslich
Fehlern, Skips mit Gründen und Logpfaden und hält danach das Fenster offen.
Die Fensterstarter verwenden diese Option ebenfalls. Die Batchdatei sichert
den Exitcode vor dem Warten; die Freigabe von `rest` wird nicht gelockert.

## Prüfstatus und verbleibende Grenzen

Neue reine Parameter-/Startimport-Gegenproben und die betroffenen bestehenden
Historien-, Seed- und Teststarterprüfungen sind in Stufe `new` eingetragen.
Es wurden keine Tests, Konvertierungen, Benchmarks oder CI gestartet oder
abgewartet. Alle Änderungen bleiben uncommittet auf
`codex/search-parameters-test-report`. Den GUI-Server vor der manuellen
Prüfung neu starten, damit er die Änderungen lädt.

Eine Qualitätssteigerung des gemeldeten Originals wird ohne dessen neue
manuelle Abnahme nicht behauptet. Die offenen Aufgaben zur vollständigen
Übersetzung von Griffzugehörigkeit, Richtung und Stil sowie zur Prüfung
bekannter Bedingungen bei Teilübersetzungen bleiben bestehen. Mehr Variation
ersetzt diese fehlenden Verträge nicht. Vollständige gemeinsame Positionsabdeckung
und allgemeine Qualitäts-/Laufzeitgewinne bleiben ebenfalls offen.
