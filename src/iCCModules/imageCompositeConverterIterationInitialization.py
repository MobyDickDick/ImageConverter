from __future__ import annotations

from collections.abc import Callable
from typing import Any


class IterationInitializationResult(dict):
    """Dictionary-like container for initialized iteration runtime artifacts."""


class IterationRuntimeBindingsResult(dict):
    """Dictionary-like container for extracted iteration runtime callback bindings."""


def prepareIterationRuntimeImpl(
    *,
    filename: str,
    params: dict[str, object],
    reports_out_dir: str | None,
    svg_out_dir: str,
    diff_out_dir: str,
    target_img,
    width: int,
    height: int,
    run_seed: int,
    pass_seed_offset: int,
    iteration_setup_helpers,
    iteration_runtime_helpers,
    time_ns_fn: Callable[[], int],
    render_svg_to_numpy_fn: Callable[[str, int, int], Any],
    create_diff_image_fn,
    cv2_module,
    print_fn=print,
) -> IterationInitializationResult:
    iteration_setup_helpers.emitIterationDescriptionHeaderImpl(
        filename=filename,
        params=params,
        print_fn=print_fn,
    )
    iteration_setup_helpers.ensureIterationOutputDirsImpl(
        svg_out_dir=svg_out_dir,
        diff_out_dir=diff_out_dir,
        reports_out_dir=reports_out_dir,
    )
    base_name, log_path = iteration_setup_helpers.buildIterationBaseAndLogPathImpl(
        filename=filename,
        reports_out_dir=reports_out_dir,
    )
    artifact_callbacks = iteration_runtime_helpers.buildIterationArtifactCallbacksImpl(
        filename=filename,
        base_name=base_name,
        log_path=log_path,
        svg_out_dir=svg_out_dir,
        diff_out_dir=diff_out_dir,
        target_img=target_img,
        width=width,
        height=height,
        run_seed=run_seed,
        pass_seed_offset=pass_seed_offset,
        time_ns_fn=time_ns_fn,
        render_svg_to_numpy_fn=render_svg_to_numpy_fn,
        create_diff_image_fn=create_diff_image_fn,
        cv2_module=cv2_module,
    )
    assertions = params.get('language_assertions') or {}
    if assertions and 'write_attempt_artifacts' in artifact_callbacks:
        write_artifacts = artifact_callbacks['write_attempt_artifacts']

        def write_checked_artifacts(svg_content, *args, **kwargs):
            import hashlib
            from src.iCCModules.imageCompositeConverterSearchPortfolio import settings
            from src.iCCModules.imageCompositeConverterDescriptionLanguage import validate_svg_assertions
            from src.iCCModules.imageCompositeConverterCanvas import contain_reconstruction,contain_svg,within_canvas
            draft = params.get('native_compatibility_draft') or {}
            unconfirmed_compatibility = bool((settings() or {}).get('compatibility_drafts')
                and draft.get('model_confirmed') is False
                and draft.get('svg_sha256') == hashlib.sha256(svg_content.encode('utf-8')).hexdigest())
            bounded = (contain_reconstruction(svg_content,target_img,
                lambda svg:render_svg_to_numpy_fn(svg,width,height)) if hasattr(target_img,'shape')
                else contain_svg(svg_content,width,height))
            if bounded != svg_content and not within_canvas(svg_content, width, height):
                # Positional arguments are the supplied render and diff. They
                # describe the old geometry and cannot certify the saved SVG.
                args = (None,)*len(args)
                for key in ('rendered_img', 'diff_img'):
                    if key in kwargs:
                        kwargs[key] = None
            svg_content = bounded
            # Failed files are deliverables too: no partial inventory and
            # no raster reconstruction after the description-based fit.
            # Only the explicitly selected compatibility route can save its
            # exact unconfirmed draft without a description certificate.
            if not unconfirmed_compatibility:
                validate_svg_assertions(svg_content, assertions)
            if params.get('stem_disk_registration') and not unconfirmed_compatibility:
                validate_svg_assertions(svg_content, dict(no_text=True, counts=[
                    dict(kind='circle', count=1), dict(kind='line', count=1)]))
            return write_artifacts(svg_content, *args, **kwargs)

        artifact_callbacks['write_attempt_artifacts'] = write_checked_artifacts
        if 'record_render_failure' in artifact_callbacks:
            record_failure = artifact_callbacks['record_render_failure']

            def record_checked_failure(reason, *, svg_content=None, **kwargs):
                from src.iCCModules.imageCompositeConverterDescriptionLanguage import validate_svg_assertions
                if svg_content:
                    try:
                        validate_svg_assertions(svg_content, assertions)
                    except ValueError:
                        svg_content = None  # preserve the log, not an invalid deliverable
                return record_failure(reason, svg_content=svg_content, **kwargs)

            artifact_callbacks['record_render_failure'] = record_checked_failure
    return IterationInitializationResult(
        base_name=base_name,
        log_path=log_path,
        artifact_callbacks=artifact_callbacks,
    )


def extractIterationRuntimeBindingsImpl(
    *,
    iteration_runtime_state: dict[str, object],
) -> IterationRuntimeBindingsResult:
    artifact_callbacks = dict(iteration_runtime_state.get("artifact_callbacks") or {})
    return IterationRuntimeBindingsResult(
        base_name=str(iteration_runtime_state.get("base_name") or ""),
        write_validation_log=artifact_callbacks.get("write_validation_log"),
        write_attempt_artifacts=artifact_callbacks.get("write_attempt_artifacts"),
        record_render_failure=artifact_callbacks.get("record_render_failure"),
    )
