# KONS-01: gespeicherte Konvertierungen auswerten

Erklärung und Ergebnis: [KONS-01-Bericht](../../../docs/kons01_erfolgsbestand_und_qualitaet_2026-12-30.md).
Es wurden keine Tests, Konvertierungen oder SVG-Renderings gestartet.

## Dateien und Zeilenbezug

- `conversion_success_inventory_v1.csv`: genau 786 Zeilen, eine je Dateivariante
  mit gespeichertem Pixelpass. Varianten sind keine unabhängigen Formfamilien.
- `catalog_status_inventory_v1.csv`: genau 1.786 Zeilen für die vollständige
  Statusbilanz desselben Berichts, einschliesslich der Fehlschläge.
- `manual_approval_inventory_v1.csv`: 171 aktive positive Freigabeverweise.
  Ein Verweis kann zu mehreren Katalogvarianten mit identischen Pixeln passen.
  Diese Zuordnung wird nicht als Zahl unabhängiger Benutzerbewertungen behandelt.
- `saved_success_observations_v1.json`: die tatsächlich ausgewerteten Texte,
  Hashes und gespeicherten Rendererwerte der 786 Fälle, ohne Bilder/SVG-Kopien.
- `audit_summary.json`: Summen, Quellen-Prüfsummen, Metadaten, beobachtete Grenzen,
  Verteilungen und Einschränkungen. Kein neuer Konvertierungsbericht.
- `conversion_quality_profile_v1.json`: eingefrorene Beschreibung des bestehenden
  Pixelprofils plus Anforderungen an eine spätere vollständige Abnahme. Diese
  Datei ist keine in den Konverter integrierte neue Konfiguration.
- `existing_test_evidence.json`: 95 vorhandene bestandene Einzelprüfungen aus
  sieben Modulen, ohne deren historische Quellbindung nachträglich zu erfinden.
- `validation.json`: Ergebnis der Daten-, Format-, Profil- und Linkkontrolle;
  ausdrücklich kein Testlauf oder Rendering.
- `build_inventory.py`: Offline-Auswertung der fest benannten gespeicherten
  Quelldateien; keine Imports von Konverter, SVG-Renderer oder Teststarter.

## Wichtigste Felder im Erfolgsinventar

| Feld | Bedeutung |
|---|---|
| `image_sha256`, `svg_sha256` | Prüfsummen der ursprünglichen Dateibytes im eingefrorenen Bericht |
| `description_sha256` | SHA-256 des exakten UTF-8-Textes aus diesem Bericht |
| `image_bytes_match` | Ob die gegenwärtige Originaldatei noch diese Bytes besitzt |
| `svg_binding` | Hauptpfad passt / andere protokollierte Kopie passt / manuelle Freigabekopie passt / keine passende aktuelle Kopie |
| `matching_svg_copy` | Tatsächlich per Prüfsumme gefundene passende Kopie, andernfalls leer |
| `pixel_status` | Historischer gespeicherter `pixel_pass`; keine aktuelle Neumessung |
| `independent_semantic_status` | Hier durchgehend `unverified`, weil dieser Bericht keine vollständige unabhängige Beschreibungskontrolle enthält |
| `manual_review_status` | Exaktes freigegebenes Paar mit gleicher Beschreibung / Paar mit anderer Beschreibung / andere SVG für dieselben Pixel / keine verifizierte Freigabe gefunden |
| `manual_approval_records`, `manual_approval_kinds` | Zugeordnete aktive Freigabeverweise und Entscheidung über Vorlage oder Ergebnis |
| `saved_template_copy_matches` | Eine protokollierte gleichlautende SVG-Kopie liegt unter Samples; keine Behauptung manueller Urheberschaft |
| `archive_pair_matches` | Gleichheit mit dem archivierten, hashgebundenen Quell-/SVG-Paar; allein noch kein unabhängiger Semantikpass |
| `conversion_strategy` | `unknown`; Kandidatenmessungen enthalten keine eindeutige Strategieherkunft |
| `mupdf_*`, `librsvg_*` | Gespeicherte Werte pro Renderer; wirksame und binäre Vordergrund-IoU bleiben getrennt |

Leerwerte bedeuten fehlenden Beleg, nicht den Zahlenwert null oder eine negative
Benutzerentscheidung. `True`/`False` in CSV sind Boolesche Angaben, keine
Benotungen. Für Textgleichheit bei manuellen Freigaben wird nur Leerraum
vereinheitlicht; Originaltext und exakte Prüfsumme bleiben erhalten.

Eine manuelle Quellenidentität vergleicht dekodierte RGB-Pixel mit Dimensionen
nach der normalen GUI-Upload-Normalisierung. JPEG-Dateihash, normalisierte
PNG-Datei und diese Pixelidentität sind drei verschiedene Prüfsummen.

## Gültigkeitsgrenze

Die Zahlen beziehen sich auf den in `audit_summary.json` benannten Bericht
und die beim Audit gelesenen aktuellen Dateien/Freigabeverweise. Spätere
Änderungen können deren Zuordnung verändern. Ein Archiv, ein Dateiname, eine
manuelle Freigabe oder eine visuelle Klassenannotation ersetzt keine fehlende
automatische Prüfung. Kalibrierte Fehlannahme-/Fehlablehnungsraten sind mangels
systematischer negativer menschlicher Labels nicht verfügbar.
