# Begrenzter Abschlussplan für ImageConverter

Stand: 29.12.2026. Planungsauftrag, keine Implementierung und keine Abnahme.
Dieser Plan hat für die Abschlussphase Vorrang vor weiteren Ausbaupaketen der
bisherigen Roadmap. Frühere Berichte bleiben Nachweise ihrer jeweiligen Stände.

## Verbindlicher Rahmen

Die Reihenfolge ist: aktuellen Stand grün bekommen → Zielumfang festschreiben →
bildbezogene Abhängigkeiten entfernen → Beschreibung nachvollziehbar machen →
Konvertierung und Kern vereinfachen → unabhängig abnehmen und übergeben.
Vor bestandenem Tor 0 gibt es keine neuen Funktionen, keinen Parserausbau,
keine neuen Suchverfahren und keine Architekturmigration.

Jedes Tor ist eine Haltestelle. Weiterarbeit setzt dokumentierte Abnahme durch
den Benutzer voraus; Schweigen oder abgelaufene Zeit ist keine Freigabe.
Jede Implementierungsaufgabe erhält einen eigenen Branch. Änderungen bleiben
uncommittet; den finalen Commit führt der Benutzer nach grünen Tests aus.

Als feste Obergrenze werden 30 aktive Arbeitstage empfohlen. Ein aktiver Tag
ist ein Tag mit tatsächlicher Projektarbeit; Wartezeit auf Benutzerprüfungen
zählt nicht. Verbrauch wird nach jeder Aufgabe notiert. Die Grenze ist ein
Aufwandsbudget, keine Liefergarantie. Sie wird nicht automatisch verlängert.
Die Umsetzung beginnt nur mit Tor 0; spätere Phasen sind hier geplant.

| Tor | Höchstaufwand | Ergebnis |
|---|---:|---|
| 0 | 5 Tage | Aktueller Stand vollständig grün und eingefroren |
| 1 | 2 Tage | Verbindlicher Funktions-, Speicher- und Abnahmeumfang |
| 2 | 4 Tage | Konvertierung ohne dauerhaftes Bildwissen |
| 3 | 5 Tage | Sichtbare Bilanz jeder Beschreibungsaussage |
| 4 | 8 Tage | Gemeinsamer verständlicher Kern und begrenzte Qualitätskorrekturen |
| 5 | 6 Tage | Unabhängige Abnahme, Bedienbarkeit und Abschlussentscheidung |

Nicht verbrauchter Aufwand bleibt Reserve innerhalb der 30 Tage. Eine
Phasenüberschreitung führt trotzdem zuerst zur Entscheidung, nicht zum
stillschweigenden Verbrauch der nächsten Phase.

## Tor 0: Stabilisieren, keinerlei neue Funktionen

**Auftrag:** Den vorhandenen Arbeitsstand einschließlich uncommitteter Dateien
inventarisieren. Revision, Diff, unversionierte produktrelevante Dateien,
Testplan und relevante Umgebung zusammen als Ausgangsstand festhalten.
Vorhandene neue Funktionen werden jetzt nicht erweitert. Eine noch ungeprüfte
Erweiterung kann als Ganzes zur späteren Prüfung zurückgestellt werden, aber
nur nachvollziehbar und ohne Benutzeränderungen zu löschen.

Der Benutzer startet `run_tests_new.bat` und erst bei Grün
`run_tests_rest.bat` (Alias `run_test_rest.bat`). Codex startet weder Tests,
Testkonvertierungen, Benchmarks noch CI und wartet auch nicht auf CI.
Neue Testfälle allein gehören in `new`; bestehende und angepasste Tests
gehören in `rest`. Bei gemischten Modulen werden neue Funktionen einzeln mit
`Datei::Testname` ausgewählt. Auswahl und Ausschlüsse werden je Aufgabe geprüft.
Keine zusätzlichen Plan-B-, Archiv- oder künstlichen Timeout-Läufe anhängen.

