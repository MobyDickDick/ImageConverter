# AC0849_L: Auswahl der beschrifteten Vorlage

Untersucht wurde ausschliesslich vorhandenes Material. Keine Tests,
Konvertierungen oder neuen Renderings wurden gestartet.

## Befund

Lauf `artifacts/gui/1d5ebabb33ab4e84a66551948561108d`, gestartet am
13.12.2026 um 20:59:58 Europe/Zurich. `attempts.jsonl` enthält 252 Kandidaten.
206 besitzen einen besseren protokollierten Auswahlrang als Versuch 1;
217 einen geringeren Pixelfehler. Alle enthalten `rH`.

| Versuch (Zeile) | Normalisierter Pixelfehler | Auswahlscore |
| --- | ---: | ---: |
| 1 | 0.0162265790 | 0.0867881186 |
| 221 | 0.0029846572 | 0.0312235039 |
| 248 | 0.0029476937 | 0.0350784760 |

Das `sample_report` in `job.json` verzeichnet Versuch 221 als photometrisch
verbessertes Zwischenergebnis. Das endgültige Ergebnis ist dagegen die
Startvorlage (`retained_start=true`, `result_rejection=known_geometry`).

Alle 252 Kandidaten scheitern an der alten, im Auftrag gespeicherten
Symmetriebeschreibung: `uncompiled_relations:symmetry`. Auch mit der bereits
korrigierten Katalogbeschreibung besteht keiner die Prüfung der kompilierten
Geometrie: 136 ergeben `broken_relations`, 116 `missing_related_objects`.
Eine schräge statt horizontale Linie kann beispielsweise die Zuordnung der
vorgeschriebenen horizontalen Linie verhindern. Die Startvorlage hat ebenfalls
einen ungenauen Anschluss: x1=27.937389, Kreisrand cx+r=27.96926.

Die besseren Zahlen belegen daher keine vollständig gültige bessere Lösung.
Die vorhandenen Kandidaten wurden nicht nachträglich als bestanden markiert.

## Korrektur

- Einfache native Textobjekte einschliesslich gleich positionierter Tspans
  können jetzt für Geometriekorrektur-Vorschläge importiert werden. Zeichenfolge,
  Position, Breite, Höhe und Farbe gehen in den Vorschlag ein. Komplexe
  Textanordnungen bleiben im nativen Suchpfad; fremde Beschriftungen werden
  nicht dem verlangten Text zugeordnet.
- Der Korrekturschritt liegt auf einem eigenen lokalen Suchplatz und wird
  nicht mehr durch den Schriftartenwechsel übersprungen.
- Vorlagen-Checkpoints prüfen jetzt auch die kompilierten Beziehungen.
  Ein niedrigerer Pixelfehler allein ersetzt kein geometrisch gültiges Ergebnis.

Ein bestehender Auftrag behält seine gespeicherte Benutzerbeschreibung.
Für eine erneute Beurteilung muss die widersprüchliche globale Symmetrieangabe
dort entfernt bzw. die korrigierte Katalogbeschreibung übernommen werden.
Die Änderungen überschreiben keine Benutzerbeschreibungen und verändern
keine alten Versuche oder Ergebnisse.

## Ausstehend

Regressionstests für Textimport, Geometriekorrektur bei variierender Textgrösse,
Ablehnung nicht unterstützter Textanordnungen und die echte AC0849_L-Vorlage
sind vorbereitet. Manuell zuerst `run_tests_new.bat`, danach bei Grün
`run_tests_rest.bat`; anschliessend die Konvertierung visuell prüfen.
