# Fehlergruppen und nächste Korrekturen

Momentaufnahme: 2026-12-19T11:17:36.
Quelle: `.tmp/manual-tests/cycle-history.json`. Der laufende Rest-Testlauf verändert diese Liste weiterhin.
Alte Fehlereinträge sind keine Bestätigung eines Fehlers im aktuellen Stand. Kein Test und keine Konvertierung wurde für diese Analyse gestartet.

## Arbeitsreihenfolge

Fortsetzung auf `codex/fix-triangle-reference-binding`: Die Dreieck-Zuordnung
bindet ergänzende linke/rechte Verweise bei einem Paar an feste Objekte und
beachtet einzeln deklarierte Seiten auch bei umgekehrter Reihenfolge. Neben
„Spitze nach …“ wird „zeigt nach …“ ausgewertet. Mehrdeutige Verweise und
widersprüchliche Richtungen bleiben Fehler.

Neue Regressionen stehen in `tests/test_triangle_reference_binding.py` und sind
als einzige neue Auswahl im manuellen Testplan eingetragen. Bestehende Tests
einschliesslich des bisherigen neuen Registrierungstests gehören zu `rest`.
Keine Tests oder Konvertierungen wurden gestartet; die erneute Prüfung steht aus.

Bei gesperrten Lauf-Locks (kein aktiver Rest-/Hintergrundlauf) wurden genau 28
fehlgeschlagene Arrow-Pair-Einträge mit `unresolved_tip_direction_scope` aus
`cycle-history.json` entfernt. Andere Einträge bleiben erhalten; es wurde kein
Ergebnis auf bestanden gesetzt. Die entfernten Einträge sind zur Nachvollziehbarkeit
in `.tmp/manual-tests/triangle-reference-removed-errors.json` abgelegt.

- [x] Bestehende Fehlereinträge lesend gruppieren.
- [x] Gemeinsame Ursache der Dreieck-Verweise im Code eingrenzen.
- [ ] Nach Abschluss des vom Benutzer gestarteten Laufs neue Ergebnisse mit dieser Momentaufnahme abgleichen.
- [x] Eindeutige Dreieck-Verweise an die vorhandenen Objekte binden; unklare und widersprüchliche Verweise weiter zurückweisen.
- [x] Neue Regressionen für linkes/rechtes Dreieck, vertauschte Reihenfolge, unklare Verweise und widersprüchliche Richtungen vorbereiten.
- [ ] Exportwarnungen anhand der tatsächlichen Exportprüfungen untersuchen; Qualitätsanforderungen beibehalten.
- [ ] Quadrat-Testvertrag mit dem tatsächlichen geometrischen Vertrag abgleichen.
- [ ] Verbleibende Modellfehler getrennt nach fehlendem Kandidaten, abgelehnter Struktur und unzureichender Pixelqualität bearbeiten.
- [ ] Nur neue Testfunktionen unter `new` eintragen; vorhandene Tests bleiben bei `rest`.
- [ ] Nach Korrekturen nur betroffene Fehlereinträge bei inaktivem Testlauf entfernen; erneute Prüfung bleibt offen.

## Befunde aus der Codelektüre

### Dreieck-Verweise

`orientations()` in `src/iCCModules/imageCompositeConverterSceneConstraints.py` bindet bestimmte Referenzen nur bei genau einem Dreieck oder einem universellen Verweis. Bei mehreren Dreiecken kann ein einzelner bestimmter Verweis ohne Ziel bleiben. In diesem Fall entsteht `unresolved_tip_direction_scope`. Seitenbezogene Referenzen müssen eine konsistente Objektidentität erhalten; blosses Unterdrücken der Fehlermeldung wäre keine Korrektur.

### Testhistorie

`tools/manual_test_runner.py` verwendet bereits eindeutige temporäre Dateien, Wiederholungen bei PermissionError und ein Ergebnisjournal mit ausstehenden Aktualisierungen. Die alten Meldungen nennen noch die feste Datei `cycle-history.json.tmp`. Deshalb zuerst Ergebnisse des aktuellen Laufs auswerten, keine vorschnelle weitere Änderung.

### Export und Nachrichten

`src/imageConverterGui.py` setzt bei nicht bestandener Exportprüfung die Qualität auf `warning` und ersetzt die Nachricht. Das kann sowohl Qualitätsstatus-Fehler als auch verschwundene ursprüngliche Fehlermeldungen erklären. Die Exportbefunde müssen je Fall geprüft werden; `warning` pauschal durch `passed` zu ersetzen wäre falsch.

### Quadrat-Testvertrag

