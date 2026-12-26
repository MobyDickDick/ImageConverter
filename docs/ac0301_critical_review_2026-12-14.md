# Kritische Folgeprüfung des Suchpfads für AC0301_1M_sia

## Umfang und Arbeitsstand

Geprüft wurden beide aktuellen Katalogeinträge, der GUI-/CLI-Einstieg,
Sample-Reparatur und -Ausrichtung, lokaler Fitter, allgemeine SVG-Suche,
Populationssuche, Historienimporte, Checkpoints sowie GUI-Ergebnisübernahme und
Projektablage. Beide Kataloge enthalten aktuell dieselbe explizite Beschreibung
mit roter Kreisfüllung, grauem Rand, weissem ungefülltem Dreieck, Spitze oben,
waagerechter Basis, Randkontakt aller Ecken und vertikaler Symmetrie.

Diese Prüfung hat weitere reale Widersprüche gefunden. Die vorangegangene
Aussage war deshalb noch keine ausreichende Absicherung des gesamten Pfads.
Die folgenden Änderungen sind uncommittet auf `codex/critical-ac0301-search-review`.

## Weitere Befunde und Korrekturen

1. **Zwei Listen freier Parameter.** Die Populationssuche führte eine eigene
   Liste und variierte weiterhin abgeleitete bzw. festgelegte Parameter.
   Sie verwendet jetzt dieselben `active_fields` wie die allgemeine Suche.
   Kreisrandbreite und neutraler Grauton bleiben unabhängig veränderbar.
2. **Parameter und tatsächlich bewertetes SVG konnten auseinanderlaufen.**
   Die allgemeine Parameterreparatur projiziert jetzt auch die Farbvorgaben.
   Nach SVG-Projektion und Viewport-Anpassung werden gemessene Parameter für
   Historie und Modellfrontier aus dem tatsächlichen SVG importiert.
3. **GUI konnte wieder auf eine ungültige Vorlage zurückfallen.** Eine Vorlage,
   die bekannte Vorgaben verletzt, darf weder die Topologie-/Qualitätsuntergrenze
   setzen noch ein korrigiertes Sample- oder Geometrieergebnis ersetzen. Das gilt
   auch beim Vorschauvergleich und bei der Projektablage. Die Originalvorlage
   wird dabei nicht überschrieben.
4. **Weitere Historienwege vertrauten alten Scores und Flags.** Die Population,
   Kandidatenjournale und GUI-Historien werden gegen den aktuellen Konstruktor
   und Validator geprüft. Zu einem anderen SVG gehörende Bewertungen werden
   nicht übernommen. Ein wiederaufgenommener Bestwert wird vor erneutem
   Rendering geprüft. Programm-/Suchschemas wurden versioniert.
5. **Formal weisse Konturen konnten praktisch verschwinden.** Die Prüfung
   verlangt für explizit weisse Konturen nun weitgehend volle effektive Deckkraft
   sowie mindestens die im nativen Modell verwendete minimale Strichbreite
   (0.35 angezeigte Pixel). `stroke="white"` mit nahezu null Deckkraft oder
   verschwindender Breite zählt nicht als erfüllte Kontur.
6. **Frischer CLI-Start hatte einen anderen Weg als eine Vorlagensuche.** Eine
   vollständig übersetzte Szene mit expliziten Füllungs-/Konturvorgaben und
   geometrischen Beziehungen wird über denselben deklarierten Szenenvertrag
   geroutet. Der Iterationsdispatcher verhindert auch einen vorherigen Umweg
   über den Semantic-Badge-Pfad. Unvollständig übersetzte Beschreibungen erhalten
   dadurch keine pauschale Freigabe.

## Konsistenz der Vorgaben

- Spitzenrichtung, waagerechte Basis und vertikale Symmetrie passen zusammen.
- Kreisrandkontakt wird konstruiert und unabhängig am enthaltenen SVG geprüft.
- Die Kreisfüllung bleibt rot; der Rand bleibt innerhalb von Grau variabel.
- Weisse Dreiecksseiten und fehlende Dreiecksfüllung betreffen das Dreieck.
- Zeichenreihenfolge verhindert das Verdecken durch den gefüllten Elternkreis.
- Bekannte Fehler dürfen nicht über Historien, alte Vorlagen oder GUI-Fallbacks
  wieder als Ergebnis erscheinen.

Die Beschreibung legt keine exakten Seitenlängen und keinen exakten
Dreieckswinkel fest. Unterschiedliche Proportionen sind deshalb im Suchraum
weiterhin möglich und müssen anhand des Rasterbilds bewertet werden. Eine
erfüllte Beschreibung allein garantiert kein gutes Bild. Die Pixel- und
Kantenprüfung bleibt zusätzlich erforderlich.

## Vorbereitung und offene Prüfung

Neue Fälle ausschliesslich in `tests/test_ac0301_critical_review.py`:
Parameter-/SVG-Konsistenz, historische Identität, fast unsichtbare Konturen,
GUI-Rückfälle für Sample und geometrischen Entwurf, identischer frischer
Suchvertrag sowie Vermeidung des Semantic-Badge-Umwegs. Die Tests verwenden
keine echte Bildkonvertierung und keinen echten Renderer.

Nur diese neu hinzugefügte Datei steht jetzt in Stufe `new` des manuellen Plans.
Die bisherigen Testdateien gehören in dieser Folgeaufgabe zu `rest`.

Ausgeführt: statische Syntaxprüfung und `git diff --check`.
Nicht ausgeführt: Tests, Testkonvertierungen, Benchmarks oder CI-Läufe.
In der gelesenen Historie fanden sich keine passenden fehlgeschlagenen
Einträge; keine Historie bereinigt. Laufende Benutzerprozesse wurden nicht
verändert.

Ausstehend bleiben `run_tests_new.bat`, danach bei Grün `run_tests_rest.bat`
und die erneute Konvertierung/Sichtprüfung nach Neustart der Anwendung.
Die statische Prüfung belegt die behobenen Codepfade; sie ist keine Garantie,
dass keine weiteren Laufzeitfehler bestehen oder das nächste Bild bereits gut
ist. Insbesondere Änderungen am gemeinsamen Dispatcher und Parameterraum
brauchen die Prüfung der übrigen Formen in `rest`.
