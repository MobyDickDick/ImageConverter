# AP3: dauerhaftes Formmodellgedächtnis

`manifest.json` friert vier Trainings- und sechs unabhängige synthetische
Prüfgeometrien, Beschreibung, Seed und Budgets ein. Die Definitionen stammen aus
dem vorab versionierten Werkzeug `tools/evaluate_form_strategy_memory.py`.

`summary.json` übernimmt ausschliesslich bereits auf GitHub Actions erzeugte
Messdaten von `3a498bc11a5cfaf0853e8b87fef36290481a8dfd`:

- 72 Prüfversuche: zwei Plattformen, sechs neue Bilder, drei Wiederholungen und
  feste beziehungsweise gelernte Modellreihenfolge.
- Acht Trainingsversuche, getrennte und unveränderte Trainingsdatenbanken sowie
  Quell-, Beschreibungs- und Original-SVG-Hashes.
- Unabhängige MuPDF-/librsvg-Messwerte für die tatsächlich ausgegebenen SVGs;
  Modellreihenfolge, Auswahl, Abbruch und Bindung der geladenen Historie.

Jeder neue Prüffall startet mit derselben Trainingskopie; weder andere Prüfbilder
noch frühere Wiederholungen beeinflussen die Reihenfolge. Beide Verfahren
bestehen stets 6/6. Die Median-Suchzeit sinkt Ubuntu 1,872 → 1,319 Sekunden und
Windows 1,703 → 1,423 Sekunden. Die einmaligen Trainingskosten sind separat
erfasst. Dies ist eine begrenzte Prüfung innerhalb der Kreis-Pfeil-Familie,
keine neue reale Katalog- oder Familienabnahme.

Die Windows-Messwerte stammen aus dem ersten Versuch des angegebenen Laufs.
Sein Nutzenvergleich besteht; ein bestehender Zeitmessungstest scheitert um
sieben Millisekunden. Der Abschlussstand macht dessen simulierte Verzögerung
robuster, ohne die Deadline oder Prüfbedingungen zu ändern, und prüft erneut.

[Vollständige Actions-Artefakte](https://github.com/MobyDickDick/ImageConverter/actions/runs/47498807072),
[aktueller PR-Status](https://github.com/MobyDickDick/ImageConverter/pull/2112/checks)
und [Verhalten, Abnahme und Grenzen](../../../docs/adaptive_form_memory_2026-12-05.md).
