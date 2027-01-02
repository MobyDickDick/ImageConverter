# KONS-03: Aussagenregister und nachvollziehbare Freigabe

Stand: 31.12.2026, Branch `test`. Umgesetzt sind das gemeinsame Ergebnisregister
und die Freigabesicherung. Die vollständige geometrische Unterstützung von
Überdeckung und Farbsymmetrie bleibt als offener Teil von KONS-03 erhalten.
Ein ausdrücklich offener Status ist kein bestandener Geometrienachweis.

## Von der Eingabe zum Ergebnis

1. CLI liest ausschliesslich die angegebene XML-/CSV-Beschreibungstabelle. Die
   bestehende XML-Zuordnung und die rekursive Textverweisauflösung werden vor
   der Geometrieprüfung abgeschlossen. Fehlende/zyklische Verweise bleiben Fehler.
   GUI verwendet ihre bereits aufgelöste Beschreibung und deren Textquellen.
2. `description_contract` behält Originaltext, effektiven Text, SHA-256-Bezüge,
   Quellenpfad und explizite Referenzkette samt ursprünglichen Spendertexten.
   Es gibt keinen neuen Zugriff auf Kataloggeometrie, gespeicherte SVGs oder
   bildspezifische Rezepte.
3. Das Aussagenregister teilt den effektiven Text in Sätze. Jeder Eintrag enthält
   Text, Quellenoffsets, Objekt-IDs, Relationsbedingungen und die drei Zustände
   `understood`, `implemented`, `checked`. Bei abgeleitetem Text wird kein
   ursprünglicher Wortlaut erfunden: `original_text=null` und
   `derivation=resolved_from_explicit_references` verweisen auf die erhaltenen
   Original-/Spendertexte. Die Satzoffsets beziehen sich auf den effektiven Text.
4. Gemeinsame `description_scene`-Relationen bleiben die Grundlage für den
   Suchstart, relationserhaltende Geometrieänderungen, Rangfolge und Endprüfung.
   Der Registerbericht nennt denselben Quellhash und die vorhandene Implementierung
   `scene_search_program`. Es wird kein zweiter Suchcompiler mit eigenen
   Kontaktregeln eingeführt.
5. Eine separate, bewusst kleine Textzählung liest eindeutige Mengen wie
   „Zwei Kreise“ direkt aus dem Text. Sie übernimmt keine erwartete Objektzahl
   aus `description_assertions`. Verglichen wird mit den sichtbaren nativen
   SVG-Primitiven. Unbekannte Kurvenkodierung bedeutet `unchecked`, nicht den
   bewiesenen Verlust eines Objekts. Referenzformulierungen wie „der Kreis“
   erzeugen keine zusätzliche Menge.
6. Erst geschlossene verstandene und geometrisch geprüfte Aussagen können
   `overall_approval=true` erhalten. Der CLI-Gesamtstatus erfordert zusätzlich
   die vorhandene Suchfreigabe; im GUI muss zusätzlich die Export-Pixelprüfung
   bestehen. Die unabhängige vollständige Freitextabnahme bleibt ausdrücklich
   `independent_semantic_status=unverified`.

## Sichtbarkeit und Entwürfe

CLI schreibt das Register in jede neue Ergebniszeile der
`reports/conversion_result_map.json` und zeigt nach der bisherigen Ergebniszeile
„verstanden → umgesetzt → geprüft“ mit dem Abschlussstatus. Die vorhandene
Logreihenfolge bleibt kompatibel. Neue offene Ergebnisse besitzen `status=draft`
und `overall_approval=false`; die Reportzählung berücksichtigt diese Sperre.
`search_satisfactory` bleibt die vorhandene Suchbeobachtung, kein Ersatz für
`overall_approval`. Historische Datensätze werden nicht nachträglich zertifiziert.

GUI zeigt das Register auch ohne Raster-Beschreibungsbericht. Textänderungen
machen die Anzeige sofort ungültig. Der Export-Evidenzcache bindet auch die
vollständige Textreferenzkette; gleicher effektiver Text mit geänderter Quelle
liefert keinen alten Quellenbericht. Ein pixelmässig bestandener Export mit
offenen Aussagen wird als `draft` gezeigt. Das SVG bleibt herunterladbar und
bearbeitbar; ein fehlender Nachweis löscht keine manuelle Vorlage.

Mehrdeutige Mengen, unbekannte Wörter und widersprüchliche Mengen-/Quellenangaben
bleiben sichtbar. Fehlt eine Farbangabe, kann ein Vordergrund-Median aus den
aktuellen Eingabepixeln als `inferred_paint` erscheinen. Er nennt Herkunft und
Methode, ist keine erfundene Textvorgabe und ersetzt nicht die Pixelprüfung.

