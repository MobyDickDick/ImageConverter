# GitHub-Testkorrekturen nach Push von 944e6934c

## Remote-Stand

`944e6934c09fe99ba059dc7bedad5caedf791c55` wurde auf `MobyDickDick/ImageConverter:test` gepusht und anschließend über PR 2165 als Branchspitze bestätigt. `[skip ci]` blieb erhalten. Für diesen Commit lieferte GitHub keine neuen Pull-Request-Workflow-Läufe und keine Commit-Statusmeldungen. Die vorhandenen roten Jobs gehören zum älteren Stand `667f42825`; ihre roten Anzeigen sind kein neuer Testbefund dieses Pushs.

## Korrigierte Ursachen

- **Shared Search:** Der gespeicherte Fehlerbeleg enthält 239 Render-Detailereignisse bei 2.603 tatsächlich gezählten Renderaufrufen. Das begrenzte Journal hatte Details ausgelassen; der Prüfer verlangte trotzdem Gleichheit. Der Schreiber bilanziert ausgelassene Renderereignisse jetzt ausdrücklich im Abschluss. Der Prüfer verlangt weiterhin eine exakte Bilanz, eindeutige aufsteigende Rendernummern, den vollständigen Seed und die unveränderte Budgetgrenze. Eine manipulierte Gesamtzahl muss scheitern. Die Speichergrenze wurde nicht erhöht.
- **Component Value:** Die Eingabevorbereitung las entfernte historische `report.json`-Dateien und scheiterte vor der ersten Konvertierung. Nur die drei tatsächlich benötigten JPEG-Eingaben und ihre Beschreibungen wurden bytegleich aus `d79e780b8^` gesichert. Ihr kompaktes Manifest nennt Git-Revision, ursprünglichen Pfad, Berichtshash und Bildhash. Die Vorbereitung prüft den Bildhash vor dem Kopieren. Es werden keine historischen Ausgaben wiederhergestellt und keine neuen Benchmarks gestartet.
- **Nummerierte Überdeckungsgruppen:** Die vorhandene Formulierung „1 Überdeckungsgruppe sowie 1 einzelne Form“ wird jetzt in eine konkrete Gruppen- und Einzelobjektprüfung übersetzt. Eine falsche Gruppenzahl bleibt abgewiesen.
- **Exportausschnitt:** Ein expliziter Ausschnitt exakt auf den intrinsischen Bildrand ist redundant und darf die Überdeckungsprüfung nicht blockieren. Die Prüfung normalisiert ausschließlich diesen vorhandenen Sonderfall. Kleinere Ausschnitte, ungelöste CSS-Regeln, Masken und Filter bleiben abgewiesen; CSS wird vor der Entscheidung ausgewertet.

## Prüfung und Grenzen

Sechs neue Regressionen sind grün. Die 52 ausgewählten Bestandsfälle zu Journalen, Eingaben und nativer Gruppierung sind ebenfalls grün. Nach der abschließenden CSS-Absicherung sind auch die sechs gezielt nachgeprüften bestehenden Varianten grün. Insgesamt: sechs neue und 58 bestehende bestandene Fälle. Die 52 bereits grünen Fälle wurden nicht wiederholt.

Die automatische Zuordnung war mit 351 Modulen gesperrt. Es wurde kein Gesamtlauf als Ersatz gestartet. Die gezielte Restauswahl enthält einzelne bestehende Testfunktionen einschließlich ihrer parametrisierten Varianten. Die neuen Fälle stehen allein in Stufe `new`; die alte Auswahl wurde ersetzt. Quellen und Eingaben wurden für die Ausführung eingefroren, damit parallele Änderungen an Vorlagen und Bildern den Nachweis nicht verfälschen.

