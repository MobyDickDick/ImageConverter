# AC0301_1M_sia: erneute Prüfung des gesamten Suchpfads

Die bisherige Antwort „die gemeinsamen Regeln greifen jetzt“ war zu weitgehend:
Die Quellprüfung hat weitere Umgehungen und eine Lücke in der Zeichenreihenfolge
gefunden. Die folgenden Korrekturen liegen uncommittet vor. Laufzeit und
Bildqualität sind nicht geprüft.

| Abschnitt | Befund / Änderung |
| --- | --- |
| Beschreibung | Kreisfüllung Rot und Kreisrand Grau werden jetzt zusätzlich als Farbfamilien erfasst. Der Rand hat eine freie neutrale Helligkeit; Rot behält Variation in Helligkeit, Sättigung und Farbton. Weisse Dreiecksseiten bleiben fest. |
| Sample-Einstieg | Vor dem ersten Rendern und vor Erzeugung der Topologiebaseline wird ein importierbares Sample auf den aktuellen Vertrag projiziert und geprüft. Ist das unmöglich, beginnt die Beschreibungskonvertierung. |
| Gemeinsame Ausrichtung | Die vorhandene `align_sample`-Prüfung kontrolliert jeden Kandidaten vor `render_candidate`. Sie verwendet nun die zusätzlichen Farbvorgaben. |
| Lokaler Kreis-Dreieck-Fitter | Er erhält die Assertions. Bei eingeschriebenem Dreieck ist dessen Radius an den Kreisradius gebunden; die Spitzenrichtung wird übernommen; Weiss wird projiziert. Grauer Kreisrand und rote Füllung behalten ihre variablen Farbtöne. Kreisrandbreite bleibt ein eigener Parameter. |
| Allgemeine Modellvorschläge | Bestehende Geometrieprojektion setzt Randkontakt und Richtung. Die Farbprojektion erhält Rot und Grau. Die SVG-Ausgabe ordnet den gefüllten Elternkreis vor dem Dreieck an, selbst nach freier Permutation der Objekte. |
| Native SVG-Änderungen | Auch diese gehen vor Rendering und Ranking durch `constrain_search_proposal`: bekannte Vorgaben prüfen, bei Bedarf importieren/projizieren, enthaltenes SVG erneut prüfen. So werden native Farbänderungen nicht pauschal verworfen. |
| Vorhandene Starts | Die frühere Ausnahme `existing` überspringt die Geometrieprüfung nicht mehr. Ungültige Starts bestimmen keinen Topologiefilter. |
| Historieneinträge | Bekannte Vorgaben werden geprüft; fehlerhafte Einträge werden nicht mehr mit einer kleinen Strafzahl als Sucheltern importiert. |
| Messung / Auswahl | `existing` und `allow_unrepaired` können das gemeinsame Gate nicht mehr umgehen. Reparierte SVGs werden vor Identitätsberechnung und Rendering geprüft. Die vollständige Endprüfung bleibt zusätzlich bestehen. |
| Fortsetzung / Checkpoints | Der Callback prüft vor seinem eigenen Rendern nochmals die Assertions. Die vorhandene Checkpointprüfung bleibt bestehen. |
| Sichtbarkeit | Eine nach dem Dreieck gezeichnete deckende Kreisfüllung wird auch vom unabhängigen Szenenvalidator zurückgewiesen; richtige Koordinaten allein reichen nicht. |

## Was bleibt veränderbar?

Der Kreisrand hat weiterhin eine freie Breite (`stroke_width`, Feld 5) und einen
freien Grauton (Feld 9 steuert die drei neutralen RGB-Kanäle). Die redundanten
Kanäle 10 und 11 sind bei explizit verlangtem Grau keine unabhängigen Suchachsen.
Das verhindert Violett-/Blaustiche, ohne den Grauton festzuschreiben. Ohne
Grauvorgabe bleiben die RGB-Kanäle unabhängig.

Die Rotfamilie wird als Farbtonbereich um Rot mit Mindestfarbsättigung und
Mindesthelligkeit geprüft, inklusive kleiner Toleranz für 8-Bit-Rundung. Bei
nativen Verläufen werden beide Farbstopps projiziert und deren Farben geprüft.
Die exakten Pixelwerte bleiben Aufgabe der Bildoptimierung.

## Grenzen der Aussage

Ungültige Rohmutationen können entstehen. Entscheidend ist: Sie dürfen erst
nach Reparatur und Prüfung gerendert, bewertet oder als Sucheltern verwendet
werden. Die Änderungen liefern dafür den gemeinsamen Codepfad. Das ist eine
statische Prüfung, keine bestätigte erfolgreiche Konvertierung. Die Beschreibung
legt insbesondere nicht jeden einzelnen Seitenwinkel des Dreiecks fest; die
konkreten Proportionen muss weiterhin die Bildoptimierung ermitteln.

Neue Fälle stehen ausschliesslich in `tests/test_ac0301_search_path.py`, der
aktuellen Stufe `new`. Der angepasste bestehende Kreisrandtest in
`tests/test_shared_primitive_paint.py` gehört zu `rest`.

Keine Tests, Testkonvertierungen, Benchmarks oder CI-Läufe gestartet.
Syntax und `git diff --check` wurden geprüft. In der gelesenen Historie gab es
keine passenden fehlgeschlagenen Einträge; keine Historie bereinigt.

Ausstehend: Anwendung nach Ende/Abbruch der laufenden Benutzerarbeiten neu
starten, `run_tests_new.bat`, bei Grün `run_tests_rest.bat`, danach erneute
Konvertierung und Sichtprüfung. Bestehende Benutzerprozesse und SVG-Artefakte
wurden nicht angehalten oder überschrieben.