## Relationstypen und Grenzen

Kontakte, gemeinsame Dreiecksspitzen, Quadratdiagonalen und Griffanschlüsse
verwenden die vorhandenen gemeinsamen Prüfer. Formsymmetrie wird als eigene
Relationsbedingung gezeigt und beweist keine Farbsymmetrie. Noch nicht
kompilierte Überdeckung (`occlusion`) und Farbsymmetrie (`paint_symmetry`)
bleiben in `description_scene.uncompiled_relations`, im allgemeinen Suchprogramm
und im Register erhalten. Sie können nicht durch einen guten Gesamtpixelwert
in eine fachliche Freigabe umgedeutet werden.

**Offene Restarbeit in KONS-03:** Für diese beiden Relationstypen fehlen noch
allgemeine geometrische beziehungsweise farbliche Konstruktion, Mutation und
unabhängige Endprüfer. Die Relationstransport-/Geometrie-Checkbox bleibt deshalb
in der Aufgabenliste offen. Die Wortliste und separate Mengenprüfung sind
begrenzt; beliebiger Freitext oder jede SVG-Kodierung wird nicht zertifiziert.

## Gezielte Nachweise

- **18 neue Python-Fälle bestanden.** Darunter XML-Verweise/Zyklen, falsche
  Parserzählung, widersprüchliche Mengen, fehlende Diagonale, falscher Kontakt,
  Quadrat/Griff/gemeinsame Spitze, mutierte Geometrie, Rangfolge trotz perfektem
  Pixelwert, Form-/Farbsymmetrie, unbekannte Kurve und explizite Pixel-Farbherkunft.
- **77 bestehende Fälle bestanden**, ausgewählte einzelne Funktionen aus fünf
  begrenzten Bestandsmodulen. Die neue Funktionsanalyse erzeugt die Selektoren;
  der Bericht enthält sie vollständig. Enthalten ist ein echter kalter CLI-Lauf.
- **3 gezielte Node-Fälle bestanden**, darunter sichtbare Registerzustände und
  die Ungültigkeit nach einer Textänderung. Keine vollständige Frontendsuite.
- Vorhandener eingefrorener 43-KB-Qualitätsbeleg wurde unverändert verwendet.
  Es wurden keine Bilderarchiv-Kampagne, Benchmarks oder Gesamtläufe gestartet.

Die gemeinsame Testsperre war bereits durch einen anderen Restlauf belegt.
Dieser wurde nicht verändert, bereinigt oder als Nachweis verwendet. Nach dem
Verlust der ursprünglichen .tmp-Prüfkopie erfolgte die verbindliche Prüfung in
einer kleinen geschützten Quellkopie ohne Bildarchiv. Ein entdeckter CLI-
Logreihenfolgefehler wurde behoben; nur dessen isolierte Fehlanzeige wurde
bereinigt. Fehlende Belege wurden als vorhandene kleine Datei ergänzt.

[Verbindliche maschinenlesbare Nachweise](../artifacts/test-evidence/kons03-2026-12-31/verification.json).
[Reproduzierbare Funktionsauswahl](../artifacts/test-evidence/kons03-2026-12-31/run_targeted_rest.py).

## Ansatzpunkte für eigene Anpassungen

Ergänzung zur CI-Stabilisierung: teilweise Überlappungsgruppen werden jetzt in
`imageCompositeConverterSurfaceRelations.py` kompiliert und an nativen Silhouetten
geprüft. Offene Bedingungen erhalten einen Entwurf ohne Gesamtfreigabe.
Gerichtete Überdeckung und allgemeine Farbsymmetrie bleiben offen.
[Änderungen, Grenzen und gezielte Prüfbelege](ci_korrekturen_2026-12-31.md).

- `src/imageConverterDescriptionContract.py`: sichtbare Wortzuordnung,
  Aussagenfelder und separate Mengenprüfung. Ein Wort nur dann freigeben, wenn
  auch seine Bedingung geprüft wird; eine Wortlistenergänzung allein ist kein
  neuer fachlicher Nachweis.
- `imageCompositeConverterDescriptionScene.py`: gemeinsame Relationskompilierung
  und geometrische Endprüfung. Fehlende Unterstützung bleibt explizit offen.
- `imageConverterQualityStatus.py`: Verknüpfung von Export-Pixelbelegen mit dem
  Register. Bestehende Rendergrenzen werden nicht gelockert.
- `tests/test_description_statement_register.py`: kleine positive und negative
  Zeugen ergänzen, dann neue Fälle vor den betroffenen bestehenden Funktionen
  prüfen. Keine bildspezifische Kennung als Entscheidungsregel hinzufügen.
