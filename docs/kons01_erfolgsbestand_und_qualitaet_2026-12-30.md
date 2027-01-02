# KONS-01: Erfolgsbestand und nachvollziehbare Qualitätskriterien

Stand: 30.12.2026, Arbeitsbranch `test`. Reine Auswertung gespeicherter Daten
und Codelektüre. Keine neuen Tests, Renderings, Konvertierungen oder CI-Läufe.
Produktcode und bestehende Grenzwerte bleiben unverändert.

## Ergebnis

**786 gespeicherte Pixelpässe sind nachvollziehbar aufgelistet. Sie sind keine
786 unabhängig auf vollständige Beschreibungstreue geprüften Konvertierungen.**
Der Katalogprüfer übergibt an seine Qualitätsmessung keine Beschreibung.
`semantic_revalidated=false` ist damit eine echte Evidenzgrenze, kein Beleg,
dass alle Ergebnisse semantisch falsch wären.

| Aussage | Gesicherter Stand |
|---|---:|
| Katalogbilder insgesamt | 1.786 |
| Gespeicherter Pixelpass beider Renderer | 786 |
| Gespeicherter Pixel-Fehlschlag | 919 |
| Ohne SVG / reserviert / Messfehler | 52 / 27 / 2 |
| Pixelpässe mit aktuell passender SVG am protokollierten Hauptpfad | 734 |
| Pixelpass mit passender SVG nur an einem weiteren protokollierten Pfad | 1 |
| Historische Pixelpässe ohne aktuell passende SVG unter den gespeicherten Pfaden | 51 |
| Pixelpässe mit dokumentiertem Beschreibungsproblem | 17 |
| Pixelpässe mit unabhängiger vollständiger Semantikabnahme aus diesem Bericht | nicht belegt |

Alle 786 Originalbild-Prüfsummen passen zum gespeicherten Bericht. Die 51
abweichenden SVGs sind **keine neu gemessenen Fehlschläge**. Ihr alter Pass ist
an andere Bytes gebunden und bestätigt deshalb nicht die aktuelle Datei.
Ihre Namen und Pfade stehen einzeln im Inventar. Keine Datei wurde ersetzt.

## Festgehaltene Quellen und Dateien

Verwendet wird ausschliesslich Bericht `391d4f99caef4572814a9cf2f28a7d3a`,
erzeugt `2026-12-30T13:53:33.639458+00:00`. Der veränderliche Verweis
`current.json` ist keine Auswertungsgrundlage nach der Auswahl des Berichts.
Die SHA-256-Werte seiner drei Quelldateien sind gesichert; am Ende der
Auswertung wurde deren Unverändertheit geprüft.

Die Einzelmessungen stammen vom 24.11. bis 30.12.2026. Der Bericht nennt
`measurements_computed=1`, also keinen neuen Gesamtlauf. Auch seine globale
Codesignatur ist keine verlässliche Versionsangabe für jede Einzelmessung:
56 dort verzeichnete Quellpfade unterscheiden sich vom jetzigen Bestand oder
fehlen. Das darf nicht in eine aktuelle Konvertierungsquote umgedeutet werden.

Lieferungen unter `artifacts/evaluation/kons01_2026-12-30/`:

- [786 Erfolgsdatensätze als CSV](../artifacts/evaluation/kons01_2026-12-30/conversion_success_inventory_v1.csv)
- [Statusbilanz aller 1.786 Bilder](../artifacts/evaluation/kons01_2026-12-30/catalog_status_inventory_v1.csv)
- [171 manuelle Freigaben mit Zuordnung und Prüfsummen](../artifacts/evaluation/kons01_2026-12-30/manual_approval_inventory_v1.csv)
- [Gesicherte Einzelmessungen und Beschreibungen der Pixelpässe](../artifacts/evaluation/kons01_2026-12-30/saved_success_observations_v1.json)
- [Maschinenlesbare Bilanz und Grenzen](../artifacts/evaluation/kons01_2026-12-30/audit_summary.json)
- [Festes Qualitätsprofil v1](../artifacts/evaluation/kons01_2026-12-30/conversion_quality_profile_v1.json)
- [Vorhandene Testbelege](../artifacts/evaluation/kons01_2026-12-30/existing_test_evidence.json)
- [Reproduzierbare Offline-Auswertung](../artifacts/evaluation/kons01_2026-12-30/build_inventory.py)

