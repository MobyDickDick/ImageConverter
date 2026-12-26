"""Source-bound template snapshots and a mandatory mean-error delivery guard."""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from functools import lru_cache
import hashlib
import json
import math
import os
from pathlib import Path


class TemplateGuardError(ValueError):
    pass


_active = ContextVar('template_error_guard', default=None)


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def discover_templates(source, *, name=None, directories=()):
    source = Path(source)
    stem = Path(name or source.name).stem
    roots = [source.parent/'samples', *map(Path, directories)]
    roots.extend(Path(raw) for raw in os.environ.get('IMAGE_CONVERTER_SAMPLE_SVG_DIRS', '').split(os.pathsep) if raw.strip())
    repository = Path(__file__).resolve().parents[1]
    if source.parent.resolve() == (repository/'artifacts/images_to_convert').resolve():
        roots.append(repository/'artifacts/samples')
    return [path for root in dict.fromkeys(roots) if (path := root/(stem+'.svg')).is_file()]


def load_guard(source, manifest):
    """Missing, changed or foreign evidence blocks delivery; it never disables it."""
    try:
        manifest = Path(manifest)
        payload = json.loads(manifest.read_text(encoding='utf-8'))
        if payload['version'] != 1 or payload['source_sha256'] != _digest(Path(source).read_bytes()):
            raise ValueError('Das Vergleichsoriginal stimmt nicht mit der gesicherten Vorlage überein.')
        source_snapshot = manifest.parent/(payload['source_sha256']+'.source')
        if _digest(source_snapshot.read_bytes()) != payload['source_sha256']:
            raise ValueError('Das gesicherte Vergleichsoriginal wurde verändert.')
        references = []
        for row in payload['templates']:
            digest = row['sha256']
            if len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
                raise ValueError('Ungültiger Vorlagenfingerabdruck.')
            path = manifest.parent/(digest+'.svg')
            data = path.read_bytes()
            if _digest(data) != digest:
                raise ValueError('Die gesicherte Vorlage wurde verändert.')
            references.append((path, data.decode('utf-8-sig')))
        return payload, references
    except (OSError, ValueError, KeyError, TypeError, UnicodeError) as exc:
        raise TemplateGuardError('Vorlagenvergleich blockiert: '+str(exc)) from exc


