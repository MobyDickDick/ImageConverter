# Untersuchung der stockenden Katalogabdeckung

Stand: 13.12.2026. Reine Auswertung gespeicherter Daten und Codelektüre;
keine Tests, Konvertierungen, Renderings, Benchmarks oder CI gestartet.
Branch: `codex/conversion-plateau-analysis`. Keine Runtimeänderung.

## Ergebnis

Es gibt keinen gefundenen festen Deckel bei 625 Bildern. Der heutige Bestand
enthält 627 Pixelpässe bei 1.786 Bildern (35,1 %). Die technische Pipeline
versteht und bearbeitet einfache zusammengesetzte Formen noch nicht allgemein
zuverlässig. Zahlreiche Einzelkorrekturen sind vorhanden; ihre breite Wirkung
ist nicht nachgewiesen. 1.500 erfolgreiche Bilder (84,0 %) sind ein sinnvolles
Ziel, aber aus den vorliegenden Daten keine belegte erreichbare Quote.
Dazu fehlen 873 weitere Pixelpässe; fachliche Vollständigkeit ist separat zu prüfen.

## Aktuelle Zahlen statt historischer Statusberichte

Quelle: [aktueller Verweis](../artifacts/gui/catalog-quality/current.json),
[Zusammenfassung](../artifacts/gui/catalog-quality/0e9f861bc4794dca82f913d92fd88599/report/summary.json)
und [Einzelzeilen](../artifacts/gui/catalog-quality/0e9f861bc4794dca82f913d92fd88599/report/manifest.json).
Der Bericht wurde am 13.12.2026 um 10:33 Uhr Schweizer Zeit erzeugt.

| Status | Bilder |
|---|---:|
| Pixelpass | 627 |
| SVG vorhanden, Pixelprüfung nicht bestanden | 1.066 |
| Kein SVG | 63 |
| Messfehler | 3 |
| Reserviert | 27 |
| Summe | 1.786 |

Alle Bilder besitzen einen Beschreibungseintrag; das belegt weder verständliche
noch widerspruchsfreie Texte. Das historische Archiv enthält weiterhin 379
Fälle, davon 337 mit aktuellem Pixelpass. Archiv, Pixelpass, manueller Entscheid
und vollständig geprüfte Semantik sind unterschiedliche Zähler.
Eine bestehende SVG-Datei ist ebenfalls kein Erfolg.

Die Berichtserzeugung ist keine vollständige neue Messung: Die Zusammenfassung
nennt `measurements_computed=1`; ausgewählte Messungen stammen aus dem Zeitraum
24.11.–13.12.2026. Aus 348 Pixelpässen im Novemberbericht gegenüber heutigen
627 folgt deshalb weder eine identische Messreihe noch eine gemessene aktuelle
Konvertierungsrate. Der alte Statusbericht mit 1.787 Bildern ist überholt.
Eine belastbare zeitliche Plateaukurve wurde hier nicht rekonstruiert.

## Wo die Fehlschläge liegen

Die bestehenden Klassifikationen der 1.066 `pixel_fail`-Zeilen ergeben:

| Klasse | Fehlschläge |
|---|---:|
| panel_marks | 254 |
| disk_label | 142 |
| icon_curved | 110 |
| disk_marks | 86 |
| panel_curves | 77 |
| icon_geometric | 68 |
| panel_plain | 64 |
| valve | 64 |
| disk_triangle | 53 |
| arrows_lines | 46 |
| geometric_scene | 28 |
| complex_photo | 22 |

Dies sind die zwölf grössten Klassen, keine vollständige Tabelle. Klassen sind
vorhandene Annotationen, keine neue menschliche Prüfung der Schwierigkeit.
`panel_marks` und `disk_label` umfassen zusammen 396 Fehlschläge (37,1 %).
AC und GE enthalten zusammen 871 Fehlschläge (81,7 %), sind aber grobe
Dateigruppen und keine einheitlichen Konstruktionsfamilien.

