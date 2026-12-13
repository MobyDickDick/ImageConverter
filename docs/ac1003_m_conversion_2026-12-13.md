# AC1003_M: statische Fehleranalyse

Die Vorlage ist 20 × 35 Pixel gross und zeigt einen Kreis mit hellem Inneren,
dunklem M und einem dünnen, nach oben führenden Griff.

## Vorhandene Ausgaben

- `artifacts/converted_images/converted_svgs/AC1003_M.svg` enthält nur Kreis
  und Buchstabenpfad. Der Griff fehlt. Die Kreisfüllung ist `#9c999a`, der
  Buchstabe `#adb2b3`; das M ist damit heller als die Kreisfläche.
- `artifacts/converted_images/reports/conversion_bestlist_snapshots/AC1003_M.svg`
  enthält Kreis und ein kurzes Rechteck unten, aber kein M.
- Der vorhandene Inventarbericht enthält eine ältere Beschreibung mit Griff
  nach unten. Seine Messungen vom 22. November melden bei beiden Ausgaben
  vier verletzte Qualitätsgrenzen. Das ist kein Nachweis über einen aktuellen Lauf.
- Die aktuelle XML-Bildbeschreibung legt den Griff bereits nach oben fest.

## Behobene Sprachlücke

Die Formulierung `In den Kreis ist ein "M" hineingeschrieben` wurde weder als
verbindliche Beschriftung erkannt noch vom primitiven Szenenprogramm konsumiert.
Die verbliebenen Anführungszeichen führten dort zur Ablehnung des Programms.
Jetzt wird diese Formulierung erkannt. Auch `Im Kreis ist der Buchstabe "M"
geschrieben` kann das Szenenprogramm verwenden. Der vorbereitete Test verlangt
Kreis, Linie und M sowie Innenlage und Anbindung des Griffs nach oben.

## Ausstehende Prüfung

Keine Tests, Konvertierungen oder Benchmarks ausgeführt. Zuerst
`run_tests_new.bat`, bei Grün `run_tests_rest.bat` manuell starten.
Die vorhandenen SVGs und Berichte wurden nicht erneuert. Eine anschliessende
manuelle Konvertierung muss Griff, Position, Kreisfüllung und Schriftkontrast
gegen die Vorlage prüfen. Diese Änderung garantiert noch keine korrekte
Gesamtkonvertierung; insbesondere die Farbanpassung wurde nicht verändert.

Vorhandene Änderungen anderer Aufgaben bleiben uncommittet erhalten.
Die bisherige Auswahl `tests/test_catalog_relations.py` gehört für diese
Aufgabe zur Stufe `rest`; `new` enthält ausschliesslich das neue Testmodul.


## Nachbesserung mit ausdrücklicher Testfreigabe

Der reale XML-Text enthielt den Schreibfehler `hineingschrieben` statt
`hineingeschrieben`. Beide Katalogdateien sind korrigiert. Die Normalisierung
akzeptiert zusätzlich die alte Schreibweise, ohne zitierte Beschriftungen zu ändern.
Der bisherige Sprachtest verwendete den korrekt geschriebenen Text und deckte
somit den tatsächlichen Katalogeintrag nicht ab.

Die beschriftete Kreisscheibe unterstützt nun auch einen Griff nach oben aus
einem vollständig erkannten Kreis-/Linien-/Textprogramm. Die Kreismessung blendet
den schmalen Griff aus; Griffposition, Schriftlage und Farben werden aus dem
Raster geschätzt und gemeinsam angepasst. Es gibt keine Sonderbehandlung nach
Dateinamen und keine Übernahme einer Muster-SVG. Die bisherigen strikten Verträge
für Kreisscheiben ohne Griff und mit Griff nach unten bleiben erhalten.

Der erste reale Lauf mit alleiniger Schreibfehlerkorrektur schlug weiterhin fehl.
Nach Erweiterung des vorhandenen Modells bestand ein vollständiger CLI-Lauf für
AC1003_M mit Standardbudget und Seed 0 die Modell- und Rastervalidierung. Die
Ausgabe enthält Hintergrund, Kreis, senkrechten Griff nach oben und natives M.
Die reale Vorlage wurde für weitere Läufe in ein separates Eingabeverzeichnis
kopiert, da der Konverter Eingaben beim Abschluss automatisch verschiebt.
Die beim ersten Lauf verschobene Originalvorlage wurde zurückgelegt.

Die gezielte Prüfung umfasst die vorhandenen Labeled-Disk-Regressionen sowie
Katalogtext, beide Schreibweisen und Raster-/Geometrieprüfung von AC1003_M.
Die vollständige übrige Testsuite bleibt zur manuellen Prüfung ausstehend.
Änderungen bleiben auf `codex/ac1003-m-conversion-fix` uncommittet.

Abschliessend: 51 gezielte Tests bestanden. Auch der wiederholte vollständige
CLI-Lauf nach der letzten Codeänderung war erfolgreich. Die geprüfte SVG liegt
zusätzlich unter `artifacts/converted_images/converted_svgs/AC1003_M.svg`.
Messwerte und Laufprotokolle: `artifacts/ac1003_m_fix_review/`.
