"""Refine an explicitly uploaded SVG against its source raster, in a bounded worker."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import re
import time
import xml.etree.ElementTree as ET
from src.iCCModules.imageCompositeConverterAdaptiveSearch import tracked_renderer

SVG_NS = "http://www.w3.org/2000/svg"
MAX_SAMPLE_BYTES = 2 * 1024 * 1024
NUMBER = re.compile(r"[-+]?(?:\d*\.\d+|\d+\.?\d*)(?:[eE][-+]?\d+)?")
TAGS = {"svg", "g", "defs", "circle", "ellipse", "rect", "path", "line", "polyline", "polygon",
        "text", "tspan", "linearGradient", "radialGradient", "stop", "clipPath", "mask", "pattern",
        "title", "desc", "metadata", "style"}
SCALARS = {"x", "y", "cx", "cy", "x1", "y1", "x2", "y2", "r", "rx", "ry", "width", "height",
           "stroke-width", "font-size", "opacity", "fill-opacity", "stroke-opacity", "stop-opacity"}
POSITIVE = {"r", "rx", "ry", "width", "height", "stroke-width", "font-size"}
EDITOR_NAMESPACES = {"http://www.inkscape.org/namespaces/inkscape",
                     "http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd"}


def prepare_sample(data: bytes, width: int, height: int) -> str:
    """Accept standalone vector SVGs, never active content or external resources."""
    if not data or len(data) > MAX_SAMPLE_BYTES:
        raise ValueError("Die Sample-Datei darf maximal 2 MB gross sein.")
    text = data.decode("utf-8-sig")
    if re.search(r"<!\s*(?:DOCTYPE|ENTITY)|<\?xml-stylesheet", text, re.I):
        raise ValueError("Bitte ein eigenständiges SVG ohne externe Ressourcen hochladen.")
    root = ET.fromstring(text)
    from src.iCCModules.imageCompositeConverterVectorPolicy import pixel_copy_reason
    if pixel_copy_reason(root):
        raise ValueError('Pixelkopien und eingebettete Rasterbilder sind keine geometrische SVG-Vorlage.')
    if root.tag not in {"svg", f"{{{SVG_NS}}}svg"}:
        raise ValueError("Die Sample-Datei muss ein SVG sein.")
    elements = list(root.iter())
    if len(elements) > 1500:
        raise ValueError("Das Sample enthält zu viele Elemente (maximal 1500).")
    stack = [(root, 0)]
    while stack:
        element, depth = stack.pop()
        if depth > 64:
            raise ValueError("Das Sample enthält zu tief verschachtelte Gruppen.")
        stack.extend((child, depth + 1) for child in element)
    # Editor views, guides and RDF metadata are not rendered SVG geometry.
    # Discard them, while retaining the strict validation of all visual nodes.
    for parent in list(root.iter()):
        for child in list(parent):
            namespace = child.tag[1:].split('}', 1)[0] if child.tag.startswith('{') else ''
            if namespace in EDITOR_NAMESPACES or child.tag.rsplit('}', 1)[-1] == 'metadata':
                parent.remove(child)
    elements = list(root.iter())
    by_id = {}
    for element in elements:
        if element.get('id'):
            by_id.setdefault(element.get('id'), []).append(element)
    gradient_links = {}
    for element in elements:
        tag = element.tag.rsplit("}", 1)[-1]
        if tag not in TAGS or (element.tag.startswith("{") and not element.tag.startswith("{" + SVG_NS + "}")):
            raise ValueError(f"Das Sample enthält ein nicht unterstütztes Element: {tag}.")
        for key, value in element.attrib.items():
            attribute = key.rsplit("}", 1)[-1].lower()
            if attribute.startswith("on") or attribute == "src":
                raise ValueError("Das Sample muss ausschliesslich eigenständige SVG-Formen enthalten.")
            if attribute == 'href':
                targets = by_id.get(value[1:], []) if re.fullmatch(r'#[^\s#]+', value) else []
                if (key not in {'href', '{http://www.w3.org/1999/xlink}href'}
                        or tag not in {'linearGradient', 'radialGradient'}
                        or len(targets) != 1 or targets[0].tag != element.tag):
                    raise ValueError('Das Sample darf nur lokale Verweise auf eindeutige Farbverläufe desselben Typs enthalten.')
                target = targets[0]
                if element in gradient_links and gradient_links[element] is not target:
                    raise ValueError('Das Sample enthält widersprüchliche Farbverlaufsverweise.')
                gradient_links[element] = target
            if len(value) > 250000:
                raise ValueError("Das Sample enthält einen zu komplexen Pfad.")
        content = " ".join(element.attrib.values()) + " " + (element.text or "")
        if re.search(r"@import|javascript\s*:|expression\s*\(", content, re.I):
            raise ValueError("Aktive Inhalte sind in einer Sample-Datei nicht erlaubt.")
        for resource in re.findall(r"url\s*\((.*?)\)", content, re.I):
            if not resource.strip(" \t\r\n\"'").startswith("#"):
                raise ValueError("Das Sample darf keine externen Ressourcen laden.")
        for key in list(element.attrib):
            if key.startswith('{') and key[1:].split('}', 1)[0] in EDITOR_NAMESPACES:
                del element.attrib[key]
    # Fragment links reuse paint within this document. Check chains without
    # recursion: XML nesting limits do not bound gradient inheritance depth.
    for element in gradient_links:
        visiting = set()
        while element in gradient_links:
            if element in visiting:
                raise ValueError('Das Sample enthält einen zyklischen Farbverlaufsverweis.')
            if len(visiting) >= 64:
                raise ValueError('Das Sample enthält eine zu lange Farbverlaufskette (maximal 64 Verweise).')
            visiting.add(element)
            element = gradient_links[element]
    from src.iCCModules.imageCompositeConverterSvgStyles import inline_simple_svg_styles
    root = ET.fromstring(inline_simple_svg_styles(ET.tostring(root, encoding="unicode")))
    if not root.get("viewBox"):
        original_w = NUMBER.match(root.get("width", ""))
        original_h = NUMBER.match(root.get("height", ""))
        w = float(original_w[0]) if original_w else width
        h = float(original_h[0]) if original_h else height
        root.set("viewBox", f"0 0 {w:g} {h:g}")
    values = NUMBER.findall(root.get("viewBox", ""))
    if len(values) != 4 or not all(math.isfinite(float(v)) for v in values) or min(map(float, values[2:])) <= 0:
        raise ValueError("Das Sample hat keine gültige SVG-Zeichenfläche.")
    root.set("width", str(width))
    root.set("height", str(height))
    ET.register_namespace("", SVG_NS)
    return ET.tostring(root, encoding="unicode")


def repair_sample_contract(svg, description, width, height):
    """Repair an importable native sample before it becomes a topology baseline."""
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions
    from src.iCCModules.imageCompositeConverterDescriptionScene import validate_known_geometry
    assertions = description_assertions(description)
    try:
        validate_known_geometry(svg, assertions, complete_inventory=True)
        return svg
    except ValueError as original:
        scene = assertions.get('description_scene',{})
        pose_fields = {'orientation','tip_direction','side'}
        if any(pose_fields & obj.keys() for obj in scene.get('objects',[])):
            # Absolute directions can be repaired by the assembly pose search.
            # Keep its original geometry when all pose-invariant obligations
            # already hold; full assertions still gate every aligned result.
            pose_scene = dict(scene,objects=[{k:v for k,v in obj.items() if k not in pose_fields}
                                            for obj in scene['objects']])
            try:
                validate_known_geometry(svg,dict(assertions,description_scene=pose_scene),complete_inventory=True)
            except ValueError:
                pass
            else:
                return svg
        from src.imageConverterDraftSearch import declared_program
        from src.iCCModules.imageCompositeConverterSceneProgram import sample_parameters, program_svg, STRIDE
        program = declared_program(description)
        values = sample_parameters(program, svg, width, height, project=True) if program else None
        if values is None:
            raise original
        from src.iCCModules.imageCompositeConverterCanvas import contain_svg
        repaired = contain_svg(program_svg(program, values.reshape(-1,STRIDE), width, height), width, height)
        validate_known_geometry(repaired, assertions, complete_inventory=True)
        return repaired


def parameters(root):
    """Editable paint/geometry values; paths with arc flags remain intact."""
    from PIL import ImageColor
    result = []
    for node in root.iter():
        if node is root:
            continue
        for attribute, value in list(node.attrib.items()):
            if attribute in SCALARS and re.fullmatch(NUMBER.pattern + r"(?:px|%)?", value.strip()):
                result.append((node, attribute, "scalar", 0))
            elif attribute == "points" or (attribute == "d" and not re.search("[Aa]", value)):
                for index, number in enumerate(NUMBER.findall(value)):
                    if math.isfinite(float(number)):
                        result.append((node, attribute, "list", index))
            elif attribute in {"fill", "stroke", "stop-color"}:
                try:
                    rgb = ImageColor.getrgb(value)
                    if len(rgb) == 3:
                        node.set(attribute, "#%02x%02x%02x" % rgb)
                        result.extend((node, attribute, "color", channel) for channel in range(3))
                except ValueError:
                    pass
        if len(result) > 3000:
            raise ValueError("Das Sample enthält zu viele veränderbare Parameter (maximal 3000).")
    return result


def adjusted(value, kind, index, delta, attribute):
    if kind == "color":
        rgb = [int(value[i:i + 2], 16) for i in (1, 3, 5)]
        rgb[index] = max(0, min(255, round(rgb[index] + delta)))
        return "#%02x%02x%02x" % tuple(rgb)
    matches = list(NUMBER.finditer(value))
    match = matches[index]
    number = float(match[0]) + delta
    if attribute in POSITIVE:
        number = max(0.01, number)
    elif attribute.endswith("opacity"):
        number = max(0, min(1, number))
    if not math.isfinite(number):
        return value
    return value[:match.start()] + f"{number:.5f}".rstrip("0").rstrip(".") + value[match.end():]


@tracked_renderer
def render_svg(svg, width, height):
    import fitz
    import numpy as np
    import cv2
    from src.iCCModules.imageCompositeConverterRendering import render_svg_to_numpy_inprocess
    # Use the same private gradient adapters as the converter: this PyMuPDF
    # build otherwise paints native SVG gradients black during GUI validation.
    image = render_svg_to_numpy_inprocess(svg, width, height,
        fitz_module=fitz, np_module=np, cv2_module=cv2, constrain_canvas=True, prefer_standards=True)
    if image is None:
        raise ValueError("Das SVG konnte nicht gerendert werden.")
    if image.shape[:2] != (height, width):
        image = cv2.resize(image, (width, height), interpolation=cv2.INTER_AREA)
    from src.imageConverterPreview import publish_preview
    publish_preview(svg, image)
    # The converter works in BGR; uploaded samples and Pillow sources use RGB.
    return cv2.cvtColor(image, cv2.COLOR_BGR2RGB)


def _refit_shared_models(source,output,description,*,seed,hard_deadline,initial_mse,initial_quality,template_error,started):
    """Reuse the ordinary model portfolio and the current image's allowance."""
    import numpy as np
    from PIL import Image
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import current_search
    from src.iCCModules.imageCompositeConverterNonCompositeRuntime import scene_reconstruction_fitters
    from src.iCCModules.imageCompositeConverterModelSelection import ModelSelection
    from src.imageConverterRecovery import atomic_svg
    from src.imageConverterCatalog import atomic_json
    session=current_search()
    if session is None or session.reason() or time.monotonic()>=hard_deadline:
        return None
    with Image.open(source) as image:
        target=np.asarray(image.convert('RGB'))
    bgr=target[:,:,::-1].copy();h,w=target.shape[:2]
    chooser=ModelSelection(target,description,render_svg)
    def render_bgr(svg,width,height):
        pixels=render_svg(svg,width,height)
        return None if pixels is None else pixels[:,:,::-1].copy()
    for fitter,name in scene_reconstruction_fitters():
        if session.reason() or time.monotonic()>=hard_deadline:
            break
        def propose():
            return fitter(w,h,description=description,image=bgr,render_fn=render_bgr,
                          error_fn=lambda a,b:float(np.square(a.astype(float)-b.astype(float)).mean()))
        outcome=chooser.attempt(name,propose)
        if outcome.state!='passed':
            continue
        candidate=outcome.candidate;quality=candidate['selection_quality']
        atomic_svg(output,candidate['svg'])
        report=dict(result=True,passed=True,restarted_from_description=True,template_rejection=template_error,
            description_error='',description_fit_method='shared_model_portfolio',selected_model=name,
            search_seed=str(seed),initial_mse=initial_mse,initial_quality=initial_quality,
            final_mse=quality['normalized_mse'],final_quality=quality,
            # Resolving the recorded template rejection is an improvement,
            # including when its baseline raster could not be measured.
            improved=bool(template_error or (initial_mse is not None
                          and quality['normalized_mse']<initial_mse-1e-10)),
            evaluations=session.renderings,accepted=1,alignment=None,continuation=session.report(),
            stop_reason='description_fit_complete',elapsed=round(time.monotonic()-started,2))
        atomic_json(output.with_suffix('.json'),report)
        return report
    return None


