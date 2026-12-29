# Eingefrorene Fehlerbestandsaufnahme, 21. Dezember 2026

Ausgangscommit: `ce1f3f97e64595c904b20348b1ecc1dbf984dafd`. Quellfingerabdruck: `b04d17d3c862c810b5be8e9eac31e51ab1f524501e32e4f3a71d5feb9cfc7842`.

Der bestehende reguläre Rest-Lauf ist abgeschlossen: **{'passed': 9385, 'skipped': 60, 'failed': 44, 'timeout': 2}**. Vorher: **109 neue Tests bestanden**. Vorhandene GitHub-CI: **13 Prüfgruppen erfolgreich, 5 fehlgeschlagen**.

Erfasst sind **46 lokale Fehler-/Timeout-Einträge**, **58 unterschiedliche Test- oder CI-Vergleichsfälle** und die **14 Unterfälle** des bereits enthaltenen CI-Archiv-Sammeltests. Die 26 Gruppen beschreiben Symptome und Arbeitsbereiche; sie sind keine Behauptung über die Zahl der Ursachen.

Der Quellfingerabdruck vor und nach dem Lauf sowie bei Abschluss der Bestandsaufnahme ist identisch. Während des abschliessenden Laufabschnitts wurden keine Produkt-, Test-, Plan- oder Katalogkorrekturen vorgenommen. Vorbestehende reine Zeilenendungsänderungen sind privat bytegetreu gesichert. Benutzeränderungen im Hauptcheckout wurden nicht übernommen oder überschrieben.

Diese Liste bleibt als historische Ausgangsbasis erhalten. Reparaturen und ihre Prüfungen werden separat dokumentiert; ein hier gelisteter Fehler wird durch eine Korrektur nicht rückwirkend als bestanden bezeichnet.

## Reihenfolge

Zuerst G01 (eigene Ausrichtungsregression), dann jeweils eine abgegrenzte Gruppe mit eigener Prüfung und überprüfbarem Zwischenstand. Keine zusätzlichen Plan-B- oder Archivkampagnen. Keine Absenkung fachlicher Prüfschwellen zum Erreichen grüner Tests.

| Gruppe | Fälle |
|---|---:|
| G01 – Gemeinsame Ausrichtung und Erhalt der Vorlagenteile | 4 |
| G02 – Vergleich und Auswahl von Vorlagenkandidaten | 1 |
| G03 – Katalogbeschreibung und veraltete Texterwartungen | 4 |
| G04 – CMD-Start/Stop und Python-Testumgebung | 1 |
| G05 – Startfilter und Topologie-Reihenfolge | 2 |
| G06 – GUI-Ausgabe ohne vollständigen Modellnachweis | 11 |
| G07 – Flammenmodell und Katalogvergleich | 7 |
| G08 – Kurzbeschriftung: Zeitüberschreitung | 1 |
| G09 – Quadratische Beschriftung: Zeitüberschreitung | 1 |
| G10 – Geometriesuche und zeitabhängige Fortschrittserwartung | 1 |
| G11 – Dreiecksbadge und Populationssuche | 1 |
| G12 – Radialmodell: Routenvertrag | 1 |
| G13 – Radialmodell: fehlender vollständiger Nachweis | 1 |
| G14 – GUI-Meldung nach erfolgreicher Vorlagenkorrektur | 1 |
| G15 – Zickzack: eingefrorene beschnittene Fälle | 2 |
| G16 – Gemischte Strichrollen und Symmetrie beim Suchstart | 1 |
| G17 – Referenzen und unabhängige Exportprüfung | 5 |
| G18 – Hausmodell: plattformabhängiger vollständiger Nachweis | 1 |
| G19 – Archiv-Sammelprüfung im bestehenden CI | 1 |
| G20 – Attributions- und Ablationskontrollen | 1 |
| G21 – Gemeinsame Strichbreite bei Vorlagen- und Vektorsuche | 2 |
| G22 – Dreiwegeventil: Auto-Routing und Suchdauer | 1 |
| G23 – Dreiflügel-Kreis: Kontaktrelation und GUI-Abschluss | 4 |
| G24 – Anonymer GUI-Upload: unabhängige Bildqualität | 1 |
| G25 – Schriftmessung: beobachtete rH-Ausdehnung unter Linux | 1 |
| G26 – Vorhandener CI-Workbench-Test: SVG-Abmessungen | 1 |

## G01 – Gemeinsame Ausrichtung und Erhalt der Vorlagenteile

Eigene Regression zuerst prüfen; isolierter Vorversuch zur ursprünglichen Zeitreserve vorhanden, im eingefrorenen Stand unverändert.

