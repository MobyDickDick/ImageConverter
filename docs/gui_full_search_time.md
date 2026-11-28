# Sichtbare Entwürfe und das gewählte GUI-Zeitbudget

Die interaktive Konvertierung setzt nach einem schlechten oder abgelehnten
Spezialmodell mit einer allgemeinen Suche über native Grundformen fort. Das
gilt auch dann, wenn schon ein SVG existiert, dessen Qualitätsprüfung scheitert.
Die versteckte 15-Sekunden-Grenze für unvollständig verstandene Beschreibungen
ist entfernt. Die ursprüngliche Bilddeadline bleibt über beide Phasen bestehen.

Der gemeldete Benutzerauftrag für `AC0204_M.jpg`, Profil `thorough`, endete
vorher nach 2,8 Sekunden ohne SVG. Die gespeicherten Worker-Nachweise enthalten
null Renderings und null Kandidaten: Beide beschreibungsgebundenen Aufrufe
hatten kein Modell angenommen. Die Beschreibung wird unverändert nachgeprüft:

> Link Kelle mit Griff gegen Rechts. Die Kelle selbst ist ein Kreis.
>
> Rechts: Zwei gleichseitige Dreicke, welche sich in einem Punkt berühren. Die Spitze des Griffs der Kelle berührt die zwei Dreiecke ebenfals

Die Fortsetzung schätzt Kreise, Ellipsen, Rechtecke, Dreiecke und Geraden aus
Bildregionen und Beschreibungsangaben. Mehrere kleine Objektinventare werden
verglichen; Positionen, Grössen, Winkel, Strichbreiten, Farben und Verläufe
ändern sich weiter bis zur Deadline. Rasterkonturen werden ausschliesslich
zum Schätzen dieser analytischen Formen verwendet. Es entstehen keine
eingebetteten Rasterbilder, Pixelstreifen oder nachgezeichneten Konturpfade.
Der Code enthält keine Bild-ID-Auswahl; die Abnahme lädt das gemeldete Original
unter einem neutralen Dateinamen.

Graustufenbilder behalten bei der allgemeinen Suche graue Füllungen, Konturen
und Verlaufsstopps; zufällige Parameteränderungen führen keine bunten Ersatzfarben
ein. Ein durch die Elternaufsicht beendeter Lauf meldet ausdrücklich
`search_stop_reason=time_limit`, selbst wenn die letzte atomare Workerdatei
noch den laufenden Zustand enthält.

Der beste Stand bleibt von schlechteren späteren Varianten getrennt. Ein
beschreibungsgetreuer Stand erhält gegenüber einer bloss numerisch näheren
widersprüchlichen Variante Vorrang. Neue Grundformenvorschläge bleiben als
Entwürfe gekennzeichnet; sie erhalten dadurch keine vollständige fachliche
Freigabe. Pixel- und Beschreibungsgrenzen werden nicht gelockert. Ein bereits
vollständig geprüftes gutes Ergebnis des regulären Konverters darf früher enden.

Erste Entwürfe werden unmittelbar als Vorschau und zum manuellen Speichern
bereitgestellt. Der Fortschrittsbericht wird während der Suche atomar
aktualisiert; auch das Protokoll der Fortsetzung erscheint im normalen
GUI-Protokoll. Beim Abbrechen wird der bis dahin vorhandene beste Entwurf
eingesammelt, der Auftragsstatus bleibt `cancelled`.

Spezialisierte Erstversuche normaler interaktiver Profile erhalten höchstens
25 Sekunden beziehungsweise ein Viertel des Gesamtbudgets. Die allgemeine
Fortsetzung erhält die verbleibende ursprüngliche Zeit. Explizite SVG-Bauteile
werden weiterhin über ihren eigenen Bauteilvertrag bearbeitet. Strenge
Katalog-Hintergrundkonvertierungen werden nicht auf die neue Entwurfssteuerung
umgestellt.

## Prüfung

Der Workflow `GUI full search time` prüft ausschliesslich auf GitHub Actions
unter Windows und Ubuntu 24.04 mit Python 3.10.11:

- Ein schlechtes vorhandenes SVG ohne Beschreibungsfehler startet trotzdem
  die Fortsetzung und behält über 230 Sekunden Restzeit des Vier-Minuten-Profils.
