# Vorlagenprüfung und Suche: manuelle Abnahme offen

In der GUI nach dem Laden einer SVG «Vorlage prüfen · Diff anzeigen» wählen.
Die Prüfung verändert die Vorlage nicht und startet keine Optimierung. Sie zeigt
Original, gerenderte Vorlage, vierfach verstärkte absolute RGB-Differenz und
fehlende (blaue) bzw. zusätzliche (rote) Farbdeckung. JPEG-Rauschen und
Kantenglättung erscheinen ebenfalls; eine rote Stelle ist nicht automatisch ein
geometrischer Fehler. Bildmasse bleiben identisch, Darstellung vergrössert Pixel.

«Bestanden» erfordert beide vorhandenen Bildprüfungen und eine nicht leere,
unterstützte Beschreibung ohne Prüffehler. Fehlt der unabhängige Renderer,
bleibt die Prüfung blockiert. Der Bericht enthält Eingabeprüfsummen und wird im
Auftragsordner unter `template-review/report.json` abgelegt. Die Anzeige wird bei
Auftrags-, Vorlagen- oder Beschreibungswechsel ausgeblendet. Die Diffbilder
verwenden bevorzugt den unabhängigen Renderer; fehlt dieser, den primären.
Dies ist eine Prüfung der implementierten Kriterien, kein allgemeines Urteil
über jede denkbare Freitextbeschreibung oder ästhetische Qualität.

Die kontinuierliche Suche mit `initial_svg` verwendet pro Vorschlag 20 Prozent
Zufallswahrscheinlichkeit für den freien Zweig, sonst native Änderungen am
ursprünglichen SVG oder einem in beiden Bildvergleichen verbesserten Nachfolger.
Die SVG-Elemente bleiben bei lokalen Vorschlägen erhalten. Translation, Rotation,
Skalierung, Einzelkoordinaten, Farben, Verläufe und Randdicken sind veränderbar.
Eine vorzeitige Neuberechnung aller Vorlagenformen durch den separaten
Primitivoptimierer entfällt. Die gemeinsame Ausrichtung kann weiterhin vor der
kontinuierlichen Suche stattfinden. Freie Kandidaten müssen die bestehenden
Inventar- und Geometrieschranken einhalten; sie ersetzen die Vorlage als lokalen
Start nur bei Verbesserung beider Bildvergleiche. Ohne unabhängigen Renderer
bleibt dieser Start unverändert. Die Zähler `template_local_proposals` und
`template_free_proposals` sowie `template_free_probability` stehen im Suchbericht.
20 Prozent ist eine Wahrscheinlichkeit pro Vorschlag, keine feste Zeitquote.

Keine Tests, Renderprüfungen, Konvertierungen, Benchmarks oder CI ausgeführt.
Python-Syntax wurde statisch gelesen. Vorbereitete Prüfungen in Stufe `new`:
Diff-Vorzeichen, identische Bilder, fehlender unabhängiger Renderer, bestehender
Vorlagenstart mit lokaler Suche. Zuerst `run_tests.bat new`, bei Grün
`run_tests.bat rest`. Danach GUI neu starten und an AC0204_S die Prüfung vor
und nach einer manuellen SVG-Verformung vergleichen. Innerhalb von fünf Minuten
je Prüfung Setup/Teardown einschliessen, Blockaden protokollieren und fortfahren.
Die tatsächliche Konvergenz und die vollständige GUI-Abnahme bleiben offen.
