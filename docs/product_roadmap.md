# Roadmap: Konvertierungsqualität, danach Produkt (2026-10-09)

## Verbindliche Prioritäten ab 5.12.2026

Die [Strategieprüfung vom 5.12.2026](conversion_strategy_2026-12-05.md)
ersetzt die älteren Nächster-Schritt-Hinweise dieser Roadmap. Anlass ist die
stockende Konvertierung von `AC0204_M_sia.jpg`; Ziel ist die Verbesserung über
verschiedene Bilder hinweg. Ein weiterer Bildadapter, mehr Seeds oder längere
Läufe sind kein ausreichender nächster Entwicklungsschritt.

1. **Fehlerstufen und Ausgangsleistung belegen (CONVERSION-BASELINE-01).**
   Vor Runtimeänderungen eine begrenzte, geschichtete reale Entwicklungsmenge
   und davon getrennte neue Prüffamilien festlegen. GUI und CLI unterscheiden;
   Übersetzung, Forminventar, Beziehungen, Startgeometrie, Optimierung und
   Endprüfung getrennt ausweisen. Bekannte Fehler bleiben Regressionen.
   **Diagnoseabschluss abgenommen:** 270 reale Messungen auf Ubuntu/Windows,
   alle sieben Actions-Workflows und 84 Jobs bestanden; Runtime unverändert.
   Die [Bilanz und Prüfgrenzen](conversion_baseline_2026-12-05.md) belegen
   falsches Textinventar, unterschiedliche GUI-/CLI-Ergebnisse und späte
   GUI-Laufenden trotz früher bestandener Ausgabe. Nächstes Paket ist Punkt 2.
2. **Vollständige gemeinsame Szenenbeschreibung herstellen
   (DESCRIPTION-SCENE-01).** Form, Anzahl, Bauteilzugehörigkeit und Beziehungen
   mit Herkunft im Text in die vorhandene Geometry-IR übertragen. Mehrdeutige,
   widersprüchliche und unverstandene Angaben sichtbar behandeln. Dieselben
   Verpflichtungen für Modellauswahl, allgemeine Suche und Endprüfung verwenden.
3. **Symmetrie allgemein und verbindlich erhalten (SYMMETRY-CONTRACT-01).**
   Formsymmetrie an die betroffene Geometrie binden; Farben, Verläufe und
   Transparenz unabhängig davon rekonstruieren. Ein asymmetrischer Verlauf
   braucht keine Ausnahme von der Formsymmetrie. Mehrere horizontale,
   vertikale oder schräge Achsen gleichzeitig mit Lage, Richtung und
   Geltungsbereich führen; zusammengehörige Punkte/Objekte konstruktiv ableiten.
   Jeder Suchoperator und jede Vorlagenänderung muss alle geltenden Achsen
   erhalten. Farbsymmetrie nur bei ausdrücklicher eigener Aussage verlangen.
   Ein-, Zwei-, Drei- und Vierachsigkeit sowie analytische Kreissymmetrie auch
   mit asymmetrischen Verläufen prüfen; geometrische und farbliche
   Gegenproben getrennt beurteilen.
4. **Gültige Konstruktionen mit belegter Positionsabdeckung anpassen
   (RELATION-FIT-01, POSITION-COVERAGE-01).**
   Vorhandene Rastervorschläge für native Primitive wiederverwenden. Erst
   Anordnung und gekoppelte Geometrie, dann lokale Details und Farbe optimieren.
   Gemeinsame Kontaktpunkte, Diagonalen und andere verstandene Beziehungen
   konstruktiv erhalten; fehlende Strukturen durch begrenzte Alternativen suchen.
   Den verbleibenden zulässigen Raum bei ausgewiesener Auflösung systematisch
   abdecken, mehrere räumlich verschiedene Zweige erhalten und offene Lücken
   protokollieren. Zufallsstarts und lokale Parameterbesuche allein genügen nicht.
5. **Suchzeit nach belegtem Nutzen verteilen (SEARCH-YIELD-01).**
   Plateau, unverändertes Inventar und wiederholte Fehler erkennen. Zeit auf
   passende Struktur-/Teilbildhypothesen umverteilen. Das bestehende Gedächtnis
   nach Suchpfad und Fehlerursache nutzen; automatische Seed-Wiederholungen
   benötigen einen begründeten neuen Ansatz und ein gemeinsames Gesamtbudget.
6. **Jedes Paket am realen Nutzen abnehmen (CATALOGUE-BENEFIT-01).**
   Ab dem ersten Paket dieselben Eingaben, Budgets und drei gepaarten
   Wiederholungen auf GitHub Actions vergleichen. Mehr vollständig bestandene
   Bilder bei höchstens gleicher Gesamtzeit, einschliesslich Lern-/Ladekosten,
   und keine verlorenen bisherigen Erfolge sind das gemeinsame Ziel. Zeit bis
   zum ersten vollständigen Erfolg sowie Median und p95 separat berichten.
   Noch unbekannte reale Familien entscheiden über die Übertragbarkeit.

