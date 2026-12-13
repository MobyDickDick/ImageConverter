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