Pro Test gelten fünf Minuten einschließlich Setup/Teardown. Blockaden werden
protokolliert, die übrigen Tests fortgesetzt. Eine Blockade ist kein Erfolg.
Fehler werden nach gemeinsamer Ursache gebündelt und in kleinen Änderungen
behoben. Nach einer Korrektur nur die bearbeiteten Fehlereinträge aus
`.tmp/manual-tests/cycle-history.json` entfernen, niemals während eines
aktiven Laufs und niemals durch einen erfundenen Pass ersetzen.

**Abnahme:** `new` und danach `rest` bestehen auf demselben unveränderten
Stand und mit derselben vorgesehenen Auswahl. Keine ungeklärten Fehler oder
Blockaden; Skips/Xfails einzeln begründet, keine neue Ausnahme zum Grünwerden.
Ein leerer `new`-Satz wird ausdrücklich als leer dokumentiert. Protokolle und
Standzuordnung bleiben erhalten. Keine Qualitätsgrenzen oder Testausschlüsse
zum Erzielen eines grünen Ergebnisses lockern. Danach Benutzercommit als Basis.
Das belegt Softwarestabilität im vereinbarten Prüfumfang, noch keine Bildqualität.

**Abbruch:** Nach fünf aktiven Tagen oder drei erfolglosen vollständigen
Korrekturrunden wird die Stabilisierung angehalten. Eine Runde bedeutet
Ursachenanalyse, Korrektur und Benutzerprüfung; ein einzelner Logeintrag zählt
nicht als Runde. Lieferung ist dann eine Ursachen- und Restfehlerliste.
Entscheidung: konkrete ungeprüfte Erweiterung zurückstellen, Umfang reduzieren
oder Projekt pausieren. Kein Funktionsausbau als Ausweg aus roten Tests.

**Dauerregel ab hier:** Nach jeder Codeänderung erneut `new` → `rest` durch
den Benutzer. Bis zur Abnahme nur Korrekturen dieser Änderung. Keine nächste
Funktion auf rotem oder ungeprüftem Stand. Reine Dokumentänderungen benötigen
keine erneute Konvertierung; sie dürfen kein bestehendes Codegrün behaupten.

## Tor 1: Was genau soll am Ende funktionieren?

**Lieferung:** Eine kurze verbindliche Produktspezifikation mit diesen Punkten:

- Unterstützte Bildklassen: technische Symbole und flächige Grafiken aus
  Linien, Kreisen/Ellipsen, Polygonen, unterstützten Pfaden, Text,
  Füllungen/Verläufen und ausdrücklich benannten Beziehungen. Kurven-, Text-,
  Auflösungs- und Überdeckungsumfang konkret begrenzen. Fotos, Texturen und
  beliebige Illustrationen sind ausgeschlossen. Ein späteres Scheitern allein
  ist kein Grund, einen vorher zulässigen Fall nachträglich auszuschließen.
- Zielausgabe: bearbeitbares natives SVG, keine eingebetteten Rasterbilder
  und keine Pixelstreifen als Ersatz. Vorhandene Qualitätsgrenzen bleiben
  mindestens erhalten; Bildähnlichkeit allein genügt fachlich nicht.
- Vorschlag für die Abnahme: 20 bekannte Entwicklungsfälle und 30 neue,
  vorab ausgewählte Abnahmefälle in fünf Gruppen zu je sechs Bildern:
  Grundformen, Kontakte/Kompositionen, Symmetrie/Wiederholung,
  Farbe/Verläufe/Überdeckung sowie Text und unterstützte Kurven.
  Bildinhalt und erwartete Geometrie der neuen Fälle werden nicht zum
  Implementieren verwendet. Die bekannten 40 Diagnosebilder sind keine
  unabhängige Abnahme. Auswahl durch den Benutzer; fremde Motive dürfen
  nicht als unbekannt ausgegeben werden, wenn sie bereits entwickelt wurden.
