"""Publish rendered SVG attempts and improving previews for the local GUI only.

Uses the search raster unless publication fits overflowing geometry. In that
case the preview measures the fitted vector. Preview scores never influence
candidate selection or the converter's quality gates.
"""
from __future__ import annotations

import os
import json
import sqlite3
from pathlib import Path
import time
from xml.etree import ElementTree as ET

_publisher = None
_configuration = None


def standards_quality(target, svg):
    """Measure a publication with the existing standards SVG renderer."""
    import numpy as np
    from PIL import Image
    from src.iCCModules.imageCompositeConverterSvgComponents import _render_rgba_pixels
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import vector_candidate_quality
    try:
        h, w = target.shape[:2]
        pixels = _render_rgba_pixels(svg, w, h)
        if pixels is None:
            return None
        rgba = Image.fromarray(pixels, 'RGBA')
        background = Image.new('RGBA', rgba.size, 'white')
        background.alpha_composite(rgba)
        pixels = np.asarray(background.convert('RGB'))
        return vector_candidate_quality(target[:, :, ::-1], pixels[:, :, ::-1], svg)
    except (OSError, ValueError, TypeError):
        return None


def atomic_preview(path: Path, svg: str) -> None:
    atomic_text(path, svg)


def atomic_text(path: Path, text: str) -> None:
    """Publish worker artifacts despite short-lived Windows reader locks."""
    from src.iCCModules.imageCompositeConverterStorage import ensure_write_capacity
    ensure_write_capacity(len(text.encode("utf-8")))
    temporary = path.with_suffix(path.suffix+'.tmp')
    temporary.write_text(text, encoding='utf-8')
    for attempt in range(6):
        try:
            temporary.replace(path)
            return
        except PermissionError:
            if attempt == 5:
                raise
            time.sleep(.02 * 2**attempt)


def journal_path(path):
    compressed = path.with_suffix(path.suffix + '.gz')
    return path if path.exists() or not compressed.exists() else compressed


def journal_stream(path):
    import gzip
    stored = journal_path(path)
    try:
        return gzip.open(stored, 'rb') if stored.suffix == '.gz' else stored.open('rb')
    except FileNotFoundError:
        # A completed journal may have been atomically compacted meanwhile.
        return gzip.open(path.with_suffix(path.suffix + '.gz'), 'rb')


def compact_completed_journals(root):
    """Losslessly compress closed attempt logs; preserve preview/history access."""
    import gzip
    root = Path(root).resolve()
    base = root / 'artifacts/gui'
    if not base.is_dir() or base.is_symlink():
        return 0
    saved = 0
    for folder in base.iterdir():
        if (not folder.is_dir() or folder.is_symlink() or len(folder.name) != 32
                or any(c not in '0123456789abcdef' for c in folder.name)):
            continue
        source = folder / 'attempts.jsonl'
        metadata = folder / 'job.json'
        try:
            if source.is_symlink() or metadata.is_symlink() or not source.is_file() or source.stat().st_size < 64_000:
                continue
            status = json.loads(metadata.read_text(encoding='utf-8')).get('status')
            if status not in {'done', 'error', 'cancelled', 'interrupted'}:
                continue
            data = source.read_bytes()
            packed = gzip.compress(data, mtime=0)
            if len(packed) >= len(data):
                continue
            target = source.with_suffix(source.suffix + '.gz')
            temporary = target.with_suffix('.gz.tmp')
            temporary.write_bytes(packed)
            if gzip.decompress(temporary.read_bytes()) != data or source.read_bytes() != data:
                temporary.unlink(missing_ok=True)
                continue
            temporary.replace(target)
            source.unlink()
            saved += len(data) - len(packed)
        except (OSError, ValueError):
            continue
    return saved


