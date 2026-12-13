"""Summarize existing selected jobs, journals and reports without conversions."""
from __future__ import annotations

from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'docs/diagnostics_40_2026-12-13'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def main():
    manifest = read(OUT/'manifest.json')
    categories = Counter()
    lines = ['# Auswertung der 40 ausgewählten Bilder', '',
        'Nur gespeicherte Daten gelesen. Keine Konvertierung oder Prüfung gestartet.', '',
        'Die Auswahl stammt aus dem Katalogsnapshot vom 13.12.2026, nicht aus einer neuen Messung. '
        'Je zehn Fälle pro Klasse; reservierte Namen und Byteidentitäten sind ausgeschlossen. '
        'Dateistämme dienen nur als Diversitätsmerkmal, nicht als Beweis unabhängiger visueller Familien.', '',
        '## Befund pro Bild', '',
        'Die Tabelle beschreibt den jüngsten gespeicherten Auftrag mit identischem Katalogtext. '
        'Der dokumentierte Ablehnungsgrund ist belegt; ob Textübersetzung, Kandidat oder Prüfer falsch ist, '
        'bleibt ohne unabhängige Gegenprüfung offen. Zeitlimit und Stillstand allein sind keine Ursachen.', '',
        '| Bild | Klasse | Belegter Befund | Noch fehlend |', '|---|---|---|---|']
    for case in manifest['cases']:
        case_folder = OUT/case['id']
        for key, source, digest, target_name in (
            ('frozen_image', case['image'], case['image_sha256'], 'original'+Path(case['image']).suffix),
            ('frozen_svg', case['selected']['svg'], case['selected']['svg_sha256'], 'selected.svg')):
            target = case_folder/target_name
            if not target.is_file():
                if hashlib.sha256((ROOT/source).read_bytes()).hexdigest() != digest:
                    raise ValueError('Source changed before freezing: '+source)
                shutil.copyfile(ROOT/source, target)
            if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
                raise ValueError('Frozen source changed: '+str(target))
            case[key] = target.relative_to(ROOT).as_posix()
        job_record = next((j for j in case['gui_jobs'] if j['description_matches']), None)
        findings, missing, citations = [], [], []
        category = 'no_saved_job'
        extra = []
        if job_record:
            job_path = ROOT/job_record['path']
            folder = job_path.parent
            job = read(job_path)
            citations.append(job_record['path'])
            report_path = folder/'output/refined.json'
            report = read(report_path) if report_path.is_file() else {}
            template_error = report.get('template_rejection') or report.get('description_error')
            if template_error:
                findings.append('Vorlagen-/Beschreibungsprüfung: '+str(template_error))
                category = 'contract_rejection'
            scene = (report.get('continuation') or {}).get('description_scene') or {}
            if scene.get('issues') or scene.get('uncompiled_relations'):
                findings.append('Szenenvertrag offen: '+str(scene.get('issues') or scene.get('uncompiled_relations')))
                category = 'translation_gap'
            summary = report.get('description_search_summary') or {}
            if summary.get('stop_reason') == 'models_exhausted':
                findings.append('Neusuche endet mit models_exhausted nach '+str(summary.get('renderings'))+
                    ' Renderings / '+str(summary.get('elapsed_seconds'))+' s (Limit '+str(summary.get('limit_seconds'))+' s)')
            roots = [folder/'output/reports']
            roots += sorted((folder/'output').glob('description-fit-*/reports'))
            terminal_events = []
            batch_statuses = []
            for reports in roots:
                candidates = [reports/'batch_failure_summary.csv', reports/'conversion_run_manifest.json',
                              reports.parent/'search/progress.jsonl']
                for path in candidates:
                    if not path.is_file():
                        continue
                    raw = path.read_bytes()
                    value = dict(path=path.relative_to(ROOT).as_posix(),
                                 sha256=hashlib.sha256(raw).hexdigest())
                    if path.suffix == '.csv':
                        value['rows'] = list(csv.DictReader(raw.decode('utf-8-sig').splitlines(), delimiter=';'))
                        batch_statuses += [r.get('status') for r in value['rows']]
                    elif path.suffix == '.jsonl':
                        events = [json.loads(s) for s in raw.decode('utf-8').splitlines() if s.strip()]
                        value['terminal_events'] = [e for e in events if e.get('event') in
                            {'image_search_context_finished', 'registration_finished', 'image_search_work_finished'}]
                        value['model_outcomes'] = dict(Counter(e.get('state') for e in events
                            if e.get('event') == 'model_outcome'))
                        terminal_events += value['terminal_events']
                    else:
                        value['data'] = json.loads(raw)
                    extra.append(value)
                    citations.append(value['path'])
            if batch_statuses:
                findings.append('Gespeicherter Batchstatus: '+', '.join(sorted(set(str(s) for s in batch_statuses))))
                if category == 'no_saved_job':
                    category = 'no_valid_candidate'
                if 'insufficient_description_no_raster_fallback' in batch_statuses:
                    category = 'insufficient_description'
                if any(r.get('reason') == 'TimeoutError' for e in extra for r in e.get('rows', [])):
                    findings.append('Batch protokolliert TimeoutError; welcher Suchschritt die gültige Lösung verhindert, bleibt offen')
                    category = 'timeout_without_valid_output'
            for event in terminal_events:
                if event.get('event') == 'image_search_context_finished':
                    findings.append('Modellphase: '+str(event.get('stop_reason'))+', '+str(event.get('renderings'))+
                                    ' Renderings, '+str(event.get('elapsed_seconds'))+' s')
            if 'leer oder liegt ausserhalb' in job.get('message', ''):
                findings.append('GUI verwirft Ausgabe als leer/ausserhalb der Zeichenfläche')
                category = 'empty_output'
            if not template_error and report.get('stop_reason') in {'search_complete', 'quality_target_reached', 'native_search_accepted'}:
                findings.append('Vorlagensuche endet mit '+str(report['stop_reason'])+
                                '; gespeicherter Katalogkandidat verfehlt weiterhin Pixelgates')
                category = 'quality_or_selection_gap'
            if job.get('status') == 'cancelled':
                findings.append('Jüngster Auftrag wurde abgebrochen; kein vollständiger Suchnachweis')
                category = 'cancelled'
            if not findings:
                findings.append('Auftrag vorhanden, aber keine ausreichende strukturierte Fehlerdiagnose')
                category = 'missing_diagnostics'
            selected_hash = case['selected']['svg_sha256']
            output_match = any('result.svg' in j['selected_svg_matches'] or 'geometric-draft.svg' in j['selected_svg_matches']
                               for j in case['gui_jobs'] if j['description_matches'])
            if not output_match:
                missing.append('Keine bytegleiche Ergebniszuordnung des ausgewählten SVGs zu einem gleich beschriebenen GUI-Lauf')
            if job.get('description_resolution_error'):
                findings.append('Referenzauflösung: '+job['description_resolution_error'])
            if report_path.is_file():
                citations.append(report_path.relative_to(ROOT).as_posix())
            missing += ['Aktuelle Runtimebindung und unabhängige Unterscheidung: Text / Kandidat / Prüfer',
                        'Zeit bis zum gültigen Export und CLI-Gegenüberstellung']
            case['latest_same_description_job'] = job_record['path']
        else:
            missing.append('Kein zuordenbarer GUI-Auftrag; vollständiger Diagnosebericht fehlt')
        case.update(cause_status=category, evidenced_findings=findings, missing=missing,
                    detailed_evidence=extra, citations=list(dict.fromkeys(citations)))
        categories[category] += 1
        path = OUT/case['id']/'evidence.json'
        path.write_text(json.dumps(case, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        label = f'[{case["filename"]}]({case["id"]}/evidence.json)'
        concise = '; '.join(findings).replace('|', '/')
        missing_label = 'Herkunft des Katalog-SVGs; ' if any('bytegleiche' in s for s in missing) else ''
        missing_label += 'aktuelle Laufdiagnose und unabhängiger Fehlervergleich'
        lines.append(f'| {label} | {case["class_id"]} | {concise} | {missing_label} |')
    manifest['evidence_categories'] = dict(categories)
    totals = dict(matching_jobs=sum(len(c['gui_jobs']) for c in manifest['cases']),
        refinement_reports=sum(len(j['reports']) for c in manifest['cases'] for j in c['gui_jobs']),
        cases_with_refinement_reports=sum(any(j['reports'] for j in c['gui_jobs']) for c in manifest['cases']),
        cases_with_exact_same_description_result=sum(any(j['description_matches'] and
            any(n in j['selected_svg_matches'] for n in ('result.svg','geometric-draft.svg'))
            for j in c['gui_jobs']) for c in manifest['cases']))
    manifest['evidence_totals'] = totals
    lines[4:4] = [f'Zu den 40 Bildern wurden {totals["matching_jobs"]} gespeicherte Aufträge und '
        f'{totals["refinement_reports"]} Entwurfs-/Vorlagenberichte zugeordnet. '
        f'{totals["cases_with_refinement_reports"]} Bilder besitzen solche Detailberichte; '
        'bei zwölf fehlen diese beiden Berichtstypen, jedoch existieren Batch-/Auftragsbelege. '
        'Nur bei fünf Bildern ist das ausgewählte Katalog-SVG bytegleich als Ergebnis eines '
        'textgleichen GUI-Laufs zugeordnet. Für die übrigen 35 ist seine genaue Entstehung '
        'damit nicht nachgewiesen.', '']
    manifest['description_tables'] = []
    for source in (ROOT/'artifacts/images_to_convert/Finale_Wurzelformen_V3.xml',
                   ROOT/'artifacts/descriptions/Finale_Wurzelformen_V3.xml'):
        if source.is_file():
            target = OUT/('catalog-'+str(len(manifest['description_tables']))+'.xml')
            target.write_bytes(source.read_bytes())
            manifest['description_tables'].append(dict(source=source.relative_to(ROOT).as_posix(),
                frozen=target.relative_to(ROOT).as_posix(), sha256=hashlib.sha256(target.read_bytes()).hexdigest()))
    manifest['runtime_sha256'] = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                                  for p in sorted((ROOT/'src').rglob('*.py'))}
    (OUT/'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    lines += ['', '## Häufigkeit der belegten Fehlerstufen', '',
              'Ein Fall erhält eine Hauptkategorie; weitere Befunde stehen in seiner evidence.json.', '']
    lines += [f'- `{key}`: {value}' for key, value in categories.items()]
    lines += ['', 'Die Kategorien sind belegte Fehlerstufen historischer Aufträge, keine kausal isolierten '
              'Runtimefehler und keine Hochrechnung auf den Gesamtkatalog. Vorhandene Statuswerte wie '
              '`models_exhausted` belegen das Ende des geprüften Modellangebots, nicht die Unlösbarkeit des Bildes.', '',
              'Durchsucht wurden 22.287 direkte GUI-Aufträge unter `artifacts/gui/*/job.json`, '
              'ihre Entwurfs-/Vorlagenberichte, beim jüngsten textgleichen Auftrag zusätzlich Batchberichte '
              'und Suchjournale sowie direkt benannte CLI-Berichte unter `artifacts/converted_images/reports`. '
              'Ein fehlender Beleg bedeutet: in diesem Suchumfang nicht zugeordnet. Historische Objektarchive, '
              'CI-Artefakte ausserhalb des Checkouts und ungespeicherte Zustände sind damit nicht als leer bewiesen. '
              'GUI-Zuordnung beruht auf Dateiname und Textgleichheit; ein gleiches SVG wird zusätzlich per '
              'Bytehash belegt. Die Pixelidentität historischer PNG-Uploads mit heutigen JPEG-Originalen '
              'wurde nicht neu geprüft.', '',
              '## Vorbereitete Läufe', '',
              '`run_diagnostics_40.bat` startet ausschliesslich diese 40 Fälle über den echten GUI-Worker '
              'mit dem jeweils eingefrorenen Katalog-SVG als expliziter Vorlage, Profil normal und Seed 42. '
              'Das prüft auch die jüngsten Vorlagenreparaturen. Es ist ein neuer kontrollierter Diagnoseversuch, '
              'kein identischer Replay älterer Seeds und Historien.', '',
              '`run_diagnostics_40.bat cli` startet separat die CLI-Gegenprobe mit frischem Ausgabeverzeichnis, '
              'Seed 42, 120 Sekunden fester Suchzeit und 4096 Renderings. GUI und CLI haben unterschiedliche '
              'produktive Renderbudgets; ihre Zeiten und Erfolge werden separat berichtet.', '',
              'Pro Fall gelten insgesamt fünf Minuten inklusive Vorbereitung und Abschluss. Blockierte Fälle '
              'werden protokolliert, danach geht es weiter. Ergebnisse landen in einem neuen Ordner unter '
              '`.tmp/diagnostics-40/`; Projekt-SVGs, Beschreibungen, Archiv und Freigaben werden nicht überschrieben. '
              'Keine automatische Wiederholung, keine zusätzlichen Archiv-/Plan-B-Läufe.', '',
              'Einzelne IDs lassen sich mit `run_diagnostics_40.bat gui-template --case 02-AC0521_L` '
              'wählen; `--case` ist wiederholbar. `--list` zeigt nur die Auswahl.', '',
              'Die Eingaben und Runtime sind hashgebunden. Bei Änderungen wird der Lauf blockiert; '
              'der Manifest muss dann bewusst neu vorbereitet werden, statt alte Messergebnisse zu vermischen.', '',
              'Die Startdatei und der neue Runner sind nur statisch geprüft, nicht ausgeführt. '
              'Drei vorbereitete Schutztests (kein Worker beim Auflisten, Reservesperre, geänderte '
              'eingefrorene Quelle) stehen in `tests/test_forty_image_diagnostics.py` und allein in Stufe `new`. '
              'Der Benutzer startet `run_tests_new.bat`, bei Grün `run_tests_rest.bat`. '
              'Die Benutzerprüfung der jüngsten Runtimeänderungen und diese Diagnosekonvertierungen stehen aus.', '']
    (OUT/'README.md').write_text('\n'.join(lines), encoding='utf-8')
    print(json.dumps(dict(categories=categories, cases=len(manifest['cases'])), ensure_ascii=False))


if __name__ == '__main__':
    main()