- Je Fall vorab vollständige eigenständige Beschreibung, fachliches Soll,
  Startparameter, identische Budgets und drei feste Seeds festlegen.
  Empfehlung: höchstens fünf Minuten Suchzeit je Bild und Seed. Bestehende
  niedrigere Grenzen werden nicht stillschweigend angehoben. Gesamtlaufzeit
  einschließlich Exportprüfung wird zusätzlich berichtet.
- Fachliches Ziel bleibt: alle vorab zulässigen Fälle bestehen. Ein Ziel
  wie 90 % wäre eine ausdrückliche Einschränkung Deines Ziels und darf nicht
  stillschweigend als vollständiger Abschluss gelten. Auch 30/30 beweist
  keine Garantie für jedes künftig denkbare Bild.

**Speichervertrag:** Konvertierung verwendet ausschließlich das aktuelle Bild,
die vollständige Beschreibung und allgemeine Software/Regeln. Keine
bildbezogenen Datenbanken, automatisch geladenen Muster, früheren Ausgaben,
Hash-Zuordnungen oder bildgebundenen Ablehnungsbereiche. Arbeitszustand im RAM
ist auf die aktuelle Konvertierung beschränkt. Keine dauerhaften bildbezogenen
Logs, Vorschaubilder oder Wiederaufnahmezustände. Nur ausdrücklich angeforderte
SVG-Exporte und vom Benutzer verwaltete Eingaben dürfen dauerhaft bleiben.
Entwicklungsfixtures und manuelle Abnahmebelege sind keine Runtimequelle;
ihre Aufbewahrung wird ausdrücklich mit dem Benutzer festgelegt.
Bestehende Archive werden inventarisiert, nicht ohne Auftrag gelöscht.

**Abnahme:** Benutzer bestätigt diese konkreten Grenzen und Sollkriterien.
Unklare Formulierungen werden vor der Implementierung entschieden.
**Abbruch:** Keine Einigung innerhalb von zwei Arbeitstagen oder keine
geeigneten unabhängigen Fälle: Umsetzung pausiert; keine erfundene Abnahme.

## Tor 2: Bildbezogenes Gedächtnis aus dem Produktablauf entfernen

**Lieferung:** Inventar aller Lese-/Schreibquellen und ihrer Aufrufer in GUI
und CLI; danach ein regulärer Ablauf ohne Bildhistorie, Vorlagenzugriff und
Wiederverwendung früherer Ergebnisse. Kein zusätzlicher optionaler Suchpfad.
Allgemeine Regelkonfiguration bleibt klein und enthält keine Bildzuordnungen.
Temporäre Dateien und Verhalten nach Fehler/Abbruch in den Speichervertrag
einbeziehen. Diagnose darf nicht wieder dauerhafte Bildprotokolle einführen.

**Abnahme, vom Benutzer auszuführen:** Gleiches Bild und gleiche Beschreibung
mit festem Seed liefern auf gleicher Umgebung ohne historische Einflüsse
dasselbe normalisierte Ergebnis bei geändertem Dateinamen, frischem Profil
und absichtlich bereitgestellten alten Historien/Vorlagen. Unabhängig davon
belegen vorbereitete Zugriffsprüfungen, dass diese Quellen nicht gelesen oder
beschrieben werden. Dateinamengleichheit allein reicht als Nachweis nicht.
Dateiinventar vor/nach Erfolg, Fehler und Abbruch zeigt keine unerlaubten
persistierten Bilddaten. Bestehende Archive bleiben vom Produkt ungenutzt.
`new` und `rest` sind grün; Qualitätsverluste werden offen bilanziert.

**Abbruch:** Nach vier Tagen kein nachvollziehbarer geschlossener Datenfluss
oder ein notwendiger Produktpfad hängt weiter von Bildwissen ab. Dann kein
weiterer Adapter: Entscheidung über einen kleineren Kern oder Projektstopp.

