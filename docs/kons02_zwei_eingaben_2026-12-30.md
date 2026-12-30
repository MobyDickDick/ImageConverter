# KONS-02: automatische Konvertierung aus Bild und Beschreibung

Stand: 30.12.2026, Branch `test`. Die automatische GUI-/CLI-Konvertierung
und der öffentliche Aufruf `convertRange` starten mit dem Zwei-Eingaben-Vertrag.
Dateinamen bleiben für Auswahl, Beschreibungszuordnung und Ausgabepfade erhalten;
sie dürfen keine Geometrie, Beschriftung oder Bildparameter ergänzen.

## Geschlossene Zugriffswege

| Bisheriger Weg | Verhalten im automatischen Modus |
|---|---|
| GUI verwendet vorhandene SVGs standardmässig | Checkbox und API-Vorgabe sind jetzt aus. Ohne ausdrückliche Auswahl wird `use_best_svg` nicht aufgerufen. |
| Projekt-SVGs, Nachbargrössen, freigegebene Vorlagen und frühere Aufträge als Startpunkte | Kein automatisches Einlesen als Suchstart. Eine bewusst geladene Vorlage oder gewählte Wiederverwendung bleibt eine zusätzliche Eingabe. |
| Freie Suche setzt gespeicherte Populationen fort | Keine Population laden, keine alten Kandidatenjournale importieren und keine zugehörigen Speicher-/Sperrordner öffnen. |
| Bildgebundene Formhistorie und gelernte Modellreihenfolge | In der automatischen Konfiguration deaktiviert; Modelle bleiben allgemeine Verfahren mit aktuellen Pixeln und Text. |
| GUI-Vorschau liest gemeinsame SQLite-Historie, alte Vorschau oder Vorlage | Automatische Vorschau verwendet einen leeren In-Memory-Index und importiert keine früheren Journale oder Ausgangs-SVGs. |
| Freier Entwurfsworker liest alte Dateien im Ausgabeordner | Automatischer Start ohne diese Entwürfe und ohne Historienimport. Ein im selben aktuellen Suchlauf neu erzeugter Kandidat bleibt weiter optimierbar. |
| Katalogname wählt Badge-Rezept, Familienparameter oder Ersatzgeometrie | Automatische Reflection überspringt Familienregeln; Katalogparameter-Dispatcher und entsprechende Rückfälle sind gesperrt. |
| Schon der Import verlangt bekannte Erfolgs-/Regressionslisten | Automatischer Import lädt sie nicht mehr. Erst ein ausdrücklich gewählter Legacy-/Regressionsauftrag fordert sie an. |
| Alte Qualitätskonfiguration / Erfolgslisten steuern Nachsuche | Keine frühere Ausgabe-Konfiguration oder Erfolgsbasis im automatischen Lauf; keine katalogübergreifenden Legacy-Nachläufe. Native Suche und ihre bestehenden Qualitätsprüfungen arbeiten innerhalb des aktuellen Bildbudgets. |
| Prozessübergabe enthält zwischengespeicherte Raster und Kandidaten | Dateibasierte Übergaben behalten Budgetzähler, verwerfen aber alte Kandidaten- und Rastercaches. Der isolierte Produktionsworker erhält die strenge Politik ebenfalls. |

Die Umstellung entfernt keine manuelle Vorlage und schreibt keine Originalbilder
oder Beschreibungen um. Eine frühere Konvertierung, die nur wegen ihrer Kennung
oder eines hinterlegten Rezepts gelang, darf jetzt ohne ausreichende Beschreibung
oder allgemeines Rastermodell scheitern. Das ist eine bewusst geänderte
Eingabegrenze, keine gelockerte Freigabe und kein behaupteter Qualitätsgewinn.

## Eingaben und Bearbeitungsarten

