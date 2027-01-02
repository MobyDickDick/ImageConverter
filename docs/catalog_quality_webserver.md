# Vollständige Konvertierungsqualität im lokalen Webserver

Aufruf: `startWebServer.cmd`, dann **Konvertierungsqualität** oder
[direkt die Qualitätsliste](http://127.0.0.1:8766/catalog).
Beenden: `stopWebServer.cmd`. Dabei werden auch laufende Hintergrund-,
Konvertierungs-, Prüf- und Plan-B-Aufgaben abgebrochen. Gespeicherte Ergebnisse
bleiben erhalten. Für andere Startparameter dieselben Werte übergeben, zum
Beispiel `stopWebServer.cmd --port 8767 --data-dir artifacts/gui-test`.
Das Stoppskript prüft Projekt und Datenverzeichnis, bevor es den Server beendet.
Nach einer Codeänderung muss der bisherige Server beendet und neu gestartet
werden. Die statischen Webseiten werden von der Festplatte geladen, während
Python-Code bis zum Neustart im laufenden Prozess verbleibt. Eine fehlende
Hintergrunddienst-API wird mit einem konkreten Neustarthinweis angezeigt;
die vorhandene Katalog- und Fortschrittsanzeige aktualisiert sich weiter.
Die Startseite und ein erneuter Aufruf von `startWebServer.cmd` erkennen auch
Server, denen die getrennten Konvertierungsplätze noch fehlen, und zeigen den
Neustart über `stopWebServer.cmd` und `startWebServer.cmd` an. Nach dem Neustart
die Browserseite neu laden und den Hintergrunddienst erneut starten.
Unter Windows bindet der Server seinen Port exklusiv. Läuft derselbe
ImageConverter-Server bereits, öffnet ein erneuter Start dessen Oberfläche
und endet erfolgreich. Mit `--no-browser` wird nur die Adresse ausgegeben.
Projekt und Datenverzeichnis müssen übereinstimmen; andere Dienste auf
demselben Port werden nicht übernommen. Der zweite Aufruf liest oder verändert
keine gespeicherten Aufträge und startet keinen zusätzlichen Serverprozess.
Die Oberfläche zeigt die letzte vollständige Liste aller 1.787 Katalogbitmaps.
Suchen über Dateinamen und Beschreibungen, Qualitäts-/Archivfilter,
MSE-Sortierung, Seitenauswahl und „Alle“ wirken auf den gesamten Bestand.
Original und ausgewähltes SVG sind unmittelbar vergleichbar; jeder gespeicherte
Kandidat zeigt die Befunde beider Renderer. CSV und JSON enthalten alle Zeilen,
unabhängig vom aktuellen Ansichtsfilter.

Bei einem visuell passenden SVG mit verfehlten Rastergates steht in der
Qualitätsspalte **Als bestanden markieren**. Die Sichtfreigabe erscheint grün
als **Manuell bestanden**, hat einen eigenen Filter und Zähler und nimmt das
Bild aus den Gruppen für noch nicht bestandene Bilder; für Vergleichsversuche bleibt es verfügbar. **Freigabe zurücknehmen**
stellt den aktuellen gemessenen Qualitätsstand wieder her. Messwerte,
Rendererbefunde und historische Archivabnahme bleiben erhalten.
Die Freigabe wird im Katalog-Datenverzeichnis unter `manual_acceptances.json`
gespeichert und übersteht Serverneustarts sowie erneute Qualitätsprüfungen.
Sie bindet die Prüfsummen des Originals und des angezeigten SVGs; solange sie
gilt, bleibt dieses SVG ausgewählt. Geänderte oder fehlende Dateien verlieren
die Freigabe. Reservierte Bilder und widersprüchliche Quellen können nicht
freigegeben werden. JSON und CSV enthalten den manuellen Status, den
Messbefund, Freigabezeitpunkt und die freigegebenen Prüfsummen.

Der Hintergrunddienst hat einen eigenen Konvertierungsplatz. Parallel dazu
kann eine normale Bild-/Sample-Konvertierung oder eine Plan-B-Aufgabe laufen,
unabhängig davon, welcher Lauf zuerst gestartet wurde. Normale Konvertierungen
und Plan-B-Aufgaben teilen sich weiterhin einen Platz. Jeder Lauf lässt sich
einzeln abbrechen. Hintergrundversuche erscheinen in der Katalogansicht und
verdrängen keine manuellen Aufträge im Konverterverlauf.

GIF-Katalogbilder werden wie PNG, JPEG, BMP, WebP und TIFF importiert. Bei
mehreren Frames wird der erste verwendet; transparente Flächen werden weiss
hinterlegt. Damit bricht der Dienst bei einem GIF an der Spitze der Rangliste
nicht mehr beim Bildimport ab (gemeldeter Fall: `bottom.gif`). Auch die
Einzelkonvertierung und beide Dateiauswahldialoge unterstützen GIF.

Erfolgreiche manuelle Bild- und Sample-Konvertierungen werden automatisch in
die Qualitätsliste übernommen. Dazu wird das neue SVG unveränderlich unter
`artifacts/converted_images/catalog_manual_svgs/<Auftrag>/` abgelegt und am
zugehörigen Katalogoriginal mit MuPDF und librsvg geprüft. Die Liste und ihre
Zähler aktualisieren sich nach der Prüfung; nur ein Pass beider Renderer gilt
als erfülltes Rastergate. Ein gleicher Dateiname bei abweichenden Bildpixeln
reicht nicht für die Zuordnung. Reservierte Bilder bleiben ausgeschlossen.

Der Nachtrag läuft auch bei aktivem Hintergrunddienst. Beim Veröffentlichen
einer gleichzeitig gestarteten älteren Qualitätsprüfung bleiben neue manuelle
Nachträge erhalten. Beim Serverstart werden frühere erfolgreiche GUI-Aufträge
und unterbrochene Nachträge nachgeholt. Dafür ist keine vollständige
Bestands-Neumessung nötig.

Beschreibungskorrekturen in
`artifacts/images_to_convert/Finale_Wurzelformen_V3.xml` werden beim Laden eines
Bildes und beim Abruf der Katalogansicht erneut gelesen. Ein Serverneustart oder
eine vollständige Raster-Neumessung ist dafür nicht nötig. Diese XML ist wie in
der CLI die massgebliche Quelle; nur wenn die Datei fehlt, dient
`artifacts/descriptions/Finale_Wurzelformen_V3.xml` als Ersatz. Zwei abweichende
Tabellen werden nicht mehr übereinandergelegt.

Ein vor dem Start bearbeiteter Text im Konverter hat Vorrang und bleibt für
weitere Versuche mit demselben Bild erhalten, auch im Hintergrunddienst.
Unverändert gestartete Katalogtexte gelten hingegen nicht als eigene Korrektur;
spätere XML-Änderungen werden dadurch nicht dauerhaft verdeckt. Bereits laufende
und abgeschlossene Aufträge behalten ihren verwendeten Text als Laufbeleg.
Änderungen werden bei einer neuen Konvertierung wirksam; die gespeicherten SVGs
und ihre Rastermessungen werden dadurch nicht automatisch neu erstellt.

**Qualitätsliste aktualisieren** startet einen eigenen Prüfprozess.
Er misst bereits gespeicherte SVGs gegen die Originalbitmap mit MuPDF und
librsvg. Unveränderte, hashgebundene Paarprüfungen können wiederverwendet werden;
**Alle Paarprüfungen neu messen** erzwingt die Neumessung. Quellen,
Beschreibungen, Konvertierungsausgaben und Erfolgsarchiv werden nicht verändert.
Reservierte Prüffamilien bleiben gesperrt und werden nicht gerendert.
Während der aktiven Messung verwendet der Prüflauf die vorhandene zeitlich
begrenzte System-/Ausführungs-Wachhalteanforderung. Der Bildschirm darf weiterhin
abschalten; der eigene Handle wird bei Abschluss, Fehler und Prozessabbruch
freigegeben. Nicht verfügbare Windows-Anforderungen stehen sichtbar im Protokoll.

Die Anzeige meldet abgeschlossene Bilder, Gesamtzahl, neue Paarprüfungen
und wiederverwendete Messungen. **Prüfung abbrechen** beendet den Prüfprozess
einschließlich seiner Unterprozesse. Auch beim Serverende wird abgebrochen.
Die letzte vollständige Liste bleibt während Prüfung, Fehler und Abbruch
sichtbar und exportierbar. Eine abgebrochene Teilprüfung wird nicht als
vollständige neue Liste veröffentlicht. Ein neuer Versuch ist danach möglich.

Jeder Versuch verwendet einen eigenen Ordner unter
`artifacts/gui/catalog-quality/<id>/`. Erst nach erfolgreichem Prozessende
und vorhandenem vollständigem Manifest ersetzt ein atomarer `current.json`-
Verweis den veröffentlichten Stand. Alte fertige Berichte bleiben erhalten.
Ohne eigenen fertigen Webbericht dient `artifacts/catalog_inventory` als
Ausgangsstand. Serverneustart markiert einen unterbrochenen Auftrag als
`interrupted` und übernimmt keine unfertige Ausgabe.

## Bedeutung der Qualität

- Rastergates erfüllt/verfehlt: bestehende strenge Plan-B-Pixel-/Größen-/
  Vektorgates mit beiden Renderern, ohne pauschale Grenzlockerung.
- Historisch archiviert: separat ausgewiesene frühere Abnahme mit Prüfsummen,
  Beschreibungsgleichheit und vorhandenem oder fehlendem Beleg.
- Kein SVG, Messfehler, Quellkonflikt und reserviert bleiben eigene Zustände.
- MSE ist der schlechteste Wert beider Renderer; Kanten und Vordergrund-IoU
  verwenden jeweils den schlechteren Wert. Fehlende Werte bleiben leer.

Rasterpass und Archivmitgliedschaft überlappen und dürfen nicht addiert werden.
Eine vollständige neue Objekt-/Semantikabnahme ist damit nicht erbracht.
Die reine Qualitätsprüfung startet keine Konvertierung. Der separat startbare
Hintergrunddienst führt neue Versuche aus.

### Toleranz für JPEG- und Kantengraustufen

Der Vordergrundvergleich verwendet weiterhin mindestens 85 % IoU. Der bisherige
binäre Wert bleibt als `foreground_iou_binary` im JSON-Bericht erhalten.
Ein schmaler Übergangsbereich behandelt Helligkeitsabstände von 15 bis 35 zum
beobachteten Quellhintergrund anteilig statt ausschließlich als Vorder- oder
Hintergrund. So erzeugen etwa Abstände von 25 und 26 keinen künstlichen Sprung
von keiner zu vollständiger Fläche. Starke Kontraste bleiben vollständig gewichtet.

Dieser abgestufte Vergleich darf den binären Wert nur verbessern, wenn bereits
alle drei engeren Kriterien erfüllt sind: globaler MSE höchstens 0,0005,
Vordergrund-MSE höchstens 0,005 und Kantenübereinstimmung mindestens 90 %.
Die Oberfläche zeigt den so bewerteten Wert als IoU. Die gewöhnlichen MSE-,
Kanten-, Größen-, Vektor- und Beschreibungsprüfungen gelten weiterhin.
Es erfolgt keine räumliche Verschiebung oder Vergrößerung der Vergleichsmasken.

Die Suchprüfung, die GUI-Nachprüfung und beide Katalogrenderer verwenden dieselbe
Überdeckungsregel. Alte Auftragsberichte behalten ihre historischen Werte.
Nach Serverneustart aktualisiert **Qualitätsliste aktualisieren** die Bewertung
gespeicherter SVGs; die geänderte Prüfsignatur verhindert die Wiederverwendung
alter Paarmessungen. Dafür ist keine erneute Konvertierung erforderlich.

## Hintergrundkonvertierung

In der Katalogansicht startet **Hintergrunddienst starten** die fortlaufende
Konvertierung aus der gespeicherten Liste. Pro Auswahl wird eine von drei
Gruppen mit Wahrscheinlichkeit 1/3 gewählt:

- **Knapp verfehlt:** kleinstes MSE des schlechteren Renderers unter den
  Bildern mit verfehlten Rastergates und vollständigen Messwerten.
- **Bereits bestanden:** zufälliges Bild mit erfüllten Rastergates oder manueller Freigabe.
- **Zufällig noch offen:** zufälliges noch nicht bestandenes Bild, auch ohne SVG
  oder mit fehlgeschlagener Messung.

Innerhalb der beiden Zufallsgruppen sind alle verfügbaren Bilder gleich wahrscheinlich.
Leere Gruppen entfallen; die verfügbaren Gruppen teilen die Wahrscheinlichkeit gleich.
Reservierte Prüfbilder, Quellkonflikte, Hilfsbilder und Bilder ohne Beschreibung
werden nicht gewählt. Ungültige Referenzen werden bis zum nächsten Start ausgelassen.
Nach drei erfolglosen Versuchen wird ein offenes Bild bis zur nächsten Runde
zurückgestellt. Haben alle offenen Bilder drei Fehlversuche, beginnt eine neue Runde.
Rundennummer und Fehlversuchszähler bleiben bei Stopp und Neustart erhalten.
Abgebrochene Versuche zählen nicht als Fehlversuche. Bestandene Bilder bleiben
in der Zufallsgruppe verfügbar; der Dienst läuft daher auch ohne offene Bilder
bis zum Stopp weiter. Neue Versuche löschen keine älteren Erfolge oder Freigaben.

Die **Kurzzusammenfassung** in der Dienstkarte zeigt Gesamtzähler je Auswahlgruppe
und Suchprofil (Versuche, bestanden, nicht bestanden, ungeprüft). Ein JSON-Download
enthält zusätzlich die letzten 100 Versuche mit Dateiname, Zeitpunkt, Job-ID,
Ausgangsstatus, altem/neuem MSE, Laufzeit, Suchseed und Abbruchgrund der Suche,
soweit vorhanden. Sie liegt im Feld `experiment_summary` der Datei
`conversion-service/state.json` im Katalogdatenverzeichnis, wird atomar mit dem
Versuchsergebnis gespeichert und überlebt Dienst- und Serverneustarts.
Die Zusammenfassung enthält keine Bilder, SVGs oder ausführlichen Protokolle;
auch nach vielen Versuchen bleibt sie klein. Die bestehende Speicherung der
Aufträge und SVG-Kandidaten ist davon unabhängig.
Ein Erfolg zählt nur, wenn das neue SVG beide Rasterprüfungen erfüllt.
Ungeprüfte Ergebnisse werden getrennt gezählt. Die unterschiedlich schwierigen
Auswahlgruppen erlauben keinen direkten Erfolgsvergleich der Konvertierungsalgorithmen.

Jeder neue SVG-Kandidat bleibt unter
`artifacts/converted_images/catalog_background_svgs/<job-id>/<bildname>.svg`
erhalten, auch bei weiterhin ungenügender Qualität. Vorhandene Kandidaten
bleiben erhalten. Nach jedem Versuch wird ausschließlich der neue SVG-Kandidat
gegen sein Original mit beiden Renderern gemessen. Andere Bilder und SVGs
werden dabei weder eingelesen noch neu gemessen. Der gespeicherte Listeneintrag,
die Gesamtzähler und der Qualitätsindex werden aktualisiert; bestandene Bilder
bleiben damit als bestandene Vergleichsbilder verfügbar. Ohne erzeugtes SVG entfällt die Messung ganz. Die Oberfläche
bleibt über Dateiname, Beschreibung, Qualitätsfilter und MSE-Sortierung durchsuchbar.
Nur die bestehende Prüfung mit beiden
Renderern entscheidet über **Rastergates erfüllt**.

Für neue Dateien oder extern geänderte SVGs dient weiterhin
**Qualitätsliste aktualisieren** als ausdrückliche Bestandsaufnahme. Die Liste
zeigt das Datum der letzten vollständigen Prüfung getrennt von der letzten
Einzelprüfung; unveränderte Kandidaten behalten ihr tatsächliches Messdatum.
Der Cache der letzten vollständigen Prüfung bleibt für manuelle Bestandsaufnahmen
verfügbar. Eine unterbrochene Einzelprüfung wird nach dem Neustart nachgeholt
und ihr Versuch genau einmal in den Fehlversuchszähler übernommen.

Die lokale Messung vom 14.11.2026 mit einer gespeicherten Liste von 1.787 Bildern
benötigte für eine Einzelprüfung einschließlich Prozessstart und Berichtsausgabe
1,77 Sekunden (ein SVG, beide Renderer). Das ist eine Einzelmessung; komplexe
SVGs können mehr Zeit benötigen. Die frühere vollständige Katalogrunde vor
jedem nächsten Bild entfällt.

Die Oberfläche fragt den Status alle 1,5 Sekunden ab und zeigt aktuelles Bild,
MSE, Konvertierungsdauer, Live-Protokoll, Rundennummer, Versuch 1–3 und
zurückgestellte Bilder. Die letzten 200 Versuchsergebnisse seit dem Start
bleiben in der Anzeige; die vollständigen Auftragsprotokolle bleiben gespeichert. Die Zähler und
Katalogzeilen aktualisieren sich nach jeder abgeschlossenen Einzelprüfung.
Die Dienstkarte zeigt während der Einzelprüfung „Nur das neue SVG“ mit 0/1
beziehungsweise 1/1. Bei einer erstmaligen Bestandsaufnahme zeigt sie die
Anzahl geprüfter Bilder, Gesamtzahl, neue und wiederverwendete Paarprüfungen,
Laufzeit, Fortschrittsbalken und das zugehörige Live-Prüfprotokoll.

**Nächstes Bild** zeigt Dateiname, Originalbild, MSE, Runde und Versuchsnummer.
Während einer Qualitätsprüfung ist die Auswahl vorläufig. Während einer
Konvertierung wird die voraussichtliche Auswahl unter der Annahme angezeigt,
dass das aktuelle Bild weiter offen bleibt; ein Erfolg kann sie ändern.
**Letzter Konvertierungsversuch** bleibt unabhängig davon sichtbar und zeigt
Original und erzeugtes SVG nebeneinander. Das SVG erscheint bereits vor
Abschluss der Nachprüfung mit der Kennzeichnung **SVG-Prüfung läuft**.
Erfolg wird ausschließlich anhand der Messung dieses Kandidaten mit beiden
Renderern bestätigt. Ein älteres bestandenes SVG desselben Bildes genügt
dafür nicht. Fehlendes SVG, offene bzw. unterbrochene Prüfung und fehlgeschlagene
Rasterprüfung bleiben unterscheidbar. Das letzte Ergebnis bleibt auch nach
einem Dienst- oder Serverneustart sichtbar.
Eine bereits laufende ältere Serverinstanz kann die neue Webseite anhand
der vorhandenen Katalog- und Auftrags-APIs mit denselben Vorschauen versorgen.
Damit muss eine parallel laufende Konvertierung oder Workbench-Prüfung für
die Anzeige nicht unterbrochen werden.
**Hintergrunddienst stoppen** beendet auch die aktive Konvertierung bzw.
Qualitätsprüfung samt Unterprozessen; es startet danach kein weiteres Bild.
Bereits vollständige Berichte und gespeicherte Versuche bleiben erhalten.
Der Dienst läuft unabhängig vom Browserfenster. Serverende stoppt den Dienst;
nach einem Neustart wird er als unterbrochen angezeigt und startet erst manuell.

Status: `GET /api/catalog/conversion`; Start und Stopp:
`POST /api/catalog/conversion/start` mit optionalem `profile`
(`quick`, `normal`, `thorough`) bzw. `POST /api/catalog/conversion/stop`.
Es gelten dieselben lokalen Host-/Origin- und Headerprüfungen wie für die GUI.

## Prüfung

```powershell
.venv/Scripts/python.exe -m pytest -q tests/test_catalog_background_conversion.py tests/test_catalog_quality_server.py tests/test_catalog_inventory.py tests/test_catalog_inventory_html.py tests/test_image_converter_gui.py tests/test_category_collection.py
node --test tests/test_catalog_poll.js
```

Die Dienstregressionen prüfen Auswahlreihenfolge, Ausschluss bestandener und
reservierter Bilder, drei Fehlversuche pro Runde, Zurückstellung, Rundenwechsel,
Fortsetzung nach Stopp und Neustart, Live-Protokoll, unveränderte
alte Kandidaten sowie Stopp während Wartezeit, Konvertierung und echter Prüfung.
Ein vollständiger Berichtslauf erzeugt mit einem eingespeisten SVG-Kandidaten
einen neuen Rasterpass durch die unveränderten MuPDF-/librsvg-Prüfprozesse.
Zusätzliche Regressionen sichern den Start ohne Gesamtprüfung, die Wiederverwendung
des Qualitätsindex, Versuche ohne SVG, genau eine Messung des neuen Kandidaten,
unveränderte andere Katalogzeilen und das einmalige Nachtragen unterbrochener
Versuche ab. Geänderte Quellen und neue Reservierungen werden vor der Einzelmessung
zurückgewiesen.

56 Regressionen bestehen: echter CLI-Prüfprozess mit anschließender
Cachewiederverwendung, Prozessbaumabbruch, unveränderte frühere Liste,
fehlgeschlagene Veröffentlichung, Neustart, vollständige Exporte und lokale
HTTP-Routen. Unter Windows benötigt dieser Integrationstest normale lokale
Socket- und Prozessbaumrechte; die eingeschränkte Sandbox verweigert beides.
Die Prüfung außerhalb der Sandbox besteht ohne Überspringungen.
Der Browserablauf wurde zusätzlich am tatsächlichen Katalog gestartet,
abgebrochen und erneut gestartet; Suchfilter und bisherige Liste blieben nutzbar.

Der erste vollständige Versuch scheiterte nach 1.102 Bildern an einer
Windows-Dateisperre beim atomaren Austausch der gelesenen Fortschrittsdatei.
Die alte vollständige Liste blieb erhalten. Der Fortschrittskanal wiederholt
solche Austauschversuche jetzt kurz und lässt einen dauerhaft blockierten
UI-Tick aus, statt die Messung zu verlieren. Zwei zusätzliche Regressionen
prüfen kurze und anhaltende Sperren einschließlich späterer Erholung.

Die Anzeige wendet auch nachträglich hinzugekommene Reservierungen auf ältere
Berichte an: Messkandidaten und Assetzugriffe solcher Bilder werden gesperrt,
ohne alte Messungen zu wiederholen. Gruppen-/Gesamtzähler bleiben konsistent.
Zwei zusätzliche Regressionen prüfen die Freigabe der Wachhalteanforderung
bei Erfolg und Fehler; eine weitere prüft nachträgliche Reservierungen.

Der abschließende lokale Serverabruf bestätigt 1.787 Zeilen, 348 historische
strenge Rasterpässe und 379 Archivaufnahmen. Die aktuelle Reservierungsliste
umfasst sechs Bitmaps aus vier Familien. Der letzte vollständige Messstand
bleibt vom 07.11.2026; die zuletzt gestartete Neumessung wurde abgebrochen und
nicht erneut gestartet. Eine frische vollständige Qualitätsmessung wird damit
nicht behauptet. [Lokaler Prüfbeleg](../artifacts/evaluation/catalog_quality_web_v1/README.md).

CI um die lokalen Serverregressionen ergänzt, kein GitHub-Lauf gestartet.
