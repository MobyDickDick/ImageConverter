"""Source-bound negative evidence and family strategy statistics, never templates.

SQLite transactions serialize independent CLI/GUI workers. Only failed local
parameter regions are loaded, and only for identical pixels, text and code.
Family statistics change order; every output still needs fresh validation.
"""
from __future__ import annotations

from functools import lru_cache
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

import cv2
import numpy as np

from src.iCCModules.imageCompositeConverterAdaptiveSearch import raster_identity


@lru_cache(maxsize=1)
def pipeline_version():
    folder = Path(__file__).parent
    digest = hashlib.sha256(b'form-memory-v1')
    # Conservative transitive invalidation: a helper's changed gate must not
    # leave negative regions from its old behaviour active. Cached per process.
    for path in sorted([*folder.glob('*.py'), *folder.parent.glob('*.py')]):
        digest.update(path.name.encode())
        digest.update(path.read_bytes())
    # Do not reuse failed measurements after changing the native renderer stack.
    import fitz
    digest.update(str((sys.platform, sys.version_info[:3], cv2.__version__,
                       np.__version__, fitz.VersionBind)).encode())
    return digest.hexdigest()


def thumbnail(raster):
    return cv2.resize(np.asarray(raster, dtype=np.float32), (12, 12),
                      interpolation=cv2.INTER_AREA).ravel()


class FormMemory:
    def __init__(self, path, *, family, image, description, version=None):
        self.path = Path(path)
        self.family = family
        self.version = version or pipeline_version()
        self.binding = hashlib.sha256(json.dumps(
            [self.version, family, raster_identity(image), description],
            ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()
        self.status = 'ready'
        self.failures = {}
        self.statistics = {}
        self.skipped = 0
        self.novel_regions = 0
        self.repeated_regions = 0
        try:
            with self.connect() as db:
                for model, parameters in db.execute(
                        'SELECT model, parameters FROM failures WHERE binding=?', (self.binding,)):
                    self.failures.setdefault(model, []).append(np.asarray(json.loads(parameters)))
                for model, attempts, passed, preferred, renders in db.execute(
                        'SELECT model, SUM(attempts), SUM(passed), SUM(preferred), SUM(renderings) '
                        'FROM observations WHERE version=? AND family=? GROUP BY model',
                        (self.version, self.family)):
                    self.statistics[model] = dict(attempts=attempts, passed=passed,
                        preferred=preferred, renderings=renders)
        except (OSError, sqlite3.Error, ValueError, TypeError):
            self.status = 'unavailable'
            self.failures, self.statistics = {}, {}

    @contextmanager
    def connect(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(self.path, timeout=.05)
        try:
            db.execute('CREATE TABLE IF NOT EXISTS observations ('
                'binding TEXT, version TEXT, family TEXT, model TEXT, attempts INTEGER, '
                'passed INTEGER, preferred INTEGER, renderings INTEGER, seconds REAL, '
                'PRIMARY KEY(binding, model))')
            db.execute('CREATE TABLE IF NOT EXISTS failures ('
                'binding TEXT, model TEXT, region TEXT, parameters TEXT, pixels BLOB, '
                'PRIMARY KEY(binding, model, region))')
            db.execute('CREATE INDEX IF NOT EXISTS family_statistics ON observations(version, family)')
            with db:
                yield db
        finally:
            db.close()

    def ordered(self, models):
        def priority(model):
            stats = self.statistics.get(model['name'])
            if not stats:
                return 0.
            # Prefer verified early exits per render; ordinary passes retain
            # positive evidence. A failed strategy must still get its probe.
            return -(stats['preferred']*2+stats['passed'])/max(24, stats['renderings'])
        return sorted(models, key=priority)

    def avoids(self, model, parameters, geometry_count):
        p = np.asarray(parameters, dtype=float)
        scale = np.array([.03 if i < geometry_count else .1 for i in range(len(p))])
        for failed in self.failures.get(model, ()):
            if failed.shape == p.shape and np.all(np.abs(p-failed) <= scale):
                self.skipped += 1
                return True
        return False

    def save(self, observations, failures):
        """Count new evidence, not new seeds or reordered failed trajectories.

        One observation per image/model is updated only when previously unseen
        failed appearance or a newly verified pass adds information. A complete
        repeat cannot inflate the family's success rate or its failure count.
        """
        if self.status != 'ready':
            return
        try:
            with self.connect() as db:
                db.execute('BEGIN IMMEDIATE')
                for model, observation in observations.items():
                    old = db.execute('SELECT attempts, passed, preferred FROM observations '
                        'WHERE binding=? AND model=?', (self.binding, model)).fetchone()
                    previous = [np.frombuffer(row[0], dtype=np.float32) for row in db.execute(
                        'SELECT pixels FROM failures WHERE binding=? AND model=?', (self.binding, model))]
                    # Bound work and vectorize appearance comparisons so the
                    # optional journal does not dominate the image deadline.
                    appearances = np.empty((512, 12*12*3), dtype=np.float32)
                    count = len(previous)
                    if count:
                        appearances[:count] = previous
                    novel = 0
                    for parameters, pixels in failures.get(model, ()):
                        distances = np.abs(appearances[:count]-pixels)
                        near = bool(count and np.any((distances.max(axis=1) <= 2.)
                                                    & (distances.mean(axis=1) <= .5)))
                        if near:
                            self.repeated_regions += 1
                        elif count < 512:
                            region = hashlib.sha256(pixels.tobytes()).hexdigest()
                            db.execute('INSERT OR IGNORE INTO failures VALUES (?, ?, ?, ?, ?)',
                                (self.binding, model, region, json.dumps(parameters), pixels.tobytes()))
                            appearances[count] = pixels
                            count += 1
                            novel += 1
                    self.novel_regions += novel
                    passed, preferred = int(observation['passed']), int(observation['preferred'])
                    improved = old is None or passed > old[1] or preferred > old[2]
                    if novel or improved:
                        db.execute('INSERT INTO observations VALUES (?, ?, ?, ?, 1, ?, ?, ?, ?) '
                            'ON CONFLICT(binding, model) DO UPDATE SET '
                            'attempts=attempts+1, passed=MAX(passed, excluded.passed), '
                            'preferred=MAX(preferred, excluded.preferred), '
                            'renderings=renderings+excluded.renderings, seconds=seconds+excluded.seconds',
                            (self.binding, self.version, self.family, model, passed, preferred,
                             observation['renderings'], observation['seconds']))
        except (OSError, sqlite3.Error):
            # Optional history must not turn a valid conversion into a failure.
            self.status = 'write_unavailable'

    def report(self):
        return dict(status=self.status, binding=self.binding, version=self.version,
            family=self.family, statistics=self.statistics, skipped_failed_regions=self.skipped,
            novel_failed_regions=self.novel_regions, repeated_failed_regions=self.repeated_regions)