Die vollständige Einzelkonvertierung prüft native Objekte, unabhängig gemessene Qualität und fehlenden Zugriff auf Referenzvektoren. Ihr eigenes Integrationsbudget beträgt 15 Sekunden, bei 30 Sekunden äußerer Prozessgrenze. Das ist keine Abnahme der vorhandenen Fünf-Sekunden-CI-Kohorten. Die ursprünglich ebenfalls untersuchten Fünf-Sekunden-Einzelfälle waren auf diesem Windows-System nicht zuverlässig erfolgreich: Die gesicherte Zeitspur zeigt etwa 3,2 Sekunden bis zum eigentlichen Konvertierungsbeginn, überwiegend Runtime-Import. Ein einmal bestandener abgeschnittener Fall rechtfertigt deshalb keine allgemeine Laufzeitzusage. Die vorhandenen CI-Grenzen wurden nicht geändert; die frühen Fehlbelege bleiben gesichert.

Lokale Rohbelege liegen in `.tmp/ci-green-review/`: GitHub-Ursachen, frühere Fehlversuche, Windows-Zeitspur, endgültige New-/Rest-Ergebnisse, Funktionsauswahl und Hashvergleich. Sie werden nicht eingecheckt. Eine vollständige erfolgreiche Testbasis wird aus dieser gezielten Auswahl nicht abgeleitet.

## Noch offen – keine Gesamtfreigabe

| Befund | Stand und nächste gezielte Prüfung |
| --- | --- |
| `fused_05` | Erreicht im bisherigen Einzelbeleg die unveränderte Fünf-Sekunden-Grenze. Einen schnelleren, unabhängig akzeptierten Export nachweisen; keine Budgets lockern. |
| `visibility_02`, `visibility_05`, `reference_02`, `reference_05` | Die historischen CLI-Ausgaben fehlen. Die Kombination aus Enthaltensein, partieller Überdeckung und ausdrücklich benannter Tiefe getrennt prüfen. Kein gesamtes Szenenpaket neu erzeugen. |
| Fallback `probe_00` | Der gespeicherte Datensatz meldet einen Pixelpass, hat aber Status `draft`. Der historische Prüfer verlangt ein Zertifikat mit Status `validated`. Eine Gesamtfreigabe darf daraus nicht abgeleitet werden. Die Unterscheidung zwischen Pixelpass und freigegebener Beschreibung erhalten. |
| Fünf-Sekunden-Aufträge auf Windows | Runtime-Import verbraucht einen wesentlichen Teil der Frist. Die Zeitspur ist gesichert; die Ursache ist mit den obigen funktionalen Korrekturen nicht erledigt. |
| Remote-Abnahme | Kein korrigierter Job auf dem neuen Stand wurde erneut ausgeführt. Ein Rerun eines alten Jobs würde wiederum den alten Commit prüfen und wäre kein Nachweis für die Korrektur. |

Die später abgeschlossene rote Matrix-Partition 7/8 enthält dieselben fünf Dreiecks-/Beschriftungsfehler wie der allgemeine Regressionsjob. Sie sind bereits im vorherigen Commit `49e7481aa` korrigiert und lokal geprüft; dafür wurde keine weitere Matrix gestartet. Auch die früheren Archivprofil-, Import-, Formhistorien- und Baseline-Ursachen bleiben durch den [vorherigen Prüfbericht](github_checks_test_2027-01-01.md) dokumentiert. Die [Windows-Katalogkorrektur](windows_catalog_background_tests_2027-01-01.md) ist im gepushten Commit enthalten.

Der abschließende Hashvergleich bestätigt die identischen geprüften Produkt-, Test- und Eingabedateien. Die gezielte Auswahl schreibt keine Gesamt-Testbasis fort. Bei freier Testsperre gab es im Arbeitsverzeichnis keine zugehörigen Fehlereinträge zu entfernen; der unbehobene Windows-Fünf-Sekunden-Befund wurde nicht als bestanden markiert.

## Nachtrag: offene Einzelfehler gezielt korrigiert

Die fünf oben genannten Konvertierungsfälle bestehen jetzt einzeln mit dem ursprünglichen Fünf-Sekunden-Budget. Kaltstart, benannte Enthaltenseins-/Tiefenbeziehungen und die Fallback-Zustandsauswertung sind korrigiert. 29 neue und 72 bestehende Fälle sind grün; acht gespeicherte Fallback-Datensätze wurden unabhängig nachgeprüft. Details und Grenzen stehen im [Folgebericht](offene_ci_fehler_2027-01-01.md). Die Remote-Abnahme bleibt ausstehend; es wurde kein Gesamtlauf gestartet.
