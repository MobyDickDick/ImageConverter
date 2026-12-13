# Unvollständige Starts ergänzen und Ergebnis unabhängig von Vorlagen vergleichen

Branch: `codex/ac0922-complete-result-diff`. Alle Änderungen uncommittet.

## Gesicherte Ursache

Auftrag `d8700b4cc8374c8d8540715f68657d32`, `AC0922_L.jpg`, Profil
`thorough`, Seed `3557662160336341524`, GUI-Dauer 244.9 Sekunden.
Die Beschreibung lautet: `Kreisförmige Kelle mit Griff gegen links. Im Kreis
ist "Q" geschrieben.` Das gemeinsame Beschreibungsinventar enthält Kreis,
Linie und Text. Der gespeicherte Entwurf enthält dagegen nur den Kreis;
die Endprüfung meldet `wrong_described_labels`, keine Qualitätsfreigabe.

`geometric-draft.json` belegt `time_limit`, 109 Bewertungen, 45 verschiedene
Geometrien, 8250 Ablehnungen wegen `template_topology` und 22979 SVG-Duplikate.
Die Elementbewertungen für Kreis, Linie und Text bleiben jeweils null.
Ein früherer unvollständiger SVG-Start wurde von der Vorlagenprüfung als
unveränderliches Teileinventar behandelt. Deren Forderung nach gleicher
Teilezahl blockierte auch vollständige Konstruktionen vor dem Rendern.
Die Suche hat also ihr Budget verbraucht, ohne diesen Strukturwechsel
wirksam prüfen zu können. Eine Budgeterhöhung behebt diese Ursache nicht.

## Allgemeine Änderung

Die Topologieprüfung verlangt weiterhin eine eindeutige Zuordnung jedes
vorhandenen Teils samt bisherigen Kontakten, Endpunktrollen und
Parallelbeziehungen. Sie erlaubt jetzt zusätzliche Teile. Welche neuen
Teile zulässig sind, bestimmen weiterhin die Beschreibungsinventarprüfungen
an den jeweiligen Aufrufstellen. Vorhandene Teile entfernen oder einen
Kontakt abbrechen wird dadurch nicht erlaubt. Die Regel verwendet keine
Dateinamen, Bild-IDs, Zeichen oder bildabhängigen Koordinaten.

Der bestehende Szenencompiler versteht zusätzlich `Im Kreis ist "…"
geschrieben` und die Richtungsform `Griff gegen …`. Er erzeugt dafür die
bereits implementierten Beziehungen `inside` und `attached`, statt die
allgemeine Suche auf ein Inventar ohne Beziehungen zurückfallen zu lassen.
Die vorbereiteten Fälle variieren Label und alle vier Griffrichtungen.

## Ergebnis-Diff

Zusätzlicher Knopf `Ergebnis prüfen · Diff anzeigen`, unabhängig von
`Vorlage prüfen · Diff anzeigen`. Nach Ende der Konvertierung wird dieselbe
SVG ausgewählt, die über die bestehende Exportauswahl angeboten wird,
einschliesslich manuell speicherbarer Entwürfe. Ohne verfügbares Ergebnis
bleibt der Knopf deaktiviert; die API meldet einen verständlichen Fehler.
Laufende Konvertierungen müssen wie bei der bisherigen Vorlagenprüfung
zuerst beendet werden.

Beide Vergleiche nutzen die vorhandenen Renderer, Qualitätswerte und
Differenzbilder. Ergebnisbilder werden unter `result-review`, Vorlagenbilder
unter `template-review` abgelegt. Bericht und Abbildung benennen das gewählte
Vergleichsobjekt. Wechsel von Auftrag, Beschreibung oder Ergebnisrevision
blendet einen veralteten Vergleich aus. Unbekannte Vergleichsarten werden
an POST- und Bild-API abgewiesen. Die Prüfung verändert die SVG nicht und
erteilt keine automatische manuelle Zustimmung.

## Offene Abnahme

Nur `tests/test_partial_start_completion.py` und
`tests/test_result_review_without_template.py` stehen in Stufe `new`.
Frühere neue Fälle sind für diesen Auftrag `rest`. Vorbereitet sind
Teileergänzung, Schutz vorhandener Kontakte, gemeinsame Beschreibungs-
beziehungen, Ergebnisprüfung ohne Vorlage und fehlende/ungültige Auswahl.

Keine Tests, Testkonvertierungen, Renderer, Benchmarks oder CI ausgeführt.
Python und JSON statisch gelesen, Diff auf Leerraumfehler geprüft.
Ausstehend: Benutzer startet `run_tests_new.bat`, bei Grün
`run_tests_rest.bat`, danach Webserver neu starten, Ergebnis-Diff ohne
Vorlage prüfen und den echten Konvertierungslauf neu beurteilen.
Ein erfolgreicher Neuaufbau von AC0922 ist noch nicht nachgewiesen.
