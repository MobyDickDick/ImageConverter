# ADAPTIVE-FORMMODELS-AP4 · Reale Wirkungsmessung

Die vorab eingefrorene reale Prüfmenge und elf bestehende Regressionen werden
über die echte CLI auf Ubuntu und Windows dreimal gepaart verglichen.
[Protokoll, Eingaben und Grenzen](../artifacts/evaluation/adaptive_catalogue_v1/README.md),
[Manifest](../artifacts/evaluation/adaptive_catalogue_v1/manifest.json).

Der Workflow `adaptive-catalogue.yml` prüft zusätzlich, dass fehlende Paare,
geänderte Originale/Beschreibungen, verlorene Pässe und ein bloss schnellerer
Lauf ohne zusätzliche Erfolge keine positive AP4-Abnahme erzeugen.
Die breite bestehende CI läuft ebenfalls am Pull Request.

Status: Actions-Messung und Abschlussbericht stehen noch aus. Das Qualitätsziel
wird erst anhand der unveränderten Prüfmenge beurteilt. Runtime, Beschreibungen
und Qualitätsgrenzen wurden für dieses Messpaket nicht geändert.
