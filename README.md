# ImageConverter

**Wo fange ich bei einer misslungenen Konvertierung an?** Die
[Roadmap mit Lesehilfe für den Suchbericht](docs/product_roadmap.md)
zeigt, wie du Muster, Suchverlauf und Abbruchgrund auseinanderhältst.
Die folgenden Entwicklungsberichte beschreiben unterschiedliche Versionsstände.

Der Kreis-Pfeil-Modellvergleich nutzt jetzt ein dauerhaftes Versuchsgedächtnis:
Erfolgreiche Strategien können früher starten, identische bildgebundene
Fehlbereiche werden bei neuen Seeds erkannt. CLI und Webworker teilen den
Speicher über Neustarts; `--form-history fixed` ermöglicht einen Vergleich ohne
Historie. Sechs neue synthetische Prüfbilder bleiben vollständig bestanden und
werden auf Ubuntu/Windows schneller angepasst. Die allgemeine reale
Katalogwirkung bleibt offen.
[Bedienung, GitHub-Messungen und Grenzen](docs/adaptive_form_memory_2026-12-05.md).

Die manuelle Webkonvertierung behält geometrische SVG-Entwürfe auch bei offener
Beschreibungsprüfung. Unbekannte Formulierungen blockieren den Start nicht.
Der Ausweichpfad prüft geometrische Modelle; er erzeugt keine Pixelstreifen oder
eingebetteten Rasterbilder. Alte Pixelstreifen-SVGs sind als Vorlage, Vorschau
und Ergebnis ausgeschlossen. Das Motorventil unterstützt einen echten Kreis,
Griff, zwei Dreiecke mit gemeinsamem Farbverlauf und eine native SVG-Beschriftung.
Zur Verwendung nach Abschluss laufender Aufträge den Webserver neu starten
und die Seite neu laden. [Änderung und CI-Prüfung](docs/description_guided_conversion.md).

`AC0202_1.jpg` wird mit der vorhandenen Benutzerbeschreibung als roter Kreis
mit grauem Rand und zwei horizontal gespiegelten weissen Linien konvertiert.
Die Symmetrieachse zählt nicht als zusätzliche Linie; Randkontakt und echte
Kreisform werden auch bei wiederverwendeten SVGs geprüft. Vier echte GUI-Läufe
und der unabhängige librsvg-Vergleich bestehen. Das geprüfte SVG liegt im
Projekt. [Ursachen, GitHub-Nachweise und bekannte CI-Fehler](docs/ac0202_circle_lines_2026-11-23.md).

Die Einzelkonvertierung bietet **Automatisch mit neuen Seeds fortsetzen**:
Jedes Suchende startet einen neuen Versuch; ein erneuter Klick stoppt den Lauf.
Das beste Ergebnis aller Versuche bleibt sichtbar und speicherbar, auch nach
einem schlechteren Versuch. Der Ablauf läuft bei geschlossenem Browser weiter
und endet beim Beenden des Servers. Zum Aktivieren nach Abschluss laufender
Aufträge den Webserver neu starten und die Seite neu laden.

