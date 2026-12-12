# AC0204_S: ausgeführte Prüfung und allgemeine Korrekturen

Der Benutzer hat am 12.12.2026 ausdrücklich eine Ausnahme von der bisherigen
Regel gegen eigene Tests/Testkonvertierungen erlaubt. Keine CI gestartet.
Änderungen bleiben uncommittet. Branch: `codex/verify-and-repair-template-conversion`.

## Belegte Ursachen

1. Der direkte Vorlagenweg verwarf eine geometrisch fast passende SVG wegen
   `broken_horizontal_symmetry` und begann eine freie Neukonstruktion. Der
   erste Diagnoseversuch verschlechterte den Pixelfehler von 0,00757 auf 0,03492.
   Reparierbare primitive Beziehungen führen jetzt zur Weiterbearbeitung des
   Originals, ohne dessen Fehler als bestanden zu markieren.
2. Der Import verglich eine Hintergrundfläche mit den Pixelmassen des SVG-Roots
   statt ihrer Lage im viewBox. Eine 65×50-Zeichenfläche in einem 25×20-Viewport
   konnte deshalb als zusätzliches Rechteck gelten. Jetzt werden transformierte
   Flächengrenzen mit den tatsächlichen Zeichenflächengrenzen verglichen. Teilflächen
   bleiben echte Objekte. Die Regression verwendet anonyme, andere Abmessungen.
3. Die GUI konnte trotz gewählter Vorlage direkt zum allgemeinen Entwurfsweg
   abzweigen. Der explizite Vorlagenweg hat jetzt Vorrang; die spätere Suche
   erhält weiterhin denselben visuellen Ausgangspunkt.
4. Die Prüfsumme einer manuell bestätigten SVG wurde vor einer erneuten
   Normalisierung gebildet. Archiv und Prüfsumme konnten deshalb auseinanderlaufen.
   Jetzt werden exakt die gehashten Bytes atomar gespeichert.
5. Lokale Vorlagenvorschläge umgingen versehentlich die Duplikaterkennung. Nur
   die Zulässigkeit noch reparierbarer Beziehungen ist jetzt gesondert steuerbar.
   Duplikate bleiben erkennbar. Exakte Beziehungen können aus dem importierten
   Vorlagenmodell am vorhandenen Ort vorgeschlagen werden, statt nur zufällig.
6. Der Abschlussbericht konnte nach Ablauf des Suchbudgets erneut Messungen
   auslösen. Er verwendet jetzt bereits gemessene Werte. Die Vorlagensuche erhält
   das Zeitbudget ohne vorzeitige kleine Rendergrenze. Die gemeinsame Ausrichtung
   bekommt drei Viertel des verfügbaren Anfangsbudgets, die native Fortsetzung
   die verbleibende Zeit.

## Ergebnis am echten Original

Die Dateien liegen unter
`artifacts/evaluation/template_verified_2026-12-12`, mit Prüfsummen in `manifest.json`.
Keine vorhandenen Projekt-SVGs wurden für diese Diagnose überschrieben. Der
GUI-Worker lief mit neutralem Dateinamen, derselben Original-PNG, Vorlage und
Beschreibung, Seed 17 und begrenztem Profil (10/30 Sekunden).

| Messung | Vorlage | GUI-Ergebnis |
|---|---:|---:|
| Normalisierter Pixelfehler, primär | 0,007574 | 0,002313 |
| Vordergrund-IoU, primär | 76,8 % | 90,1 % |
| Normalisierter Pixelfehler, unabhängig | 0,007574 | 0,002517 |
| Vordergrund-IoU, unabhängig | 76,8 % | 91,0 % |
| Beschreibungsprüfung | horizontale Symmetrie verletzt | bestanden |

Der GUI-Auftrag endet mit `done`, `quality=passed`; die exportierte SVG wurde
anschliessend nochmals unabhängig geprüft und besteht beide Bildprüfungen.
Dies ist eine Verbesserung unter den vorhandenen Kriterien, keine perfekte
Pixelgleichheit. Das strengere Suchziel ist noch nicht erreicht.

Ein separater direkter Lauf erreichte primär 87,4 % IoU und unabhängig 88,3 %.
`comparison.png` zeigt Original, Vorlage und diesen direkten Lauf.
`final-comparison.png` zeigt den abschliessenden GUI-Lauf mit vollem Vorlagenbudget;
`result.svg` ist dessen unabhängig geprüfte exportierte Datei.

## Teststand

Die erste breite Ausführung diente der Diagnose und wurde nach Quelländerungen
abgebrochen; sie gilt ausdrücklich nicht als grüne Abnahme. Die gefundenen
Fehler wurden gezielt nachgeprüft. 73 Prüfungen für Vorlagenhistorie, manuelle
Freigabe, Diff-Ansicht und Symmetrie bestanden in einem gezielten Lauf.

