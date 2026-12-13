# AC0849_M: Prüfung der gespeicherten Konvertierung

Das Original `artifacts/images_to_convert/AC0849_M.jpg` zeigt „rH“ in
einem grauen Kreis mit rechts herausragender horizontaler Linie.
Das gespeicherte SVG unter
`artifacts/converted_images/catalog_background_svgs/d1b3c6745f4e4953965ea69397f7c3e4/AC0849_M.svg`
enthält keinen Text. Seine Linie verläuft innerhalb des Kreises.
Damit ist dieses Ergebnis visuell unvollständig.

Die vorhandene Beschreibung nennt die Beschriftung ausdrücklich mit
`Im Inneren des Kreises ist "rH" geschrieben.` Diese allgemeine Sprachform
wurde bislang nicht als Textanforderung erkannt. Die Beschreibungsprüfung
erkennt sie jetzt und fordert den vollständigen Text mit unveränderter
Gross-/Kleinschreibung. Der primitive Szenencompiler unterstützt dieselbe
Formulierung sowie mehrstellige alphanumerische Beschriftungen.
Nicht unterstützte übrige Aussagen werden weiterhin zurückgewiesen;
die komplexe Originalbeschreibung wird dadurch nicht automatisch vollständig
vom primitiven Szenencompiler unterstützt.

Neue Regressionstests decken verschiedene Beschriftungen, die Innenrelation,
den rechten Griff und die Zurückweisung eines textlosen Kandidaten bei
beiden vorhandenen Katalogbeschreibungen ab.

Keine Tests, Konvertierungen oder Benchmarks ausgeführt. Das gespeicherte
SVG bleibt als Befund unverändert. Eine erfolgreiche erneute Konvertierung
und die visuelle Qualität sind noch nicht bestätigt. Manuell zuerst
`run_tests_new.bat`, bei Grün anschliessend `run_tests_rest.bat` ausführen.
Die vorher ausgewählten AC1003-Tests gehören nun zum Restlauf.

Branch: `codex/ac0849-m-conversion-review`. Bereits vorhandene uncommittete
Änderungen aus anderen Aufgaben wurden übernommen und nicht zurückgesetzt.