def refit_description(source, output, description, *, seed, hard_deadline, initial_mse,
                      initial_quality, template_error, started):
    """Discard an incompatible template and run the ordinary first-stage CLI.

    This is description-based construction, never the removed raster recovery.
    The caller's deadline includes process startup and all fitting work.
    """
    local=_refit_shared_models(source,output,description,seed=seed,hard_deadline=hard_deadline,
        initial_mse=initial_mse,initial_quality=initial_quality,template_error=template_error,started=started)
    if local is not None:
        return local
    import csv
    import os
    import shutil
    import subprocess
    import sys
    import tempfile
    import numpy as np
    from PIL import Image
    from src.imageConverterCatalog import atomic_json
    from src.imageConverterRecovery import atomic_svg
    from src.imageConverterGui import catalog_descriptions, search_summary
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import pixel_quality
    from src.iCCModules.imageCompositeConverterCanvas import contain_svg

    output.parent.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='description-fit-', dir=output.parent))
    inputs = folder/'input'
    inputs.mkdir()
    shutil.copyfile(source, inputs/'UPLOAD.png')
    table = folder/'description.csv'
    from src.imageConverterGui import write_description_table
    write_description_table(table, description, catalog_descriptions())
    remaining = max(0., hard_deadline-time.monotonic())
    report = dict(passed=False, result=False, improved=False, evaluations=0, accepted=0,
        continuation=None, alignment=None, search_seed=str(seed),
        initial_mse=initial_mse, initial_quality=initial_quality,
        template_rejection=template_error, restarted_from_description=True,
        description_fit_directory=str(folder), stop_reason='description_fit_failed',
        description_error=template_error, message='Die Vorlage passt nicht zur Beschreibung. '
        'Auch die neue Konvertierung aus der Beschreibung hat noch kein passendes SVG ergeben.')
    print('Vorlage verworfen: '+template_error+'. Starte neue Konvertierung aus der Bildbeschreibung.', flush=True)
    import hashlib
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import current_search
    session = current_search()
    # The semantic CLI accepts at most 10000 renders. Narrow the shared
    # allowance before handing it over; counters and elapsed time survive.
    session.render_budget = min(session.render_budget,10000)
    if session.renderings >= session.render_budget:
        report['stop_reason'] = 'render_limit'
        atomic_json(output.with_suffix('.json'),report)
        return report
    state = session.handoff(deadline=hard_deadline)
    state['source_sha256'] = hashlib.sha256(source.read_bytes()).hexdigest()
    handoff_path = folder/'search-context.json'
    atomic_json(handoff_path, state)
    command = [sys.executable, '-u', '-m', 'src.imageCompositeConverter', str(inputs.resolve()),
        '--descriptions-path', str(table.resolve()), '--output-dir', str((folder/'output').resolve()),
        '--start', 'UPLOAD', '--end', 'UPLOAD', '--execution-mode', 'semantic-only',
        '--no-isolate-conversion', '--search-seconds', str(max(.01, remaining)),
        '--search-max-seconds', str(max(.01, remaining)), '--search-min-seconds', '0',
        '--search-seed', str(seed), '--fail-on-batch-failures',
        '--search-budget', str(min(10000,max(32,session.render_budget))), '--search-context', str(handoff_path.resolve()),
        '--log-file', str((folder/'converter.log').resolve())]
    environment = dict(os.environ, PYTHONIOENCODING='utf-8', ICC_MAX_QUALITY_PASSES='0',
        IMAGE_CONVERTER_ISOLATE_SVG_RENDER='0', IMAGE_CONVERTER_REUSE_RENDER_WORKER='0',
        ICC_GUI_PREVIEW_PHASE='Beschreibungskonvertierung')
    options = {'creationflags': subprocess.CREATE_NO_WINDOW} if os.name == 'nt' else {'start_new_session': True}
    if remaining > .1:
        try:
            with (folder/'console.log').open('wb') as log:
                completed = subprocess.run(command, cwd=Path(__file__).resolve().parents[1], env=environment,
                    stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                    timeout=remaining, **options)
            report['description_fit_returncode'] = completed.returncode
        except subprocess.TimeoutExpired:
            report['stop_reason'] = 'time_limit'
    else:
        report['stop_reason'] = 'time_limit'
    summary = search_summary(folder/'output')
    completed_context = Path(str(handoff_path)+'.completed.json')
    if completed_context.is_file():
        from src.iCCModules.imageCompositeConverterAdaptiveSearch import ImageSearch
        returned = ImageSearch.from_handoff(json.loads(completed_context.read_text(encoding='utf-8')))
        for name in ('renderings', 'render_failures', 'render_cache_hits', 'render_sequence_sha256',
                     'render_memo', 'render_memo_bytes', 'candidates'):
            setattr(session, name, getattr(returned, name))
    if summary:
        report['description_search_summary'] = summary
        report['evaluations'] = summary['candidate_evaluations']
        # The child journal includes the inherited prefix, not another budget.
        session.renderings = summary.get('renderings', session.renderings)
        session.render_cache_hits = summary.get('render_cache_hits', session.render_cache_hits)
        session.render_sequence_sha256 = summary.get('render_sequence_sha256', session.render_sequence_sha256)
    assertions = description_assertions(description)
    with Image.open(source) as image:
        target = np.asarray(image.convert('RGB'))
    h, w = target.shape[:2]
    candidates = []
    paths = [path for name in ('converted_svgs', 'converted_svg_failed')
             for path in (folder/'output'/name).glob('*.svg')]
    for path in paths:
        try:
            svg = contain_svg(path.read_text(encoding='utf-8'), w, h)
            validate_svg_assertions(svg, assertions)
            # Reuse the exact child render, including when its final proposal
            # spent the remaining budget. The CLI cache uses BGR pixels.
            from src.iCCModules.imageCompositeConverterAdaptiveSearch import candidate_identity, raster_identity
            renderer = 'src.imageCompositeConverter.Action.renderSvgToNumpy'
            bgr_target = target[:, :, ::-1].copy()
            key = (raster_identity(bgr_target), renderer, w, h, candidate_identity(svg))
            if key in session.render_memo:
                import cv2
                bgr, _ = session.render_candidate(bgr_target, svg, lambda *a: None, w, h, renderer=renderer)
                pixels = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB) if bgr is not None else None
            else:
                pixels = render_svg(svg, w, h)
            if pixels is None:
                continue
            quality = pixel_quality(target, pixels)
            error = float(np.square(target.astype(float)-pixels.astype(float)).mean()/255**2)
            passed = bool(quality['passed'] and report.get('description_fit_returncode') == 0
                          and path.parent.name == 'converted_svgs' and not path.name.startswith('Failed_'))
            candidates.append((not passed, error, svg, quality))
        except (ValueError, OSError, SyntaxError):
            continue
    if candidates:
        failed, error, svg, quality = min(candidates, key=lambda item: item[:2])
        atomic_svg(output, svg)
        report.update(result=True, passed=not failed, final_mse=error, final_quality=quality,
            improved=initial_mse is not None and error < initial_mse-1e-10, stop_reason='description_fit_complete',
            message='Unpassende Vorlage verworfen; SVG neu aus der Bildbeschreibung erstellt.')
    report['elapsed'] = round(time.monotonic()-started, 2)
    atomic_json(output.with_suffix('.json'), report)
    print(json.dumps(report, ensure_ascii=False), flush=True)
    return report