Bei den ausgewählten fehlgeschlagenen SVGs wurden über beide Renderer hinweg
1.864 Verletzungen der Kantenausrichtung, 1.673 des globalen Pixelfehlers,
1.529 der Vordergrund-IoU und 829 des Vordergrund-Pixelfehlers gespeichert.
Mehrfachzählung je Bild ist ausdrücklich enthalten. Damit sind die Fehlschläge
nicht überwiegend als knapp verfehlte Einzelgrenze erklärbar. Wie viele Bilder
knapp scheitern, muss getrennt nach Abstand zur jeweiligen Grenze bestimmt werden.
Zwölf Dimensionsverletzungen und je vier Meldungen zu eingebettetem Raster bzw.
fehlenden Vektoren sind weitere Befunde, keine dominante Erklärung.
Messfehler betreffen DLG0016.JPG, DLG0050.jpg und DLG0051.jpg.

## Technische Ursachen und heutige Grenzen

1. **Sprachverständnis ist begrenzt.** Die historische Baseline zeigt bei
   AC0204_M_sia ein falsches Inventar vor der Optimierung. Das ist ein belegter
   damaliger Fehler, kein unverändert behaupteter heutiger Zustand:
   [DESCRIPTION-SCENE-01](description_scene_2026-12-06.md) repariert inzwischen
   unter anderem Formadjektive, Mengenverweise und Diagonalzugehörigkeit.
   Der heutige Compiler bleibt regelbasiert und begrenzt. Im aktuellen
   `declared_program` werden Inventarfehler abgewiesen; der gemeinsame
   Szenenvertrag wird übernommen. Unübersetzte Beziehungen können nach
   `scene_search_program` weiterhin nur teilweise unterstützte Programme ergeben
   und blockieren die vollständige Freigabe. Der
   [Vertragsaudit](description_contract_coverage_2026-12-06.md) dokumentiert
   zusätzliche Lücken bei Aussageabdeckung und Griffzugehörigkeit.
2. **Eine einfache Zeichnung kann eine schwierige Parametersuche sein.**
   Kleine Symbole haben dünne Konturen, Kontakte, Diagonalen, Schrift und
   Verläufe. Unabhängige Verschiebungen lösen Kontakte; einzelne zunächst
   schlechtere Schritte können für eine insgesamt richtige Konstruktion nötig
   sein. Die aktuelle freie Suche variiert weiterhin Lage, Rotation und
   Schichtenfolge zufällig (`DraftSearch.free_candidates`). Das belegt keine
   systematische vollständige Positions- oder Konstruktionsabdeckung.
3. **Vorlagen konnten trotz guter Ausgangslage schlecht weiterentwickelt werden.**
   Der [aktuelle Baugruppenaudit](general_native_assembly_resize_2026-12-13.md)
   belegt ausgelassene kleine Teilformen, vorzeitige Ablehnung an bestehenden
   Symmetriefehlern und eine zu strenge lokale Elternauswahl. Die heutige
   Runtime enthält bereits `native_resize`, Teilformzähler und die reparierte
   Rangfolge. Diese Arbeit erneut zu implementieren wäre Doppelarbeit.
   Ihre Prüfung und der reale Kataloggewinn stehen noch aus.
4. **GUI und CLI sind keine gleichwertigen Erfolgspfade.** Die eingefrorene
   [Baseline](conversion_baseline_2026-12-05.md) enthält AC0411_L mit CLI-Erfolg
   und GUI-Fehlschlag sowie GUI-Laufenden lange nach der ersten guten Ausgabe.
   Die Baseline verwendet eigene Budgets und normalisierte Eingaben und ist
   keine heutige Gesamtmessung. Sie rechtfertigt aber, beide Wege separat
   zu untersuchen statt Erfolge eines Wegs auf den anderen zu übertragen.
5. **Entwicklungsfortschritt und Katalogfortschritt werden nicht durchgehend
   gekoppelt.** Viele Dokumente belegen lokale oder synthetische Fähigkeiten.
   Ein grüner Funktionstest sagt nicht, wie viele zusätzliche reale Bilder
   bestehen. Die Roadmap fordert diesen Nachweis bereits, doch ein aktueller
   Gesamtvergleich der letzten Runtimeänderungen fehlt.

Diese Befunde erklären plausible Mechanismen und einzelne gespeicherte Fehler.
Eine Zuordnung aller 1.066 Fehlschläge zu kausalen Fehlerstufen ist damit
ausdrücklich noch nicht geleistet.

