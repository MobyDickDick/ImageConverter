# Allgemeine Registrierung: Seed 17 und 18

Bearbeitungsbranch: `codex/fix-generic-registration-search`.
Die vorherige Rahmenkorrektur ist im aktuellen Ausgangsstand `3372994d8` enthalten.

## Vorhandene Fehlerbelege

Der bereits ausgeführte [GitHub-Job 146223350373](https://github.com/MobyDickDick/ImageConverter/actions/runs/47694206993/job/146223350373)
meldet zwei fehlgeschlagene Parameterfälle von
`test_generic_runtime_recovers_reported_image_even_without_special_square_fitter`.
`17` und `18` sind die Seeds der Suche.

Die protokollierten Ausgaben stammen aus `primitive_evolution_v8`, nicht aus
`register_description_ir`. Die inzwischen unterstützte Verbindung zwischen
Körperkante und Linie führt bereits vorher in die allgemeine Grundformensuche.
Beide Suchen verbrauchen 384 Auswertungen in etwa 3,26 Sekunden und scheitern
an unveränderten Bildqualitätsgrenzen. Die Vordergrundüberdeckung beträgt etwa
0,096 beziehungsweise 0,212. Bei Seed 18 ist das Quadrat nur etwa 0,745 Pixel gross.
Die lokale Zeitgrenze von 30 Sekunden wird dabei nicht erreicht: Das Renderbudget
begrenzt die Suche. Eine längere Wartefrist allein würde hier keine weiteren
Kandidaten ermöglichen.

## Allgemeine Korrektur

Die frühere Startwertschätzung lieferte nur für eine bestimmte Zusammensetzung
aus Kreis, Dreiecken und Text ein Ergebnis. Andere beschriebene Grundformen
bekamen trotz vorhandener analytischer Bildmessungen keine solchen Starts.

Die Laufzeit übergibt jetzt zusätzlich begrenzte analytische Vorschläge für die
bereits deklarierten Objekte. Die vorhandenen primitiven Bildhypothesen werden
an Objektidentitäten, Formen und Beschriftungen des Programms gebunden. Kontrast
ausserhalb vorgeschlagener Flächen kann vorhandene gerade Linien vermessen.
Dabei werden Länge, Richtung, Farbe und Konturbreite geschätzt. Eine erklärte
Verbindung verlängert den gemessenen Strich zurück bis zum Körperanker, statt
den Körper oder das freie Linienende zu verschieben. Bildkomponenten dürfen
weder neue Objekte hinzufügen noch deklarierte Formen ersetzen. Rohkonturen
werden nicht als SVG-Pfade exportiert.

Jeder vollständige Vorschlag wird durch die vorhandenen Konstruktoren,
Geometriebedingungen, den Renderer und die Qualitätsprüfung ausgewertet. Die
Startvorschläge verwenden höchstens ein Viertel des bestehenden Renderbudgets,
maximal 24 Auswertungen. Unabhängige Starts, historische Beobachtungen und
alternative Suchzweige bleiben erhalten.
Auch ein älterer gespeicherter Suchstand erhält die neuen vermessenen Starts
einmalig, wenn er bisher keine solchen Beobachtungen enthält; seine Population
und sein besseres bisheriges Ergebnis werden dabei nicht verworfen.

Die lokale Verfeinerung verwendet nun die bereits vorhandene gemeinsame
Parameterpalette: beidseitige Koordinatenschritte am gemessenen aktuellen Kandidaten,
Subpixelauflösung und gekoppelte Änderungen gegen eine gegenüberliegende Kante
oder bei erhaltener Aussenkontur. Damit kommen die früher ergänzten Aktionen
auch in diesem tatsächlich verwendeten Suchweg zum Einsatz. Beide Schrittzähler
werden im Checkpoint gespeichert; der vorhandene Quell-/Beschreibungsbezug und
die Population werden beibehalten. Der Bericht benennt die Palette als
`shared_parameter_space_v4` und protokolliert `observed_initialization` und
`anchored_resize` getrennt.

## Vorbereitete Abnahme

- Beide ursprünglichen Seed-Fälle bleiben mit demselben Bild, denselben
  Qualitätsgrenzen, 30 Sekunden und dem bestehenden Budget von 384 enthalten.
  Sie schreiben jetzt SVG, Ausgangs-/Ergebnisbild, Qualitätswerte und den
  tatsächlich verwendeten Suchbericht in ihre Testartefakte.
- Die alte nachgelagerte Forderung nach einem IR-Optimiererbericht wird auf den
  tatsächlichen allgemeinen Suchbericht umgestellt. Eine feste Mindestzahl
  von 41 Auswertungen wird durch den Nachweis real vermessener Starts und die
  unveränderte Budgetobergrenze ersetzt. Ein früher tatsächlich bestandener
  Kandidat muss keine unnötigen Versuche erzeugen. Seedvielfalt und unabhängige
  Neustarts werden weiterhin durch die dafür vorgesehenen erfolglosen Ziele geprüft.
- Neue unabhängige Rechtecke und Quadrate variieren Auflösung, Subpixelphase
  und Farbe bei deaktivierten benannten Fittern.
- Die Messzeugen prüfen verschiedene Anschlussseiten, erhaltene Körperdaten,
  erhaltene freie Linienenden, Konturbreite und Farbe sowie die Ablehnung einer
  abweichenden Objektmenge. Ein Populationszeuge prüft weitergeführte unabhängige
  Starts und gespeicherte Verfeinerungszähler beim Fortsetzen.

Die neuen Prüfungen stehen in `tools/manual_test_plan.json` unter `new`; der
vorhandene GitHub-Job enthält das neue Testmodul ebenfalls. Es werden keine
zusätzlichen Plan-B-, Archiv- oder künstlichen Timeout-Läufe angehängt.

**Es wurden keine Tests, Testkonvertierungen, Benchmarks oder CI-Läufe gestartet.**
Die Änderungen sind uncommittet zur Prüfung vorbereitet. Statisch geprüft werden
Python-Syntax, Testauswahl und Diff. Das Bestehen der beiden ursprünglichen Fälle
und der neuen Abnahmen steht aus.

## Nachtrag: ein verbleibender Rechteckfehler

Der vorhandene Benutzerlauf `.tmp/manual-tests/20261207-181048-862efd1a/new`
meldet **683 bestanden, einen Fehler und einen ausgelassenen Test**. Anfangs-
und Endfingerprint stimmen überein. Beide ursprünglichen Seed-Fälle `[17]`
und `[18]` bestehen. Der einzige Fehler ist der unabhängige Fall
`test_general_runtime_fits_independent_attached_primitives_without_named_fitters[rect-1-0.5-#c9d5cf]`.

Die gespeicherte Vorlage enthält ein achsenparalleles Rechteck von `(7,5; 9)`
mit Breite 32, Höhe 28 und Konturbreite 1,5. Das gespeicherte Ergebnis dreht
den Körper dagegen um etwa 22,79 Grad; seine sichtbaren geometrischen Grenzen
reichen etwa von `(2,93; 4,86)` bis `(43,15; 42,00)`. Die Vordergrundüberdeckung
beträgt 0,7502 und die Kantenausrichtung 0,4121. Die Suche beendet ihre 384
Auswertungen am Renderbudget; eine weitere Erhöhung der Wartefrist ist nicht
die hier vorgenommene Korrektur.

Die analytischen Hypothesen verwendeten nur die ursprüngliche Kontrastmaske
und eine Erosion mit 3×3-Pixel-Kern. Bei einer ausreichend kontrastreichen
Füllung und einer angeschlossenen, geglätteten Linie bleibt die Silhouette
zusammenhängend. Drei Vordergrundspalten der Linie überleben diese Erosion
als eine Spalte. Der konvexe Umriss der Gesamtfigur ist dann kein Rechteck;
der Körper erhält keinen passenden isolierten Rechteckvorschlag. Eine hellere
Füllung kann dagegen bereits in der ursprünglichen Maske eine innere
Rechteckkontur freilassen. Das erklärt den unterschiedlichen Initialisierungsweg.

Auf `codex/fix-observed-rectangle-registration` verwendet die gemeinsame
Hypothesenbildung zusätzlich morphologische Öffnungen für mehrere
Strichbreiten. Sie entfernen schmale Verbindungen und stellen die Ausdehnung
der überlebenden Flächen wieder her. Ursprüngliche und erodierte Vorschläge
bleiben erhalten; Quellpixel werden nicht verändert. Die Masken werden nur
zur Schätzung analytischer Grundformen verwendet und nicht exportiert. Formzahl,
Geometriebedingungen, Qualitätsgrenzen und Renderbudget werden nicht gelockert.

Neue reine Messzeugen in `tests/test_observed_scene_initialization.py` verlangen
einen separaten nativen Rechteckvorschlag bei einer tatsächlich verbundenen
dreispaltigen Linie, zusätzlich gedreht und bei doppelter Auflösung. Sie prüfen
auch die unveränderten Quellpixel und die genaue deklarierte Objektmenge.
Der bisher fehlgeschlagene vollständige Lauf bleibt unverändert erhalten.
Das Modul steht bereits in `new` und im vorhandenen GitHub-Job.

Die Änderungen sind uncommittet. Es wurden keine Tests, Testkonvertierungen,
Benchmarks oder CI-Läufe gestartet. Die neue Korrektur wird ausschliesslich
statisch geprüft; ihre tatsächliche Abnahme steht aus.
