# ADAPTIVE-FORMMODELS-AP4 · Reale Wirkungsmessung

Die reale Wirkungsmessung ist durchgeführt. Das AP4-Qualitätsziel ist nicht
erreicht: Keine zusätzliche erfolgreiche Konvertierung und kein allgemeiner
Laufzeitgewinn. Auf Ubuntu und Windows bestehen in allen drei Wiederholungen
dieselben acht von 22 Prüffällen sowie acht von elf bekannten Regressionen.
Kein zuvor bestandener Einzelfall geht gegenüber einem der Kontrollarme verloren.

Die vorab eingefrorene reale Prüfmenge und elf bestehende Regressionen wurden
über die echte CLI auf Ubuntu und Windows dreimal gepaart verglichen.
[Protokoll, Eingaben und Grenzen](../artifacts/evaluation/adaptive_catalogue_v1/README.md),
[Manifest](../artifacts/evaluation/adaptive_catalogue_v1/manifest.json).

Der Workflow `adaptive-catalogue.yml` prüft zusätzlich, dass fehlende Paare,
geänderte Originale/Beschreibungen, verlorene Pässe und ein bloss schnellerer
Lauf ohne zusätzliche Erfolge keine positive AP4-Abnahme erzeugen.
Alle acht Jobs des neuen
[Actions-Vergleichs](https://github.com/MobyDickDick/ImageConverter/actions/runs/47533121478)
sind grün: sechs Messshards mit je acht bestandenen Protokolltests ohne Skip/Xfail
und zwei vollständige Gesamtauswertungen. 594 Vergleichskonvertierungen und
30 zusätzliche Trainingsläufe sind vollständig erhalten. Alle fünf Trainingsfälle
bestehen in jedem Shard beide Renderer und den separaten Kreis-Pfeil-Vertrag.

| 22 Prüffälle, Median der Summen aus drei Wiederholungen | AP1-Ausgangsversion | Aktuell ohne Gedächtnis | Aktuell gelernt |
| --- | ---: | ---: | ---: |
| Ubuntu: bestanden | 8/22 | 8/22 | 8/22 |
| Ubuntu: gesamte CLI-Zeit | 108,868 s | 109,123 s | 108,974 s |
| Ubuntu: aktive Kontextzeit | 88,750 s | 89,093 s | 89,002 s |
| Ubuntu: tatsächliche Renderings | 2219 | 2225 | 2221 |
| Windows: bestanden | 8/22 | 8/22 | 8/22 |
| Windows: gesamte CLI-Zeit | 89,922 s | 89,955 s | 90,031 s |
| Windows: aktive Kontextzeit | 71,389 s | 71,297 s | 71,387 s |
| Windows: tatsächliche Renderings | 2275 | 2275 | 2275 |

Die zusätzlichen Prüffamilien sind noch nicht an das Kreis-Pfeil-Formgedächtnis
angeschlossen; die Journale enthalten dort keine Formmodellversuche. Die kleinen
Zeitunterschiede belegen keine Verbesserung. Diese Auswahl enthält historisch
erfolgreiche und erfolglose Bilder; ihre früheren Statuswerte dienen nur der
Schichtung, nicht als aktuelle Qualitätsfreigabe.

| Elf bekannte Regressionen, gleiche Auswertung | AP1-Ausgangsversion | Aktuell ohne Gedächtnis | Aktuell gelernt |
| --- | ---: | ---: | ---: |
| Ubuntu: bestanden | 8/11 | 8/11 | 8/11 |
| Ubuntu: gesamte CLI-Zeit | 59,797 s | 67,765 s | 68,361 s |
| Ubuntu: aktive Kontextzeit | 50,172 s | 58,149 s | 58,724 s |
| Ubuntu: Renderings | 1780 | 2188 | 2187 |
| Windows: bestanden | 8/11 | 8/11 | 8/11 |
| Windows: gesamte CLI-Zeit | 55,470 s | 58,406 s | 57,577 s |
| Windows: aktive Kontextzeit | 46,236 s | 49,154 s | 48,079 s |
| Windows: Renderings | 2004 | 2255 | 2110 |

Die gelernte Suche kostet gegenüber der Ausgangsversion im bekannten Bestand
auf Ubuntu rund 14 Prozent und auf Windows rund vier Prozent mehr CLI-Zeit.
Gegenüber dem aktuellen festen Kontrollarm spart sie nur unter Windows etwas
Zeit und Renderings. Das frühere synthetische AP3-Ergebnis bleibt ein eigener
Vergleich; es darf nicht auf reale Katalogfamilien übertragen werden.

Das einmalige Training wird pro Shard unabhängig wiederholt. Die fünf CLI-Läufe
kosten auf Ubuntu 42,509 / 42,926 / 72,614 Sekunden, auf Windows
39,874 / 53,124 / 40,421 Sekunden. Diese Kosten sind zusätzlich zu den Tabellen
zu berücksichtigen. Die Streuung zwischen Runnern bleibt sichtbar. Prüffälle
starten jeweils mit einer unveränderten Kopie ihres Shard-Trainings; es gibt
keinen Informationsfluss zwischen Prüffällen oder Wiederholungen.

Elf der 22 Prüffälle erhalten keine exportierte SVG. Drei weitere Exporte
scheitern an den unveränderten unabhängigen Gates: `AC0921_L` an der
Beschreibungsprüfung, zusätzlich bei librsvg an der Vordergrundüberdeckung;
`GE1101_S` und `GE9043_1S` an mehreren Rastergates. Beide Renderer stimmen im
endgültigen Pass-/Fehlerurteil überein. Die drei bekannten Ablehnungen sind
`GE0037_M`, `GE0037_L` und die explizite Komposition `AC0152_L`.
Fehlergründe und sämtliche Wiederholungen stehen im
[versionierten Einzelvergleich](../artifacts/evaluation/adaptive_catalogue_v1/summary.json).

Die Messung bezieht sich auf Code
`e9af2838db5ca93ddceba28612c4241da44bfccb`, die Ausgangsversion auf
`de007f5a29e0d4e8dc29bd74609bb6606f7289fc`. Die Ausgangsversion enthält AP1
und die vollständigen Suchadapter; gemessen wird die zusätzliche Wirkung von
AP2/AP3. Alle Arme verwenden identische Originale, vollständige aktuelle
Beschreibungstabelle, Seed 42, 448 Renderings und 20 Sekunden Such-/Maximalbudget.
Imports, Aufsicht und Export sind in der CLI-Zeit enthalten; externe
Nachprüfungen sind separat protokolliert. Kein Prozess-/Worker-Timeout und
keine Rendergrenzenverletzung trat in der vollständigen Messung auf.

Die erste unvollständige Fünfsekundendiagnose war für die gesamte CLI zu kurz;
das identische Budget aller Arme wurde vor der vollständigen Messung auf die
bereits in CLI-Abnahmen verwendeten 20 Sekunden festgelegt. Der ursprüngliche
Lauf bleibt verlinkt. Zwei vorausgehende Protokollfehler wurden behoben: die
Grossschreibung einer `.JPG`-Endung und automatische Windows-Zeilenenden der
XML-Tabelle. Die Dateiinhalte und die Bildauswahl sind erhalten; `.gitattributes`
sichert jetzt die bytegleiche Beschreibungstabelle. Keine lokalen Tests,
Renderings oder Konvertierungen wurden ausgeführt.

Alle elf Adapterjobs sowie die Vorlagen- und Suchhistorienworkflows waren zum
Messabschluss grün. Die breite Projekt-CI lief zu diesem Zeitpunkt noch; ihr
verbindlicher Status für den abschliessenden PR-Stand steht in den
[PR-Checks](https://github.com/MobyDickDick/ImageConverter/pull/2113/checks).
Die bestehende breite CI umfasst Profile mit dokumentierten Skips/Xfails und
zusätzliche Katalogshards; die neue Abnahme verwendet keine solchen Ausnahmen.

Die zusätzliche Prüfmenge bleibt für weitere Entwicklung offengelegt und dient
künftig als Regression. Eine weitere unabhängige Abnahme benötigt neue,
vorab reservierte Familien. Die geschichtete Auswahl erlaubt keine statistische
Bestätigung eines Erfolgsanteils von etwa einem Drittel am gesamten Katalog.
Die bestehenden Beschreibungsaussagen und Rastergates ersetzen ausserdem keinen
menschlichen vollständigen Fachinventaraudit aller Klassen.

Die AP4-Messung ist abgeschlossen; die Qualitätsabnahme bleibt offen.
Die anschliessende [Strategieprüfung vom 5.12.2026](conversion_strategy_2026-12-05.md)
priorisiert zuerst gemeinsame Fehlerdiagnose, vollständige Szenenübersetzung
und gekoppelte Geometrie. Der zuvor vorgesehene unmittelbare Ausbau des
Formmodellvergleichs auf weitere Familien ist damit nachgeordnet; er benötigt
eine belegte gemeinsame Fähigkeitslücke und neue vorab reservierte Prüffamilien.
Runtime, Beschreibungen und Qualitätsgrenzen wurden für dieses Messpaket
nicht geändert.
