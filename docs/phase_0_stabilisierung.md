# Phase 0: vorbereiteter Stabilisierungslauf

Nachtrag: Der erste Benutzerlauf und die anschließenden Korrekturen stehen in
`phase_0_korrekturrunde_01.md`. Die Auswahl und Zahlen unten beschreiben die
ursprüngliche Vorbereitung, nicht den inzwischen geänderten Testplan.

Stand: 29.12.2026. Branch `codex/phase-0-stabilisierung`.
Status: Vorbereitung abgeschlossen, Benutzerprüfungen ausstehend. Nicht grün.
Ausgangscommit: `a7bef9b524773e537edb2b2a105be0b4e4e8f317`.
Maßgeblich ist zusätzlich der uncommittete Arbeitsstand, nicht nur dieser Commit.

## Eingefrorener Umfang

Keine neuen Produktfunktionen und keine Produktcodeänderung in dieser Aufgabe.
Die bereits vorhandenen Änderungen bleiben vollständig erhalten und sind Teil
des zu prüfenden Standes:

| Bereich | Vorhandene Änderung / Risiko |
|---|---|
| `imageCompositeConverterDescriptionScene.py`, `imageCompositeConverterRepresentation.py` | Plus-/Minus-Konstruktionslinien anders zählen; unabhängige Linien und Textbelege müssen erhalten bleiben |
| `imageConverterSample.py` | Zusätzliche native Verfeinerung, geänderte Phasenfolge und Ergebnisübernahme; bisherige Suche und gültige Ergebnisse dürfen nicht verloren gehen |
| Neues `imageConverterNativeRefinement.py` | Änderungen an Verlauf, Rahmen und Band sowie Verteilung des Suchaufwands |
| Neues `imageConverterNativeEvaluation.py` | Isolierter Bewertungsprozess mit Windows-Prozessgruppe, Geometrie-/Qualitätsprüfung und Übergabe bereits geprüfter SVG-Bytes |
| Zwei Beschreibungs-XMLs | AC0100-L/M-Beschreibungen verändert; Datenänderung ist kein Qualitätsnachweis |
| SVGs in Samples und konvertierten Ergebnissen | AC0100-L/M und AC0835-L verändert; nicht als neu bestandene Konvertierungen gewertet |
| Neue Fixtures, Tests und Durchsichtsberichte | Teil der vorhandenen ungeprüften Entwicklung; keine abgeschlossene Abnahme |

Der ältere Bericht `native_refinement_static_review.md` beschreibt noch eine
synchrone Bewertung ohne harte Unterbrechung. Der aktuelle Code enthält dagegen
bereits den isolierten Bewertungsprozess. Seine damalige Aussage zum
Unterbrechungsverhalten ist kein Nachweis für den jetzigen Stand. Dieser Bericht
wird als historischer Befund erhalten, nicht als aktuelle Freigabe übernommen.

Der letzte gespeicherte `new`-Lauf vom 29.12., Ordner
`.tmp/manual-tests/20261229-121212-156e7eee/new`, meldet 21 bestandene Fälle aus
nur zwei Modulen. Die 88 gespeicherten Pass-Einträge der zyklischen Anzeige sind
keine gemeinsame aktuelle Gesamtabnahme. Kein `latest-rest.json` lag bei der
Bestandsaufnahme vor. Alte Ergebnisse werden weder gelöscht noch umgedeutet.
Die vorhandene Datei `rest.lock` beweist allein keinen aktiven Testlauf;
die eigentliche Sperre wird vom Prozess gehalten. Sperrdatei nicht löschen.

## Geprüfte und aktualisierte Auswahl

`tools/manual_test_plan.json` wurde gegen den Git-Ausgangsstand und die
vorhandenen neuen Module geprüft. Alle sechs ausgewählten Dateien sind neu
gegenüber HEAD. Fünf werden vollständig gewählt; beim Protokollmodul wird
wegen der unten beschriebenen Timeout-Regel nur die normale neue Funktion gewählt:

| Stufe `new` | Schwerpunkt |
|---|---|
| `tests/test_symbol_construction_inventory.py` | Symbolkonstruktion, unabhängige Linien, unveränderte Textoffsets |
| `tests/test_native_template_refinement.py` | Verlauf/Rahmen/Band, Transformationen, geschützte Geometrie und vorhandene Prüftore |
| `tests/test_native_refinement_scheduling.py` | Reihenfolge und Fristen der bisherigen Phasen; unverändertes Ergebnis ohne Verbesserung |
| `tests/test_native_refinement_fairness.py` | Verteilung des Aufwands; zusätzlich regulär abgeschlossene begrenzte Bewertungen und Ausschluss fehlerhafter Verlustwerte |
| `tests/test_native_evaluation_contract.py` | Neu vorbereitet: Antwortzuordnung, Wiederverwendung des Bewertungsprozesses, Fehlerbehandlung und einmalige Freigabe der Prozessgruppe |
| `tests/test_native_evaluation_protocol.py::test_normal_isolated_evaluation_matches_sample_renderer_and_closes_cleanly` | Während der Bestandsaufnahme hinzugekommen: normaler realer Prozess-/Renderer-Durchlauf; nur vom Benutzer auszuführen |

Statisch ermittelt: sechs neue Module mit 28 ausgewählten Testfunktionen vor
Parametrisierung; anschließend 479 Moduleinträge in `rest`. Darin ist das
teilweise ausgewählte Protokollmodul enthalten; seine übrigen beiden Funktionen
sind ausdrücklich ausgeschlossen und bilden keine zusätzlichen Restprüfungen.
Die tatsächliche Fallzahl bestimmt
erst die vom Benutzer gestartete Pytest-Sammlung. Es wurde keine Sammlung gestartet.
Die bisherigen Tests, einschließlich `test_template_diagonal_inventory.py`,
`test_description_scene.py`, `test_sample_alignment.py` und der Runnerprüfungen,
bleiben in `rest`, soweit sie vorhanden und nicht von der bisherigen Policy
ausgeschlossen sind. Keine bestehenden Tests wurden nach `new` verschoben.

Unveränderte bisherige Ausschlüsse: Dateien `*plan_b*`, `*workbench*`, `*timeout*` sowie
Knoten `*::test_*plan_b*` und `*::test_*workbench*`. Statisch betrifft dies zwölf
Module; die vollständige Liste und die 479 Restmoduleinträge stehen in
`.tmp/phase-0/selection.json`. Knotenausschlüsse werden zusätzlich bei der
Benutzersammlung angewandt. Zwei zusätzliche genaue Knotenausschlüsse betreffen
`test_late_completed_reply_is_discarded_and_its_process_tree_closed` und
`test_bounded_evaluations_continue_with_other_regions_and_retain_normalized_frontier`
im Protokollmodul. Diese Prüfungen simulieren ausdrücklich einen Fristablauf.
Sie wurden außerhalb dieser Aufgabe während der Bestandsaufnahme hinzugefügt
und bleiben gemäß AGENTS.md (keine künstlichen Timeout-Prüfläufe im manuellen
Ablauf) in beiden Stufen ausgeschlossen. Ihre Dateien bleiben unverändert;
ihre Abdeckung wird nicht als bestanden behauptet. Dies ist eine Umsetzung
der Arbeitsregel, keine Ausnahme aufgrund eines beobachteten roten Tests.
Es werden keine zusätzlichen Plan-B-/Archivläufe angehängt. Ein grünes Ergebnis
gilt ausdrücklich für diesen vereinbarten manuellen Prüfumfang.

## Statische Befunde und verbleibende Risiken

- Der Runner sperrt `rest`, solange kein abgeschlossener grüner `new`-Bericht
  mit übereinstimmenden Fingerprints vor und nach dem Lauf vorliegt.
  Produktcode, Tests, Tools, Testplan, ausgewählte Einstellungen sowie beide
  Beschreibungs-XMLs gehen in diese bestehende Prüfung ein.
- Der Runner-Fingerprint deckt nicht sämtliche Samples, Originale und
  Ergebnis-SVGs ab. Das zusätzliche Baselineinventar erfasst die vorhandenen
  geänderten Dateien sowie Samples und Konvertierungseingaben. Deshalb während
  der gesamten Prüfung keine Bilder, Vorlagen oder Ausgaben verändern und
  keine parallelen Konvertierungen starten. Der Fingerprint allein garantiert
  keinen unveränderten Datenbestand.
- Übersprungene Tests, Xfails und unerwartete XPASS-Ergebnisse müssen vor der
  Torfreigabe einzeln bewertet werden. Der Runner kann bei solchen Einträgen
  trotzdem insgesamt `passed` melden; dieser Text allein ist keine Abnahme.