| Aufruf | Art / zusätzliche Eingabe |
|---|---|
| GUI-Start ohne Vorlage, Checkbox aus | `image_description`: aktuelles Bild und der angezeigte Beschreibungstext |
| CLI ohne besondere Moduswahl | `semantic-only`: kalter automatischer Lauf |
| `convertRange(...)` ohne `semantic_only`-Argument | Jetzt ebenfalls `semantic_only=True`; eine umgebende Kompatibilitätskonfiguration kann die Grenze nicht aufweichen. |
| Bewusst geladene aktive Vorlage | `explicit_template`: zusätzlich der sichtbare Vorlagenauftrag; bleibt erhalten, auch wenn automatische Wiederverwendung ausgeschaltet ist. |
| Bewusst eingeschaltete SVG-Wiederverwendung | `saved_svg_reuse`: ausdrücklich zusätzlicher Suchstart, kein Zwei-Eingaben-Nachweis |
| Beschreibung enthält ausdrücklich SVG-Bauteilaufträge | `svg_components`: separate unterstützte Montage mit zusätzlichen SVG-Ressourcen |
| `--execution-mode standard` / `semantic_only=False` | Ausdrücklicher historischer Kompatibilitätsmodus mit zusätzlichen Daten; ausserhalb des automatischen Zwei-Eingaben-Vertrags |

Die GUI speichert `conversion_inputs` im Auftrag. Frische Uploads starten mit
ausgeschalteter Wiederverwendung. Eine ausdrückliche Vorlagenauswahl aktiviert
sie sichtbar. Auch automatische Seed-Fortsetzungen behalten diese Entscheidung:
ohne zusätzliche SVG-Eingabe starten sie erneut aus Bild und Beschreibung.
Der beste beobachtete Entwurf bleibt als Ausgabe erhalten, ohne deshalb wieder
unbemerkt zur Eingabe der nächsten Suche zu werden.

CLI-Läufe protokollieren den Vertrag in `reports/runs/<run-id>/run.json`:
`input_contract.mode`, `prior_solutions_allowed` und `legacy_quality_passes`.
Im automatischen Modus lauten sie `image_description`, `false`, `0`.
Quell- und Beschreibungsbezüge bleiben in der vorhandenen Laufarchivierung;
die GUI sichert zusätzlich den tatsächlich übergebenen Text mit SHA-256.
Dies ist eine Dokumentation der Eingaben und Suchpolitik, kein vollständiger
Betriebssystem-Dateizugriffstrace aller Python- und Schriftbibliotheken.

Allgemeine Algorithmen, Formmodelle, Fonts, Renderer, numerische Suchbudgets und
Seeds bleiben erlaubte Software-/Konfigurationsressourcen. Speicher innerhalb
eines aktuellen Bildversuchs darf dessen eigene neu berechnete Kandidaten
behalten. Gespeicherte bildgebundene Lösungen aus früheren Versuchen sind
dagegen keine automatische Wissensquelle. Die Optionen `--primitive-memory`
und `--form-memory` dienen nur dem ausdrücklichen Kompatibilitätsmodus;
die CLI-Hilfe stellt das klar.

## Gezielte Verifikation

Maschinenlesbarer Beleg: [verification.json](../artifacts/test-evidence/kons02-2026-12-30/verification.json).
Reproduzierbare Auswahl: [run_targeted_rest.py](../artifacts/test-evidence/kons02-2026-12-30/run_targeted_rest.py).

- **12 neue Fälle bestanden**, mit `run_tests_new.bat`.
- **67 bestehende Fälle bestanden**, gezielte Restauswahl mit dem vorhandenen
  manuellen Runner. Status ausdrücklich `selected_passed`, Scope
  `targeted_existing_regressions`; keine vollständige Restabnahme.
- Gleicher Fingerprint vor und nach beiden Prüfungen; die geprüften Änderungen
  in 19 Quell-/Test-/Konfigurations-/Frontenddateien sind per SHA-256 an den
  übernommenen Arbeitsstand gebunden.

