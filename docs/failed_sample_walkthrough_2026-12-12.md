# Einen misslungenen Musterlauf verstehen

Stand: zur manuellen Prüfung vorbereitet, keine neue Konvertierung ausgeführt.
Dies ist das erste Lieferstück zu Schritt 1 der [Roadmap](product_roadmap.md).
Die eingefrorenen [Belege](../artifacts/evaluation/failed_sample_walkthrough_2026-12-12/manifest.json)
enthalten Prüfsummen und die Revision der Sicherung. Die damalige
Runtimeversion ist in den Originalberichten nicht festgehalten. Die
Sicherungsrevision darf deshalb nicht als Ausführungsrevision gelten.

## AC0030: Das passende Muster ist zu gross

Öffne im Belegordner `ac0030` das Original `source.png`, die Beschreibung
`description.txt`, das angebotene `sample.svg`, die gespeicherte Ausgabe
`output.svg` und `report.json` getrennt. Die Dateien sind Kopien; das manuelle
Muster unter `tests/fixtures/sample_alignment/panel.svg` bleibt erhalten.

Der historische Bericht beginnt mit einer Vordergrund-IoU von 0,521041 und
`initial_quality.passed=false`. Das angebotene Rechteck mit beiden Diagonalen
und dem kleinen Minus passt noch nicht zur Rastergrösse. Die gemeinsame
Ausrichtung verkleinert die gesamte Baugruppe auf beiden Achsen auf 0,896875
und verschiebt sie um 0,5 Pixel nach rechts und 0,25 Pixel nach unten.
Einzelteile werden dabei gemeinsam bewegt. Das Ergebnis erreicht
IoU 0,918272 und `final_quality.passed=true`; der normalisierte Pixelfehler
sinkt von 0,01804654 auf 0,00060810. Nach 261 Bewertungen und 18 Übernahmen
endet diese Phase mit `sample_alignment_accepted`, gespeichert sind 0,62 s.

Das erklärt eine erfolgreiche Gegenprobe am selben Original: Eine gemeinsame
Grössen-/Lagekorrektur reicht hier. Es belegt weder freie Rekonstruktion noch
allgemeine Sprachabdeckung. Der Bericht enthält keine zeitlich geordnete
Verbesserungsliste, keinen damaligen Seed, kein konfiguriertes Gesamtbudget
und keinen separat protokollierten Exportentscheid. Die letzte einzelne
Verbesserung und die komplette GUI-Ausgabewahl lassen sich daraus nicht
nachträglich bestimmen. Die historische Rendererabnahme steht im
[ursprünglichen Bericht](../artifacts/evaluation/sample_alignment_2026-11-14/README.md);
sie wurde in dieser Aufgabe nicht wiederholt.

## So führst Du den Vergleich selbst durch

Zuerst `run_tests.bat new`, bei Grün `run_tests.bat rest`. Die Prüfungen für
den direkten Musterweg und den GUI-Worker sind unter `new` vorbereitet.
Jeder Test erhält im vorhandenen Runner fünf Minuten inklusive Setup/Teardown;
blockierte Tests werden protokolliert, die übrigen fortgesetzt.

Für einen anschliessenden einzelnen Diagnoseversuch bietet der Muster-CLI
einen expliziten Zugang. Folgenden Befehl vom Projektverzeichnis aus selbst
starten, erst nach Sicherung bisheriger Ausgaben. Einen neuen Ausgabeordner
verwenden, falls `manual-sample-review` bereits existiert:

```powershell
python -m src.imageConverterSample --source tests/fixtures/sample_alignment/panel.png --sample tests/fixtures/sample_alignment/panel.svg --description tests/fixtures/sample_alignment/description.txt --output artifacts/manual-sample-review/result.svg --seconds 3 --seed 0
```

Dieser Befehl ist eine vorbereitete Reproduktion am heutigen Code und kein
byteidentischer Nachbau des historischen Laufs. In `result.json` zuerst
`initial_quality`, dann `alignment`, `final_quality`, `description_error`,
`continuation` und `stop_reason` lesen. `passed` muss gelten; Exit-Code 0
allein ist kein Qualitätsnachweis. Die gespeicherte SVG erneut unabhängig
prüfen; der vorbereitete direkte Regressionstest verwendet dafür librsvg und
prüft den sichtbaren Minusstrich sowie den Erhalt der Teile.

| Einstellung und Fundort | Wirkung | Nebenwirkung | Rückweg |
|---|---|---|---|
| Muster-CLI `--sample` | Wählt die angebotene SVG als Start | Ihre Konstruktion beeinflusst das Ergebnis; ein Textkonflikt kann einen neuen Konvertierungsweg auslösen | Wieder `panel.svg` anbieten; nur Kopien ändern |
| Muster-CLI `--description` | Bindet die Pflichtteile an den Text | Andere Wörter können andere Pflichten ergeben | Gesicherte `description.txt` verwenden |
| Muster-CLI `--seconds` | Begrenzt die Suche, hier 3 s | Mehr Zeit ändert die Vergleichsbedingung, garantiert keine Verbesserung | Wieder 3 setzen |
| Muster-CLI `--seed` | Fixiert den Startseed, hier 0 | Andere Seeds sind ein eigener Versuch | Wieder 0 setzen |
| Muster-CLI `--output` | Trennt neue Ausgabe und Bericht vom Ausgangsstand | Wiederverwendung desselben Pfads überschreibt den Diagnoseexport | Pro Versuch neuen Ordner wählen; gesicherte Quellen bleiben erhalten |

