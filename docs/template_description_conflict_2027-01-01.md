# Farbkonflikt zwischen Bild, Beschreibung und Vorlage

## Befund

Der gemeldete GUI-Auftrag zu AC0050_S enthält links Rot und rechts Blau im Raster und in der Vorlage. Seine Beschreibung verlangt dagegen links Blau und rechts Rot. Die Vorlagenwarnung `wrong_described_arrow_color:left` ist daher berechtigt. Die anschließende Ausgabe verletzt mit `invalid_described_arrow_head` ebenfalls die Beschreibung und ist zugleich deutlich schlechter als die Vorlage.

Die gespeicherten Vorlagenmessungen wurden mit den unveränderten Eingaben nachvollzogen: primärer IoU etwa 89,5 Prozent und unabhängiger IoU etwa 88,8 Prozent. Die fehlerhafte Ausgabe lag bei ungefähr 12,5 beziehungsweise 11,7 Prozent. Weder die Beschreibung noch historische Bilddateien wurden automatisch umgeschrieben.

## Allgemeine Korrektur

- Die unabhängige Beschreibungsprüfung vergleicht explizite Rot-/Blau-Seitenangaben bei zwei getrennten länglichen Farbregionen mit dem aktuellen Raster. Bei schwachen, zu breiten, zu kurzen oder mehrdeutigen Befunden enthält sie sich. Sie bestätigt weder Pfeilspitzen noch die gesamte Beschreibung. Bildname, Vorlagenname und Katalogannotation sind keine Beweise.
- Die Rückmeldung benennt Seite, verlangte und beobachtete Farbe: „Links: Beschreibung verlangt Blau, das Bild zeigt Rot. Rechts: Beschreibung verlangt Rot, das Bild zeigt Blau.“ Die bereits vorhandene Beschreibungsanzeige und der Vorlagenprüfbericht erhalten diese verständliche Meldung.
- Ein eindeutig erkannter solcher Farbkonflikt hält den GUI-Auftrag vor dem ersten Konverterprozess an. Eine aktive, importierbare Vorlage bleibt unverändert als ungeprüfter Entwurf verfügbar. Ohne Vorlage wird kein Konvertierungsergebnis behauptet. Der Benutzer wird aufgefordert, die Beschreibung zu korrigieren.
- Die aktive Vorlage bleibt auch bei offenen Beschreibungs- oder Geometrieanforderungen die geschützte Ausgangslösung für Vorschau, Download und Ergebniswahl. Ein Beschreibungsfehler hebt diesen Schutz nicht mehr auf. Verbesserungen benötigen weiterhin die bestehenden Strukturprüfungen und den Vergleich beider Renderer. Die Vorlage erhält dadurch keine fachliche Freigabe; die Warnung bleibt sichtbar.

## Gezielte Prüfung

16 neue Fälle aus fünf Funktionen sind grün. Sie prüfen andere Größen und Farbseiten ohne Vorlage/Katalog, Enthaltung bei unzureichender Evidenz, explizite und automatisch wiederverwendete Vorlagen an drei Ausgabegrenzen, den GUI-Auftrag mit und ohne Vorlage ohne gestarteten Worker sowie den unveränderten konkreten Vorlagenprüfbericht. Der Testauftrag arbeitet mit anonymem Dateinamen. Die vier kleinen Fixtures stammen aus den vorhandenen Auftragsdaten und sind ausschließlich Regressionseingaben.

37 bestehende Fälle aus 13 direkt zugeordneten Funktionen sind grün: Beschreibungsprüfung, begrenzte Zustimmung und Enthaltung, unabhängige Exportprüfung, HTTP-Auswahl, unvollständige Vorlageninventare und der bestehende Vorlagenkonflikt-Test. Parametrisierungen bleiben erhalten. Keine neuen Gesamtläufe, CI-Läufe oder Archivkampagnen wurden gestartet.

Die automatische Planung mit `--base-ref HEAD` war wegen 343 betroffener Module gesperrt. Nach Klärung liefen nur die aufgeführten Funktionen im normalen manuellen Läufer mit Testsperre und 300 Sekunden je Fall, zuerst New und dann Rest. Eine erfolgreiche Gesamt-Testbasis wurde daraus nicht abgeleitet.

Geprüfter Ausgangsstand ist `46b33cb98` mit ausschließlich diesen Änderungen. Parallel bearbeitete Speicher-, Web- und GUI-Bereinigungsänderungen wurden aus dem isolierten Prüfstand und dem Commit ausgeschlossen. Die gemeinsame Arbeitskopie bleibt erhalten. Der tatsächlich verwendete isolierte Testplan enthält ausschließlich die neuen fünf Funktionen und liegt bei den Belegen. Die parallel bearbeitete gemeinsame Testplanung bleibt unverändert und wird nicht mitcommittet. Die automatische Freigabe hatte eine Übernahme des isolierten Plans in den Index wegen möglicher Konflikte mit parallelen Benutzereinträgen abgelehnt; anschließend wurden ausschließlich verifizierte eigene Dateiänderungen und GUI-Diff-Hunks vorgemerkt.

Lokale Belege: `artifacts/test-evidence/template-description-conflict-2027-01-01/`. Die Änderung benötigt einen neu geladenen Serverprozess, um in einer bereits geöffneten GUI wirksam zu werden. Der bestehende Auftrag und seine ursprünglichen Belege wurden nicht verändert.