def capture_guard(source, paths, directory, *, inherited=()):
    """Snapshot existing evidence before search, repair, renaming or isolation."""
    source = Path(source)
    initial_source_bytes = source.read_bytes()
    directory = Path(directory)
    manifest = directory/'manifest.json'
    references = []
    for previous in dict.fromkeys([*inherited, *([manifest] if manifest.exists() else [])]):
        _, saved = load_guard(source, previous)
        references.extend(path for path, _ in saved)
    directory.mkdir(parents=True, exist_ok=True)
    rows = {}
    for path in dict.fromkeys([*references, *map(Path, paths)]):
        try:
            data = path.read_bytes()
        except OSError as exc:
            raise TemplateGuardError('Ausgewählte Vorlage fehlt: '+str(path)) from exc
        digest = _digest(data)
        snapshot = directory/(digest+'.svg')
        if snapshot.exists() and snapshot.read_bytes() != data:
            raise TemplateGuardError('Gesicherte Vorlage wurde verändert: '+str(snapshot))
        if not snapshot.exists():
            snapshot.write_bytes(data)
        rows[digest] = dict(sha256=digest, origin=str(path.resolve()))
    source_bytes = source.read_bytes()
    if source_bytes != initial_source_bytes:
        raise TemplateGuardError('Das Original wurde während der Vorlagensicherung verändert.')
    source_snapshot = directory/(_digest(source_bytes)+'.source')
    if not source_snapshot.exists():
        source_snapshot.write_bytes(source_bytes)
    if source_snapshot.read_bytes() != source_bytes:
        raise TemplateGuardError('Die gesicherte Originaldatei wurde verändert.')
    payload = dict(version=1, source=str(source.resolve()), source_snapshot=source_snapshot.name, source_sha256=_digest(source_bytes),
                   templates=list(rows.values()))
    temporary = manifest.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(payload, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    temporary.replace(manifest)
    return manifest


@lru_cache(maxsize=256)
def _measure(source_bytes, svg):
    """Use fixed full-image pixel metrics, independent of search/model scores."""
    import io
    import numpy as np
    from PIL import Image
    from src.imageConverterSample import prepare_sample
    from src.imageConverterPreview import standards_quality
    from src.iCCModules.imageCompositeConverterRendering import render_svg_to_numpy_inprocess
    import cv2
    import fitz
    with Image.open(io.BytesIO(source_bytes)) as image:
        target = np.asarray(image.convert('RGB'))
    h, w = target.shape[:2]
    prepared = prepare_sample(svg.encode('utf-8'), w, h)
    pixels = render_svg_to_numpy_inprocess(prepared, w, h, fitz_module=fitz,
        np_module=np, cv2_module=cv2, constrain_canvas=True, prefer_standards=True)
    if pixels is None or pixels.shape != target.shape:
        raise TemplateGuardError('Die Vorlage konnte nicht vollständig gerendert werden.')
    primary = float(np.mean((target.astype(float)-pixels[:, :, ::-1].astype(float))**2)/255**2)
    independent = standards_quality(target, prepared)
    secondary = float(independent['normalized_mse']) if independent else float('nan')
    if not all(math.isfinite(value) for value in (primary, secondary)):
        raise TemplateGuardError('Der mittlere Vorlagenfehler konnte nicht nachgewiesen werden.')
    return primary, secondary


def _quality(source_bytes, svg):
    active = _active.get()
    measure = active[2].get('measure') if active else None
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import delivery_measurement
    with delivery_measurement():
        values = measure(svg) if measure else _measure(source_bytes, svg)
    if not all(math.isfinite(float(value)) for value in values):
        raise TemplateGuardError('Der mittlere Bildfehler ist nicht messbar.')
    return values


def select_svg(source, svg, manifest):
    _, references = load_guard(source, manifest)
    if not references:
        return svg, None
    if all(text == svg for _, text in references):
        return svg, None
    source_bytes = Path(source).read_bytes()
    try:
        scored = [(_quality(source_bytes, text), path, text) for path, text in references]
        score, path, original = min(scored, key=lambda item:item[0])
    except (OSError, ValueError, TypeError, RuntimeError, SyntaxError) as exc:
        raise TemplateGuardError('Vorlagenvergleich nicht möglich: '+str(exc)) from exc
    if svg == original:
        return svg, None
    try:
        measured = _quality(source_bytes, svg)
        if measured[0] <= score[0] and measured[1] <= score[1]:
            return svg, None
    except (OSError, ValueError, TypeError, RuntimeError, SyntaxError):
        pass
    return original, path


def select_file(source, candidate, manifest):
    try:
        text = Path(candidate).read_text(encoding='utf-8-sig') if candidate else ''
    except OSError:
        text = ''
    _, retained = select_svg(source, text, manifest)
    return retained or candidate


def enforce_file(source, candidate, manifest):
    candidate = Path(candidate)
    try:
        selected = select_file(source, candidate, manifest)
    except TemplateGuardError:
        if candidate.is_file():
            blocked = candidate.with_name(candidate.name+'.blocked-'+_digest(candidate.read_bytes())[:12])
            candidate.replace(blocked)
        raise
    if selected and Path(selected) != candidate:
        temporary = candidate.with_suffix(candidate.suffix+'.guard.tmp')
        temporary.write_bytes(Path(selected).read_bytes())
        temporary.replace(candidate)
        return True
    return False


def guard_directory(source, output_directory):
    return Path(output_directory)/'.template-guards'/_digest(Path(source).read_bytes())


@contextmanager
def template_guard(source, output_directory, *, templates=(), measure=None):
    source = Path(source)
    inherited = [os.environ['ICC_TEMPLATE_GUARD_MANIFEST']] if os.environ.get('ICC_TEMPLATE_GUARD_MANIFEST') else []
    previous = _active.get()
    if previous:
        inherited.append(previous[1])
        measure = measure or previous[2].get('measure')
    manifest = capture_guard(source, [*([] if inherited else discover_templates(source)), *templates],
                             guard_directory(source, output_directory), inherited=inherited)
    token = _active.set((source, manifest, {'measure':measure}))
    try:
        yield manifest
    finally:
        _active.reset(token)


def protect_svg(svg, *, output=None):
    active = _active.get()
    if active is None and os.environ.get('ICC_TEMPLATE_GUARD_MANIFEST'):
        manifest = Path(os.environ['ICC_TEMPLATE_GUARD_MANIFEST'])
        try:
            payload = json.loads(manifest.read_text(encoding='utf-8'))
            source = manifest.parent/(payload['source_sha256']+'.source')
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise TemplateGuardError('Die verpflichtende Vorlagenbindung fehlt.') from exc
        active = source, manifest, {}
    if active is None:
        return svg
    selected, retained = select_svg(active[0], svg, active[1])
    if output is not None:
        active[2][str(Path(output).resolve())] = retained is not None
    return selected


def guarded_report(report, output):
    active = _active.get()
    if active and active[2].get(str(Path(output).resolve())):
        report = dict(report, passed=False, improved=False, model_confirmed=False,
                      stop_reason='template_error_floor_retained',
                      message='Die gesicherte Vorlage bleibt erhalten; das neue Ergebnis hat keinen nachgewiesenen geringeren mittleren Bildfehler.')
        report.pop('final_quality', None)
    return report


def enforce_batch_outputs(result_map, folder_path, svg_out_dir, reports_out_dir=None):
    """Recheck outputs after transfers, harmonization, snapshot restore and reporting."""
    svg_dir = Path(svg_out_dir)
    changed_count = 0
    for filename, row in result_map.items():
        manifest = row.get('template_guard_manifest')
        source = Path(folder_path)/filename
        if manifest:
            try:
                payload = json.loads(Path(manifest).read_text(encoding='utf-8'))
                digest = payload['source_sha256']
                if len(digest) != 64 or any(c not in '0123456789abcdef' for c in digest):
                    raise ValueError('Ungültige Originalbindung.')
                source = Path(manifest).parent/(digest+'.source')
            except (OSError, ValueError, KeyError, TypeError) as exc:
                raise TemplateGuardError('Verpflichtender Vorlagenvergleich fehlt: '+str(exc)) from exc
        elif source.is_file():
            existing = svg_dir/(Path(filename).stem+'.svg')
            manifest = capture_guard(source, [*discover_templates(source), *([existing] if existing.is_file() else [])],
                                     guard_directory(source, svg_dir))
            row['template_guard_manifest'] = str(manifest.resolve())
        else:
            if (svg_dir/(Path(filename).stem+'.svg')).is_file():
                raise TemplateGuardError('Vergleichsoriginal und Vorlagenbindung fehlen: '+str(filename))
            continue
        load_guard(source, manifest)
        stems = {Path(filename).stem, str(row.get('variant') or Path(filename).stem)}
        directories = [svg_dir, svg_dir.parent/'converted_svg_failed']
        if reports_out_dir:
            directories.extend([Path(reports_out_dir)/'conversion_bestlist_snapshots',
                                Path(reports_out_dir)/'successful_conversions_bestlist'])
        for directory in directories:
            for stem in stems:
                for name in (stem+'.svg', 'Failed_'+stem+'.svg', stem+'_failed.svg'):
                    output = directory/name
                    if output.is_file() and enforce_file(source, output, manifest):
                        changed_count += 1
                        from src.iCCModules.imageCompositeConverterAdaptiveSearch import delivery_measurement
                        with delivery_measurement():
                            score = _measure(source.read_bytes(), output.read_text(encoding='utf-8'))
                        measured = dict(status='draft', search_satisfactory=False,
                                        retained_template_error_floor=True,
                                        normalized_mse=score[0], mean_delta2=score[0]*3*255**2,
                                        std_delta2=float('inf'), best_error=float('inf'),
                                        error_per_pixel=float('inf'),
                                        svg_sha256=_digest(output.read_bytes()))
                        if directory in (svg_dir, svg_dir.parent/'converted_svg_failed'):
                            row.update(measured)
                        elif directory.name == 'conversion_bestlist_snapshots':
                            record = output.with_suffix('.json')
                            payload = json.loads(record.read_text(encoding='utf-8')) if record.is_file() else {}
                            payload.update(measured, template_guard_manifest=str(Path(manifest).resolve()))
                            record.write_text(json.dumps(payload, indent=2)+'\n', encoding='utf-8')
                        diff = svg_dir.parent/'diff_images'/(stem+'_diff.png')
                        if diff.is_file():
                            diff.unlink()
    return changed_count
