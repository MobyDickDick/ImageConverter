# Vorlagenübergabe: allgemeine Korrektur zur Prüfung

Der gespeicherte Auftrag `367cc2d56c37466e90aab14469e024f1` enthält eine
waagerechte Linie in `sample.svg` und eine senkrechte in `live-preview.svg`.
Die gewählte Vorlage ist ausdrücklich geladen und aktiviert. Das Protokoll
beginnt wiederholt mit `no_geometric_model`. Keine neue Konvertierung ausgeführt.

Im Entwurfsworker wurden bisher Ergebnis und Vorschau vor der Vorlage geladen.
Nur der erste Start wurde direkt berücksichtigt. Die geometrische Abnahme konnte
ihn ablehnen; anschliessend wurde ausschliesslich die erzeugte Ausgabedatei als
`initial_svg` übergeben. Ohne diese Datei lief die kontinuierliche Suche ohne
Vorlagenmodus, obwohl die Vorlage noch in den alternativen Starts lag.

Die aktivierte Vorlage steht nun zuerst und wird unabhängig von der Abnahme des
Entwurfsexports als erster Start an die kontinuierliche Suche übergeben. Die
bestehenden Inventarprüfungen bleiben erhalten. Zusätzlich prüft die GUI an der
Auslieferungsgrenze die tatsächlichen Vorschau- und Vorlagenbytes: Nur eine
Verbesserung beider Bildvergleiche darf die Vorlage ersetzen. Unvollständige oder
nicht bessere Messungen behalten die Vorlage. Byteidentische Stände sind erlaubt.
Der Cache ist an Original-, Kandidaten- und Vorlageninhalt gebunden und begrenzt.
Auch ein fehlerhafter Worker oder Phasenwechsel kann dadurch nicht allein durch
eine neue Vorschau-Datei die visuelle Untergrenze zurücksetzen. Keine Bildnamen
oder bildbezogenen Koordinaten sind Bestandteil der Korrektur.

Ausstehend: `run_tests.bat new`, bei Grün `run_tests.bat rest`, danach GUI neu
starten und den echten Vorlagenlauf beurteilen. Regression für die ausgelieferte
Vorschau, unabhängigen Renderer und Cachewechsel steht unter `new`; der bestehende
reale GUI-Vorlagentest bleibt vorbereitet. Pro Prüfung fünf Minuten einschliesslich
Setup/Teardown, Blockaden protokollieren und fortfahren. Keine Tests,
Testkonvertierungen, Benchmarks oder CI gestartet. Änderungen bleiben uncommittet.