Der breite Lauf `run_tests.bat new` dient nach den darin gefundenen weiteren
Korrekturen als Diagnose; er ist nicht grün und enthält einen Quellstandswechsel.
`rest` wird deshalb nicht gestartet. Die betroffenen Module werden mit dem
abschliessenden Quellstand separat vollständig wiederholt. Einzelne Tests erhalten fünf Minuten inklusive
Setup/Teardown; Blockaden werden protokolliert, übrige Tests fortgesetzt.
Es werden keine erweiterten Plan-B-/Archivläufe angehängt.

Die Qualitätsregressionen für ausgerichtete Baugruppen erhalten jetzt zehn statt
drei Sekunden Suchbudget. Sie prüfen weiterhin Abnahme, unabhängigen Renderer,
Skalierung und sichtbare Details; sie sind kein Geschwindigkeitsbenchmark.
Bei anschliessender nativer Optimierung dürfen Einzelmasse verbessert werden;
Elementidentitäten und Formtypen bleiben geprüft. Ein alter Test mit absichtlich
unübersetzter Kontaktangabe erwartet nun ausdrücklich diese verbleibende Diagnose,
statt fälschlich einen leeren Beschreibungsfehler zu verlangen.


Weitere im breiten Lauf gefundene und korrigierte Punkte:

- Die 80/20-Auswahl benutzt jetzt den gemeinsamen Taktgeber mit einem expliziten
  Vorlagenmodus. Dessen erste Auswahl und alle weiteren haben 20 Prozent freie
  Wahrscheinlichkeit; die reguläre Suche behält ihre bisherige Begrenzung auf
  vier lokale Vorschläge. Strategiewechsel werden auch lokal protokolliert.
- Der Vorlagenweg erhält das vollständige gewählte Budget. Er benötigt keinen
  zusätzlichen Wechsel zur allgemeinen Suche nach einem Viertel der Zeit, weil
  die freien Versuche bereits in seiner eigenen Suche enthalten sind.
- Die GUI-Testumgebung bildet die Browser-Eigenschaft `dataset` jetzt ab. Neue
  Tests prüfen die Diff-Anforderung ohne Suchstart, die Invalidierung nach einem
  Vorlagenwechsel und die ausdrückliche Freigabe ohne Änderung des maschinellen
  Qualitätsurteils. Die GUI-Initialisierung steht wieder hinter allen registrierten
  Bedienaktionen; dadurch lässt sie sich auch korrekt isoliert prüfen.

Die erneute Prüfung der SVG-Wiederverwendung bestand mit 15 Tests. Der GUI-Test
besteht mit 26 JavaScript-Prüfungen. Die abschliessende gemeinsame Ausführung aller neun betroffenen Python-Testmodule
ist mit **159 bestandenen Tests** abgeschlossen. Zwei weitere gezielte Prüfungen
für den Vorlagenbericht und die erhaltene RGB-Darstellung bestehen ebenfalls.


## Abschliessender Testbericht

Der breite Diagnose-Lauf schloss mit 963 bestanden, 19 fehlgeschlagen, zwei
Zeitüberschreitungen, einer übersprungenen Prüfung und einem Quellstandsfehler ab.
Der Quellstandsfehler ist korrekt: Während der Diagnose wurden gefundene Fehler
korrigiert. Dieses Ergebnis ist **keine grüne Stufe new**. Stufe rest wurde nicht
aufgerufen und keine CI gestartet.

Die endgültige gemeinsame Ausführung der neun direkt betroffenen Module bestand
mit 159 Tests. Nach der Ergänzung des konsistenten `result=true` im Vorlagenbericht
bestanden zwei weitere gezielte Prüfungen. Der über Python aufgerufene GUI-Test
führt intern 26 JavaScript-Prüfungen aus, einschliesslich Diff-Ansicht und Freigabe.
Alle genannten Nachprüfungen liefen ohne Herabsetzen der Qualitätsgrenzen.

`test-results.json` trennt die im breiten Lauf gefundenen und später gezielt
behobenen Fälle von den noch offenen Befunden. Es verbleiben dort 13 fehlgeschlagene
Motiv-/Suchfälle und die Zeitüberschreitung des AC0835_S-Beschriftungstests.
Hierzu gehören unübersetzte Symmetrie-/Parallelitätsangaben, falsche Linienfarbe,
gebrochene Beziehungen, der allgemeine Rechteck-Text-Fit und fehlende freie
Bewertungen bei AC0160_L. Sie werden weder als behoben noch als bestanden ausgegeben.

Die früheren Tests, die eine leere Fortsetzung oder den separaten Primitivpfad
voraussetzten, prüfen jetzt die tatsächliche Zusage: keine Rasterrekonstruktion,
erhaltenes Inventar, korrekte RGB-Ausgabe, gültige Beschreibung und sichtbare
Qualität. Der Vorlagenbericht nennt für eine gespeicherte SVG konsistent `result=true`.

Neustart des Webservers erforderlich, damit die laufende Anwendung die Änderungen
lädt. Der finale Commit bleibt beim Benutzer. Die Dateien unter `artifacts/converted_images`
mit bereits vor Aufgabenbeginn vorhandenen Anwenderänderungen wurden nicht durch
diesen Diagnoseexport ersetzt.