`AC0222_L.jpg` wird mit unveränderter Beschreibung vollständig konvertiert:
drei gleichschenklige Dreiecke mit eigenen Verläufen, gemeinsamer Spitze und
Griff zum leeren Kreis. Die tatsächlichen GUI-Läufe mit Seeds 17/18 und den
Profilen quick/normal bestehen auch den unabhängigen librsvg-Vergleich
(Vordergrund-IoU 0,9646). SVG und Messwerte liegen im Projekt.
[GitHub-Prüfungen und echter automatischer Mehrfachlauf](https://github.com/MobyDickDick/ImageConverter/actions/runs/45060595171).

Seit 22. November 2026 erhält jede Aufgabe einen eigenen Branch. Tests,
Testkonvertierungen und Benchmarks laufen ausschliesslich auf GitHub Actions.
Die Untersuchung von `AC0233_L.jpg` erklärt die unvollständige Modellauswahl,
die identische Suchfolge trotz verschiedener Seeds und einen Rendererfehler
bei diagonalen Farbverläufen. [Ursachen, Änderungen und GitHub-Prüfungen](docs/ac0233_seed_budget_2026-11-22.md).

`AC0160_M.jpg` wird mit unveränderter Beschreibung vollständig konvertiert:
eine unterteilte Raute mit parallelen Trennstrichen, Plus/Minus und Hintergrund-X.
Teilflächen gehören jetzt zum gemeinsamen Umriss; die Anpassung bestimmt
Proportionen, Strichbreiten und Grautöne aus dem jeweiligen Bild. Eine zentrale
Rasterrundung in der Randmessung ist ebenfalls behoben, damit exakt begrenzte
Hintergründe nicht unnötig verkleinert werden. Der echte GUI-Lauf und zwei
unabhängige Renderer bestehen; SVG und aktualisierter Server sind verfügbar.
[Ursachen, Variantenprüfungen und verbleibende Grenzen](artifacts/evaluation/partitioned_rhombus_2026-11-22/README.md).

`AC0222_L_sia.jpg` wird mit unveränderter Beschreibung vollständig konvertiert:
drei verbundene Ventildreiecke mit Grauverläufen, ein waagerechter Griff und ein
Quadrat mit beiden Diagonalen. Der Parser zählt jetzt auch „drei spitzen
Dreiecken“ korrekt. Unvollständige Quadratentwürfe werden verworfen; das neue
Projekt-SVG besteht die Bildprüfung mit zwei unabhängigen Renderern. Der lokale
Webserver ist aktualisiert, der Katalogeintrag besteht ebenfalls.
[Ursachen, Prüfungen und Grenzen](artifacts/evaluation/ac0222_three_wing_2026-11-22/README.md).

Gleich breite Ränder bestimmter Grundformen und ein eigener Grauverlauf je Form
werden jetzt als verbindliche Beschreibungsangaben gesucht und geprüft. Ein
altes SVG mit ungleichen Dreiecksrändern kann damit keinen neuen Versuch mehr
als bereits bestanden beenden. Der interne Renderer schliesst ausserdem alle
Polygonkonturen korrekt; bisher fehlte die letzte Konturkante in der Bewertung.
AC0204_L ist mit unverändertem Beschreibungstext neu gespeichert und besteht
MuPDF und den unabhängigen librsvg-Vergleich. Auch die freie GUI-Suche besteht.
[Ursachen, Prüfungen und Grenzen](artifacts/evaluation/scoped_paint_2026-11-22/README.md).
Der laufende Hintergrunddienst wurde nicht unterbrochen; den Webserver nach
seinem Abschluss neu starten, damit auch der GUI-Prozess die Änderungen lädt.

Sample-SVGs dürfen jetzt auch gedreht oder gespiegelt zum Original vorliegen.
Die gemeinsame Vorlagensuche prüft Drehungen über den ganzen Kreis, horizontale
und vertikale Spiegelungen sowie deren Kombination mit Skalierung und Verschiebung.
Freie Winkel werden nach einer groben Suche fein angepasst; alle Motivteile
bleiben zusammen. Beschreibung und Qualitätsgrenzen gelten auch nach der
Transformation. [Bedienung und Grenzen](docs/seed_and_simple_forms_2026-11-17.md#gedrehte-und-gespiegelte-samples).
Zum Aktivieren den Webserver nach Abschluss laufender Aufträge neu starten.

Die Einzelkonvertierung bietet jetzt eine **freie Grundformensuche mit fünf oder
zehn Minuten Budget**: zufällige Populationen, grosse Änderungen, Austausch und
Vertauschen ganzer Elemente sowie lokale Verfeinerung. Suchstände werden
automatisch gespeichert und mit gleichem Bild, Beschreibung und Seed fortgesetzt.
AC0204_L besteht damit die vollständige Prüfung; die gefundene Konstruktion ist
im Projekt gespeichert. Der neue Pfad hat einen begrenzten Sprachumfang und
garantiert keinen Erfolg bei jedem Motiv.
[Bedienung und Grenzen](docs/free_primitive_search_2026-11-22.md),
[Messungen und Tests](artifacts/evaluation/primitive_evolution_2026-11-21/README.md).

Der Startabbruch für `AC0201.jpg` ist behoben: Ein Kreis mit zwei symmetrischen
Innenlinien wird als vollständige Beschreibung ausgewertet. Die Beschreibung
wurde nach Zustimmung auf die senkrechte Symmetrieachse korrigiert. Ein echtes
Worker-Ergebnis ist gespeichert, bleibt aber wegen Vordergrund-IoU 0,836 statt
mindestens 0,85 als Entwurf mit Warnung eingestuft. Die Qualitätsgrenzen bleiben
unverändert. [Nachweis und offene Qualitätsgrenze](artifacts/evaluation/ac0201_circle_lines_2026-11-21/README.md).

Die gemeinsame Suchsteuerung **SEARCH-ROUTES-01** ist umgesetzt: Bildseed,
Deadline, tatsächliche Renderzahl und Rastercache bleiben über Modellwechsel,
Worker und Vorlagenneustart erhalten. Zwischenprüfungen bestätigen keinen
Gesamterfolg. `--search-budget` begrenzt jetzt alle Renderkandidaten je Bild;
der CLI-Standard beträgt 4.096 statt bisher 384 zusätzlichen Vorschlägen je
Modell. [Abnahme, Belege und verbleibende Grenzen](artifacts/evaluation/shared_search_context_2026-11-21/README.md).
Als nächstes folgt SEARCH-ROUTES-02: nach schlechten Entwürfen weitere passende
Modelle prüfen. Den Webserver nach Abschluss laufender Aufträge neu starten.

`AC0201_S_sia.jpg` wird mit unveränderter Beschreibung wieder erfolgreich
konvertiert. Die bestehende Zweiwegventil-Auswertung unterstützt jetzt auch
den quadratischen Motor samt beiden Diagonalen, Griff und verbundenen
Ventilflächen mit gemeinsamem Verlauf. Ungültige Konstruktionen ohne ein
einziges Rendering werden nicht mehr als Parameterstagnation gemeldet.
[Ursache, Worker-Prüfung und Grenzen](artifacts/evaluation/ac0201_square_valve_2026-11-21/README.md).

Die [Untersuchung der produktiven Suchpfade](artifacts/evaluation/search_routes_2026-11-21/README.md)
erfasst 60 Einstiegsfunktionen und unterscheidet gemeinsame Suchkerne von
19 eigenen Spezialoptimierern. Seed-Verbindungen für alte semantische Suchen,
Registrierungen ohne Portfolio und die Vorlagenausrichtung sind korrigiert.
Vorlagen protokollieren echte Renderfolgen und prüfen zusätzliche zulässige
Platzierungen. Der Bericht beschreibt die noch nötigen Adapter für eine
vollständige Umstellung; sämtliche Suchpfade sind damit noch nicht migriert.
Die weitere Umsetzung ist in [zwei offenen Folgepaketen mit Abnahmekriterien](docs/next_arbeitspakete_2026-11-21_gemeinsame_suchsteuerung.md)
und in der Aufgabenliste dokumentiert.

Die allgemeine Beschreibungsanpassung untersucht jetzt mehrere vom Seed
abhängige Startpunkte und misst die Farben der beschriebenen Formen am Original.
Ein geschrumpftes falsches Motiv kann nicht mehr allein durch den weissen
Hintergrund gewinnen. Der bisherige deterministische Pfad reproduzierte trotz
verschiedener Seeds dasselbe rote Rechteck. Der neue Vergleich prüft echte
Renderfolgen, Wiederholbarkeit und korrekt fehlgeschlagene GUI-Versuche.
[Ursache, Vergleichsbilder und Prüfstand](artifacts/evaluation/description_registration_search_2026-11-21/README.md).

`AC0701_L.jpg` wird mit unveränderter Beschreibung wieder erfolgreich konvertiert.
Quadrate mit Griff nach unten werden mit einer gemeinsamen Seitenlänge und
mittigem Griff angepasst. Der echte Lauf über den bereits laufenden Webserver
besteht die Qualitätsprüfung; das SVG ist im Projekt gespeichert.
[Ursache und Prüfungen](artifacts/evaluation/ac0701_square_handle_2026-11-21/README.md).

Das motorgetriebene Zweiwegventil mit horizontalen Ventilflächen und einer Kelle
mit Griff nach unten wird jetzt als vollständige Beschreibung ausgewertet:
ein Kreis, ein Griff und zwei an einer gemeinsamen Spitze verbundene Dreiecke.
Beide Ventilflächen teilen denselben Farbverlauf. Die Einzelkonvertierung von
`AC0201_M.jpg` besteht mit unverändertem Beschreibungstext die Qualitätsprüfung;
die bisherige unvollständige Kreisvorlage wird verworfen. Der laufende Webserver
muss nach Abschluss anderer Arbeiten neu gestartet werden.
[Ursache, Ergebnis und Prüfungen](artifacts/evaluation/ac0201_motor_valve_2026-11-21/README.md).

Vorhandene SVGs lassen sich in der Einzelkonvertierung jetzt als Bauteile
zusammensetzen: je eine Zeile `SVG-Bauteil: DATEINAME.svg` im Beschreibungsfeld.
Position und proportionale Skalierung werden automatisch gesucht oder explizit
vorgegeben. Die Bildprüfung bleibt verbindlich; die Bauteilauswahl bleibt manuell.
Native Beschriftungen werden bei Bedarf in Grösse und Position angepasst;
die Quelldateien, Beschriftung und Schriftart bleiben erhalten. AC0152_L
besteht mit angepasstem M in der Ausgabe, vermessenen sichtbaren
Bauteilgrenzen und einer abschliessenden Feinplatzierung am Gesamtbild.
`SVG-Bauteil: AC1002_L.svg hinter AC0151_L.svg` legt den Motor hinter die Röhre.
Ohne Ebenenvorgabe vergleicht die Suche auch Zeichenreihenfolgen. Überlappende
Stellen werden zusätzlich lokal geprüft; der übermalende Griff wird damit
erkannt und durch die passende Überdeckung korrigiert.
[Bedienung, Prüfungen und Grenzen](docs/svg_component_reuse.md).

Die ursprüngliche Bildgrösse ist jetzt eine feste Grenze für die SVG-Ausgabe.
Überstehende Flächen und Konturen werden vor dem Abschneiden gemessen; das
gesamte Motiv wird bei Bedarf verschoben oder proportional eingepasst.
Vorschau, Pixelprüfung und Export verwenden dieselbe begrenzte Geometrie.
Es werden dafür keine beschriebenen Elemente ergänzt oder entfernt.
[Nachweis am gemeldeten Pumpensymbol und Prüfungen](artifacts/evaluation/canvas_bounds_2026-11-21/README.md).

Ein unpassendes vorhandenes SVG blockiert den Konvertierungsstart nicht mehr:
Die Vorlage wird verworfen und das Bild mit der normalen Beschreibungssuche neu
konvertiert. Formnennungen mit mehreren Adjektiven (etwa „kontrastierendes
gefülltes Dreieck“) werden vollständig gezählt. Erwartbare Eingabefehler liefern
eine verständliche Diagnose statt eines Python-Tracebacks. Die entfernte zweite
Rasterrekonstruktion bleibt ausgeschaltet.
[Ursache und Prüfung des gemeldeten Startabbruchs](artifacts/evaluation/template_start_regression_2026-11-21/README.md).

Seit 21. November 2026 gilt die **Beschreibung als vollständige Elementliste**.
Die zweite Rasterrekonstruktion ist aus Einzelkonvertierung, CLI, Vorlagenanpassung
und Plan-B-Prüfläufen entfernt. Es gibt keine zusätzlichen Restlinien,
automatisch geladenen Ersatzvorlagen oder Platzhalter-SVGs mehr.
Vorhandene Vorlagen dürfen nur mit passender Elementliste als Ganzes ausgerichtet
werden. Fehlende oder zusätzliche erkannte Elemente verhindern auch die Ausgabe
eines fehlgeschlagenen SVG-Entwurfs. Nicht auswertbare Beschreibungen bleiben
ungenügend; der Parser unterstützt weiterhin nur einen begrenzten Wortschatz.

Der historische Vergleich widerlegt eine allgemeine Verschiedenheit der
Fehlversuche: Von 950 Paaren mit gleichen Eingabepixeln und gleichem
Beschreibungstext sind 291 SVG-Paare byteidentisch, davon 283 trotz verschiedener
Seeds. Neue Wiederholungen speichern zusätzlich einen Bildvergleich zum vorherigen
Ergebnis. Unterschiedliche Resultate allein belegen keine Generalisierung.
[Umstellung, Messverfahren, Nachweise und Grenzen](artifacts/evaluation/description_only_2026-11-21/README.md).
Den laufenden Webserver nach Abschluss laufender Aufträge neu starten.

Die nachfolgenden Einträge dokumentieren frühere Änderungen. Aussagen zur
zusätzlichen Rasterrekonstruktion sind durch die obige Regel abgelöst.

Beschriebene Grundformen werden jetzt mit numerischer Geometrietoleranz geprüft:
Geraden dürfen keine Knicke oder Anhängsel besitzen, Rechtecke brauchen rechte
Winkel, Quadrate zusätzlich gleiche Seiten und Rauten gleiche Seiten. Gestreckte
Kreise gelten als Ellipsen. Die gemeinsame Prüfung gilt auch für Vorlagen und
Nachbesserungen. Das gemeldete schmale Verlaufspanel wird mit einem echten,
ungefüllten Kreis rekonstruiert; Quadratvarianten behalten einen gemeinsamen
Grössenparameter für beide Diagonalen des Quadrats.
[Ursache, Ergebnisvergleich und Grenzen](docs/exact_geometric_forms_2026-11-18.md).

Explizite Randmittelpunkte werden jetzt als gemeinsame geometrische Bezüge
ausgewertet. Verlauf und Linienausrichtung können unabhängig kombiniert werden;
gemeinsame Endpunkte und verlangte Symmetrie bleiben auch nach der Nachbesserung
verbindlich. [AC0150_1: Ursache, neuer GUI-Lauf und Grenzen](docs/anchor_relations_2026-11-17.md).

Vorlagen können jetzt dieselben vollständigen Rasterrekonstruktionen wie eine
frische Konvertierung ausprobieren. Verdeckte Rautenspitzen werden aus ihren
Seiten rekonstruiert; parallele Diagonalstriche werden einzeln am Rechteck
begrenzt. Ein realer M-Vorlagenlauf verbessert den Pixelfehler von 0.00243 auf
0.00045. [Ursachen, Vergleich und verbleibende Grenzen](docs/structural_reconstruction_2026-11-17.md).

Der gewählte Seed steuert jetzt auch die Vorlagensuche, frühe Parameterprüfungen
und neue Geometrievorschläge. Eine Vorlage erhält die volle Profilzeit und sichert
verbesserte Zwischenstände während der Suche. Die gemeinsame Auswahl bevorzugt
einfache native Formen und kann Fragmentgruppen zusammenführen; klar beschriebene
Formanzahlen begrenzen zusätzliche Stückelung.
[Seeds, Suchintensität und einfache Formen](docs/seed_and_simple_forms_2026-11-17.md).

Die Standardsuche erweitert jetzt motivunabhängig ihren Konstruktionsraum:
Sie kann Objekte entfernen, einzeln verschieben und skalieren, Überlagerungen
gemeinsam verwerfen, die Zeichenreihenfolge ändern und neu aufbauen.
Stagnierende Parameterstrategien werden nicht mehr zum Füllen der Mindestzeit
reaktiviert. Das Kandidatengedächtnis gilt über Suchrunden hinweg. CLI,
Stapelverarbeitung, Vorlagenanpassung und GUI-/Plan-B-Nachbesserung verwenden
dieselbe Fortsetzung. Ein nur knapp bestandener Bildvergleich friert die Suche
nicht mehr sofort ein. Nach Abschluss laufender Aufgaben den Webserver neu
starten. [Verhalten, Grenzen und Prüfungen](docs/general_search_expansion_2026-11-16.md).

Schmale graue Verlaufspanels mit einer innen ausgesparten Diagonale und einem
umrandeten Quadrat im Zentrum werden aus dem Originalraster rekonstruiert.
Die vollständige Raute und der helle Innenstreifen werden zusätzlich geprüft,
auch bei vorhandenen Sample-SVGs. Dadurch wird ein fehlerhaftes gespeichertes
Ergebnis trotz bestandener globaler Pixelprüfung erneut bearbeitet.
AC0140_L ist neu konvertiert und im Projekt gespeichert. Nach Abschluss laufender
Hintergrundaufgaben den Webserver neu starten, damit auch die Beschriftungen alter
Ergebnisse erneut geprüft werden. [Vergleich und Prüfbelege](artifacts/evaluation/hollow_cross_panel_2026-11-16/README.md).
Die [Nachprüfung des Plan-B-Exports](artifacts/evaluation/hollow_cross_plan_b_2026-11-16/README.md)
ergänzt verschobene Motive auf grösseren Zeichenflächen und die Wiederherstellung
bereits archivierter Eingaben. Alle 17 unveränderten Fälle bestehen jetzt.

In der **Konvertierungsqualität** öffnet ein Klick auf die Qualitätsbezeichnung
(zum Beispiel **Rastergates verfehlt**) das betreffende Original mit seiner
gespeicherten Beschreibung in der Einzelkonvertierung. Dort lässt sich ein neuer
Versuch starten. Zum Aktivieren genügt es, die Katalogseite neu zu laden.

Bei ausbleibendem Fortschritt gibt die native SVG-Nachbesserung einen weiterhin
schlechten Fit nach 96 neuen Renderings ohne mindestens ein Prozent Verbesserung
zur erneuten Strukturprüfung zurück. Ein erfolgloser Parameterabschnitt endet
spätestens nach 288 neuen Renderings. Andere Verlaufsachsen, unabhängig angepasste
Breite/Höhe und ausgerichtete Linien werden als eigene Konstruktionen verglichen.
Der Seed bestimmt ihre Reihenfolge; identische geprüfte Vorschläge werden innerhalb
der Bildsuche ausgelassen. Ein anderer Seed kann zum gleichen guten Ergebnis führen.
Gerahmte Verlaufsflächen mit parallelen Innenlinien werden zusätzlich direkt aus
Rahmen, Farbprofil und einzelnen Balken des Rasters rekonstruiert.

Plan-B-Fälle nutzen nach einem unzureichenden ersten CLI-Ergebnis dieselbe native
Vektorsuche wie die Einzelkonvertierung, innerhalb des bisherigen Zeitlimits und
ohne Zugriff auf Referenz-SVGs. Verschobene dünne Rahmen werden über zwei benachbarte
Pixel vermessen. Historische Workbench-Ergebnisse bleiben erhalten; ein neuer Lauf
verwendet die Korrektur. Siehe [Prüfnachweis](artifacts/evaluation/search_reconsideration_2026-11-15/README.md).

In der **Konvertierungsqualität** können Bilder über die Checkbox **Löschen**
markiert und mit **Markierte Bilder löschen** aus dem Katalog entfernt werden.
Die Auswahl bleibt beim Filtern und Blättern erhalten. Vorher laufende
Qualitätsprüfungen und den Hintergrunddienst stoppen. Originalbilder samt
Katalogkopien landen in `artifacts/deleted_samples/<Vorgang>/`; SVGs,
Beschreibungen und historische Prüfbelege bleiben erhalten. Zum Wiederherstellen
die Bilder an ihre bisherigen Positionen zurücklegen und die Qualitätsliste
aktualisieren. Nach dem Codeupdate den Webserver neu starten und die Seite neu laden.

Die lokale [Bilderkennung](docs/image_recognition.md) erkennt bekannte Bildinhalte
auch unter anderen Dateinamen und erstellt Vorschläge für einzelne einfache
Grundformen. Bei leerer Beschreibung startet sie nach der Bildauswahl automatisch;
**Bild erkennen** zeigt zusätzlich ähnliche geprüfte Original-/SVG-Paare.
Unsichere Beschreibungen werden erst durch **Beschreibung übernehmen** verwendet.

**Beschreibung am Bild prüfen** vergleicht den sichtbaren Text mit der lokalen
Grundformerkennung und zeigt konkrete Abweichungen bei Form, Flächenfarbe,
Rand und Hintergrund. Beim Laden und Speichern läuft diese Prüfung automatisch.
Komplexe Motive und nicht unterstützte Aussagen bleiben ausdrücklich ungeprüft;
eine Übereinstimmung bestätigt nur die prüfbaren Angaben. Textänderungen
kennzeichnen ältere Befunde als veraltet. Nach dem Update den Webserver nach
laufenden Konvertierungen neu starten und die Browserseite neu laden.

Änderungen im Beschreibungsfeld werden automatisch und über **Text speichern**
gesichert, auch ohne Konvertierungsstart. Die Rückmeldung unter dem Feld bestätigt
das Speichern. Bei identischem Katalogoriginal wird genau dessen Beschreibung
in beiden XML-Tabellen ersetzt; Katalogansicht und spätere Konvertierungen lesen
die Korrektur ein. Andere Grössenvarianten behalten ihre eigenen Beschreibungen.
Abgeschlossene Konvertierungen bleiben als bisheriger Prüfstand erhalten;
eine Textänderung erstellt einen neuen bearbeitbaren Auftrag.
Nach dem Codeupdate laufende Konvertierungen abschliessen, den Webserver neu
starten und die Browserseite neu laden.

Die Bildbeschreibung unterstützt die Vorgabe **„Alle Linien sind gleich breit“**,
auch als „Alle Linien haben die gleiche Strichstärke“ oder „Einheitliche
Linienstärke“. Vektoraufbau und Sample-Anpassung koppeln dafür die Breiten von
SVG-Konturen und schmalen rechteckigen Linien (Seitenverhältnis über 3:1).
Die endgültige Beschreibungsprüfung berücksichtigt Gruppen, Skalierung,
geerbte Attribute und einfache SVG-Stile. Bildvergleich und Qualitätsgrenzen
bleiben verbindlich; bei widersprüchlichen Vorgaben bleibt ein Entwurf offen.
Ohne diese Angabe werden Strichstärken weiterhin unabhängig angepasst.
Beliebige Bedingungen in Freitext werden noch nicht allgemein verstanden.
Ausnahmen wie „ausser der roten Linie“ werden als noch nicht unterstützte
Vorgabe gemeldet.
Gefüllte Freiformpfade lassen keine Strichstärke erkennen; nicht unterstützte
Transformationen von Kurven können unter dieser Vorgabe nicht bestätigt werden.

Bei Einzelkonvertierungen zeigt das Feld **Seed** einen zufällig vorbelegten
Wert. Er lässt sich vor dem Start bearbeiten oder mit **Neu würfeln** ersetzen.
Der verwendete Seed wird im Auftrag gespeichert und beim erneuten Auswählen
wieder angezeigt. Für einen weiteren Versuch kann derselbe Wert übernommen werden.

Die Weboberfläche nutzt nach einem fehlgeschlagenen oder unvollständigen ersten
Versuch die verbleibende Profilzeit für einen elementweisen Vektoraufbau
(45/120/240 Sekunden insgesamt). Verbesserte Zwischenstände erscheinen bereits
während der Suche. Beim Zeitlimit oder Abbrechen bleibt der beste vorhandene
Vektorentwurf erhalten. Widersprüche zwischen Bild und Beschreibung werden als
Warnung angezeigt; ein eingebettetes Originalbild gilt weiterhin nicht als
Vektorisierung. Ein eigenständiges SVG, das den Bildvergleich und die expliziten
Beschreibungsprüfungen besteht, gilt auch aus diesem Suchpfad als erfolgreich.
Die Suche endet dann vorzeitig; eine zusätzliche Modellfreigabe ist dafür nicht
erforderlich. Bereits abgeschlossene Vektoraufbau-Ergebnisse werden beim
Serverneustart erneut geprüft und entsprechend eingestuft.
Siehe [Prüfnachweis](artifacts/evaluation/gui_element_recovery_2026-11-14/README.md).

Unter **Direkt vergleichen** schaltet **Zwischenergebnisse anzeigen** die laufende
SVG-Vorschau ein oder aus. Die Checkbox ist standardmässig aktiviert, lässt sich
auch während der Konvertierung umschalten und merkt sich die Auswahl im Browser.
Beim Start öffnet sich zusätzlich ein separates **Suchversuche**-Fenster. Dort
laufen alle gerenderten nativen SVG-Versuche schnell der Reihe nach durch,
auch schlechtere, leere und verworfene Varianten aus Suche, Sample-Anpassung
und Nachbesserung. Tempo und Pause lassen sich ändern; **Zum aktuellen Versuch**
überspringt auf Wunsch den Rückstand. Die Versuche bleiben lokal beim Auftrag
gespeichert und lassen sich über **Versuchsfenster öffnen** erneut abspielen.
Falls der Browser das Fenster blockiert, lokale Pop-ups erlauben und diesen
Knopf anklicken. Im Hauptfenster erscheint weiterhin etwa jede Sekunde der beste
Zwischenstand. Ohne Häkchen erscheint nur das Endergebnis. Zwischenstände sind
noch nicht abschliessend qualitätsgeprüft.

[Form- und Farbreferenzen](docs/similarity_references.md) lassen sich direkt in
der Bildbeschreibung kombinieren: `Form ähnlich wie …`, `Farben ähnlich wie …`
oder `Farbverlauf ähnlich wie …`. Eigene Angaben und unterstützte Ausnahmen
haben Vorrang; die genaue Anpassung und Qualitätsprüfung erfolgen am aktuellen Bild.

Die [mehrstufige Freiform-Konvertierung](docs/piecewise_contour_conversion.md)
rekonstruiert Verlaufskreise und davorliegende Konturformen mit lokal angepassten,
glatt verbundenen Bézier-Abschnitten. Grössenvarianten können dafür gezoomt,
verschoben und gemeinsam ausgewertet werden. Die drei hautfarbenen Handbilder
bestehen die Pixelprüfungen mit beiden Renderern; eine graue Kleinvariante
bleibt wegen der lokalen Topologieprüfung offen.

Die [DLG0016-Korrektur](artifacts/evaluation/inset_panel_2026-11-14/README.md)
ersetzt die falsche Pfeilbeschreibung durch das gerundete graue Verlaufspanel
mit rechts abgeschnittenem weissem Innenfeld. Die native Rekonstruktion besteht
die unveränderten Pixelprüfungen mit MuPDF und librsvg.

Die [Kategorien-Kollektion](docs/category_collection.md) im lokalen Webserver
stellt je ein Original aus allen 15 geometrischen Kategorien bereit:
einzeln laden und konvertieren, Fortschritt erhalten und bestandene Ergebnisse
direkt als erweiterte Plan-B-Aufgabe übernehmen. Für 14 Kategorien gibt es
bereits gespeicherte Rasterbelege; Kurven/Röhren bleiben als offener Fall dabei.

Die [neue geometrische Klassenbildung](docs/catalog_geometry_classes_2026-11-13.md)
ordnet alle 1.781 nicht reservierten Katalogbilder anhand ihrer Originalbilder ein.
Die vollständige Sichtprüfung korrigiert 586 frühere Zuordnungen. Beobachtete
Unterformen, vorhandene Teilmodelle und ihre Grenzen bleiben erkennbar.
Die Web-Katalogansicht bietet Klassenfilter und Export.
Die Einteilung ist kein Nachweis von 1.781 erfolgreichen Konvertierungen.

Ein [unabhängiger Objekt- und Relationsprüfer](docs/next_arbeitspaket_2026-11-13_fallback_checker.md)
prüft jetzt vollständige native Einzelprimitivannotationen ohne Runtime-Markierungen.
Fünf synthetische Transformationsszenen bestehen; alle 60 Fehlerkontrollen werden
zurückgewiesen, darunter 15 mit unveränderten Rasterbildern. Der Prüfer ist separat
eingefroren. Frühere Ausgaben mit geteilten Gestängelinien und zusätzlichen Strichen
bleiben unter diesem strikten Vertrag unzertifiziert; Segmentäquivalenz,
Kurvenabdeckung und menschlicher Annotationsaudit sind offen. Reale Reserven bleiben gesperrt.

Der [Fallback komponiert native Objektgruppen in vorhandene Szenen](docs/next_arbeitspaket_2026-11-13_fallback_composition.md):
hinzufügen, entfernen und atomar ersetzen, richtige Kontextobjekte erhalten.
Sechs eingefrorene synthetische Szenen bestehen mit beiden Renderern, ebenso
sechs echte CLI-Prüfungen; alle 30 beschädigten Gegenproben werden abgelehnt.
Allgemeine unabhängige Semantik und reale Familienabnahmen bleiben offen.

Der [Fallback erkennt jetzt native Pfeil- und Gelenkgruppen](docs/next_arbeitspaket_2026-11-12_fallback_groups.md)
mit einzeln geprüften Köpfen, Diagonalen, Anschlüssen und Gelenken. Auf vier
bekannten Auditfällen steigen die echten CLI-Pixel-/Detailabnahmen bei gleichen
Budgets von 1/4 auf 3/4; MuPDF und librsvg bestätigen beide neuen Verbesserungen.
16 synthetische Varianten bestehen und 33 beschädigte Einzelteilkontrollen
werden zurückgewiesen. Beliebige Gruppenkomposition und vollständige
Semantik bleiben offen; neue reale Reserven bleiben gesperrt und ungetestet.

Die [Plan-B-Workbench](docs/plan_b_workbench.md) ergänzt die lokale Weboberfläche:
SVG laden, Original und 16 Varianten vorbereiten, zurückkonvertieren und
Eingabe/Ergebnis/Differenz vergleichen. Wiederholbare Versuche, Messdaten,
Notizen und Diagnoseartefakte bleiben lokal erhalten und sind exportierbar.
Start über `startWebServer.cmd` → **Plan-B-Workbench**.

Der [gemeinsame P0-Struktursuchweg verbindet jetzt gerundete äußere Verlaufsrechtecke](docs/next_arbeitspaket_2026-11-06_rounded_parent.md)
mit gemischten Kindern, Überdeckungsgruppen und einzelnen Formen. Zwölf
unveränderte synthetische CLI-Fälle verbessern sich von 0/12 auf 12/12;
Zusatzseed und gekoppelte Variantenkohorte bestehen 12/12 beziehungsweise 17/17.
Elternradien und vier lokale Ecken werden am Originalraster geprüft.
Die dabei entdeckte [Rendererabweichung ist korrigiert und unabhängig abgesichert](docs/next_arbeitspaket_2026-11-06_rounded_renderer.md).
Die Nachprüfung vom 10.11.2026 besteht 41/41 unabhängige synthetische CLI-Fälle
und weitere 12/12 für den neuen CI-Job; beide Renderer bestätigen alle
212 Elternecken. Historische MuPDF-Raster bleiben als eigener Prüfstand erhalten.
Als Nächstes folgen [angeschnittene Elternrechtecke](docs/next_arbeitspaket_2026-11-07_clipped_rectangular_parent.md);
die reale Gesamtabnahme bleibt offen.

Der [gemeinsame P0-Struktursuchweg unterstützt jetzt auch rechteckige Verlaufsflächen](docs/next_arbeitspaket_2026-11-05_rectangular_parent.md)
mit gemischten Kreis-/Rechteckkindern, Überdeckungsgruppen und einzelnen Formen.
Zwölf identische synthetische CLI-Fälle verbessern sich von 0/12 auf 12/12;
ein Zusatzseed besteht 12/12 und die gekoppelte Variantenkohorte 17/17.
Gerundete Elternrechtecke sind im Folgepaket ergänzt; angeschnittene
Elternrechtecke sowie die reale Gesamtabnahme bleiben offen.

Die [P0-Komposition von Überdeckungsgruppen und einzelnen Formen](docs/next_arbeitspaket_2026-11-04_mixed_topology.md)
verbindet beide Anordnungen im gemeinsamen Verlaufsszenenweg. Zwölf identische
synthetische CLI-Fälle verbessern sich von 0/12 auf 12/12; ein Zusatzseed besteht
12/12 und die gekoppelte Variantenprüfung 17/17. Die reale Gesamtabnahme bleibt offen.

Die [P0-Wiederverwendung nativer Strukturvorschläge](docs/next_arbeitspaket_2026-10-31_proposal_reuse.md)
vermeidet wiederholte Kreis-/Konturvermessung identischer beobachteter Gruppen.
Zwölf gepaarte CLI-Ausgaben bleiben bytegleich und bestehen sämtliche Gates;
die mediane überwachte Prozesszeit sinkt lokal von 2,60 auf 1,84 Sekunden.
Die allgemeine Strukturkomposition und reale Familienabnahme bleiben offen.

Die [Korrektur des gerahmten Helligkeitsverlaufs](artifacts/evaluation/framed_panel_brightness_v1/README.md)
registriert das helle Band und die dunklen Endbereiche anhand des Rasterprofils.
Bei AC0VR2_M sinkt der quadratische Pixelfehler um 98 Prozent; der vollständige
GUI-Lauf prüft 178 Kandidaten und besteht auch die unabhängige librsvg-Abnahme.

Der [P0-Teil für angeschnittene Verlaufskreise](docs/next_arbeitspaket_2026-10-30_clipped_parent.md)
rekonstruiert äußere Kreise aus ausreichend sichtbaren Bögen am Bildrand.
Die drei bekannten Randfehler verbessern sich auf identischen Rasterbytes
von 0/3 auf 3/3; die vollständige Variantenkohorte besteht 17/17 und zwölf
zusätzliche Kanten-/Eckfälle 12/12. Kinder und Qualitätsgrenzen bleiben verbindlich.

Die [AC0835- und Wiederholungsprüfung](artifacts/evaluation/short_label_retry_v1/README.md)
aktiviert die rastergestützte Kurztextsuche auch für gewöhnliche Kreis-/Textbeschreibungen
und passt die Schriftbreite unabhängig von der Höhe an. Alle drei Grössen bestehen
zwei frische CLI-Läufe unter neutralen Dateinamen und die unabhängige librsvg-Prüfung.
Die GUI speichert für jeden neuen Versuch einen frischen Suchseed und meldet bei
Entwürfen, ob zusätzliche Kandidaten geprüft wurden oder dieselbe Lösung wiederkehrt.

Der [SVG-Textbaselinefehler](docs/next_arbeitspaket_2026-10-28_svg_text_baseline.md)
ist für neue Textausgaben und die sechs AC0721-Archivpaare korrigiert.
Echte CLI und unabhängige librsvg-Abnahme bestehen jeweils 6/6; tatsächliche
Glyphengrenzen werden gegen Originalpixel geprüft. Andere historische
Textfehler und der bekannte interne AC0721_L-IoU-Folgepunkt bleiben offen.

Der [P0-Teil für getrennte Überdeckungsgruppen](docs/next_arbeitspaket_2026-10-28_overlap_groups.md)
verbindet zwei bis vier Gruppen im gemeinsamen Kreis-/Rechtecksuchweg. Zwölf
identische synthetische CLI-Fälle verbessern sich von 0/12 auf 12/12;
Drei-/Vier-Gruppen-Kohorten bestehen jeweils 12/12, Varianten 14/17.
Angeschnittene Elternformen und die unabhängige reale Gesamt-Abnahme bleiben offen.
Die [AC0721-Textdiagnose](docs/known_issue_2026-10-28_svg_text_baseline.md)
dokumentiert die inzwischen behobene Abweichung zwischen Prüfrenderer und SVG-Anzeige.

Der [P0-Teil für dünne Kontur-Tiefenbelege](docs/next_arbeitspaket_2026-10-27_thin_rim_depth.md)
nutzt die geometrische Randdeckung vorhandener Rasterpixel, wenn ein schmaler
Prüfstreifen zwischen Pixelzentren liegt. Zwölf identische synthetische
CLI-Fälle verbessern sich von 11/12 auf 12/12; Zusatzseed und Varianten bestehen
12/12 und 17/17. Die allgemeine Struktursuche und reale Gesamt-Abnahme bleiben offen.

Die [Korrektur für GitHub-Issues #1909 und #1999](artifacts/evaluation/valley_panel_issue_v1/README.md)
beschreibt grüne V-Panels eigenständig und erweitert den vorhandenen Dachlinien-Fit
um die Spitze unten. Beide ursprünglichen Seeds und ein Zusatzseed bestehen
jeweils 17/17 CLI-Fälle; sechs unabhängige Farb-/Größenfälle und drei Katalog-JPEGs
bestehen ebenfalls bei unveränderten Qualitätsgrenzen.

Die [vollständige Korrektur für GitHub-Issue #1980](artifacts/evaluation/axial_panel_issue_v1/README.md)
repariert den rosa Referenzverlauf, hinterlegt eine eigenständige Beschreibung
und rekonstruiert konturlose Rechtecke mit einem begrenzten nativen Verlaufsmodell.
Beide Seeds bestehen 17/17 CLI-Fälle; acht unabhängige Farb-/Größen-/Achsenfälle
bestehen ebenfalls. Die ursprüngliche Vorbereitungsevidenz bleibt erhalten.

Die [Korrektur für GitHub-Issue #2004](artifacts/evaluation/arrow_pair_issue_v1/README.md)
erhält CSS-definierte Schäfte im Prüfraster und rekonstruiert zwei beobachtete
Pfeile mit optionaler Querlinie als native SVG-Formen. Die widersprüchliche
AC0022-Beschreibung ist anhand des SVGs und Katalog-JPEGs korrigiert.

Die [Issue-Bearbeitung vom 25. Oktober](artifacts/evaluation/issue_backlog_v1/README.md)
inventarisiert 92 offene GitHub-Issues und korrigiert verschobene, eng beschnittene
Verlaufspanels aus #1966, #1969 und #2030. Die unveränderten CLI-Grenzen werden
bei allen drei Originalen und ihren 48 Varianten bestanden (51/51 statt 45/51).

Der [P0-Teil für gleichfarbige überlappende Instanzen](docs/next_arbeitspaket_2026-10-24_same_paint.md)
nutzt sichtbare helle Konturen zur Instanztrennung und Prüfung der Zeichenreihenfolge.
Zwölf identische synthetische CLI-Eingaben verbessern sich von 0/12 auf 12/12;
ein weiterer Seed besteht 12/12, die Variantenprüfung 16/17.
Die allgemeine Struktursuche und unabhängige reale Abnahme bleiben offen.

Der [P0-Teil für gemischte Instanz-/Inselgruppierungen](docs/next_arbeitspaket_2026-10-24_island_groups.md)
rekonstruiert mehrere gleichfarbige Objekte, deren Füllungen durch Überdeckung
jeweils in sichtbare Inseln zerfallen. Zwölf unveränderte synthetische CLI-Fälle
verbessern sich von 0/12 auf 12/12. Die unabhängige reale Gesamtaufgabe bleibt offen.

Der [P0-Teil für wiederholte Füllfarben](docs/next_arbeitspaket_2026-10-24_repeated_fill.md)
ergänzt alternative Instanzzerlegungen im gemeinsamen Kreis-/Rechtecksuchweg.
Zwölf synthetische CLI-Fälle mit sechs Kindern, Rundung und hellen Konturen
verbessern sich von 0/12 auf 12/12. Die unabhängige reale Gesamtaufgabe bleibt offen.

Die [CI-Diagnose](docs/plan_b_ci_diagnostics_2026-10-24.md) reproduziert einen
aktuellen GitHub-Originalfehler lokal mit identischen Messwerten. Künftige
Plan-B-Läufe bewahren vollständige Debug-Artefakte und die Toolchain 14 Tage.
Der neue [P0-Teil für helle Kreisränder](docs/next_arbeitspaket_2026-10-24_circle_rims.md)
verbessert zwölf synthetische CLI-Fälle von 0/12 auf 12/12; zusätzliche 12/12
und 17/17 gekoppelte Plan-B-Fälle bestehen. Die reale Gesamtaufgabe bleibt offen.

Die [gemischte Überdeckungskomposition](docs/next_arbeitspaket_2026-10-24_mixed_overlap.md)
verbindet native Kreis- und Rechteckkinder im gemeinsamen P0-Struktursuchweg.
Zwölf vorab gesicherte synthetische CLI-Fälle verbessern sich von 0/12 auf 12/12.
Die offenen Aufgaben stehen in der [absteigenden Rangliste](docs/task_priority_2026-10-24.md).
Die unabhängige reale Gesamtaufgabe bleibt offen.

Die [beobachtete Überdeckungsreihenfolge](docs/next_arbeitspaket_2026-10-24_depth_graph.md)
erweitert den vorhandenen P0-Strukturweg auf fünf bis acht unterscheidbare
Rechteckkinder. Zwölf unveränderte synthetische Sechs-Kinder-Fälle verbessern
sich über die echte CLI von 0/12 auf 12/12. Die gekoppelte Plan-B-Prüfung
besteht 17/17; weitere Primitive und unabhängige reale Übertragung bleiben offen.

Die [P0-Erweiterung auf drei und vier Schichten](docs/next_arbeitspaket_2026-10-24_multilayer_cleanup.md)
verbindet weitere beobachtete Rechteckinstanzen mit Rundung und hellen Konturen
im vorhandenen Struktursuchweg. Reproduzierbare Szenentests laufen über
`python -m tools.run_seeded_scene_check evaluate_overlap_composition --seed 927381 --children 4 --rounded --outlines`.
Sie bewahren den Seed und entfernen ihre Arbeitsdaten auch nach Fehlern.

Die [Konturen bei Überdeckung](docs/next_arbeitspaket_2026-10-24_overlap_outlines.md)
verbinden helle Konturen mit zwei teilweise überlappenden Rechteckkindern,
wahlweise mit gerundeten Ecken. 24 vorab gesicherte synthetische CLI-Fälle
verbessern sich von 0/24 auf 24/24; weitere 24 Fälle und die gekoppelte
17-Fälle-Plan-B-Prüfung bestehen. Weitere Instanzen/Schichten und unabhängige
reale Familienabnahme bleiben im übergeordneten P0-Paket offen.

Die [Kombination von Rundung und Überdeckung](docs/next_arbeitspaket_2026-10-24_rounded_overlap.md)
ergänzt zwei teilweise überlappende gerundete Rechteckkinder im vorhandenen
Verlaufskreis-/Struktursuchweg. Zwölf eingefrorene synthetische CLI-Fälle
verbessern sich von 0/12 auf 12/12; zwölf zusätzliche Fälle und 17/17 gekoppelte
Plan-B-Varianten bestehen. Konturen bei Überdeckung, weitere Schichten und die
unabhängige reale Familienabnahme bleiben offen.

Die [geordnete Überdeckungssuche](docs/next_arbeitspaket_2026-10-23_overlap_composition.md)
verbindet zwei teilweise überlappende native Rechteckkinder mit dem vorhandenen
Verlaufskreis-/Struktursuchweg. Zwölf eingefrorene synthetische CLI-Fälle
verbessern sich von 0/12 auf 12/12; zwölf zusätzliche Fälle und 17/17 gekoppelte
Plan-B-Varianten bestehen. Überdeckung mit Rundung/Konturen und unabhängige
reale Abnahme bleiben offen.

Die [gerundete Restbildkomposition](docs/next_arbeitspaket_2026-10-23_rounded_composition.md)
verbindet native Eckradien mit mehreren Rechteckkindern und der vorhandenen
Struktursuche im Verlaufskreis. Zwölf eingefrorene synthetische CLI-Fälle
verbessern sich von 0/12 auf 12/12; zwölf zusätzliche Fälle und 17/17 gekoppelte
Plan-B-Varianten bestehen. Überdeckung und unabhängige reale Abnahme bleiben offen.

Die [Aufteilung verbundener Restbildkomponenten](docs/next_arbeitspaket_2026-10-23_component_splits.md)
ergänzt Split als weitere Strukturhypothese: Die echte CLI verbessert sich
auf 20 unveränderten synthetischen Entwicklungsfällen von 8/20 auf 20/20.
Zwölf zusätzliche Fälle bestehen 12/12, eine gekoppelte Plan-B-Vorlage mit
16 Varianten 17/17. Die Qualitätsgrenzen und 379 Archivpaare bleiben erhalten.
Breitere Komposition und unabhängige reale Familienabnahme bleiben offen.

Die zuvor eingeführten [nativen Strukturoperatoren](docs/next_arbeitspaket_2026-10-23_structure_operators.md)
kombinieren jetzt Instanzen aus mehreren Restbildzerlegungen und prüfen
Add/Remove/Replace unter demselben Bildbudget. Acht vorab festgelegte synthetische
CLI-Fälle verbessern sich von 0/8 auf 5/8; unabhängige reale Übertragung und
die breitere Rundungs-/Überdeckungskomposition bleiben offen.

Die [fortsetzbare Struktursuche](docs/next_arbeitspaket_2026-10-23_structure_scheduler.md)
verteilt das gemeinsame Bildbudget jetzt zwischen alternativen Restbildzerlegungen.
Eine schlechte erste Anpassung blockiert weitere Vorschläge nicht mehr;
die echte CLI-Wiederholung besteht weiterhin 7/9 bekannte Entwicklungsfälle.
Die breitere Komposition und unabhängige reale Übertragung bleiben offen.

Die [Schwächenprüfung vom 23. Oktober](docs/weakness_review_2026-10-23.md)
priorisiert strukturelle Exploration und Komposition vor weiteren
Einzelfallpfaden. Der erste Entwicklungsschritt probiert alternative
Restbildzerlegungen im vorhandenen Verlaufsszenenweg und erlaubt generische
getrennte Rechteckgruppen. Vollständige Struktursuche und neue unabhängige
reale Familienabnahmen bleiben offen; die Arbeitspakete sind neu gewichtet.

Die [erneute reale Übertragungsprüfung](docs/next_arbeitspaket_2026-10-22_real_scene_transfer.md)
scheitert mit unverändertem Algorithmus an zwei neuen Zusammensetzungen (0/2).
Der gemeinsame Verlaufsszenenweg unterstützt noch keine überlappenden gerundeten
Rechtecke oder vier getrennte Kinder. Die positive Familienabnahme bleibt offen;
beide Fehlversuche und ein unabhängiger Nachprüfer sind dauerhaft gesichert.

Der [native Rechteckszenenweg](docs/next_arbeitspaket_2026-10-22_gradient_scene.md)
ergänzt axiale Farbverläufe, gerundete Ecken und weiße Innenflächen.
Die bekannten verschachtelten Panelvarianten bestehen beide regulären Gates;
das Erfolgsarchiv wächst auf 379 Paare. Die Übertragungsabnahme an neuen realen
Familien bleibt offen.

Das [reale Szenenpaket GENERAL-SCENE-REAL-05](docs/next_arbeitspaket_2026-10-21_scene_real.md)
ergänzt eindeutige Farb-/Lagebezüge mit konservativer Mehrdeutigkeitsprüfung.
Neue Sprachkontrollen und 17/17 erweiterte Varianten bestehen die unabhängigen
Objekt-/Regionsgates. Vier vorab markierte reale Familien erreichen im
Versuch keine vollständige Abnahme; die damalige belegte Katalogzahl
betrug 377/1.785. Die Übertragung auf neue reale Familien bleibt Folgearbeit.

Das [Sichtbarkeitspaket GENERAL-SCENE-VISIBILITY-04](docs/next_arbeitspaket_2026-10-21_scene_visibility.md)
ergänzt eigene dunkle Konturen bei Überdeckung, kombinierte Verschachtelung und
Teilüberdeckung sowie eindeutige sprachliche Tiefenbedingungen. Neue gedrehte
Prüfszenen bestehen 12/12 und eine erweiterte Vorlage 17/17 unter unveränderten
Qualitätsgrenzen. Die damalige belegte Katalogzahl betrug 377 von 1.785 Bildern (21,1 %).

Die [gemeinsame Szenenauswahl GENERAL-SCENE-01](docs/next_arbeitspaket_2026-10-20_scene_fusion.md)
führt vollständige Formgrenzen und sichtbare Kreisbögen/Rechteckseiten zusammen.
Sie ergänzt partielle Überdeckungen und prüft konkurrierende Zeichenreihenfolgen
an Raster und Beschreibung unter den bestehenden Qualitätsgrenzen.

Das [Szenenfolgepaket GENERAL-SCENE-FILLED-02](docs/next_arbeitspaket_2026-10-20_layered_scene.md)
ergänzt gefüllte und vollständig verschachtelte Kreis-/Rechteckinstanzen.
Unabhängige Objekt- und Regionsprüfungen bestehen bei 36 echten CLI-Vergleichen
und einer erweiterten 17-Fälle-Vorlage. Allgemeine Fusion und partielle
Überdeckungen bleiben Folgearbeit; die bestehenden Qualitätsgrenzen gelten weiter.

Das [reale CNN-Folgepaket NEURAL-ELEMENTS-REAL-02](docs/next_arbeitspaket_2026-10-19_neural_real_regions.md)
ergänzt unabhängig markierte Regionen, getrennte reale Trainings-/Prüffamilien
und einen zweiten optionalen Detektor. Mehrstufige Vorschläge verbessern die
Regionsabdeckung; ein belastbarer End-to-End-Gewinn ist weiterhin nicht
nachgewiesen. Die analytische Erkennung bleibt Standard. Der
[erste CNN-Versuch](docs/next_arbeitspaket_2026-10-19_neural_elements.md)
mit 84 CLI-Gegenproben bleibt dokumentiert. Der [Recovery-Merge-Audit](docs/merge_audit_2026-10-19.md)
bestätigt die wiedergefundenen Nachweise und erläutert deren Ablage.

Die [Komponentenmessung](docs/next_arbeitspaket_2026-10-18_component_value.md)
vergleicht die sechs Such-Bots einzeln und in ausgewählten Kombinationen
über echte CLI-Konvertierungen. Runtime-Schalter und Arbeitszähler,
unabhängige SVG-Prüfungen und regelmäßige CI-Gegenproben bilden den Nachweis;
unklare Evidenz führt zur Beibehaltung der vorhandenen Verfahren.

ImageConverter converts badge/source images into composite SVG outputs and also
provides annotation/debugging helpers for the source raster files.

Die [Erfolgsübersicht](artifacts/satisfactory_conversions/README.md) enthält
379 ausdrücklich abgenommene Paare. Der [Projektstand vom 17. Oktober](docs/project_status_2026-10-17.md)
dokumentiert die Katalogbasis von 1.785 Bildern und die Grenzen älterer
Pixelprüfungen. Eine sortierte Prüfliste unterstützt die persönliche Sichtprüfung.

Die reguläre `semantic-only`-CLI verwendet jetzt [überwachte Bildbudgets](docs/next_arbeitspaket_2026-10-18_search_deadline.md):
60 Sekunden einschließlich Abschlussprüfung, bei spätem Fortschritt begrenzt
verlängerbar bis 120 Sekunden. Blockierte Worker und Renderkinder werden beendet;
bereits geprüfte Zwischenstände bleiben erhalten.

Der [Suchscheduler](docs/next_arbeitspaket_2026-10-18_search_scheduler.md)
verteilt gemeinsame Zeitscheiben zwischen Kurztext-Modellalternativen und
priorisiert die sechs Parameterverfahren nach Fortschritt pro aktiver Sekunde.
Regelmäßige Erkundung, Stagnationsabschaltung und ein bildgebundener Rendercache
ergänzen die bestehenden Zeit- und Qualitätsgrenzen.

Die [adaptive Suche](docs/adaptive_conversion_search_2026-10-18.md) beendet
angeschlossene Optimierungen früh bei geprüfter ausreichender Qualität, stoppt
ergebnislose Wiederholungen und verlängert das normale Suchbudget von 60 Sekunden
bei spätem Fortschritt begrenzt auf höchstens 120 Sekunden. Die
[Verfahrensprüfung](docs/conversion_search_review_2026-10-18.md) beschreibt den
weiteren Ausbau: allgemeine Szenensuche und durchgängige Prozessunterbrechung.
Die zusätzliche adaptive Parametersuche verwendet nun
[sechs kooperierende Bots](docs/bot_conversion_search_2026-10-18.md), die
Verbesserungen austauschen, erfolglose Bots deaktivieren und deren Versuche
für das laufende Bild im Gedächtnis behalten.

Mehrere verwandte Vorlagen können als **Formenfamilie in einer Aufgabe**
bearbeitet werden, auch mit unterschiedlichen Farben, Größen und ähnlichen
Farbverläufen. Der Converter verarbeitet sie als Batch und ermittelt die
Parameter für jedes unterstützte Motiv einzeln aus Raster und Beschreibung.
Er lernt dabei nicht automatisch aus den anderen Bildern des Batches.
Vorgehen, Grenzen und ein nachgewiesenes Beispiel stehen unter
[Formenfamilien gemeinsam bearbeiten](docs/form_families_workflow.md).

Als möglicher mittel- bis langfristiger Entwicklungszweig ist ein
[vorgeschalteter ImageDetector](docs/image_detector_development_branch.md)
dokumentiert: Grundformen und Masse erkennen und daraus bessere Ausgangsdaten
für die SVG-Konvertierung ableiten. Umfang, Grenzen und Qualitätsnachweis sind
beschrieben; Umsetzung und Termin sind noch offen.

Für eine Konvertierung verwendet der Standardmodus genau zwei fachliche
Quellen: **das zu konvertierende Rasterbild** und **seine sprachliche
Beschreibung**. Bildbreite und -höhe werden direkt aus diesem Rasterbild
gelesen; dafür gibt es keine zusätzliche Dimensionsdatei. Bereits erzeugte
SVGs, Checkpoints oder andere Bilder werden im voreingestellten
`semantic-only`-Modus nicht als Konvertierungsquelle wiederverwendet.

## Main entry point

Die [Erfolgsübersicht](artifacts/satisfactory_conversions/README.md) enthält
379 geprüfte Originalbild-/SVG-Paare in separaten Ordnern. Mit
`python -m tools.refresh_satisfactory_archive` wird sie aus den dokumentierten
Abnahmen aktualisiert. `python -m tools.run_pytest_profile extended`
aktualisiert die Sammlung einschließlich späterer erfolgreicher Batches,
konvertiert alle Einträge erneut und prüft deren Qualität; Quellen und
gespeicherte gute SVGs bleiben dabei erhalten. Details zur Sammlung und zur
[jüngsten Ventil-Abnahme](docs/next_arbeitspaket_2026-10-18_ac0232_m.md).

Run the converter via:

```bash
python -m src.imageCompositeConverter
```

The detailed CLI reference lives in [docs/image_converter_cli.md](docs/image_converter_cli.md), and all repository documentation is reachable via [docs/README.md](docs/README.md).
The recommended local verification workflow lives in
[docs/image_converter_workflow.md](docs/image_converter_workflow.md).

Der [Plan-B-Abnahmetest](docs/plan_b_variation_acceptance.md) wählt bei jedem Start
ein SVG mit Beschreibung neu aus und prüft zuerst die Konvertierungsqualität
des unveränderten Originals. Nur bei bestandener Vorprüfung folgen die 16
Zufallsvarianten. Scheitert ein Original, versucht der Lauf bis zu acht weitere
verschiedene SVGs aus dem Pool. Die Abnahme verlangt Original plus Varianten
(17/17) für die erste Aufgabe mit bestandener Vorprüfung:
`python -m tools.run_plan_b_variations`. Jeder Versuch behält seinen Bericht
und das Ursprungsbild als `source.png`; der Gesamtbericht verlinkt alle Versuche.
Die automatischen Zufallsläufe bei Pull Requests und Pushes sind bis zur
Abarbeitung der offenen Issues pausiert. Der Workflow bleibt ausschließlich
manuell startbar; feste Quellen mit gespeicherten Varianten-Seeds werden
weiterhin als Regressionen geprüft. Die Zufallsläufe werden anschließend
ausdrücklich wieder aktiviert, nicht automatisch anhand der Issue-Anzahl.
Die [Fehlererfassung](docs/plan_b_failure_tasks_2026-10-10.md) zeigt die
fehlgeschlagenen Fälle in der GitHub-Laufübersicht und führt wiederholte
Fehlschläge in GitHub-Aufgaben zusammen. Das reguläre Plan-B-Paket
`AC0711_1_M` ist mit fünf Holdouts und einer unabhängigen 17-Fälle-Prüfung
[abgenommen](docs/next_arbeitspaket_2026-10-10_ac0711_1_m.md).

## Repository layout

- `src/imageCompositeConverter.py` — converter implementation and CLI.
- `tests/test_imageCompositeConverter.py` — regression tests for the converter.
- `docs/README.md` — vollständiger Dokumentationsindex.
- `docs/image_converter_cli.md` — command reference.
- `docs/image_converter_workflow.md` — local verification workflow.
- `docs/ac08_improvement_plan.md` — AC08 improvement backlog/history.
- `docs/ac08_artifact_analysis.md` — AC08 artifact analysis notes.
- `docs/open_tasks.md` — current ImageConverter task list.
- `docs/Forms.md` — formal forms model (circle + handle) with constraints and orientations.
- `docs/image_description_only_architecture.md` — Zielarchitektur und Migrationsplan
  für eine ausschließlich aus Bild und Beschreibung abgeleitete Konvertierung.
- `docs/image_description_only_tasks.md` — priorisierte, prüfbare Arbeitspakete
  für die schrittweise Entfernung bildspezifischer Runtime-Logik.

## Quick start

### Kleine lokale GUI (wie bei Primitives)

Unter Windows **`startWebServer.cmd` doppelklicken**. Der lokale Server nutzt
`.venv` und öffnet `http://127.0.0.1:8766`. Alternativ:
`python -m src.imageConverterGui` (Abhängigkeiten: `requirements-dev.txt`).
`--port 8767` wählt einen anderen Port, `--no-browser` unterdrückt den Browserstart;
Strg+C beendet den Server.

Beim ersten Start nach einer Änderung der Qualitätsprüfung werden gespeicherte
Ergebnisse erneut geprüft. Bei vielen alten Aufträgen kann das etwas dauern;
die Startmeldung erscheint sofort. Auch verworfene ältere Suchentwürfe merken
sich die erfolgte Prüfung, damit sie weitere Neustarts nicht erneut verzögern.

Über **Konvertierungsqualität** öffnet sich die vollständige
[Katalogliste im Webserver](http://127.0.0.1:8766/catalog): Original-/SVG-Vergleich,
Rasterbefunde, Archivstatus, Suche, Filter und CSV-/JSON-Export aller Bilder.
**Qualitätsliste aktualisieren** prüft die vorhandenen SVGs mit Fortschrittsanzeige;
**Prüfung abbrechen** beendet den Prüfprozess samt Unterprozessen und erhält die
letzte vollständige Liste. Dabei wird keine neue Konvertierung gestartet.
[Bedienung und Qualitätsbegriffe](docs/catalog_quality_webserver.md).

1. Bild auswählen oder ins Uploadfeld ziehen: PNG, JPG, BMP, WebP oder TIFF,
   maximal 25 MB / 20 Megapixel. EXIF-Drehung wird berücksichtigt, Transparenz
   auf Weiss gelegt. Die Vorschau zeigt die tatsächliche Konvertierungseingabe.
2. Bildbeschreibung prüfen oder Formen, Farben und Anordnung beschreiben.
   Bekannte Dateinamen übernehmen die Katalogbeschreibung einschliesslich Referenzen.
3. Suchdauer wählen und **In SVG konvertieren** starten. Original und SVG lassen
   sich nebeneinander betrachten und gemeinsam vergrössern. **Speichern unter …**
   öffnet unter Windows den Speicherdialog mit frei wählbarem Namen und Ordner;
   **Browser-Download** bleibt als Alternative verfügbar.
   Sobald ein SVG-Zwischenstand vorliegt, kannst Du ihn auch während der Suche
   speichern. Auch nach Abbruch oder einer fehlgeschlagenen Qualitäts- oder
   Beschreibungsprüfung bleibt ein vorhandener Vektorentwurf manuell speicherbar.
   Du entscheidest selbst, ob er ausreicht; die Prüfhinweise bleiben sichtbar.
   Während der Speicherdialog geöffnet ist, bleibt die gewählte Version fest,
   auch wenn die Suche inzwischen ein neues Ergebnis findet.

Optional ein gespeichertes **Sample-SVG** hinzufügen (eigenständige SVG-Formen,
maximal 2 MB). **Sample weiter verbessern** optimiert dessen vorhandene Formen
und Farben am Original und zeigt Original, Sample und Ergebnis nebeneinander.
Nur messbare Verbesserungen werden übernommen; ohne Gewinn bleibt der Sample-Stand
erhalten. **Entfernen** wechselt zurück zur normalen `semantic-only`-Konvertierung.
Ergebnisse mit offenen Qualitätsprüfungen erscheinen als **Entwurf**.

Vorlagen unter `artifacts/samples/<Bildname>.svg` werden bei jedem Suchstart neu
eingelesen und mit Projekt-SVG und früheren Ergebnissen desselben Bildinhalts
verglichen. Eine ausdrücklich ausgewählte Vorlage bleibt der gewählte Start;
auch beim Übertragen in ein Formenmodell darf sie nur durch einen besser
bewerteten Kandidaten ersetzt werden. Gleichnamige Änderungen aktualisieren
die Vorschau über einen Inhalts-Hash. Entfernte Vorlagen bleiben deaktiviert.

Die weitere Generierung berücksichtigt alle bisherigen passenden Versuche,
einschliesslich schlechterer Varianten: gewichtete Auswahl und Kombination der
gesamten Parameterhistorie erzeugen neue Vorschläge. Mit 20 Prozent
Zufallswahrscheinlichkeit werden neue Bereiche erkundet. Der beste geprüfte
Kandidat bleibt unabhängig davon gesichert. Frühere GUI-Beobachtungen werden
über den Bildinhalt zugeordnet, auch nach Umbenennen und erfolglosen Versuchen.
Das Deaktivieren der SVG-Wiederverwendung schaltet nur die Startvorlage aus;
die gesamte Historie und die Duplikatprüfung bleiben bei jeder Suche aktiv.
Die Quelldateien bleiben erhalten; auftragsbezogene Startkopien und der
übernommene Verlauf liegen unter `artifacts/gui/<Auftrag>/search-starts/`.
Historische Bewertungen steuern Vorschläge; sie ersetzen keine aktuelle
Ergebnisprüfung. Eine beschreibungskonforme Startlösung wird nur ersetzt, wenn
Pixelfehler, Vordergrundfehler, Flächenübereinstimmung und Kantenübereinstimmung
zusammen besser werden, ohne eine dieser Bildgrössen zu verschlechtern.
Kanonisch gleiche SVGs und identische Raster werden als
Duplikate erkannt. Das Versuchsfenster kennzeichnet wiederholte Beobachtungen
ausdrücklich als „Bereits früher geprüft (identisch)“.

Unter Windows merken sich Rasterbild, Sample-SVG, Plan-B-Referenz und
**Speichern unter …** ihren letzten Ordner getrennt, auch nach einem Neustart.
Die lokalen Systemdialoge verwenden dafür `artifacts/gui/dialog_locations.json`.

Nach bestandener Qualitätsprüfung wird das Ergebnis automatisch unter
`artifacts/converted_images/converted_svgs/<Bildname>.svg` abgelegt.
Ein vorhandenes SVG wird gegen dasselbe Original neu gemessen und nur bei
kleinerem normalisiertem mittlerem Pixelfehler ersetzt. Seine vorherige Version
bleibt unter `artifacts/converted_images/gui_history/` erhalten. Gleich gute
oder bessere Projektversionen bleiben bestehen; der Ablagestatus erscheint
unter dem Ergebnis.
Eine ausdrücklich geladene oder unter `samples/` vorgegebene Referenz wird auch
bei der Projektablage berücksichtigt: Ein bloss besserer gewichteter
Kantenwert darf diese Wahl nicht überstimmen. Die bisherige Datei bleibt als
Sicherung erhalten; eine bestandene Pixelprüfung wird nicht durch einen
durchgefallenen Entwurf ersetzt.

**Als erweiterte Plan-B-Aufgabe verwenden →** übernimmt ein bestandenes
Ergebnis mit seiner Beschreibung und bereitet Original plus 16 Varianten
direkt in der Workbench vor. Dort lassen sich Budget und Fallauswahl festlegen
und die Rückkonvertierungen starten. Erneutes Klicken öffnet dieselbe Aufgabe.

Die Suche läuft im Hintergrund und lässt sich abbrechen. Profile: 35–45, 60–120
oder 120–240 Sekunden, zuzüglich bis zu 30 Sekunden für Start und Abschluss;
der Sample-Modus nutzt jeweils das Basisbudget. Zusätzliche Qualitätsrunden
entfallen (`ICC_MAX_QUALITY_PASSES=0`), die Qualitätsgrenzen bleiben unverändert.
Bei ungenügendem Fit investiert die adaptive Suche mindestens 30 Sekunden in
neue Kandidaten, sofern ein bearbeitbares Vektormodell vorliegt. Sehr genaue
Ergebnisse können früher fertig sein. Die CLI-Option `--search-min-seconds`
(Default 30, 0 deaktiviert) begrenzt diesen Mindestaufwand auf das reguläre
Suchbudget. Details und Vorher/Nachher-Messungen stehen unter
[Mindestaufwand und Suchneustarts](docs/search_minimum_effort_2026-11-07.md).
Bilder, Beschreibungen, Ergebnisse und Protokolle bleiben lokal unter
`artifacts/gui/` (von Git ausgeschlossen); letzte Aufträge überstehen Neustarts.
Jeder Versuch hat einen eigenen Arbeitsordner, Originaldateien bleiben erhalten.
Der Server ist ausschliesslich an `127.0.0.1` gebunden.

### Convert images into SVG outputs

```bash
python -m src.imageCompositeConverter \
  artifacts/images_to_convert \
  --descriptions-path artifacts/images_to_convert/Finale_Wurzelformen_V3.xml \
  --output-dir artifacts/converted_images \
  --start AC0000 \
  --end ZZ9999
```

`--execution-mode semantic-only` ist der Default. Nur der ausdrücklich
gewählte Kompatibilitätsmodus `--execution-mode standard` darf vorhandene
Ergebnisartefakte für inkrementelle Wiederverwendung oder Template-Transfer
heranziehen.

Wenn einzelne Bilder im Batch nicht vektorisierbar sind, läuft die Konvertierung
weiter und schreibt die Details nach
`artifacts/converted_images/reports/batch_failure_summary.csv`. Der CLI-Prozess
endet in diesem Fall standardmäßig trotzdem mit Exitcode `0`; für CI-/Gate-Läufe,
die bei solchen Einzelfehlern abbrechen sollen, kann `--fail-on-batch-failures`
gesetzt werden.

Konvertierungen, die das konfigurierte Pixel-Qualitätsgate bestehen und ein
verwendbares SVG erzeugen, werden nach dem Lauf aus dem Eingangsordner nach
`artifacts/images_to_convert/succesessfulConvertedImages` verschoben. Nicht
ausreichende Konvertierungen bleiben für einen späteren Nachbesserungslauf im
Eingangsordner.

Für einen vollständigen, kostenkontrollierten Kataloglauf steht
`tools/run_catalog_conversion.py` zur Verfügung. Das Skript verarbeitet eine
stabile Teilmenge des Katalogs und startet jedes Bild isoliert. Das lokale
Konvertierungsbudget beträgt standardmäßig 60 Sekunden; der Prozess erhält
zusätzlich 15 Sekunden für Start und Abschluss. Der manuelle GitHub-Workflow
`Local completion checks` kann diesen Lauf über `run_full_catalog` in acht
parallelen Shards mit 180 Sekunden Budget und einer Prozessgrenze von 195 Sekunden
starten. Jeder Shard schreibt eine fortlaufend aktualisierte `catalog_results.csv`
und wird als Workflow-Artefakt hochgeladen. Bei Wiederaufnahme werden ausschließlich
Einträge mit `status=completed` und Rückgabecode `0` übersprungen; Fehler laufen
erneut. Details: [CI-Timeout-Abnahme](docs/catalog_timeout_fix_2026-10-11.md).
Der Runner isoliert zusätzlich SVG-Renderaufrufe in Kindprozessen, erneuert sie
nach höchstens 64 Anfragen und wiederholt abgestürzte Renderer einmal innerhalb
des Renderbudgets. `IMAGE_CONVERTER_ISOLATE_SVG_RENDER` und
`IMAGE_CONVERTER_REUSE_RENDER_WORKER` sind dabei standardmäßig `1`; explizite
Umgebungswerte werden beachtet. Details und verbleibende Qualitätsbefunde:
[MuPDF-Absturzkorrektur](docs/catalog_render_crash_fix_2026-10-11.md).

### Qualitätsparameter für als gut markierte Konvertierungen

```bash
python -m src.successful_conversion_quality_app
```

Die kleine Anwendung liest `artifacts/converted_images/reports/successful_conversions.txt` als Bestenliste, ergänzt die dort bereits als erfolgreich markierten Varianten automatisch um Qualitätskennzahlen wie `total_delta2 = Σ((ΔR)^2 + (ΔG)^2 + (ΔB)^2)`, `mean_delta2` und `std_delta2` und übernimmt neue Konvertierungen nur dann in Manifest und Snapshot, wenn sich mindestens eine Kernmetrik verbessert. Schlechtere Neu-Konvertierungen werden verworfen und – falls vorhanden – aus der gespeicherten Bestenlisten-Sicherung wiederhergestellt. Zusätzlich wird eine sortierte CSV-Bestenliste unter `artifacts/converted_images/reports/successful_conversions.csv` erzeugt bzw. aktualisiert; die Einträge sind nach dem Namen der konvertierten Bilder (`variant`) geordnet.

Bei der Auswahl zwischen einem vorhandenen und einem neu erzeugten SVG wird zusätzlich die räumliche Struktur des Differenzbilds bewertet. Der `spatial_quality_score` kombiniert `mean_delta2`, die Streuung der einzelnen Pixel, die Streuung lokaler Bildkacheln (`tile_std_delta2`) und den Fehleranteil in den schlechtesten 25 Prozent der Kacheln (`localized_error_fraction`). Damit wird ein kleiner, gleichmäßig verteilter Restfehler gegenüber lokalisierten Konturen oder deutlich falschen Bildstrukturen bevorzugt. Die zusätzlichen Werte erscheinen auch in `pixel_delta2_ranking.csv`; kleinere Werte sind jeweils besser.


#### Früher Qualitätsabbruch

Wenn bereits Report-Daten vorhanden sind, führt der Konverter vor dem langen Initiallauf standardmäßig einen kurzen Probelauf aus. Als Erfolgsbasis dient `reports/quality_tercile_config.json`; fehlt dort eine Grenze, wird sie aus den in `successful_conversions.txt` markierten und im `Iteration_Log.csv` vermessenen Konvertierungen abgeleitet. Überschreitet der Probe-Fehler die Erfolgsbasis um den konservativen Faktor `8`, wird die Vollkonvertierung nicht mehr gestartet. Der Fall erscheint mit Status `early_quality_abort` in `batch_failure_summary.csv`, und das Probe-SVG bleibt als fehlgeschlagenes Diagnose-Artefakt erhalten. Ohne belastbare historische Report-Daten ist die Prüfung deaktiviert.

Wiederholte Batch-Läufe arbeiten inkrementell: Eine vorhandene erfolgreiche SVG-Konvertierung wird wiederverwendet, wenn sie neuer als Rasterquelle und Beschreibungstabelle ist. Dadurch werden unveränderte Bilder nicht erneut mit dem vollständigen Iterationsbudget berechnet. `ICC_FORCE_RECONVERT=1` erzwingt bei Bedarf einen vollständigen Neuaufbau. Das Standardbudget beträgt 64 statt 128 Iterationen; eine Tiefensuche kann weiterhin explizit über `--iterations 128` (oder höher) angefordert werden. Große Batches führen standardmäßig nur einen gezielten Qualitäts-Nachbesserungslauf aus; für bewusst tiefe Optimierung kann die Anzahl weiterhin über `ICC_MAX_QUALITY_PASSES` gesetzt werden.

Auch frische Composite-Konvertierungen beenden ihre Epsilon-Suche nun selbstständig, sobald 60 % des Budgets geprüft wurden und über ein konservatives Geduldsfenster keine relevante Verbesserung mehr eintritt. Im Validierungslog stehen dazu `convergence`, `actual_iterations` und `requested_iterations`; die Konsolenausgabe zeigt zusätzlich `ausgeführt=<tatsächlich>/<angefordert>`. Diese Online-Anpassung reagiert auf jedes Bild einzeln und behält das vollständige Budget für Bilder bei, die weiterhin messbar besser werden.

Die Parameter können im Block `early_abort` der `quality_tercile_config.json` angepasst werden (`enabled`, `probe_iterations`, `threshold_multiplier`). Für einzelne Läufe stehen außerdem `ICC_EARLY_QUALITY_ABORT`, `ICC_EARLY_QUALITY_PROBE_ITERATIONS` und `ICC_EARLY_QUALITY_MULTIPLIER` zur Verfügung.


### Qualitätsranking und Plan-B-Grenzaufruf lokal erzeugen

```bash
python -m tools.review_conversion_quality \
  --output-dir artifacts/evaluation/conversion_quality_review_v2
```

Der Lauf erstellt eine vollständige Qualitätsreihenfolge unter
`artifacts/evaluation/conversion_quality_review_v2/conversion_quality_ranking_v1.csv`.
Die Plan-B-Kandidatenauswahl berücksichtigt Diff-Fälle standardmäßig bis zu
einer Bildfläche von `6_400` Pixeln (`--max-image-area`), sodass auch
mittelgroße Icons in die nächste Rotation nachrücken können. Außerdem wählt der
Report für die Plan-B-Rotation die drei Grenzfälle aus:

1. das letzte Bild, das den Qualitäts-Schwellwert noch erfüllt,
2. das erste Bild, das ihn nicht mehr erfüllt,
3. das zweite Bild, das ihn nicht mehr erfüllt.

Die Auswahl steht in `plan_b_boundary_triple_v1.csv`. Der direkt ausführbare
Konvertierungsaufruf steht zusätzlich in
`plan_b_boundary_conversion_command.sh` und wird beim Lauf auch als
`boundary_command=...` auf der Konsole ausgegeben. In VS Code kann derselbe
Lauf über die Debug-Konfiguration
`ImageConverter: review quality Plan-B boundary` gestartet werden.

### Weak-Family-Pipeline (Top-N + Vorher/Nachher)

```bash
python -m src.weak_family_pipeline \
  --before-ranking artifacts/converted_images/reports/pixel_delta2_ranking.csv \
  --top-n 10 \
  --prefix AC08 \
  --selection-out artifacts/converted_images/reports/weak_family_top10.txt
```

Optional kann ein Konverter-Lauf angestoßen und danach eine Vorher/Nachher-CSV geschrieben werden:

```bash
python -m src.weak_family_pipeline \
  --before-ranking artifacts/converted_images/reports/pixel_delta2_ranking_before.csv \
  --after-ranking artifacts/converted_images/reports/pixel_delta2_ranking_after.csv \
  --top-n 10 \
  --prefix AC08 \
  --selection-out artifacts/converted_images/reports/weak_family_top10.txt \
  --comparison-out artifacts/converted_images/reports/weak_family_top10_comparison.csv \
  --run-command "echo Running converter for variants in {variants_file}"
```

`{variants_file}` wird dabei automatisch durch die erzeugte Top-N-Liste ersetzt.

### Inkscape-SVG automatisch bereinigen

```bash
python tools/strip_inkscape_svg.py artifacts/images_to_convert/samples/AC0120_L.svg --in-place
```

Optional statt `--in-place` mit `--output <datei.svg>` in eine neue Datei schreiben.

### Annotate source images

```bash
python -m src.imageCompositeConverter \
  --mode annotate \
  --output-dir artifacts/annotated_images \
  --start AC0811 \
  --end AC0814
```

## Tests and checks

**Aktuelle Arbeitsregel:** Alle nachfolgenden Testbefehle werden in GitHub
Actions ausgeführt. Historische Hinweise auf lokale Testläufe sind damit
abgelöst. Für jede Aufgabe einen eigenen Branch erstellen und die zugehörigen
Checks und Artefakte auf GitHub prüfen; siehe `AGENTS.md`.

### Lokale Arbeitskopie bereinigen

Fuer kurze Entwicklungszyklen kann `eindampfen.bat` die Arbeitskopie per Git
Sparse-Checkout auf Code, Tests, Konfiguration sowie ein kleines, in
`config/compact_image_subset.txt` definiertes Subset von neun repraesentativen
Eingabebildern und die Regressions-Baselines reduzieren. Das Subset enthaelt
einen bekannten AC0800-Kontrollfall, die fuenf aktuellen Plan-B-Kandidaten sowie
schwierige Faelle fuer Textregistrierung, Diagrammerkennung und den
`nonconvertable`-Pfad. Historische Dokumentation, der restliche Bildkatalog,
vendorte Linux-Binaerdateien und erzeugte Konvertierungsergebnisse werden nur
ausgeblendet, nicht aus Git geloescht. Der Vorgang ist daher mit `--restore`
umkehrbar. Ohne Argument dampft das Skript die Arbeitskopie ein; `--dry-run`
zeigt stattdessen nur die geplante Wirkung. Das Eindampfen verlangt einen sauberen
Arbeitsbaum und startet anschliessend automatisch das kurze `core-green`-Testprofil.
Die ausgeblendeten versionierten Dateien verschwinden dabei physisch aus dem
Arbeitsverzeichnis, `git status` bleibt jedoch absichtlich leer: Sparse-Checkout
ändert nur die lokale Arbeitsbaumansicht und erzeugt keine Git-Änderungen. Das
Skript prüft deshalb vor dem Teststart anhand ausgeschlossener Beispieldateien,
dass Git die Muster tatsächlich angewendet hat, und meldet andernfalls einen Fehler.

```bat
eindampfen.bat
eindampfen.bat --dry-run
eindampfen.bat --test
eindampfen.bat --restore
```

Das schnelle Profil ist fuer die taegliche Iteration gedacht. Vor Releases oder
groesseren Integrationen bleiben die weiter unten beschriebenen erweiterten und
vollstaendigen Pruefungen erforderlich.

Unter Windows prüft `cleanup.bat` ohne Argumente entbehrliche Testdaten.
`cleanup.bat --apply` sichert vorhandene Seed-Metadaten nach
`config/preserved_test_seeds.json` und entfernt temporäre Läufe, reproduzierbare
synthetische Rohdaten, Caches und lokale Logs. Quelldaten, notwendige
Regressionsfixtures, akzeptierte Bild-/SVG-Paare und die Python-Umgebung bleiben
erhalten. Pytest entfernt seine automatisch angelegten Arbeitsverzeichnisse am
Sitzungsende; ein ausdrücklich angegebenes `--basetemp` verwaltet der Aufrufer.

Bereits in Git-Commits enthaltene entbehrliche Dateien können mit
`cleanup.bat --purge-history` und dem separat zu installierenden
`git-filter-repo` aus der gesamten Historie entfernt werden. Dieser Modus setzt
einen sauberen Arbeitsbaum voraus, schreibt alle betroffenen Commit-IDs neu und
erfordert anschließend eine sorgfältige Prüfung sowie einen koordinierten
Force-Push. Andere Arbeitskopien sollten danach neu geklont werden.

```bash
python -m compileall src tests
python tools/check_no_new_image_id_hardcoding.py
python -m pytest
./tools/run_regression_checks.sh
./tools/run_safe_test_baseline.sh
./tools/run_local_completion_checks.sh
./tools/run_release_candidate_gate.sh
# Der AC08-Schritt läuft dabei pro Variante isoliert; optionales Segmentlimit:
RC_GATE_AC08_SEGMENT_TIMEOUT_SECONDS=300 ./tools/run_release_candidate_gate.sh
# CI nutzt denselben Abschlussbefehl in .github/workflows/local-completion-checks.yml
# und protokolliert Testausgabe + PASS/FAIL pro Commit als GitHub-Artefakt:
./tools/run_test_evidence.sh --name completion-profile --log artifacts/test-evidence/completion-profile.log --summary artifacts/test-evidence/completion-profile-summary.md -- ./tools/run_local_completion_checks.sh
# Erwartete Negativpfade behalten Verdict und Exit-Code bei und weisen die
# erfüllte Erwartung separat maschinenlesbar aus:
./tools/run_test_evidence.sh --name expected-failure --log artifacts/test-evidence/expected-failure.log --summary artifacts/test-evidence/expected-failure-summary.md --scenario-id expected-failure --test-context tests/example.py::test_expected_failure --run-id local-example --expected-exit 3 -- bash -c 'exit 3'
# Einzel-Summaries getrennt als Szenario-Evidenz und Abschlussurteil aggregieren:
python tools/aggregate_test_evidence.py --output artifacts/test-evidence/aggregate.md --json-output artifacts/test-evidence/aggregate.json --correction-task artifacts/test-evidence/completion-correction-task.md artifacts/test-evidence/*-summary.md
# Verbindliche Regeln für Produkt- gegenüber Evidence-Korrekturaufgaben:
# docs/test_evidence_task_derivation.md
# Zusätzliche GitHub-Jobs lagern Profile aus:
python tools/run_pytest_profile.py core-green
python tools/run_pytest_profile.py extended
# Bekannte Heavy-Diagnosen laufen in GitHub nur mit workflow_dispatch + run_heavy_diagnostics:
RUN_HEAVY_CONVERSION_TESTS=1 ./tools/run_safe_test_baseline.sh
RUN_HEAVY_CONVERSION_TESTS=1 ./tools/run_regression_checks.sh
# Der CI-Job batch-artifact-drift-gate installiert ebenfalls pytest und erzwingt zusätzlich ein vorhandenes Drift-Summary:
./tools/run_local_completion_checks.sh --require-drift-summary
python tools/manage_satisfactory_baseline.py
./tools/run_satisfactory_regression_battery.sh
# Der manuelle GitHub-Job full-heavy-conversion-suite startet bei Bedarf mit run_heavy_diagnostics:
RUN_HEAVY_CONVERSION_TESTS=1 python -m pytest -q -rs tests/test_image_composite_converter.py
# Die Satisfactory-Batterie konvertiert alle in artifacts/regression_baseline/satisfactory/variants.txt
# gespeicherten erfolgreichen Varianten erneut und vergleicht die neue mean_delta2-Qualität
# streng gegen die dort gespeicherten Baseline-SVGs. Jede Verschlechterung schlägt den Test fehl.
python -m src.imageCompositeConverter --help
python tools/check_vendored_cv2.py
python -m src.imageCompositeConverter artifacts/images_to_convert --descriptions-path artifacts/images_to_convert/Finale_Wurzelformen_V3.xml --ac08-regression-set --output-dir artifacts/converted_images
python tools/check_chain_telemetry_drift_gate.py artifacts/converted_images/reports/chain_phase_telemetry_summary.txt
python - <<'PY'
from pathlib import Path
import csv
import sys

metrics = {}
with Path("artifacts/converted_images/reports/ac08_success_metrics.csv").open("r", encoding="utf-8", newline="") as f:
    for row in csv.DictReader(f, delimiter=";"):
        metrics[row["metric"]] = row["value"]
failed = [name for name in ("criterion_no_new_batch_aborts", "criterion_no_accepted_regressions", "criterion_validation_rounds_recorded", "criterion_regression_set_improved", "criterion_stable_families_not_worse", "overall_success") if metrics.get(name, "0") != "1"]
print("AC08-Gate:", "PASS" if not failed else "FAIL")
sys.exit(0 if not failed else 1)
PY
# neue erfolgreich konvertierte Bild-IDs in artifacts/converted_images/reports/successful_conversions.txt eintragen; Qualitätswerte werden danach automatisch an diese Einträge ergänzt
```

Unter Windows kann derselbe lokale Einstiegspunkt mit automatischem `.venv`-
Setup verwendet werden:

```bat
run_tests.bat
run_tests.bat core-green
run_tests.bat extended
run_tests.bat all
```

`run_tests.bat` installiert die lokalen Test-Abhängigkeiten aus
`requirements-dev.txt` in `.venv`. Mit `--no-install` wird eine bereits
vorbereitete Umgebung unverändert verwendet. Das Profil `all` aktiviert auch die
schweren Conversion-Tests; für kurze Entwicklungszyklen ist `core-green`
gedacht.

## VS Code / Windows troubleshooting

Wenn VS Code beim Starten mit `debugpy` einen Fehler wie `Couldn't spawn debuggee: [WinError 5] Zugriff verweigert` meldet und in der geloggten `Command line` nur der Ordner `...\.venv\Scripts` statt `...\.venv\Scripts\python.exe` auftaucht, ist meist der Python-Interpreter falsch ausgewählt.

- Die Workspace-Einstellung `.vscode/settings.json` zeigt für Windows direkt auf `${workspaceFolder}/.venv/Scripts/python.exe`, damit `debugpy` nicht versehentlich den Ordner `.venv\Scripts` als ausführbare Datei startet.
- Prüfe bei bestehenden lokalen VS-Code-Profilen trotzdem über `Python: Select Interpreter`, dass explizit die Datei `.venv\Scripts\python.exe` ausgewählt ist — **nicht** der Ordner `.venv\Scripts`.
- Verwende bevorzugt die mitgelieferte Debug-Konfiguration `ImageConverter: convert interactive range`; sie startet den Einstiegspunkt als Modul (`python -m src.imageCompositeConverter`) und setzt das Workspace-Verzeichnis korrekt.
- Falls du lieber direkt im Terminal prüfst, funktioniert derselbe Start auch ohne Debugger mit `python -m src.imageCompositeConverter artifacts/images_to_convert --interactive-range`.


## Testprofile

Feste Testprofile können über `tools/run_pytest_profile.py` gestartet werden:

- `core-green`: harte grüne Kernbatterie ohne `blocking_conversion`/`optional_fixture`-Marker
- `extended`: breitere Suite ohne `blocking_conversion`
- `research`: nur experimentelle/blockierende Tests

Beispiele:

```bash
python tools/run_pytest_profile.py core-green
python tools/run_pytest_profile.py extended tests/test_image_composite_converter.py -k ac08
python tools/run_pytest_profile.py research
```

### Sample-SVGs mit Bestenlisten-Snapshots vergleichen

Die Dateien unter `artifacts/images_to_convert/samples` sind Referenz- bzw. Plan-B-Vorlagen, während `artifacts/converted_images/reports/conversion_bestlist_snapshots` die jeweils akzeptierten Konvertierungsartefakte enthält. Diese Snapshots können deshalb stark abweichen: sie stammen aus semantischen Generatoren, optimierten Qualitätsläufen, restaurierten früheren Bestwerten oder nur in geloggten Plan-B-Fällen direkt aus einem Sample.

Zur Prüfung der Herkunft und der strukturellen Unterschiede kann ein CSV-Audit erzeugt werden:

```bash
python tools/compare_sample_bestlist_svgs.py \
  --samples-dir artifacts/images_to_convert/samples \
  --snapshot-dir artifacts/converted_images/reports/conversion_bestlist_snapshots \
  --output artifacts/converted_images/reports/sample_bestlist_svg_comparison.csv
```

Der Report enthält pro Variante u. a. Byte-Grössen, Elementanzahl, `<image>`-Tags, den geloggten Validierungsstatus und eine kurze Erklärung, warum Sample und Bestenlisten-SVG identisch sind oder voneinander abweichen.
