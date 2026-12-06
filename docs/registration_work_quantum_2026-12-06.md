# Zusätzlicher CI-Fehler aus PR 2116 · Allgemeine Registrierung

Der [gemeldete Windows-Vergleich](https://github.com/MobyDickDick/ImageConverter/actions/runs/47575572982/job/145857569474)
ist eine echte Abnahmesperre: Ein zuvor bestandener gepaarter Durchgang von
`AC0140_L` liefert im gelernten Arm keinen SVG-Export. Der Vergleich und seine
Erfolgskriterien bleiben unverändert. Der Fehler wird weder übersprungen noch
als erfolgreicher Wiederholungsversuch umgedeutet.

## Gelesene Belege

Das vorhandene [Windows-Artefakt von Shard 0](https://github.com/MobyDickDick/ImageConverter/actions/runs/47575572982/artifacts/15956259232)
enthält die neun echten CLI-Aufrufe des Falls. Baseline besteht dreimal, die
feste Reihenfolge zweimal und die gelernte Reihenfolge zweimal. Die erfolglosen
Aufrufe enden regulär mit `no_result`; sie erreichen weder die gemeinsame
20-Sekunden-Grenze noch die Grenze von 448 Renderings.

Die registrierten Varianten haben denselben festen Seed 42, aber der lokale
Registrierungsweg endet nach unterschiedlich vielen tatsächlich gemessenen
Varianten. Der erfolglose gelernte Lauf meldet 89 lokale Auswertungen, der
erfolglose feste Lauf 92; erfolgreiche Läufe liegen zwischen 93 und 106 lokalen
Auswertungen. Pixelähnlichkeit allein genügt jeweils nicht: Die zusätzliche
native Modellprüfung bleibt verbindlich. Es handelt sich um eine vorhandene
offengelegte Regression, nicht um eine neue reservierte Entwicklungsfamilie.

Der gemeinsame `_register_steps`-Weg beendete Registrierungen nach höchstens
zwei Sekunden lokaler Messarbeit unabhängig von ihrer Parameterzahl und ihrem
Fortschritt. Die Maschinenlaufzeit kann denselben deterministischen
Koordinatendurchgang deshalb vor oder nach einer erforderlichen Verbesserung
abschneiden. Die vorhandenen Modell-/Rastergrenzen werden dadurch nicht falsch;
die frühe lokale Umverteilung kann aber brauchbare Arbeit verwerfen.

## Allgemeine Korrektur und Prüfung

Die lokale Zeitumverteilung wartet bei einer weiter verbessernden Registrierung
auf ein begrenztes Arbeitskontingent: höchstens `min(patience, 1 + 4*n)` echte
Auswertungen, wobei `n` die Zahl ihrer Parameter ist. Der initiale Kandidat und
zwei beidseitige Koordinatendurchgänge bestimmen diese Grenze; Duplikate werden
weiterhin nicht als echte neue Messungen gezählt. Das ist keine Garantie, dass
jeder Parameter gültig besucht wurde. Stagnations-/Vorschlagsgrenzen bleiben
wirksam. Gemeinsame Deadline, Rendergrenze, Abbruch und Finalisierungsreserve
haben weiterhin Vorrang. Bei kleinen expliziten Kontingenten entsteht kein
zusätzliches Budget. Der Registrierungsbericht nennt Kontingent, Messzeit und
Abschlussgrund.

Unabhängige simulierte Renderkosten prüfen denselben nativen Koordinatenauftrag
mit einem schnellen und einem zehnmal langsameren Renderer. Beide müssen bei
ausreichendem Bildbudget dieselbe vollständige Folge und Lösung erreichen.
Weitere Gegenproben müssen an der gemeinsamen Deadline beziehungsweise
Rendergrenze stoppen. Eine Zwischenregistrierung darf das Gesamtbild nicht
als vollständig geprüft markieren. Bestehende Stagnations-, Scheduler- und
Katalog-Protokollprüfungen bleiben aktiv.

Die vollständige reale AP4-Abnahme läuft unverändert mit drei Armen,
drei Wiederholungen, beiden Plattformen, identischen eingefrorenen Eingaben
und beiden unabhängigen Renderern. Der historische Baseline-Checkout bleibt
unverändert. Kein Sonderfall für einen Bildnamen, keine geänderten Beschreibungen,
Referenz-SVGs oder gelockerten Erfolgsschwellen. Die neue CI-Abnahme ist beim
Implementierungsstand noch ausstehend.

Alle neuen Tests, Konvertierungen und Vergleiche laufen ausschliesslich auf
GitHub Actions. Lokal wurden nur bestehende JSON-/Logbelege gelesen und
Datei-/Diff-Prüfungen ausgeführt. Die parallele Aufgabe DESCRIPTION-SCENE-01
liegt auf einem anderen Branch und gehört nicht zu dieser Korrektur.