Die Abnahme läuft begleitend zu 1–5; sie wird nicht erst nach dem Ausbau
begonnen. Eine reine Beschleunigung oder synthetische Funktionsabnahme wird
als Teilfortschritt ausgewiesen und schliesst das gemeinsame Qualitätsziel
nicht ab. Vollständigkeit bedeutet alle beschriebenen Objekte und Beziehungen
pro freigegebenem Bild. Die Katalogabdeckung bleibt ein getrenntes Mass.
Die bestehenden Qualitätsgrenzen und die unabhängige Rendererprüfung bleiben
verbindlich. Fehlende Fähigkeiten ausdrücklich benennen, keine Details für
einen besseren globalen Pixelwert auslassen.

AP4 hat keine zusätzliche erfolgreiche reale Konvertierung und keinen
allgemeinen Laufzeitgewinn nachgewiesen. Der bisher vorgesehene unmittelbare
Ausbau des Kreis-Pfeil-Formmodellvergleichs auf weitere Familien ist deshalb
nachgeordnet: zuerst die Ursache auf der tatsächlich benutzten Pipeline-Stufe
belegen. Eine neue Modellfamilie benötigt den Nachweis einer gemeinsamen
Fähigkeitslücke und die oben genannte Abnahme. Die untenstehenden historischen
Familienabschlüsse und Zahlen sind keine aktuelle Katalogbilanz.

