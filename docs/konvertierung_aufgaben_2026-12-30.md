# Verbindliche Aufgabenführung zur Konvertierung

Stand: 30.12.2026. Die Bestandsaufnahme KONS-00 ist dokumentiert;
die folgenden Produkt- und Abnahmeaufgaben bleiben offen.
Die vorliegende Konzeptarbeit liefert Bestandsaufnahme, Zielvertrag und diese
Aufgaben; sie schliesst keine Produktprüfung ab.

Grundlagen: [Versuche und Evidenz](konvertierung_versuche_2026-12-30.md),
[Konzept und Qualitätsvertrag](konvertierung_neukonzept_2026-12-30.md).
Diese Liste führt die nächste Reihenfolge; bestehende Aufgaben werden zugeordnet,
nicht gelöscht oder ohne Prüfung als erledigt übernommen. Vorhandene Phase-0-
Stabilisierung bleibt Voraussetzung für Produktänderungen.

## Reihenfolge und abnehmbare Lieferungen

### KONS-00 — Ausgangsstand stabilisieren und sichern (P0)

- [x] Vorhandene uncommittete Änderungen und letzte neue/rest-Ergebnisse erfassen;
  Phase-0-Restprüfungen und Blockaden konkret auflisten.
- [x] Bericht-ID, Softwarestand und Konfigurationsstände der Ausgangslage fixieren.

Ergebnis und konkrete Restprüfungen: [KONS-00-Bestandsaufnahme](kons00_stabilisierung_2026-12-30.md).
Die wiederholten Gesamtläufe wurden nach Rückmeldung des Benutzers gestoppt.
Keine neue vollständige Stabilitätsabnahme; zunächst vorhandene gültige Belege
zuordnen und nur konkrete Lücken oder geänderte Bereiche nachprüfen.

Abnahme: nachvollziehbarer Ausgangsstand, keine Gleichsetzung alter Pass-Einträge
mit einer heutigen Gesamtabnahme. Anschluss: `phase_0_stabilisierung.md` und
`phase_0_regression_checks_2026-12-30.md`.

### KONS-01 — Erfolgsbestand und Qualitätsprofil klären (P0)

- [ ] Die 786 gespeicherten Pixelpässe aus dem Manifest mit Prüfsummen exportieren;
  für jeden Fall Pixelpass, Beschreibungstreue, manuelle Freigabe, Vorlage und
  Herkunft getrennt erfassen. Fehlende Angaben ausdrücklich markieren.
- [ ] Alle aktiven Freigabegates, Formeln, Schwellen, Renderer und deren Aufrufer
  in GUI/CLI/Export inventarisieren; bestehende dynamische Schwellen kennzeichnen.
- [ ] Feste Qualitätsprofile mit messbaren Detail- und Semantikkriterien anhand
  vorhandener guter/schlechter Beispiele kalibrieren; menschliche Bewertungen
  und automatische Fehlannahmen/Fehlablehnungen ausweisen.
- [ ] Gemeinsamen hashgebundenen Ergebnisstatus bis Export verwenden; fehlende
  Pflichtprüfung ist blockiert. Manuelle Freigaben bleiben gesondert sichtbar.

Lieferung: `conversion_quality_profile_v1.json`, Datendefinitionen und
`conversion_success_inventory_v1.csv` mit vollständiger Zeilenbilanz.
Dies sind geplante Dateien, noch nicht erzeugte Artefakte.
Abnahme: Summen ergeben den fixierten Bericht; jeder Erfolg besitzt überprüfbare
Herkunft oder eine sichtbare Evidenzlücke. Keine rückwirkende Grenzwertlockerung.
Führt KATALOG-01 und die Statusanteile von KATALOG-06 weiter.

### KONS-02 — Eingabegrenze durchsetzen (P0; nach KONS-00)

- [ ] Kernschnittstelle auf Pixel, Text und allgemeine Konfiguration begrenzen;
  Verwaltungsmetadaten ausserhalb halten. Versteckte Archive-/Varianten-/SVG-Lesewege prüfen.
- [ ] Kalten Lauf ohne Ergebnisarchiv und ohne Zielcache ermöglichen; geladene
  Ressourcen samt Zweck protokollieren. Vorlagenmodus explizit kennzeichnen.