Reproduktion ohne Test- oder Konvertierungslauf:

```powershell
.venv\Scripts\python.exe artifacts/evaluation/kons01_2026-12-30/build_inventory.py --report-id 391d4f99caef4572814a9cf2f28a7d3a
```

Die Auswertung liest gespeicherte JSON-Dateien, prüft Dateiidentitäten und
dekodiert vorhandene Raster ausschliesslich zur Quellenzuordnung. Sie importiert
keinen Konverter, SVG-Renderer oder Teststarter. Die Zuordnung aktueller Dateien
und Freigaben kann bei späteren Benutzeränderungen anders ausfallen; die
gesicherte Beobachtung bleibt eine datierte Momentaufnahme.

## Was die aktuellen Rasterkriterien genau bedeuten

Die folgenden Grenzen gelten bei den gespeicherten Messungen jeweils für
**MuPDF und librsvg**. Alle 1.572 Rendererbeobachtungen der 786 Pixelpässe
nennen dieselben Grenzen. Die gespeicherten Zahlen und Pass-Entscheidungen
sind untereinander konsistent.

| Mass | Bedeutung | Bestehende Passgrenze |
|---|---|---:|
| `normalized_mse` | Mittlerer quadratischer Kanalfehler / 255², über Bild und drei Farbkanäle | höchstens 0,01 |
| `foreground_mse` | Derselbe Fehler nur auf der Vereinigung beider Vordergrundmasken | höchstens 0,04 |
| `edge_alignment` | Symmetrische Kantenübereinstimmung mit exponentiell gewichtetem Abstand | mindestens 0,72 |
| `foreground_iou` | Überschneidung der Vordergrundmasken; begrenzte Intensitätstoleranz möglich | mindestens 0,85 |
| Canvas | Intrinsische SVG-Breite und -Höhe vor dem Rendern | exakt wie das Original |
| Vektorelemente / Pfadkommandos | Schutz gegen unnötige Komplexität | höchstens 80 / 160 |

Zusätzlich: gültiges SVG mit mindestens einem Vektorelement und ohne
eingebettetes Rasterbild. Eine fehlende oder fehlerhafte Renderermessung
belegt keinen Pass. Ein Prozess-Exitcode ist kein Bildqualitätsmass.

Die Implementierung misst im kodierten 8-Bit-Kanalraum, nicht im linearen
Licht und nicht mit DeltaE. Für dieselben verglichenen Bildarrays gilt:

`mean_delta2 = normalized_mse × 3 × 255² = normalized_mse × 195075`.

Deshalb entsprechen 0,01 ungefähr 1.950,75 auf der unnormalisierten
`mean_delta2`-Skala. Der anderswo empfohlene Wert 300 ist eine deutlich
strengere, anders skalierte Grenze und darf nicht mit 0,01 gleichgesetzt werden.
`error_per_pixel` des historischen CLI-Wegs ist `best_error / pixel_count`;
ohne Herkunft des Optimierungsfehlers ist dieser Name keine garantierte
Gleichheit mit dem normalisierten Rasterfehler.

Der Hintergrund wird aus dem Median der Randpixel geschätzt. Vordergrund ist
ein maximaler Kanalabstand über 25 davon. Kanten stammen aus Canny(50,140).
Die exakten Formeln, leeren Maskenfälle und Eingabenormalisierungen stehen im
Profil. Insbesondere unterscheiden sich ursprüngliche Dateiprüfsumme,
dekodierte Pixelidentität und Prüfsumme einer normalisierten PNG-Datei.

### Die Toleranz der Vordergrund-IoU ist sichtbar zu halten

Die harte binäre IoU bleibt als `foreground_iou_binary` erhalten. Nur wenn
Gesamtfehler höchstens 0,0005, Vordergrundfehler höchstens 0,005 und
Kantenübereinstimmung mindestens 0,90 sind, darf eine abgestufte Zuordnung
für Kontraste zwischen 15 und 35 die wirksame IoU erhöhen. Es gibt keine
räumliche Aufweitung und keine nachträgliche Bildverschiebung.

