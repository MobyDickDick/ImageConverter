# Konsolidiertes Konvertierungskonzept

Stand: 30.12.2026. Arbeitsbranch `test`. Konzept und Umsetzungsauftrag, keine
Produktabnahme. Einstieg: [Bestandsaufnahme](konvertierung_versuche_2026-12-30.md),
[Aufgabenliste](konvertierung_aufgaben_2026-12-30.md).

## Ziel und Eingabegrenze

„Keine Bildinformationen“ wird hier entsprechend der anschliessenden Forderung
„nur das Bild und die Bildbeschreibung“ verstanden: **Keine vorab im Code oder
in Hilfsdateien hinterlegten Informationen über das konkrete Zielbild.** Die
Pixel des übergebenen Bildes sind selbstverständlich die Messgrundlage.

Der automatische Kern erhält dekodierte Pixel, den eigenständigen Beschreibungstext
und eine allgemeine, versionierte Konfiguration. Dateiname, Katalognummer,
Nachbarvarianten, frühere Ergebnis-SVGs und Archive dürfen keine versteckten
Lösungsquellen sein. Namen dienen ausserhalb des Kerns nur Verwaltung und Anzeige.
Aus Eingaben abgeleitete Zwischenergebnisse dürfen innerhalb des Auftrags
weiterverwendet werden. Ein Cache muss an Eingabeinhalt, Software und Konfiguration
gebunden sein; ein kalter Lauf muss dieselbe fachliche Entscheidung ermöglichen.
Historische Strategieauswertungen steuern allgemeine Verfahren, keine Zielgeometrie.

Allgemeine Formmodelle sind erlaubt, zum Beispiel ein Kreis mit variablen Linien.
Nicht erlaubt sind Regeln „für Bild AC… nimm diese Koordinaten/dieses SVG“.
Auch eine automatische Suche nach einem passenden manuell hinterlegten Zielsymbol
würde die Zwei-Eingaben-Grenze verletzen.

## Beschreibung nachvollziehbar umsetzen

Die Pipeline lautet: Eingaben → Aussagenregister → Szenenhypothesen → native
Geometrie → strukturelle und parametrische Suche → unabhängige Endprüfung.

Jede beschreibende Aussage erhält einen Datensatz mit Originaltext und Textposition,
Objektbezug, Bedeutung, Herkunft, Verbindlichkeit und Bearbeitungsstatus. Statuswerte:
`compiled`, `ambiguous`, `contradictory`, `unsupported`, `verified`, `violated`.
Kein Satz darf ohne sichtbaren Status verschwinden. Sprachlich nicht beschreibende
Passagen werden begründet als solche markiert. Textinhalt und Grossschreibung
bleiben erhalten; Normalisierung für das Parsing verändert keine Beschriftung.

| Beispiel | Szenenwirkung | Unabhängige Prüfung |
|---|---|---|
| „ein Quadrat mit beiden Diagonalen“ | Quadrat, zwei Linien, gemeinsame Eckanker | Quadrattyp und Endpunkte an den vier Ecken |
| „Griff am rechten Rand“ | Kontakt zwischen benannten Objekten | tatsächlicher Anschluss, keine Lücke |
| „zwei Dreiecke mit gemeinsamer Spitze“ | zwei Instanzen und gemeinsamer Anker | Anzahl und geometrisch gleicher Kontaktpunkt |
| „horizontal symmetrische Form“ | Spiegelbeziehung um eine geschätzte Achse | native Formgeometrie, unabhängig von Füllfarbe |
| „Verlauf dunkel nach hell“ | separate Farbrelation | Richtung und Helligkeitsverlauf im Renderbild |

Klare Aussagen sind verbindlich. Fehlende Angaben werden aus Pixeln geschätzt;
Widersprüche und nicht verstandene Angaben werden offengelegt. Die Suche darf
trotz unvollständiger Übersetzung echte Entwürfe liefern. Vollautomatische
Beschreibungstreue bleibt bei ungeklärten relevanten Aussagen gesperrt.
Insbesondere dürfen ein falsches Objektinventar und fehlende Beziehungen nicht
durch mehr Farb- oder Positionsiteration verdeckt werden.

## Suche und Verantwortung der Bausteine