Zwei vorhandene Tests verlangen für ein beschriebenes Quadrat ein 60×20- bzw. 20×60-Rechteck. Der aktuelle Renderer liefert ein zentriertes 20×20-Quadrat. Hier besteht ein Vertragswiderspruch zwischen Tests und Formbeschreibung, kein ausreichender Beleg für einen Rendererfehler. Bestehende Tests bei einer Anpassung weiterhin unter `rest` belassen.

### Wortlaut-Test

Der alte Fehler betrifft ein NumPy-Array ohne `width`. Die aktuelle Testfunktion übergibt bereits ein PIL-Bild. Erneute Prüfung offen; ohne neuen Befund keine weitere Codeänderung.

## Bestand der Momentaufnahme

| Gruppe | Einträge |
|---|---:|
| 1. Dreiecksspitzen und Objektverweise | 28 |
| 2. Schreiben der Testhistorie | 17 |
| 3. Quellstand während eines Testlaufs verändert | 1 |
| 4. GUI, Exportprüfung und Ergebnisnachrichten | 14 |
| 5. Widerspruch zwischen Quadrat und gestreckter Testgeometrie | 2 |
| 6. Alter Eingabetyp im Wortlaut-Test | 1 |
| 7. Modellsuche, Pixelqualität und weitere Einzelfälle | 28 |

Gesamt: 91 gespeicherte Problem-Einträge (einschliesslich blockierter Tests).

### 1. Dreiecksspitzen und Objektverweise

- `tests/test_arrow_pair_conditions.py::test_independent_geometry_is_not_bound_to_catalog_wording[Dreieck-Linien-False-condition0]` — failed
- `tests/test_arrow_pair_conditions.py::test_independent_geometry_is_not_bound_to_catalog_wording[Dreieck-Linien-False-condition1]` — failed
- `tests/test_arrow_pair_conditions.py::test_independent_geometry_is_not_bound_to_catalog_wording[Dreieck-Linien-False-condition2]` — failed
- `tests/test_arrow_pair_conditions.py::test_independent_geometry_is_not_bound_to_catalog_wording[Dreieck-Linien-False-condition3]` — failed
- `tests/test_arrow_pair_conditions.py::test_independent_geometry_is_not_bound_to_catalog_wording[Dreieck-Linien-True-condition0]` — failed
- `tests/test_arrow_pair_conditions.py::test_independent_geometry_is_not_bound_to_catalog_wording[Dreieck-Linien-True-condition1]` — failed
- `tests/test_arrow_pair_conditions.py::test_independent_geometry_is_not_bound_to_catalog_wording[Dreieck-Linien-True-condition2]` — failed
- `tests/test_arrow_pair_conditions.py::test_independent_geometry_is_not_bound_to_catalog_wording[Dreieck-Linien-True-condition3]` — failed
- `tests/test_arrow_pair_conditions.py::test_independent_geometry_is_not_bound_to_catalog_wording[Dreieck-R\xf6hren-False-condition0]` — failed
- `tests/test_arrow_pair_conditions.py::test_independent_geometry_is_not_bound_to_catalog_wording[Dreieck-R\xf6hren-False-condition1]` — failed
- `tests/test_arrow_pair_conditions.py::test_independent_geometry_is_not_bound_to_catalog_wording[Dreieck-R\xf6hren-False-condition2]` — failed
- `tests/test_arrow_pair_conditions.py::test_independent_geometry_is_not_bound_to_catalog_wording[Dreieck-R\xf6hren-False-condition3]` — failed
- `tests/test_arrow_pair_conditions.py::test_independent_geometry_is_not_bound_to_catalog_wording[Dreieck-R\xf6hren-True-condition0]` — failed
- `tests/test_arrow_pair_conditions.py::test_independent_geometry_is_not_bound_to_catalog_wording[Dreieck-R\xf6hren-True-condition1]` — failed
- `tests/test_arrow_pair_conditions.py::test_independent_geometry_is_not_bound_to_catalog_wording[Dreieck-R\xf6hren-True-condition2]` — failed
- `tests/test_arrow_pair_conditions.py::test_independent_geometry_is_not_bound_to_catalog_wording[Dreieck-R\xf6hren-True-condition3]` — failed
- `tests/test_arrow_pair_conditions.py::test_independent_geometry_is_not_bound_to_catalog_wording[Dreieck-Sch\xe4fte-False-condition0]` — failed
- `tests/test_arrow_pair_conditions.py::test_independent_geometry_is_not_bound_to_catalog_wording[Dreieck-Sch\xe4fte-False-condition1]` — failed
- `tests/test_arrow_pair_conditions.py::test_independent_geometry_is_not_bound_to_catalog_wording[Dreieck-Sch\xe4fte-False-condition2]` — failed
- `tests/test_arrow_pair_conditions.py::test_independent_geometry_is_not_bound_to_catalog_wording[Dreieck-Sch\xe4fte-False-condition3]` — failed
- `tests/test_arrow_pair_conditions.py::test_independent_geometry_is_not_bound_to_catalog_wording[Dreieck-Sch\xe4fte-True-condition0]` — failed
- `tests/test_arrow_pair_conditions.py::test_independent_geometry_is_not_bound_to_catalog_wording[Dreieck-Sch\xe4fte-True-condition1]` — failed
- `tests/test_arrow_pair_conditions.py::test_independent_geometry_is_not_bound_to_catalog_wording[Dreieck-Sch\xe4fte-True-condition2]` — failed
- `tests/test_arrow_pair_conditions.py::test_independent_geometry_is_not_bound_to_catalog_wording[Dreieck-Sch\xe4fte-True-condition3]` — failed
- `tests/test_arrow_pair_runtime.py::test_centered_user_description_selects_triangles_and_blue_crossbar` — failed
- `tests/test_arrow_pair_runtime.py::test_equal_arrow_widths_hold_during_search_and_in_saved_geometry[0.0-#e62320-#226ebc-False]` — failed
- `tests/test_arrow_pair_runtime.py::test_equal_arrow_widths_hold_during_search_and_in_saved_geometry[3.3-#b52d35-#12628e-False]` — failed
- `tests/test_arrow_pair_runtime.py::test_triangle_subject_wording_dispatches_and_keeps_four_native_primitives` — failed