56 der 786 Pixelpässe benötigen diese Intensitätstoleranz in mindestens einem
Renderer, um die IoU-Grenze zu erfüllen. Die kleinste gespeicherte binäre IoU
liegt bei etwa 0,449, obwohl die wirksame IoU den Pass erreicht. Diese Fälle
sind für eine spätere menschliche Kalibrierung ausdrücklich interessant;
sie werden hier weder pauschal verworfen noch als sicher fachlich gut erklärt.

Das strengere Suchziel `preferred_quality` verlangt 0,0005 / 0,005 / 0,97 /
0,90 für Gesamtfehler, Vordergrundfehler, IoU und Kanten. 194 Pixelpässe
erfüllen dieses Ziel in beiden gespeicherten Renderern. Es ist ein frühes
Suchende, keine zweite Definition von „fachlich erfolgreich“.

## Vorhandene Freigabegates sind nicht gleichwertig

| Pfad / Code | Tatsächliche Rolle und verbleibende Grenze |
|---|---|
| `tools/build_catalog_inventory.py::_quality_worker`, `classify` | Zwei Renderer, Raster-/Canvas-/Komplexitätsgates; **keine Beschreibung übergeben**, daher kein Nachweis ihrer Umsetzung. |
| `tools/run_plan_b_variations.py::measure_quality` | Führt die oben beschriebenen Messungen aus. Bei übergebener Beschreibung zusätzlich unterstützte Assertions und bestimmte Szenenprüfungen; der Modulname bedeutet hier keinen neu gestarteten Plan-B-Lauf. |
| `imageCompositeConverterAdaptiveSearch.py::prepare_pixel_quality` | Entsprechende vier Rastergrenzen im Suchweg; kennt allein weder vollständige SVG-Ressourcenregeln noch die vollständige Beschreibung. |
| `src/imageConverterQualityStatus.py::export_evidence` und GUI-Snapshot | Prüfen die tatsächliche Exportdatei mit beiden Renderern und übergebener Beschreibung. Cache an SVG, Quelle und Beschreibungen gebunden; Export-/Vorschauhash getrennt. Vollständige unabhängige Semantik bleibt ausdrücklich `unverified`. |
| `imageCompositeConverterQualityThreshold.py` und `OptimizationPasses.py` | Historischer CLI-/Batchweg: automatisch Mittelwert + 2 Standardabweichungen vergangener Erfolgsfehler, notfalls oberes Drittel; optional konfigurierter Grenzwert. Das ist kein festes katalogweites Rasterprofil. |
| `QualityThreshold.py::resolvePixelErrorAcceptanceImpl` | Optionale zusätzliche Rohfehlergrenzen; 300 / 3000 sind Empfehlungen für Mittelwert / Standardabweichung, nicht automatisch überall wirksam. |
| `imageCompositeConverterEarlyQualityGate.py` | Früher Suchabbruch nach standardmässig drei Probeiterationen bei achtfacher Historiengrenze; bei adaptiver Suche deaktiviert. Kein endgültiger Erfolgsnachweis. |
| `tools/review_conversion_quality.py` | Älteres Raster-Ranking mit normalisiertem Fehlergrenzwert 0,045945679012345676; kein Ersatz für Vordergrund-, Kanten- und Beschreibungskriterien. |
| `imageCompositeConverterQuality.py::semanticQualityFlagsImpl` | Nicht fatale Warnung bei höchstem Elementfehler ≥ 10 oder mindestens zwei Elementfehlern ≥ 8. Ein fehlender Warnmarker beweist keine Beschreibungstreue. |
| `AdaptiveSearch.py::vector_quality_improves` und Vorlagen-Untergrenzen | Entscheiden über die Übernahme einer Verbesserung ohne Verlust vorhandener Güte. Ein besserer Zwischenstand ist dadurch noch kein freigegebenes Endergebnis. |
| `tools/evaluate_good_solution_gate.py` | Offline-Vertrag: Fehler ≤ 0,05, Semantik ≥ 0,85, Dimension ≥ 0,99. Diese Werte werden als Eingangsmetriken ausgewertet; das Werkzeug versteht damit nicht automatisch die Beschreibung. |
| `tools/evaluate_quality_complexity_gate.py` | Eigenes Offline-Gate mit Pixelähnlichkeit/Combined ≥ 0,78, Kanten/Struktur ≥ 0,72, Semantik ≥ 0,85 und Komplexitätsgrenzen. Nicht identisch mit dem Kataloggate. |
| `tools/evaluate_satisfaction_gate.py` | Verknüpft die beiden Offline-Gates mit dimensionsgebundenem SVG und Regressionsschutz gegen eine eingefrorene Baseline; kein automatischer Beweis für sämtliche Katalogbilder. |
| `src/imageConverterGui.py::approve` | Positive Benutzerentscheidung für genau ein Quell-/SVG-Paar. Das ist bewusst kein maschinelles Qualitätszertifikat. |
| Modellbezogene Szenen-/Regions-/Linienprüfer | Weitere fachliche Bedingungen für unterstützte Konstruktionen; es existiert keine im Katalogbericht nachgewiesene vollständige allgemeine Abdeckung. |

