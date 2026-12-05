# ADAPTIVE-FORMMODELS-AP3 · Dauerhaftes Formmodellgedächtnis

PR [2112](https://github.com/MobyDickDick/ImageConverter/pull/2112) ergänzt den
frühen Kreis-Pfeil-Modellvergleich um Erfahrungen aus früheren Starts. Die
funktionale Umsetzung und der Nutzen auf neuen synthetischen Bildern innerhalb
dieser Familie sind nachgewiesen. Eine allgemeine Katalog- oder
Laufzeitsteigerung über weitere Formfamilien ist damit noch nicht nachgewiesen.

## Verhalten und Bedienung

CLI-Konvertierungen speichern standardmässig unter
`AUSGABE/search/form-history.sqlite3`. `--form-memory PFAD` legt einen gemeinsamen
Speicher für mehrere Ausgabeordner fest. Die Webkonvertierung verwendet
`form-history.sqlite3` im GUI-Arbeitsverzeichnis und reicht den Pfad an den
überwachten CLI-Worker weiter. Damit gelten Erfahrungen auch für neue Seeds und
neue Jobs. Der Server lädt die Änderung nach einem Neustart.

`--form-history fixed` deaktiviert Lesen und Schreiben dieses Speichers und
verwendet die ursprüngliche Modellreihenfolge. Der Seed, der AP2-Scheduler,
die Qualitätsgates und die Grenzen bleiben für einen gepaarten Vergleich gleich.
Diese Option ist unabhängig von `--search-policy fixed` und vom früheren
`strategy_memory.json` des Kompatibilitätsmodus. Der neue Speicher enthält keine
Vorlagen-SVGs und übernimmt keine Geometrie oder Farben eines anderen Bildes.

Je Formfamilie, Pfeilrichtung und Modell werden Versuche, bestandene lokale
Form-/Pixelprüfungen, strengere Frühabschlüsse, Renderings und Suchzeit
gespeichert. Verifizierte Erfolge pro Renderaufwand bestimmen die anfängliche
Reihenfolge. Die bisherige reservierte Probe für weitere Modelle und die
wiederkehrende Erkundung bleiben erhalten. Ein bereits semantisch gültiger,
besonders guter Kandidat darf wie zuvor früh abschliessen.

## Negative Evidenz und Grenzen

Erfolglose Parameterbereiche sind an Originalpixel einschliesslich Dimensionen,
den vollständigen Beschreibungstext, Familie/Richtung und einen Hash der
beteiligten Fitter-, Prüf-, Render- und Gedächtnisimplementierung sowie der
nativen Bibliotheksversionen gebunden. Ein anderer Seed ändert diese Bindung
nicht. Neue Bilder und geänderte Beschreibungen erhalten keine alten
Parameterablehnungen. Modellwechsel und geänderte Prüfversionen ebenfalls nicht.

Der ursprüngliche bildbasierte Start jedes Modells wird immer frisch gerendert
und geprüft. Spätere Vorschläge innerhalb bekannter fehlgeschlagener Bereiche
können übersprungen werden: höchstens 0,03 Parametereinheiten je Geometriewert
und 0,1 je Farbwert. Es wird dafür kein alter Fehlerwert oder Erfolg eingesetzt.
Unvollständige Modelle, falsche Richtung und schlechte Pixel bleiben Ablehnungen.

Identische und optisch kaum veränderte Fehlversuche werden nicht als neue
Strategieerkenntnis gezählt. Hierzu werden 12×12-BGR-Flächenmittel verglichen:
höchstens zwei Intensitätsstufen maximale und 0,5 mittlere Abweichung.
Pro Bild/Modell werden höchstens 512 Fehlerscheinungen gespeichert. Das ist ein
begrenztes negatives Gedächtnis, kein Beweis, dass jeder ähnlich aussehende
Entwurf dieselbe Geometrie hat. Die Erscheinungsähnlichkeit entwertet nur neue
Statistik; das Überspringen verwendet die deutlich engere Parameterbindung.

SQLite-Transaktionen koordinieren parallele Prozesse. Eine gesperrte,
beschädigte oder nicht beschreibbare Datenbank wird im Versuchsbericht als
`unavailable` beziehungsweise `write_unavailable` ausgewiesen; die aktuelle
Suche bleibt nutzbar. SQLite verwendet bei Sperrkonflikten ein Wartezeitlimit
von 50 Millisekunden. Parallele Schreiber können dieses Limit unter Last
erreichen; ihre dann ausdrücklich abgewiesenen Statistikupdates werden nicht
nachträglich erneut geschrieben. Bestätigte Transaktionen bleiben vollständig
und zählen gleiche Evidenz nur einmal. Das Gedächtnis ist damit kein lückenloses
Auditprotokoll aller Konvertierungen. Die Statistik selbst hat noch keine
globale Aufbewahrungs- oder Löschregel. Löschen beziehungsweise ein neuer Pfad
setzt die Historie zurück.

## Reproduzierbare GitHub-Abnahme

Alle Tests, Rendervergleiche und Konvertierungen laufen ausschliesslich auf
GitHub Actions. Lokal wurden nur Quellen gelesen, bearbeitet und Diffs geprüft.

Der Workflow `form-strategy-memory.yml` prüft auf Ubuntu und Windows Persistenz,
Versions-/Bild-/Textbindung, ähnliche negative Evidenz, unveränderte
Semantik-/Pixelgates, Alternativproben, Rendergrenzen, konkurrierende Schreiber,
beschädigte Speicher und die bestehenden Kreis-Pfeil-/Workerregressionen.
Zwei echte CLI-Neustarts mit unterschiedlichen Seeds, getrennten Ausgabeordnern
und gemeinsamem Speicher prüfen zusätzlich die Übergabe durch den überwachten
Prozess sowie die tatsächlichen exportierten SVGs.

Der neue Vergleich friert vier Trainings- und sechs separat spezifizierte
Prüfgeometrien im Werkzeug ein. Alle liegen innerhalb der bekannten
Kreis-Pfeil-Familie. Drei gepaarte Wiederholungen verwenden denselben Seed,
höchstens 417 Renderings und fünf Sekunden Bildbudget. Die Reihenfolge
`fixed`/`learned` wird abgewechselt. Jeder Prüffall startet mit einer Kopie
derselben Trainingsdatenbank; Prüfresultate anderer Bilder oder Wiederholungen
werden nicht zum Training. Die Trainingsdatei bleibt hashgleich. Originale,
Ausgaben, Quellhashes, Einzelversuche und Fehlversuche liegen im Actions-Artefakt.

Diese neuen synthetischen Bilder sind eine kontrollierte Prüfung innerhalb
zweier Richtungsgruppen. Eine unabhängige reale Familien-/Katalogabnahme und
die Wirkung auf weitere Formfamilien bleiben AP4 beziehungsweise einem
weiteren Modellanschluss vorbehalten. Die eingefrorene AP1-/AP2-Katalogmenge
bleibt eine eigene Regression und wird nicht als ungesehene Prüfmenge ausgegeben.

## Ergebnisse und Actions-Belege

Der festgehaltene Vergleich gehört zu Code
`3a498bc11a5cfaf0853e8b87fef36290481a8dfd`. Die Runtime bleibt im
abschliessenden Dokumentations-/Testcommit unverändert. Vier Trainingsbilder
und alle sechs zuvor ungetesteten Prüfgeometrien bestehen auf beiden Plattformen
mit MuPDF und librsvg. Alle drei Wiederholungen erhalten sechs von sechs
bestandenen Fällen; es gibt keine zusätzliche erfolgreiche Konvertierung.

| Median der sechs Prüfbilder, drei Wiederholungen | Feste Modellreihenfolge | Gelernt |
| --- | ---: | ---: |
| Ubuntu: bestandene Fälle | 6/6 | 6/6 |
| Ubuntu: Suchzeit | 1,872 s | 1,319 s |
| Ubuntu: Renderings | 387 | 267 |
| Windows: bestandene Fälle | 6/6 | 6/6 |
| Windows: Suchzeit | 1,703 s | 1,423 s |
| Windows: Renderings | 288 | 240 |

Die Suchzeit sinkt in diesem begrenzten Vergleich um rund 30 Prozent auf Ubuntu
und 16 Prozent auf Windows, die Renderzahl um 31 beziehungsweise 17 Prozent.
Die separat gemessene einmalige Trainingssuche kostet 1,632 beziehungsweise
3,141 Sekunden. Imports, unabhängige Abschlussmessungen und vollständiger
CLI-/GUI-Export sind nicht Teil dieser Suchzeit; Lesen und Schreiben des
Formgedächtnisses sind enthalten. Die Messung belegt keinen gleich grossen
Zeitgewinn bei beliebigen Konvertierungen.

Ein weiterer Windows-Runner mit identischem Code bestätigt den positiven
Suchvergleich bei erneut dreimal 6/6: 3,158 → 2,892 Sekunden und 428 → 386
Renderings. Die absoluten Kosten unterscheiden sich damit zwischen Runnern;
die relative Zeitersparnis beträgt in diesen beiden Windows-Läufen rund acht
bis 16 Prozent. Auch diese Wiederholung bleibt in den Messdaten enthalten.

[Vergleichslauf und vollständige Artefakte](https://github.com/MobyDickDick/ImageConverter/actions/runs/47498807072)
sowie [versionierte Einzelwerte und Hashes](../artifacts/evaluation/form_strategy_memory_v1/summary.json)
halten alle 72 gepaarten Prüfversuche und acht Trainingsversuche fest.
[Eingefrorene Geometrien und Budgets](../artifacts/evaluation/form_strategy_memory_v1/manifest.json)
sind vor den Messungen im Vergleichswerkzeug definiert worden und wurden
anschliessend nicht angepasst. Die neue Prüfmenge bleibt für weitere Entwicklung
offengelegt; eine nachfolgende unabhängige Abnahme benötigt neue Eingaben.

Die [gezielte Ubuntu-Abnahme](https://github.com/MobyDickDick/ImageConverter/actions/runs/47498807072/job/145607986220)
besteht mit **117 Tests, ohne Skip/Xfail**. Der erste Windows-Lauf besteht alle
neuen AP3-Prüfungen und insgesamt 116 Tests, scheitert aber am bestehenden
Containment-Zeitmessungstest: Nach `sleep(1.1)` werden 1,093 statt mindestens
1,1 Sekunden protokolliert; die gezielte Wiederholung misst 1,094 Sekunden und
bestätigt denselben Testfehler. Der Abschlussstand gibt der simulierten Verzögerung
mit `sleep(1.2)` Abstand von dieser Windows-Uhrgrenze; die Einsekunden-Deadline,
das Verbot einer Worker-Freigabe und die Mindestlücke von 1,1 Sekunden bleiben
unverändert. Dieser Stand prüft alle 117 Tests erneut auf beiden Plattformen.
Die neue CLI-Abnahme hat ein explizites, bei Ablauf fehlschlagendes Zeitlimit;
ein geerbtes Timeout-Xfail darf sie nicht ersetzen.

Der verbindliche Status der gezielten und breiten Prüfungen für die jeweilige
PR-Revision steht in den [aktuellen PR-Checks](https://github.com/MobyDickDick/ImageConverter/pull/2112/checks).
Der neue Workflow ergänzt die bestehende breite CI, die Adapterabnahme sowie
AP2-, GUI-, Katalog- und Suchregressionen. Historische Skips/Xfails dieser
breiten Profile bleiben in ihren Artefakten ausgewiesen.

Zwei vorausgehende Prüfanläufe wurden korrigiert: ein Syntaxfehler im neuen
Messwerkzeug und eine falsche Annahme des CLI-Integrationstests, dass
Workerberichte im Konsolenlog des Elternprozesses stehen. Der Test liest jetzt
das tatsächlich persistierte `search/progress.jsonl`. Die ursprünglichen
fehlgeschlagenen Actions-Läufe bleiben in der PR-Historie sichtbar.

Damit ist AP3 innerhalb des vorhandenen Kreis-Pfeil-Modellvergleichs funktional
abgeschlossen und an neuen synthetischen Bildern mit gleichem Budget und
gleicher Erfolgsquote schneller. Als nächstes folgt AP4: unveränderte reale
Katalogeingaben, getrennte Motivfamilien, einschliesslich Fehlversuchen, fair
gegen eine Ausgangsversion messen. Weitere Formfamilien benötigen weiterhin
einen expliziten Anschluss an den Formmodellvergleich.
