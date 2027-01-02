# Bisherige Überarbeitungen: konsolidierte Bestandsaufnahme

Stand: 30.12.2026, HEAD bei Sichtung `b750a8710`, Branch `test`.
Grundlage: erhaltene Konzepte, Berichte, ausgewählte Codepfade, Git-Historie und
ein erreichbarer früherer Chat. Keine neue Konvertierung oder vollständige
Codeprüfung. Die folgende Liste bündelt belegte Entwicklungsrichtungen; sie
behauptet weder genau sieben Benutzeranfragen noch einen vollständigen Zugriff
auf alle früheren Gespräche. Historische Erfolgsangaben sind dem jeweiligen
Bericht entnommen und wurden hier nicht neu ausgeführt.

| Versuch / Zeitraum | Ziel und Quellen | Belegter Stand und Grenze | Konsequenz |
|---|---|---|---|
| 1. Semantische Rekonstruktion, Mai | [Zielprüfung](umsetzungscheck_bild_semantik_2026-05-15.md), [V2](v2_bezier_detection_strategy_2026-05-14.md), [V5](v5_semantic_text_representation_2026-05-14.md), [V6](v6_semantic_iterative_redraw_algorithm_2026-05-14.md), [V7](v7_roundtrip_training_pipeline_2026-05-14.md) | Breites Konzept für Primitive, Sprache, Optimierung und Rückerkennung. Der spätere Audit öffnet V2–V7 wieder: Spezifikation und Teilcode belegten keine vollständige Abnahme. | Offene Verträge weiterführen, alte Häkchen nicht als Produktbeweis übernehmen. |
| 2. Manuelle Rekonstruktion und Variation | [Grundsätze](plan_b_principles.md), [Lernablauf](plan_b_learning_workflow.md), [Workbench](plan_b_workbench.md) | Vorlagen, Varianten und Rückkonvertierung als Lernmittel beschrieben. Synthetischer Roundtrip belegt keine unbekannten realen Familien. | Vorlagenwissen erhalten; ausdrücklich gewählten Vorlagenmodus vom automatischen Modus trennen. Keine Wiederaufnahme ausgeschlossener Testserien. |
| 3. PNG und Beschreibung als inverse Grafik, Oktober | [Blueprint](png_description_to_svg_implementation_blueprint.md), [Arbeitspakete](next_arbeitspakete_png_semantic_svg_2026-10-03.md) | Gemeinsamer Szenenvertrag, natives SVG und Endprüfung formuliert. Blueprint benennt selbst fehlende durchgängige Messbelege. | Diesen gemeinsamen Vertrag konsolidieren statt einen weiteren parallelen Konverter zu beginnen. |
| 4. Adaptive Suche, Bots und neuronale Erkennung, Oktober | [Adaptive Suche](adaptive_conversion_search_2026-10-18.md), [Komponentenplan](component_value_and_neural_detection_plan_2026-10-18.md), [Konzeptaudit](concept_audit_2026-10-22.md) | Audit berichtet produktive iterative Suche, aber keinen belastbaren allgemeinen Zusatznutzen des Netzes: analytisch 71/90, mit Netz 72/90 im begrenzten Versuch. Botbeiträge nicht pauschal belegt. | Strategien einzeln mit Nenner und Herkunft auswerten. Mehr Komponenten sind kein Erfolgsnachweis. |
| 5. Allgemeine Struktursuche und native Geometrie, Oktober/November | [Strukturoperatoren](next_arbeitspaket_2026-10-23_structure_operators.md), [gemischte Topologie](next_arbeitspaket_2026-11-04_mixed_topology.md), [Kurven](next_arbeitspaket_2026-11-15_curve_proposals.md) | Begrenzte positive Abnahmen für Hinzufügen/Entfernen/Ersetzen, Überdeckung und Formen; breite reale Übertragung bleibt separat offen. | Gute allgemeine Operatoren behalten, fehlende Struktur vor reiner Feinoptimierung prüfen. |
| 6. Gemeinsame Suchsteuerung und adaptives Gedächtnis, November/Dezember | [Suchsteuerung](next_arbeitspakete_2026-11-21_gemeinsame_suchsteuerung.md), [Fortsetzung](model_continuation_2026-11-28.md), [Budget](adaptive_form_budget_2026-12-04.md), [Gedächtnis](adaptive_form_memory_2026-12-05.md) | Adapter, Weiterlaufen nach schlechten Entwürfen und historische Beobachtungen dokumentiert. [Strategiebericht](conversion_strategy_2026-12-05.md) zeigt trotzdem falsches Inventar trotz Tausender Bewertungen. | Suchaufwand muss strukturell sinnvoll sein; Historie darf keine verborgenen Zielparameter liefern. |
| 7. Isolierter explorativer Kern, Ende November | [AP0](exploratory/AP0_Architekturanalyse_ImageConverter.md), [AP1](exploratory/AP1_Isolierter_Konvertierungskern.md), [AP2](exploratory/AP2_Flexible_geometrische_Repraesentation.md), `src/exploratory/` | Kleine synchrone API und flexible Szenen vorhanden; AP1 interpretiert Beschreibung noch nicht und hält Freigabe ausdrücklich falsch. | Als überschaubare Schnittstelle bewerten; nicht mit fertiger Produktion verwechseln. |
| 8. Beschreibung, Symmetrie und Vorlagenübergabe, Dezember | [Vertragsabdeckung](description_contract_coverage_2026-12-06.md), [Vorlagenprüfung](template_review_and_search_2026-12-12.md), [Workerübergabe](template_worker_handoff_2026-12-12.md) | Konkrete verlorene Vorlagenstarts und unübersetzte Symmetrie belegt; Korrekturen beschrieben, damalige reale Endabnahmen offen. | Durchgängiger Vorlagen-Nachweis von Laden über Suche bis Export und sichtbare Übersetzungsbilanz. |
| 9. Katalogqualität, Plateau und Stabilisierung, Dezember | [Plateau](conversion_plateau_2026-12-13.md), [Katalogpakete](next_arbeitspakete_2026-12-13_katalogkonvertierung.md), [Phase 0](phase_0_stabilisierung.md), [aktuelle Regressionen](phase_0_regression_checks_2026-12-30.md) | Plateaubericht: 627 Pixelpässe, keine umfassende fachliche Quote. KATALOG-01–06 bearbeiten Status, Quellen, Inventar, Beziehungen und Nutzen. Stabilisierung ist Voraussetzung, kein weiterer Algorithmusbeweis. | Bestehende Pakete unter einer Aufgabenführung fortsetzen; keine zweite konkurrierende Prioritätenliste. |