## Empfohlene Lösung mit Prioritäten

**Zuerst eine begrenzte reale Fehlerbilanz vorbereiten.** Je zehn vorhandene
Fehlschläge aus `panel_marks`, `disk_label`, `panel_plain` und `valve` vorab
festlegen, innerhalb der Klassen auf unterschiedliche Konstruktionen achten.
Reservierte Familien ausschliessen. Beschreibung, Original, gewähltes SVG,
Messzeit, Runtimeversion und vorhandenen Suchbericht sichern. Die erste
belegte Fehlerstufe zuordnen: Text, fehlende Konstruktion, Start/Import,
Geometriesuche, Rangfolge, Export oder reine Prüfung. Fehlende Laufbelege als
unbekannt führen. Diese 40 Fälle sind eine Diagnosemenge, keine Zufallsstichprobe
für eine Gesamterfolgsquote. Zusätzlich bisherige Erfolge als Verlustkontrolle
und andere, vorab getrennte zulässige Familien zur Übertragbarkeitsprüfung wählen.

**Dann den grössten nachgewiesenen gemeinsamen Fehler beheben.**
Für Markierungen und Beschriftungen bieten sich gemeinsame Elternformen mit
lokalen Koordinaten an: Rahmen/Kreis zuerst anpassen, Innenlinien und Schrift
am Elternobjekt binden, danach Farben verfeinern. Gemeinsame Kontaktpunkte,
Diagonalen und Symmetrien konstruktiv erhalten. Dies erweitert vorhandene
Szenen- und SVG-Bausteine; es braucht keine weitere Dateinamen-Sonderregel.
Ob Schrift, Geometrie oder Textübersetzung zuerst kommt, entscheidet die
Fehlerbilanz, nicht allein der Klassenname.

**Vorhandene Reparaturen zuerst abnehmen.** Die allgemeine Teilformskalierung
und korrigierte Vorlagenrangfolge sind schon vorhanden. Vom Benutzer ausgeführte
Prüfungen sollen zeigen, ob kleine Teilformen tatsächlich versucht werden,
bekannte Lösungen erhalten bleiben und echte Bilder zusätzlich bestehen.
Erst bei belegter verbleibender Lücke neue Operatoren ergänzen.

**Suchsteuerung nach Restfehler und Struktur ausrichten.** Wiederholt gleiche
Konstruktionen nicht nur mit neuen Seeds verlängern. Zwischen verschiedenen
zulässigen Anordnungen bzw. Teilkonstruktionen wechseln, gekoppelte Teile
gemeinsam bewegen und vorzeitige Phasenenden von Gesamtende unterscheiden.
Offene Textpflichten sichtbar halten. Mehr Suchzeit ist erst dann begründet,
wenn die richtige Konstruktion vorhanden ist und sich innerhalb des bisherigen
Budgets noch sinnvoll verbessert.

**Erfolg verbindlich zählen.** Pro Paket zusätzliche bestandene reale Bilder,
verlorene Erfolge, Zeit bis zur gültigen Ausgabe und Gesamtzeit bei festem
Budget vergleichen. Vorlagenwiederverwendung und eigenständige Rekonstruktion
getrennt ausweisen. Anschliessend kann ein vom Benutzer gestarteter breiter
Lauf den Kataloggewinn bestimmen. Qualitätsgrenzen dafür nicht lockern.
Die bestehende [Roadmap](product_roadmap.md) enthält diese Ziele; nötig ist
ihre Umsetzung mit realem Bildgewinn statt einer weiteren konkurrierenden Paketliste.

## Prüfstatus

Nur Dokumentation und manuelle Testauswahl geändert. Keine neuen Testfälle;
`tools/manual_test_plan.json` enthält daher `new: []`. Die bisherigen Einträge
gehören zum Bestand und werden regulär über `rest` behandelt. Bestehende
Ausschlüsse unverändert. Keine Prüfung ausgeführt, kein Commit erstellt.
Offen bleiben die Benutzerabnahme der jüngsten Runtimekorrekturen, die reale
Fehlerzuordnung und der Nachweis zusätzlicher erfolgreicher Bilder.