### 2. Schreiben der Testhistorie

- `tests/detailtests/test_conversion_initial_pass_helpers.py` — error
- `tests/detailtests/test_error_metric_helpers.py` — error
- `tests/detailtests/test_geometry_ir_optimizer_helpers.py` — error
- `tests/detailtests/test_manual_test_runner.py` — error
- `tests/detailtests/test_semantic_ac08_params_helpers.py` — error
- `tests/detailtests/test_semantic_family_rules_helpers.py` — error
- `tests/detailtests/test_semantic_only_satisfaction_gate.py` — error
- `tests/test_arc_shaft_runtime.py` — error
- `tests/test_catalog_background_conversion.py` — error
- `tests/test_catalog_conversion_reserves.py` — error
- `tests/test_catalog_svg_inventory.py` — error
- `tests/test_catalog_updates.py` — error
- `tests/test_clipped_gradient_parent.py` — error
- `tests/test_conversion_search_scheduler.py` — error
- `tests/test_crossed_gradient_panel_runtime.py` — error
- `tests/test_curve_checker.py` — error
- `tests/test_image_composite_converter.py` — error

### 3. Quellstand während eines Testlaufs verändert

- `source_state` — error

### 4. GUI, Exportprüfung und Ergebnisnachrichten

- `tests/test_colored_symmetric_circle_lines.py::test_real_worker_and_independent_renderer[quick-17-False]` — failed
- `tests/test_colored_symmetric_circle_lines.py::test_real_worker_and_independent_renderer[quick-18-False]` — failed
- `tests/test_colored_symmetric_circle_lines.py::test_real_worker_and_independent_renderer[normal-17-False]` — failed
- `tests/test_colored_symmetric_circle_lines.py::test_real_worker_and_independent_renderer[quick-17-True]` — failed
- `tests/test_current_svg_reuse.py::test_real_sample_run_follows_raster_and_next_attempt_reuses_saved_svg[faded.svg]` — failed
- `tests/test_current_svg_reuse.py::test_real_sample_run_follows_raster_and_next_attempt_reuses_saved_svg[without_template.svg]` — failed
- `tests/test_description_guided_conversion.py::test_unknown_description_finishes_without_manufacturing_pixel_geometry[Ein unbekanntes Bauteil.]` — failed
- `tests/test_description_guided_conversion.py::test_unknown_description_finishes_without_manufacturing_pixel_geometry[Die Form ist wie AC9999.jpg.]` — failed
- `tests/test_image_converter_gui.py::test_bottom_arrow_user_description_reaches_real_gui_converter[bottom_user-M]` — failed
- `tests/test_image_converter_gui.py::test_bottom_arrow_user_description_reaches_real_gui_converter[bottom_user-S]` — failed
- `tests/test_image_converter_gui.py::test_bottom_arrow_user_description_reaches_real_gui_converter[tubes_catalog-M]` — failed
- `tests/test_image_converter_gui.py::test_bottom_arrow_user_description_reaches_real_gui_converter[tubes_catalog-S]` — failed
- `tests/test_image_converter_gui.py::test_red_crossbar_user_description_reaches_real_gui_converter` — failed
- `tests/test_image_converter_gui.py::test_centered_arrow_user_description_reaches_real_gui_converter` — failed

