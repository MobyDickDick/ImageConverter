# Gezielte Testzuordnung, Stand 2. Januar 2027

Der erste Ansatz war zu breit: Ganze geänderte Python-Dateien markierten alle
ihre Symbole. Transitive Verbraucher zentraler Hilfsfunktionen führten deshalb
zu mehreren Tausend Bildmodellprüfungen. Die Freigabe dieser großen Liste war
nicht angemessen. Der Lauf wurde auf Benutzerhinweis beendet; seine 797 grünen
Einzelfälle sind ausdrücklich keine abgeschlossene Restabnahme.

Die pauschale Freigabemöglichkeit wurde entfernt. Mehr als 25 Module bleiben
gesperrt. Es gibt keinen automatischen Gesamtlauf.

## Tatsächliche Änderungen

- **Pfeilformulierung:** eine zusätzliche Normalisierungsregel. Sprach-/Negations-
  und Seitenbindungsverträge sowie gezielter Pfeil-Dispatch und Raster-Fit;
  keine Neukonvertierung aller anderen Symbole.
- **Speicherbudgets:** höhere Konstanten und dynamische Fehlermeldungen.
  Quotenentscheidungen, Ergebnisschutz, GUI-Speicherbereich und Rückgewinnung
  temporären Speichers werden direkt geprüft.
- **Suchjournal:** ein zusätzlich priorisiertes Registrierungsereignis.
  Journal-, Konsolen- und Portfolioverträge; unveränderte Bildmodelle werden
  deshalb nicht erneut angepasst.
- **GUI-Bereinigung:** neuer POST-Endpunkt und Methode. Reale HTTP-Prüfungen
  für Erfolg und alle aktiven Spuren, Routensicherheit, Schutz von Ergebnissen
  sowie der echte Browsercode mit DOM-/HTTP-Stubs und den HTML-Elementen.
- **Eingabedaten:** Struktur der konkret geänderten SVGs, gezielte Entfernungen
  und Konsistenz der geänderten XML-Overrides. Dies behauptet keine fachliche
  Bildqualitätsabnahme der manuell bearbeiteten Vorlagen.
- **Testinfrastruktur:** eigene Vertrags- und Worker-Integrationstests für
  Definitionen, Konstanten, Git-/Hashbasis, Selektoren, Fixtures/Helfer/Setup,
  Ressourcenreferenzen und Stufengate.

## Genauigkeit und Schutz vor veralteten Zuordnungen

Die automatische Zuordnung vergleicht die tatsächlich geänderten Funktionen,
Methoden und Konstanten per AST. Unveränderte Definitionen derselben Datei sind
keine Änderungswurzeln. Reine Kommentare und Docstrings erweitern den Umfang
nicht. Die erfolgreiche Hashbasis speichert dafür auch Definitionssignaturen.
Ohne rekonstruierbare Definitionsbasis bleibt die Auswahl konservativ.

`rest_contracts` im Testplan benennt konkrete API-kompatible Änderungen und ihre
Vertrags-/Integrationstests als einzelne Funktionsselektoren. Jede geänderte
Definition muss mindestens einen zugeordneten Test erreichen. Die vollständigen
Vorher-/Nachher-Signaturen müssen passen; zusätzliche Änderungen, nicht passende
Tests oder unbedeckte Definitionen sperren die Auswahl. Datenverträge sind an die
konkreten Dateiinhalte einschließlich gezielter Löschungen gebunden.

Unabhängig geänderte Fixtures, Helfer und andere Quellen behalten ihre automatische
direkte/transitive Zuordnung. Parametrisierte Varianten gewählter Funktionen
bleiben enthalten. Importe führen geschützte CLI-Einstiege nicht aus; echte
Skriptaufrufe behalten ihre CLI-Abhängigkeiten. JavaScript-/HTML-Verweise werden
bis zum tatsächlichen Python-Testwrapper verfolgt.

`run_tests.bat plan --base-ref HEAD` zeigt die endgültigen Include-Selektoren.
Danach laufen `run_tests_new.bat` und bei Grün `run_tests_rest.bat --base-ref HEAD`.
Nur neu angelegte Tests stehen in `new`, bestehende und angepasste in `rest`.
Die begründeten Ausschlüsse und fünf Minuten je Test bleiben unverändert.
Windows-Abbruchprüfungen wurden nach belegtem Sandbox-Fehler außerhalb der Sandbox
ausgeführt. Unterbrochene und reine Fehlernachprüfungen verschieben keine grüne Basis.