- Die neuen Transportprüfungen verwenden sofort abgeschlossene Doubles.
  Sie beweisen weder das reale Windows-Job-Verhalten noch die vollständige
  fachliche Prüfung und Exportübernahme im Bewertungsprozess. Diese bleiben
  zusammen mit den bestehenden Integrationen und Benutzerergebnissen offen.
  Der ausgewählte normale Protokolldurchlauf bereitet zusätzlich eine echte
  Prozess-/Rendererprüfung vor, ohne deren Erfolg vorwegzunehmen.
- Keine harte Rendererunterbrechung und keine künstlich hängenden Prozesse
  als zusätzliche Prüfläufe vorbereitet. Es gibt keine neue Timeout-Ausnahme
  und kein herabgesetztes Qualitätsgate.
- Ein vorhandener Whitespacebefund in `artifacts/samples/AC0100_M.svg` ist
  ein Formatbefund, kein belegter Produktfehler. Die Benutzerdatei wurde
  deshalb nicht automatisch umgeschrieben.

## Vom Benutzer auszuführen

1. Laufende Änderungen und Konvertierungen beenden; während beider Stufen
   Code, Testplan, Abhängigkeiten und Bildmaterial unverändert lassen.
2. `run_tests_new.bat` starten. Bei Fehlern oder Blockaden keine nächste
   Entwicklungsaufgabe beginnen. Der Runner setzt übrige Tests fort.
3. Nur nach Grün `run_tests_rest.bat` starten. Die in AGENTS.md erwähnte
   Aliasdatei `run_test_rest.bat` ist im aktuellen Arbeitsstand nicht vorhanden;
   deshalb ausschließlich den tatsächlich vorhandenen Starter verwenden.
   Keine weiteren Läufe anhängen und nichts automatisch nachinstallieren.
4. Berichte unter `.tmp/manual-tests/latest-new.json` und `latest-rest.json`
   samt referenzierten Protokollen auswerten. Fehler, Blockaden und begründungs-
   bedürftige Skips/Xfails/XPASS getrennt behandeln.

Pro Test gelten fünf Minuten einschließlich Setup/Teardown. Die beiden
Starter übergeben keine zusätzlichen Archiv- oder Benchmarkaufträge.
Die Tests selbst können ihre vorhandenen Integrationsprüfungen ausführen;
Codex startet weder diese Tests noch Testkonvertierungen selbst.

Bei roten Ergebnissen: erste Ursache und betroffene Tests zusammenfassen,
nur belegte Fehler korrigieren, passende neue Regressionen vorbereiten.
Bestehende angepasste Tests bleiben `rest`. Danach wieder `new` und bei Grün
`rest` auf dem neuen unveränderten Stand. Bearbeitete Fehlereinträge erst nach
der Korrektur und außerhalb eines aktiven Laufs aus der Anzeige entfernen;
keine Einträge als bestanden markieren.

## Tor 0 bleibt geschlossen

Freigabe erst nach beiden grünen Stufen auf demselben Stand, geklärten
Ausnahmen, keinen offenen Blockaden und dokumentierter Benutzerabnahme.
Den finalen Commit führt der Benutzer aus. Bis dahin nur Stabilisierung.
Stopplinie: fünf aktive Stabilisierungstage oder drei erfolglose vollständige
Korrekturrunden gemäß Abschlussplan. Diese Vorbereitung ist noch keine
Korrekturrunde; der erste Benutzerlauf steht aus.

Zusätzlich bereitgestellt: `.tmp/phase-0/baseline.json` mit Dateihashes,
Ausgangsrevision, Umgebung und Runner-Fingerprint. Diese lokale Bestandsaufnahme
ist kein Testbericht. Historie und vorhandene Testergebnisse wurden nicht
bearbeitet. Es wurden ausschließlich Auswahl-/Syntaxprüfungen ohne Testimport,
Renderer, Konvertierung oder Pytest-Sammlung vorgenommen.

Während der Vorbereitung wurden `imageConverterSample.py`,
`imageConverterNativeEvaluation.py`, das Protokolltestmodul und der Testplan
außerhalb meiner Änderungen aktualisiert. Der zuletzt gelesene Stand wurde
erneut statisch geprüft und inventarisiert. Das Inventar ist eine Momentaufnahme,
keine technische Schreibsperre; weitere gleichzeitige Änderungen verhindern
die verlässliche Zuordnung eines grünen Laufs.
