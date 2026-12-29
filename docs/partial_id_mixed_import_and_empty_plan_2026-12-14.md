# Teilweise Kennungen, gemischte Objekte und der leere Testplan

Branch `codex/partial-identities-mixed-import`, Änderungen uncommittet.
Keine Tests, Konvertierungen, Benchmarks oder pytest-Sammlung gestartet.

## Warum `new` nicht startete

Der Plan enthielt `new: []`, weil die vorausgehenden reinen Reviews keine neuen
Testfälle ergänzt hatten. Gleichzeitig lehnte `load_plan` eine leere Auswahl
ab. Diese Kombination war ein Fehler der Arbeitsvorbereitung; Exitcode 2 kam
hier nicht von einer aktiven Sperre und nicht von einem fehlgeschlagenen Test.

Der Plan enthält jetzt ausschliesslich die in dieser Aufgabe neu hinzugefügte
Datei `tests/test_partial_identity_mixed_import.py`. Zusätzlich akzeptiert der
Starter eine leere neue Stufe künftig als gültig und meldet ausdrücklich,
dass keine neuen Testfälle vorhanden sind und keine Worker gestartet werden.
Das Stufenergebnis kann dann freigeben, dass der Benutzer `rest` auf demselben
Quellstand startet; es gibt dabei keine als bestanden markierten Testfälle.
Typfehler, ungültige Selektoren und widersprüchliche Ausschlüsse bleiben Fehler.

## Verdeckte Hintergrundläufe

`start_web_server` startete bislang nach grünem new-Gate automatisch eine
rest-Stufe. Das konnte erneut mit einem manuellen Aufruf konkurrieren.
Künftig startet die GUI standardmässig keine Testthreads. Ein Hintergrundlauf
benötigt ausdrücklich `IMAGE_CONVERTER_BACKGROUND_TESTS=1`.
Eine bereits laufende alte Anwendung übernimmt diese Änderung nicht: Vor
weiteren Prüfungen muss sie neu gestartet werden. Benutzerprozesse wurden
in dieser Aufgabe nicht angehalten oder neu gestartet.

## Neue Zuordnungsregel bei teilweise vorhandenen Kennungen

Der bisherige greedy Import konnte eine eindeutig benannte spätere Figur durch
frühe anonyme Ausweichzuordnung verbrauchen. Beispiel: Quelle zuerst Kreis 1
bei x=70, danach ein unbenannter Kreis bei x=20; Programm verlangt Kreis 0 und
Kreis 1. Die alte Zuordnung ergab x=[70,20], obwohl die vorhandene Kennung die
Zuordnung des zweiten Programmobjekts bereits belegt.

Der Import arbeitet jetzt in zwei Phasen:

1. Passende, global eindeutige Kennungen binden, soweit die notwendigen
   Elterngeometrien bereits bekannt sind.
2. Übrige Objekte mit den gleichen Typ-/Text-/Diagonalbedingungen importieren;
   nach Import bislang unbenannter Eltern werden Diagonalbedingungen erneut
   geprüft. Erst hier wird auf verbleibende passende Kandidaten ausgewichen.

Die Rückgabe folgt weiterhin dem ursprünglichen Programm, nicht der internen
Bearbeitungsreihenfolge. Falsche Kennungen überschreiben weder Grundform noch
Textinhalt oder Diagonalgeometrie. Das ist keine globale Optimierung beliebiger
kombinierter Szenenbedingungen; die vollständige unabhängige Szenenprüfung bleibt
notwendig.

## Bewusst geänderte Erwartungen und weiterhin wirksamer Gegenfall

Die bisherige lokale Ausweichregel ist damit ersetzt. Wo eine von zwei Figuren
eindeutig identifiziert ist, schützt die erste Phase diese Figur; die andere
bleibt für das unbenannte/mehrdeutige Programmobjekt übrig. Die Zwölfer- und
72er-Matrizen wurden an genau diese Regel angepasst; eindeutige Fälle und
vollständig kennungslose Fälle ändern sich nicht.

Ein Zwei-Figuren-Duplikatsfall würde jetzt eine nach der Verlaufsaufbereitung
fälschlich eindeutige Kennung nicht mehr unterscheiden: Die zweite eindeutige
Figur legt ohnehin beide Zuordnungen fest. Deshalb wurde der vorhandene
entscheidende Gegenfall um eine dritte anonyme Figur ergänzt:

- Quelle: Kreis 1 bei 70, anonym bei 40, Kreis 0 bei 20; zusätzlich hat ein
  Farbstopp die Kennung Kreis 0.
- Richtige frühe Zählung und neue Zweiphasenregel: x=[40,70,20].
- Falsche späte Zählung nach Entfernen der Stoppkennung: x=[20,70,40].

Damit bleibt die ursprüngliche Korrektur weiterhin beobachtbar, statt durch
angepasste Erwartungen unabsichtlich ungetestet zu werden.

## Neue gezielte Gegenfälle

- Teilbenannte Kreise mit beiden Importoptionen: anonyme Deklaration darf den
  späteren eindeutigen Kreis nicht verbrauchen; Geometrie und Farbe zusammen.
- Kreise, Rechteck und Ellipse mit teilweise vorhandenen bzw. irreführenden
  Kennungen: vorhandene Anker erhalten, Typprüfung vor Kennungspräferenz.
- Zwei Texte mit vertauschten Kennungen: Beschriftungsinhalt bleibt vorrangig;
  Fontmetrik ersetzt, keine echte Schriftvermessung oder Bildberechnung.
- Unbenannter Quadrat-Elternkörper, Diagonale und freie Linie mit irreführender
  Diagonalkennung: rohe importierte Parameter prüfen, weil eine spätere
  Geometrieprojektion den falschen Import sonst verdecken könnte.
- Leerer neuer Plan: keine Worker, keine Testergebnisse, klare Meldung.
- GUI-Start ohne Opt-in: kein Hintergrund-Testthread, Prozessstart ersetzt.

Die geänderten bisherigen Fälle gehören zu `rest`, nur die neue Datei zu `new`.

## Prüfstand

AST-Syntaxprüfung aller 29 geänderten/neuen Python-Dateien sowie
`git diff --check` sind sauber. Keine Testmodule für die Prüfung importiert.
Testhistorie und bestehende Benutzerartefakte wurden nicht bereinigt oder als
bestanden markiert. Die neuen Regeln und Erwartungen sind statisch hergeleitet;
Testausführung und tatsächlicher Konvertierungserfolg bleiben ausstehend.
