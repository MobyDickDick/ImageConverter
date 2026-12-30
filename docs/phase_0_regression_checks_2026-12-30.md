# Phase 0: Heizelement-Regressionsprüfung

## Ausgangsstand und Befund

Geprüfter Ausgangsstand: `test` / `8c50b31e24eb755527b7699c4e5c5117fe4a74b1`.
[Local completion checks #2138](https://github.com/MobyDickDick/ImageConverter/actions/runs/52617078653)
beendete 55 Jobs erfolgreich; nur `regression-checks` war fehlgeschlagen.
Alle acht vollständigen Katalog-Shards waren erfolgreich.

Die alte Heizelementprüfung hatte drei Probleme:

- Sie setzte für vier Bilder denselben einfachen Modellvertrag voraus,
  las aber die inzwischen geänderten Benutzerbeschreibungen aus dem Katalog.
  Diese verlangen bei einzelnen Varianten andere oder zusätzliche Rahmen.
- Sie arbeitete direkt im echten Eingabeordner. Fehlgeschlagene CLI-Läufe
  können dort Bilder nach `nonconvertable` verschieben.
- Sie verlangte eine bestimmte Zeile im abschliessenden Validierungsprotokoll.
  Nach nativer Weiterverfeinerung kann dieses Protokoll neu geschrieben sein,
  obwohl das Modelljournal eine erfolgreiche Heizelementprüfung belegt.

Zusätzlich scheiterte das kleine Bild bereits beim Start des passenden
Rastermodells: Die gemessene anfängliche Plus-Strichbreite war 3 Pixel,
die bestehende Modelldomäne erlaubte bei dieser Komponente höchstens 2,5.
Damit war der Startwert ungültig, bevor die Suche ihn verbessern konnte.

## Begrenzte Korrektur

Der Startwert wird in die bereits bestehenden Grenzen projiziert. Die Domäne,
Bildgates und endgültige Qualitätsprüfung bleiben unverändert. Es gibt keine
Bild-ID-Abfrage oder Sonderparameter für einzelne Eingabebilder im Produktcode.

Der Regressionstest verwendet eigene Bildkopien und einen ausdrücklich festen
Beschreibungseingang für das einfache Heizelementmodell. Alle vier bisherigen
Rasterbilder und ihre bisherigen Fehlergrenzen bleiben erhalten. Die vier
Grössen werden einzeln geprüft. Der Test verlangt weiterhin algorithmische
Rekonstruktion ohne Vorlagenübertragung, zusätzlich einen `validated`-Status
und einen erfolgreichen Heizelement-Eintrag im dauerhaften Modelljournal.
Die abschliessende Bildprüfung bleibt bestehen.

Diese Modellregression bestätigt **nicht** die vollständige Unterstützung der
abweichenden, komplexeren Benutzerbeschreibungen. Diese bleiben im Katalog
unverändert und werden nicht durch die Testbeschreibung ersetzt. Eine spätere
Unterstützung anderer Topologien wäre ein eigenes Arbeitspaket.

Die bestehenden Grössenprüfungen erhalten auch in CI ein strenges Limit von
fünf Minuten statt eines optionalen 30-Sekunden-xfail. Im manuellen Ablauf gilt
unverändert das Fünf-Minuten-Limit einschliesslich Setup und Teardown.
Die bisher blockierte Modellregression wird wieder regulär mitgeprüft.

## Verifikation

- Neue kleine Bildregression unter Windows: **1 bestanden**.
  `.tmp/manual-tests/20261230-092830-b85a88de/new/summary.json`
- Korrigierte vollständige CI-Regressionsauswahl unter Windows: **7 bestanden**.
  `.tmp/phase-0/github-2136/existing-20261230-092918/summary.json`
- Bestehendes Heizelement-Modul unter Windows: **16 bestehende Fälle bestanden**,
  einschliesslich aller unabhängigen Grössen, negativer Kontrollen und der
  neutral benannten CLI-Eingaben. Zwei zuvor als Timeout protokollierte Fälle
  bestanden bei erneuter unveränderter Ausführung innerhalb des normalen Limits.
  Die Modell-Ergebnisse stehen in
  `.tmp/phase-0/github-2136/existing-20261230-092410/summary.json`;
  dessen damalige vier Smoke-Protokollfehler wurden anschliessend separat behoben
  und durch die oben genannten sieben bestandenen Fälle nachgeprüft.
- Neue kleine Bildregression unter Linux: **1 bestanden**.
  `.tmp/manual-tests/20261230-093100-af179413/new/summary.json`
- Vollständige betroffene Linux-Auswahl: **23 bestehende Fälle bestanden**,
  einschliesslich aller vier Grössen und der negativen Modellkontrollen.
  `.tmp/phase-0/github-2136/existing-20261230-093156/summary.json`
- Die neue GitHub-Prüfung des zu übernehmenden Standes und der vollständige
  lokale Restlauf sind offen. Es wird noch kein vollständig grüner Stand behauptet.

Eine beim Diagnoselauf vom alten Test verschobene Originaldatei wurde mit
identischem Git-Blob wiederhergestellt. Es gibt keine Änderungen an
Katalogbildern oder Benutzerbeschreibungen. Alle korrigierten Fehlereinträge
wurden nur bei inaktivem Testlauf gesichert und aus der aktuellen Anzeige
entfernt; sie wurden nicht als bestanden umgeschrieben.

Das Flammensymbol bleibt zurückgestellt. Es wurden keine zusätzlichen
Plan-B-/Archivläufe angehängt. Die ausdrückliche Benutzerfreigabe vom aktuellen
Auftrag erlaubt Commit, Push und späteren Merge; `main` wird erst mit einem
grün geprüften Stand aktualisiert.