Die konkreten nächsten Pakete und ihre Abschlusskriterien stehen im
[Strategiebericht](conversion_strategy_2026-12-05.md#arbeitspakete-und-abnahme)
und in [open_tasks.md](open_tasks.md). Die bisherige Plan-B-Rotation bleibt
sichtbar, bestimmt aber vor diesen Paketen keinen weiteren Einzelbildpatch.

## Historische Gewichtung und bisherige Familienpakete

Damals geltende Gewichtung vom 23.10.2026: [Struktursuche und Komposition zuerst](weakness_review_2026-10-23.md).
SEARCH-STRUCTURE-01 ist mit alternativen Restbildzerlegungen im bestehenden
Verlaufsszenenweg begonnen. Add/Remove/Replace und die
[Aufteilung verbundener Komponenten](next_arbeitspaket_2026-10-23_component_splits.md)
sind im begrenzten Szenenvertrag umgesetzt; der nächste offene Umfang bleibt
breitere Komposition. Danach vollständige Semantikabnahme und unabhängige
reale Übertragung; neue Netze und größere Produktbereinigung folgen später.
Der begrenzte synthetische Entwicklungsschritt schließt GENERAL-SCENE-REAL-05
und GENERAL-SCENE-COMPOSITION-09 nicht ab.

Die vom Nutzer vorgegebene Reihenfolge gilt für die nächsten Arbeitspakete.
Die konkrete nächste Aufgabe und ihr Abschluss stehen in `open_tasks.md`
und `../PLAN_B_KANDIDATEN.md`.

Vorheriger Fokus am 22.10.2026: `GENERAL-SCENE-REAL-05` bleibt offen.
Die [eingefrorene Folgeprüfung](history/next_arbeitspaket_2026-10-22_real_scene_transfer.md)
ergibt 0/2 für Kreuz- und Vierfelderkompositionen bei unverändertem Algorithmus.
Als Nächstes folgt GENERAL-SCENE-COMPOSITION-09: vorhandene Rundungs-/Überdeckungs-
und Kinderanzahlfähigkeiten gemeinsam anschließen und vor Entwicklung andere
reale Prüffamilien sperren. Die zwei jetzt offengelegten Fälle sind Entwicklung.
Der [gemischte Szenenschritt](history/next_arbeitspaket_2026-10-22_mixed_gradient_scene.md)
verbessert zwei nach negativem Erstversuch bekannte Originale; die unabhängige
Übertragung auf zwei weitere reale Familien fehlt weiterhin. Der
[Konzeptaudit](concept_audit_2026-10-22.md) präzisiert die früheren Vision-Häkchen.
Die unten genannten Kandidaten und Zwischenzahlen beschreiben historische
Pakete; maßgeblich für die aktuelle Auswahl ist `open_tasks.md`.

## 1. Möglichst viele gute Konvertierungen

Den Katalog von ungefähr 1.700 Bildern schrittweise erschließen. Pro Familie
zuerst einen frischen CLI-Vorlauf messen, danach Beschreibung und allgemeine
Rastererkennung verbessern. Farb-, Größen- und unabhängige Geometrievarianten
prüfen; gespeicherte gute Ergebnisse durch Regressionstests schützen.
Qualitätsgrenzen beibehalten und die tatsächlich geprüften SVGs speichern.

Die Konvertierung verwendet Rasterbild und eigenständige Beschreibung.
Formparameter entstehen aus diesen Eingaben. Die Katalogbilanz soll gute,
weiter verbesserbare und wegen ihrer Komplexität zurückgestellte Bilder
ausweisen. Vollständige Abdeckung aller Bilder ist kein Abschlusskriterium.
Der offene zufällige Plan-B-Pool bleibt eine eigene, weiter sichtbare Aufgabe.

Das Paket `GE9023` sichert alle 14 U-Bogen-/Verlaufsschaftvarianten
mit eigenständiger Beschreibung, allgemeiner Rasterregistrierung und nativer
Verlaufsmaske durch die regulären und strengeren Plan-B-JPG-Gates. Die zusätzliche
synthetische Stressprüfung bleibt mit 12/17 Fällen als Folgeaufgabe offen.
Das anschließende Paket `AC0413` sichert neun Kreis-/Linienvarianten durch beide
regulären Gates und ein unabhängiges SVG mit zwei Seeds durch jeweils 17/17
strenge CLI-Prüfungen. Die drei grauen JPG-IoU-Fälle bleiben separat offen.
Das folgende Paket `AC0713` sichert alle sechs Varianten mit oberem Griff,
Strich und Punkt. `AC0721` sichert jetzt sechs Quadrat-/Untergriff-/T-Varianten
durch beide regulären Gates und ein unabhängiges SVG mit zwei Seeds durch
jeweils 17/17 strenge CLI-Prüfungen. Ein großer grauer JPG-IoU-Fall bleibt offen.
Die separate Erfolgsübersicht enthält inzwischen 329 Bild-/SVG-Paare und wird
im erweiterten Profil vollständig erneut konvertiert.
Das Paket `GE9021` sichert alle 14 Bogen-/Verlaufsschaftvarianten
und ein unabhängiges SVG mit 17/17 strengen CLI-Prüfungen.
Das Paket `SE0081` aktiviert die vorhandene Quadrat-/Textregistrierung
mit einer eigenständigen Beschreibung. Ziel und unabhängiger Holdout bestehen
beide regulären Gates; die unabhängige CLI-Vorlage besteht reproduzierbar 17/17.
Das Paket `GE0300` ergänzt eine allgemeine Registrierung für Kreuz,
Rechteckfläche und Verlaufsscheibe. Ziel und zwei unabhängige CLI-Läufe mit
jeweils 17/17 Fällen bestehen die unveränderten Gates. Das neueste Paket
`b_heating1` registriert
verschachtelte aufrechte Flammen auf einer Verlaufsscheibe. Ziel und zwei
unabhängige CLI-Läufe mit jeweils 17/17 Fällen bestehen die unveränderten
Gates. Das folgende Paket `AC0414` sichert neun Kreis-/Sehnen-/T-Varianten
mit allgemeiner Richtungsnormalisierung durch beide regulären Gates und eine
unabhängige Vorlage durch zwei CLI-Läufe mit jeweils 17/17 Fällen. Die drei
grauen JPG-IoU-Fälle bleiben als zusätzlicher strenger Folgepunkt offen.
Der nächste reguläre Kandidat ist jetzt `GE9033_6M`.
Die geprüfte Batchfähigkeit und die weiterhin begrenzte Motivabdeckung sind in
`project_status_2026-10-10.md` beschrieben. Eine frische Gesamtquote des
autonomen Kataloglaufs ist noch nicht belegt.

## 2. Verständliches, kleineres Produkt

Nach der Qualitätsphase den produktiven Einstieg und die benötigten Algorithmen
abgrenzen. Erprobte generische Primitive und Registrierung zusammenführen,
duplizierte Abläufe und abgelöste Heuristiken entfernen, Namen und Schnittstellen
vereinfachen und einen nachvollziehbaren Ablauf von Eingabe bis Qualitätsurteil
dokumentieren. Historische Abnahmewerkzeuge und Belege separat einordnen.
Die gewonnene Konvertierungsqualität bleibt durch dieselben Abnahmen geschützt.

Die Git-Basis dieses Pakets enthält **43.376 physische Python-Zeilen unter `src/`**
in 171 Dateien, ohne externe Bibliotheken; zusätzlich 50.710 Zeilen Tests und
15.224 Zeilen Werkzeuge. Gezählt sind auch Leerzeilen und Kommentare; externe Bibliotheken sind ausgeschlossen.
Eine kleinere Zeilenzahl ist ein Fortschrittsmaß; Verständlichkeit, Wartbarkeit
und erhaltene Qualität entscheiden über den Produktabschluss.

## Möglicher Entwicklungszweig: ImageDetector

Als mittel- bis langfristige Option ist ein vorgeschalteter
[ImageDetector](image_detector_development_branch.md) vorgesehen. Er soll
Grundformen erkennen, ihre Masse und Stilmerkmale aus dem Raster schätzen und
dem Konverter über die gemeinsame Geometry-IR bessere Ausgangsdaten liefern.
Erste Kandidaten sind Kreise/Ringe, Linien, Rechtecke und einfache Vielecke;
Beziehungen und Überdeckungen, Bézierkurven sowie Text bilden spätere
Ausbaustufen. Exakte Schriftarterkennung bleibt eine zusätzliche Option.

Der Zweig knüpft an vorhandene Perception-First-Bausteine an. Sein Nutzen ist
an unabhängigen Bildern durch Vergleiche mit und ohne Detector nachzuweisen.
Er ist als mögliche Weiterentwicklung dokumentiert und ändert weder die
bisherige Prioritätenfolge noch die nächste reguläre Aufgabe. Eine Umsetzung
oder ein Termin ist damit noch nicht festgelegt.
