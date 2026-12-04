# ADAPTIVE-FORMMODELS-AP2 · Fortschrittsabhängiges Suchbudget

PR [2110](https://github.com/MobyDickDick/ImageConverter/pull/2110) erweitert den
bestehenden Vergleich der Zwei- und Dreistoppmodelle im Kreis-Pfeil-Pfad.
Der festgehaltene Ausgangsstand ist
`de007f5a29e0d4e8dc29bd74609bb6606f7289fc`.

## Verhalten

Alle Modelle erhalten zunächst eine begrenzte Probe. Reicht das Renderbudget
nicht für die üblichen 24 Renderings je Modell, wird es auf die ausstehenden
Proben verteilt. Bei weniger verfügbaren Renderings als Modellen oder einer
abgelaufenen Bilddeadline kann weiterhin nicht jedes Modell gerendert werden.
Ein semantisch gültiges Ergebnis mit der bestehenden strengen
`preferred_quality` darf den Vergleich früh beenden.

Nach den Proben bestimmen Formscore, bestandene Pixelprüfung, Fortschritt und
Alter der letzten Runde die Reihenfolge. Mindestens ein Prozent Verbesserung
des Formscores **oder** Pixelfehlers zählt als Fortschritt. Damit beendet ein
vorübergehendes Kantenplateau keine noch deutlich besser werdende Registrierung.
Eine fortschreitende Suche erhält bis zu zweimal das Probekontingent, eine
stagnierende Suche die Hälfte. Die verbleibende Renderzahl begrenzt die Runden
zusätzlich entsprechend der Zahl aktiver Alternativen. Wiederkehrende
Erkundungsrunden und die fortgesetzten Suchiteratoren bleiben erhalten.

Referenzhintergrund, Vordergrundmaske, Kanten und Referenzdistanzfeld werden
einmal pro Modellvergleich berechnet. Die Analyse besitzt eine eigene Kopie der
Originalpixel und wird weder über Bilder hinweg gespeichert noch als
Modellfreigabe verwendet. Jede für die Auswahl berücksichtigte neue Ausgabe
behält die vollständige Prüfung. Die Formprüfung, Richtung, Teileliste, Pixelgrenzen und strengere
Frühabschlussmarke bleiben unverändert.

Ein bestandener Kandidat bleibt gegenüber einem nicht bestandenen geschützt;
innerhalb derselben Passgruppe entscheidet der Pixelfehler. Fehlgeschlagene
Modelle, Semantikablehnungen, stagnierende Runden und Abbruchgründe bleiben im
Versuchsbericht sichtbar. Jede Runde nennt ihr zugeteiltes und tatsächlich
verbrauchtes Renderkontingent. Die bestehende Bilddeadline und höchstens
417 Vergleichsrenderings beziehungsweise die kleinere Konfiguration bleiben
verbindlich. Bereits laufende native Renderaufrufe werden weiterhin durch die
bestehende Prozessaufsicht begrenzt.

## Reproduzierbare Actions-Abnahme

Der Workflow `adaptive-form-budget.yml` prüft auf Ubuntu und Windows die
Modellauswahl, beide Pfeilrichtungen, tatsächliche Pixel-/Formgates, gemeinsame
Budgets, abgelaufene Deadlines, Fortsetzung und Schedulerregressionen. Neue
Gegenproben sichern die Chance eines späteren Modells bei kleinem Budget sowie
die unveränderte Fehlererkennung trotz wiederverwendeter Referenzanalyse.

Danach wiederholt er das unveränderte AP1-Manifest mit elf Eingaben dreimal
gegen den Ausgangsstand: gleicher Seed 42, drei Sekunden pro Bild und
448 konfigurierte Renderings, innerhalb des Kreis-Pfeil-Fitters höchstens 417.
Die Messreihenfolge wird in der mittleren Wiederholung umgekehrt.
Originalpixel und Beschreibungen werden gegen die vorhandenen SHA-256-Werte
geprüft. JSONs, Quellhashes, ausgewählte SVGs und JUnit-Ergebnisse werden als
Actions-Artefakte aufbewahrt. Frühere Belege werden nicht überschrieben.

Die sieben Kreis-Pfeil-Einträge bleiben eine bekannte Entwicklungsmenge,
einschliesslich der zwei nicht unterstützten Beschreibungen. Drei analytische
Kontrollen und die ausserhalb dieses Messpfads liegende Bauteilkomposition
bleiben gesondert erkennbar. Jeder verlorene Pass wird ausdrücklich ausgewiesen
und lässt den Vergleich fehlschlagen. Laufzeitmediane und Renderzahlen sind
Messwerte; sie ersetzen die Einzelversuche nicht.

## Ergebnisse und Prüfgrenzen

Der [AP2-Workflow](https://github.com/MobyDickDick/ImageConverter/actions/runs/47420645089)
ist auf beiden Plattformen grün: **je 120 bestandene Tests, keine Fehler und
keine übersprungenen Tests**. Alle drei gepaarten Wiederholungen erhalten die
fünf bisherigen Kreis-Pfeil-Pässe. Vier dieser fünf Ergebnisse haben auf jeder
Plattform einen kleineren Pixelfehler, eines bleibt unverändert. Die zwei nicht
unterstützten Beschreibungen bleiben Ablehnungen. Beide einfachen Kreiskontrollen
bestehen, AC0140_L bleibt ohne bestätigten Fit, AC0152_L ausserhalb des Messpfads.

| Kreis-Pfeil-Median aus drei Wiederholungen | Vorher | AP2 |
| --- | ---: | ---: |
| Ubuntu: Pässe | 5/7 | 5/7 |
| Ubuntu: Sekunden | 8,150 | 8,032 |
| Ubuntu: Renderings | 2072 | 2085 |
| Windows: Pässe | 5/7 | 5/7 |
| Windows: Sekunden | 7,314 | 7,921 |
| Windows: Renderings | 1827 | 2085 |

Unter Windows erhalten zwei zuvor früher beendete, bereits bestandene Fälle
zusätzliche Verfeinerungen; ihre Pixelfehler sinken deutlich. Der zusätzliche
Aufwand macht den Gesamtvergleich dort langsamer. Die kleine Ubuntu-Zeitdifferenz
ist kein belastbarer allgemeiner Beschleunigungsnachweis. Die funktionale
AP2-Abnahme ist erfüllt: bessere gültige Kandidaten werden gewählt, Render-/Zeit-
und Qualitätsgrenzen bleiben erhalten und Fehlversuche sichtbar. Das Ziel von
AP4, mehr Erfolge bei gleicher oder kürzerer Laufzeit, bleibt unbestätigt.

[Versionierte Einzelvergleiche und Quellhashes](../artifacts/evaluation/adaptive_form_budget_v1/summary.json)
ergänzen die vollständigen Actions-Artefakte. Geprüfter Code ist
`6504ebd271a5c51898b98b0e7b915be4085f0ab9`; der abschliessende
Dokumentationscommit verändert weder Runtime noch Tests oder Workflows und
verwendet `[skip ci]`, um die laufenden Prüfungen dieses Codes zu erhalten.

Prüfsnapshot vom 4.12.2026, 21:53 Uhr MEZ: Sieben Workflows sind grün: AP2, Variation and
optimization audit, Free search inventory, Panel and arrow regressions,
Sample and complete search history, Supplied template preview incumbent und
[Stable conversion](https://github.com/MobyDickDick/ImageConverter/actions/runs/47420645115).
**Noch offen sind** die
[breite CI](https://github.com/MobyDickDick/ImageConverter/actions/runs/47420645027),
[vollständige Adapterabnahme](https://github.com/MobyDickDick/ImageConverter/actions/runs/47420645091).
Ein grüner Gesamtnachweis dieser beiden Workflows wird nicht behauptet.
Die erste CI-Ausgabe wurde durch die korrigierte Testdateiliste überholt und
automatisch abgebrochen; sie ist kein Abnahmenachweis.

Es wurden keine lokalen Tests, Konvertierungen oder Benchmarks ausgeführt.
Ein dauerhaftes Gedächtnis über Konvertierungsstarts (AP3), weitere Formfamilien
und eine unabhängige Katalogabnahme (AP4) bleiben ausserhalb dieses Pakets.