- [ ] Regressionen für neutralen Dateinamen, geänderte Katalogkennung bei gleichen
  Pixeln/Text und fehlendes Lösungsarchiv vorbereiten. Allgemeine Fonts/Renderer
  bleiben erlaubte Softwareabhängigkeiten.

Abnahme: gleiche fachliche Ergebnisse unter festem Seed und Budget bei neutraler
Benennung; kein Lesen versteckter Zielgeometrie. Alte Regeln zur automatischen
Auswahl benachbarter Varianten sind im Zwei-Eingaben-Modus ausdrücklich unzulässig.

### KONS-03 — Beschreibung bis zur Geometrie erklären (P0; nach KONS-01/02)

- [ ] Aussagenregister mit Originaltext, Quellenbezug, Objekt, Relation und Status
  erstellen; XML-/Verweisauflösung davor nachvollziehbar abschliessen.
- [ ] Mehrdeutige Anzahlen, unbekannte Begriffe und widersprüchliche Quellen
  sichtbar behandeln; fehlende Farbe aus Pixeln schätzen.
- [ ] Kontakte, Diagonalen, Symmetrie und Überdeckung als gemeinsame Relationen
  durch Start, Mutation, Rangfolge und Endprüfung führen.
- [ ] GUI und CLI zeigen: verstanden → umgesetzt → geprüft; offene Aussagen
  sperren Gesamtfreigabe, erhalten aber bearbeitbare Entwürfe.

Abnahme: Quadrat/Diagonalen/Griff/gemeinsame Dreiecksspitze sowie Form- gegenüber
Farbsymmetrie werden nachvollziehbar geprüft; ein absichtlich falscher Kontakt
und eine fehlende Linie werden trotz gutem Gesamtpixelwert abgewiesen.
Führt KATALOG-02, -03 und -04 zusammen. Unabhängige Prüfung verwendet nicht
einfach die möglicherweise falschen Objektzahlen desselben Parsers als Wahrheit.

### KONS-04 — Jede manuelle Vorlage weiterführen (P0; parallel zu KONS-03)

- [ ] Alle vorhandenen manuellen Vorlagen inventarisieren, Herkunft/Revision sichern
  und fehlende Zuordnungen als offene Arbeit ausweisen.
- [ ] Aktivierte Vorlage nachweislich bis zum Worker und lokalen Suchzweig führen;
  eigenes Kontingent und Gründe bei fehlender Unterstützung ausgeben.
- [ ] Original unveränderlich halten, Nachfolger vergleichen und Rückkehr ermöglichen;
  freie Suche als Alternative führen, keine stille Verdrängung.
- [ ] Durchgehende Regression für Laden, Phasenwechsel, Zwischenstand, Neustart
  und Export; gleiche Datei mit geändertem Inhalt muss den Cache entwerten.

Abnahme: ein bereits guter Start wird nicht verschlechtert; eine gezielt
verformte Vorlage wird tatsächlich bearbeitet oder mit konkreter Ursache blockiert.
Alle Inventareinträge besitzen einen Abschlussstatus oder eine verlinkte Restaufgabe.
AC0120_M und die im Workerbericht belegte verlorene Vorlage sind Diagnosefälle,
keine zulässigen bildspezifischen Runtimeverzweigungen. Historische Korrekturen
aus `template_worker_handoff_2026-12-12.md` erst nach Endprüfung abschliessen.

### KONS-05 — Strategien mit belastbarer Evidenz bewerten (P1; Bestandsauswertung sofort)

- [ ] Vorhandene Erfolgs- und Fehlversuche pro Strategie, Modell und Familie
  zusammenführen. Fehlende Strategietelemetrie als unbekannt kennzeichnen.
- [ ] Tabelle mit Nennern, Zusatznutzen, Verlusten, Zeit und Renderanzahl erstellen;
  manuelle Starts und reine automatische Versuche getrennt ausweisen.
- [ ] Jede Strategie als bestätigt nützlich, begrenzt nützlich, im geprüften Umfang
  ohne Zusatznutzen oder unbewiesen einstufen und die Reichweite nennen.
- [ ] Erst bei fehlender Evidenz ein separates, begrenztes gepaartes Prüfvorhaben
  definieren: gleiche Eingaben/Budgets/Profile, bisher ungenutzte Familien,
  Einzelfaktorvergleich und Verlustkontrolle. Keine spontane Zusatzserie starten.

