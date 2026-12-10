# Keine sichtbaren Varianten trotz geladener Vorlage

Ausgewertet wurde der bereits vorhandene GUI-Auftrag
`d1f0f4677b64418ea1c9281431da62cb`. Es wurde keine Konvertierung neu gestartet.

## Beobachteter Ablauf

Die ausdrücklich geladene Vorlage war aktiviert und wurde unter 68 Start-SVGs
gesammelt. Der allgemeine Suchprozess lieferte dennoch kein Ergebnis. Sein
Bericht enthält 1.642 Ablehnungen am Inventar, 1.058 nicht konstruierbare
Vorschläge und zwei Ablehnungen am Geometrievertrag. Im gesamten Worker wurden
nur zwei Renderings gezählt; während der Variantenbildung blieb der Zähler
lange bei null. Der Worker endete nach 98,87 Sekunden am Zeitlimit, der GUI-Auftrag
insgesamt nach 131,1 Sekunden. Es fehlte somit nicht die Übernahmeoption.

Die Beschreibung „Quadrat mit dunkelgrauen Diagonalen“ wurde als Quadrat mit
nur einer Diagonale übersetzt. Der bisherige Parser zählte ein unbeziffertes
farbiges Formwort als ein Objekt. Seine vorhandene Regel für die zwei
Vierecksdiagonalen erfasste die dazwischenstehenden Farbadjektive nicht und
überschrieb den bereits gesetzten Wert nicht. Die tatsächliche Vorlage enthält
zwei Diagonalen und scheiterte dadurch schon am Inventar.

Der Parameterimport konnte ausserdem die verknüpften Verläufe mit
`gradientUnits=userSpaceOnUse` und `gradientTransform` nicht übernehmen. Die
Vorlage wurde deshalb nicht zum importierten, verfeinerbaren Szenenmodell.
Leichte Abweichungen von der exakt geforderten Symmetrie verhindern zusätzlich,
dass die unveränderte Vorlage als vollständig beschreibungskonform gilt.

Der später gezeigte schlechte Entwurf stammt aus dem Rückgriff auf vorhandene
Export-/Journalbeobachtungen. Dieser Weg prüfte das Inventar, verglich aber die
Darstellung nicht gegen die ausdrücklich geladene Startlösung.

## Allgemeine Korrekturen

Auf `codex/fix-sample-diagonal-inventory` erkennt die vorhandene Pluralregel
auch qualifizierte Diagonalenangaben. Ausdrückliche Mengen, Singular und
Negationen behalten Vorrang. Es gibt keine Dateinamen- oder Bildfallabfrage.

Für Suchstarts ist ein ausdrücklicher Projektionsimport ergänzt. Er übernimmt
native Geometrie einschliesslich ViewBox-Abbildung und kann nicht direkt
darstellbare undurchsichtige Verläufe zunächst durch die mittlere Stoppfarbe
annähern. Die Vorlage selbst wird dabei nicht verändert. Der bestehende
Szenenkonstruktor erzeugt daraus Varianten mit den verstandenen Verbindungen
und Symmetrien. Alle tatsächlichen Varianten durchlaufen weiterhin Renderer,
Inventar, Geometrie- und Qualitätsprüfung; der Projektionsimport zertifiziert
kein Ergebnis. Der strikte Import bleibt für andere Aufrufer verfügbar.

Bei Anzeige und Export hat die ausdrücklich gewählte Startlösung nun Vorrang
vor schlechteren oder geometrisch widersprüchlichen Altentwürfen. Eine Variante
kann sie bei mindestens gleicher Bildqualität und passenden bekannten
Geometriebedingungen ersetzen. Die Oberfläche benennt eine unverändert
angezeigte Vorlage als „Geladene Startlösung“, ohne sie als neue geprüfte
Verbesserung auszugeben. Die vorhandene endgültige Sicherung der Startlösung
bleibt zusätzlich wirksam.

## Vorbereitete Prüfung

`tests/test_sample_search_start.py` deckt verschiedene Vierecke, qualifizierte
Pluralangaben, ausdrückliche Mengen, Negationen, verknüpfte Verläufe,
ViewBox-Abbildung, Projektion einer fast symmetrischen Vorlage und tatsächliche
Renderarbeit der allgemeinen Suche ab. Anzeige und Export werden für laufende
und fehlgeschlagene Aufträge gegen schlechtere, gleiche, bessere und geometrisch
ungültige Entwürfe geprüft. Die neuen Prüfungen stehen unter `new` und im
vorhandenen Sample-Workflow. Die Browserprüfung benennt die Startlösung separat.

Keine Tests, Testkonvertierungen, Benchmarks oder CI-Läufe wurden gestartet.
Die Änderungen werden statisch geprüft und bleiben uncommittet; die tatsächliche
Abnahme steht aus. Die benutzerseitigen SVG- und XML-Dateien werden nicht
bearbeitet, ebenso wenig die vorhandenen GUI-Auftragsdateien.
