# Fehlerbereinigung: paired-line-panel / scoped symmetry

Untersucht wurde ausschliesslich das vorhandene Protokoll
`.tmp/manual-tests/20261212-155146-4037bb8e/new/tests/test_paired_line_panel_runtime/1/pytest.log`.
Es schliesst mit zwei fehlgeschlagenen und elf bestandenen Prüfungen. Betroffen:
`test_gui_cli_upload_with_user_description_passes_saved_result_check`, Seeds 273
und 1947. Beide neutral benannten Uploads scheitern mit Exitcode 1.

## Ursache

Das spezielle geometrische Modell wird gefunden, seine vollständige Abnahme
scheitert aber an `primitive_relation:description_scene:uncompiled_relations:symmetry`.
Die anschliessende allgemeine Registrierung verwirft aus demselben Grund alle
neun Starts ohne verwertbaren Kandidaten. Das ist keine Zeitbudgetüberschreitung.
Die direkten Fitter-Prüfungen konnten bestehen, weil sie nicht denselben
vollständigen Beschreibungsvertrag wie die CLI-Abnahme durchlaufen.

Die Originalbeschreibung nennt zwei schräge Linien, welche bezüglich der
horizontalen Mittellinie symmetrisch sind. Diese Aussage meint das Linienpaar;
sie darf keine zusätzliche Symmetrieanforderung für alle übrigen Objekte oder
die zwei kurzen rechten Striche erzeugen. Der bestehende Fitter konstruiert die
beiden schrägen Polylinien bereits durch explizite Spiegelung. Bisher fehlte die
Übersetzung dieser Gruppenangabe in die gemeinsame Geometrieprüfung.

## Änderung

Eine begrenzte allgemeine Sprachregel bindet die Angabe an genau zwei schräge
native Linien. Die bestehende unabhängige Symmetrieprüfung kontrolliert deren
Punkte, Lage, Länge und Strichgeometrie. Waagerechte/senkrechte Striche gehören
nicht zur Auswahl. Eine fehlende, falsch orientierte oder nicht gespiegelte
Linie bleibt ein Fehler. SVG-Kennzeichnungen und Dateinamen dienen nicht als
Freigabenachweis. Text und Offsets der ursprünglichen Aussage bleiben erhalten.

Diese Gruppenachse ist zunächst ein Prüfvertrag für vorhandene native Modelle;
sie hat noch keine generische Parameterprojektion. Die Auswahl des allgemeinen
kontinuierlichen Suchwegs berücksichtigt deshalb nur tatsächlich projizierbare
Achsen. Der native Fitter bleibt für diesen Fall erreichbar. Pixel-, Farb-,
Inventar-, Renderer- und finale Exportprüfungen werden nicht abgeschwächt.

## Ausstehende Prüfungen

Keine Tests, Testkonvertierungen, Benchmarks oder CI gestartet. Python-Syntax,
Testplan und Änderungen wurden nur statisch geprüft. Änderungen bleiben
uncommittet auf `codex/fix-paired-panel-symmetry-contract`.

Unter `new` vorbereitet: gültiges schräges Spiegelpaar bei bewusst verschiedenen
kurzen Strichen, beschädigte/fehlorientierte Linie, unveränderte native
Modellauswahl und tatsächliche Fitter-Ausgabe mit vollständigem Sprachvertrag.
Die vorhandenen End-to-End-Tests mit Seeds 273/1947 bleiben unverändert enthalten.

Zuerst `run_tests.bat new`, bei Grün `run_tests.bat rest`. Je Test fünf Minuten
inklusive Setup/Teardown; blockierte Prüfungen protokollieren und übrige fortsetzen.
Keine zusätzlichen Archiv-/Plan-B-Läufe anhängen. Ein grüner echter CLI-Lauf wird
mit dieser vorbereiteten Korrektur noch nicht behauptet.
