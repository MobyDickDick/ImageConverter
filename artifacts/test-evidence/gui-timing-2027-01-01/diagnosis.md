# GUI-Auftrag mit praktisch fertiger Vorlage

## Auftrag und Nachweis

Bild, Bildbeschreibung und SVG entsprechen unverändert `tests/fixtures/open_description_medium_template` (Benutzereingaben des früheren AC0532_M_sia-Auftrags). Für die GUI wurde ein neutraler Uploadname verwendet, damit die Katalog-Bildbeschreibung nicht überschrieben wird. Beide vollständigen Aufträge verwenden Normalprofil (maximal 120 Sekunden), Seed 101 und eine ausdrücklich geladene Vorlage. Upload, Vorlagenanhang und Start erfolgen über die tatsächlichen HTTP-Routen; die regulären GUI-Unterprozesse und Ergebnisprüfungen bleiben aktiv. Keine Stapelkonvertierung und kein Gesamttest.

`run_profiled_gui.py` misst die normalen GUI-Funktionen ohne Änderung ihres Verhaltens. Verschachtelte Messzeiten sind inklusive und dürfen nicht addiert werden. Die gemessene Gesamtzeit reicht bis nach dem Abschluss des Worker-Threads; die in der Oberfläche gespeicherte `elapsed`-Zeit endet vorher. Server-Kaltstart und Upload/Anhängen werden separat aufgezeichnet und gehören nicht zur Suchzeit.

## Ursache

Die GUI übergab das gesamte Verzeichnis `artifacts/gui` als aktiven Ausgabeordner an den Suchprozess und seine Speicherüberwachung. Jeder Kapazitätscheck inventarisierte damit alle alten GUI-Aufträge. Auch das Protokollieren/Publizieren neuer Versuche führt solche Checks aus. Eine separate Messung im vorhandenen Bestand ergab rund 3,6 Sekunden für die GUI-Inventur und 11 Sekunden für die Projekt-Inventur. Häufige Checks verbrauchten so Suchbudget und Zeit vor/nach der Suche.

Die Korrektur übergibt den aktiven Auftragsordner an Konvertierungsprozess und Überwachung und prüft Startvorlagen ebenfalls dort. Die vorhandene globale Projektprüfung bleibt erhalten: Andere Aufträge zählen weiterhin zur gemeinsamen Speicherobergrenze. Das Speichern allgemeiner Auftragsmetadaten bleibt unverändert, um den Kaltstart mit vielen alten Aufträgen nicht zu verlangsamen. Eine zunächst erprobte Änderung an dieser Stelle wurde verworfen und gehört nicht zum endgültigen Produktdiff.

## Prüfung

Zwei neue Regressionen prüfen den tatsächlichen Inventurumfang bei Startvorlagen und die identische Speicherzuordnung von Unterprozess und Überwachung. Neun vorhandene Fälle wurden gezielt geprüft, darunter vollständige GUI-Konvertierung, Vorlagen-/Historienwiederverwendung und Speichergrenzen. Nach Eingrenzung des Diffs wurden die beiden neuen Regressionen sowie die vorhandene GUI-Konvertierung und die gemeinsame Speichergrenze nochmals grün geprüft. Die automatische Auswahl war mit 329 Modulen gesperrt; die ausdrücklich eingegrenzte Auswahl lief über den vorhandenen Teststarter. Eine vollständige Testbasis wurde nicht fortgeschrieben.

Die offene Kontaktangabe bleibt eine ungeprüfte Aussage. Ein besserer Pixelvergleich ist keine semantische Gesamtfreigabe.

## Vollständiger Vergleich

| Messwert | Vorher | Korrigiert |
| --- | ---: | ---: |
| GUI-Auftragsdauer | 145,5 s | 144,4 s |
| Worker-Thread inklusive nachträglicher Journal-Komprimierung | 154,1 s | 153,0 s |
| Startvorlagen vorbereiten | 6,688 s | 1,187 s |
| Ergebnis übernehmen (`collect_sample_result`) | 1,031 s | 1,016 s |
| Beobachtungen prüfen/sichern (zwei Aufrufe zusammen) | 7,844 s | 10,016 s |
| Pixelbewertungen laut Suchbericht | 42 | 95 |
| Über GUI abrufbare unterschiedliche Versuche | 66 | 333 |
| Normalisierter Pixelfehler des Suchergebnisses | 0,002900184 | 0,002287377 |

Beide Aufträge waren `done`, hatten ein abrufbares SVG und behielten die hochgeladene Vorlage bytegleich. Der korrigierte Lauf verbessert den Pixelfehler gegenüber der Vorlage (0,007293776) um rund 68,6 Prozent. Der direkte Vorher-/Nachher-Vergleich des Suchergebnisses verbessert diesen Wert nochmals um rund 21 Prozent. Die Laufzeitmessung ist eine einzelne Diagnose, keine statistische Geschwindigkeitsgarantie. Normale OS-/Dateisystemschwankungen und zusätzliche historische Beobachtungen des ersten Auftrags bleiben möglich.

Das Normalprofil erlaubt 120 Sekunden Suche. Die Korrektur verkürzt diese Vorgabe nicht: Der grösste Gewinn ist nutzbares Suchbudget, sichtbar an rund fünfmal so vielen unterschiedlichen Versuchen. Die Auftragsdauer wurde lediglich um etwa eine Sekunde kürzer. Die vorhandenen Ergebnisprüfungen bleiben aktiv und benötigen etwa elf Sekunden zusammen; Projekt-Speicherprüfungen, Prozessstart und abschliessendes Speichern erklären weitere Zeit. Die globalen Projektinventuren werden weiterhin periodisch durchgeführt. Die Aufwände sind in `comparison.json` inklusive verschachtelter Aufrufe dokumentiert und dürfen nicht doppelt summiert werden.

Der Server-Kaltstart dauerte in dieser Umgebung zusätzlich mehrere Minuten. Dabei werden gespeicherte Aufträge und manuelle Freigaben geladen/abgeglichen (`CatalogUpdates.__init__` ruft `submit_approval` erneut auf und speichert den Queue-Status). Diese separate Startarbeit ist nicht Teil der 144,4 Sekunden Auftragsdauer und wird durch den eingegrenzten Konvertierungsfix nicht beseitigt. Ein zwischenzeitlicher Start mit ungünstiger Metadaten-Speicherzuordnung wurde vor jedem Vergleichsauftrag beendet; danach wurde diese Änderung zurückgenommen.

Während des korrigierten Auftrags waren nach rund 51 Sekunden 121 unterschiedliche Versuche über `/api/jobs/<id>/attempts` sichtbar. Abschliessend wurden beide Ergebnis-SVGs über den echten GUI-Download abgerufen und bytegleich mit der jeweiligen lokalen Ergebnisdatei verglichen. `comparison.json`, die beiden Snapshots, API-Messungen und SVGs enthalten die Belege. Der temporäre Messserver wurde danach beendet; der normale Server wird mit identischem Quellstand wieder gestartet.

Gezielte Restprüfung reproduzieren: `.venv/Scripts/python.exe artifacts/test-evidence/gui-timing-2027-01-01/run_selected.py . artifacts/test-evidence/gui-timing-2027-01-01/final-selection.json`. Zuvor die neue Stufe mit unverändertem Quellstand grün ausführen. Die Auswahl wird nicht zu einem Gesamtlauf erweitert.