### 5. Widerspruch zwischen Quadrat und gestreckter Testgeometrie

- `tests/test_image_composite_converter.py::test_backbottom_square_description_builds_catalog_free_rect_ir` — failed
- `tests/test_image_composite_converter.py::test_backbottom_square_description_scales_to_vertical_variant_canvas` — failed

### 6. Alter Eingabetyp im Wortlaut-Test

- `tests/test_description_wording_hints.py::test_wording_hint_survives_unknown_raster_check_without_rewriting_input` — failed

### 7. Modellsuche, Pixelqualität und weitere Einzelfälle

- `tests/test_bottom_stem_letter_disk_runtime.py::test_catalog_and_saved_acceptance[AC0921_M.jpg]` — failed
- `tests/test_checkbox_checkmark_runtime.py::test_runtime_filename_invariance_and_real_raster` — failed
- `tests/test_circle_linework_runtime.py::test_all_catalog_variants_use_only_observed_pixels_and_description[AC0413_2_L.jpg]` — failed
- `tests/test_circle_linework_runtime.py::test_independent_colors_position_geometry_and_resolution[1-0.5-#315c94-23-0.42]` — failed
- `tests/test_circle_linework_runtime.py::test_runtime_rename_and_parser_do_not_substitute_a_font_glyph` — failed
- `tests/test_description_guided_conversion.py::test_reported_valve_has_circle_triangles_gradient_and_native_text[quick-False]` — failed
- `tests/test_description_guided_conversion.py::test_reported_valve_has_circle_triangles_gradient_and_native_text[explore5-False]` — failed
- `tests/test_description_guided_conversion.py::test_reported_valve_has_circle_triangles_gradient_and_native_text[quick-True]` — failed
- `tests/test_description_registration_search.py::test_generic_runtime_recovers_reported_image_even_without_special_square_fitter[17]` — failed
- `tests/test_description_registration_search.py::test_generic_runtime_recovers_reported_image_even_without_special_square_fitter[18]` — failed
- `tests/test_exact_geometric_forms.py::test_wrong_square_template_is_reconstructed_as_circle_from_a_neutral_source` — failed
- `tests/test_form_strategy_memory.py::test_cli_restarts_share_form_history_through_supervised_workers` — failed
- `tests/test_general_element_search.py::test_reported_image_passes_through_the_general_search` — failed
- `tests/test_general_element_search.py::test_independent_shapes_and_unseen_labels[circle-R-64]` — failed
- `tests/test_general_element_search.py::test_independent_shapes_and_unseen_labels[rect-K-80]` — failed
- `tests/test_general_element_search.py::test_every_object_in_a_mixed_inventory_gets_searched` — failed
- `tests/test_general_element_search.py::test_an_already_passing_model_still_competes_with_the_general_search` — failed
- `tests/test_general_element_search.py::test_real_gui_worker_preserves_and_searches_both_elements[17]` — failed
- `tests/test_general_element_search.py::test_real_gui_worker_preserves_and_searches_both_elements[17422043362057672654]` — failed
- `tests/test_hollow_cross_panel_runtime.py::test_wrong_template_can_switch_to_a_fresh_construction_from_its_own_raster` — failed
- `tests/test_image_composite_converter.py::test_ac08_regression_suite_preserves_previously_good_variants[AC0820_L-semantic_ok]` — timeout
- `tests/test_image_composite_converter.py::test_ac08_regression_suite_preserves_previously_good_variants[AC0835_S-semantic_raster_short_label_disk]` — timeout
- `tests/test_image_composite_converter.py::test_ac08_regression_suite_preserves_previously_good_variants[AC0837_L-semantic_ok]` — failed
- `tests/test_image_composite_converter.py::test_ac0820_l_conversion_keeps_circle_diameter_above_half_image_width` — timeout
- `tests/test_image_converter_gui.py::test_circle_with_left_handle_never_grows_a_residual_rim_line` — failed
- `tests/test_image_converter_gui.py::test_plain_circle_converts_through_real_gui_worker_with_neutral_filename` — failed
- `tests/test_archived_native_models.py::test_archived_native_runtime_passes_the_complete_inventory[GE0346-fit_house_disk]` — failed
- `tests/test_archived_native_models.py::test_archived_native_runtime_passes_the_complete_inventory[GE0204_S-fit_flame_disk]` — failed