## Tor 3: Jede Beschreibungsaussage sichtbar und überprüfbar machen

**Lieferung:** Vor dem Start zeigt die Software je fachlicher Textaussage
Originalstelle, gemeinte Objekte/Beziehungen und Übersetzungsstatus. Beim
Ergebnis zusätzlich Prüfer und Status: erfüllt, verletzt oder ungeprüft.
Mehrdeutig, widersprüchlich und nicht unterstützt bleiben unterscheidbar.
Nicht zugeordnete Textteile bleiben sichtbar; ein vollständiges Inventar
beweist keine vollständige Übersetzung. Unbekanntes wird nicht stillschweigend
als unwichtig behandelt. Keine Aussage wird aus Katalogwissen ergänzt.

**Abnahme:** Mindestens zwölf unabhängige kurze Beschreibungen samt
gleichbedeutenden Varianten und gezielten Gegenbeispielen decken Anzahl,
Eigentümer, Richtung, Kontakt, Symmetrie, Farbe/Verlauf und Beschriftung ab.
Jede gezielt beschädigte Vorgabe wird als verletzt erkannt; unbekannte
Zusätze bleiben offen und verhindern vollständige Freigabe. Verstandene
Bedingungen gelten auch bei anderen offenen Aussagen weiter. GUI und CLI
arbeiten mit demselben Vertrag. Benutzer kann ohne Codelektüre erklären,
welche Angaben übernommen wurden. Danach grüne Softwareprüfungen.

**Abbruch:** Nach fünf Tagen bleiben fachliche Aussagen unsichtbar oder der
Nachweis gelingt nur durch Umformulieren einzelner Katalogbeschreibungen.
Dann Sprachumfang ausdrücklich reduzieren und neu vereinbaren oder stoppen.

## Tor 4: Gemeinsamen Kern abschließen und Qualität gezielt herstellen

**Lieferung:** Ein dokumentierter produktiver Ablauf:
Bildanalyse + Beschreibungsvertrag → gemeinsame Geometrie → gemeinsame Suche
→ gemeinsame Prüfung → tatsächlicher SVG-Export. Bestehende gemeinsame
Bausteine verwenden. Ersetzte produktive Wege entfernen, statt weitere
Schichten daneben zu legen. Keine vollständige Neuschreibung ohne Befund.

Höchstens drei allgemeine Fehlerklassen aus den 20 Entwicklungsfällen
bearbeiten, jeweils mit Ursache, Gegenbeispielen und eigenem grünen Abschluss.
Keine Bild-ID-Regeln, gespeicherten Koordinaten konkreter Bilder, pauschalen
Budgeterhöhungen oder Sonderfitter für einzelne Motive. Keine weiteren
Fähigkeiten außerhalb des in Tor 1 festgelegten Umfangs.

**Abnahme:** Alle 20 Entwicklungsfälle erfüllen fachliches Soll und
unveränderte Bildgates mit dem festgelegten Budget und jedem der drei Seeds.
Bereits gültige Ergebnisse gehen nicht verloren. Ausgewählte Exportdatei
und tatsächlich geprüfte Datei stimmen überein; beide vorhandenen Renderer
und die vollständige unterstützte Beschreibungsprüfung bestehen.
Die Bilanz zeigt entfernte/verbliebene Produktwege und ihre Zuständigkeiten.
Eine kurze Architekturkarte nennt Einstieg, Datenmodell, Suchsteuerung,
Prüfung, Export und allgemeine Konfiguration. Softwaretests sind grün.

**Abbruch:** Acht Tage, mehr als drei notwendige Fehlerklassen oder nur
Einzelfallkorrekturen ohne übergreifenden Nutzen. Dann bekannte Restgrenzen
benennen und über eingeschränkten Abschluss oder einen separat begrenzten
kleineren Kern entscheiden. Kein automatisches Anschlussprojekt.