Die neue Auswahl prüft unter anderem:

1. Strenge Konfiguration schliesst frühere Speicher und stellt den umgebenden
   Kontext anschliessend wieder her.
2. Der öffentliche API-Standard bleibt auch in einem zuvor konfigurierten
   Kompatibilitätskontext strikt.
3. Familienparameter und Vorlagensuche werden bei bekannter und neutraler
   Kennung nicht konsultiert.
4. Population, Sperrordner und über Umgebungsvariablen erreichbare Journale
   liefern keine Ausgangswerte an die automatische Suche.
5. Verunreinigte Prozessübergaben bringen keine alten Raster/Kandidaten ein.
6. GUI-Standard und ausdrückliche Vorlage erhalten verschiedene Eingabemodi;
   die Vorlage bleibt auswählbar.
7. Eine fremde SQLite-Datei und vorhandene Vorschau ersetzen keinen kalten Start.
8. Ein echter CLI-Vergleich erzeugt aus identischen synthetischen Pixeln und
   identischem Text unter `AC0811_L` und `unseen_picture` bytegleiche SVGs.
   Einer der Aufrufe verwendet den isolierten Produktionsworker. Ungültige
   gespeicherte SVGs und eine beschädigte Formhistorie werden nicht übernommen.
   Der isolierte Testbestand enthält weder Bildarchive noch Regressionsmetadaten.

Die bestehenden 67 Fälle betreffen CLI-Argumente, Suchportfolio, Seed-Fortsetzung,
bewusst gewählte Populationsfortsetzung sowie Vorlagenauswahl und -erhalt.
Der alte Wiederverwendungstest fordert seine zusätzliche SVG-Eingabe jetzt
ausdrücklich an; die ursprünglichen Assertions gegen Verschlechterungen bleiben.
Ein anderer bestehender Test prüft den nun kalten Standard.

Vorhandene 38 CLI- und 24 Wiederverwendungsbelege wurden zur Abgrenzung der
Prüfung herangezogen. Es wurden keine zusätzlichen Benchmarks, Plan-B- oder
Archivkampagnen und kein neuer Gesamtlauf gestartet. Die zwölf neuen Fälle
stehen allein in `tools/manual_test_plan.json` unter `new`; alle bestehenden,
auch angepassten Fälle bleiben `rest`.

Im gemeinsamen Arbeitsverzeichnis lief bereits ein anderer Restlauf. Er wurde
nicht beendet, bereinigt oder als Beleg für diese Änderungen verwendet. Die
gezielte Prüfung nutzte deshalb eine separate Quell-/Testkopie von rund 16 MB,
ohne neue Git-Kopie, Aufgabenbranch oder kopiertes Bildarchiv. Je Test galt
weiterhin die Grenze von fünf Minuten inklusive Setup und Teardown.

Die zunächst gefundenen Import-/Familienabhängigkeiten wurden korrigiert.
Der alte Test mit impliziter SVG-Wiederverwendung wurde auf ausdrückliche
Auswahl umgestellt. Nur die dazugehörigen Fehler in der isolierten Anzeige
wurden bei freier Testsperre entfernt; neue Pässe stammen ausschliesslich aus
wirklicher Nachprüfung. Die gemeinsame Fehleranzeige blieb unangetastet.

## Reichweite

Die Prüfung belegt die geschlossenen Zugriffswege und einen echten kalten
CLI-/Worker-Durchlauf. Sie ist keine Abnahme aller Formfamilien, keine neue
Katalogquote und kein Beweis vollständigen Freitextverständnisses. Die in
KONS-01 offenen fachlichen Qualitätskriterien bleiben offen. Historische
ID-basierte Helfer und der ausdrückliche Kompatibilitätsmodus existieren weiter;
sie sind keine zulässige Grundlage für automatische Zwei-Eingaben-Erfolge.

Änderungen werden ausschliesslich auf `test` committed. `main` bleibt unverändert.
