"""Reconcile successful manual GUI results with the measured catalog."""
from __future__ import annotations

import hashlib
from pathlib import Path
import queue
import threading


class CatalogUpdates:
    def __init__(self, catalog, jobs):
        self.catalog, self.jobs = catalog, jobs
        self.pending = queue.Queue()
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)
        jobs.on_result = self.submit
        jobs.on_approval = self.submit_approval
        self.thread.start()
        # Catch up only missing reconciliations. A GUI job's queue status alone
        # is not proof: validate the durable catalogue record and current bytes.
        seen = set()
        for job_id in list(jobs.jobs):
            job = jobs.jobs[job_id]
            if job.get('manual_approval'):
                path = jobs.approved_svg(job)
                if path is not None:
                    from src.imageConverterCatalog import read_json
                    approval = read_json(path.parent/'current.json', {})
                    key = (job['name'].casefold(), approval['source_sha256'],
                           approval['svg_sha256'], approval.get('approved_at'))
                    if key not in seen:
                        seen.add(key)
                        if not catalog.single_approval_recorded(job['name'], approval):
                            self.submit_approval(job_id, approval, True)
                    continue
            self.submit(job_id)

    def submit(self, job_id):
        with self.jobs.lock:
            job = self.jobs.jobs[job_id]
            if (self.stop.is_set() or job.get('catalog_background') or job.get('status') != 'done'
                    or not job.get('result') or job.get('quality') != 'passed'
                    or job.get('catalog_update', {}).get('status') in {'done', 'skipped'}):
                return
            job['catalog_update'] = dict(status='queued', message='Ergebnis wird in der Qualitätsliste nachgetragen …')
            self.jobs.save(job)
            self.pending.put(job_id)

    def submit_approval(self, job_id, approval, accepted):
        if not approval or self.stop.is_set():
            return
        with self.jobs.lock:
            self.jobs.jobs[job_id]['catalog_update'] = dict(status='queued',
                message='Manuelle Freigabe wird mit der Gesamtübersicht abgeglichen …')
            self.jobs.save(self.jobs.jobs[job_id])
        self.pending.put(('approval',job_id,dict(approval),accepted))

    def _approval_current(self, job_id, approval):
        from src.imageConverterCatalog import read_json
        job=self.jobs.jobs[job_id]
        path=self.jobs.approved_svg(job)
        if path is None or hashlib.sha256(path.read_bytes()).hexdigest()!=approval['svg_sha256']:
            return False
        return read_json(path.parent/'current.json',{}).get('approved_at')==approval.get('approved_at')

    def _state(self, job_id, **state):
        with self.jobs.lock:
            self.jobs.jobs[job_id]['catalog_update'] = state
            self.jobs.save(self.jobs.jobs[job_id])

    def _candidate(self, job_id, approval=None):
        from PIL import Image, ImageOps

        with self.jobs.lock:
            job = dict(self.jobs.jobs[job_id])
            folder = self.jobs.folder(job_id)
        row = next((r for r in self.catalog.payload()['rows']
                    if r['filename'].casefold() == job['name'].casefold()), None)
        if not row or row['role'] != 'catalog' or row['status'] in {'reserved', 'source_conflict'}:
            return None
        source = (self.catalog.root/row['image']).resolve()
        if not source.is_relative_to(self.catalog.root):
            raise ValueError('Ungültiger Katalogpfad.')
        if hashlib.sha256(source.read_bytes()).hexdigest() != row['image_sha256']:
            raise ValueError('Das Katalogoriginal wurde verändert.')
        with Image.open(source) as original:
            image = ImageOps.exif_transpose(original).convert('RGBA')
            normalized = Image.new('RGB', image.size, 'white')
            normalized.paste(image, mask=image.getchannel('A'))
        with Image.open(folder/'source.png') as uploaded:
            if uploaded.size != normalized.size or uploaded.convert('RGB').tobytes() != normalized.tobytes():
                raise ValueError('Das hochgeladene Bild entspricht nicht dem Katalogoriginal.')
        chosen = folder/'result.svg'
        identity = job_id
        if approval is not None:
            if not self._approval_current(job_id,approval):
                return None
            chosen = self.jobs.approved_svg(job)
            identity += '/'+approval['svg_sha256']
        candidate = self.catalog.root/'artifacts/converted_images/catalog_manual_svgs'/identity/(Path(row['filename']).stem+'.svg')
        candidate.parent.mkdir(parents=True, exist_ok=True)
        candidate.write_bytes(chosen.read_bytes())
        return row['filename'], source, candidate

    def _run(self):
        from tools.build_catalog_inventory import QualityWorker

        worker = QualityWorker()
        try:
            while not self.stop.is_set():
                item = self.pending.get()
                if item is None or self.stop.is_set():
                    break
                approval = None
                if isinstance(item,tuple):
                    _,job_id,approval,accepted=item
                else:
                    job_id=item
                try:
                    if approval is not None and not accepted:
                        self.catalog.clear_single_approval(approval['filename'],approval['svg_sha256'])
                        self._state(job_id,status='done',message='Manuelle Freigabe in der Gesamtübersicht zurückgenommen.')
                        continue
                    candidate = self._candidate(job_id,approval)
                    if candidate is None:
                        self._state(job_id, status='skipped', message='Kein freigegebenes Katalogoriginal zugeordnet.')
                        continue
                    filename, source, svg = candidate
                    self._state(job_id, status='checking', message='Qualitätsliste: neues SVG wird mit beiden Renderern geprüft …')
                    try:
                        measurement = worker.measure(source, svg)
                    except Exception as exc:
                        if approval is None:
                            raise
                        from tools.build_catalog_inventory import utcnow
                        measurement=dict(error=str(exc),measured_at=utcnow(),renderers={})
                    if self.stop.is_set():
                        break
                    if approval is not None:
                        # Serialize the final current-version check with revoke/
                        # replacement, so stale measurements cannot restore a vote.
                        with self.jobs.lock:
                            if not self._approval_current(job_id,approval):
                                continue
                            pointer=self.jobs.approved_svg(self.jobs.jobs[job_id]).parent/'current.json'
                            status=self.catalog.record_manual_candidate(filename,svg,measurement,
                                approval=dict(approval,pointer=pointer.relative_to(self.catalog.root).as_posix()))
                    else:
                        status = self.catalog.record_manual_candidate(filename, svg, measurement)
                    self._state(job_id, status='done', catalog_status=status,
                                message='Qualitätsliste aktualisiert: '+('Rastergates erfüllt.' if status == 'pixel_pass'
                                        else 'Manuell bestanden.' if approval is not None else 'Ergebnis nachgetragen; Rasterprüfung noch nicht bestanden.'))
                except Exception as exc:
                    self._state(job_id, status='error', message=f'Nachtrag in die Qualitätsliste fehlgeschlagen: {exc}')
        finally:
            worker.close()

    def close(self):
        self.stop.set()
        self.pending.put(None)
        self.thread.join(timeout=40)