Die vorhandene GUI-Hashbindung ist somit ein brauchbarer Baustein. Eine
durchgängige einheitliche Gesamtfreigabe von GUI, CLI und Katalog ist damit
noch nicht belegt. Das neue Profil ist eine versionierte Dokumentation unter
den Auswertungsartefakten; es wird **nicht heimlich als neue Laufzeitkonfiguration
geladen**. Insbesondere werden dynamische CLI-Grenzen hier nicht umgestellt.

## Manuelle Arbeit und tatsächliche Übereinstimmung

Alle 171 gefundenen aktiven Freigabeverweise besitzen passende Quell-PNG- und
SVG-Prüfsummen. Die Quellenzuordnung verwendet dekodierte Pixelidentität
statt nur ähnlich geschriebener Dateinamen. Eine Beschreibung gilt nur bei
gleichem Text bis auf Leerraum als passend; Grossschreibung bleibt erhalten.

| Zuordnung der 786 ausgewählten Pixelpässe | Anzahl |
|---|---:|
| Dasselbe Bild-/SVG-Paar und dieselbe Beschreibung manuell freigegeben | 14 |
| Dasselbe Bild-/SVG-Paar freigegeben, aber andere Beschreibung | 2 |
| Andere SVG für dieselben Bildpixel freigegeben | 33 |
| Keine verifizierte manuelle Freigabe zugeordnet | 737 |

Die 14 vollständigen Zuordnungen bestehen aus elf Freigaben eines Ergebnisses
und drei einer Vorlage. Zwei weitere Vorlagenfreigaben haben eine abweichende
Beschreibung. „Keine zugeordnet“ bedeutet keine dokumentierte Freigabe in den
untersuchten aktiven Verweisen, nicht zwingend „nie von einem Menschen gesehen“.
Die Ablage als `sample.svg` allein beweist keine manuelle Urheberschaft.

Unter den 171 Freigabeverweisen finden sich für dasselbe Bild-/SVG-Paar 27
gespeicherte Pixelpässe und 139 Pixel-Fehlschläge; zwei haben keine passende
gespeicherte Messung, drei lassen sich keinem aktuellen Katalogquellbild
zuordnen. Diese Zahlen beziehen sich auf Freigabeverweise, nicht auf die
ausgewählten besten SVGs der 786er-Liste; deswegen sind 27 und 16 keine
widersprüchlichen Zähler.

Bei 121 der 139 Abweichungen stimmt auch die Beschreibung mit dem Katalog
überein. Gespeicherte Fehlergründe über beide Renderer, je Freigabe nur einmal
gezählt: Vordergrund-IoU 120, Kanten 67, Gesamtfehler 48, Vordergrundfehler 26.
Mehrere Gründe pro Freigabe sind möglich.

**Das ist eine messbare Uneinigkeit zwischen positiver Benutzerfreigabe und
Rastergate, keine bereits kalibrierte Fehlablehnungsquote.** Es fehlen
systematisch gespeicherte negative menschliche Urteile sowie eine repräsentative,
unabhängig bewertete Auswahl. Eine belastbare Fehlannahme- oder Fehlablehnungsrate
und optimale neue Grenzwerte lassen sich daraus nicht ableiten. Beide Raten
bleiben im Profil `null`. Die 171 positiven Freigaben werden nicht zum Anlass
genommen, Grenzen rückwirkend so lange zu lockern, bis sie alle passen.