def refine(source: Path, sample: Path, output: Path, description: str, seconds: float, *, seed=None, deadline=None) -> dict:
    from src.iCCModules.imageCompositeConverterSearchPortfolio import standalone_image_search
    from src.iCCModules.imageCompositeConverterSceneProgram import scene_program
    program=scene_program(description)
    with standalone_image_search(str(source.resolve()), seconds=seconds, seed=seed,
                                 directory=output.parent/'search',
                                 render_budget=1000000, primitive_exploration=True) as session:
        report = _refine(source, sample, output, description, seconds, seed=seed, deadline=deadline)
        report['search_context'] = session.report()
        report['evaluations'] = session.renderings
        from src.imageConverterCatalog import atomic_json
        atomic_json(output.with_suffix('.json'), report)
        return report


def _sample_result_rank(quality, description_error=''):
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import preferred_quality, vector_quality_score
    return (bool(description_error), not quality['passed'], not preferred_quality(quality),
            vector_quality_score(quality))


def _refine(source: Path, sample: Path, output: Path, description: str, seconds: float, *, seed=None, deadline=None) -> dict:
    started = time.monotonic()
    hard_deadline = started+seconds
    if deadline is not None:
        hard_deadline = min(hard_deadline, started+max(0., deadline-time.time()-.25))
    import numpy as np
    from PIL import Image
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import pixel_quality, preferred_quality, vector_candidate_quality, vector_quality_score, vector_quality_improves
    from src.iCCModules.imageCompositeConverterSearchPortfolio import settings
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import description_assertions, validate_svg_assertions
    from src.iCCModules.imageCompositeConverterSimilarity import resolve_catalog_similarity_description
    from src.iCCModules.imageCompositeConverterStrokeConstraints import constrain_stroke_width
    from src.iCCModules.imageCompositeConverterCanvas import contain_svg

    config = settings()
    effective_seed = (config['seed'] if config else 0) if seed is None else seed
    if type(effective_seed) is not int or not 0 <= effective_seed < 2**64:
        raise ValueError('Seed muss eine ganze Zahl zwischen 0 und 2^64-1 sein.')
    description = resolve_catalog_similarity_description(description, Path(__file__).resolve().parents[1]).text

    with Image.open(source) as image:
        target = np.asarray(image.convert("RGB"))
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import current_search
    current_search().bind_reference(target)
    height, width = target.shape[:2]
    root = ET.fromstring(prepare_sample(sample.read_bytes(), width, height))
    uploaded_start = ET.tostring(root, encoding='unicode')
    prepared = contain_svg(ET.tostring(root, encoding="unicode"), width, height)
    root = ET.fromstring(prepared)
    assertions = description_assertions(description)
    try:
        prepared = repair_sample_contract(prepared, description, width, height)
        root = ET.fromstring(prepared)
    except ValueError as exc:
        return refit_description(source, output, description, seed=effective_seed,
            hard_deadline=hard_deadline, initial_mse=None, initial_quality=None,
            template_error=str(exc), started=started)
    from src.imageConverterTemplateTopology import TemplateTopology
    topology = TemplateTopology(prepared,width,height)
    from src.iCCModules.imageCompositeConverterLineEvidence import UnresolvedTemplateLines, line_evidence
    unresolved_lines = UnresolvedTemplateLines(target,prepared)
    line_reference = line_evidence(target)
    # A compiled program is a proposal too: importing/repairing parameters may
    # change gradients, geometry or paint. Keep the actual SVG as the baseline.
    baseline_pixels = render_svg(prepared, width, height)
    baseline_error = ''
    baseline_usable = False
    try:
        from src.iCCModules.imageCompositeConverterDescriptionLanguage import validate_supported_svg_assertions
        baseline_error = '; '.join(validate_supported_svg_assertions(prepared, assertions))
        baseline_usable = True
    except ValueError as exc:
        baseline_error = str(exc)
    if baseline_pixels is not None and baseline_usable:
        from src.imageConverterRecovery import atomic_svg
        from src.imageConverterCatalog import atomic_json
        atomic_svg(output, prepared)
        atomic_json(output.with_suffix('.json'), dict(result=True,
            passed=bool(pixel_quality(target, baseline_pixels)['passed'] and not baseline_error),
            stop_reason='searching', description_error=baseline_error, search_seed=str(effective_seed)))
    # Preserve the supplied SVG through alignment and guided native search.
    # Recompiling its paint into a fresh primitive model could consume the
    # whole budget before any local edits to the actual template were tried.
    constrained = contain_svg(constrain_stroke_width(prepared, assertions), width, height)
    initial_description_error = ''
    try:
        validate_svg_assertions(constrained, assertions)
    except ValueError as exc:
        initial_description_error = str(exc)
        from src.iCCModules.imageCompositeConverterSampleAlignment import compatible_sample_pose
        # A stale current SVG is optional input, never a prerequisite for
        # conversion. First allow orientation to satisfy directional claims.
        if (not str(exc).startswith('primitive_relation:') and not
                compatible_sample_pose(ET.fromstring(constrained), width, height, assertions, deadline=hard_deadline)):
            initial = None if current_search().reason() else render_svg(prepared, width, height)
            initial_quality = pixel_quality(target, initial) if initial is not None else None
            initial_mse = initial_quality['normalized_mse'] if initial_quality else None
            return refit_description(source, output, description, seed=effective_seed,
                hard_deadline=hard_deadline, initial_mse=initial_mse, initial_quality=initial_quality,
                template_error=str(exc), started=started)
    rendered = baseline_pixels
    if rendered is None:
        return dict(passed=False, result=False, stop_reason=current_search().reason() or 'render_failure',
                    description_error='', search_seed=str(effective_seed), elapsed=time.monotonic()-started)
    initial_rendered = rendered.copy()
    initial_mse = float(np.square(target.astype(np.float32)-rendered.astype(np.float32)).mean()/255**2)
    initial_quality = pixel_quality(target, rendered)
    if constrained != prepared:
        root = ET.fromstring(constrained)
        rendered = render_svg(constrained, width, height)
        if rendered is None:
            return dict(passed=False, result=False, stop_reason=current_search().reason() or 'render_failure',
                        description_error='', search_seed=str(effective_seed), elapsed=time.monotonic()-started)
    accepted_input = bool(not initial_description_error and vector_candidate_quality(target, rendered, constrained)['passed'])
    final_svg = constrained
    best_mse = float(np.square(target.astype(np.float32)-rendered.astype(np.float32)).mean()/255**2)
    evaluations, accepted, alignment = (2 if constrained != prepared else 1), 0, None
    alignment_search = None
    print(f"Sample geladen: mittlerer Pixelfehler={initial_mse:.8f}", flush=True)
    if not accepted_input or not preferred_quality(pixel_quality(target, rendered)):
        from src.iCCModules.imageCompositeConverterSampleAlignment import align_sample
        # Description-only conversion has no second raster reconstruction.
        # Alignment uses the original image deadline, including initial work.
        alignment_share = .25 if baseline_usable and baseline_error else .75
        alignment_allowance = max(0., hard_deadline-time.monotonic())*alignment_share
        if baseline_usable and baseline_error:
            alignment_allowance = min(5., alignment_allowance)
        alignment_deadline = time.monotonic()+alignment_allowance
        fitted = align_sample(root, target, render_svg, deadline=alignment_deadline, initial=rendered,
                              assertions=assertions,seed=effective_seed)
        final_svg, rendered, best_mse = fitted['svg'], fitted['rendered'], fitted['error']
        evaluations += fitted['evaluations']
        accepted = fitted['accepted']
        alignment = fitted['transform']
        alignment_search = fitted.get('search_control')
        print(f"Sample gemeinsam ausgerichtet: Prüfungen={evaluations}, "
              f"Pixelfehler={best_mse:.8f}", flush=True)
    contained = contain_svg(final_svg, width, height)
    if contained != final_svg:
        rendered = render_svg(contained, width, height)
        if rendered is None:
            return dict(passed=False, result=False, stop_reason=current_search().reason() or 'render_failure',
                        description_error='', search_seed=str(effective_seed), elapsed=time.monotonic()-started)
        best_mse = float(np.square(target.astype(np.float32)-rendered.astype(np.float32)).mean()/255**2)
    final_svg = contained
    quality = vector_candidate_quality(target, rendered, final_svg)
    description_error = ""
    try:
        validate_svg_assertions(final_svg, assertions)
    except ValueError as exc:
        description_error = str(exc)
    if description_error and initial_description_error and not description_error.startswith('primitive_relation:'):
        return refit_description(source, output, description, seed=effective_seed,
            hard_deadline=hard_deadline, initial_mse=initial_mse, initial_quality=initial_quality,
            template_error=description_error, started=started)
    active = current_search()
    active.measured(final_svg, float(quality['normalized_mse']), source='template_final',
                    scope='full_scene', valid=not description_error, passed=quality['passed'])
    if quality['passed'] and not description_error:
        from src.iCCModules.imageCompositeConverterAdaptiveSearch import candidate_scope
        with candidate_scope('full_scene', 'template_final'):
            active.validate(dict(svg=final_svg), target)
    from src.imageConverterRecovery import atomic_svg
    from src.imageConverterCatalog import atomic_json
    output.parent.mkdir(parents=True, exist_ok=True)
    def ordering(candidate_svg, pixels, error):
        measured = vector_candidate_quality(target, pixels, candidate_svg)
        return _sample_result_rank(measured, error), measured
    initial_vector_quality = vector_candidate_quality(target, initial_rendered, prepared)
    initial_order, measured = ordering(final_svg, rendered, description_error)
    deliverable = dict(svg=final_svg, rendered=rendered, error=description_error, quality=measured, rank=initial_order)
    if baseline_pixels is not None:
        baseline_rank, baseline_quality = ordering(prepared, baseline_pixels, baseline_error)
        if (topology.error(final_svg) or unresolved_lines.error(final_svg) or baseline_rank < deliverable['rank'] or not
                vector_quality_improves(deliverable['quality'],baseline_quality)):
            deliverable = dict(svg=prepared, rendered=baseline_pixels, error=baseline_error,
                               quality=baseline_quality, rank=baseline_rank)
    template_refinement = dict(proposals=0,accepted=0,operators={},families={},phase='not_run')
    def store_deliverable():
        if deliverable.get('isolated_contained'):
            # The isolated evaluator has already contained, rendered and
            # validated these exact bytes. Never render them again here.
            temporary = output.with_suffix('.svg.tmp')
            temporary.write_text(deliverable['svg'],encoding='utf-8')
            temporary.replace(output)
        else:
            atomic_svg(output,deliverable['svg'])
    def save_checkpoint(candidate=None,*,isolated_quality=None,isolated_description_error=None,evaluation_deadline=None):
        nonlocal deliverable
        if candidate is not None:
            candidate_svg, pixels = candidate['svg'], candidate['rendered']
            if isolated_quality is None and (topology.error(candidate_svg) or unresolved_lines.error(candidate_svg)):
                return 1000.
            from src.iCCModules.imageCompositeConverterDescriptionScene import validate_known_geometry
            try:
                if isolated_quality is None:
                    validate_known_geometry(candidate_svg, assertions)
            except ValueError:
                # A lower pixel loss is still useful for exploration, but a
                # broken connector/text relation cannot become the checkpoint.
                return
            error = ''
            try:
                if isolated_quality is None:
                    validate_svg_assertions(candidate_svg, assertions)
            except ValueError as exc:
                error = str(exc)
            if isolated_quality is None:
                rank, measured = ordering(candidate_svg, pixels, error)
            else:
                measured = isolated_quality
                error = deliverable['error'] if isolated_description_error is None else isolated_description_error
                rank = _sample_result_rank(measured, error)
            from src.iCCModules.imageCompositeConverterAdaptiveSearch import _preserves_supported_lines
            if not _preserves_supported_lines(measured,deliverable['quality']):
                return
            if baseline_usable and not vector_quality_improves(measured,initial_vector_quality):
                return
            if rank >= deliverable['rank']:
                return
            if evaluation_deadline is not None and time.monotonic()>=evaluation_deadline:
                return
            deliverable = dict(svg=candidate_svg, rendered=pixels, error=error, quality=measured, rank=rank,
                               isolated_contained=isolated_quality is not None)
        actual = float(np.square(target.astype(float)-deliverable['rendered'].astype(float)).mean()/255**2)
        progress = dict(result=True, search_seed=str(effective_seed), search_budget_seconds=seconds,
            line_detection=dict(detected_segments=len(line_reference.lines),
                                unresolved_template_lines=unresolved_lines.unresolved),
            initial_mse=initial_mse, initial_quality=initial_quality, final_mse=actual,
            final_quality=deliverable['quality'], improved=actual < initial_mse-1e-10,
            evaluations=evaluations, accepted=accepted, description_error=deliverable['error'],
            stop_reason='searching', alignment=alignment, continuation=None,
            template_refinement=template_refinement,
            passed=bool(deliverable['quality']['passed'] and not deliverable['error']))
        from src.iCCModules.imageCompositeConverterAdaptiveSearch import current_search
        active = current_search()
        if active is not None:
            if deliverable['quality']['passed'] and not deliverable['error']:
                from src.iCCModules.imageCompositeConverterAdaptiveSearch import candidate_scope
                with candidate_scope('full_scene', 'template_checkpoint'):
                    active.validate(dict(svg=deliverable['svg']), target)
            progress['continuation'] = active.report()
            progress['evaluations'] += active.evaluations
        store_deliverable()
        atomic_json(output.with_suffix('.json'), progress)
    save_checkpoint()
    local_template_refinement = dict(proposals=0, accepted=0)
    if (deliverable['quality']['passed'] and not deliverable['error']
            and not preferred_quality(deliverable['quality'])
            and time.monotonic() < hard_deadline and not current_search().reason()):
        from src.imageConverterSampleLocal import fit_local_template, fit_fill_gradients
        from src.iCCModules.imageCompositeConverterDescriptionScene import validate_known_geometry
        from types import SimpleNamespace
        local_until = time.monotonic()+max(0.,hard_deadline-time.monotonic())*.8
        exploration_error = float('inf')
        exploration_svg = deliverable['svg']

        def consider_native_parts(candidate_svg):
            nonlocal exploration_error, exploration_svg, evaluations
            if time.monotonic() >= local_until or current_search().reason():
                return None
            try:
                # Score/export the same bounded bytes. Cheap pixel rejection
                # precedes semantic work only for proposals that cannot become
                # the search incumbent or a deliverable.
                bounded = contain_svg(candidate_svg, width, height)
                pixels = render_svg(bounded, width, height)
                if pixels is None:
                    return None
                if time.monotonic() >= local_until or current_search().reason():
                    return None
                evaluations += 1
                error = float(np.square(target.astype(float)-pixels.astype(float)).mean()/255**2)
                if error >= exploration_error-1e-12:
                    return error
                validate_svg_assertions(bounded, assertions)
                validate_known_geometry(bounded, assertions)
                if topology.error(bounded) or unresolved_lines.error(bounded):
                    return None
                exploration_error = error
                exploration_svg = bounded
                current_search().measured(bounded,error,source='template_native_local',scope='full_scene',valid=True)
                save_checkpoint(dict(svg=bounded,rendered=pixels))
                return error
            except (ValueError, np.linalg.LinAlgError):
                return None

        local_session = SimpleNamespace(reason=lambda: current_search().reason() or
            ('quality_target_reached' if preferred_quality(deliverable['quality']) else None))
        geometry_until = time.monotonic()+max(0.,local_until-time.monotonic())*.8
        # The original donor remains a genuine search start. Global alignment
        # jointly optimizes paint and pose; its incumbent can be a poor basin
        # for local shape fitting even when its aggregate contour score wins.
        local_start = (constrain_stroke_width(uploaded_start, assertions)
                       if not initial_description_error else deliverable['svg'])
        local_template_refinement = fit_local_template(local_start,width,height,
            consider_native_parts,deadline=geometry_until,session=local_session)
        local_template_refinement['paint'] = fit_fill_gradients(exploration_svg,target,render_svg,
            consider_native_parts,deadline=local_until,session=local_session)
        local_template_refinement['frontier_mse'] = exploration_error
        accepted += local_template_refinement['accepted']

    def refine_construction(until,phase):
        nonlocal template_refinement,accepted,evaluations
        import base64
        from src.imageConverterNativeEvaluation import EvaluationWorker
        from src.imageConverterNativeRefinement import fit_native_template
        template_refinement = dict(proposals=0,accepted=0,operators={},families={},phase=phase)
        initial_loss = (float(np.square(target.astype(float)-deliverable['rendered'].astype(float)).mean()/255**2)
            +.1*line_reference.measure(deliverable['rendered'])['violation'])
        worker = EvaluationWorker(dict(width=width,height=height,description=description,baseline=prepared,
            target=base64.b64encode(target.tobytes()).decode('ascii')))
        requests = 0
        def consider_template(candidate_svg,*,deadline):
            nonlocal evaluations,requests
            response = {}
            requests += 1
            def evaluate_pixels(svg,w,h):
                response.update(worker.evaluate(svg,deadline=deadline))
                if response.get('status')!='ok':
                    return None
                try:
                    keys = ('normalized_mse','foreground_mse','foreground_iou','edge_alignment')
                    if (not isinstance(response['svg'],str) or not response['svg'].strip()
                            or not math.isfinite(float(response['loss']))
                            or not all(math.isfinite(float(response['quality'][key])) for key in keys)
                            or not isinstance(response['quality']['passed'],bool)
                            or not math.isfinite(vector_quality_score(response['quality']))):
                        raise ValueError('invalid evaluation result')
                    raw = base64.b64decode(response['pixels'],validate=True)
                    return np.frombuffer(raw,dtype=np.uint8).reshape(h,w,3).copy()
                except (KeyError,ValueError,TypeError):
                    response['status'] = 'error'
                    return None
            active = current_search()
            # Each evaluation needs its own geometry/quality proof. The unique
            # request namespace prevents a cached raster replacing that proof.
            pixels,_ = active.render_candidate(target,candidate_svg,evaluate_pixels,width,height,
                renderer=f'isolated-native:{phase}:{requests}')
            if time.monotonic()>=deadline or response.get('status')=='deadline':
                return dict(status='deadline',loss=None)
            if response.get('status')=='invalid':
                return dict(status='invalid',loss=None)
            if pixels is None or response.get('status')!='ok':
                return dict(status='error',loss=None)
            measured = response['quality']
            checked_svg = response['svg']
            gaps = response.get('description_gaps')
            description_error = ('; '.join(gaps) if isinstance(gaps,list) and all(isinstance(g,str) for g in gaps)
                                 else deliverable['error'])
            evaluations += 1
            active.measured(checked_svg,float(measured['normalized_mse']),source='template_construction',
                            scope='full_scene',valid=True,passed=bool(measured['passed'] and not description_error))
            from src.imageConverterPreview import publish_preview
            publish_preview(checked_svg,pixels,bgr=False)
            save_checkpoint(dict(svg=checked_svg,rendered=pixels),isolated_quality=measured,
                            isolated_description_error=description_error,
                            evaluation_deadline=deadline)
            if time.monotonic()>=deadline:
                return dict(status='deadline',loss=None)
            return dict(status='ok',loss=response['loss'],svg=checked_svg)
        try:
            result = fit_native_template(deliverable['svg'],width,height,consider_template,
                deadline=until,session=current_search(),initial_loss=initial_loss,bounded_evaluations=True,
                prepare_evaluation=worker.prepare)
        finally:
            worker.close()
        template_refinement = dict(result,phase=phase)
        accepted += template_refinement['accepted']
        save_checkpoint()
    if baseline_usable and baseline_error and time.monotonic() < hard_deadline and not current_search().reason():
        from src.imageConverterNativeRefinement import native_refinement_available
        if native_refinement_available(deliverable['svg'],width,height):
            # An untranslated statement must not consume the template's whole
            # budget in a search for a replacement analytic model.
            until = time.monotonic()+max(0.,hard_deadline-time.monotonic())*.5
            refine_construction(until,'open_description_template_first')
    continuation = None
    native_model = None
    # A valid template can still encode a construction the local scalar search
    # cannot repair. Let the ordinary native portfolio propose equivalent
    # assemblies, subject to the same template and checkpoint gates.
    from src.iCCModules.imageCompositeConverterNonCompositeRuntime import scene_reconstruction_fitters
    from src.iCCModules.imageCompositeConverterModelSelection import ModelSelection
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import candidate_scope
    model_deadline = time.monotonic()+max(0.,hard_deadline-time.monotonic())*.75
    def render_model(svg,w,h):
        if time.monotonic() >= model_deadline:
            raise TimeoutError('template_model_allowance')
        import fitz
        import cv2
        from src.iCCModules.imageCompositeConverterRendering import render_svg_to_numpy_inprocess
        # Use the ordinary converter's analytic renderer for model fitting.
        # Recheck its final bytes through the sample/GUI renderer below.
        return render_svg_to_numpy_inprocess(svg,w,h,fitz_module=fitz,
            np_module=np,cv2_module=cv2,constrain_canvas=False)
    def render_final_model(svg,w,h):
        if time.monotonic() >= model_deadline:
            raise TimeoutError('template_model_allowance')
        return render_svg(svg,w,h)[:,:,::-1].copy()
    bgr = target[:,:,::-1].copy()
    chooser = ModelSelection(bgr,description,render_final_model,scope='intermediate',
        stop_fn=lambda: time.monotonic()>=model_deadline or bool(current_search().reason()))
    for fitter,name in scene_reconstruction_fitters():
        if chooser.stopped():
            break
        def propose():
            with candidate_scope('intermediate',name):
                return fitter(width,height,description=description,image=bgr,render_fn=render_model,
                    error_fn=lambda a,b:float(np.square(a.astype(float)-b.astype(float)).mean()/255**2))
        outcome = chooser.attempt(name,propose)
        if outcome.candidate is not None and outcome.candidate.get('model_passed') is not False:
            candidate = outcome.candidate
            previous = deliverable['svg']
            save_checkpoint(dict(svg=candidate['svg'],rendered=candidate['rendered'][:,:,::-1].copy()))
            if (deliverable['svg'] != previous and deliverable['quality']['passed']
                    and not deliverable['error']):
                native_model = name
                break
    # Minimum acceptance still permits visible local offsets. Reserve the
    # geometry-preserving fast path for assemblies meeting the search goal;
    # otherwise use the remaining budget under the existing topology gates.
    aligned_assembly_passed = bool(alignment and preferred_quality(deliverable['quality'])
                                  and not deliverable['error'])
    if native_model is None and not aligned_assembly_passed:
        # A whole-assembly pose cannot correct a template's local vertex positions
        # or stroke widths. Fit its own editable values before native exploration.
        local_deadline = time.monotonic()+max(0., hard_deadline-time.monotonic())*.85
        frontier_svg = deliverable['svg']
        frontier_mse = float(deliverable['quality']['normalized_mse'])
        frontier_loss = vector_quality_score(deliverable['quality'])
        def consider_local(candidate_svg):
            nonlocal frontier_svg, frontier_mse, frontier_loss, accepted
            try:
                validate_svg_assertions(candidate_svg, assertions)
                if topology.error(candidate_svg) or unresolved_lines.error(candidate_svg):
                    return 1000.
                candidate_pixels = render_svg(candidate_svg, width, height)
                if candidate_pixels is None:
                    return 1000.
                error = float(np.square(target.astype(float)-candidate_pixels.astype(float)).mean()/255**2)
                loss = vector_quality_score(vector_candidate_quality(target, candidate_pixels, candidate_svg))
                current_search().measured(candidate_svg, error, source='template_local', scope='full_scene', valid=True)
                if loss < frontier_loss-1e-10:
                    frontier_svg, frontier_mse, frontier_loss = candidate_svg, error, loss
                    accepted += 1
                save_checkpoint(dict(svg=candidate_svg, rendered=candidate_pixels))
                return loss
            except ValueError:
                return 1000.
        from src.imageConverterSampleTranslation import fit_translations
        placement_deadline = time.monotonic()+max(0.,local_deadline-time.monotonic())*.35
        fit_translations(frontier_svg, width, height, consider_local,
                         deadline=placement_deadline, session=current_search())
        from src.iCCModules.imageCompositeConverterLineEvidence import fit_native_lines
        line_deadline = time.monotonic()+max(0.,local_deadline-time.monotonic())*.25
        fit_native_lines(frontier_svg, consider_local, deadline=line_deadline, session=current_search())
        from src.imageConverterSampleTriangles import fit_triangles
        triangle_deadline=time.monotonic()+max(0.,local_deadline-time.monotonic())*.5
        fit_triangles(frontier_svg,width,height,consider_local,deadline=triangle_deadline,
                      session=current_search(),assertions=assertions)
        from src.imageConverterSampleCircleTriangle import fit_template
        fit_template(frontier_svg, width, height, consider_local,
                     deadline=local_deadline, session=current_search(), assertions=assertions)
        atomic_svg(output.with_name(output.stem+'-local.svg'), frontier_svg)
        # The existing specialized fitters normally return immediately for
        # gradient/frame/band scenes. Use their idle local allowance now:
        # draft search otherwise consumes the entire remaining image budget.
        if (not assertions.get('svg_component_description')
                and time.monotonic()<local_deadline and not current_search().reason()
                and (not preferred_quality(deliverable['quality']) or deliverable['error'])):
            from src.imageConverterNativeRefinement import native_refinement_priority
            if native_refinement_priority(deliverable['svg'],width,height):
                refine_construction(local_deadline,'local_gradient_frame_band')
        if time.monotonic() < hard_deadline and not current_search().reason():
            from src.imageConverterDraftSearch import search

            def consider_neighbor(svg, _quality):
                if time.monotonic() >= hard_deadline or current_search().reason():
                    return
                try:
                    validate_svg_assertions(svg, assertions)
                except ValueError:
                    # A rejected exploration proposal must not abort conversion
                    # or replace the last valid deliverable.
                    return
                pixels = render_svg(svg, width, height)
                if pixels is not None:
                    save_checkpoint(dict(svg=svg, rendered=pixels))

            # Draft search expects BGR and a wall-clock deadline; the template
            # renderer/checkpoints above use RGB and the monotonic image deadline.
            continuation = search(target[:, :, ::-1].copy(), description,
                deadline=time.time()+max(0., hard_deadline-time.monotonic()),
                seed=effective_seed, initial_svg=deliverable['svg'],
                consider=consider_neighbor, progress=lambda _: None)
    # Other constructions retain their complete legacy schedule. The tail is
    # optional; the matching gradient/frame/band path above does not rely on it.
    if (template_refinement['phase']=='not_run'
            and native_model is None and not aligned_assembly_passed
            and not assertions.get('svg_component_description')
            and time.monotonic() < hard_deadline and not current_search().reason()
            and (not preferred_quality(deliverable['quality']) or deliverable['error'])):
        from src.imageConverterNativeRefinement import native_refinement_available
        if native_refinement_available(deliverable['svg'],width,height):
            refine_construction(hard_deadline,'unused_time_after_legacy_search')
    final_svg, rendered, description_error = deliverable['svg'], deliverable['rendered'], deliverable['error']
    quality = deliverable['quality']
    best_mse = float(np.square(target.astype(float)-rendered.astype(float)).mean()/255**2)
    selection_improved = vector_quality_score(quality) < vector_quality_score(initial_vector_quality)-1e-10
    report = dict(result=True, search_seed=str(effective_seed), search_budget_seconds=seconds,
                  line_detection=dict(detected_segments=len(line_reference.lines),
                                      unresolved_template_lines=unresolved_lines.unresolved),
                  initial_mse=initial_mse, final_mse=best_mse,
                  initial_quality=initial_quality, initial_vector_quality=initial_vector_quality, final_quality=quality,
                  improved=selection_improved, evaluations=evaluations,
                  accepted=accepted, description_error=description_error,
                  stop_reason=('template_model_accepted' if native_model else
                               'description_conflict' if best_mse <= 1e-12 and description_error else
                               'native_search_accepted' if continuation and quality['passed'] and not description_error else
                               'quality_target_reached' if accepted_input and not description_error else
                               'sample_alignment_accepted' if quality and quality['passed'] else 'search_complete'),
                  continuation=continuation, template_models=chooser.report(), selected_template_model=native_model, alignment=alignment,
                  template_refinement=template_refinement,
                  local_template_refinement=local_template_refinement,
                  alignment_search=alignment_search,
                  search_goal_reached=bool(preferred_quality(quality) and not description_error),
                  passed=bool(quality and quality["passed"] and not description_error),
                  elapsed=round(time.monotonic() - started, 2))
    output.parent.mkdir(parents=True, exist_ok=True)
    store_deliverable()
    atomic_json(output.with_suffix('.json'), report)
    print(json.dumps(report, ensure_ascii=False), flush=True)
    return report


