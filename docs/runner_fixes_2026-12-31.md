# Runner- und GitHub-Korrektur vom 31.12.2026

GitHub-PrÃƒÂ¼fung: Remote `test` stand auf `e8d1af845`.
Die fÃƒÂ¼nf zuletzt abgefragten Workflows waren fehlgeschlagen.
Der [GUI-Lauf](https://github.com/MobyDickDick/ImageConverter/actions/runs/52842973418)
meldet unter Windows 24 Infrastrukturfehler wegen
`ModuleNotFoundError: src.imageConverterTemporary` bei zwei bestandenen Tests.
Die bereits verwendete Komponente lag lokal unversioniert vor und wird mit dieser
Korrektur aufgenommen. Ihre bestehenden Schutzregeln fÃƒÂ¼r aktive Tests, Originale
und manuelle Vorlagen bleiben erhalten.

Auch die [Completion-PrÃƒÂ¼fung](https://github.com/MobyDickDick/ImageConverter/actions/runs/52842973346)
ist rot. Eine betrachtete Pytest-Partition meldet 1219 bestanden, 35 fehlgeschlagen,
20 Fehler; viele davon betreffen ebenfalls das fehlende Modul. Daneben stehen
Archiv-/Konvertierungsfehler (AC0836, GE0001, Spirale) und fehlende Ausgabebelege.
Diese Beobachtung ersetzt keine Ursachenanalyse aller Jobs. Kein neuer CI-,
Benchmark- oder Archivlauf wurde gestartet, keine Freigabe von main vorgenommen.
Der Remote-Status wird durch einen lokalen Commit allein nicht grÃƒÂ¼n.

## Lokale Ursachen und Ãƒâ€žnderungen

- Der Report-Test berÃƒÂ¼cksichtigt `failed_only=False` im aktuellen Runner-Aufruf.
- Der Fehlerbeleg-Test prÃƒÂ¼ft das geltende Speicherbudget: generierte SVGs werden
  entfernt, begrenzte Textdiagnostik und AufrÃƒÂ¤umprotokoll bleiben neben dem Log.
  Ein gelÃƒÂ¶schtes temporÃƒÂ¤res SVG wird nicht mehr als dauerhaft erhalten erwartet.
- AufrÃƒÂ¤umen des frisch erzeugten, elterneigenen Testverzeichnisses versucht
  Windows-Sperren hÃƒÂ¶chstens fÃƒÂ¼nfmal mit zusammen einer Sekunde Wartezeit erneut.
  SchreibgeschÃƒÂ¼tzte EintrÃƒÂ¤ge werden entsperrt. Bei dauernder Sperre bleiben
  `artifacts_retained=true` und `cleanup_error` im AufrÃƒÂ¤umprotokoll; der Fehler
  ÃƒÂ¼berschreibt weder bestandene noch fehlgeschlagene Testresultate.
- Der ursprÃƒÂ¼ngliche Windows-Zugriffsfehler lÃƒÂ¤sst allein keine sichere Aussage zu,
  ob ein Scanner, Dateihandle oder Schreibschutz verantwortlich war. Die neue
  PrÃƒÂ¼fung deckt vorÃƒÂ¼bergehende/dauernde Sperren und echten Schreibschutz ab.

## Begrenzte Verifikation

Die gemeinsame neue Stufe bestand zunÃƒÂ¤chst neun FÃƒÂ¤lle. Parallel entwickelte
KompressionsÃƒÂ¤nderungen verÃƒÂ¤nderten danach den gemeinsamen Quellstand; die
Rest-Sperre blieb deshalb korrekt geschlossen. Die verbindliche NachprÃƒÂ¼fung
verwendet einen festen kleinen Stand aus HEAD plus genau dieser Korrektur,
ohne Git-Klon, Aufgabenbranch oder Bildarchiv. Nur das benÃƒÂ¶tigte Ventilbild
und die Beschreibungsdateien wurden ÃƒÂ¼bernommen. Fremde laufende Arbeiten an
GUI-Historienkompression und Testauswahl gehÃƒÂ¶ren nicht zu dieser Korrektur.

Neue Auswahl: nur die zwei neuen Testfunktionen (drei parametrisierte FÃƒÂ¤lle)
in `test_manual_test_runner.py`. Bestehende, auch korrigierte Tests bleiben rest.
Die drei ursprÃƒÂ¼nglich gemeldeten FehlereintrÃƒÂ¤ge wurden unter freier Testsperre
gezielt entfernt; andere FehlereintrÃƒÂ¤ge blieben erhalten. Das Entfernen hat
keinen Test als bestanden markiert.

Maschinenlesbare Ergebnisse und genaue Restauswahl:
[PrÃƒÂ¼fnachweise](../artifacts/test-evidence/runner-fixes-2026-12-31/verification.json).

Verbindliches Ergebnis: **3 neue und 54 bestehende Fälle bestanden**.
Davon 36 bestehende Runner-Fälle, alle 15 Beschreibungsfälle und drei
Workspace-/Diagnostikfälle. Die drei realen Ventil-Konvertierungen sind enthalten.
Der Windows-Aufräumfehler trat dabei nicht erneut auf. Beide Stufen behielten
einen identischen Fingerprint vor und nach dem Lauf. Keine vollständige
Restabnahme und keine Aussage, dass alle GitHub-Fehler damit behoben seien.