## Direkter Gesprächsbeleg

Erreichbarer Chat „Konvertierung korrigieren“, 29.11.2026,
ID `6b0c3c62-928c-83eb-b168-0431a60871b3`: Der Benutzer beanstandet langsame
Konvertierung, verlangt eine manuelle Zufriedenheitsfreigabe und meldet das
Versagen bei AC0120_M trotz eingefügter Musterlösung. Dieser gelesene Chat
enthält die Anfrage, keinen belegten Abschluss. Damit ist die Vorlagenforderung
keine neue Nebenanforderung. Weitere Gespräche wurden nicht vollständig erschlossen.

## Aktueller gespeicherter Zahlenstand

Quelle: [aktueller Verweis](../artifacts/gui/catalog-quality/current.json),
[Bericht vom 30.12.2026](../artifacts/gui/catalog-quality/f1367c263e444b58be70e09bd1995173/report/summary.json),
erzeugt `2026-12-30T09:12:49.847845+00:00`.

| Status | Anzahl |
|---|---:|
| Pixelpass | 786 |
| Pixelprüfung fehlgeschlagen | 919 |
| Kein SVG | 52 |
| Reserviert | 27 |
| Messfehler | 2 |
| Gesamt | 1.786 |

Der Bericht meldet `measurements_computed=1`; seine Zusammenstellung ist deshalb
kein neuer Gesamtkonvertierungslauf. 379 archivierte Paare und 346 archivierte
aktuelle Pixelpässe sind andere Mengen. Die Textdatei `successed_conversions.txt`
enthält bei Sichtung nur 48 nichtleere Zeilen und ist keine vollständige Liste
der 786 Pixelpässe. Beschreibungen sind laut Bericht für alle 1.786 Bilder vorhanden;
deren Vollständigkeit, Widerspruchsfreiheit und Umsetzung folgen daraus nicht.

## Was daraus folgt

Der wiederkehrende Engpass liegt zwischen sprachlichem Verständnis, geeigneter
Struktur, Erhalt guter Vorlagen und ehrlicher Endfreigabe. Mehr Suchzeit allein
repariert weder ein falsches Inventar noch einen verlorenen Vorlagenstart.
Die bisherigen Versuche werden im [gemeinsamen Konzept](konvertierung_neukonzept_2026-12-30.md)
zusammengeführt. Ungeprüfte historische Abnahmen bleiben offen; vorhandene
allgemeine Verfahren und manuelle Arbeit werden nicht verworfen.
