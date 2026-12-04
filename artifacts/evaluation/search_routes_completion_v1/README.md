# SEARCH-ROUTES-03 · Gesamtabnahme

Die Runtimeänderung ist in [PR 2108](https://github.com/MobyDickDick/ImageConverter/pull/2108)
nach der definierten Adapterabnahme abgeschlossen. Geprüfter Implementierungsstand:
`0280bff6f235cce198c0a9aa29887f3550a64c1e`. Alle elf Workflows sind grün,
einschliesslich sämtlicher 56 Jobs der breiten CI und aller acht Katalog-Shards.
Die 649 gezielten Testausführungen haben keine Fehler oder Skip-Fälle.
Die Katalogberichte bestätigen 1.783 Prozessabschlüsse ohne Prozessfehler;
Entwürfe sind dadurch nicht als hochwertige Konvertierungen freigegeben.

- [Verträge und Umfang](../../../docs/search_routes_completion_2026-12-04.md)
- [Läufe, JUnit-Zahlen, Artefakt- und Berichtshashes](summary.json)
- [Feste Eingaben, Entscheidungen und SVG-Vergleichshashes](checks.json)

Alle Tests, Konvertierungen und Vergleiche laufen ausschliesslich auf GitHub
Actions. Die lokale Zusammenstellung liest nur bereits erzeugte ZIP-, JSON-
und JUnit-Dateien. Rohe Kandidaten, vollständige Logs und Raster bleiben in den
zugehörigen Actions-Artefakten; diese Dateien enthalten kompakte Prüfmetadaten.

Die ursprünglichen nativen Ausgangsdaten und Budgets bleiben auf beiden Seiten
gleich: 17 Modelle, drei Seeds, 180 Sekunden und 16.000 Renderings je Bild gegen
den unveränderten Commit `b943fac955d9b2d24b960ff2110bc5aa81100d17`. Der axiale
Vergleich behält seinen eigenen früheren Baseline-Commit sowie 15 Fälle,
drei Seeds, 60 Sekunden und 600 Renderings. Historische Fehler bleiben in
`checks.json` ausdrücklich als Fehler der Baseline erhalten.

Für eine erneute Abnahme die Workflows **Search route completion**, **Axial
panel search adapter** und **Local completion checks** auf GitHub Actions für
den gewünschten Branch ausführen. Der statische Inventarexport verlinkt die
Verhaltenstests; allein die statische Erreichbarkeit bestätigt keine Abnahme.