Abnahme: jede Empfehlung „behalten/ändern/zurückstellen“ hat Quellen und Umfang;
kein Schluss von blossen Erfolgszahlen auf Kausalität. Früheren Netz-/Botbefunden
werden keine allgemeinen Nutzenbehauptungen hinzugefügt. Führt KATALOG-06 weiter.

### KONS-06 — Gemeinsame Suche gezielt verbessern (P1; nach KONS-03 und erster KONS-05-Bilanz)

- [ ] Grösste belegte gemeinsame Fehlerursache auswählen, nicht das nächste Symbol.
- [ ] Bestehende Strukturoperatoren, relationserhaltende Parameter und native
  Verfeinerung über einen Kandidatenvertrag verbinden.
- [ ] Spezialmodellfehler lokal halten, sinnvolle Alternativen zulassen,
  Stagnation und Budgetverbrauch pro Strategie offenlegen.

Abnahme: im freigegebenen begrenzten Prüfbereich zusätzliche fachliche Erfolge
bei festem Profil und Budget, ohne Verlust bestehender Erfolge; GUI und CLI
verwenden denselben Vertrag. Führt KATALOG-05 sowie adaptive/explorative Ansätze
zusammen. Kein pauschales Versprechen einer erreichbaren Katalogquote.

### KONS-07 — Selbstständige Anpassung ermöglichen (P1; Schnittstellen ab KONS-02)

- [ ] Ein wirksames versioniertes Schema für Budgets, Strategien, Gewichtung und
  Qualitätsprofile samt Werteprüfung, Defaults und Rücksetzen dokumentieren.
- [ ] Vorhandene globale Konfiguration auf tatsächlich verwendete Schlüssel prüfen;
  Änderungen und wirksame Werte im Auftrag anzeigen/exportieren.
- [ ] Kleine Anleitung mit konkreten Dateien und Befehlen erstellen: Einstellung
  ändern, Beschreibungsrelation ergänzen, Kandidatenanbieter und Prüfer erweitern,
  Fehler lokalisieren und Änderung zurücknehmen.
- [ ] Benutzer führt anhand der Anleitung eine Budgetänderung und eine kleine
  allgemeine Erweiterung selbst durch; Schwierigkeiten werden nachgebessert.

Abnahme: nachvollziehbare Verhaltensänderung ohne versteckte zweite Einstellung;
keine bildspezifischen Overrides und keine still gelockerten Erfolgskriterien.
Der praktische Benutzernachweis bleibt bis zur Durchführung offen.

## Einheitlicher Abschluss jedes Pakets

Jedes Paket dokumentiert Ausgangsstand, Änderung, tatsächliche Prüfergebnisse,
offene Grenzen und nächste Aufgabe. Kein Abschluss nur wegen vorhandenen Codes.
Bestehende Aufgabenkennungen bleiben in dieser Zuordnung auffindbar. Historische
Berichte bleiben erhalten; neue Erkenntnisse erhalten datierte Nachträge.

Umsetzung ausschliesslich auf `test`, keine zusätzlichen Branches. Änderungen
uncommittet bereitstellen. Nur neue Testfunktionen für `new` in
`tools/manual_test_plan.json` auswählen, bestehende nach `rest`.
`run_tests_new.bat`, bei Grün `run_tests_rest.bat`; fünf Minuten je Test inklusive
Setup/Teardown, Blockaden protokollieren und übrige Tests fortsetzen. Keine
zusätzlichen Benchmark-/Plan-B-/Archivläufe oder künstlichen Timeout-Prüfläufe.
Nach Fehlerkorrekturen nur die bearbeiteten Fehlereinträge ausserhalb aktiver
Läufe aus der Zyklusanzeige entfernen, niemals dadurch als bestanden markieren.
Commit durch den Benutzer; Aktualisierung von `main` erst nach grünen Tests und
ausdrücklicher Benutzerfreigabe.

Für diese reine Dokumentationsaufgabe gibt es keine neuen Testfälle (`new: []`).
Keine Produkt-, GUI-, Konvertierungs- oder CI-Prüfung wird hier als durchgeführt
behauptet. Die nächste Produktarbeit beginnt mit KONS-00 und der vorhandenen
Stabilisierung, während KONS-01/05 zunächst gespeicherte Daten auswerten.