## Welche Verfahren der Bestand überhaupt abdeckt

| Visuelle Klasse | Pixelpässe / Bilder der Klasse |
|---|---:|
| Pfeile und Linien | 199 / 245 |
| Rechtecke mit Innenzeichen | 166 / 404 |
| Kreise mit Linien/Zeichen | 103 / 139 |
| Kreis mit Dreieck / Pumpe | 100 / 122 |
| Ventile | 50 / 100 |
| Kreise mit Text | 40 / 184 |
| Kreise mit Spirale | 33 / 36 |
| Gebogene Symbole | 8 / 120 |
| Rechtecke mit Kurven | 3 / 84 |

Dies sind beschreibende Bestandszahlen mit vorhandenen visuellen Klassen,
keine Kausalnachweise für einen bestimmten Suchalgorithmus. Die
Katalogmessung speichert keine eindeutige Strategieherkunft; sie bleibt im
Inventar `unknown`. Eine Klasse mit mehreren möglichen Modellmodulen darf
nicht als Beweis ausgegeben werden, welches Modell die Datei erzeugt hat.

346 Pixelpässe gehören zu archivierten Varianten. Nur bei 212 davon stimmt
auch das ausgewählte SVG mit dem historisch gebundenen Archivpaar überein.
Archivzugehörigkeit und vorhandene JSON-Evidenz sind keine neue Abnahme der
heute ausgewählten SVG-Datei. Die weitergehende Strategieauswertung bleibt
KONS-05; hier wird ihre Datengrundlage präzisiert.

## Verwendete Testbelege und nächste abgegrenzte Arbeit

95 bereits gespeicherte bestandene Einzelprüfungen aus sieben Modulen wurden
mit Protokollpfaden und Zeitangaben zusammengeführt: Kataloginventar (19),
Exportstatus (10), Good-Solution-Gate (10), Qualitätsgrenzen (3),
Satisfaction-Gate (14), Katalog-/Freigabeaktualisierung (15) und
SVG-Wiederverwendung (24). Das ist die vorhandene funktionale Evidenz für
diese Bausteine, **kein neuer Testlauf und keine aktuelle Gesamtabnahme**.
Die Auswertung erfindet keine nachträgliche Quellversionsbindung für diese
historischen Einzelberichte.

Für diese Lieferung wurden Zeilensummen, Eindeutigkeit, Prüfsummen,
Renderer-Passzahlen, Zahlen gegen gespeicherte Grenzen sowie JSON-/CSV- und
Dokumentkonsistenz geprüft. Der manuelle Testplan wurde gelesen: `new=[]`
passt weiterhin, weil keine Testfunktion hinzugefügt wurde. Es wurde weder
ein Runner gestartet noch die Zyklusanzeige verändert.

KONS-01 liefert damit das Erfolgsinventar, die präzise Beschreibung des
bestehenden Rasterprofils und die belegten Widersprüche. Offen bleiben:

1. Eine kompakte menschliche Nachbewertung bereits vorhandener Paare mit
   ausdrücklichen positiven **und negativen** Urteilen, insbesondere der
   139 Abweichungen, der 56 toleranzabhängigen Pässe und der 17 Textprobleme.
   Keine neue Gesamtkonvertierung ist dafür erforderlich.
2. Eine nachvollziehbare Entscheidung über Fehlertoleranzen für Text, dünne
   Linien, Kontakte und kleine Bauteile; die gegenwärtigen Globalmasse allein
   sichern diese Details nicht vollständig ab.
3. Umsetzung eines gemeinsamen, an Quelle, Beschreibung, SVG, Profil und
   Prüferstand gebundenen Ergebnisvertrags in allen Laufwegen. Bereits
   vorhandene GUI-Teile werden genutzt; fehlende fachliche Prüfungen bleiben
   gesperrt. Das ist eine spätere gezielte Implementierung mit passenden
   Regressionen, keine durch diesen Bericht vorgetäuschte Codeänderung.

Es wird kein weiterer Gesamttest als Voraussetzung für diese Dokumentations-
und Auswertungslieferung verlangt. Alle Bild-, Beschreibungs- und
Vorlagenänderungen im Arbeitsverzeichnis bleiben erhalten und ausserhalb
dieses Commits. Keine Übernahme nach `main`.
