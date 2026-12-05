# ADAPTIVE-FORMMODELS-AP3 · Dauerhaftes Formmodellgedächtnis

PR [2112](https://github.com/MobyDickDick/ImageConverter/pull/2112) ergänzt den
frühen Kreis-Pfeil-Modellvergleich um Erfahrungen aus früheren Starts. Die
Implementierung ist vorhanden; die Actions-Abnahme läuft. Eine allgemeine
Katalog- oder Laufzeitsteigerung ist damit noch nicht nachgewiesen.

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
Suche bleibt nutzbar. Es gibt höchstens 50 Millisekunden Datenbankwartezeit je
Verbindungsoperation. Die Statistik selbst hat noch keine globale Aufbewahrungs-
oder Löschregel. Löschen beziehungsweise ein neuer Pfad setzt die Historie zurück.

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

## Ergebnisstand

Gezielte Abnahme, gepaarter Nutzenvergleich und breite CI sind noch ausstehend.
Die abschliessenden Actions-Links und Messwerte werden nachgetragen.
