# AP4 · Eingefrorener realer Katalogvergleich

Das Manifest wurde vor dem ersten Actions-Lauf durch reine Metadatenlektüre
eingefroren. 33 Original-JPEGs: elf bekannte AP1-/AP2-Regressionen und 22 zusätzliche
Katalogfälle aus zwölf anderen visuellen Familien. Je Familie wird aus den
historischen Pixelpässen und Nichtpässen der kleinste feste Namenshash gewählt;
fehlt ein Stratum, bleibt es leer. `reserved` und sämtliche Regressionsfamilien
sind von der zusätzlichen Prüfmenge ausgeschlossen. Die Katalogeinträge waren
bereits öffentlich einsehbar: keine Blindabnahme und keine Zufallsstichprobe.

Drei echte CLI-Arme vergleichen die AP1-Ausgangsversion
`de007f5a29e0d4e8dc29bd74609bb6606f7289fc`, die aktuelle AP2-/AP3-Suche ohne
Gedächtnis (`fixed`) und mit Gedächtnis (`learned`). Alle verwenden dieselben
Originalbytes, die hashgebundene vollständige damalige Beschreibungstabelle,
Seed 42, höchstens 448 Renderings und 20 Sekunden Such-/Maximalbudget.
Die Ausgangsversion enthält AP1 und die vollständigen Suchadapter; der Vergleich
isoliert damit AP2/AP3, nicht sämtliche historischen Änderungen seit AP0.

Die erste unvollständige Diagnose verwendete fünf Sekunden; die reale CLI
beendete damit bekannte Kreis-Pfeil-Worker vor Modellabschluss und Export.
Vor der vollständigen Messung wurde deshalb für sämtliche Arme das bereits
in CLI-Abnahmen verwendete 20-Sekundenbudget festgelegt. Der alte Lauf und die
Protokollrevision bleiben im Manifest verlinkt. Auswahl, Originale, Seed,
Rendergrenze, Runtime und Qualitätsgates bleiben erhalten.

Fünf bekannte Kreis-Pfeil-Regressionen trainieren die aktuelle Historie einmal
pro Plattform/Shard. Jeder Prüfversuch erhält eine eigene Kopie dieser Datenbank.
Kein Prüfergebnis trainiert einen anderen Fall oder eine andere Wiederholung.
Das unveränderte Trainingsoriginal wird am Ende erneut gehasht. Das Training ist
ein separat ausgewiesener einmaliger Aufwand; Regressionen sind bekannte Bilder.
Die anderen Familien sind noch nicht an das Formgedächtnis angeschlossen.

Drei Wiederholungen wechseln die Reihenfolge der Arme. Ubuntu und Windows
laufen getrennt, jeweils mit drei Shards. Jeder Fall protokolliert CLI-Wandzeit
einschliesslich Imports, Prozessaufsicht und Export, aktive Kontextzeit,
Renderaufwand, Modellfehlversuche, vollständige Journale und ungefilterte Fehler.
Die unabhängige Nachprüfung wird separat gemessen. Die exportierte SVG muss
die unveränderten Raster-/Komplexitätsgates unter MuPDF und librsvg sowie die
Beschreibungsaussagen bestehen; Kreis-Pfeil-Regressionen zusätzlich den separaten
nativen Topologievertrag. Das ersetzt keinen menschlichen Fachinventaraudit
aller Katalogklassen. Fehlende Ausgabe bleibt ein Fehler im Nenner.

Erfolg, Qualitätsziel und technische Ausführung werden getrennt ausgewiesen:
Mehr bestandene Prüffälle bei höchstens gleicher gesamter CLI-Zeit ist das
AP4-Qualitätsziel. Ein korrekt gemessener negativer Befund darf technisch grün
sein. Verlorene Einzelpässe, unvollständige Paarinventare, fehlende Journale,
Prozessfehler und überschrittene Rendergrenzen machen den Workflow rot.
Suchdeadlines bleiben kooperativ; der echte CLI beaufsichtigt seine Worker.
Worker-Zeitlimits bleiben als Konvertierungsfehler einschliesslich ihrer vom
Aufsichtsprozess gesicherten Zeit-/Renderzähler sichtbar. Die äussere
Messaufsicht beendet einen einzelnen CLI nach 45 Sekunden und
protokolliert ihn als Ausführungsfehler, ohne ihn aus dem Vergleich zu entfernen.

Reproduktion ausschliesslich in GitHub Actions: `adaptive-catalogue.yml`.
Rohdaten, Originale, Exporte, Datenbanken und Logs liegen in den acht
Workflow-Artefakten. Kompakte Abschlusszahlen werden nach der Prüfung hier
versioniert. Der Anteil von etwa einem Drittel am gesamten Katalog kann aus
dieser geschichteten Auswahl nicht statistisch bestätigt werden.

Status: Alle acht Jobs der [Actions-Messung](https://github.com/MobyDickDick/ImageConverter/actions/runs/47533121478)
sind grün. Drei Wiederholungen auf beiden Plattformen: jeweils 8/22 zusätzliche
Prüffälle und 8/11 bekannte Regressionen bestanden, in allen drei Armen gleich.
Keine verlorenen Einzelpässe, keine Zeitlimits oder Rendergrenzenverletzungen.
Das AP4-Qualitätsziel ist nicht erreicht: keine zusätzlichen Erfolge und kein
allgemeiner Zeitgewinn. [Einzelwerte](summary.json) und
[vollständiger Abnahmebericht](../../../docs/adaptive_catalogue_2026-12-05.md)
halten auch Trainingskosten, verbleibende Fehler und CI-Grenzen fest.

## Korrektur der eingefrorenen Texteingabe

Der [Fehler nach einer späteren Katalogbearbeitung](https://github.com/MobyDickDick/ImageConverter/actions/runs/47570620632/job/145832347435)
entstand, weil das alte Manifest die Prüfsumme des damaligen Standes an die
weiterhin bearbeitete Datei `artifacts/images_to_convert/Finale_Wurzelformen_V3.xml`
band. Das Manifest verweist jetzt auf die eigene unveränderliche
`descriptions.xml` in diesem Messverzeichnis. Ihre 446526 Bytes wurden aus
Git-Revision `bfe7dbfddf548b085939b7c37a252da3dffef8a1` wiederhergestellt und
haben weiterhin exakt die ursprüngliche SHA-256-Prüfsumme
`00b2ef519877855a8e6a9bf86644ce65bf2665b469983a4db67586f0a3b1c1ec`.
Die aktuellen Benutzerbeschreibungen bleiben im laufenden Katalog erhalten.

Auch neue Metadaten-Freigaben durch `--freeze` speichern die vollständige
Tabelle einschliesslich Wiederverweisen binär neben ihrem Manifest. Bestehende
Kopien werden nicht überschrieben. CLI-Arme und unabhängige Endprüfung verwenden
beide den manifestgebundenen Snapshot; Änderungen oder fehlende Snapshotbytes
bleiben Fehler. Gegenproben decken Live-Bearbeitung, geänderten Inhalt,
Zeilenenden, fehlende Datei und Überschreibversuche ab.

Die Pfadkorrektur ändert die Manifestprüfsumme, nicht die damaligen
Eingabetexte, Originalbilder oder Budgets. Historische Berichte behalten ihre
ursprünglichen Manifestprüfsummen und Git-Stände; sie werden nicht nachträglich
umgeschrieben. Neue CI-Läufe prüfen die korrigierte Manifestrevision.
