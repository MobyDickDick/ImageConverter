# Allgemeine Grössensuche für native Teilbaugruppen

Branch `codex/general-template-semantic-repair`; Änderungen uncommittet.
Die uncommitteten Änderungen des vorigen Auftrags bleiben erhalten.

## Befund aus dem bereits vorhandenen Prüflauf

Der Bericht `.tmp/ac0203-check/refined.json` enthält 557 Bewertungen,
83 Restfehler-Skalierungsvorschläge, keine übernommene Restfehler-Skalierung,
`coordinate=0` und `anchored_resize=0`. Die fortgesetzte Suche meldet
163 Topologieablehnungen und 118 Ablehnungen wegen vertikaler Symmetrie.
Der Bericht unterscheidet die 83 Vorschläge nicht nach Teilform. Daraus ist
nicht ablesbar, wie oft konkret das kleine Quadrat vorgeschlagen wurde.

Die Codeprüfung erklärt drei allgemeine Hindernisse:

- Die Vorlagenroute überspringt die lokale Parametersuche. Ihr bisheriger
  nativer Baugruppenoperator bevorzugt die grösste geschlossene Form. Nur
  der zusätzliche Restfehleroperator wählt reihum auch kleinere Teilformen.
  Ohne verwertbare Restfehlerrichtung gibt dieser keinen Vorschlag ab.
- Der Restfehleroperator verwendet einen strengeren Messaufruf als die
  übrigen lokalen Vorlagenänderungen. Ein unverändert vorhandener
  Symmetriefehler kann deshalb eine korrekte Grössenänderung an einem
  anderen Teil vor dem Rendering ausschliessen.
- Der lokale Vorlagenelternkandidat wurde nur aktualisiert, wenn sämtliche
  Pixelziele auf beiden Renderern dominierten. Die globale Suche verwendet
  dagegen eine beschreibungsorientierte Rangfolge. Eine semantische Reparatur
  mit vorübergehend schlechteren Pixelwerten konnte zwar global gewinnen,
  aber lokale Vorlagenversuche gingen weiterhin von der fehlerhaften Form aus.

## Änderung

`native_resize` variiert jede unterstützte geschlossene Teilform reihum in
beide Richtungen, unabhängig von Bildnamen, Katalognummern und Restfehlern.
Die Schrittfolge beträgt minus/plus 0,25, 0,5, 1 und 2 angezeigte Pixel,
jeweils begrenzt auf acht Prozent der grössten Teilformausdehnung. Pro Runde
werden erst alle Teilformen besucht, dann folgt der nächste Schritt.

Die Vorlagenroute verwendet zwei von acht lokalen Plätzen für diese Suche;
der Restfehlerplatz und die übrigen nativen Änderungen bleiben erhalten.
Gemeinsam mit der Teilform werden enthaltene Striche und Schrift sowie nur
das nahe Ende angeschlossener gerader SVG-Linien angepasst. Die entfernte
Verbindung, native Gradienten und SVG-Vektoren bleiben erhalten. Die bereits
vorhandene Restfehlergeometrie wird dafür gemeinsam genutzt.

Restfehleränderungen dürfen wie andere lokale native Vorlagenänderungen
zunächst gemessen werden, ohne alle bestehenden Geometriefehler bereits
repariert zu haben. Inventar und Vorlagentopologie werden weiterhin vorab
geprüft; die vollständige Rangfolge prüft weiterhin die Beschreibung.

Der Vorlagen-Suchstart verwendet nun ebenfalls die beschreibungsorientierte
Rangfolge, mit Bestätigung durch den unabhängigen Renderer. Dies verändert
die Suchrichtung, nicht die Freigabe: Die strengere Ersetzungsregel in
`imageConverterSample.save_checkpoint`, Qualitätsgrenzen, Symmetrieprüfung
und Topologieschutz bleiben bestehen. Eine Grössenänderung ist ein Versuch,
keine automatische Übernahme.

Neue Berichtsfelder zählen Grössenversuche und globale Verbesserungen je
Teilform sowie die kleinste/grösste vorgeschlagene Skalierung. Die Teilkennung
bezieht sich auf die SVG-Traversierung dieses Suchstarts; sie ist keine
bildübergreifende Objektidentität. Skalierungen sind relativ zum jeweiligen
Elternkandidaten, keine absolute Grössenhistorie.

## Grenzen und Prüfung

Die geradlinige Anschlussanpassung unterstützt SVG-`line`-Elemente. Andere
externe Pfadverbinder werden nicht geraten. Falsche Kontaktannahmen und
unsymmetrische Änderungen zusammengehöriger Gegenstücke können weiterhin
an den unveränderten Prüfern scheitern. Der Suchstart kann Pixel-Sättel
überqueren; die endgültige Übernahme bleibt strenger. Eine erfolgreiche
Konvertierung des konkreten Bildes ist damit noch nicht nachgewiesen.

Neue vorbereitete Tests prüfen die gleichberechtigte Grössenabdeckung eines
kleinen Quadrats neben einer grösseren Form, beide Richtungen, Diagonalen,
Anschlussenden, Rotation/Skalierung, native Gradienten und die Übernahme
eines semantisch besseren Suchstarts trotz schlechterer Werte beider Renderer.
Nur `tests/test_native_assembly_resize.py` und
`tests/test_template_search_parent.py` gehören im aktuellen manuellen Plan zu
`new`; alle bestehenden Tests und die vorige Server-Testdatei zu `rest`.

Keine Tests, Renderer, Konvertierungen, Benchmarks oder CI gestartet.
Nur vorhandene Belege gelesen sowie Python-AST, JSON und Diff statisch geprüft.
Ausstehend: `run_tests_new.bat`, bei Grün `run_tests_rest.bat` und anschliessend
Neustart des Webservers und visuelle Prüfung eines echten Laufs. Der finale
Commit bleibt beim Benutzer.