- Eine unabhängige kleine Konstruktion erzeugt tatsächlich neue Geometrien
  während des kurzen Budgets; eine bereits abgelaufene Suche überschreibt
  keinen vorhandenen Vektor.
- Der echte GUI-Worker verarbeitet `AC0204_M.jpg` mit unverändertem Benutzertext
  und ursprünglichem 64-Bit-Seed. Die erste sichtbare Ausgabe muss vor 15
  Sekunden erscheinen, die gesamte Suche 235–265 Sekunden dauern und mehr als
  100 unterschiedliche Geometrien rendern. Vorschau, Abschluss, Protokolle und
  zeitliche Fortschrittsmessungen werden hochgeladen.
- Die vorhandenen gezielten Beschreibungs-/Motor-/Export-/Hintergrundregressionen
  bleiben erhalten. Für ihre kurzen Funktionstests werden die Profilbudgets
  ausdrücklich verkürzt; der separate Vier-Minuten-Test verwendet das echte
  unveränderte Profil und einen harten 300-Sekunden-Testabbruch.

Die abgeschlossenen CI-Ergebnisse und die Grenzen der Bildqualität werden im
Pull Request und im kompakten Nachweis dieses Pakets festgehalten. Es werden
keine lokalen Tests, Testkonvertierungen oder Benchmarks ausgeführt.

## Abgeschlossene Actions-Abnahme

Der [endgültige Lauf](https://github.com/MobyDickDick/ImageConverter/actions/runs/46168297561)
für Implementierungscommit `12f159abb8f72e28ccf1393f5761607c16b1678b` ist auf
beiden Plattformen erfolgreich abgeschlossen. Je Plattform bestehen drei
Zeitbudget-/Variantenprüfungen und alle 23 gezielten Regressionen, ohne Fehler,
Überspringungen oder erwartete Fehler. Keine Jobs stehen aus oder wurden abgebrochen.

| Messwert | Ubuntu 24.04 | Windows |
| --- | ---: | ---: |
| Erste sichtbare Ausgabe | 1.5 s | 3.0 s |
| Gesamte Suchzeit | 240.2 s | 240.3 s |
| Geprüfte Varianten | 29910 | 17231 |
| Unterschiedliche Geometrien | 25321 | 13921 |
| Vordergrund-IoU | 0.7325 | 0.7294 |
| Abschluss | time_limit; Entwurf | time_limit; Entwurf |

**Die Bildqualität bleibt ungenügend.** Die grünen Tests bestätigen sichtbare
Ausgabe, echte Suche über das gewählte Budget und die genannten Regressionen;
sie erteilen dem neu erzeugten AC0204-Entwurf keine Qualitäts- oder Modellfreigabe.
Die gespeicherten SVGs haben weiterhin erkennbare Geometriefehler und bleiben
`quality=warning`. Die Grenzen wurden nicht geändert.

Die [kompakte versionierte Bilanz](../artifacts/evaluation/gui_full_search_time_2026-11-28/summary.json)
und die beiden Plattformdateien enthalten originale Messwerte, JUnit-Bilanzen,
Fortschrittsstichproben und Hashes der ZIPs und gespeicherten Dateien.
Die Actions-Artefakte enthalten Original, SVG, Vorschau, Job-/Fortschrittsbericht
und Konsolenprotokolle; Aufbewahrung 14 Tage. Die vollständige alte Repository-
Suite ist damit nicht erneut abgenommen.

Der nachfolgende reine Dokumentations-/Evidenzcommit verwendet `[skip ci]`, um
beim Eröffnen des PR keine grosse Katalogbatterie zu starten. Für diesen HEAD
wird kein neuer Testlauf behauptet; Quellcode, Tests und Workflow sind gegenüber
dem oben geprüften Implementierungsstand unverändert.

Die Korrektur ist im bestehenden lokalen Webserver aktiviert. Vor dem Neustart
wurden manuelle Aufträge, Katalogkonvertierung, Katalogprüfung und Workbench auf
Inaktivität geprüft. Die vier aktivierten Quelldateien sind hashgleich mit dem
geprüften Stand; der Server antwortet wieder unter `http://127.0.0.1:8766`.
Benutzerbeschreibungen, SVGs und gespeicherte Aufträge wurden nicht überschrieben.