Für die GUI denselben Raster-, Text- und Musterstand laden und danach
`job.json`, `sample_report` und die tatsächlich exportierte SVG sichern.
Der vorbereitete Test `test_gui_sample_conversion_uses_the_whole_assembly`
prüft den Upload, die Musterübergabe, den Worker und die Projektspeicherung.
Ein eigener GUI-/CLI-Vergleich ist noch ausstehend; unterschiedliche Profile
sind kein Vergleich mit identischem Budget. In `src/imageConverterGui.py`
stehen die Profile unter `PROFILES`, die Musterübergabe unter `attach_sample`
und die Workerwahl in `run`. Die GUI-Übernahme bestehender SVGs ist zudem
über `use_current_svg` gesteuert. Ein geladener expliziter Musterstand wird
gesondert behandelt; ein Umschalter allein beweist daher keinen freien Lauf.

Je Vergleich nur eine Eingabe ändern. Mustererhalt, Wiederannäherung aus einer
veränderten Kopie und freie Suche ohne Muster, Ausgabe und bildbezogene
Historie separat berichten. Für diesen letzten Versuch fehlt hier ein
vollständig isolierter Reproduktionsnachweis; nichts aus diesen Belegen
als freie Lösung ausgeben.

## AC0204: Schon der erste Suchstand hat die falschen Teile

Im Belegordner `ac0204` sind Original, Beschreibung, GUI-Auftrag, erster
protokollierter Versuch und letzter Entwurf getrennt gesichert. Auftrag:
`03d17dd278ad4b42b3d0494a6f8a65c8`, Seed `5831394490887876609`, Profil
`thorough`. Der Auftrag nennt 37 gespeicherte Starts, `sample_disabled=false`
und `use_current_svg=false`. Das ist kein Nachweis einer tatsächlich
verwendeten expliziten SVG-Vorlage. Die damaligen Startdateien und die
vollständige Historien-Datenbank sind hier nicht eingefroren.

Die Beschreibung verlangt links einen quadratischen Kopf mit Diagonalen.
Sie nennt rechts zunächst zwei, später drei Dreiecke. Bereits
`first-attempt.json` enthält einen Kreis, drei Dreiecke und eine Linie.
Damit liegt die erste belegte Abweichung vor der lokalen Feinoptimierung.
Alle 42 Modellversuche im Endbericht sind `unsupported`. Die allgemeine
Suche endet nach 2481 Bewertungen mit `time_limit` und 223,885 s Suchzeit.
Die letzte protokollierte Übernahme liegt bei Bewertung 2298, Strategie
`local`, Kandidat `85b68e9ba311d4964c1a8423afe37056a631460546d043e949fa51aad55c4cb2`.
Ihre IoU beträgt 0,372439; auch der Endstand ist nicht bestanden.

Die Ausgabe enthält weiterhin das falsche Inventar. 32 numerische
Verbesserungen ersetzen weder das Quadrat noch die Diagonalen. `result=true`
bedeutet hier nur, dass ein Entwurf vorliegt; `passed=false` und
`model_confirmed=false` verhindern eine fachliche Freigabe. Der gespeicherte
Auftragsstatus `running` ist eine historische Momentaufnahme, kein laufender
Prozess. Die vollständige spätere Exportauswahl ist darin nicht belegt.

Die passende nächste Gegenprobe ändert ausschliesslich die widersprüchliche
Mengenreferenz auf zwei Dreiecke und vergleicht zuerst `description_scene`
mit den Pflichtteilen, bevor mehr Suchzeit eingesetzt wird. Diese Gegenprobe
ist noch nicht ausgeführt und kein behaupteter Erfolg. Die
[Ursachenanalyse](conversion_strategy_2026-12-05.md) beschreibt den damaligen
Parserfehler; seitherige Änderungen sind separat zu beurteilen.

## CI-Zuordnung und offene Abnahme

Die [bereits dokumentierten roten Läufe](github_test_repair_2026-12-12.md)
bleiben nach Ursachen getrennt: fehlende Symmetrie-/Parallelitätsübersetzung,
Linienfarbe, instabile unabhängige Referenzakzeptanz sowie fehlende
Archivdateien. Die dortigen Links beziehen sich auf historische Revisionen,
nicht auf diesen Branch. Es wurde keine CI gestartet oder abgewartet.

Schritt 1 bleibt bis zur Anwenderabnahme offen: heutige Revision und Budgets
in beiden Zugängen festhalten, Musterherkunft und historische Starts
vollständig zuordnen, erste Abweichung, letzte Verbesserung und Exportwahl
im selben Lauf belegen und die Rückkehr zum Ausgangsstand selbst durchführen.
Die AC0030-Gegenprobe erklärt die passende Korrektur, ersetzt aber nicht
diese vollständige Abnahme. Fehlende Chronologie/Exportprovenienz sind die
nächste gezielt zu ergänzende Berichtslücke; eine Runtimeänderung allein
aufgrund dieses historischen Ausschnitts wäre nicht ausreichend begründet.