- **failed** `tests/test_sample_orientation.py::test_mirrored_colors_are_not_calibrated_at_the_wrong_positions`
  Meldung: E   AssertionError: {'accepted': 4, 'alignment': {'mirror_axis': None, 'mirrored': False, 'rotation_degrees': 0.0, 'scale_x': 1.0, ...}, 'alignment_search': {'candidate_evaluations': 74, 'elapsed_seconds': 2.578, 'frame_adjustments': 0, 'full_scene_validations': 0, ...}, 'continuation': {'anchored_resize_actions': {},
- **failed** `tests/test_sample_orientation.py::test_refine_fits_rotated_and_mirrored_samples[123--1-1-0.9--4.0-2.0]`
  Meldung: E   AssertionError: {'accepted': 4, 'alignment': {'mirror_axis': None, 'mirrored': False, 'rotation_degrees': 0.0, 'scale_x': 0.25, ...}, 'alignment_search': {'candidate_evaluations': 85, 'elapsed_seconds': 2.578, 'frame_adjustments': 0, 'full_scene_validations': 0, ...}, 'continuation': {'anchored_resize_actions': {},
  CI: [Sample seed diversity / sample-seeds (windows-latest, current)](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641607/job/156828428308) – AssertionError: assert {'cx': '43', ...rk', 'r': '4'} == {'cx': '43', ...rk', 'r': '4'}
  CI: [Local completion checks / pytest-profile-matrix (extended, 60, 3, 8)](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641644/job/156828467941) – AssertionError: assert {'id': 'head'... 59,57 42,66'} == {'id': 'head'... 59,57 42,66'}
- **failed** `tests/test_sample_orientation.py::test_refine_fits_rotated_and_mirrored_samples[37-1-1-0.8-5.0--3.0]`
  Meldung: E   AssertionError: assert {'id': 'frame', 'x': '35', 'y': '20', 'width': '32', 'height': '50.47715', 'stroke-width': '2'} == {'id': 'frame', 'x': '35', 'y': '20', 'width': '32', 'height': '50', 'stroke-width': '2'}
- **failed** `tests/test_sample_orientation.py::test_white_canvas_backing_stays_on_canvas_during_rotation[90]`
  Meldung: E   assert None is not None

## G02 – Vergleich und Auswahl von Vorlagenkandidaten

CI meldet höheren Pixelabstand beim Kreuzpanel; Ursache noch offen.

- **nur CI** `tests/test_sample_alignment.py::test_uploaded_crossed_panel_is_shrunk_without_losing_its_minus`
  CI: [Local completion checks / shared-search-context](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641644/job/156828467198) – assert 0.0017451877483019352 < 0.0016856586560606958

## G03 – Katalogbeschreibung und veraltete Texterwartungen

Aktuelle Bilder/Beschreibungen gegen die alten Testannahmen prüfen; keine Katalogdaten zum blossen Bestehen umschreiben.

- **failed** `tests/test_ac0304_outline_description.py::test_catalog_preserves_downward_triangle_outline[descriptions]`
  Meldung: E   AssertionError: assert 'ohne f\xfcllung' in 'kreis mit grauem rand und gr\xfcnem hintergrund. im kreis ist ein weisses dreieck ohne hintegrund enthalten, die rechte seite des dreiecks ist senkrecht.  die spitzen des dreieck ber\xfchren den kreisrand. die figur ist symmetrisch bez\xfcglich einer horizontalen symmetr
  CI: [Local completion checks / pytest-profile-matrix (extended, 60, 0, 8)](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641644/job/156828467552) – AssertionError: assert 'ohne füllung' in 'kreis mit grauem rand und grünem hintergrund. im kreis ist ein weisses dreieck ohne hintegrund enthalten, die rechte ...die spitzen des dreieck berühren den kreisrand. die figur ist symmetrisch bezüglich eine
- **failed** `tests/test_ac0304_outline_description.py::test_catalog_preserves_downward_triangle_outline[images_to_convert]`
  Meldung: E   AssertionError: assert 'ohne f\xfcllung' in 'kreis mit grauem rand und gr\xfcnem hintergrund. im kreis ist ein weisses dreieck ohne hintegrund enthalten, die rechte seite des dreiecks ist senkrecht.  die spitzen des dreieck ber\xfchren den kreisrand. die figur ist symmetrisch bez\xfcglich einer horizontalen symmetr
  CI: [Local completion checks / pytest-profile-matrix (extended, 60, 0, 8)](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641644/job/156828467552) – AssertionError: assert 'ohne füllung' in 'kreis mit grauem rand und grünem hintergrund. im kreis ist ein weisses dreieck ohne hintegrund enthalten, die rechte ...die spitzen des dreieck berühren den kreisrand. die figur ist symmetrisch bezüglich eine
- **failed** `tests/test_right_pump_recheck.py::test_xml_separates_filled_and_outline_topologies_without_catalog_references[descriptions]`
  Meldung: E   AssertionError: assert 'Kontur eines nach rechts' in 'Ein gef\xfcllter Kreis mit Kontur enth\xe4lt zwei schr\xe4ge Linien, die bis an den Kreisrand reichen und sich nach rechts ann\xe4hern. Die Form ist symmetrisch bez\xfcglich einer horizontalen Symmetrieachse. Wei\xdfer Hintergrund. Lage, Abmessungen, Strichbreit
  CI: [Local completion checks / pytest-profile-matrix (extended, 60, 4, 8)](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641644/job/156828467776) – AssertionError: assert 'Kontur eines nach rechts' in 'Ein gefüllter Kreis mit Kontur enthält zwei schräge Linien, die bis an den Kreisrand reichen und sich nach rechts ann...orizontalen Symmetrieachse. Weißer Hintergrund. Lage, Abmessungen, Strichbre
- **failed** `tests/test_right_pump_recheck.py::test_xml_separates_filled_and_outline_topologies_without_catalog_references[images_to_convert]`
  Meldung: E   AssertionError: assert 'Kontur eines nach rechts' in 'Ein gef\xfcllter Kreis mit Kontur enth\xe4lt zwei schr\xe4ge Linien, die bis an den Kreisrand reichen und sich nach rechts ann\xe4hern. Die Form ist symmetrisch bez\xfcglich einer horizontalen Symmetrieachse. Wei\xdfer Hintergrund. Lage, Abmessungen, Strichbreit
  CI: [Local completion checks / pytest-profile-matrix (extended, 60, 4, 8)](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641644/job/156828467776) – AssertionError: assert 'Kontur eines nach rechts' in 'Ein gefüllter Kreis mit Kontur enthält zwei schräge Linien, die bis an den Kreisrand reichen und sich nach rechts ann...orizontalen Symmetrieachse. Weißer Hintergrund. Lage, Abmessungen, Strichbre

## G04 – CMD-Start/Stop und Python-Testumgebung

Isolierter Vorversuch mit dem verwendeten virtuellen Interpreter besteht; noch keine Teständerung übernommen.

- **failed** `tests/test_catalog_quality_server.py::test_cmd_launchers_start_and_stop_a_real_server`
  Meldung: E   AssertionError: Traceback (most recent call last):

## G05 – Startfilter und Topologie-Reihenfolge

Erwartete Filteraufrufe fehlen; Produktvertrag und Testdoubles getrennt prüfen.

- **failed** `tests/test_search_start_scope.py::test_search_filters_starts_before_topology[False]`
  Meldung: E   AssertionError: assert [] == ['primary', 'alternative']
  CI: [Local completion checks / pytest-profile-matrix (extended, 60, 0, 8)](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641644/job/156828467552) – AssertionError: assert [] == ['primary', 'alternative']
- **failed** `tests/test_search_start_scope.py::test_search_filters_starts_before_topology[True]`
  Meldung: E   assert not True
  CI: [Local completion checks / pytest-profile-matrix (extended, 60, 0, 8)](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641644/job/156828467552) – assert not True

## G06 – GUI-Ausgabe ohne vollständigen Modellnachweis

Mehrere gespeicherte GUI-Ergebnisse bestehen Bild-, Linien- und Regionsprüfung; Abschlussnachweis bleibt offen. Eine gemeinsame Ursache ist noch nicht belegt.

- **failed** `tests/test_image_converter_gui.py::test_bottom_arrow_user_description_reaches_real_gui_converter[bottom_user-L]`
  Meldung: E   AssertionError: {'attempt_count': 197, 'catalog_background': False, 'continuation_search_summary': {'candidate_evaluations': 184, 'elapsed_seconds': 28.515, 'global_stop_reason': 'time_limit', 'limit_seconds': 28.49375033378601, ...}, 'conversion_policy': 'description_guided_v1', ...}
- **failed** `tests/test_image_converter_gui.py::test_bottom_arrow_user_description_reaches_real_gui_converter[bottom_user-M]`
  Meldung: E   AssertionError: {'attempt_count': 416, 'catalog_background': False, 'continuation_search_summary': {'candidate_evaluations': 284, 'elapsed_seconds': 31.437, 'global_stop_reason': 'time_limit', 'limit_seconds': 31.380956411361694, ...}, 'conversion_policy': 'description_guided_v1', ...}
- **failed** `tests/test_image_converter_gui.py::test_bottom_arrow_user_description_reaches_real_gui_converter[bottom_user-S]`
  Meldung: E   AssertionError: {'attempt_count': 467, 'catalog_background': False, 'continuation_search_summary': {'candidate_evaluations': 307, 'elapsed_seconds': 31.329, 'global_stop_reason': 'time_limit', 'limit_seconds': 31.32077717781067, ...}, 'conversion_policy': 'description_guided_v1', ...}
- **failed** `tests/test_image_converter_gui.py::test_bottom_arrow_user_description_reaches_real_gui_converter[tubes_catalog-L]`
  Meldung: E   AssertionError: {'attempt_count': 212, 'catalog_background': False, 'continuation_search_summary': {'candidate_evaluations': 212, 'elapsed_seconds': 31.656, 'global_stop_reason': 'time_limit', 'limit_seconds': 31.62375521659851, ...}, 'conversion_policy': 'description_guided_v1', ...}
- **failed** `tests/test_image_converter_gui.py::test_bottom_arrow_user_description_reaches_real_gui_converter[tubes_catalog-M]`
  Meldung: E   AssertionError: {'attempt_count': 420, 'catalog_background': False, 'continuation_search_summary': {'candidate_evaluations': 291, 'elapsed_seconds': 31.672, 'global_stop_reason': 'time_limit', 'limit_seconds': 31.625859260559082, ...}, 'conversion_policy': 'description_guided_v1', ...}
- **failed** `tests/test_image_converter_gui.py::test_bottom_arrow_user_description_reaches_real_gui_converter[tubes_catalog-S]`
  Meldung: E   AssertionError: {'attempt_count': 468, 'catalog_background': False, 'continuation_search_summary': {'candidate_evaluations': 308, 'elapsed_seconds': 31.531, 'global_stop_reason': None, 'limit_seconds': 31.53231716156006, ...}, 'conversion_policy': 'description_guided_v1', ...}
- **failed** `tests/test_image_converter_gui.py::test_centered_arrow_user_description_reaches_real_gui_converter`
  Meldung: E   AssertionError: {'attempt_count': 267, 'catalog_background': False, 'continuation_search_summary': {'candidate_evaluations': 162, 'elapsed_seconds': 30.766, 'global_stop_reason': 'time_limit', 'limit_seconds': 30.74772000312805, ...}, 'conversion_policy': 'description_guided_v1', ...}
- **failed** `tests/test_image_converter_gui.py::test_plain_circle_converts_through_real_gui_worker_with_neutral_filename`
  Meldung: E   AssertionError: {'attempt_count': 575, 'catalog_background': False, 'continuation_search_summary': {'candidate_evaluations': 528, 'elapsed_seconds': 37.437, 'global_stop_reason': 'time_limit', 'limit_seconds': 37.39874053001404, ...}, 'conversion_policy': 'description_guided_v1', ...}
- **failed** `tests/test_image_converter_gui.py::test_unedited_user_description_converts_through_real_gui_worker`
  Meldung: E   AssertionError: {'attempt_count': 356, 'catalog_background': False, 'continuation_search_summary': {'candidate_evaluations': 360, 'elapsed_seconds': 35.046, 'global_stop_reason': 'time_limit', 'limit_seconds': 35.04196381568909, ...}, 'conversion_policy': 'description_guided_v1', ...}
- **failed** `tests/test_partitioned_rhombus.py::test_real_gui_worker_converts_anonymous_upload_without_template`
  Meldung: E   AssertionError: {'attempt_count': 145, 'catalog_background': False, 'continuation_search_summary': {'candidate_evaluations': 61, 'elapsed_seconds': 91.906, 'global_stop_reason': 'time_limit', 'limit_seconds': 91.80686235427856, ...}, 'conversion_policy': 'description_guided_v1', ...}
- **failed** `tests/test_plain_vertical_square_stem.py::test_gui_worker_passes_without_changing_description[False]`
  Meldung: E   AssertionError: {'attempt_count': 339, 'catalog_background': False, 'continuation_search_summary': {'candidate_evaluations': 190, 'elapsed_seconds': 30.203, 'global_stop_reason': 'time_limit', 'limit_seconds': 30.171390771865845, ...}, 'conversion_policy': 'description_guided_v1', ...}

## G07 – Flammenmodell und Katalogvergleich

GE0204_S lokal und GE0204_L im CI-Vergleich. Vorversuch bleibt ausserhalb des eingefrorenen Produktcodes.

- **nur CI** `ci:catalogue::comparison (ubuntu-24.04)::GE0204_L::repeat-0`
  CI: [Adaptive real catalogue / comparison (ubuntu-24.04)](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641606/job/156839294266) – Paired pass regression gegenüber baseline
- **nur CI** `ci:catalogue::comparison (ubuntu-24.04)::GE0204_L::repeat-1`
  CI: [Adaptive real catalogue / comparison (ubuntu-24.04)](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641606/job/156839294266) – Paired pass regression gegenüber baseline
- **nur CI** `ci:catalogue::comparison (ubuntu-24.04)::GE0204_L::repeat-2`
  CI: [Adaptive real catalogue / comparison (ubuntu-24.04)](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641606/job/156839294266) – Paired pass regression gegenüber baseline
- **nur CI** `ci:catalogue::comparison (windows-latest)::GE0204_L::repeat-0`
  CI: [Adaptive real catalogue / comparison (windows-latest)](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641606/job/156839294301) – Paired pass regression gegenüber baseline
- **nur CI** `ci:catalogue::comparison (windows-latest)::GE0204_L::repeat-1`
  CI: [Adaptive real catalogue / comparison (windows-latest)](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641606/job/156839294301) – Paired pass regression gegenüber baseline
- **nur CI** `ci:catalogue::comparison (windows-latest)::GE0204_L::repeat-2`
  CI: [Adaptive real catalogue / comparison (windows-latest)](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641606/job/156839294301) – Paired pass regression gegenüber baseline
- **failed** `tests/test_archived_native_models.py::test_archived_native_runtime_passes_the_complete_inventory[GE0204_S-fit_flame_disk]`
  Meldung: E   AssertionError: {'attempts': [{'model': 'native', 'reason': None, 'state': 'draft'}], 'description_scene': {'coverage': 'native inventory and listed relations; legacy style validators remain required', 'deferred_relations': [], 'groups': [], 'inventory': {'circle': 1, 'path': 2, 'polygon': 2}, ...}, 'selected_model
  CI: [Local completion checks / pytest-profile-matrix (extended, 60, 0, 8)](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641644/job/156828467552) – AssertionError: {'attempts': [{'model': 'native', 'reason': None, 'state': 'draft'}], 'description_scene': {'coverage': 'native invent...ups': [], 'inventory': {'circle': 1, 'path': 2, 'polygon': 2}, ...}, 'selected_model': 'native', 'state': 'draft'

## G08 – Kurzbeschriftung: Zeitüberschreitung

AC0835_S: regulärer Worker nach 300 Sekunden beendet.

- **timeout** `tests/test_image_composite_converter.py::test_ac08_regression_suite_preserves_previously_good_variants[AC0835_S-semantic_raster_short_label_disk]`
  Meldung: Fünf Minuten ohne Testabschluss; eigener Worker samt Unterprozessen beendet.

## G09 – Quadratische Beschriftung: Zeitüberschreitung

Unabhängiger T-Fall: regulärer Worker nach 300 Sekunden beendet; Ursache nicht mit G08 gleichsetzen.

- **timeout** `tests/test_labeled_square_runtime.py::test_registration_generalizes_position_scale_color_and_described_glyph[8-T-#a05020-2]`
  Meldung: Fünf Minuten ohne Testabschluss; eigener Worker samt Unterprozessen beendet.

## G10 – Geometriesuche und zeitabhängige Fortschrittserwartung

Erwartete Mindestzahl neuer Geometrien nicht erreicht.

- **failed** `tests/test_gui_search_time.py::test_free_draft_keeps_rendering_new_geometries_and_preserves_best`
  Meldung: E   assert (True and 10 > 10)

## G11 – Dreiecksbadge und Populationssuche

Reale Kandidaten und Arbeitsbudget des Populations-Replays prüfen.

- **failed** `tests/test_joined_triangle_badge.py::test_failed_population_replays_real_candidates_and_uses_larger_work_budget[None]`
  Meldung: E   assert ([] == []

## G12 – Radialmodell: Routenvertrag

GE0280 besteht über primitive_assembly, Test verlangt namentlich die Spezialroute.

- **failed** `tests/test_radial_disk_runtime.py::test_runtime_bypasses_samples_and_embedding_and_is_rename_invariant[GE0280]`
  Meldung: E   AssertionError: assert [['status=primitive_assembly', 'model_state=passed']] == [['status=non_composite_raster_radial_disk', 'model_state=passed']]
  CI: [Local completion checks / pytest-profile-matrix (extended, 60, 2, 8)](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641644/job/156828467753) – AssertionError: assert [['status=pri...tate=passed']] == [['status=non...tate=passed']]

## G13 – Radialmodell: fehlender vollständiger Nachweis

GE0281 liefert draft statt passed; getrennt vom blossen Routennamen prüfen.

- **failed** `tests/test_radial_disk_runtime.py::test_runtime_bypasses_samples_and_embedding_and_is_rename_invariant[GE0281]`
  Meldung: E   AssertionError: assert [['status=non_composite_raster_radial_disk', 'model_state=draft']] == [['status=non_composite_raster_radial_disk', 'model_state=passed']]
  CI: [Local completion checks / pytest-profile-matrix (extended, 60, 2, 8)](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641644/job/156828467753) – AssertionError: assert [['status=non...state=draft']] == [['status=non...tate=passed']]

## G14 – GUI-Meldung nach erfolgreicher Vorlagenkorrektur

Erwarteter Hinweis auf Bildbeschreibung wird durch Exportstatus ersetzt.

- **failed** `tests/test_sample_start_regression.py::test_reported_pump_starts_through_real_gui_worker_and_drops_extra_template_lines`
  Meldung: E   AssertionError: assert 'Bildbeschreibung' in 'SVG verf\xfcgbar. Beide Renderer und unterst\xfctzte Runtime-Beschreibungspr\xfcfungen bestanden. Vollst\xe4ndige fachliche Abnahme: ungepr\xfcft.'

## G15 – Zickzack: eingefrorene beschnittene Fälle

Wiederholte Striche und innerer Rahmen, Fälle 11 und 15. Keine Schwellenwerte lockern.

- **failed** `tests/test_zigzag_panel_runtime.py::test_frozen_ci_crop_runtime_retains_a_validated_result_within_the_image_deadline[1237139773188156879-11]`
  Meldung: E   AssertionError: {'attempts': [{'model': 'repeated', 'reason': None, 'state': 'draft'}], 'description_scene': {'coverage': 'native inventory and listed relations; legacy style validators remain required', 'deferred_relations': [], 'groups': [], 'inventory': {'bar': 1, 'line': 3, 'rect': 2}, ...}, 'quality': {'edge_a
  CI: [Local completion checks / fallback-structure](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641644/job/156828467001) – AssertionError: {'attempts': [{'model': 'repeated', 'reason': None, 'state': 'draft'}], 'description_scene': {'coverage': 'native inve...ound_iou_binary': 0.9198966408268734, 'foreground_mse': 0.0014969991752877831, ...}, 'selected_model': 'repeated'
  CI: [Local completion checks / pytest-profile-matrix (extended, 60, 0, 8)](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641644/job/156828467552) – AssertionError: {'attempts': [{'model': 'repeated', 'reason': None, 'state': 'draft'}], 'description_scene': {'coverage': 'native inve...ound_iou_binary': 0.9198966408268734, 'foreground_mse': 0.0014969991752877831, ...}, 'selected_model': 'repeated'
  CI: [Panel and arrow regressions / repeated-panel-ci-replay](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641728/job/156828259164) – AssertionError: {'attempts': [{'model': 'repeated', 'reason': None, 'state': 'draft'}], 'description_scene': {'coverage': 'native inve...ound_iou_binary': 0.9198966408268734, 'foreground_mse': 0.0014969991752877831, ...}, 'selected_model': 'repeated'
- **failed** `tests/test_zigzag_panel_runtime.py::test_frozen_ci_crop_runtime_retains_a_validated_result_within_the_image_deadline[1237139773188156879-15]`
  Meldung: E   AssertionError: {'attempts': [{'model': 'repeated', 'reason': None, 'state': 'draft'}], 'description_scene': {'coverage': 'native inventory and listed relations; legacy style validators remain required', 'deferred_relations': [], 'groups': [], 'inventory': {'bar': 1, 'line': 3, 'rect': 2}, ...}, 'quality': {'edge_a
  CI: [Local completion checks / fallback-structure](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641644/job/156828467001) – AssertionError: {'attempts': [{'model': 'repeated', 'reason': None, 'state': 'draft'}], 'description_scene': {'coverage': 'native inve...round_iou_binary': 0.8604240282685512, 'foreground_mse': 0.011011502705514431, ...}, 'selected_model': 'repeated'
  CI: [Local completion checks / pytest-profile-matrix (extended, 60, 0, 8)](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641644/job/156828467552) – AssertionError: {'attempts': [{'model': 'repeated', 'reason': None, 'state': 'draft'}], 'description_scene': {'coverage': 'native inve...round_iou_binary': 0.8604240282685512, 'foreground_mse': 0.011011502705514431, ...}, 'selected_model': 'repeated'
  CI: [Panel and arrow regressions / repeated-panel-ci-replay](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641728/job/156828259164) – AssertionError: {'attempts': [{'model': 'repeated', 'reason': None, 'state': 'draft'}], 'description_scene': {'coverage': 'native inve...round_iou_binary': 0.8604240282685512, 'foreground_mse': 0.011011502705514431, ...}, 'selected_model': 'repeated'

## G16 – Gemischte Strichrollen und Symmetrie beim Suchstart

AC0130 startet unter Windows ohne gültige Beobachtung; CI-Bericht nennt Symmetrie- und Bestandsablehnungen.

- **failed** `tests/test_stable_conversion.py::test_reported_originals_mix_strategies_and_preserve_their_start[AC0130.jpg]`
  Meldung: E   assert []
  CI: [Sample and complete search history / contract (windows-latest)](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641622/job/156828258077) – assert []

## G17 – Referenzen und unabhängige Exportprüfung

Mehrere Referenz-Kombinationen bleiben in der Exportprüfung rot.

- **failed** `tests/test_similarity_references.py::test_references_convert_through_real_gui_worker[Form \xe4hnlich wie CATALOG_HANDLE, aber ohne Anschluss. Farben \xe4hnlich wie CATALOG_PAINT.]`
  Meldung: E   AssertionError: ('SVG verfügbar. Exportprüfung: failed. Vollständige fachliche Abnahme: ungeprüft.', '[INFO] Schreibe Konsolen-Output nach: C:\\Users\\marku\\.codex\\worktrees\\model-font-followup\\imageConverter\\.tmp\\manual-tests\\20261221-150123-ba595237\\rest\\tests\\test_similarity_references\\1\\artifacts\\t
  CI: [Local completion checks / pytest-profile-matrix (extended, 60, 0, 8)](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641644/job/156828467552) – AssertionError: ('SVG verfügbar. Exportprüfung: failed. Vollständige fachliche Abnahme: ungeprüft.', '[INFO] Schreibe Konsolen-Output ...verter/ci-profile/extended-0/temporary/test_references_convert_throug3/jobs/210b69d3a2fd4828ac2b1c65f07b853f/outp
- **failed** `tests/test_similarity_references.py::test_references_convert_through_real_gui_worker[Form \xe4hnlich wie HANDLE, aber ohne Anschluss.]`
  Meldung: E   AssertionError: ('SVG verfügbar. Exportprüfung: failed. Vollständige fachliche Abnahme: ungeprüft.', '[INFO] Schreibe Konsolen-Output nach: C:\\Users\\marku\\.codex\\worktrees\\model-font-followup\\imageConverter\\.tmp\\manual-tests\\20261221-150123-ba595237\\rest\\tests\\test_similarity_references\\1\\artifacts\\t
  CI: [Local completion checks / pytest-profile-matrix (extended, 60, 0, 8)](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641644/job/156828467552) – AssertionError: ('SVG verfügbar. Exportprüfung: failed. Vollständige fachliche Abnahme: ungeprüft.', '[INFO] Schreibe Konsolen-Output ...verter/ci-profile/extended-0/temporary/test_references_convert_throug1/jobs/f4f4e234b2884c468d7caca02504875d/outp
- **failed** `tests/test_similarity_references.py::test_references_convert_through_real_gui_worker[Form \xe4hnlich wie ROUND. Ohne Text.]`
  Meldung: E   AssertionError: ('SVG verfügbar. Exportprüfung: failed. Vollständige fachliche Abnahme: ungeprüft.', '[INFO] Schreibe Konsolen-Output nach: C:\\Users\\marku\\.codex\\worktrees\\model-font-followup\\imageConverter\\.tmp\\manual-tests\\20261221-150123-ba595237\\rest\\tests\\test_similarity_references\\1\\artifacts\\t
  CI: [Local completion checks / pytest-profile-matrix (extended, 60, 0, 8)](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641644/job/156828467552) – AssertionError: ('SVG verfügbar. Exportprüfung: failed. Vollständige fachliche Abnahme: ungeprüft.', '[INFO] Schreibe Konsolen-Output ...verter/ci-profile/extended-0/temporary/test_references_convert_throug2/jobs/747c5d36b01f44cc9de50efda7ea513d/outp
- **failed** `tests/test_similarity_references.py::test_references_convert_through_real_gui_worker[Form \xe4hnlich wie ROUND; Farben \xe4hnlich wie PAINT.]`
  Meldung: E   AssertionError: ('SVG verfügbar. Exportprüfung: failed. Vollständige fachliche Abnahme: ungeprüft.', '[INFO] Schreibe Konsolen-Output nach: C:\\Users\\marku\\.codex\\worktrees\\model-font-followup\\imageConverter\\.tmp\\manual-tests\\20261221-150123-ba595237\\rest\\tests\\test_similarity_references\\1\\artifacts\\t
  CI: [Local completion checks / pytest-profile-matrix (extended, 60, 0, 8)](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641644/job/156828467552) – AssertionError: ('SVG verfügbar. Exportprüfung: failed. Vollständige fachliche Abnahme: ungeprüft.', '[INFO] Schreibe Konsolen-Output ...verter/ci-profile/extended-0/temporary/test_references_convert_throug0/jobs/3850d2a79488455e9cf5b4db7d14d235/outp
- **failed** `tests/test_similarity_references.py::test_sample_gui_worker_receives_and_logs_resolved_references`
  Meldung: E   AssertionError: {'attempt_count': 272, 'catalog_background': False, 'continuation_search_summary': {'candidate_evaluations': 332, 'elapsed_seconds': 23.907, 'global_stop_reason': None, 'limit_seconds': 24.891000000061467, ...}, 'conversion_policy': 'description_guided_v1', ...}
  CI: [Local completion checks / pytest-profile-matrix (extended, 60, 0, 8)](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641644/job/156828467552) – AssertionError: {'attempt_count': 1210, 'catalog_background': False, 'continuation_search_summary': {'candidate_evaluations': 1450, 'e...lobal_stop_reason': None, 'limit_seconds': 24.965686629000174, ...}, 'conversion_policy': 'description_guided_v1'

## G18 – Hausmodell: plattformabhängiger vollständiger Nachweis

GE0346 im bereits ausgeführten erweiterten CI-Profil rot.

- **nur CI** `tests/test_archived_native_models.py::test_archived_native_runtime_passes_the_complete_inventory[GE0346-fit_house_disk]`
  CI: [Local completion checks / pytest-profile-matrix (extended, 60, 0, 8)](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641644/job/156828467552) – AssertionError: {'attempts': [{'model': 'native', 'reason': None, 'state': 'draft'}], 'description_scene': {'coverage': 'native invent...inventory': {'circle': 1, 'line': 2, 'polygon': 1, 'rect': 2}, ...}, 'selected_model': 'native', 'state': 'draft'

## G19 – Archiv-Sammelprüfung im bestehenden CI

Bereits ausgeführte CI-Sammelprüfung; keine zusätzliche Archivkampagne starten.

- **nur CI** `tests/test_satisfactory_archive.py::test_every_archived_satisfactory_image_is_reconverted_and_checked`
  CI: [Local completion checks / pytest-profile-matrix (extended, 60, 0, 8)](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641644/job/156828467552) – AssertionError: [{'execution_mode': 'semantic-only', 'passed': False, 'reason': 'missing_svg', 'variant': 'AC0724_1_L'}, {'execution_m...001_1_L'}, {'execution_mode': 'semantic-only', 'passed': False, 'reason': 'missing_svg', 'variant': 'GE0001_1_S'}

| Vorhandener CI-Archivmodus | Variante | Grund |
|---|---|---|
| semantic-only | `AC0724_1_L` | missing_svg |
| semantic-only | `AC0724_1_M` | missing_svg |
| semantic-only | `AC0724_1_S` | missing_svg |
| semantic-only | `AC0920_S` | missing_svg |
| semantic-only | `GE0001_1_L` | missing_svg |
| semantic-only | `GE0001_1_S` | missing_svg |
| semantic-only | `GE0001_S` | missing_svg |
| semantic-only | `GE0346` | missing_svg |
| semantic-only | `GE1003_L` | missing_svg |
| standard | `AC0813_L` | missing_svg |
| standard | `AC0813_M` | missing_svg |
| standard | `AC0836_L` | missing_svg |
| standard | `AC0836_S` | missing_svg |
| standard | `AC0838_M` | missing_svg |

## G20 – Attributions- und Ablationskontrollen

Der bestehende CI-Wirkungsvergleich weist die deklarierten Effekte nicht nach.

- **nur CI** `ci:component-value::attribution-controls`
  CI: [Local completion checks / component-value](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641644/job/156828467261) – ValueError: Attribution controls did not demonstrate the declared effects

Bestehende Kontrollwerte: `{"complete": true, "pairs": 2, "helpful_capability_detected": false, "substitutes_detected": false, "pure_overhead_same_quality": false, "median_added_seconds": 2.1199805000000005}`.

## G21 – Gemeinsame Strichbreite bei Vorlagen- und Vektorsuche

Zwei Suchläufe für dieselbe gemeinsame Strichbreite bleiben erfolglos; Zeitaufteilung, gemeinsame Parameter und Abschlussnachweis getrennt prüfen.

- **failed** `tests/test_stroke_constraints.py::test_sample_search_fits_one_common_width_and_preserves_uploaded_file`
  Meldung: E   AssertionError: {'accepted': 1, 'alignment': {'mirror_axis': None, 'mirrored': False, 'rotation_degrees': 0.0, 'scale_x': 1.0, ...}, 'alignment_search': {'candidate_evaluations': 32, 'elapsed_seconds': 1.063, 'frame_adjustments': 0, 'full_scene_validations': 0, ...}, 'continuation': {'anchored_resize_actions': {},
- **failed** `tests/test_stroke_constraints.py::test_vector_search_fits_one_width_instead_of_separate_lines`
  Meldung: E   AssertionError: {'accepted': 1, 'alignment': {'mirror_axis': None, 'mirrored': False, 'rotation_degrees': 0.0, 'scale_x': 1.0, ...}, 'alignment_search': {'candidate_evaluations': 30, 'elapsed_seconds': 0.516, 'frame_adjustments': 0, 'full_scene_validations': 0, ...}, 'continuation': {'anchored_resize_actions': {},

## G22 – Dreiwegeventil: Auto-Routing und Suchdauer

Der reale Auto-Routing-Test erhält primitive_evolution statt des nativen Dreiwegemodells; Routenwahl, Laufzeit und vollständige Qualität getrennt prüfen.

- **failed** `tests/test_three_way_valve_runtime.py::test_real_auto_dispatch_is_filename_invariant_and_catalog_free`
  Meldung: E   AssertionError: assert (('foreign_valve', '3-Wege-Ventilkopf oben mit drei spitzen Ventilfl\xfcgeln; darunter ein senkrechter Griff nach unten zu einem hellen Quadrat mit grauem Rand und beiden Diagonalen.', {'primitive_evolution': {'schema': 'primitive_evolution_v9', 'program': {'schema': 'primitive_scene_program_

## G23 – Dreiflügel-Kreis: Kontaktrelation und GUI-Abschluss

Drei GUI-Läufe bleiben warning; der Wiederholungstest lehnt das Ergebnis ausdrücklich wegen uncompiled_relations:contact ab. Zusammenhang zwischen Relation und Abschlussnachweis prüfen.

- **failed** `tests/test_three_wing_circle.py::test_real_server_loop_runs_new_seeds_and_keeps_the_winner_on_stop`
  Meldung: E   ValueError: uncompiled_relations:contact
- **failed** `tests/test_three_wing_circle.py::test_real_worker_and_independent_renderer[normal-17]`
  Meldung: E   AssertionError: {'attempt_count': 808, 'catalog_background': False, 'continuation_search_summary': {'candidate_evaluations': 600, 'elapsed_seconds': 92.766, 'global_stop_reason': 'time_limit', 'limit_seconds': 92.75938773155212, ...}, 'conversion_policy': 'description_guided_v1', ...}
- **failed** `tests/test_three_wing_circle.py::test_real_worker_and_independent_renderer[quick-17]`
  Meldung: E   AssertionError: {'attempt_count': 288, 'catalog_background': False, 'continuation_search_summary': {'candidate_evaluations': 201, 'elapsed_seconds': 31.594, 'global_stop_reason': 'time_limit', 'limit_seconds': 31.51735210418701, ...}, 'conversion_policy': 'description_guided_v1', ...}
- **failed** `tests/test_three_wing_circle.py::test_real_worker_and_independent_renderer[quick-18]`
  Meldung: E   AssertionError: {'attempt_count': 249, 'catalog_background': False, 'continuation_search_summary': {'candidate_evaluations': 168, 'elapsed_seconds': 31.578, 'global_stop_reason': 'time_limit', 'limit_seconds': 31.556646585464478, ...}, 'conversion_policy': 'description_guided_v1', ...}

## G24 – Anonymer GUI-Upload: unabhängige Bildqualität

Der unabhängige Bildvergleich scheitert nach realem GUI-Lauf: foreground_iou etwa 0.8114, edge_alignment etwa 0.953. Nicht mit bloss fehlendem Abschlussnachweis gleichsetzen.

- **failed** `tests/test_variation_optimization_audit.py::test_anonymous_original_through_real_gui_worker`
  Meldung: E   AssertionError: {'edge_alignment': 0.9529958963394165, 'foreground_iou': 0.8114035087719298, 'foreground_iou_binary': 0.8114035087719298, 'foreground_mse': 0.0023191373329609632, ...}

## G25 – Schriftmessung: beobachtete rH-Ausdehnung unter Linux

Bereits vorhandenes erweitertes CI: Courier New, Gewicht 700, Text rH. Lokal im Ausgangslauf grün; plattformspezifische native Textausdehnung prüfen.

- **nur CI** `tests/test_observed_text_geometry.py::test_observed_ink_box_reconstructs_rendered_native_text_extent[rH-Courier New-700]`
  CI: [Local completion checks / pytest-profile-matrix (extended, 60, 2, 8)](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641644/job/156828467753) – AssertionError:

## G26 – Vorhandener CI-Workbench-Test: SVG-Abmessungen

Vorhandener CI-Einzelfall erwartet (47,61), gemessen wird (61,47). Keine neue Plan-B-Konvertierungs- oder Archivkampagne starten.

- **nur CI** `tests/detailtests/test_plan_b_workbench.py::test_inspect_catalog_svg_with_local_inherited_gradient`
  CI: [Local completion checks / pytest-profile-matrix (extended, 60, 5, 8)](https://github.com/MobyDickDick/ImageConverter/actions/runs/50816641644/job/156828467835) – assert (61, 47) == (47, 61)

## Umfang und übersprungene Prüfungen

Der eingefrorene Rest-Plan wählt 475 Module; bereits separat geprüfte neue Fälle werden ausgeschlossen. Dateiausschlüsse: `["*plan_b*", "*workbench*", "*timeout*"]`. Einzelfallausschlüsse: `["*::test_*plan_b*", "*::test_*workbench*"]`.

Übersprungene Prüfungen sind kein positiver Prüfnachweis:

- `tests/detailtests/test_local_completion_checks_tool.py::test_local_completion_checks_runs_image_id_ratchet_before_tests`: Shell-runner integration tests require a POSIX shell.
- `tests/detailtests/test_local_completion_checks_tool.py::test_local_completion_checks_drift_warning_is_advisory_by_default`: Shell-runner integration tests require a POSIX shell.
- `tests/detailtests/test_local_completion_checks_tool.py::test_local_completion_checks_required_drift_warning_remains_fatal`: Shell-runner integration tests require a POSIX shell.
- `tests/detailtests/test_local_completion_checks_tool.py::test_local_completion_checks_report_failure_is_advisory_by_default`: Shell-runner integration tests require a POSIX shell.
- `tests/detailtests/test_local_completion_checks_tool.py::test_local_completion_checks_can_require_report_consistency`: Shell-runner integration tests require a POSIX shell.
- `tests/detailtests/test_local_completion_checks_tool.py::test_run_test_evidence_records_pass_summary`: Shell-runner integration tests require a POSIX shell.
- `tests/detailtests/test_local_completion_checks_tool.py::test_run_test_evidence_records_fail_summary`: Shell-runner integration tests require a POSIX shell.
- `tests/detailtests/test_local_completion_checks_tool.py::test_run_test_evidence_records_explicit_identity_metadata`: Shell-runner integration tests require a POSIX shell.
- `tests/detailtests/test_local_completion_checks_tool.py::test_run_test_evidence_marks_expected_failure_as_met`: Shell-runner integration tests require a POSIX shell.
- `tests/detailtests/test_local_completion_checks_tool.py::test_run_test_evidence_marks_unexpected_success_as_unmet`: Shell-runner integration tests require a POSIX shell.
- `tests/detailtests/test_local_completion_checks_tool.py::test_run_test_evidence_marks_wrong_failure_code_as_unmet`: Shell-runner integration tests require a POSIX shell.
- `tests/detailtests/test_local_completion_checks_tool.py::test_run_test_evidence_rejects_invalid_expected_exit`: Shell-runner integration tests require a POSIX shell.
- `tests/detailtests/test_local_completion_checks_tool.py::test_aggregate_test_evidence_uses_completion_profile_for_overall_pass`: Shell-runner integration tests require a POSIX shell.
- `tests/detailtests/test_local_completion_checks_tool.py::test_aggregate_test_evidence_creates_task_for_failed_completion`: Shell-runner integration tests require a POSIX shell.
- `tests/detailtests/test_local_completion_checks_tool.py::test_ac08_success_metrics_gate_passes_for_complete_green_metrics`: Shell-runner integration tests require a POSIX shell.
- `tests/detailtests/test_local_completion_checks_tool.py::test_ac08_success_metrics_gate_fails_for_regression_criterion`: Shell-runner integration tests require a POSIX shell.
- `tests/detailtests/test_local_completion_checks_tool.py::test_release_candidate_gate_records_blockers_and_accepted_exceptions`: Shell-runner integration tests require a POSIX shell.
- `tests/detailtests/test_local_completion_checks_tool.py::test_release_candidate_gate_fails_unaccepted_blocker`: Shell-runner integration tests require a POSIX shell.
- `tests/detailtests/test_local_completion_checks_tool.py::test_release_candidate_gate_discards_stale_metrics_before_smoke`: Shell-runner integration tests require a POSIX shell.
- `tests/detailtests/test_local_completion_checks_tool.py::test_release_candidate_gate_propagates_paths_to_segmented_smoke`: Shell-runner integration tests require a POSIX shell.
- `tests/detailtests/test_local_completion_checks_tool.py::test_release_candidate_gate_help_documents_hard_gate_controls`: Shell-runner integration tests require a POSIX shell.
- `tests/detailtests/test_local_completion_checks_tool.py::test_release_candidate_gate_avoids_login_shell_for_inner_commands`: Shell-runner integration tests require a POSIX shell.
- `tests/detailtests/test_local_completion_checks_tool.py::test_segmented_ac08_smoke_withholds_aggregation_when_one_variant_fails`: Shell-runner integration tests require a POSIX shell.
- `tests/detailtests/test_local_completion_checks_tool.py::test_segmented_ac08_smoke_rejects_exit_zero_without_expected_iteration_row`: Shell-runner integration tests require a POSIX shell.
- `tests/detailtests/test_local_completion_checks_tool.py::test_segmented_ac08_smoke_runs_aggregation_after_all_segments_pass`: Shell-runner integration tests require a POSIX shell.
- `tests/detailtests/test_local_completion_checks_tool.py::test_finalize_ac08_segmented_run_requires_every_fixed_variant`: Shell-runner integration tests require a POSIX shell.
- `tests/detailtests/test_local_completion_checks_tool.py::test_finalize_ac08_segmented_run_rejects_marker_without_expected_iteration_row`: Shell-runner integration tests require a POSIX shell.
- `tests/detailtests/test_local_completion_checks_tool.py::test_finalize_ac08_segmented_run_writes_empty_optional_quality_report`: Shell-runner integration tests require a POSIX shell.
- `tests/detailtests/test_local_completion_checks_tool.py::test_finalize_ac08_segmented_run_merges_complete_artifact_chain`: Shell-runner integration tests require a POSIX shell.
- `tests/test_conversion_regression_smoke.py::test_ac0100_quality_uses_algorithmic_elementwise_fit`: AUFGABE: blocking_conversion separat ausführen (setze RUN_HEAVY_CONVERSION_TESTS=1).
- `tests/test_gui_search_time.py::test_reported_ac0204_uses_four_minutes_and_has_early_visible_output`: Four-minute Actions acceptance only
- `tests/test_image_composite_converter.py::test_semantic_validation_accepts_circle_supported_by_local_mask`: AUFGABE: blocking_conversion separat ausführen (setze RUN_HEAVY_CONVERSION_TESTS=1).
- `tests/test_image_composite_converter.py::test_detect_semantic_primitives_detects_vertical_connector_without_arm`: AUFGABE: blocking_conversion separat ausführen (setze RUN_HEAVY_CONVERSION_TESTS=1).
- `tests/test_image_composite_converter.py::test_semantic_validation_accepts_text_supported_by_local_mask`: AUFGABE: blocking_conversion separat ausführen (setze RUN_HEAVY_CONVERSION_TESTS=1).
- `tests/test_image_composite_converter.py::test_semantic_validation_ignores_structural_false_positives_for_plain_circle_badge`: AUFGABE: blocking_conversion separat ausführen (setze RUN_HEAVY_CONVERSION_TESTS=1).
- `tests/test_image_composite_converter.py::test_make_badge_params_reanchors_ac0811_l_stem_after_template_center_lock`: AUFGABE: blocking_conversion separat ausführen (setze RUN_HEAVY_CONVERSION_TESTS=1).
- `tests/test_image_composite_converter.py::test_run_iteration_pipeline_does_not_invent_svg_for_an_unresolved_reference`: AUFGABE: blocking_conversion separat ausführen (setze RUN_HEAVY_CONVERSION_TESTS=1).
- `tests/test_image_composite_converter.py::test_validate_semantic_description_alignment_rejects_non_semantic_cross_shape`: AUFGABE: blocking_conversion separat ausführen (setze RUN_HEAVY_CONVERSION_TESTS=1).
- `tests/test_image_composite_converter.py::test_validate_semantic_description_alignment_accepts_ac0813_vertical_connector`: AUFGABE: blocking_conversion separat ausführen (setze RUN_HEAVY_CONVERSION_TESTS=1).
- `tests/test_image_composite_converter.py::test_convert_range_writes_svgs_and_diffs_to_dedicated_subfolders`: AUFGABE: blocking_conversion separat ausführen (setze RUN_HEAVY_CONVERSION_TESTS=1).
- `tests/test_image_composite_converter.py::test_circle_error_uses_stable_source_mask_for_radius_candidates`: AUFGABE: blocking_conversion separat ausführen (setze RUN_HEAVY_CONVERSION_TESTS=1).
- `tests/test_image_composite_converter.py::test_make_badge_params_keeps_ac0223_m_circle_in_lower_half`: AUFGABE: blocking_conversion separat ausführen (setze RUN_HEAVY_CONVERSION_TESTS=1).
- `tests/test_image_composite_converter.py::test_validate_semantic_alignment_accepts_vertical_circle_when_raw_hough_misses`: AUFGABE: blocking_conversion separat ausführen (setze RUN_HEAVY_CONVERSION_TESTS=1).
- `tests/test_image_composite_converter.py::test_validate_semantic_alignment_accepts_ac0838_large_top_connector_voc_variant`: AUFGABE: blocking_conversion separat ausführen (setze RUN_HEAVY_CONVERSION_TESTS=1).
- `tests/test_image_composite_converter.py::test_make_badge_params_keeps_ac0838_m_circle_near_full_width_for_voc_layout`: AUFGABE: blocking_conversion separat ausführen (setze RUN_HEAVY_CONVERSION_TESTS=1).
- `tests/test_image_composite_converter.py::test_detect_semantic_primitives_reports_small_circle_geometry_fallback_source[AC0811_S-artifacts/images_to_convert/nonconvertable/AC0811_S.jpg-AC0811]`: AC0811_S fixture image not available
- `tests/test_image_composite_converter.py::test_validate_semantic_alignment_accepts_merged_co2_blob_for_ac0831_artifact`: AUFGABE: blocking_conversion separat ausführen (setze RUN_HEAVY_CONVERSION_TESTS=1).
- `tests/test_image_composite_converter.py::test_convert_range_uses_existing_conversion_rows_as_template_donors`: AUFGABE: blocking_conversion separat ausführen (setze RUN_HEAVY_CONVERSION_TESTS=1).
- `tests/test_image_composite_converter.py::test_validate_badge_by_elements_activates_ac08_adaptive_unlocks_on_stagnation`: AUFGABE: blocking_conversion separat ausführen (setze RUN_HEAVY_CONVERSION_TESTS=1).
- `tests/test_image_composite_converter.py::test_parse_description_manual_review_clears_default_label_for_unclassified_sia_symbol`: AUFGABE: blocking_conversion separat ausführen (setze RUN_HEAVY_CONVERSION_TESTS=1).
- `tests/test_image_composite_converter.py::test_ac0811_l_conversion_preserves_long_bottom_stem`: missing regression fixture: artifacts\\images_to_convert\\nonconvertable\\AC0811_L.jpg
- `tests/test_image_composite_converter.py::test_ac08_semantic_anchor_variants_convert_without_failed_svg`: AC08 anchor fixture images missing (AC0811_L/AC0812_M
- `tests/test_satisfactory_archive.py::test_every_archived_satisfactory_image_is_reconverted_and_checked`: Fresh archive reconversion runs in the extended profile
- `tests/test_satisfactory_regression_battery.py::test_satisfactory_baseline_reconversion_smoke`: AUFGABE: blocking_conversion separat ausführen (setze RUN_HEAVY_CONVERSION_TESTS=1).
- `tests/test_satisfactory_regression_battery.py::test_all_satisfactory_successful_variants_reconversion_keeps_or_improves_quality`: AUFGABE: blocking_conversion separat ausführen (setze RUN_HEAVY_CONVERSION_TESTS=1).
- `tests/test_scene_failure_reproduction.py::test_frozen_gradient_quality[gradient_00]`: Opt-in targeted Actions conversion probes
- `tests/test_scene_failure_reproduction.py::test_frozen_gradient_quality[gradient_03]`: Opt-in targeted Actions conversion probes
- `tests/test_scene_failure_reproduction.py::test_frozen_gradient_quality[gradient_04]`: Opt-in targeted Actions conversion probes
- `tests/test_scene_failure_reproduction.py::test_frozen_same_paint_quality`: Opt-in targeted Actions conversion probes
- `tests/test_test_data_lifecycle.py::test_cleanup_refuses_a_workspace_link_to_outside_before_any_removal`: Creating symlinks requires Windows developer privileges

## Vollständigkeitsnachtrag zur CI-Abfrage

Die erste spezialisierte GitHub-Abfrage war auf 30 Jobs begrenzt. Die nachfolgende vollständige Abfrage aller 18 Workflow-Läufe erfasst 105 Jobs und 13 fehlgeschlagene Jobs; die gelieferte Zahl stimmt bei jedem Lauf mit der Gesamtzahl überein. Vier ergänzte Jobprotokolle liefern zwei zusätzliche Testfälle (G25/G26) und weitere Belege zu bekannten Fehlern. Deshalb umfasst die vollständige CI-Bestandsaufnahme 58 statt der zuerst berichteten 56 unterschiedlichen Fälle und 26 statt 24 Arbeitsgruppen. Der lokale Rest-Lauf und sein unveränderter Fingerabdruck bleiben dieselben; es wurde kein zusätzlicher Testlauf angehängt. Die Abdeckungsprüfung ist lokal in `ci-job-coverage.json` gespeichert.

## Lokale Belege

Die vollständigen unveränderten Berichte liegen im isolierten Arbeitscheckout unter `.tmp/frozen-baseline-ce1f3f97e/`: `baseline.json`, `finalization.json`, `final-rest-report.json`, `error-inventory.json`, `ci-inventory.json`, `ci-archive-case-failures.json`, `ci-component-report.json`, `results-snapshot.jsonl` und `skipped-tests.json`. Vollständige lokale Worker-Logs bleiben im dort referenzierten `.tmp/manual-tests/`-Laufordner. Dieser Bericht enthält alle Fehlerkennungen, ohne die umfangreichen lokalen Pfade und Ablaufspuren zu veröffentlichen.