Rasterdetektoren und Beschreibung liefern konkurrierende, belegte Hypothesen.
Spezialmodelle sind Kandidatenanbieter, kein exklusiver Abbruchpfad. Die Suche
kann Objekte hinzufügen, entfernen, umtypen, verbinden und umordnen, soweit
klare Aussagen erhalten bleiben. Erst danach werden Lage, Grösse, Linienbreite,
Farbe und Verläufe optimiert. Beziehungen werden durch gebundene Parameter
erhalten. Zeit, Renderanzahl, Fortschritt und Abbruchgrund sind sichtbar.

Beste gültige Entwürfe bleiben erhalten. Ein numerisch besserer Kandidat ersetzt
keinen fachlich korrekteren durch Verletzung harter Vorgaben. GUI, CLI und Export
verwenden denselben Ergebnis- und Prüfvertrag. Die isolierten Komponenten unter
`src/exploratory/` sind mögliche Bausteine, keine bereits abgenommene Ersatzpipeline.
Bestehende Implementierungen werden hinter Schnittstellen weiterverwendet;
ein vollständiges Neuschreiben ohne Nutzenbeleg ist nicht vorgesehen.

## Erfolg und Qualitätsmasse

Vier getrennte Aussagen bleiben sichtbar: technisch gültiges SVG, Pixelpass,
fachliche Beschreibungstreue und manuelle Freigabe. Ein erfolgreicher Prozess,
ein gespeichertes SVG oder ein grüner Softwaretest ersetzt keine dieser Aussagen.
`automatic_success` erfordert alle automatischen Pflichtprüfungen. Eine manuelle
Freigabe bleibt möglich, erhält Begründung und eigene Herkunft und ändert keine
fehlgeschlagenen Messungen in bestandene um.

| Prüfung | Messung und Entscheidung |
|---|---|
| Ausgabe | Selbstenthaltenes natives SVG, keine eingebetteten Raster, externen Lösungsreferenzen oder bildspezifischen Wissenskanäle |
| Canvas | Originalabmessungen und Seitenverhältnis erhalten; keine nachträgliche automatische Verschiebung zum Schönrechnen |
| Gesamtbild | normalisierter quadratischer Farbfehler mit dokumentiertem Farbraum, Alpha und Hintergrund |
| Vordergrund | Vordergrundfehler und IoU; binäre und gegebenenfalls abgestufte IoU getrennt ausweisen |
| Konturen | Kantenübereinstimmung und Konturabstand mit definierter Pixeltoleranz |
| Kritische Details | separate Masken für dünne Striche, Beschriftung, Kontakte und kleine Bauteile; globale Mittelwerte genügen nicht |
| Semantik | richtige Typen und Anzahl, Text, Kontakte, Symmetrie, Überdeckung; jede harte Aussage erfüllt, keine relevanten ungeklärten Aussagen |
| Reproduzierbarkeit | tatsächlich gespeicherte SVG-Bytes erneut mit beiden vorgesehenen Renderern prüfen; fehlender Pflichtprüfer bedeutet blockiert |

Schwellen werden in einem festen Qualitätsprofil versioniert und vor einer
Vergleichsauswertung eingefroren. Bestehende Gates müssen zunächst inventarisiert
werden: Der historische Blueprint nennt 0,99/0,85/0,05 für Dimension/Semantik/Fehler;
die Dezemberberichte prüfen zusätzlich Vordergrund und Kanten. Diese Zahlen sind
weder dieselbe Metrik noch ein hier neu bestätigtes universelles Qualitätsprofil.
Der Laufzeitcode enthält auch aus bisherigen Erfolgen abgeleitete Fehlerschwellen
(`imageCompositeConverterQualityThreshold.py`). Solche adaptiven Schwellen dürfen
die feste Abnahme nicht nachträglich erleichtern.

Die endgültigen Zahlen und Detailtoleranzen werden anhand bereits gespeicherter,
menschlich bewerteter guter und schlechter Beispiele kalibriert und mit Fehlannahmen
und Fehlablehnungen dokumentiert. Vor dieser Kalibrierung bleibt die neue
Gesamtfreigabe offen; hier werden keine unbelegten Grenzwerte als gesichert erklärt.
Ein geändertes Profil erzeugt eine neue Bewertungsversion, keinen stillen Fortschritt.

## Erfolgreiche Strategien tatsächlich feststellen

