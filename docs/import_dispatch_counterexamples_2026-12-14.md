# Gegenprüfung: doppelte Kennungen, Verläufe und beide Weiterleitungen

Branch: `codex/check-import-dispatch-counterexamples`, uncommittet.
Keine Tests, Mutationstests, Konvertierungen oder pytest-Sammlung gestartet.
Die folgende Fehlererkennung wurde ausschliesslich am Quellpfad nachvollzogen.

| Fehlende oder falsche Korrektur | Vorbereiteter Nachweis / erwartete Abweichung |
| --- | --- |
| Eindeutige Figurkennungen werden ignoriert | Bestehender Rundlauf mit umgeordneten Kreisen erwartet x=[25,75], erhält ohne Zuordnungshilfe x=[75,25]. |
| Eindeutigkeit wird nur im verbleibenden Kandidatenpool geprüft | Bestehender Doppelkennungsfall erwartet x=[70,20,40], würde x=[70,40,20] erhalten. |
| Kennungen werden erst nach der privaten Verlaufsaufbereitung gezählt | Neuer Fall mit `circle_0` an Farbstopp und Kreis erwartet neutrale Reihenfolge x=[70,20]; nach Entfernung der Stoppkennung würde die scheinbar eindeutige Figurkennung x=[20,70] erzwingen. |
| Kennung fehlt im frühen Rückgabepfad der Verlaufsprojektion | Bestehender Drei-Stopp-Fall erwartet x=[20,70]; ohne Registrierung der Kennungen an diesem frühen Ausgang entstehen x=[70,20]. |
| Verlaufsprojektion übernimmt falsche Farbe oder falschen Füllmodus | Drei-Stopp-Fall erwartet ausdrücklich die mittlere Farbe (170/255,0,0), denselben zweiten Farbstopp und den konstanten Füllmodus 0.5. Die bisherigen Positionsasserts allein hätten das nicht erkannt. |
| Grün wird zur allgemeinen Suche umgeleitet | Runtime-Test AC0304_2L_sia verbietet Rasterinitialisierung, Hypothesen und Population und erwartet als erstes natives Angebot `description_circle_triangle_outline`. |
| AC0301 bleibt beim nativen Weg | Komplementärer Runtime-Test verbietet native ModelSelection und erwartet den Einstieg in die ersetzte allgemeine Suche mit genau Kreis, Dreieck und Randkontakt. |

## Neue Implementierungslücke

Die private `_resolve_local_gradient_references`-Aufbereitung entfernt Kennungen
von Farbstopps. Der zuletzt ergänzte globale Zähler lief erst danach und konnte
daher eine doppelte Kennung im ursprünglichen SVG übersehen. `sample_parameters`
zählt jetzt am unveränderten Eingabe-Dokument, vor Stil- und Verlaufsaufbereitung.
Der neue Test kombiniert genau diese beiden bisher getrennt geprüften Bereiche.

Die Zählung allein ersetzt die Zuordnungslogik nicht: Ein kompletter Verzicht
auf jede Kennungspräferenz würde auch den neuen Doppelkennungsfall bestehen.
Dagegen schützt der bestehende positive Test für eindeutige Kennungen. Die
Fälle müssen daher als zusammengehörige Gegenbeispiele in new UND rest geprüft
werden; ein einzelner Doppelkennungsfall kann diese ganze Eigenschaft nicht
beweisen.

## Testausführung bleibt gesperrt

Beide Runtime-Tests ersetzen die tatsächlichen Such-/Modellauswahleinstiege.
Renderer und Pixelbewertung sind explizit verboten; der grüne Fall verbietet auch
jede vorgelagerte Rasterinitialisierung. Übernommene Portfolios/Sessions werden
im Test abgeschaltet. Die Tests bestätigen nur die Weiterleitung und deren
übergebenen Vertrag, nicht das Ergebnis eines nativen Fitters oder einer
Populationsoptimierung.

Neue Datei: `tests/test_input_identity_before_paint_normalization.py`, jeweils
mit und ohne Projektion. Nur diese neue Datei steht in der aktuellen Stufe
`new`. Verstärkte bestehende Tests bleiben in `rest`.

AST-Syntaxprüfung aller 24 geänderten/neuen Python-Dateien und
`git diff --check` sind sauber. Keine Anwendungsmodule für die Prüfung importiert.
Testhistorie und Benutzerprozesse wurden nicht verändert. Ob die vorbereiteten
Tests tatsächlich wie hergeleitet fehlschlagen bzw. bestehen, bleibt bis zu
Benutzers Testausführung unbestätigt.
