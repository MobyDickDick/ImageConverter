# Verbleibender new-Fehler: normalisierte SVG-Bytes

Gespeicherter Lauf: `.tmp/manual-tests/20261212-205844-1e75128e/new`, 51 bestanden, 1 fehlgeschlagen. Betroffen ist `tests/test_template_size_adaptation.py::test_existing_improvement_survives_gui_selection_for_small_target`.

Laut Assertion-Diff wurde bereits der richtige verbesserte Kandidat geliefert. Die legitime Ausgabe-Normalisierung ergänzte `overflow="hidden"` und änderte die XML-Serialisierung von `/>` zu ` />`. Der Test verglich irrtümlich mit den Bytes vor dieser Normalisierung.

Der Test verlangt jetzt die exakte Übernahme der normalisierten Kandidatenbytes. Zusätzlich vergleicht er kanonisches XML gegen die ursprüngliche Kandidatengeometrie, wobei ausschliesslich das bekannte overflow-Attribut ergänzt wird. Koordinaten, Farben, Strichbreiten, Formen und übrige Attribute bleiben damit streng geprüft. Auch die unveränderten Vorlagenbytes und die Freigabe-/Warnungsbedingungen werden weiter geprüft. Keine Produktionslogik geändert.

Das Modul ist bereits unter new eingetragen. Keine Tests gestartet; ausschliesslich AST-/JSON-Syntax und Diff statisch geprüft. Offen: `run_tests_new.bat`, danach bei Grün `run_tests_rest.bat` (Alias `run_test_rest.bat`). Änderungen uncommittet auf `codex/fix-normalized-svg-test-expectation`.