Der aktuelle gespeicherte Bericht enthält 786 Pixelpässe, 919 Pixel-Fehlschläge,
52 Fälle ohne SVG, 27 reservierte Fälle und zwei Messfehler. Die 786 sind der
Ausgangspunkt einer Aktenprüfung, keine bereits bewiesenen semantischen Erfolge.
Für jeden Fall werden Eingabe-, Beschreibungs- und SVG-Prüfsummen, Softwarestand,
Qualitätsprofil, Messzeit, Kandidatenherkunft, Vorlage, Strategiefolge, Budget und
manueller Entscheid zusammengeführt. Fehlende Herkunft heisst `unknown`.

Eine Strategietabelle nennt je Verfahren: versuchte Fälle, unterstützte Fälle,
Pixelpässe, fachliche Pässe, zusätzliche Erfolge, verlorene bisherige Erfolge,
Zeit/Renderaufwand und Bildfamilien. Erfolge allein liefern keinen Nenner.
L/M/S-Versionen derselben Konstruktion werden zusätzlich als eine Familie gezählt.
Ein erfolgreicher letzter Optimierer beweist nicht, dass er den Erfolg verursacht hat.

Evidenzstufen: beobachteter Beitrag; gepaarter Vorher/Nachher-Nutzen; bestätigter
Nutzen auf bisher ungenutzten Familien. Fehlende Daten bleiben unbewiesen, nicht
„wirkungslos“. Vorliegende negative Befunde begründen gezielte Änderungen.
Zunächst werden nur vorhandene Daten ausgewertet. Neue Vergleichsläufe benötigen
ein eigenes abgegrenztes Arbeitspaket; keine zusätzlichen Benchmark-, Plan-B- oder
Archivläufe im regulären manuellen Testablauf.

## Manuelle Vorlagen verbindlich weiterentwickeln

Ein eigener, ausdrücklich gewählter Vorlagenmodus erhält zusätzlich das vom
Benutzer geladene SVG. Das ist ein unterstützter Bearbeitungsauftrag mit dritter
Eingabe und wird niemals als automatischer Zwei-Eingaben-Erfolg gezählt.

Jede Vorlage erhält unveränderliches Original, Revision, Herkunft, zugehörige
Beschreibung, Prüfergebnis und offene Verbesserungspunkte. Bereits die ursprüngliche
Vorlage wird geprüft und als Start samt eigenem Suchkontingent verfolgt. Auch eine
noch ungenügende Vorlage bleibt bearbeitbar. Ablehnung einzelner Elemente oder
Relationskonflikte muss sichtbar sein und darf nicht den Vorlagenzweig verschwinden
lassen. Original, bester gültiger Nachfolger und freie Alternativen bleiben getrennt.

Ersetzen erfolgt nur nach versionierter Vergleichsregel mit beiden Renderern,
erhaltenen Pflichtrelationen und ohne Verlust kritischer Details. Fachlich
unvergleichbare Kandidaten bleiben Alternativen. Die Oberfläche zeigt Vorher/Nachher,
Differenz, Änderungen, Gründe der Übernahme/Ablehnung und Rückkehr zur Originalrevision.
Nach Neustart, Phasenwechsel und Export muss dieselbe Herkunft erhalten bleiben.
Abschlusszustand jeder Vorlage: verbessert, bestätigt, unverändert mit Grund oder
blockiert mit konkreter nächster Aufgabe. „Nicht weiterverfolgt“ ist kein Abschluss.

## Selbst anpassbare Software als Abnahmeziel

Der Benutzer kann allgemeine Suchbudgets, aktive Strategien, Qualitätsprofile und
Gewichtungen in einem dokumentierten Konfigurationsschema ändern und zurücksetzen.
Unbekannte Schlüssel, ungültige Werte und bildspezifische Überschreibungen werden
verständlich abgelehnt. Suchgewichtung und Pflichtfreigabe bleiben getrennt.

Ein kleines Erweiterungsbeispiel führt von einer zusätzlichen Beschreibungsrelation
über Szenenparameter, Kandidatenanbieter und Prüfer bis zum sichtbaren Ergebnis.
Jede Einstellung zeigt Quelle und wirksamen Wert; der Auftrag exportiert seine
vollständige Konfiguration. Die Endabnahme verlangt, dass der Benutzer anhand der
Anleitung selbst eine Einstellung und eine kleine allgemeine Erweiterung durchführen
kann. Dokumentation allein oder eine vorhandene API ist dafür kein Nachweis.