class AttemptJournal:
    """Append-only SVG records with fixed-size offsets for bounded page reads.

    Workers run sequentially. Commit an offset only after its full record has
    been flushed, so a cancelled worker cannot expose a partial SVG.
    """
    def __init__(self, folder: Path, *, persistent=False):
        self.records = folder / 'attempts.jsonl'
        self.index = folder / 'attempts.idx'
        self.persistent = persistent
        self._writers = None

    def close(self):
        writers, self._writers = getattr(self,'_writers',None), None
        if writers:
            for stream in writers:
                stream.close()

    def __del__(self):
        self.close()

    @property
    def count(self):
        return self.index.stat().st_size // 8 if self.index.exists() else 0

    def append(self, svg, error, *, selection_rank=None, identity=None):
        from src.iCCModules.imageCompositeConverterStorage import ATTEMPT_BYTES
        record = dict(svg=svg, mse=error / 255**2,
                      phase=os.environ.get('ICC_GUI_PREVIEW_PHASE', 'Suche'))
        if selection_rank is not None:
            record['selection_rank'] = selection_rank
        if identity:
            record.update(identity)
        data = (json.dumps(record, ensure_ascii=False) + '\n').encode('utf-8')
        current = self.records.stat().st_size if self.records.exists() else 0
        if current + len(data) + (self.count + 1) * 8 > ATTEMPT_BYTES:
            return None
        if not self.records.exists() and journal_path(self.records) != self.records:
            with journal_stream(self.records) as stream:
                previous = stream.read()
            if len(previous) + len(data) + (self.count + 1) * 8 > ATTEMPT_BYTES:
                return None
            from src.iCCModules.imageCompositeConverterStorage import ensure_capacity
            ensure_capacity(self.records.parent, len(previous))
            temporary = self.records.with_suffix('.jsonl.tmp')
            temporary.write_bytes(previous)
            temporary.replace(self.records)
            self.records.with_suffix('.jsonl.gz').unlink()
        def commit(stream,index):
            offset = stream.tell()
            stream.write(data)
            stream.flush()
            index.write(offset.to_bytes(8, 'little'))
            index.flush()
        if self.persistent:
            if self._writers is None:
                self.records.parent.mkdir(parents=True, exist_ok=True)
                stream = self.records.open('ab')
                try:
                    index = self.index.open('a+b')
                    index.truncate(index.tell() // 8 * 8)
                    self._writers = stream,index
                except OSError:
                    stream.close()
                    raise
            commit(*self._writers)
        else:
            self.records.parent.mkdir(parents=True, exist_ok=True)
            with self.records.open('ab') as stream, self.index.open('a+b') as index:
                # Discard an incomplete offset left by a terminated worker.
                index.truncate(index.tell() // 8 * 8)
                commit(stream,index)
        return record

    def read(self, number):
        if not 1 <= number <= self.count:
            raise IndexError(number)
        with self.index.open('rb') as index, journal_stream(self.records) as stream:
            index.seek((number - 1) * 8)
            stream.seek(int.from_bytes(index.read(8), 'little'))
            return dict(json.loads(stream.readline()), number=number)

    def page(self, after=0, limit=12):
        total = self.count
        items = []
        for number in range(after + 1, min(total, after + limit) + 1):
            record = self.read(number)
            record.pop('svg')
            items.append(record)
        last = self.read(total) if total else {}
        return dict(total=total, attempts=items,
                    unique_total=last.get('attempt_number',total))

    def best(self, validator=None):
        """Read committed records with bounded memory, across worker phases."""
        import math
        best = None
        best_rank = (True, float('inf'))
        if not self.count:
            return None
        with self.index.open('rb') as index, journal_stream(self.records) as stream:
            for _ in range(self.count):
                offset = index.read(8)
                if len(offset) != 8:
                    break
                stream.seek(int.from_bytes(offset, 'little'))
                try:
                    record = json.loads(stream.readline())
                    error = float(record['mse'])
                    rank = record.get('selection_rank', (True, error))
                    if len(rank) != 2 or not math.isfinite(float(rank[1])):
                        continue
                    rank = (bool(rank[0]), float(rank[1]))
                    # Long searches can journal tens of thousands of variants.
                    # Only a better-ranked record can replace the validated best.
                    if best is not None and rank >= best_rank:
                        continue
                    if validator is not None and not validator(record.get('svg', '')):
                        continue
                    if (isinstance(record.get('svg'),str) and math.isfinite(error) and error >= 0
                            and (best is None or rank < best_rank)):
                        best = dict(record, mse=error)
                        best_rank = rank
                except (ValueError, KeyError, TypeError):
                    continue
        return best


class PreviewPublisher:
    def __init__(self, source: Path, output: Path, *, description=''):
        import numpy as np
        from PIL import Image

        with Image.open(source) as image:
            self.target = np.asarray(image.convert('RGB'), dtype=np.float32)
        self.output = output
        self.manual_output = output.parent/'manual-preview.svg'
        self.manual_rank = (True, float('inf'))
        self.attempts = AttemptJournal(output.parent,persistent=True)
        import hashlib
        from src.imageConverterHistoryIndex import HistoryIndex
        self.history_source = os.environ.get('ICC_GUI_SOURCE_SHA256') or hashlib.sha256(source.read_bytes()).hexdigest()
        from src.iCCModules.imageCompositeConverterSearchPortfolio import settings
        two_input_only = (settings() or {}).get('two_input_only') or os.environ.get('ICC_TWO_INPUT_ONLY') == '1'
        self.history = HistoryIndex(Path(':memory:') if two_input_only else
                                   Path(os.environ.get('ICC_GUI_HISTORY_DATABASE') or output.parent/'history.sqlite'))
        if not two_input_only:
            self.history.import_journal(self.history_source, self.attempts.records, output.parent.name)
        # Compatibility migration for searches prepared before the shared index.
        if not two_input_only:
            self.history.import_journal(self.history_source, output.parent/'search-starts/history.jsonl', 'history')
        count = self.attempts.count
        self.unique_attempts = self.attempts.read(count).get('attempt_number', count) if count else 0
        self.best_error = float('inf')
        self.best_rank = (True, float('inf'))
        self.reference_topology = None
        self.reference_quality = None
        self.reference_independent = None
        best_quality = manual_quality = None
        from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_search_inventory
        try:
            self.assertions = description_assertions(description)
            self.assertion_error = False
        except ValueError:
            self.assertions, self.assertion_error = {}, True
        # Recovery is a new process. Recheck the previous phase's preview so
        # its first (usually poor) seed cannot reset the displayed incumbent.
        if not two_input_only and output.is_file():
            try:
                import cv2
                import fitz
                from src.iCCModules.imageCompositeConverterRendering import render_svg_to_numpy_inprocess
                from src.iCCModules.imageCompositeConverterCanvas import contain_svg
                h, w = self.target.shape[:2]
                previous = output.read_text(encoding='utf-8')
                validate_search_inventory(previous, self.assertions)
                from src.iCCModules.imageCompositeConverterDescriptionScene import validate_known_geometry
                validate_known_geometry(previous,self.assertions)
                bounded = contain_svg(previous, w, h)
                if bounded != previous:
                    temporary = output.with_suffix('.svg.tmp')
                    temporary.write_text(bounded, encoding='utf-8')
                    temporary.replace(output)
                raster = render_svg_to_numpy_inprocess(bounded, w, h,
                    fitz_module=fitz, np_module=np, cv2_module=cv2)
                if raster is not None and raster.shape == self.target.shape:
                    self.best_error = float(np.square(self.target-raster[:, :, ::-1].astype(np.float32)).mean())
                    self.best_rank = self.rank(bounded, raster[:, :, ::-1])
                    from src.iCCModules.imageCompositeConverterAdaptiveSearch import vector_candidate_quality
                    best_quality = vector_candidate_quality(self.target[:, :, ::-1], raster, bounded)
            except (OSError, ValueError, TypeError):
                pass
        if self.manual_output.is_file():
            try:
                import cv2
                import fitz
                from src.iCCModules.imageCompositeConverterRendering import render_svg_to_numpy_inprocess
                h, w = self.target.shape[:2]
                previous = self.manual_output.read_text(encoding='utf-8')
                validate_search_inventory(previous, self.assertions)
                from src.iCCModules.imageCompositeConverterDescriptionScene import validate_known_geometry
                validate_known_geometry(previous,self.assertions)
                raster = render_svg_to_numpy_inprocess(previous, w, h,
                    fitz_module=fitz, np_module=np, cv2_module=cv2)
                if raster is not None and raster.shape == self.target.shape:
                    self.manual_rank = self.rank(previous, raster[:, :, ::-1])
                    from src.iCCModules.imageCompositeConverterAdaptiveSearch import vector_candidate_quality
                    manual_quality = vector_candidate_quality(self.target[:, :, ::-1], raster, previous)
            except (OSError, ValueError, TypeError):
                pass
        # Seed the displayed and exportable incumbent before the first trial.
        # Each worker rechecks the actual uploaded SVG, including after a phase
        # restart. A weighted edge score cannot discard better reference pixels.
        reference = output.parent/'sample.svg'
        if not two_input_only and os.environ.get('ICC_GUI_USE_STARTS', '1') != '0' and reference.is_file() and not self.assertion_error:
            try:
                import cv2
                import fitz
                from src.imageConverterSample import prepare_sample
                from src.iCCModules.imageCompositeConverterCanvas import contain_svg
                from src.iCCModules.imageCompositeConverterRendering import render_svg_to_numpy_inprocess
                from src.iCCModules.imageCompositeConverterDescriptionLanguage import validate_svg_assertions
                from src.iCCModules.imageCompositeConverterAdaptiveSearch import vector_candidate_quality, vector_quality_improves
                h, w = self.target.shape[:2]
                svg = contain_svg(prepare_sample(reference.read_bytes(), w, h), w, h)
                # The explicitly supplied SVG is an appearance floor even
                # when the description inventory is incomplete. rank() retains
                # that diagnostic; this does not certify the template.
                from src.imageConverterTemplateTopology import TemplateTopology
                self.reference_topology = TemplateTopology(svg,w,h)
                # A supplied geometric draft remains the visual floor even
                # when its relations still need repair. rank() keeps the
                # description failure visible and prevents certification.
                raster = render_svg_to_numpy_inprocess(svg, w, h,
                    fitz_module=fitz, np_module=np, cv2_module=cv2)
                if raster is not None and raster.shape == self.target.shape:
                    pixels = raster[:, :, ::-1]
                    quality = vector_candidate_quality(self.target[:, :, ::-1], pixels[:, :, ::-1], svg)
                    self.reference_quality = quality
                    self.reference_independent = standards_quality(self.target, svg)
                    rank = self.rank(svg, pixels, quality=quality)
                    def better_existing(path, measured):
                        if measured is None or not vector_quality_improves(measured, quality):
                            return False
                        previous = path.read_text(encoding='utf-8')
                        if self.reference_topology.error(previous):
                            return False
                        try:
                            validate_svg_assertions(previous, self.assertions)
                        except ValueError:
                            return False
                        independent = standards_quality(self.target, previous)
                        return bool(independent and self.reference_independent and
                                    vector_quality_improves(independent, self.reference_independent))
                    if not better_existing(self.output, best_quality):
                        atomic_preview(self.output, svg)
                        self.best_rank = rank
                        self.best_error = float(np.square(self.target-pixels.astype(np.float32)).mean())
                    if not better_existing(self.manual_output, manual_quality):
                        atomic_preview(self.manual_output, svg)
                        self.manual_rank = rank
            except (OSError, ValueError, TypeError):
                pass

    def close(self):
        self.attempts.close()
        self.history.close()

    def _description_valid(self, svg):
        from src.iCCModules.imageCompositeConverterDescriptionLanguage import validate_svg_assertions
        try:
            key = (svg, json.dumps(self.assertions, sort_keys=True, ensure_ascii=False))
        except (TypeError, ValueError):
            key = None
        previous = getattr(self, '_description_validation', None)
        if key is not None and previous is not None and previous[0] == key:
            return previous[1]
        try:
            validate_svg_assertions(svg, self.assertions)
        except ValueError:
            valid = False
        else:
            valid = True
        self._description_validation = (key, valid) if key is not None else None
        return valid

    def rank(self, svg, pixels, *, quality=None):
        from src.iCCModules.imageCompositeConverterAdaptiveSearch import vector_candidate_quality, vector_quality_score
        if quality is None:
            quality = vector_candidate_quality(self.target[:, :, ::-1], pixels[:, :, ::-1], svg)
        qualified = quality['passed'] and not self.assertion_error and self._description_valid(svg)
        return (not qualified, vector_quality_score(quality))

    def consider(self, svg, rendered, *, bgr=True):
        import numpy as np
        from src.iCCModules.imageCompositeConverterStorage import check_runtime_capacity
        check_runtime_capacity()

        if rendered is None or rendered.shape != self.target.shape:
            return
        pixels = rendered[:, :, ::-1] if bgr else rendered
        error = float(np.square(self.target-pixels.astype(np.float32)).mean())
        if not np.isfinite(error):
            return
        root = ET.fromstring(svg)
        if root.tag.rsplit('}', 1)[-1] != 'svg' or any(
                node.tag.rsplit('}', 1)[-1] in {'image', 'foreignObject', 'script'}
                for node in root.iter()):
            return
        from src.iCCModules.imageCompositeConverterDescriptionLanguage import validate_search_inventory
        try:
            validate_search_inventory(svg, self.assertions)
        except ValueError:
            return
        from src.iCCModules.imageCompositeConverterCanvas import contain_svg, within_canvas
        original = svg
        svg = contain_svg(svg, self.target.shape[1], self.target.shape[0])
        if not within_canvas(original, self.target.shape[1], self.target.shape[0]):
            import cv2
            import fitz
            from src.iCCModules.imageCompositeConverterRendering import render_svg_to_numpy_inprocess
            bounded_pixels = render_svg_to_numpy_inprocess(svg, self.target.shape[1], self.target.shape[0],
                fitz_module=fitz, np_module=np, cv2_module=cv2)
            if bounded_pixels is None:
                return
            pixels = cv2.cvtColor(bounded_pixels, cv2.COLOR_BGR2RGB)
            error = float(np.square(self.target-pixels.astype(np.float32)).mean())
        # Keep every rendered native attempt, including worse/duplicate/blank
        # search seeds. Best-result selection below remains independent.
        from src.iCCModules.imageCompositeConverterAdaptiveSearch import vector_candidate_quality, vector_quality_improves
        # Match the native BGR measurement domain without changing RGB history.
        quality = vector_candidate_quality(self.target[:, :, ::-1], pixels[:, :, ::-1], svg)
        rank = self.rank(svg, pixels, quality=quality)
        from src.iCCModules.imageCompositeConverterAdaptiveSearch import candidate_identity,raster_identity
        vector_id, raster_id = candidate_identity(svg),raster_identity(pixels)
        previous = self.history.find(self.history_source, vector_id, raster_id)
        identity = dict(candidate_sha256=vector_id,raster_sha256=raster_id,
                        duplicate=previous is not None)
        self.unique_attempts += int(previous is None)
        identity.update(attempt_number=self.unique_attempts,new_attempt=previous is None)
        if previous is not None:
            identity['duplicate_of'] = previous
        record = self.attempts.append(svg, error, selection_rank=rank, identity=identity)
        if record is not None:
            self.history.add(self.history_source, self.output.parent.name, self.attempts.count,
                             record, journal=self.attempts.records)
        # All trials still inform history, even when they cannot replace the
        # supplied solution in the preview or the manual export.
        try:
            from src.iCCModules.imageCompositeConverterDescriptionScene import validate_known_geometry
            validate_known_geometry(svg,self.assertions)
        except ValueError:
            return
        if self.reference_topology is not None and self.reference_topology.error(svg):
            return
        if self.reference_quality is not None and not vector_quality_improves(quality, self.reference_quality):
            return
        if self.reference_quality is not None and (rank < self.manual_rank or rank < self.best_rank):
            independent = standards_quality(self.target, svg)
            if not (independent and self.reference_independent and
                    vector_quality_improves(independent, self.reference_independent)):
                return
        # Missing details may remain manual drafts. Additional objects never
        # enter the attempt stream or the manual preview.
        if rank < self.manual_rank and not (self.target.min() < 220 and pixels.min() >= 245):
            self.manual_output.parent.mkdir(parents=True, exist_ok=True)
            atomic_preview(self.manual_output, svg)
            self.manual_rank = rank
        # Only the full described inventory may become an automatic result.
        if self.assertion_error or not self._description_valid(svg):
            return
        if self.target.min() < 220 and pixels.min() >= 245:
            return
        if rank >= self.best_rank:
            return
        self.output.parent.mkdir(parents=True, exist_ok=True)
        atomic_preview(self.output, svg)
        self.best_error = error
        self.best_rank = rank


def publish_preview(svg, rendered, *, bgr=True):
    """Best-effort observer; unavailable previews must never fail a conversion."""
    global _publisher, _configuration
    source = os.environ.get('ICC_GUI_PREVIEW_SOURCE')
    output = os.environ.get('ICC_GUI_PREVIEW_OUTPUT')
    if not source or not output:
        return
    try:
        description_file = os.environ.get('ICC_GUI_PREVIEW_DESCRIPTION_FILE')
        configuration = (source, output, description_file)
        if configuration != _configuration:
            if _publisher is not None:
                _publisher.close()
            description = Path(description_file).read_text(encoding='utf-8') if description_file else ''
            _publisher = PreviewPublisher(Path(source), Path(output), description=description)
            _configuration = configuration
        _publisher.consider(svg, rendered, bgr=bgr)
    except (OSError, ValueError, TypeError, ET.ParseError, sqlite3.Error):
        pass
