"""Durable, source-scoped observation lookup without replaying SVG journals.

JSONL and its committed-offset index remain the recovery log. SQLite imports
only its new committed suffix and provides indexed identities and paged history.
"""
from __future__ import annotations

import json
import sqlite3
import time
from contextlib import nullcontext
from pathlib import Path


class HistoryIndex:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.connection = sqlite3.connect(path, timeout=20)
        # Concurrent first users can collide while changing the journal mode.
        # SQLite's busy timeout does not reliably retry this PRAGMA itself.
        deadline = time.monotonic()+20
        while True:
            try:
                self.connection.execute('PRAGMA journal_mode=WAL')
                break
            except sqlite3.OperationalError as exc:
                if not any(word in str(exc).lower() for word in ('locked', 'busy')) or time.monotonic() >= deadline:
                    self.connection.close()
                    raise
                time.sleep(.01)
        # The committed JSONL is the recovery log. WAL NORMAL avoids a disk
        # sync for every rendered attempt; a lost suffix is reimported on start.
        self.connection.execute('PRAGMA synchronous=NORMAL')
        self.connection.execute('PRAGMA wal_autocheckpoint=32')
        self.connection.execute('PRAGMA journal_size_limit=0')
        page_size = self.connection.execute('PRAGMA page_size').fetchone()[0]
        self.connection.execute(f'PRAGMA max_page_count={max(32, 2_000_000 // page_size)}')
        self.saturated = False
        self.connection.executescript('''
            CREATE TABLE IF NOT EXISTS observations (
                id INTEGER PRIMARY KEY, source TEXT NOT NULL,
                job_id TEXT NOT NULL, number INTEGER NOT NULL,
                candidate TEXT NOT NULL, raster TEXT, record TEXT NOT NULL,
                UNIQUE(job_id, number)
            );
            CREATE INDEX IF NOT EXISTS history_candidate
                ON observations(source, candidate, id, job_id, number);
            CREATE INDEX IF NOT EXISTS history_raster
                ON observations(source, raster, id, job_id, number);
            CREATE INDEX IF NOT EXISTS history_source
                ON observations(source, id);
            CREATE TABLE IF NOT EXISTS imports (
                path TEXT PRIMARY KEY, offset INTEGER NOT NULL,
                number INTEGER NOT NULL, inode TEXT NOT NULL
            );
        ''')

    def close(self):
        self.connection.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def _insert(self, source, job_id, number, record):
        from src.iCCModules.imageCompositeConverterAdaptiveSearch import candidate_identity
        if not isinstance(record.get('svg'), str):
            return
        record = dict(record, job_id=job_id, number=number)
        candidate = record.get('candidate_sha256') or candidate_identity(record['svg'])
        if self.saturated:
            return
        try:
            self.connection.execute('''INSERT OR IGNORE INTO observations
                (source, job_id, number, candidate, raster, record) VALUES (?, ?, ?, ?, ?, ?)''',
                (source, job_id, number, candidate, record.get('raster_sha256'),
                 json.dumps(record, ensure_ascii=False)))
        except sqlite3.OperationalError as exc:
            if getattr(exc, 'sqlite_errorcode', None) != getattr(sqlite3, 'SQLITE_FULL', 13) and 'database or disk is full' not in str(exc):
                raise
            self.saturated = True

    def add(self, source, job_id, number, record, *, journal=None):
        with self.connection:
            self._insert(source, job_id, number, record)
            if self.saturated:
                return
            if journal is not None:
                stat = journal.stat()
                self.connection.execute('INSERT OR REPLACE INTO imports VALUES (?, ?, ?, ?)',
                    (str(journal.resolve()), stat.st_size, number, str(stat.st_ino)))

    def find(self, source, candidate, raster):
        # Separate equality queries use covering indexes. Raster equality takes
        # precedence, matching the preview's existing duplicate contract.
        for column, value in (('raster', raster), ('candidate', candidate)):
            if not value:
                continue
            row = self.connection.execute(f'''SELECT job_id, number FROM observations
                WHERE source=? AND {column}=? ORDER BY id LIMIT 1''', (source, value)).fetchone()
            if row:
                return dict(job_id=row[0], number=row[1])
        return None

    def import_journal(self, source, path: Path, job_id):
        """Import only newly committed bytes; never expose an uncommitted tail."""
        from src.imageConverterPreview import journal_path, journal_stream
        stored = journal_path(path)
        if self.saturated or not stored.is_file():
            return 0
        stat = stored.stat()
        size = stat.st_size
        if stored.suffix == '.gz':
            with stored.open('rb') as compressed:
                compressed.seek(-4, 2)
                size = int.from_bytes(compressed.read(4), 'little')
        inode = str(stat.st_ino)
        key = str(path.resolve())
        old = self.connection.execute(
            'SELECT offset, number, inode FROM imports WHERE path=?', (key,)).fetchone()
        offset, number = old[:2] if old and old[2] == inode and old[0] <= size else (0, 0)
        index = path.with_suffix('.idx')
        committed = index.stat().st_size // 8 if index.is_file() else None
        if (committed is not None and number == committed) or (committed is None and offset == size):
            return 0
        if committed is not None and number > committed:
            offset, number = 0, 0
        imported = 0
        with self.connection, journal_stream(path) as stream, (index.open('rb') if committed is not None else nullcontext()) as offsets:
            stream.seek(offset)
            if offsets is not None:
                offsets.seek(number*8)
            while committed is None or number < committed:
                if offsets is not None:
                    entry = offsets.read(8)
                    if len(entry) != 8:
                        break
                    # The next committed record can follow an interrupted,
                    # unindexed JSON fragment. Trust offsets, not line count.
                    stream.seek(int.from_bytes(entry, 'little'))
                line = stream.readline()
                if not line or not line.endswith(b'\n'):
                    break
                number += 1
                try:
                    row = json.loads(line)
                    if not isinstance(row, dict):
                        raise ValueError('Observation must be an object')
                    self._insert(source, row.get('job_id', job_id), row.get('number', number), row)
                    if self.saturated:
                        break
                    imported += 1
                except (ValueError, KeyError, TypeError, SyntaxError):
                    pass
                offset = stream.tell()
                self.connection.execute('INSERT OR REPLACE INTO imports VALUES (?, ?, ?, ?)',
                                        (key, offset, number, inode))
                if number % 256 == 0:
                    self.connection.commit()
        return imported

    def observations(self, source):
        # Freeze the range: new attempts from this worker must not be imported
        # recursively as historical observations during the same search.
        maximum = self.connection.execute(
            'SELECT MAX(id) FROM observations WHERE source=?', (source,)).fetchone()[0] or 0
        cursor = 0
        while cursor < maximum:
            rows = self.connection.execute('''SELECT id, record FROM observations
                WHERE source=? AND id>? AND id<=? ORDER BY id LIMIT 64''',
                (source, cursor, maximum)).fetchall()
            if not rows:
                break
            for cursor, record in rows:
                yield json.loads(record)