def main():
    from src.iCCModules.imageCompositeConverterDependencies import activate_vendored_site_packages
    activate_vendored_site_packages()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--sample", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--description", type=Path, required=True)
    parser.add_argument("--seconds", type=float, default=60)
    parser.add_argument('--seed', type=int, default=0)
    parser.add_argument('--deadline', type=float)
    args = parser.parse_args()
    if not math.isfinite(args.seconds) or not 0 < args.seconds <= 240:
        parser.error("--seconds muss zwischen 0 und 240 liegen")
    if not 0 <= args.seed < 2**64:
        parser.error('--seed muss zwischen 0 und 2^64-1 liegen')
    if args.deadline is not None and not math.isfinite(args.deadline):
        parser.error('--deadline muss endlich sein')
    try:
        report = refine(args.source, args.sample, args.output, args.description.read_text(encoding="utf-8"), args.seconds,
                        seed=args.seed, deadline=args.deadline)
    except (ValueError, OSError) as exc:
        from src.imageConverterCatalog import atomic_json
        args.output.parent.mkdir(parents=True, exist_ok=True)
        message = 'Konvertierung konnte nicht ausgeführt werden: '+str(exc)
        atomic_json(args.output.with_suffix('.json'), dict(passed=False, result=False,
            stop_reason='invalid_input', description_error=str(exc), message=message))
        print(message, flush=True)
        return 1
    return 1 if report.get('result') is False else 0


if __name__ == "__main__":
    raise SystemExit(main())
