# Gegenprüfung der leeren neuen Stufe und ihrer Fehlersperren

Branch `codex/review-empty-stage-failure-gates`, uncommittet.
Keine Tests, Konvertierungen, Mutationstests oder pytest-Sammlung gestartet.
Keine weitere Produktionscodeänderung aus dieser Durchsicht.

## Begrenzung des Sonderfalls

Ein leerer Lauf wird nur dann zunächst als erfolgreiche Stufe behandelt, wenn
alle Bedingungen erfüllt sind: Stufe `new`, explizit leere neue Auswahl,
keine ausgewählten Module und keine Testergebnisse. Die allgemeine Funktion
`stage_status` wurde nicht geändert. Normale erfolgreiche Testläufe bleiben
selbstverständlich ebenfalls erfolgreich; der Sonderfall betrifft nur Läufe
mit null Testergebnissen.

Danach gilt weiterhin der gemeinsame Abschluss: Ein anderer Quellfingerprint
setzt den Status auf `failed`; Protokoll-/Historienfehler setzen ihn ebenfalls
auf `failed`. Erst anschliessend werden Abschluss- und Freigabebericht
veröffentlicht. Ein vorher aufgetretener manueller Abbruch bleibt `interrupted`.

## Bewertung der vier bestehenden Gegenfälle

| Fall | Richtige Erwartung |
| --- | --- |
| Bewusst leere neue Stufe, unverändert | Exit 0, Stufe passed, leere Ergebnisse/Counts, keine Testworker, Freigabe für denselben Quellstand. |
| Leere Reststufe nach gültigem New-Gate | Exit 3, incomplete, kein grünes New-Gate aus dem Restbericht. |
| Ausgewähltes neues Modul ohne Ergebnisse | Exit 3, incomplete; ein leeres Ergebnis darf nicht mit einer leeren Auswahl verwechselt werden. |
| Leere neue Stufe mit verändertem Quellstand | Exit 1, failed, ein source_state-Fehler und keine Freigabe. |

Die Tests prüfen Status und tatsächlichen Rückgabecode, leere Ergebnislisten,
Worker-Aufrufe und `green_gate`. Sie stufen keine Testfälle fälschlich als
bestanden ein. Die Erwartungen passen zum Codepfad.

Der leere-Rest-Gegenfall enthält absichtlich ein gültiges vorgelagertes Gate:
Ohne dieses würde er bereits mit Exit 2 abbrechen und die Ergebnisbewertung
überhaupt nicht prüfen. Der Modul-ohne-Ergebnisse-Fall hat absichtlich eine
nicht leere Auswahl und einen wirkungslosen Worker-Spy. Das trennt seine
Ursache vom erlaubten Null-Test-Sonderfall.

## Ergänzte Absicherung der abschliessenden Berichtsschritte

Die vier Fälle allein prüfen noch keine Schreibfehler beim Publizieren des
Abschlusses. Zwei neue Fälle in der bestehenden Runner-Testdatei erzwingen
gezielt einen Fehler bei `summary.json` bzw. beim finalen `latest-new.json`.
Der zu Laufbeginn bereits veröffentlichte Bericht muss dann `running` bleiben,
`green_gate` muss false liefern und ein direkt anschliessender Rest-Aufruf
muss mit Exit 2 vor jedem Testworker stoppen.

Es werden keine echten Berechtigungen verändert oder Testprozesse gestartet:
Nur der JSON-Schreibaufruf ist ersetzt, Ausgaben bleiben im pytest-Testverzeichnis,
`run_file` würde bei jedem unerwarteten Aufruf fehlschlagen.

Die Aussage zu diesen Berichtfehlern setzt den zuvor erfolgreich geschriebenen
Laufbeginn-Bericht voraus, wie im getesteten Ablauf. Die Tests beweisen keine
vollständige Absicherung jedes denkbaren Dateisystemfehlers, insbesondere nicht
eines Fehlers schon vor dem Schreiben des Laufbeginns bei vorhandenem altem Gate.

## Prüfstand

Syntaxprüfung der bearbeiteten Testdatei und des Runners sowie
`git diff --check` sind sauber. Keine Anwendungsmodule zur Prüfung importiert.
Nur die neu hinzugefügte parametrisierte Testfunktion steht in Stufe `new`;
die vier vorhandenen Gegenfälle und der ursprünglich fehlgeschlagene Test
gehören zu `rest`. Testhistorie, Benutzerprozesse und Artefakte sind unverändert.
Die statisch nachvollzogene Fehlererkennung ist noch nicht durch Ausführung
bestätigt.
