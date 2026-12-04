# SEARCH-ROUTES-03 · Erster Modelladapter: Alarmglocke

> Historischer Teilstand. SEARCH-ROUTES-03 ist inzwischen im definierten
> Adapterumfang vollständig abgenommen; siehe [Gesamtabnahme und Prüfgrenzen](search_routes_completion_2026-12-04.md).

Stand: 4. Dezember 2026. Einzelschritt des ausdrücklich schrittweisen AP 3;
die übrigen 18 Spezialfits sowie semantische, Composite- und Bauteilsuchen
bleiben offen. Die historische Bestandsaufnahme wurde nicht überschrieben.

Der Glockenfitter verwendet jetzt die vorhandene gemeinsame Registrierung.
Ein modellspezifischer Adapter beschreibt 58 Geometrie-/BGR-Parameter,
Schrittweiten, Farbgrenzen, feste neutrale Füllungen und gekoppelte
Körper-/Rand-/Klöppelgrenzen. Quadratische Schallbögen behalten ihre eigenen
Kontrollpunkte; diese dürfen über die sichtbaren Endpunkte hinausreichen.
Die beschriebenen sieben nativen Zeichenelemente werden nicht erweitert.

Die analytische Registrierung behält ihren bisherigen Koordinatenablauf.
Weitere, vom vollständigen 64-Bit-Seed bestimmte Starts verschieben Körper,
Klöppel und die vier Bögen gemeinsam. Sie werden nur im verbleibenden
Bildbudget geprüft. Die bisherige 1'746-Rendergrenze umfasst jetzt auch die
fünf Einzelteil-Gegenproben; Bilddeadline und Cache werden nicht neu eröffnet.
Eine bereits modellgültige Version bleibt erhalten, wenn ein späterer Zweig
schlechter ist oder seine Modellprüfung verfehlt. Die Standardregistrierung
anderer Modelle behält zwei Durchläufe und ihre bisherige Seed-Reihenfolge.

Nicht unterstützte Beschreibungen werden im produktiven Dispatcher ausdrücklich
von unterstützten, aber analytisch gescheiterten Fits unterschieden.
Die vorhandene Fremdobjektprüfung, fünf Einzelteil-Gegenproben und alle
abschliessenden Beschreibungs-/Bildgates bleiben erhalten. Suchadapter und
tatsächliche Suchzähler werden in den bestehenden Diagnoseberichten gesichert.

## Eingefrorener Vergleich

Vor der Runtimeänderung wurden vier vorhandene Rasterfälle, drei unabhängig
konstruierte Fälle und drei Negativfälle bei Seeds 17, 18 und 2^64−1 gemessen.
Beide Seiten verwenden dieselben Pixel-/Beschreibungshashes, 60 Sekunden und
1'800 Bildrenderings, bei unveränderter Modellgrenze von 1'746 Renderings.

| Nachweis | Vorher | Nachher |
| --- | ---: | ---: |
| Modellgültige Kandidaten aus 21 Positivläufen | 21 | 21 |
| Vollständige Pixelpässe | 18 | 18 |
| Abgelehnte Negativläufe | 9 | 9 |
| Höchste Renderzahl pro Fit | 1280 | 1555 |

Die drei neutralen Läufe sind weiterhin nur modellgültige Entwürfe ohne
vollständigen Pixelpass. Es gibt keinen Nachweis einer höheren Katalogerfolgsquote
oder kürzerer Laufzeit. Zusätzliche Sucharbeit bleibt ausdrücklich sichtbar.

[Inventar, Hashes und Messberichte](../artifacts/evaluation/search_routes_alarm_bell_v1/manifest.json).
Die Verhaltenstests prüfen unabhängige Geometrie, einen schlechten Start,
Seed-Wiederholung mit tatsächlich unterschiedlichen Geometrien, unmögliche
Eingaben sowie gemeinsame Render- und Zeitgrenzen. Der vorhandene echte
Runtime-/Reflexionstest prüft zusätzlich die Weitergabe der Adapterdiagnose.

Wiederholung in der Projektumgebung:

```sh
python -m pytest -q tests/test_alarm_bell_runtime.py tests/test_alarm_bell_search_adapter.py
python -m tools.evaluate_alarm_bell_adapter --output .tmp/bell-adapter.json --baseline artifacts/evaluation/search_routes_alarm_bell_v1/baseline.json
```

Die vollständigen GitHub-Actions-Ergebnisse gehören zum separaten Pull Request
dieses Einzelschritts. Dieser Nachweis schliesst AP 3 insgesamt nicht ab und
aktiviert keine Plan-B-Testbatterien oder stillgelegten Produktionssuchen.
