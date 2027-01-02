"""Cancellable catalog measurements, isolated from conversion and prior reports."""
from __future__ import annotations

import csv
import hashlib
from collections import Counter
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import threading
import time
import uuid


class CatalogError(ValueError):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def read_json(path, default=None):
    from src.iCCModules.imageCompositeConverterStorage import read_json_document
    return read_json_document(path, default)


def atomic_json(path, value):
    temporary = path.with_suffix('.tmp')
    from src.iCCModules.imageCompositeConverterStorage import compact_report, ensure_write_capacity
    value = compact_report(value)
    text = json.dumps(value, ensure_ascii=False, separators=(',', ':'))
    ensure_write_capacity(len(text.encode('utf-8')))
    temporary.write_text(text, encoding='utf-8')
    for attempt in range(6):
        try:
            temporary.replace(path)
            if path.name == 'current.json' and isinstance(value, dict) and value.get('id'):
                from src.iCCModules.imageCompositeConverterStorage import retain_catalog_report
                retain_catalog_report(path.parent, value['id'])
            return
        except PermissionError:
            if attempt == 5:
                raise
            time.sleep(.02 * 2**attempt)


class CatalogQuality:
    def __init__(self, root, directory, stop_process):
        self.root, self.directory = Path(root).resolve(), Path(directory).resolve()
        self.directory.mkdir(parents=True, exist_ok=True)
        self.stop_process = stop_process
        self.lock = threading.RLock()
        self.process = self.thread = None
        self.closed = False
        self.conversion_owner = None
        self.job = read_json(self.directory/'job.json', dict(status='idle'))
        if self.job['status'] in {'running','cancelling'}:
            self.job.update(status='interrupted', message='Die Qualitätsprüfung wurde beim Serverende unterbrochen.')
            atomic_json(self.directory/'job.json', self.job)
        self._manifest_stamp = self._payload = None
        self.manual_candidates = read_json(self.directory/'manual_candidates.json', {})
        self.manual_acceptances = read_json(self.directory/'manual_acceptances.json', {})

    def _acceptance_paths(self, record):
        paths = [self.root/p for p in [record['svg'], *record['source_paths']]]
        if any(not p.resolve().is_relative_to(self.root) for p in paths):
            raise ValueError('Unzulässige Freigabedatei.')
        return paths

    def _acceptance_matches(self, row, candidate, record):
        if (row['image_sha256'] != record['image_sha256']
                or candidate['svg_sha256'] != record['svg_sha256']):
            return False
        try:
            single=record.get('single_approval')
            if single:
                pointer=(self.root/single['pointer']).resolve()
                if not pointer.is_relative_to(self.root):
                    return False
                current=read_json(pointer,{})
                if any(current.get(k)!=single.get(k) for k in ('source_sha256','svg_sha256','approved_at')):
                    return False
            paths = self._acceptance_paths(record)
            return all(hashlib.sha256(p.read_bytes()).hexdigest() == expected
                       for p, expected in zip(paths, [record['svg_sha256']]
                           + [record['image_sha256']] * len(record['source_paths'])))
        except (OSError, ValueError, KeyError, TypeError):
            return False

    def set_manual_acceptance(self, filename, image_sha256, svg_sha256, accepted):
        """Approve exactly the displayed source/SVG pair, without changing its measurements."""
        from tools.build_catalog_inventory import utcnow

        if (not isinstance(filename, str) or type(accepted) is not bool
                or any(not isinstance(h, str) or len(h) != 64
                       or any(c not in '0123456789abcdef' for c in h)
                       for h in (image_sha256, svg_sha256))):
            raise CatalogError('Ungültige manuelle Freigabe.')
        with self.lock:
            if self.closed:
                raise CatalogError('Der Server wird beendet.', 409)
            row = next((r for r in self.payload()['rows'] if r['filename'] == filename), None)
            if row is None:
                raise CatalogError('Das Bild wurde nicht gefunden. Bitte die Liste neu laden.', 404)
            if row['role'] != 'catalog' or row['status'] in {'reserved', 'source_conflict'}:
                raise CatalogError('Dieses Bild kann nicht manuell freigegeben werden.', 403)
            candidate = row.get('selected')
            if (not candidate or row['image_sha256'] != image_sha256
                    or candidate['svg_sha256'] != svg_sha256):
                raise CatalogError('Die Konvertierung hat sich geändert. Bitte die Liste neu laden.', 409)
            record = dict(image_sha256=image_sha256, svg_sha256=svg_sha256,
                          svg=candidate['svg'], source_paths=row.get('all_source_paths') or [row['image']],
                          accepted_at=utcnow())
            if accepted and not self._acceptance_matches(row, candidate, record):
                raise CatalogError('Bild oder SVG wurde geändert oder fehlt. Bitte die Qualitätsliste aktualisieren.', 409)
            records = dict(self.manual_acceptances)
            previous = records.get(filename,{})
            if previous.get('svg_sha256')==svg_sha256 and previous.get('single_approval'):
                record['single_approval']=previous['single_approval']
            if accepted:
                records[filename] = record
            else:
                self._revoke_single_pointer(previous)
                records.pop(filename, None)
            try:
                atomic_json(self.directory/'manual_acceptances.json', records)
            except OSError as exc:
                raise CatalogError('Die manuelle Freigabe konnte nicht gespeichert werden.', 500) from exc
            self.manual_acceptances = records
            self._manifest_stamp = None
            return dict(accepted=accepted, message='Manuell als bestanden markiert.' if accepted else 'Manuelle Freigabe zurückgenommen.')

    def _revoke_single_pointer(self, record):
        approval=record.get('single_approval') or {}
        if not approval.get('pointer'):
            return
        path=(self.root/approval['pointer']).resolve()
        if not path.is_relative_to(self.root):
            raise CatalogError('Unzulässiger Freigabepfad.')
        current=read_json(path,{})
        if current.get('svg_sha256')==record.get('svg_sha256') and current.get('approved_at')==approval.get('approved_at'):
            path.unlink(missing_ok=True)

    def single_approval_recorded(self, filename, approval):
        """Recognize a durable reconciliation without rendering or rebuilding rows."""
        with self.lock:
            record = self.manual_acceptances.get(filename)
            if not record:
                return False
            single = record.get('single_approval') or {}
            if any(single.get(key) != approval.get(key) for key in
                   ('source_sha256', 'svg_sha256', 'approved_at')):
                return False
            try:
                cached = self.manual_candidates.get(record['svg_sha256']+':'+filename)
                if (not cached or cached.get('image_sha256') != record['image_sha256']
                        or cached.get('svg_sha256') != record['svg_sha256']
                        or cached.get('candidate') != record['svg']
                        or not isinstance(cached.get('measurement'), dict)):
                    return False
                pointer = (self.root/single['pointer']).resolve()
                digest = approval['svg_sha256']
                if (not pointer.is_relative_to(self.root) or not isinstance(digest, str)
                        or len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest)):
                    return False
                approved_svg = pointer.parent/(digest+'.svg')
                # Check the archived single-view SVG as well as the catalogue
                # copy. No persisted queue flag can replace these byte checks.
                return (hashlib.sha256(approved_svg.read_bytes()).hexdigest() == digest
                        and self._acceptance_matches(dict(image_sha256=record['image_sha256']),
                            dict(svg_sha256=record['svg_sha256']), record))
            except (OSError, ValueError, KeyError, TypeError):
                return False

    def clear_single_approval(self, filename, svg_sha256):
        with self.lock:
            key=next((name for name in self.manual_acceptances if name.casefold()==filename.casefold()),None)
            record=self.manual_acceptances.get(key)
            if record and record.get('svg_sha256')==svg_sha256 and record.get('single_approval'):
                records=dict(self.manual_acceptances);records.pop(key)
                atomic_json(self.directory/'manual_acceptances.json',records)
                self.manual_acceptances=records
                self._manifest_stamp=None

    def _apply_manual_acceptances(self, value):
        from tools.build_catalog_inventory import classify

        value.setdefault('labels', {})['manual_pass'] = 'Manuell bestanden'
        for row in value['rows']:
            record = self.manual_acceptances.get(row['filename'])
            if not record or row['role'] != 'catalog' or row['status'] in {'reserved', 'source_conflict'}:
                continue
            candidate = next((c for c in row['candidates']
                              if c['svg_sha256'] == record['svg_sha256']), None)
            if candidate and self._acceptance_matches(row, candidate, record):
                # A new inventory may choose another path for identical bytes.
                # Keep displaying the exact file whose current bytes were checked.
                candidate['svg'] = record['svg']
                measured=classify(candidate['measurement'])
                row.update(status='pixel_pass' if measured=='pixel_pass' else 'manual_pass', selected=candidate,
                           measured_status=measured, manual_acceptance=dict(record))
        value['summary']['manual_acceptance_revision'] = hashlib.sha256(
            json.dumps([(r['filename'], r.get('manual_acceptance')) for r in value['rows']],
                       sort_keys=True).encode('utf-8')).hexdigest()

    def _merge_manual_candidates(self, payload):
        """Keep concurrent manual admissions when a slower catalog run publishes."""
        from tools.build_catalog_inventory import update_candidate

        changed = False
        for record in self.manual_candidates.values():
            row = next((row for row in payload['rows'] if row['filename'] == record['filename']), None)
            if not row or row['image_sha256'] != record['image_sha256']:
                continue
            existing = next((c for c in row['candidates'] if c['svg_sha256'] == record['svg_sha256']), None)
            if existing and existing['measurement'].get('measured_at', '') >= record['measurement'].get('measured_at', ''):
                continue
            candidate = self.root/record['candidate']
            try:
                if hashlib.sha256(candidate.read_bytes()).hexdigest() != record['svg_sha256']:
                    continue
                rows, summary = update_candidate(self.root, payload, record['filename'], candidate,
                                                measure=lambda *args: record['measurement'])
            except (OSError, ValueError):
                continue  # A changed source or new reservation invalidates the admission.
            payload = dict(payload, rows=rows, summary=summary)
            changed = True
        return payload, changed

    def record_manual_candidate(self, filename, candidate, measurement, *, approval=None):
        """Publish against the latest report, serially with background reports."""
        from tools.build_catalog_inventory import update_candidate, write_report

        with self.lock:
            if self.closed:
                raise CatalogError('Der Server wird beendet.', 409)
            previous = self.report_folder()
            payload = read_json(previous/'manifest.json')
            rows, summary = update_candidate(self.root, payload, filename, candidate,
                                            measure=lambda *args: measurement)
            row = next(row for row in rows if row['filename'] == filename)
            svg_hash = hashlib.sha256(candidate.read_bytes()).hexdigest()
            self.manual_candidates[svg_hash+':'+filename] = dict(
                filename=filename, candidate=candidate.relative_to(self.root).as_posix(),
                image_sha256=row['image_sha256'], svg_sha256=svg_hash, measurement=measurement)
            atomic_json(self.directory/'manual_candidates.json', self.manual_candidates)
            run_id = uuid.uuid4().hex
            metadata = read_json(previous/'sources.json', {})
            if (previous/'measurements.json').is_file():
                metadata.setdefault('measurement_cache', str(previous/'measurements.json'))
            write_report(self.root, self.directory/run_id/'report', rows, summary,
                         metadata, standalone_html=False)
            atomic_json(self.directory/'current.json', dict(id=run_id))
            if approval is not None:
                from tools.build_catalog_inventory import classify
                from datetime import datetime,timezone
                reviewed=next(c for c in row['candidates'] if c['svg_sha256']==svg_hash)
                record=dict(image_sha256=row['image_sha256'],svg_sha256=svg_hash,
                    svg=candidate.relative_to(self.root).as_posix(),
                    source_paths=row.get('all_source_paths') or [row['image']],
                    accepted_at=datetime.fromtimestamp(approval['approved_at'],timezone.utc).isoformat(),
                    single_approval=dict(approval))
                if not self._acceptance_matches(row,reviewed,record):
                    raise CatalogError('Das bestätigte Original/SVG-Paar hat sich geändert.',409)
                records=dict(self.manual_acceptances);records[filename]=record
                atomic_json(self.directory/'manual_acceptances.json',records)
                self.manual_acceptances=records
                self._manifest_stamp=None
                return 'pixel_pass' if classify(measurement)=='pixel_pass' else 'manual_pass'
            return row['status']

    def report_folder(self):
        pointer = read_json(self.directory/'current.json', {})
        run_id = pointer.get('id', '')
        if len(run_id) == 32 and all(c in '0123456789abcdef' for c in run_id):
            folder = self.directory/run_id/'report'
            from src.iCCModules.imageCompositeConverterStorage import json_document_path
            if json_document_path(folder/'manifest.json').is_file():
                return folder
        return self.root/'artifacts/catalog_inventory'

    def delete_images(self, filenames):
        """Move selected originals to a local bin and publish the remaining list."""
        from tools.build_catalog_inventory import BITMAPS, catalog_summary, write_report

        if (not isinstance(filenames, list) or not filenames or len(filenames) > 500
                or any(not isinstance(name, str) or not name for name in filenames)):
            raise CatalogError('Bitte zwischen 1 und 500 Bilder zum Löschen auswählen.')
        with self.lock:
            if self.closed:
                raise CatalogError('Der Server wird beendet.', 409)
            if self.conversion_owner is not None or (self.thread is not None and self.thread.is_alive()):
                raise CatalogError('Bitte zuerst die Qualitätsprüfung und den Hintergrunddienst stoppen.', 409)
            payload = self.payload()
            selected = {name.casefold() for name in filenames}
            rows = [r for r in payload['rows'] if r['filename'].casefold() in selected]
            if len(rows) != len(selected):
                raise CatalogError('Ein ausgewähltes Bild wurde nicht gefunden. Bitte die Liste neu laden.', 404)
            source = self.root/'artifacts/images_to_convert'
            allowed = {source.resolve(), (source/'succesessfulConvertedImages').resolve(),
                       (source/'nonconvertable').resolve()}
            paths = set()
            for row in rows:
                if row['status'] == 'reserved':
                    raise CatalogError('Reservierte Prüfbilder können nicht gelöscht werden.', 403)
                for relative in row.get('all_source_paths') or [row['image']]:
                    path = (self.root/relative).resolve()
                    if (not path.is_relative_to(self.root) or path.parent not in allowed
                            or path.suffix.lower() not in BITMAPS
                            or path.name.casefold() != row['filename'].casefold()):
                        raise CatalogError('Unzulässige Katalogdatei.', 403)
                    paths.add(path)
                # Include copies added since the last inventory, so deletion
                # cannot leave a duplicate that reappears at the next refresh.
                for folder in allowed:
                    for path in folder.iterdir() if folder.is_dir() else ():
                        if path.name.casefold() == row['filename'].casefold():
                            target = path.resolve()
                            if target.parent != folder or not target.is_relative_to(self.root):
                                raise CatalogError('Unzulässige Katalogdatei.', 403)
                            paths.add(target)
            if any(not path.is_file() for path in paths):
                raise CatalogError('Ein Originalbild fehlt. Bitte die Qualitätsliste aktualisieren.', 409)
            run_id = uuid.uuid4().hex
            trash = (self.root/'artifacts/deleted_samples'/run_id).resolve()
            if not trash.is_relative_to(self.root):
                raise CatalogError('Unzulässiger Papierkorb.', 403)
            # Reports retain measured statuses; manual decisions are an overlay.
            remaining = [r for r in read_json(self.report_folder()/'manifest.json')['rows']
                         if r['filename'].casefold() not in selected]
            old = payload['summary']
            summary = dict(old, **catalog_summary(self.root, remaining,
                           old.get('measurements_computed', 0), old.get('measurements_reused', 0)))
            summary.update(full_generated_at=old.get('full_generated_at', old.get('generated_at')),
                           measurement_scope='catalog_deletion')
            moved = []
            try:
                trash.mkdir(parents=True)
                atomic_json(trash/'deleted.json', dict(filenames=sorted(selected)))
                for path in sorted(paths):
                    target = trash/path.relative_to(source)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    path.replace(target)
                    moved.append((path, target))
                previous = self.report_folder()
                metadata = read_json(previous/'sources.json', {})
                if (previous/'measurements.json').is_file():
                    metadata.setdefault('measurement_cache', str(previous/'measurements.json'))
                write_report(self.root, self.directory/run_id/'report', remaining, summary,
                             metadata, standalone_html=False)
                atomic_json(self.directory/'current.json', dict(id=run_id))
            except Exception as exc:
                for path, target in reversed(moved):
                    target.replace(path)
                raise CatalogError('Die Bilder konnten nicht gelöscht werden.', 500) from exc
            self._manifest_stamp = None
            return dict(deleted=[r['filename'] for r in rows],
                        message=f'{len(rows)} Bild(er) in den lokalen Papierkorb verschoben.')

    def payload(self):
        with self.lock:
            from src.iCCModules.imageCompositeConverterStorage import json_document_path
            path = json_document_path(self.report_folder()/'manifest.json')
            if not path.is_file():
                return dict(rows=[], summary={}, labels={})
            reservations = sorted((self.root/'config').glob('real_composition_holdout*.json'))
            reviews = self.root/'config/catalog_class_visual_review.json'
            descriptions = [self.root/'artifacts'/folder/'Finale_Wurzelformen_V3.xml'
                            for folder in ('images_to_convert', 'descriptions')]
            acceptance_paths = []
            for record in self.manual_acceptances.values():
                try:
                    acceptance_paths.extend(self._acceptance_paths(record))
                    if record.get('single_approval'):
                        pointer=(self.root/record['single_approval']['pointer']).resolve()
                        if pointer.is_relative_to(self.root):
                            acceptance_paths.append(pointer)
                except ValueError:
                    continue
            stamp = (str(path), path.stat().st_mtime_ns, path.stat().st_size,
                     tuple((str(p),p.stat().st_mtime_ns,p.stat().st_size)
                           for p in [*reservations, reviews, *descriptions, *acceptance_paths] if p.is_file()))
            if stamp != self._manifest_stamp:
                value = read_json(path)
                if value.get('summary', {}).get('schema') != 'catalog_inventory_v1':
                    raise CatalogError('Die gespeicherte Qualitätsliste ist ungültig.', 500)
                # The published inventory can predate a newly sealed family.
                # Apply today's reservations without rendering those old assets.
                reserved = set()
                for reservation in reservations:
                    policy = read_json(reservation, {})
                    if policy.get('evaluation_policy', {}).get('status') == 'sealed_unrun':
                        for case in policy.get('cases', []):
                            reserved.update(name.casefold() for name in [case['file'],*case.get('family_members',[])])
                for row in value['rows']:
                    if row['filename'].casefold() in reserved:
                        row.update(status='reserved', candidates=[], selected=None)
                # A stored raster measurement is still useful after a prose
                # correction, but its old description must never seed new runs.
                if any(p.is_file() for p in descriptions):
                    from src.iCCModules.imageCompositeConverterDescriptions import loadCatalogDescriptionMappingImpl
                    from src.iCCModules.imageCompositeConverterNaming import getBaseNameFromFileImpl
                    mapping = {key.casefold(): text for key, text in loadCatalogDescriptionMappingImpl(self.root).items()}
                    for row in value['rows']:
                        if row.get('status') == 'reserved':
                            continue
                        keys = (row['filename'], Path(row['filename']).stem, getBaseNameFromFileImpl(row['filename']))
                        row['description'] = next((mapping[k.casefold()] for k in keys if k.casefold() in mapping), '')
                        if row.get('archive'):
                            row['archive']['description_matches_catalog'] = row['archive'].get('description', '') == row['description']
                    value['summary']['current_descriptions_applied'] = True
                    value['summary']['description_revision'] = hashlib.sha256(
                        json.dumps([(r['filename'], r.get('description', '')) for r in value['rows']],
                                   ensure_ascii=False).encode('utf-8')).hexdigest()
                    value['summary']['archive_description_differences'] = sum(
                        bool(r.get('archive')) and not r['archive'].get('description_matches_catalog', False)
                        for r in value['rows'])
                self._apply_manual_acceptances(value)
                catalog = [r for r in value['rows'] if r['role'] == 'catalog']
                value['summary']['catalog_statuses'] = dict(Counter(r['status'] for r in catalog))
                value['summary']['archived_current_pixel_pass'] = sum(r['archived'] and r['status']=='pixel_pass' for r in catalog)
                for group, summary in value['summary'].get('groups', {}).items():
                    summary['statuses'] = dict(Counter(r['status'] for r in catalog if r['group']==group))
                value['summary']['current_reservations_applied'] = True
                from src.imageConverterClasses import enrich_catalog
                value['summary']['geometry_classes'] = enrich_catalog(self.root, value['rows'])
                self._payload, self._manifest_stamp = value, stamp
            return self._payload

    def snapshot(self):
        with self.lock:
            result = dict(self.job)
            if result.get('id'):
                result['progress'] = read_json(self.directory/result['id']/'progress.json', {})
            result['summary'] = self.payload()['summary']
            result['has_report'] = bool(result['summary'])
            return result

    def command(self, folder, force, cache):
        command = [sys.executable, '-m', 'tools.build_catalog_inventory', '--root', str(self.root),
                   '--output', str(folder/'report'), '--progress-file', str(folder/'progress.json'), '--no-html']
        if self.job.get('candidate'):
            from src.iCCModules.imageCompositeConverterStorage import json_document_path
            command += ['--update-manifest', str(json_document_path(self.report_folder()/'manifest.json')),
                        '--filename', self.job['filename'], '--candidate', self.job['candidate']]
        elif cache.is_file():
            command += ['--cache', str(cache)]
        if force:
            command.append('--force')
        return command

    def start(self, force=False, *, owner=None, filename=None, candidate=None):
        if type(force) is not bool:
            raise CatalogError('Ungültige Auswahl für die Neumessung.')
        with self.lock:
            if self.conversion_owner is not None and owner is not self.conversion_owner:
                raise CatalogError('Der Hintergrunddienst aktualisiert die Qualitätsliste automatisch.', 409)
            if candidate is not None and (owner is None or owner is not self.conversion_owner or not filename or force):
                raise CatalogError('Ungültige Einzelprüfung.', 409)
            if self.closed:
                raise CatalogError('Der Server wird beendet.', 409)
            if self.thread is not None and self.thread.is_alive():
                raise CatalogError('Es läuft bereits eine Qualitätsprüfung.', 409)
            cache = self.report_folder()/'measurements.json'
            if not cache.is_file():
                metadata = read_json(self.report_folder()/'sources.json', {})
                previous_cache = Path(metadata.get('measurement_cache', str(cache))).resolve()
                if previous_cache.is_relative_to(self.root) or previous_cache.is_relative_to(self.directory):
                    cache = previous_cache
            run_id = uuid.uuid4().hex
            folder = self.directory/run_id
            folder.mkdir()
            self.job = dict(id=run_id, status='running', started=time.time(), force=force,
                            message='Qualitätsprüfung wird vorbereitet. Die bisherige Liste bleibt verfügbar.')
            if candidate is not None:
                self.job.update(filename=filename, candidate=str(candidate),
                                message=f'Prüfe nur das neue SVG für {filename} …')
            atomic_json(self.directory/'job.json', self.job)
            self.thread = threading.Thread(target=self._run, args=(folder, force, cache), daemon=True)
            self.thread.start()
            return self.snapshot()

    def _run(self, folder, force, cache):
        try:
            with (folder/'console.log').open('wb') as log:
                with self.lock:
                    if self.job['status'] != 'running':
                        return
                    options = dict(cwd=str(Path(__file__).resolve().parents[1]), stdin=subprocess.DEVNULL, stdout=log, stderr=log)
                    if os.name == 'nt':
                        options['creationflags'] = subprocess.CREATE_NO_WINDOW
                    else:
                        options['start_new_session'] = True
                    process = subprocess.Popen(self.command(folder,force,cache), **options)
                    self.process = process
                code = process.wait()
            with self.lock:
                if self.job['status'] == 'cancelling':
                    self.job.update(status='cancelled', message='Qualitätsprüfung abgebrochen. Die bisherige vollständige Liste bleibt erhalten.')
                elif code != 0:
                    self.job.update(status='error', message='Die Qualitätsprüfung ist fehlgeschlagen. Details stehen im Prüfprotokoll.')
                else:
                    payload = read_json(folder/'report/manifest.json', {})
                    if payload.get('summary', {}).get('schema') != 'catalog_inventory_v1':
                        raise ValueError('Keine vollständige Qualitätsliste erzeugt.')
                    payload, changed = self._merge_manual_candidates(payload)
                    if changed:
                        from tools.build_catalog_inventory import write_report
                        write_report(self.root, folder/'report', payload['rows'], payload['summary'],
                                     read_json(folder/'report/sources.json', {}), standalone_html=False)
                    atomic_json(self.directory/'current.json', dict(id=folder.name))
                    self.job.update(status='done', message='Vollständige Qualitätsliste aktualisiert.')
        except Exception as exc:
            with self.lock:
                if self.job['status'] == 'cancelling':
                    self.job.update(status='cancelled', message='Qualitätsprüfung abgebrochen. Die bisherige Liste bleibt erhalten.')
                else:
                    self.job.update(status='error', message=f'Qualitätsprüfung fehlgeschlagen: {exc}')
        finally:
            with self.lock:
                if self.job['status'] == 'cancelling':
                    self.job.update(status='cancelled', message='Qualitätsprüfung abgebrochen. Die bisherige Liste bleibt erhalten.')
                self.process = None
                self.job['finished'] = time.time()
                atomic_json(self.directory/'job.json', self.job)

    def cancel(self):
        with self.lock:
            if self.job['status'] not in {'running', 'cancelling'}:
                return self.snapshot()
            self.job.update(status='cancelling', message='Qualitätsprüfung wird abgebrochen …')
            atomic_json(self.directory/'job.json', self.job)
            process = self.process
        if process is not None:
            self.stop_process(process)
        return self.snapshot()

    def close(self):
        with self.lock:
            self.closed = True
        self.cancel()
        if self.thread is not None:
            self.thread.join(timeout=20)

    def asset(self, relative):
        # Only published inventory assets may be served, never arbitrary files.
        allowed = set()
        for row in self.payload()['rows']:
            if row['status'] == 'reserved':
                continue
            allowed.add(row['image'])
            for candidate in row['candidates']:
                allowed.add(candidate['svg'])
            archive = row.get('archive', {})
            if archive.get('evidence_exists'):
                allowed.add(archive['evidence'])
        target = (self.root/relative).resolve()
        if relative not in allowed or not target.is_relative_to(self.root):
            raise CatalogError('Unzulässige Katalogdatei.', 403)
        return target

    def export_csv(self):
        buffer = io.StringIO(newline='')
        fields = ['filename','status','archived','normalized_mse','edge_alignment','foreground_iou',
                  'failures','image','svg','description','semantic_revalidated','measured_at',
                  'geometry_class','geometry_subclass','class_label','class_basis','class_observation','description_issue','model_limit',
                  'measured_status','manually_accepted_at','accepted_image_sha256','accepted_svg_sha256']
        writer = csv.DictWriter(buffer, fields)
        writer.writeheader()
        for row in self.payload()['rows']:
            candidate = row.get('selected') or {}
            measurement = candidate.get('measurement', {})
            renderers = measurement.get('renderers', {})
            metrics = [r.get('metrics', {}) for r in renderers.values()]
            def worst(key, fn):
                values = [m[key] for m in metrics if key in m]
                return fn(values) if values else ''
            failures = [name+': '+str(r.get('error') or ', '.join(r.get('failures', [])))
                        for name,r in renderers.items() if r.get('error') or r.get('failures')]
            if measurement.get('error'):
                failures.append(measurement['error'])
            classification = row.get('classification', {})
            writer.writerow(dict(filename=row['filename'], status=row['status'], archived=row['archived'],
                normalized_mse=worst('normalized_mse', max), edge_alignment=worst('edge_alignment', min),
                foreground_iou=worst('foreground_iou', min), failures='; '.join(failures),
                image=row['image'], svg=candidate.get('svg', ''), description=row['description'],
                semantic_revalidated=row['semantic_revalidated'], measured_at=measurement.get('measured_at',''),
                geometry_class=classification.get('class_id',''), geometry_subclass=classification.get('subclass_id',''),
                class_label=classification.get('label',''), class_observation=classification.get('reason',''),
                class_basis=classification.get('basis',''), description_issue=classification.get('description_issue',''),
                model_limit=classification.get('model_limit',''), measured_status=row.get('measured_status', row['status']),
                manually_accepted_at=row.get('manual_acceptance', {}).get('accepted_at', ''),
                accepted_image_sha256=row.get('manual_acceptance', {}).get('image_sha256', ''),
                accepted_svg_sha256=row.get('manual_acceptance', {}).get('svg_sha256', '')))
        return ('\ufeff'+buffer.getvalue()).encode('utf-8')