## Tor 5: Unabhängig prüfen, selbst bedienen, abschließen

Der Benutzer führt die vorbereitete Abnahme aus. Codex startet keine Läufe.
30 neue Fälle × drei feste Seeds, je Fall GUI und CLI mit gleichem Vertrag
und Budget; Ergebnisse getrennt bilanzieren. Herkunft, fachliche Prüfung,
beide Renderer, Speicherfreiheit und tatsächlicher Export werden kontrolliert.
Abnahmebelege nur gemäß dem vereinbarten Speichervertrag aufbewahren.

**Bestanden ist das ursprüngliche Ziel nur bei:**

1. Grünem `new` und `rest` für den endgültigen unveränderten Softwarestand.
2. 30/30 zulässigen Fällen in beiden Zugängen mit jedem vereinbarten Seed,
   ohne fachlich falsche vollständige Erfolgsmeldung und ohne Grenzlockerung.
3. Nachgewiesenem Betrieb ohne dauerhaftes bildbezogenes Wissen.
4. Vollständiger sichtbarer Bilanz der Beschreibungsaussagen im vereinbarten
   Sprachumfang; offene Aussagen verhindern einen vollständigen Erfolg.
5. Praktischer Hoheit: Benutzer erklärt drei Läufe, diagnostiziert einen
   Fehlschlag, ändert eine allgemeine Einstellung und stellt sie zurück.
   Außerdem gelingt ihm anhand der Dokumentation eine kleine allgemeine
   Regeländerung samt Zuordnung der betroffenen Prüfungen. Die Änderung
   bleibt separat und wird vor der endgültigen Abnahme zurückgenommen oder
   vollständig erneut geprüft. Kein Eingriff in mehrere Spezialpfade nötig.

**Begrenzte Nachbesserung:** Höchstens eine Korrekturrunde innerhalb der sechs
Tage. Offen gelegte Fehlerfälle sind danach Regressionen; sie gelten nicht
erneut als unabhängig. Für eine neue Generalisierungsbehauptung werden vor
der Korrektur mindestens sechs neue unbenutzte Fälle der betroffenen Gruppen
vom Benutzer reserviert. Wiederholung aller ursprünglichen Fälle sowie
dieser Reserve erforderlich. Fehlt die Reserve oder reicht das Budget nicht,
bleibt die unabhängige Abnahme offen.

**Abbruch/Entscheidung:** Bei verbleibender Zielverletzung oder Ende der
30 Tage keine weitere Ausbauphase beginnen. Lieferung: erreichte Ziele,
Fehlerliste und tatsächlicher Aufwand. Benutzer entscheidet zwischen
ausdrücklich eingeschränktem Produktabschluss, gesondert begrenztem Neustart
des Kerns oder Einstellung. Ein Teilabschluss heißt nicht „alle Ziele erfüllt“.

**Übergabe bei Erfolg:** Kurze Bedienanleitung, Architekturkarte, Beschreibung
der allgemeinen Regeln, reproduzierbare manuelle Prüfanleitung, Grenzen,
Speichervertrag und vom Benutzer freigegebener Endstand. Danach nur Wartung;
neue Bildklassen sind ein neues Projektziel mit eigenem Budget.

## Status dieses Planungsauftrags

Nur dieses Dokument wurde neu erstellt. Vorhandene Änderungen gehören zum
noch ungeprüften Ausgangsstand und wurden nicht bereinigt oder übernommen.
Der manuelle Testplan wurde gelesen: seine vier neuen Module gehören zur
laufenden Implementierungsaufgabe. Dieser reine Plan ergänzt keine Tests;
die vorhandene Auswahl bleibt erhalten, bis sie im Stabilisierungspaket
gegen den dann eingefrorenen Code geprüft wird. Keine Tests gestartet, keine
Testergebnisse verändert und kein Commit erstellt. Tor 0 ist ausstehend.
