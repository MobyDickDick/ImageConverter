# Kaltstart: vorhandene Freigaben wiederverwenden

Beim Serverstart reihte `CatalogUpdates.__init__` auch bereits abgeglichene manuelle Freigaben erneut ein. Das Speichern der Queue-Zustände und erneute Rendererprüfungen belasteten den vorhandenen Bestand bei jedem Neustart.

`CatalogQuality.single_approval_recorded(filename, approval)` prüft nun ohne Renderer und ohne vollständigen Katalogaufbau:

- Identität der Freigabe: Original-/SVG-Hash und Freigabezeitpunkt.
- Vorhandenen, passenden Messdatensatz im dauerhaften Katalogbestand.
- Aktuellen Freigabezeiger, archiviertes SVG, Katalogkopie und Originaldateien anhand ihrer Bytes.

Vollständig abgeglichene Freigaben werden beim Start weder erneut gespeichert noch eingereiht. Gleiche Freigaben aus mehreren GUI-Aufträgen werden gemeinsam behandelt. Fehlende, unvollständige oder geänderte Datensätze werden weiterhin nachgeführt. Eine fehlgeschlagene frühere Pixelprüfung hebt eine menschliche Freigabe nicht auf. Widerrufe, neue Freigaben und der bestehende Schutz gegen veraltete laufende Prüfungen bleiben aktiv. Reservierungen und Quellenkonflikte behandelt weiterhin die Katalogansicht.

Neue Regressionen: `tests/test_catalog_approval_startup.py`. Sie prüfen einen echten persistenten Wiederanlauf mit 20 zusätzlichen Aufträgen zur gleichen Freigabe, ohne Speicher-/Messaufrufe, sowie geänderte Dateien, Freigabezeiger, unvollständige Einträge und die Nachführung fehlender Freigaben. Alle acht Fälle sind grün. Die 13 gezielt ausgewählten Bestandsfälle betreffen Nachführung, Widerruf während laufender Messung, sofortige Widerrufswirkung, Reservierungen, fremde Originalpixel und neue Ergebnisse. Kein Gesamtlauf; die automatische Auswahl war mit 331 Modulen gesperrt und wurde auf diese bestehenden Testfunktionen eingegrenzt.

Lokale Prüfbelege: `.tmp/cold-start-proof/` und die aktuellen manuellen New-/Rest-Berichte. Der erste Bestandsabgleich erkannte 180 unverändert abgeglichene Freigaben in rund 1,2 Sekunden ohne Renderer. Zwei weitere Einträge hatten inzwischen neuere Freigabezeiger und bleiben deshalb nachzuführen. Die vorhandenen menschlichen Freigaben werden durch diesen Abgleich nicht verändert.


## Tatsächlicher Kaltstart am 01.01.2027

Nach Abschluss einer laufenden Benutzerkonvertierung wurde der normale GUI-Server mit dem vorhandenen Datenverzeichnis neu gestartet. Er meldete nach **13,203 Sekunden** Bereitschaft. `/api/config` bestätigte anschließend den tatsächlich geladenen Quellstand. Es wurde kein neuer Konvertierungsauftrag und kein Gesamttest gestartet.

Unmittelbar nach dem Neustart waren alle **739 zuvor erfassten Freigabezeiger und archivierten SVG-Dateien bytegleich**; alle **186 Katalogfreigaben** waren weiterhin vorhanden. Die **805 bereits vorhandenen Messdatensätze** waren unverändert. Nur die zwei zuvor erkannten neueren Freigabezeiger mussten nachgeführt werden. Die Belege liegen lokal in `.tmp/cold-start-proof/startup.json`, `preservation.json`, `approvals-before.json`, `preflight.json`, `new.json` und `rest.json`. Diese lokalen Laufdaten werden nicht in Git aufgenommen.

Die Erhaltungsprüfung ist eine Momentaufnahme direkt nach dem Neustart. Spätere Freigaben oder Widerrufe über die weiter benutzbare GUI bleiben selbstverständlich wirksam und werden nicht zurückgesetzt.
