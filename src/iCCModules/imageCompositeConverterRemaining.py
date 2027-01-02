from __future__ import annotations

import importlib
import json
from src.iCCModules.imageCompositeConverterStorage import conversion_storage
import os
from pathlib import Path
from src.iCCModules.imageCompositeConverterPower import conversion_awake

_DEFAULT_RANGE_START_REF = "AR" + "0102"
_DEFAULT_RANGE_END_REF = "AR" + "0104"

from src.iCCModules import imageCompositeConverterDependencies as dependency_helpers
dependency_bootstrap_runtime_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterDependencyBootstrapRuntime')
batch_reporting_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterBatchReporting')
batch_run_state_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterBatchRunState')
conversion_bestlist_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterBestlist')
chain_telemetry_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterChainTelemetry')
dual_arrow_badge_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterDualArrowBadge')
element_decomposition_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterElementDecomposition')
gradient_stripe_strategy_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterGradientStripeStrategy')
image_loading_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterImageLoading')
incremental_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterIncremental')
iteration_initialization_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterIterationInitialization')
iteration_bindings_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterIterationBindings')
iteration_context_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterIterationContext')
iteration_dispatch_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterIterationDispatch')
iteration_execution_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterIterationExecution')
iteration_execution_context_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterIterationExecutionContext')
iteration_finalization_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterIterationFinalization')
iteration_mode_runtime_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterIterationModeRuntime')
iteration_mode_dependency_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterIterationModeDependencies')
iteration_mode_dependency_setup_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterIterationModeDependencySetup')
iteration_mode_preparation_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterIterationModePreparation')
iteration_mode_runtime_preparation_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterIterationModeRuntimePreparation')
iteration_mode_setup_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterIterationModeSetup')
iteration_orchestration_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterIterationOrchestration')
iteration_pipeline_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterIterationPipeline')
iteration_preparation_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterIterationPreparation')
iteration_run_preparation_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterIterationRunPreparation')
iteration_runtime_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterIterationRuntime')
iteration_setup_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterIterationSetup')
naming_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterNaming')
mask_metrics_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterMaskMetrics')
perception_geometry_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterPerceptionGeometry')
semantic_audit_logging_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterSemanticAuditLogging')
semantic_ac0223_runtime_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterSemanticAc0223Runtime')
semantic_validation_context_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterSemanticValidationContext')
semantic_validation_logging_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterSemanticValidationLogging')
debug_trace_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterDebugTrace')
semantic_validation_runtime_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterSemanticValidationRuntime')
semantic_validation_finalization_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterSemanticValidationFinalization')
semantic_mismatch_reporting_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterSemanticMismatchReporting')
semantic_mismatch_runtime_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterSemanticMismatchRuntime')
semantic_audit_runtime_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterSemanticAuditRuntime')
semantic_audit_bootstrap_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterSemanticAuditBootstrap')
semantic_iteration_finalization_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterSemanticIterationFinalization')
semantic_post_validation_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterSemanticPostValidation')
semantic_visual_override_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterSemanticVisualOverride')
semantic_badge_runtime_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterSemanticBadgeRuntime')
dual_arrow_runtime_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterDualArrowRuntime')
non_composite_runtime_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterNonCompositeRuntime')
quality_pass_policy_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterQualityPassPolicy')
range_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterRange')
early_quality_gate_helpers = dependency_helpers.deferred_module('src.iCCModules.imageCompositeConverterEarlyQualityGate')
from src.iCCModules.imageCompositeConverterPerceptionReflection import Perception, Reflection

def detectRelevantRegions(img) -> list[dict[str, object]]:
    return detectRelevantRegionsImpl(img, cv2_module=cv2, np_module=np)

def annotateImageRegions(img, regions: list[dict[str, object]]):
    return annotateImageRegionsImpl(img, regions, cv2_module=cv2)

@conversion_storage
def analyzeRange(folder_path: str, output_root: str | None = None, start_ref: str = "", end_ref: str = "ZZZZZZ") -> str:
    return analyzeRangeImpl(
        folder_path=folder_path,
        output_root=output_root,
        start_ref=start_ref,
        end_ref=end_ref,
        default_output_root_fn=_defaultConvertedSymbolsRoot,
        in_requested_range_fn=_inRequestedRange,
        detect_regions_fn=detectRelevantRegions,
        annotate_regions_fn=annotateImageRegions,
        cv2_module=cv2,
        np_module=np,
    )

def _optionalDependencyBaseDir() -> Path:
    return _optional_dependency_base_dir()

def _vendoredSitePackagesDirs() -> list[Path]:
    return _vendored_site_packages_dirs()

def _clearPartialModuleImport(module_name: str) -> None:
    dependency_helpers.clear_partial_module_import(module_name)

def _describeOptionalDependencyError(module_name: str, exc: BaseException, attempted_paths: list[Path]) -> str:
    return _describe_optional_dependency_error(module_name, exc, attempted_paths)

def _loadOptionalModule(module_name: str):
    return _load_optional_module(module_name)

def _importWithVendoredFallback(module_name: str):
    return _import_with_vendored_fallback(module_name)

def _optional_dependency_base_dir() -> Path:
    return dependency_helpers.optional_dependency_base_dir()

def _vendored_site_packages_dirs() -> list[Path]:
    return dependency_helpers.vendored_site_packages_dirs(base_dir_fn=_optional_dependency_base_dir)

def _describe_optional_dependency_error(module_name: str, exc: BaseException, attempted_paths: list[Path]) -> str:
    return dependency_helpers.describe_optional_dependency_error(module_name, exc, attempted_paths)

def _load_optional_module(module_name: str):
    return dependency_helpers.load_optional_module(
        module_name,
        vendored_dirs_fn=_vendored_site_packages_dirs,
        import_module_fn=importlib.import_module,
    )

def _import_with_vendored_fallback(module_name: str):
    return dependency_helpers.import_with_vendored_fallback(
        module_name,
        vendored_dirs_fn=_vendored_site_packages_dirs,
        import_module_fn=importlib.import_module,
    )

def _clip(value, low, high):
    return color_utils_helpers.clipImpl(
        value,
        low,
        high,
        np_module=np,
        clip_scalar_fn=Action._clipScalar,
    )

def loadGrayscaleImage(path: Path) -> list[list[int]]:
    return image_loading_helpers.loadGrayscaleImageImpl(
        path,
        import_with_vendored_fallback_fn=_importWithVendoredFallback,
    )

def _createDiffImageWithoutCv2(input_path: str | Path, svg_content: str):
    return diffing_helpers.createDiffImageWithoutCv2Impl(
        input_path,
        svg_content,
        fitz_module=fitz,
    )

def _computeOtsuThreshold(grayscale: list[list[int]]) -> int:
    return thresholding_helpers.computeOtsuThresholdImpl(grayscale)

def _adaptiveThreshold(grayscale: list[list[int]], block_size: int = 15, c: int = 5) -> list[list[int]]:
    return thresholding_helpers.adaptiveThresholdImpl(grayscale, block_size=block_size, c=c)

def loadBinaryImageWithMode(path: Path, *, threshold: int = 220, mode: str = "global") -> list[list[int]]:
    return image_loading_helpers.loadBinaryImageWithModeImpl(
        path,
        threshold=threshold,
        mode=mode,
        load_grayscale_image_fn=loadGrayscaleImage,
        compute_otsu_threshold_fn=_computeOtsuThreshold,
        adaptive_threshold_fn=_adaptiveThreshold,
    )

def renderCandidateMask(candidate: Candidate, width: int, height: int) -> list[list[int]]:
    return element_search_optimization_helpers.renderCandidateMaskImpl(
        candidate,
        width,
        height,
    )

def _iou(a: list[list[int]], b: list[list[int]]) -> float:
    return mask_metrics_helpers.iouImpl(a, b)

def scoreCandidate(target: list[list[int]], candidate: Candidate) -> float:
    return element_search_optimization_helpers.scoreCandidateImpl(
        target,
        candidate,
        render_candidate_mask_fn=renderCandidateMask,
        iou_fn=mask_metrics_helpers.iouImpl,
    )

def score_candidate(target: list[list[int]], candidate: Candidate) -> float:
    """Snake-case compatibility wrapper for scoreCandidate."""
    return scoreCandidate(target, candidate)

def randomNeighbor(base: Candidate, scale: float, rng: random.Random) -> Candidate:
    return element_search_optimization_helpers.randomNeighborImpl(
        base,
        scale,
        rng,
        candidate_factory=Candidate,
    )

def optimizeElement(target: list[list[int]], init: Candidate, *, max_iter: int, plateau_limit: int, seed: int) -> tuple[Candidate, float]:
    return element_search_optimization_helpers.optimizeElementImpl(
        target,
        init,
        max_iter=max_iter,
        plateau_limit=plateau_limit,
        seed=seed,
        score_candidate_fn=scoreCandidate,
        random_neighbor_fn=randomNeighbor,
    )

def optimize_element(target: list[list[int]], init: Candidate, *, max_iter: int, plateau_limit: int, seed: int) -> tuple[Candidate, float]:
    """Snake-case compatibility wrapper for optimizeElement."""
    return optimizeElement(target, init, max_iter=max_iter, plateau_limit=plateau_limit, seed=seed)

def _grayToHex(v: float) -> str:
    return color_utils_helpers.grayToHexImpl(v)

def estimateStrokeStyle(grayscale: list[list[int]], element: Element, candidate: Candidate) -> tuple[str, str | None, float | None]:
    return element_decomposition_helpers.estimateStrokeStyleImpl(
        grayscale,
        element,
        candidate,
        gray_to_hex_fn=_grayToHex,
    )


def candidateToSvg(candidate: Candidate, gx: int, gy: int, fill_color: str, stroke_color: str | None = None, stroke_width: float | None = None) -> str:
    return element_decomposition_helpers.candidateToSvgImpl(
        candidate,
        gx,
        gy,
        fill_color,
        stroke_color,
        stroke_width,
    )


def decomposeCircleWithStem(grayscale: list[list[int]], element: Element, candidate: Candidate) -> list[str] | None:
    return element_decomposition_helpers.decomposeCircleWithStemImpl(
        grayscale,
        element,
        candidate,
        candidate_to_svg_fn=candidateToSvg,
        estimate_stroke_style_fn=estimateStrokeStyle,
    )

def _missingRequiredImageDependencies() -> list[str]:
    return dependency_helpers.missingRequiredImageDependenciesImpl(cv2_module=cv2, np_module=np)

def _bootstrapRequiredImageDependencies() -> list[str]:
    def _import_module(module_name: str):
        return importlib.import_module(module_name)

    def _set_modules(*, cv2_module, np_module) -> None:
        global cv2, np
        if cv2_module is not None:
            cv2 = cv2_module
        if np_module is not None:
            np = np_module

    return dependency_bootstrap_runtime_helpers.bootstrapRequiredImageDependenciesForRuntimeImpl(
        missing_dependencies_fn=_missingRequiredImageDependencies,
        bootstrap_dependencies_fn=lambda **kwargs: dependency_helpers.bootstrapRequiredImageDependenciesImpl(
            sys_executable=sys.executable,
            run_fn=subprocess.run,
            print_fn=print,
            **kwargs,
        ),
        import_module_fn=_import_module,
        set_modules_fn=_set_modules,
    )

def rgbToHex(rgb: np.ndarray) -> str:
    return color_utils_helpers.rgbToHexImpl(rgb)

def getBaseNameFromFile(filename: str) -> str:
    return naming_helpers.getBaseNameFromFileImpl(filename)

def _loadDescriptionMapping(path: str) -> dict[str, str]:
    return description_mapping_helpers.loadDescriptionMappingImpl(
        path,
        get_base_name_from_file_fn=getBaseNameFromFile,
    )

def _loadDescriptionMappingFromCsv(path: str) -> dict[str, str]:
    return description_mapping_helpers.loadDescriptionMappingFromCsvImpl(path)

def _loadDescriptionMappingFromXml(path: str) -> dict[str, str]:
    return description_mapping_helpers.loadDescriptionMappingFromXmlImpl(
        path,
        get_base_name_from_file_fn=getBaseNameFromFile,
    )

def _resolveDescriptionXmlPath(path: str) -> str | None:
    return description_mapping_helpers.resolveDescriptionXmlPathImpl(path)

def _requiredVendorPackages() -> list[str]:
    return vendor_install_helpers.requiredVendorPackagesImpl()

def buildLinuxVendorInstallCommand(
    vendor_dir: str = "vendor",
    platform_tag: str = "manylinux2014_x86_64",
    python_version: str | None = None,
) -> list[str]:
    return vendor_install_helpers.buildLinuxVendorInstallCommandImpl(
        vendor_dir=vendor_dir,
        platform_tag=platform_tag,
        python_version=python_version,
    )

def _renderSvgToNumpyInprocess(svg_string: str, size_w: int, size_h: int):
    return rendering_helpers.render_svg_to_numpy_inprocess(
        svg_string,
        size_w,
        size_h,
        fitz_module=fitz,
        np_module=np,
        cv2_module=cv2,
    )

def _renderSvgToNumpyViaSubprocess(
    svg_string: str,
    size_w: int,
    size_h: int,
    *,
    timeout_sec: float | None = None,
    status_callback=None,
):
    return rendering_helpers.render_svg_to_numpy_via_subprocess(
        svg_string,
        size_w,
        size_h,
        np_module=np,
        timeout_sec=(
            SVG_RENDER_SUBPROCESS_TIMEOUT_SEC
            if timeout_sec is None
            else min(SVG_RENDER_SUBPROCESS_TIMEOUT_SEC, max(0.01, float(timeout_sec)))
        ),
        status_callback=status_callback,
    )

def _render_svg_to_numpy_inprocess(svg_string: str, size_w: int, size_h: int):
    """Snake-case compatibility wrapper for tests and helper call sites."""
    return _renderSvgToNumpyInprocess(svg_string, size_w, size_h)

def _render_svg_to_numpy_via_subprocess(
    svg_string: str,
    size_w: int,
    size_h: int,
    *,
    timeout_sec: float | None = None,
    status_callback=None,
):
    """Snake-case compatibility wrapper for tests and helper call sites."""
    return _renderSvgToNumpyViaSubprocess(
        svg_string, size_w, size_h, timeout_sec=timeout_sec, status_callback=status_callback
    )

def _is_fitz_open_monkeypatched() -> bool:
    return rendering_runtime_helpers.is_fitz_open_monkeypatched(fitz_module=fitz)

def _is_inprocess_renderer_monkeypatched() -> bool:
    return rendering_runtime_helpers.is_inprocess_renderer_monkeypatched(
        inprocess_fn=globals().get("_renderSvgToNumpyInprocess"),
        module_name=__name__,
    )

def _bbox_to_dict(label: str, bbox: tuple[int, int, int, int], color: tuple[int, int, int]) -> dict[str, object]:
    """Snake-case compatibility helper kept for legacy tests and imports."""
    return rendering_runtime_helpers.bbox_to_dict(label, bbox, color)

def _runSvgRenderSubprocessEntrypoint() -> int:
    status_code, response = rendering_runtime_helpers.run_svg_render_subprocess_entrypoint(
        stdin_bytes=sys.stdin.buffer.read(),
        render_svg_to_numpy_inprocess=_renderSvgToNumpyInprocess,
    )
    if response:
        sys.stdout.write(response)
    return status_code

def _semanticQualityFlags(base_name: str, validation_logs: list[str]) -> list[str]:
    """Derive non-fatal quality markers from semantic element-validation logs.

    Semantic structure checks can pass even when one fitted element is still a
    visually weak match. We keep the conversion successful, but annotate such
    cases in the per-image validation log so downstream review can spot them.
    """

    return quality_helpers.semanticQualityFlagsImpl(
        base_name=base_name,
        validation_logs=validation_logs,
        get_base_name_fn=getBaseNameFromFile,
    )


def _looksLikeElongatedForegroundRect(img, *, white_threshold: int = 245) -> bool:
    return perception_geometry_helpers.looksLikeElongatedForegroundRectImpl(
        img,
        np_module=np,
        white_threshold=white_threshold,
    )

def runIterationPipeline(
    img_path: str,
    csv_path: str,
    max_iterations: int,
    svg_out_dir: str,
    diff_out_dir: str,
    reports_out_dir: str | None = None,
    debug_ac0811_dir: str | None = None,
    debug_element_diff_dir: str | None = None,
    badge_validation_rounds: int = 6,
):
    return iteration_pipeline_helpers.runIterationPipelineImpl(
        img_path=img_path,
        csv_path=csv_path,
        max_iterations=max_iterations,
        svg_out_dir=svg_out_dir,
        diff_out_dir=diff_out_dir,
        reports_out_dir=reports_out_dir,
        debug_ac0811_dir=debug_ac0811_dir,
        debug_element_diff_dir=debug_element_diff_dir,
        badge_validation_rounds=badge_validation_rounds,
        iteration_orchestration_helpers=iteration_orchestration_helpers,
        iteration_run_preparation_helpers=iteration_run_preparation_helpers,
        iteration_execution_context_helpers=iteration_execution_context_helpers,
        iteration_execution_helpers=iteration_execution_helpers,
        iteration_context_helpers=iteration_context_helpers,
        iteration_dispatch_helpers=iteration_dispatch_helpers,
        iteration_finalization_helpers=iteration_finalization_helpers,
        iteration_bindings_helpers=iteration_bindings_helpers,
        iteration_initialization_helpers=iteration_initialization_helpers,
        iteration_setup_helpers=iteration_setup_helpers,
        iteration_runtime_helpers=iteration_runtime_helpers,
        iteration_mode_runtime_preparation_helpers=iteration_mode_runtime_preparation_helpers,
        iteration_mode_setup_helpers=iteration_mode_setup_helpers,
        iteration_mode_preparation_helpers=iteration_mode_preparation_helpers,
        iteration_mode_dependency_setup_helpers=iteration_mode_dependency_setup_helpers,
        iteration_mode_dependency_helpers=iteration_mode_dependency_helpers,
        iteration_mode_runtime_helpers=iteration_mode_runtime_helpers,
        iteration_preparation_helpers=iteration_preparation_helpers,
        gradient_stripe_strategy_helpers=gradient_stripe_strategy_helpers,
        semantic_audit_bootstrap_helpers=semantic_audit_bootstrap_helpers,
        semantic_audit_logging_helpers=semantic_audit_logging_helpers,
        semantic_audit_runtime_helpers=semantic_audit_runtime_helpers,
        semantic_mismatch_reporting_helpers=semantic_mismatch_reporting_helpers,
        semantic_validation_logging_helpers=semantic_validation_logging_helpers,
        semantic_mismatch_runtime_helpers=semantic_mismatch_runtime_helpers,
        semantic_validation_context_helpers=semantic_validation_context_helpers,
        semantic_validation_runtime_helpers=semantic_validation_runtime_helpers,
        semantic_post_validation_helpers=semantic_post_validation_helpers,
        semantic_validation_finalization_helpers=semantic_validation_finalization_helpers,
        semantic_iteration_finalization_helpers=semantic_iteration_finalization_helpers,
        semantic_ac0223_runtime_helpers=semantic_ac0223_runtime_helpers,
        semantic_visual_override_helpers=semantic_visual_override_helpers,
        non_composite_runtime_helpers=non_composite_runtime_helpers,
        conversion_composite_helpers=conversion_composite_helpers,
        semantic_badge_runtime_helpers=semantic_badge_runtime_helpers,
        dual_arrow_badge_helpers=dual_arrow_badge_helpers,
        dual_arrow_runtime_helpers=dual_arrow_runtime_helpers,
        ensure_conversion_runtime_dependencies_fn=dependency_helpers.ensureConversionRuntimeDependenciesImpl,
        cv2_module=cv2,
        np_module=np,
        fitz_module=fitz,
        run_seed=int(Action.STOCHASTIC_RUN_SEED),
        pass_seed_offset=int(Action.STOCHASTIC_SEED_OFFSET),
        action_cls=Action,
        perception_cls=Perception,
        reflection_cls=Reflection,
        get_base_name_from_file_fn=getBaseNameFromFile,
        semantic_audit_record_fn=_semanticAuditRecord,
        semantic_quality_flags_fn=_semanticQualityFlags,
        looks_like_elongated_foreground_rect_fn=_looksLikeElongatedForegroundRect,
        render_embedded_raster_svg_fn=_renderEmbeddedRasterSvg,
        print_fn=print,
        time_ns_fn=time.time_ns,
        calculate_error_fn=Action.calculate_error,
        math_module=math,
    )

def _extractRefParts(name: str) -> tuple[str, int] | None:
    return range_helpers.extractRefPartsImpl(name)

def _normalizeRangeToken(value: str) -> str:
    return range_helpers.normalizeRangeTokenImpl(value, get_base_name_fn=getBaseNameFromFile)

def _normalizeExplicitRangeToken(value: str) -> str:
    return range_helpers.normalizeExplicitRangeTokenImpl(value)

def _isExplicitSizeVariantToken(token: str) -> bool:
    return range_helpers.isExplicitSizeVariantTokenImpl(token)

def _compactRangeToken(value: str) -> str:
    return range_helpers.compactRangeTokenImpl(value, normalize_range_token_fn=_normalizeRangeToken)

def _sharedPartialRangeToken(start_ref: str, end_ref: str) -> str:
    return range_helpers.sharedPartialRangeTokenImpl(
        start_ref,
        end_ref,
        normalize_range_token_fn=_normalizeRangeToken,
        compact_range_token_fn=_compactRangeToken,
    )

def _matchesPartialRangeToken(filename: str, start_ref: str, end_ref: str) -> bool:
    return range_helpers.matchesPartialRangeTokenImpl(
        filename,
        start_ref,
        end_ref,
        shared_partial_range_token_fn=_sharedPartialRangeToken,
        normalize_range_token_fn=_normalizeRangeToken,
        get_base_name_fn=getBaseNameFromFile,
    )

def _extractSymbolFamily(name: str) -> str | None:
    return range_helpers.extractSymbolFamilyImpl(name)

def _matchesExactPrefixFilter(filename: str, start_ref: str, end_ref: str) -> bool:
    return range_helpers.matchesExactPrefixFilterImpl(
        filename,
        start_ref,
        end_ref,
        normalize_range_token_fn=_normalizeRangeToken,
        normalize_explicit_range_token_fn=_normalizeExplicitRangeToken,
        is_explicit_size_variant_token_fn=_isExplicitSizeVariantToken,
        get_base_name_fn=getBaseNameFromFile,
    )

def _inRequestedRange(filename: str, start_ref: str, end_ref: str) -> bool:
    return range_helpers.inRequestedRangeImpl(
        filename,
        start_ref,
        end_ref,
        get_base_name_fn=getBaseNameFromFile,
        extract_ref_parts_fn=_extractRefParts,
        normalize_explicit_range_token_fn=_normalizeExplicitRangeToken,
        normalize_range_token_fn=_normalizeRangeToken,
        matches_exact_prefix_filter_fn=_matchesExactPrefixFilter,
        is_explicit_size_variant_token_fn=_isExplicitSizeVariantToken,
        matches_partial_range_token_fn=_matchesPartialRangeToken,
    )

def _conversionRandom() -> random.Random:
    return random_helpers.conversionRandomImpl(seed_env_var="TINY_ICC_RANDOM_SEED")

def _writeIterationLogAndCollectSemanticResults(
    files: list[str],
    result_map: dict[str, dict[str, object]],
    log_path: str,
) -> list[dict[str, object]]:
    return iteration_log_helpers.writeIterationLogAndCollectSemanticImpl(
        files=files,
        result_map=result_map,
        log_path=log_path,
    )

def _runPostConversionReporting(
    *,
    folder_path: str,
    csv_path: str,
    iterations: int,
    svg_out_dir: str,
    diff_out_dir: str,
    reports_out_dir: str,
    normalized_selected_variants: set[str],
    result_map: dict[str, dict[str, object]],
) -> dict[str, str]:
    from src.iCCModules.imageCompositeConverterSearchPortfolio import settings
    isolated = bool((settings() or {}).get('isolate'))
    return conversion_reporting_helpers.runPostConversionReportingImpl(
        folder_path=folder_path,
        csv_path=csv_path,
        iterations=iterations,
        svg_out_dir=svg_out_dir,
        diff_out_dir=diff_out_dir,
        reports_out_dir=reports_out_dir,
        normalized_selected_variants=normalized_selected_variants,
        result_map=result_map,
        write_semantic_audit_report_fn=_writeSemanticAuditReport,
        write_pixel_delta2_ranking_fn=_writePixelDelta2Ranking,
        write_ac08_weak_family_status_report_fn=_writeAc08WeakFamilyStatusReport,
        write_ac08_regression_manifest_fn=_writeAc08RegressionManifest,
        write_ac08_success_criteria_report_fn=_writeAc08SuccessCriteriaReport,
        emit_ac08_success_gate_status_fn=_emitAc08SuccessGateStatus,
        successful_conversions_manifest=SUCCESSFUL_CONVERSIONS_MANIFEST,
        update_successful_conversions_manifest_fn=updateSuccessfulConversionsManifestWithMetrics,
        generate_conversion_overviews_fn=(
            (lambda diff, svg, reports: generateConversionOverviews(
                diff, svg, reports, png_dir=_convertedPngOutputDir(str(Path(svg).parent))))
            if isolated else generateConversionOverviews),
        print_fn=print,
    )

def _defaultConvertedSymbolsRoot() -> str:
    return output_path_helpers.defaultConvertedSymbolsRootImpl(module_file=__file__)

def _convertedSvgOutputDir(output_root: str) -> str:
    return output_path_helpers.convertedSvgOutputDirImpl(output_root)

def _readValidationLogDetails(log_path: str) -> dict[str, str]:
    return batch_reporting_helpers.readValidationLogDetailsImpl(log_path)

def _writeBatchFailureSummary(reports_out_dir: str, failures: list[dict[str, str]]) -> None:
    return batch_reporting_helpers.writeBatchFailureSummaryImpl(reports_out_dir, failures)

def _writeOptimizationRenderTelemetrySummary(
    reports_out_dir: str,
    result_map: dict[str, dict[str, object]],
) -> str:
    return batch_reporting_helpers.writeOptimizationRenderTelemetrySummaryImpl(reports_out_dir, result_map)

def _writeOptimizationRenderTelemetryComparison(reports_out_dir: str, current_summary_path: str) -> str | None:
    baseline_path = os.environ.get("ICC_OPTIMIZATION_RENDER_TELEMETRY_BASELINE", "").strip()
    if not baseline_path:
        return None
    return batch_reporting_helpers.writeOptimizationRenderTelemetryComparisonImpl(
        reports_out_dir,
        current_summary_path,
        baseline_path,
        regression_gate_enabled=os.environ.get(
            "ICC_OPTIMIZATION_RENDER_TELEMETRY_REGRESSION_GATE", ""
        ).strip().lower() in {"1", "true", "yes", "on"},
    )

def _writeStrategySwitchTemplateTransfersReport(
    reports_out_dir: str,
    strategy_rows: list[dict[str, object]],
) -> None:
    return batch_reporting_helpers.writeStrategySwitchTemplateTransfersImpl(reports_out_dir, strategy_rows)

def _writeChainTelemetryBatchReport(
    reports_out_dir: str,
    result_map: dict[str, dict[str, object]],
) -> tuple[str, str, list[dict[str, object]]]:
    return batch_reporting_helpers.writeChainTelemetryBatchReportImpl(
        reports_out_dir,
        result_map,
        chain_telemetry_helpers.aggregateChainTelemetryImpl,
    )

def _collectDescriptionFragments(raw_desc: dict[str, str], base_name: str, img_filename: str) -> list[dict[str, str]]:
    return audit_helpers.collectDescriptionFragmentsImpl(
        raw_desc,
        base_name=base_name,
        img_filename=img_filename,
        get_base_name_fn=getBaseNameFromFile,
    )

def _semanticAuditRecord(
    *,
    base_name: str,
    filename: str,
    description_fragments: list[dict[str, str]],
    semantic_elements: list[str],
    status: str,
    mismatch_reasons: list[str] | None = None,
    semantic_priority_order: list[str] | None = None,
    semantic_conflicts: list[str] | None = None,
    semantic_sources: dict[str, object] | None = None,
) -> dict[str, object]:
    return audit_helpers.semanticAuditRecordImpl(
        base_name=base_name,
        filename=filename,
        description_fragments=description_fragments,
        semantic_elements=semantic_elements,
        status=status,
        mismatch_reasons=mismatch_reasons,
        semantic_priority_order=semantic_priority_order,
        semantic_conflicts=semantic_conflicts,
        semantic_sources=semantic_sources,
        get_base_name_fn=getBaseNameFromFile,
    )

def _writeSemanticAuditReport(reports_out_dir: str, audit_rows: list[dict[str, object]]) -> None:
    return audit_helpers.writeSemanticAuditReportImpl(reports_out_dir, audit_rows)

def _diffOutputDir(output_root: str) -> str:
    return output_path_helpers.diffOutputDirImpl(output_root)

def _convertedPngOutputDir(output_root: str) -> str:
    return output_path_helpers.convertedPngOutputDirImpl(output_root)

def _failedSvgOutputDir(output_root: str) -> str:
    return output_path_helpers.failedSvgOutputDirImpl(output_root)


def _failedPngOutputDir(output_root: str) -> str:
    return output_path_helpers.failedPngOutputDirImpl(output_root)


def _reportsOutputDir(output_root: str) -> str:
    return output_path_helpers.reportsOutputDirImpl(output_root)

def _isSemanticTemplateVariant(base_name: str, params: dict[str, object] | None = None) -> bool:
    return audit_helpers.isSemanticTemplateVariantImpl(
        base_name=base_name,
        params=params,
        get_base_name_fn=getBaseNameFromFile,
    )

def _loadExistingConversionRows(output_root: str, folder_path: str) -> list[dict[str, object]]:
    """Load previously converted variants so they can act as donor templates.

    This lets an earlier conversion batch (for example a previously converted
    semantic-badge symbol group) improve later runs without requiring a fresh
    full pass.
    """
    return conversion_row_helpers.loadExistingConversionRowsImpl(
        output_root=output_root,
        folder_path=folder_path,
        reports_output_dir_fn=_reportsOutputDir,
        converted_svg_output_dir_fn=_convertedSvgOutputDir,
        read_svg_geometry_fn=_readSvgGeometry,
        get_base_name_fn=getBaseNameFromFile,
        is_semantic_template_variant_fn=_isSemanticTemplateVariant,
        sniff_raster_size_fn=_sniffRasterSize,
    )

def _sniffRasterSize(path: str | Path) -> tuple[int, int]:
    return conversion_row_helpers.sniffRasterSizeImpl(path)

def _svgHrefMimeType(path: str | Path) -> str:
    return quality_config_helpers.svgHrefMimeTypeImpl(path)

def _renderEmbeddedRasterSvg(input_path: str | Path) -> str:
    return quality_config_helpers.renderEmbeddedRasterSvgImpl(
        input_path,
        sniff_raster_size_fn=_sniffRasterSize,
    )

def _qualityConfigPath(reports_out_dir: str) -> str:
    return quality_config_helpers.qualityConfigPathImpl(reports_out_dir)

def _loadQualityConfig(reports_out_dir: str) -> dict[str, object]:
    return quality_config_helpers.loadQualityConfigImpl(
        reports_out_dir,
        quality_config_path_fn=_qualityConfigPath,
    )

def _writeQualityConfig(
    reports_out_dir: str,
    *,
    allowed_error_per_pixel: float,
    skipped_variants: list[str],
    source: str,
) -> None:
    quality_config_helpers.writeQualityConfigImpl(
        reports_out_dir,
        allowed_error_per_pixel=allowed_error_per_pixel,
        skipped_variants=skipped_variants,
        source=source,
        quality_config_path_fn=_qualityConfigPath,
    )

def _resolveAllowedErrorPerPixel(
    current_rows: list[dict[str, object]],
    cfg: dict[str, object],
) -> tuple[float, str, float, float]:
    return quality_threshold_helpers.resolveAllowedErrorPerPixelImpl(
        current_rows,
        cfg,
        quality_sort_key_fn=_qualitySortKey,
        successful_threshold_fn=_computeSuccessfulConversionsErrorThreshold,
    )

def _qualitySortKey(row: dict[str, object]) -> float:
    return optimization_pass_helpers.qualitySortKeyImpl(row)

def _computeSuccessfulConversionsErrorThreshold(
    rows: list[dict[str, object]],
    successful_variants: list[str] | tuple[str, ...] | None = None,
) -> float:
    """Return mean(error_per_pixel) + 2*std(error_per_pixel) for successful rows.

    The successful set is sourced from ``successful_conversions.txt`` (via
    ``SUCCESSFUL_CONVERSIONS``) unless explicitly provided. Returns ``inf`` when
    no finite samples are available.
    """
    from src.iCCModules.imageCompositeConverterSearchPortfolio import settings as search_settings
    if (search_settings() or {}).get('two_input_only'):
        return float('inf')
    return optimization_pass_helpers.computeSuccessfulConversionsErrorThresholdImpl(
        rows,
        successful_variants=successful_variants or SUCCESSFUL_CONVERSIONS,
    )

def _selectMiddleLowerTercile(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    return optimization_pass_helpers.selectMiddleLowerTercileImpl(rows)

def _selectOpenQualityCases(
    rows: list[dict[str, object]],
    *,
    allowed_error_per_pixel: float,
    skip_variants: set[str] | None = None,
    max_mean_delta2: float | None = None,
    max_std_delta2: float | None = None,
) -> list[dict[str, object]]:
    """Return unresolved quality cases sorted from worst to best.

    "Open" means the case is finite, not explicitly skipped, and still above the
    accepted quality threshold.
    """
    return optimization_pass_helpers.selectOpenQualityCasesImpl(
        rows,
        allowed_error_per_pixel=allowed_error_per_pixel,
        skip_variants=skip_variants,
        max_mean_delta2=max_mean_delta2,
        max_std_delta2=max_std_delta2,
    )

def _iterationStrategyForPass(pass_idx: int, base_iterations: int) -> tuple[int, int]:
    return optimization_pass_helpers.iterationStrategyForPassImpl(pass_idx, base_iterations)

def _adaptiveIterationBudgetForQualityRow(row: dict[str, object], planned_budget: int) -> int:
    return optimization_pass_helpers.adaptiveIterationBudgetForQualityRowImpl(row, planned_budget)

def _writeQualityPassReport(
    reports_out_dir: str,
    pass_rows: list[dict[str, object]],
) -> None:
    return optimization_pass_reporting_helpers.writeQualityPassReportImpl(reports_out_dir, pass_rows)

def _evaluateQualityPassCandidate(
    old_row: dict[str, object],
    new_row: dict[str, object],
) -> tuple[bool, str, float, float, float, float]:
    """Return whether a quality-pass candidate should replace the previous result.

    The acceptance rule mirrors the semantic-badge quality task: keep the new candidate only when
    at least one core quality metric improves (`error_per_pixel` or
    `mean_delta2`). The caller also receives the normalized metrics so reporting
    can use one consistent decision path for stochastic re-runs and fallback
    template transfers.
    """

    return optimization_pass_reporting_helpers.evaluateQualityPassCandidateImpl(old_row, new_row)

def _extractSvgInner(svg_text: str) -> str:
    return template_transfer_helpers.extractSvgInnerImpl(svg_text)

def _buildTransformedSvgFromTemplate(
    template_svg_text: str,
    target_w: int,
    target_h: int,
    *,
    rotation_deg: int,
    scale: float,
) -> str:
    return template_transfer_helpers.buildTransformedSvgFromTemplateImpl(
        template_svg_text,
        target_w,
        target_h,
        rotation_deg=rotation_deg,
        scale=scale,
        extract_svg_inner_fn=_extractSvgInner,
    )

def _templateTransferScaleCandidates(base_scale: float) -> list[float]:
    return template_transfer_helpers.templateTransferScaleCandidatesImpl(base_scale)

def _estimateTemplateTransferScale(
    img_orig: np.ndarray,
    donor_svg_text: str,
    target_w: int,
    target_h: int,
    *,
    rotation_deg: int,
) -> float | None:
    return template_transfer_helpers.estimateTemplateTransferScaleImpl(
        img_orig,
        donor_svg_text,
        target_w,
        target_h,
        rotation_deg=rotation_deg,
        render_svg_to_numpy_fn=Action.renderSvgToNumpy,
        build_transformed_svg_from_template_fn=_buildTransformedSvgFromTemplate,
        foreground_mask_fn=Action._foregroundMask,
        mask_bbox_fn=Action._maskBbox,
    )

def _templateTransferTransformCandidates(
    target_variant: str,
    donor_variant: str,
    *,
    estimated_scale_by_rotation: dict[int, float] | None = None,
) -> list[tuple[int, float]]:
    return template_transfer_helpers.templateTransferTransformCandidatesImpl(
        target_variant,
        donor_variant,
        estimated_scale_by_rotation=estimated_scale_by_rotation,
        template_transfer_scale_candidates_fn=_templateTransferScaleCandidates,
    )

def _rankTemplateTransferDonors(
    target_row: dict[str, object],
    donor_rows: list[dict[str, object]],
) -> list[dict[str, object]]:
    return template_transfer_helpers.rankTemplateTransferDonorsImpl(
        target_row,
        donor_rows,
        normalized_geometry_signature_fn=_normalizedGeometrySignature,
        max_signature_delta_fn=_maxSignatureDelta,
    )

def _templateTransferDonorFamilyCompatible(
    target_base: str,
    donor_base: str,
    *,
    documented_alias_refs: set[str] | None = None,
) -> bool:
    return template_transfer_helpers.templateTransferDonorFamilyCompatibleImpl(
        target_base,
        donor_base,
        documented_alias_refs=documented_alias_refs,
        extract_symbol_family_fn=_extractSymbolFamily,
    )

def _semanticTransferRotations(target_params: dict[str, object], donor_params: dict[str, object]) -> tuple[int, ...]:
    return transfer_helpers.semanticTransferRotationsImpl(target_params, donor_params)

def _semanticTransferIsCompatible(target_params: dict[str, object], donor_params: dict[str, object]) -> bool:
    return transfer_helpers.semanticTransferIsCompatibleImpl(
        target_params,
        donor_params,
        connector_arm_direction_fn=_connectorArmDirection,
        connector_stem_direction_fn=_connectorStemDirection,
    )

def _connectorArmDirection(params: dict[str, object]) -> int | None:
    return transfer_helpers.connectorArmDirectionImpl(params)

def _connectorStemDirection(params: dict[str, object]) -> int | None:
    return transfer_helpers.connectorStemDirectionImpl(params)

def _semanticTransferScaleCandidates(base_scale: float) -> list[float]:
    return transfer_helpers.semanticTransferScaleCandidatesImpl(
        base_scale,
        template_transfer_scale_candidates_fn=_templateTransferScaleCandidates,
    )

def _semanticTransferBadgeParams(
    donor_params: dict[str, object],
    target_params: dict[str, object],
    *,
    target_w: int,
    target_h: int,
    rotation_deg: int,
    scale: float,
) -> dict[str, object]:
    return transfer_helpers.semanticTransferBadgeParamsImpl(
        donor_params,
        target_params,
        target_w=target_w,
        target_h=target_h,
        rotation_deg=rotation_deg,
        scale=scale,
        light_circle_fill_gray=Action.LIGHT_CIRCLE_FILL_GRAY,
        light_circle_stroke_gray=Action.LIGHT_CIRCLE_STROKE_GRAY,
        light_circle_text_gray=Action.LIGHT_CIRCLE_TEXT_GRAY,
        clip_scalar_fn=Action._clipScalar,
        finalize_ac08_style_fn=Action._finalizeAc08Style,
    )

def _tryTemplateTransfer(
    *,
    target_row: dict[str, object],
    donor_rows: list[dict[str, object]],
    folder_path: str,
    svg_out_dir: str,
    diff_out_dir: str,
    rng: random.Random | None = None,
    deterministic_order: bool = False,
) -> tuple[dict[str, object] | None, dict[str, object] | None]:
    return template_transfer_helpers.tryTemplateTransferImpl(
        target_row=target_row,
        donor_rows=donor_rows,
        folder_path=folder_path,
        svg_out_dir=svg_out_dir,
        diff_out_dir=diff_out_dir,
        rng=rng,
        deterministic_order=deterministic_order,
        cv2_module=cv2,
        read_svg_geometry_fn=_readSvgGeometry,
        rank_template_transfer_donors_fn=_rankTemplateTransferDonors,
        template_transfer_donor_family_compatible_fn=_templateTransferDonorFamilyCompatible,
        semantic_transfer_is_compatible_fn=_semanticTransferIsCompatible,
        semantic_transfer_scale_candidates_fn=_semanticTransferScaleCandidates,
        semantic_transfer_rotations_fn=_semanticTransferRotations,
        semantic_transfer_badge_params_fn=_semanticTransferBadgeParams,
        estimate_template_transfer_scale_fn=_estimateTemplateTransferScale,
        template_transfer_transform_candidates_fn=_templateTransferTransformCandidates,
        build_transformed_svg_from_template_fn=_buildTransformedSvgFromTemplate,
        render_svg_to_numpy_fn=Action.renderSvgToNumpy,
        calculate_error_fn=Action.calculateError,
        create_diff_image_fn=Action.createDiffImage,
        calculate_delta2_stats_fn=Action.calculateDelta2Stats,
        generate_badge_svg_fn=Action.generateBadgeSvg,
    )

def _runEmbeddedRasterFallback(
    *,
    files: list[str],
    folder_path: str,
    svg_out_dir: str,
    diff_out_dir: str,
    reports_out_dir: str,
) -> None:
    fallback_helpers.runEmbeddedRasterFallbackImpl(
        files=files,
        folder_path=folder_path,
        svg_out_dir=svg_out_dir,
        diff_out_dir=diff_out_dir,
        reports_out_dir=reports_out_dir,
        render_embedded_raster_svg_fn=_renderEmbeddedRasterSvg,
        create_diff_image_without_cv2_fn=_createDiffImageWithoutCv2,
        generate_conversion_overviews_fn=generateConversionOverviews,
        fitz_module=fitz,
    )

def _listRequestedImageFiles(
    folder_path: str,
    start_ref: str,
    end_ref: str,
    *,
    selected_variants: set[str] | None,
) -> tuple[set[str], list[str]]:
    return conversion_input_helpers.listRequestedImageFilesImpl(
        folder_path=folder_path,
        start_ref=start_ref,
        end_ref=end_ref,
        selected_variants=selected_variants,
        in_requested_range_fn=_inRequestedRange,
    )


def _restoreSatisfactoryBaselineIfBetter(
    *,
    files: list[str],
    folder_path: str,
    svg_out_dir: str,
    reports_out_dir: str,
    conversion_bestlist_path: Path,
    conversion_bestlist_rows: dict[str, dict[str, object]],
) -> None:
    """Keep stored satisfactory SVGs when a reconversion is pixel-worse.

    The repository baseline is deliberately a quality oracle for variants that
    were already accepted as satisfactory. During reconversion, later semantic
    harmonization or stochastic probes can produce semantically valid but
    pixel-worse SVGs. Preserve the better baseline artifact instead of emitting
    a regression.
    """
    baseline_dir = Path("artifacts/regression_baseline/satisfactory/svgs")
    if cv2 is None or np is None or not baseline_dir.exists():
        return

    restored: list[str] = []

    def _score(image_path: Path, svg_path: Path) -> tuple[float, float]:
        if not image_path.exists() or not svg_path.exists():
            return float("inf"), float("inf")
        image = cv2.imread(str(image_path))
        if image is None:
            return float("inf"), float("inf")
        try:
            svg = svg_path.read_text(encoding="utf-8")
        except OSError:
            return float("inf"), float("inf")
        rendered = Action.renderSvgToNumpy(svg, image.shape[1], image.shape[0])
        if rendered is None:
            return float("inf"), float("inf")
        mean_delta2, std_delta2 = Action.calculateDelta2Stats(image, rendered)
        try:
            return float(mean_delta2), float(std_delta2)
        except (TypeError, ValueError):
            return float("inf"), float("inf")

    for filename in files:
        variant = Path(filename).stem.upper()
        baseline_svg = baseline_dir / f"{variant}.svg"
        if not baseline_svg.exists():
            continue
        image_path = Path(folder_path) / filename
        current_svg = Path(svg_out_dir) / f"{variant}.svg"
        baseline_mean, baseline_std = _score(image_path, baseline_svg)
        current_mean, _current_std = _score(image_path, current_svg)
        if not (baseline_mean == baseline_mean and baseline_mean != float("inf")):
            continue
        if current_mean == current_mean and current_mean <= baseline_mean + max(1e-6, abs(baseline_mean) * 1e-6):
            continue

        current_svg.parent.mkdir(parents=True, exist_ok=True)
        current_svg.write_text(baseline_svg.read_text(encoding="utf-8"), encoding="utf-8")
        snapshot_paths = conversion_bestlist_helpers.conversionBestlistSnapshotPathsImpl(reports_out_dir, variant)
        snapshot_paths["svg"].write_text(baseline_svg.read_text(encoding="utf-8"), encoding="utf-8")
        row = dict(conversion_bestlist_rows.get(variant, {}))
        row.setdefault("filename", filename)
        row.setdefault("variant", variant)
        row["mean_delta2"] = baseline_mean
        row["std_delta2"] = baseline_std
        conversion_bestlist_rows[variant] = row
        snapshot_paths["row"].write_text(json.dumps(row, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
        restored.append(f"{variant}: {current_mean:.6f}->{baseline_mean:.6f}")

    if restored:
        report_path = Path(reports_out_dir) / "satisfactory_baseline_restores.log"
        report_path.write_text("\n".join(restored) + "\n", encoding="utf-8")
        _writeConversionBestlistMetrics(conversion_bestlist_path, conversion_bestlist_rows)


def _restoreBestlistSnapshotsForSelectedRegressions(
    *,
    files: list[str],
    result_map: dict[str, dict[str, object]],
    conversion_bestlist_rows: dict[str, dict[str, object]],
    svg_out_dir: str,
    reports_out_dir: str,
) -> None:
    """Ensure selected review outputs are never worse than best-list snapshots."""

    restored: list[str] = []
    for filename in files:
        row = result_map.get(filename)
        if not isinstance(row, dict):
            continue
        variant = str(row.get("variant", "")).strip().upper() or Path(filename).stem.upper()
        previous_row = conversion_bestlist_rows.get(variant)
        if conversion_bestlist_helpers.isConversionBestlistCandidateAtLeastAsGoodImpl(previous_row, row):
            continue
        restored_row = _restoreConversionBestlistSnapshot(variant, svg_out_dir, reports_out_dir)
        result_map[filename] = _chooseConversionBestlistRow(row, previous_row, restored_row)
        restored.append(variant)

    if restored:
        report_path = Path(reports_out_dir) / "conversion_bestlist_regression_restores.log"
        report_path.write_text(
            "\n".join(f"{variant}: restored best-list snapshot" for variant in sorted(set(restored))) + "\n",
            encoding="utf-8",
        )


@conversion_awake()
@conversion_storage
def convertRange(
    folder_path: str,
    csv_path: str,
    iterations: int,
    start_ref: str = _DEFAULT_RANGE_START_REF,
    end_ref: str = _DEFAULT_RANGE_END_REF,
    debug_ac0811_dir: str | None = None,
    debug_element_diff_dir: str | None = None,
    output_root: str | None = None,
    selected_variants: set[str] | None = None,
    deterministic_order: bool = False,
    debug_jpeg_load: bool = False,
    debug_trace_path: str | None = None,
    semantic_only: bool = False,
) -> str:
    from src.iCCModules.imageCompositeConverterSearchPortfolio import settings as search_settings, two_input_configuration
    if semantic_only and not (search_settings() or {}).get('two_input_only'):
        with two_input_configuration():
            return convertRange(folder_path, csv_path, iterations, start_ref, end_ref,
                debug_ac0811_dir, debug_element_diff_dir, output_root, selected_variants,
                deterministic_order, debug_jpeg_load, debug_trace_path, semantic_only)
    out_root = output_root or _defaultConvertedSymbolsRoot()
    svg_out_dir = _convertedSvgOutputDir(out_root)
    diff_out_dir = _diffOutputDir(out_root)
    png_out_dir = _convertedPngOutputDir(out_root)
    failed_svg_out_dir = _failedSvgOutputDir(out_root)
    failed_png_out_dir = _failedPngOutputDir(out_root)
    reports_out_dir = _reportsOutputDir(out_root)

    os.makedirs(svg_out_dir, exist_ok=True)
    os.makedirs(diff_out_dir, exist_ok=True)
    os.makedirs(png_out_dir, exist_ok=True)
    os.makedirs(failed_svg_out_dir, exist_ok=True)
    os.makedirs(failed_png_out_dir, exist_ok=True)
    os.makedirs(reports_out_dir, exist_ok=True)
    resolved_debug_trace_path = debug_trace_helpers.resolveDebugTracePathImpl(
        debug_trace_path, reports_out_dir
    )
    debug_event = debug_trace_helpers.createDebugTraceEmitterImpl(resolved_debug_trace_path)

    normalized_selected_variants, files = _listRequestedImageFiles(
        folder_path,
        start_ref,
        end_ref,
        selected_variants=selected_variants,
    )
    debug_event(
        "run_started",
        input_dir=os.path.abspath(folder_path),
        descriptions_path=os.path.abspath(csv_path),
        output_dir=os.path.abspath(out_root),
        start_ref=start_ref,
        end_ref=end_ref,
        requested_iterations=iterations,
        deterministic_order=deterministic_order,
        selected_variants=sorted(normalized_selected_variants or []),
        matched_files=files,
        execution_mode="semantic-only" if semantic_only else "standard",
    )
    if resolved_debug_trace_path is not None:
        print(f"[DEBUG] Strukturierte Ablaufspur: {resolved_debug_trace_path}")
    if not files:
        summary_text = conversion_input_helpers.inputSelectionSummaryImpl(
            folder_path=folder_path,
            start_ref=start_ref,
            end_ref=end_ref,
            selected_variants=normalized_selected_variants,
            matched_files=files,
        )
        (Path(reports_out_dir) / "input_selection_summary.txt").write_text(summary_text, encoding="utf-8")
        print(summary_text.rstrip())
    if cv2 is None or np is None:
        debug_event(
            "embedded_raster_fallback",
            reason="numpy_or_opencv_unavailable",
            matched_file_count=len(files),
        )
        _runEmbeddedRasterFallback(
            files=files,
            folder_path=folder_path,
            svg_out_dir=svg_out_dir,
            diff_out_dir=diff_out_dir,
            reports_out_dir=reports_out_dir,
        )
        for failed_svg in Path(svg_out_dir).glob("Failed_*.svg"):
            variant = failed_svg.stem[len("Failed_") :]
            if not variant:
                continue
            base_svg = Path(svg_out_dir) / f"{variant}.svg"
            if base_svg.exists():
                base_svg.unlink()
            failed_svg.rename(base_svg)
        debug_event(
            "run_completed",
            result_count=0,
            failure_count=0,
            reused_count=0,
            output_dir=os.path.abspath(out_root),
            fallback="embedded_raster",
        )
        return out_root
    rng = _conversionRandom()
    run_seed = random_helpers.conversionSeedImpl(rng,deterministic_order=deterministic_order)
    Action.STOCHASTIC_RUN_SEED = int(run_seed)
    process_files = list(files)
    if not deterministic_order:
        rng.shuffle(process_files)

    base_iterations = max(1, int(iterations))
    # Continue quality iterations while a pass still improves at least one case.
    # Abort as soon as the next pass cannot beat the previous state.
    #
    # Regression note (2026-04-19):
    # The temporary "single-reference shortcut" (0 passes for one-file / exact
    # range runs) suppressed quality-pass reporting and prevented legitimate
    # mean-delta2-driven replacements in tests and diagnostics. Keep one global
    # policy for all run sizes so quality behavior stays deterministic and
    # observable across full batches and focused runs alike.
    max_quality_passes = 4
    # Fast-path for tightly scoped runtime-risk diagnostics: extra global
    # quality passes mostly re-queue M/S variants with diminishing returns.
    # Callers can provide an explicit metadata set for focused initial-pass-only
    # repro commands without embedding catalog-specific decisions in runtime
    # policy code.
    try:
        base_names = quality_pass_policy_helpers.baseNamesFromFilenamesImpl(
            process_files,
            get_base_name_from_file_fn=getBaseNameFromFile,
        )
    except Exception:
        base_names = set()
    initial_pass_only_base_names = set() if semantic_only else {
        base.strip().upper()
        for base in os.environ.get("ICC_INITIAL_PASS_ONLY_BASE_NAMES", "").split(",")
        if base.strip()
    }
    max_quality_passes, quality_pass_policy_reason = quality_pass_policy_helpers.resolveMaxQualityPassesImpl(
        default_max_quality_passes=max_quality_passes,
        base_names=base_names,
        override_quality_passes=os.environ.get("ICC_MAX_QUALITY_PASSES", ""),
        initial_pass_only_base_names=initial_pass_only_base_names,
    )
    if semantic_only:
        max_quality_passes, quality_pass_policy_reason = 0, 'two-input-native-search'
    quality_logs: list[dict[str, object]] = []
    result_map: dict[str, dict[str, object]] = {}
    conversion_bestlist_path = _conversionBestlistManifestPath(reports_out_dir)
    previous_report_bestlist_rows = (
        _readConversionBestlistMetrics(conversion_bestlist_path, svg_out_dir)
        if semantic_only
        else {}
    )
    # Semantic-only conversions must not consult earlier rows while selecting or
    # improving the SVG. Keep them separately only so sequential CLI calls can
    # append to the cumulative report instead of erasing earlier evidence.
    conversion_bestlist_rows = (
        {} if semantic_only else _readConversionBestlistMetrics(conversion_bestlist_path, svg_out_dir)
    )
    batch_failures: list[dict[str, str]] = []
    stop_after_failure = False
    # In semantic-only mode neither previous outputs nor other catalog images may
    # become an input to this conversion. The only evidence is the current raster
    # and its description from ``csv_path``.
    existing_donor_rows = [] if semantic_only else _loadExistingConversionRows(out_root, folder_path)
    force_reconvert = os.environ.get("ICC_FORCE_RECONVERT", "").strip().lower() in {"1", "true", "yes", "on"}
    if semantic_only:
        reusable_rows = {}
    else:
        process_files, reusable_rows = incremental_helpers.partitionReusableConversionsImpl(
            filenames=process_files,
            existing_rows=existing_donor_rows,
            folder_path=folder_path,
            svg_out_dir=svg_out_dir,
            descriptions_path=csv_path,
            force_reconvert=force_reconvert,
        )
    debug_event(
        "incremental_partition",
        reused_count=len(reusable_rows),
        recomputed_count=len(process_files),
        force_reconvert=force_reconvert,
        reused_variants=sorted(str(row.get("variant", "")) for row in reusable_rows.values()),
    )
    result_map.update(reusable_rows)
    checkpoint_resume_enabled = not semantic_only and os.environ.get("ICC_RESUME_FROM_CHECKPOINT", "").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }
    checkpoint_resume_rows: dict[str, dict[str, object]] = {}
    checkpoint_path = Path(reports_out_dir) / "conversion_checkpoint.json"
    previous_run_id, _previous_started_at = batch_run_state_helpers.readCheckpointIdentityImpl(checkpoint_path)
    run_id = batch_run_state_helpers.newRunIdImpl()
    started_at = batch_run_state_helpers.utcNowImpl()
    if checkpoint_resume_enabled and not force_reconvert:
        checkpoint_result_map = batch_reporting_helpers.loadConversionCheckpointResultMapImpl(str(checkpoint_path))
        checkpoint_result_map = batch_run_state_helpers.restoreCheckpointRowsImpl(
            checkpoint_result_map, reports_dir=reports_out_dir, svg_dir=svg_out_dir,
            input_dir=folder_path, descriptions_path=csv_path)
        process_files, checkpoint_resume_rows = batch_reporting_helpers.partitionCheckpointResumeRowsImpl(
            process_files=process_files,
            checkpoint_result_map=checkpoint_result_map,
        )
        result_map.update(checkpoint_resume_rows)
        for row in checkpoint_resume_rows.values():
            variant = str(row.get("variant", "")).strip().upper()
            if variant and variant not in conversion_bestlist_rows:
                conversion_bestlist_rows[variant] = dict(row)
        if checkpoint_resume_rows:
            snapshot_path = batch_run_state_helpers.snapshotResumeArtifactsImpl(reports_out_dir, run_id=run_id)
            print(
                f"[INFO] Checkpoint-Resume: {len(checkpoint_resume_rows)} bereits abgeschlossene "
                f"Konvertierungen aus conversion_checkpoint.json geladen; {len(process_files)} Dateien bleiben offen. "
                f"Snapshot: {snapshot_path}"
            )
    reused_variants = {
        str(row.get("variant", "")).strip().upper()
        for row in list(reusable_rows.values()) + list(checkpoint_resume_rows.values())
        if str(row.get("variant", "")).strip()
    }
    if reusable_rows:
        print(
            f"[INFO] Inkrementeller Lauf: {len(reusable_rows)} unveränderte Konvertierungen wiederverwendet; "
            f"{len(process_files)} Dateien werden neu berechnet. "
            "Mit ICC_FORCE_RECONVERT=1 kann eine vollständige Neuberechnung erzwungen werden."
        )
    cfg = {} if semantic_only else _loadQualityConfig(reports_out_dir)
    from src.iCCModules.imageCompositeConverterSearchPortfolio import settings as search_settings
    max_mean_delta2, max_std_delta2 = quality_threshold_helpers.resolvePixelErrorAcceptanceImpl(cfg)
    early_quality_gate = early_quality_gate_helpers.resolveEarlyQualityGateImpl(
        cfg,
        existing_donor_rows,
        successful_threshold_fn=_computeSuccessfulConversionsErrorThreshold,
        adaptive_search=bool((search_settings() or {}).get('adaptive')),
    )
    debug_event(
        "policy_resolved",
        run_seed=run_seed,
        base_iterations=base_iterations,
        max_quality_passes=max_quality_passes,
        quality_pass_policy_reason=quality_pass_policy_reason,
        max_mean_delta2=max_mean_delta2,
        max_std_delta2=max_std_delta2,
        early_quality_gate=early_quality_gate,
    )
    early_gate_pending = set(process_files)
    conversion_timeout_sec = max(0.0, float(os.environ.get("ICC_CONVERSION_TIMEOUT_SEC", "0") or "0"))
    image_deadlines = {}

    batch_run_state_helpers.preserveLegacyRunImpl(
        reports_out_dir, svg_dir=svg_out_dir, input_dir=folder_path,
        result_map=batch_reporting_helpers.loadConversionCheckpointResultMapImpl(str(checkpoint_path)))
    archive = batch_run_state_helpers.RunArchive(
        reports_out_dir, run_id, svg_dir=svg_out_dir, input_dir=folder_path, descriptions_path=csv_path)
    batch_run_state_helpers.atomicWriteJsonImpl(archive.root / "run.json", {
        "run_id": run_id, "started_at": started_at, "files": files,
        "input_dir": os.path.abspath(folder_path), "descriptions": archive.descriptions,
        "resumed_from_run_id": previous_run_id if checkpoint_resume_rows else None,
        "execution_mode": "semantic-only" if semantic_only else "standard",
        "run_seed": run_seed, "iterations": base_iterations,
        "input_contract": {"mode": "image_description" if semantic_only else "legacy_compatibility",
                           "prior_solutions_allowed": not semantic_only,
                           "legacy_quality_passes": max_quality_passes},
        "search_policy": vars((search_settings() or {}).get("policy")) if (search_settings() or {}).get("policy") else None,
        "external_timeout_seconds": conversion_timeout_sec,
    })
    last_checkpoint_meta = {}

    def _writeIncrementalCheckpoint(meta: dict[str, object]) -> None:
        """Publish a sealed revision, then atomically switch its checkpoint."""
        last_checkpoint_meta.clear()
        last_checkpoint_meta.update(meta)
        checkpoint_path = Path(reports_out_dir) / "conversion_checkpoint.json"
        result_map_path = Path(reports_out_dir) / "conversion_result_map.json"
        checkpoint_payload = {
            "schema_version": "conversion_checkpoint_v1",
            "run_id": run_id,
            "started_at": started_at,
            "stage": str(meta.get("stage", "")),
            "filename": str(meta.get("filename", "")),
            "variant": str(meta.get("variant", "")),
            "processed_result_count": len(result_map),
            "bestlist_count": len(conversion_bestlist_rows),
            "batch_failure_count": len(batch_failures),
            "run_seed": int(Action.STOCHASTIC_RUN_SEED),
            "pass_seed_offset": int(Action.STOCHASTIC_SEED_OFFSET),
            "result_map_path": result_map_path.name,
            "last_event": {key: value for key, value in meta.items() if key != "completion_manifest"},
            "state": str(meta.get("state", "")),
            "active_filename": str(meta.get("filename", "")) if meta.get("state") == "started" else "",
            "input_count": len(files),
            "validated_count": sum(row.get("search_satisfactory") is True and row.get("overall_approval") is not False for row in result_map.values()),
            "draft_count": sum(row.get("search_satisfactory") is not True or row.get("overall_approval") is False for row in result_map.values()),
        }
        _writeConversionBestlistMetrics(conversion_bestlist_path, conversion_bestlist_rows)
        _writeBatchFailureSummary(reports_out_dir, batch_failures)
        _writeQualityPassReport(reports_out_dir, quality_logs)
        batch_run_state_helpers.atomicWriteJsonImpl(result_map_path, result_map)
        manifest = meta.get("completion_manifest") or dict(
            checkpoint_payload, execution_status=str(meta.get("state", "")))
        committed = archive.commit(checkpoint_payload, result_map, batch_failures, completion=manifest)
        batch_run_state_helpers.atomicWriteJsonImpl(
            Path(reports_out_dir) / "conversion_run_manifest.json",
            json.loads((Path(reports_out_dir) / committed["completion_manifest_path"]).read_text(encoding="utf-8")))

    def _runOne(filename: str, iteration_budget: int, badge_rounds: int) -> tuple[dict[str, object] | None, bool]:
        search_config = search_settings()
        if search_config and search_config.get('isolate'):
            from src.iCCModules.imageCompositeConverterDeadline import ImageDeadline
            from src.iCCModules.imageCompositeConverterSearchPortfolio import progress
            deadline = image_deadlines.setdefault(filename, ImageDeadline(
                search_config['policy'], hard_seconds=conversion_timeout_sec,
                emit=lambda **values: progress(filename, **values)))
            spec = dict(filename=filename, folder_path=folder_path, csv_path=csv_path,
                        iteration_budget=iteration_budget, badge_rounds=badge_rounds,
                        svg_out_dir=svg_out_dir, diff_out_dir=diff_out_dir, png_out_dir=png_out_dir,
                        reports_out_dir=reports_out_dir, debug_ac0811_dir=debug_ac0811_dir,
                        debug_element_diff_dir=debug_element_diff_dir)
            result, failures = deadline.run(
                spec, config=search_config,
                action={name: getattr(Action, name) for name in ('STOCHASTIC_RUN_SEED', 'STOCHASTIC_SEED_OFFSET')},
                render_isolated=SVG_RENDER_SUBPROCESS_ENABLED,
                render_timeout=SVG_RENDER_SUBPROCESS_TIMEOUT_SEC)
            batch_failures.extend(failures)
            return result
        return conversion_execution_helpers.convertOneImpl(
            filename=filename,
            folder_path=folder_path,
            csv_path=csv_path,
            iteration_budget=iteration_budget,
            badge_rounds=badge_rounds,
            svg_out_dir=svg_out_dir,
            diff_out_dir=diff_out_dir,
            png_out_dir=png_out_dir,
            reports_out_dir=reports_out_dir,
            debug_ac0811_dir=debug_ac0811_dir,
            debug_element_diff_dir=debug_element_diff_dir,
            run_iteration_pipeline_fn=runIterationPipeline,
            read_validation_log_details_fn=_readValidationLogDetails,
            render_svg_to_numpy_fn=Action.renderSvgToNumpy,
            calculate_delta2_stats_fn=Action.calculateDelta2Stats,
            calculate_spatial_delta2_quality_fn=Action.calculateSpatialDelta2Quality,
            get_base_name_from_file_fn=getBaseNameFromFile,
            cv2_module=cv2,
            render_embedded_raster_svg_fn=_renderEmbeddedRasterSvg,
            append_batch_failure_fn=batch_failures.append,
            run_timeout_sec=conversion_timeout_sec,
            print_fn=print,
        )

    def _convertOne(filename: str, iteration_budget: int, badge_rounds: int) -> tuple[dict[str, object] | None, bool]:
        requested_iterations = max(1, int(iteration_budget))
        probe_iterations = int(early_quality_gate.get("probe_iterations", 3))
        use_probe = (
            filename in early_gate_pending
            and bool(early_quality_gate.get("enabled", False))
            and requested_iterations > probe_iterations
        )
        early_gate_pending.discard(filename)
        if not use_probe:
            return _runOne(filename, requested_iterations, badge_rounds)

        print(
            f"[INFO] {filename}: Frühe Qualitätsprobe mit {probe_iterations} Iterationen "
            f"(Erfolgsbasis={float(early_quality_gate['baseline_error_per_pixel']):.6f}, "
            f"Abbruchgrenze={float(early_quality_gate['abort_error_per_pixel']):.6f})."
        )
        probe_row, failed = _runOne(filename, probe_iterations, badge_rounds)
        if failed or probe_row is None:
            return probe_row, failed
        if early_quality_gate_helpers.shouldAbortAfterProbeImpl(
            probe_row,
            requested_iterations=requested_iterations,
            gate=early_quality_gate,
        ):
            conversion_execution_helpers.recordEarlyQualityAbortImpl(
                filename=filename,
                row=probe_row,
                svg_out_dir=svg_out_dir,
                diff_out_dir=diff_out_dir,
                png_out_dir=png_out_dir,
                reports_out_dir=reports_out_dir,
                gate=early_quality_gate,
                append_batch_failure_fn=batch_failures.append,
                print_fn=print,
            )
            return None, True
        return _runOne(filename, requested_iterations, badge_rounds)

    if semantic_only:
        store_bestlist_snapshot = lambda _variant, _row: None
        restore_bestlist_snapshot = lambda _variant: None
    else:
        store_bestlist_snapshot = lambda variant, row: _storeConversionBestlistSnapshot(
            variant, row, svg_out_dir, reports_out_dir
        )
        restore_bestlist_snapshot = lambda variant: _restoreConversionBestlistSnapshot(
            variant, svg_out_dir, reports_out_dir
        )

    _writeIncrementalCheckpoint({"stage": "run", "state": "started"})
    try:
        # Initial conversion pass for all forms.
        stop_after_failure = conversion_initial_pass_helpers.runInitialConversionPassImpl(
            process_files=process_files,
            result_map=result_map,
            existing_donor_rows=existing_donor_rows,
            conversion_bestlist_rows=conversion_bestlist_rows,
            folder_path=folder_path,
            svg_out_dir=svg_out_dir,
            diff_out_dir=diff_out_dir,
            rng=rng,
            deterministic_order=deterministic_order,
            base_iterations=base_iterations,
            convert_one_fn=_convertOne,
            try_template_transfer_fn=(
                (lambda **_kwargs: (None, None)) if semantic_only else _tryTemplateTransfer
            ),
            is_conversion_bestlist_candidate_better_fn=_isConversionBestlistCandidateBetter,
            store_conversion_bestlist_snapshot_fn=store_bestlist_snapshot,
            restore_conversion_bestlist_snapshot_fn=restore_bestlist_snapshot,
            choose_conversion_bestlist_row_fn=_chooseConversionBestlistRow,
            should_stop_after_failure_fn=lambda failed_filename: bool(
                batch_failures
                # Each isolated image has a fresh worker and its own audit.
                # One failed renderer/description must not leave later inputs
                # unattempted; its failure remains in the batch manifest.
                and not (semantic_only and (search_settings() or {}).get('isolate'))
                and str(batch_failures[-1].get("filename", "")) == failed_filename
                and str(batch_failures[-1].get("status", "")) in {"render_failure", "batch_error"}
                and str(batch_failures[-1].get("reason", "")) not in {"TimeoutError", "DescriptionRejected"}
                and "validation_time_budget_exceeded" not in str(batch_failures[-1].get("details", ""))
            ),
            before_variant_fn=lambda variant_idx, _filename: setattr(Action, "STOCHASTIC_SEED_OFFSET", variant_idx),
            checkpoint_fn=_writeIncrementalCheckpoint,
            debug_event_fn=lambda event, **fields: debug_event(
                event,
                **({**fields, "row": debug_trace_helpers.summarizeConversionRowImpl(fields.get("row"))}
                   if "row" in fields else fields),
            ),
        )

        current_rows = [
            row
            for row in result_map.values()
            if math.isfinite(float(row.get("error_per_pixel", float("inf"))))
        ]
        allowed_error_pp, threshold_source, _successful_threshold, _initial_threshold = _resolveAllowedErrorPerPixel(
            current_rows,
            cfg,
        )
        debug_event(
            "quality_threshold_resolved",
            allowed_error_per_pixel=allowed_error_pp,
            source=threshold_source,
            successful_threshold=_successful_threshold,
            initial_threshold=_initial_threshold,
        )

        # Newly calculated variants remain eligible for stochastic quality passes.
        # Reused rows are already fresh relative to their source and description;
        # retrying them in the same invocation would defeat incremental conversion.
        skip_variants: set[str] = set(reused_variants)
        # A fully checked satisfactory result needs no larger-iteration repeat.
        # Its proof belongs to the actual selected SVG, never just a pixel score.
        skip_variants.update(str(row.get('variant','')).upper() for row in result_map.values()
                             if row.get('search_satisfactory') is True)

        _writeQualityConfig(
            reports_out_dir,
            allowed_error_per_pixel=allowed_error_pp,
            skipped_variants=sorted(v for v in skip_variants if v),
            source=threshold_source,
        )

        # Iteratively refine unresolved quality cases while preserving all already
        # successful outputs (replace only when strictly better).
        strategy_logs: list[dict[str, object]] = []
        if max_quality_passes > 0:
            stop_after_failure = conversion_quality_pass_helpers.runQualityPassesImpl(
                max_quality_passes=max_quality_passes,
                stop_after_failure=stop_after_failure,
                deterministic_order=deterministic_order,
                rng=rng,
                base_iterations=base_iterations,
                allowed_error_per_pixel=allowed_error_pp,
                max_mean_delta2=max_mean_delta2,
                max_std_delta2=max_std_delta2,
                skip_variants=skip_variants,
                result_map=result_map,
                quality_logs=quality_logs,
                conversion_bestlist_rows=conversion_bestlist_rows,
                convert_one_fn=_convertOne,
                select_open_quality_cases_fn=_selectOpenQualityCases,
                select_middle_lower_tercile_fn=_selectMiddleLowerTercile,
                iteration_strategy_for_pass_fn=_iterationStrategyForPass,
                adaptive_iteration_budget_for_quality_row_fn=_adaptiveIterationBudgetForQualityRow,
                evaluate_quality_pass_candidate_fn=_evaluateQualityPassCandidate,
                store_conversion_bestlist_snapshot_fn=store_bestlist_snapshot,
                restore_conversion_bestlist_snapshot_fn=restore_bestlist_snapshot,
                before_pass_fn=lambda pass_idx: setattr(Action, "STOCHASTIC_SEED_OFFSET", pass_idx * 100_000),
                before_candidate_fn=lambda pass_idx, candidate_idx, _filename, _row: setattr(
                    Action,
                    "STOCHASTIC_SEED_OFFSET",
                    (pass_idx * 100_000) + candidate_idx,
                ),
                checkpoint_fn=_writeIncrementalCheckpoint,
                continue_after_max_if_improved=False,
            )

        if not semantic_only:
            _restoreBestlistSnapshotsForSelectedRegressions(
                files=files,
                result_map=result_map,
                conversion_bestlist_rows=conversion_bestlist_rows,
                svg_out_dir=svg_out_dir,
                reports_out_dir=reports_out_dir,
            )

        if semantic_only:
            conversion_bestlist_rows = conversion_bestlist_helpers.mergeConversionReportRowsImpl(
                previous_report_bestlist_rows,
                conversion_bestlist_rows,
            )

        if (search_settings() or {}).get('isolate'):
            search_settings()['completed_rows'] = result_map
            policy = search_settings()['policy']
            batch_run_state_helpers.atomicWriteJsonImpl(Path(reports_out_dir)/'deadline_policy.json', dict(
                schema_version='image_deadline_policy_v1', scope='semantic-only',
                seconds=policy.seconds, max_seconds=policy.max_seconds,
                external_max_seconds=conversion_timeout_sec or None,
                cross_image_harmonization=False, reporting_uses_measured_rows_and_pngs=True))
        conversion_finalization_helpers.runConversionFinalizationImpl(
            reports_out_dir=reports_out_dir,
            quality_logs=quality_logs,
            conversion_bestlist_path=conversion_bestlist_path,
            conversion_bestlist_rows=conversion_bestlist_rows,
            batch_failures=batch_failures,
            strategy_logs=strategy_logs,
            files=files,
            result_map=result_map,
            folder_path=folder_path,
            csv_path=csv_path,
            iterations=iterations,
            svg_out_dir=svg_out_dir,
            diff_out_dir=diff_out_dir,
            normalized_selected_variants=normalized_selected_variants,
            write_quality_pass_report_fn=_writeQualityPassReport,
            write_conversion_bestlist_metrics_fn=_writeConversionBestlistMetrics,
            write_batch_failure_summary_fn=_writeBatchFailureSummary,
            write_optimization_render_telemetry_summary_fn=_writeOptimizationRenderTelemetrySummary,
            write_optimization_render_telemetry_comparison_fn=_writeOptimizationRenderTelemetryComparison,
            write_strategy_switch_template_transfers_report_fn=_writeStrategySwitchTemplateTransfersReport,
            write_iteration_log_and_collect_semantic_results_fn=_writeIterationLogAndCollectSemanticResults,
            write_chain_telemetry_batch_report_fn=_writeChainTelemetryBatchReport,
            harmonize_semantic_size_variants_fn=(
                (lambda *_args: None) if (search_settings() or {}).get('isolate')
                else _harmonizeSemanticSizeVariants),
            run_post_conversion_reporting_fn=_runPostConversionReporting,
        )
        if not semantic_only:
            _restoreSatisfactoryBaselineIfBetter(
                files=files,
                folder_path=folder_path,
                svg_out_dir=svg_out_dir,
                reports_out_dir=reports_out_dir,
                conversion_bestlist_path=conversion_bestlist_path,
                conversion_bestlist_rows=conversion_bestlist_rows,
            )
        if debug_jpeg_load:
            _writeJpegFailureDiagnostics(
                folder_path=folder_path,
                reports_out_dir=reports_out_dir,
                batch_failures=batch_failures,
            )
        _moveNonconvertableSources(folder_path=folder_path, batch_failures=batch_failures)

        completion_manifest = batch_run_state_helpers.buildCompletionManifestImpl(
            run_id=run_id,
            started_at=started_at,
            input_count=len(files),
            result_map=result_map,
            failures=batch_failures,
            run_seed=run_seed,
            resumed_result_count=len(checkpoint_resume_rows),
        )
        batch_run_state_helpers.atomicWriteJsonImpl(
            Path(reports_out_dir) / "conversion_result_map.json",
            result_map,
        )
        _writeIncrementalCheckpoint({"stage": "complete", "state": "completed",
                                     "completion_manifest": completion_manifest})

        debug_event(
            "run_completed",
            result_count=len(result_map),
            failure_count=len(batch_failures),
            reused_count=len(reused_variants),
            output_dir=os.path.abspath(out_root),
        )

        return out_root
    except BaseException as exc:
        meta = dict(last_checkpoint_meta)
        meta.pop("completion_manifest", None)
        meta.update(state="failed" if isinstance(exc, Exception) else "interrupted", reason=type(exc).__name__)
        _writeIncrementalCheckpoint(meta)
        raise
    finally:
        Action.STOCHASTIC_SEED_OFFSET = 0
        Action.STOCHASTIC_RUN_SEED = 0



def _writeJpegFailureDiagnostics(*, folder_path: str, reports_out_dir: str, batch_failures: list[dict[str, str]]) -> int:
    failed_names = {
        str(entry.get("filename", "")).strip()
        for entry in batch_failures
        if str(entry.get("status", "")).strip() in {"render_failure", "batch_error", "semantic_mismatch"}
    }
    jpg_names = {name for name in failed_names if name.lower().endswith((".jpg", ".jpeg"))}
    if not jpg_names:
        return 0

    vendor_root = Path(__file__).resolve().parents[2] / "vendor"
    for rel in ("linux-py310/site-packages", "linux-py311/site-packages", "linux-py312/site-packages"):
        candidate = vendor_root / rel
        if candidate.exists():
            text = str(candidate)
            if text not in sys.path:
                sys.path.insert(0, text)

    try:
        from PIL import Image
    except Exception as exc:
        print(f"[WARN] JPEG-Diagnose übersprungen (Pillow nicht verfügbar): {exc}")
        return 0

    source_dir = Path(folder_path)
    report_dir = Path(reports_out_dir)
    written = 0
    for name in sorted(jpg_names):
        source_path = source_dir / name
        report = {"filename": name, "path": str(source_path), "exists": source_path.exists()}
        if source_path.exists() and source_path.is_file():
            report["size_bytes"] = source_path.stat().st_size
            try:
                with Image.open(source_path) as img:
                    report["format"] = img.format
                    report["mode"] = img.mode
                    report["size"] = {"width": img.width, "height": img.height}
                    report["bands"] = list(img.getbands())
                    report["info_keys"] = sorted(str(k) for k in img.info.keys())
                    report["exif_count"] = len(img.getexif() or {})
                    img.load()
                    report["load_ok"] = True
            except Exception as exc:
                report["load_ok"] = False
                report["error"] = f"{type(exc).__name__}: {exc}"
        out_path = report_dir / f"{Path(name).stem}_jpeg_debug.json"
        out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        written += 1
    return written

def _moveNonconvertableSources(*, folder_path: str, batch_failures: list[dict[str, str]]) -> int:
    failed_names = {
        str(entry.get("filename", "")).strip()
        for entry in batch_failures
        if str(entry.get("status", "")).strip() in {"render_failure", "batch_error", "semantic_mismatch"}
    }
    failed_names = {name for name in failed_names if name}
    if not failed_names:
        return 0

    source_dir = Path(folder_path)
    nonconvertable_dir = source_dir / "nonconvertable"
    nonconvertable_dir.mkdir(parents=True, exist_ok=True)

    moved = 0
    for failed_name in sorted(failed_names):
        source_path = source_dir / failed_name
        if not source_path.exists() or not source_path.is_file():
            continue
        target_path = nonconvertable_dir / source_path.name
        if target_path.exists():
            target_path.unlink()
        source_path.rename(target_path)
        moved += 1
    return moved

def _readSvgGeometry(svg_path: str) -> tuple[int, int, dict] | None:
    return semantic_geometry_helpers.readSvgGeometryImpl(svg_path, action_t_path_d=Action.T_PATH_D)

def _normalizedGeometrySignature(w: int, h: int, params: dict) -> dict[str, float]:
    return semantic_geometry_helpers.normalizedGeometrySignatureImpl(w, h, params)

def _maxSignatureDelta(sig_a: dict[str, float], sig_b: dict[str, float]) -> float:
    return semantic_geometry_helpers.maxSignatureDeltaImpl(sig_a, sig_b)

def _needsLargeCircleOverflowGuard(params: dict) -> bool:
    return semantic_harmonization_helpers.needsLargeCircleOverflowGuardImpl(params)

def _scaleBadgeParams(
    anchor: dict,
    anchor_w: int,
    anchor_h: int,
    target_w: int,
    target_h: int,
    *,
    target_variant: str = "",
) -> dict:
    return semantic_harmonization_helpers.scaleBadgeParamsImpl(
        anchor,
        anchor_w,
        anchor_h,
        target_w,
        target_h,
        clip_scalar_fn=Action._clipScalar,
        needs_large_circle_overflow_guard_fn=_needsLargeCircleOverflowGuard,
    )

def _harmonizationAnchorPriority(suffix: str, prefer_large: bool) -> int:
    return semantic_harmonization_helpers.harmonizationAnchorPriorityImpl(suffix, prefer_large)

def _clipGray(value: float) -> int:
    return semantic_harmonization_helpers.clipGrayImpl(value)

def _captureCanonicalBadgeColors(params: dict) -> dict:
    return semantic_harmonization_helpers.captureCanonicalBadgeColorsImpl(
        params,
        light_circle_fill_gray=Action.LIGHT_CIRCLE_FILL_GRAY,
        light_circle_stroke_gray=Action.LIGHT_CIRCLE_STROKE_GRAY,
        light_circle_text_gray=Action.LIGHT_CIRCLE_TEXT_GRAY,
    )

def _applyCanonicalBadgeColors(params: dict) -> dict:
    return semantic_harmonization_helpers.applyCanonicalBadgeColorsImpl(params)

def _familyHarmonizedBadgeColors(variant_rows: list[dict[str, object]]) -> dict[str, int]:
    return semantic_harmonization_helpers.familyHarmonizedBadgeColorsImpl(variant_rows)

def _harmonizeSemanticSizeVariants(
    results: list[dict[str, object]],
    folder_path: str,
    svg_out_dir: str,
    reports_out_dir: str,
) -> None:
    semantic_harmonization_helpers.harmonizeSemanticSizeVariantsImpl(
        results=results,
        folder_path=folder_path,
        svg_out_dir=svg_out_dir,
        reports_out_dir=reports_out_dir,
        read_svg_geometry_fn=_readSvgGeometry,
        normalized_geometry_signature_fn=_normalizedGeometrySignature,
        max_signature_delta_fn=_maxSignatureDelta,
        harmonization_anchor_priority_fn=_harmonizationAnchorPriority,
        family_harmonized_badge_colors_fn=_familyHarmonizedBadgeColors,
        scale_badge_params_fn=_scaleBadgeParams,
        generate_badge_svg_fn=Action.generateBadgeSvg,
        render_svg_to_numpy_fn=Action.renderSvgToNumpy,
        calculate_error_fn=Action.calculateError,
        cv2_module=cv2,
    )

def _writeAc08RegressionManifest(
    reports_out_dir: str,
    *,
    folder_path: str,
    csv_path: str,
    iterations: int,
    selected_variants: list[str],
) -> None:
    ac08_reporting_helpers.writeAc08RegressionManifestImpl(
        reports_out_dir,
        folder_path=folder_path,
        csv_path=csv_path,
        iterations=iterations,
        selected_variants=selected_variants,
        ac08_regression_variants=AC08_REGRESSION_VARIANTS,
        ac08_regression_cases=AC08_REGRESSION_CASES,
        ac08_regression_set_name=AC08_REGRESSION_SET_NAME,
    )

def _summarizePreviousGoodAc08Variants(reports_out_dir: str) -> dict[str, object]:
    return ac08_reporting_helpers.summarizePreviousGoodAc08VariantsImpl(
        reports_out_dir,
        previous_good_variants=AC08_PREVIOUSLY_GOOD_VARIANTS,
    )

def _writeAc08SuccessCriteriaReport(
    reports_out_dir: str,
    *,
    selected_variants: list[str],
) -> dict[str, object] | None:
    return ac08_reporting_helpers.writeAc08SuccessCriteriaReportImpl(
        reports_out_dir,
        selected_variants=selected_variants,
        ac08_regression_variants=AC08_REGRESSION_VARIANTS,
        ac08_regression_set_name=AC08_REGRESSION_SET_NAME,
        summarize_previous_good_fn=_summarizePreviousGoodAc08Variants,
    )

def _emitAc08SuccessGateStatus(ac08_success_gate: dict[str, object] | None) -> None:
    ac08_gate_helpers.emitAc08SuccessGateStatusImpl(ac08_success_gate, print_fn=print)

def _writeAc08WeakFamilyStatusReport(
    reports_out_dir: str,
    *,
    selected_variants: list[str],
    ranking_threshold: float = 18.0,
) -> None:
    ac08_reporting_helpers.writeAc08WeakFamilyStatusReportImpl(
        reports_out_dir,
        selected_variants=selected_variants,
        ac08_regression_cases=AC08_REGRESSION_CASES,
        ac08_mitigation_status=AC08_MITIGATION_STATUS,
        ranking_threshold=ranking_threshold,
    )

def _writePixelDelta2Ranking(folder_path: str, svg_out_dir: str, reports_out_dir: str, threshold: float = 18.0) -> None:
    from src.iCCModules.imageCompositeConverterSearchPortfolio import settings
    ranking_helpers.writePixelDelta2RankingImpl(
        folder_path=folder_path,
        svg_out_dir=svg_out_dir,
        reports_out_dir=reports_out_dir,
        threshold=threshold,
        cv2_module=cv2,
        render_svg_to_numpy_fn=Action.render_svg_to_numpy,
        calculate_delta2_stats_fn=Action.calculateDelta2Stats,
        calculate_spatial_delta2_quality_fn=Action.calculateSpatialDelta2Quality,
        precomputed_rows=(settings() or {}).get('completed_rows'),
    )

def _loadIterationLogRows(reports_out_dir: str) -> dict[str, dict[str, str]]:
    return successful_conversion_quality_helpers.loadIterationLogRowsImpl(reports_out_dir)

def _findImagePathByVariant(folder_path: str, variant: str) -> str | None:
    return successful_conversion_quality_helpers.findImagePathByVariantImpl(folder_path, variant)

def collectSuccessfulConversionQualityMetrics(
    folder_path: str,
    svg_out_dir: str,
    reports_out_dir: str,
    successful_variants: list[str] | tuple[str, ...] | None = None,
) -> list[dict[str, object]]:
    from src.iCCModules.imageCompositeConverterSearchPortfolio import settings
    return successful_conversion_quality_helpers.collectSuccessfulConversionQualityMetricsImpl(
        folder_path=folder_path,
        svg_out_dir=svg_out_dir,
        reports_out_dir=reports_out_dir,
        successful_variants=successful_variants or SUCCESSFUL_CONVERSIONS,
        successful_conversions=SUCCESSFUL_CONVERSIONS,
        load_iteration_log_rows_fn=_loadIterationLogRows,
        find_image_path_by_variant_fn=_findImagePathByVariant,
        read_validation_log_details_fn=_readValidationLogDetails,
        render_svg_to_numpy_fn=Action.render_svg_to_numpy,
        cv2_module=cv2,
        np_module=np,
        precomputed_rows=(settings() or {}).get('completed_rows'),
    )

def _successfulConversionMetricsAvailable(metrics: dict[str, object]) -> bool:
    return successful_conversions_helpers.successfulConversionMetricsAvailableImpl(metrics)

def _parseSuccessfulConversionManifestLine(raw_line: str) -> tuple[str, dict[str, object]]:
    return successful_conversions_helpers.parseSuccessfulConversionManifestLineImpl(raw_line)

def _readSuccessfulConversionManifestMetrics(manifest_path: Path) -> dict[str, dict[str, object]]:
    return successful_conversions_helpers.readSuccessfulConversionManifestMetricsImpl(
        manifest_path,
        parse_manifest_line_fn=_parseSuccessfulConversionManifestLine,
    )

def _successfulConversionSnapshotDir(reports_out_dir: str) -> Path:
    return successful_conversions_helpers.successfulConversionSnapshotDirImpl(reports_out_dir)

def _successfulConversionSnapshotPaths(reports_out_dir: str, variant: str) -> dict[str, Path]:
    return successful_conversions_helpers.successfulConversionSnapshotPathsImpl(
        reports_out_dir,
        variant,
        snapshot_dir_fn=_successfulConversionSnapshotDir,
    )

def _restoreSuccessfulConversionSnapshot(variant: str, svg_out_dir: str, reports_out_dir: str) -> bool:
    return successful_conversions_helpers.restoreSuccessfulConversionSnapshotImpl(
        variant=variant,
        svg_out_dir=svg_out_dir,
        reports_out_dir=reports_out_dir,
        snapshot_paths_fn=_successfulConversionSnapshotPaths,
    )

def _storeSuccessfulConversionSnapshot(variant: str, metrics: dict[str, object], svg_out_dir: str, reports_out_dir: str) -> None:
    return successful_conversions_helpers.storeSuccessfulConversionSnapshotImpl(
        variant=variant,
        metrics=metrics,
        svg_out_dir=svg_out_dir,
        reports_out_dir=reports_out_dir,
        snapshot_paths_fn=_successfulConversionSnapshotPaths,
    )

def _isSuccessfulConversionCandidateBetter(
    previous_metrics: dict[str, object] | None,
    candidate_metrics: dict[str, object],
) -> bool:
    return successful_conversions_helpers.isSuccessfulConversionCandidateBetterImpl(
        previous_metrics=previous_metrics,
        candidate_metrics=candidate_metrics,
        metrics_available_fn=_successfulConversionMetricsAvailable,
        evaluate_candidate_fn=_evaluateQualityPassCandidate,
    )

def _mergeSuccessfulConversionMetrics(
    baseline: dict[str, object],
    override: dict[str, object],
) -> dict[str, object]:
    return successful_conversions_helpers.mergeSuccessfulConversionMetricsImpl(baseline, override)

def _formatSuccessfulConversionManifestLine(existing_line: str, metrics: dict[str, object]) -> str:
    return successful_conversions_helpers.formatSuccessfulConversionManifestLineImpl(
        existing_line=existing_line,
        metrics=metrics,
        metrics_available_fn=_successfulConversionMetricsAvailable,
    )

def _conversionBestlistManifestPath(reports_out_dir: str) -> Path:
    return conversion_bestlist_helpers.conversionBestlistManifestPathImpl(reports_out_dir)

def _readConversionBestlistMetrics(manifest_path: Path, svg_out_dir: str) -> dict[str, dict[str, object]]:
    rows = conversion_bestlist_helpers.readConversionBestlistMetricsImpl(manifest_path)
    return conversion_bestlist_helpers.pruneConversionBestlistRowsWithoutSvgImpl(rows, svg_out_dir)

def _writeConversionBestlistMetrics(manifest_path: Path, rows: dict[str, dict[str, object]]) -> None:
    conversion_bestlist_helpers.writeConversionBestlistMetricsImpl(manifest_path, rows)

def _storeConversionBestlistSnapshot(variant: str, row: dict[str, object], svg_out_dir: str, reports_out_dir: str) -> None:
    conversion_bestlist_helpers.storeConversionBestlistSnapshotImpl(variant, row, svg_out_dir, reports_out_dir)

def _restoreConversionBestlistSnapshot(variant: str, svg_out_dir: str, reports_out_dir: str) -> dict[str, object] | None:
    return conversion_bestlist_helpers.restoreConversionBestlistSnapshotImpl(variant, svg_out_dir, reports_out_dir)

def _isConversionBestlistCandidateBetter(previous_row: dict[str, object] | None, candidate_row: dict[str, object]) -> bool:
    return conversion_bestlist_helpers.isConversionBestlistCandidateBetterImpl(
        previous_row,
        candidate_row,
        evaluate_candidate_fn=_evaluateQualityPassCandidate,
    )

def _chooseConversionBestlistRow(
    candidate_row: dict[str, object],
    previous_row: dict[str, object] | None,
    restored_row: dict[str, object] | None,
) -> dict[str, object]:
    return conversion_bestlist_helpers.chooseConversionBestlistRowImpl(
        candidate_row=candidate_row,
        previous_row=previous_row,
        restored_row=restored_row,
    )


def repairAc0223BestlistArtifacts(output_root: str) -> dict[str, object]:
    return conversion_bestlist_helpers.repairAc0223BestlistArtifactsImpl(output_root)

def _latestFailedConversionManifestEntry(reports_out_dir: str) -> dict[str, object] | None:
    return successful_conversions_helpers.latestFailedConversionManifestEntryImpl(reports_out_dir)

def updateSuccessfulConversionsManifestWithMetrics(
    folder_path: str,
    svg_out_dir: str,
    reports_out_dir: str,
    manifest_path: Path | None = None,
    successful_variants: list[str] | tuple[str, ...] | None = None,
) -> tuple[Path, list[dict[str, object]]]:
    from src.iCCModules.imageCompositeConverterSearchPortfolio import settings
    return successful_conversions_helpers.updateSuccessfulConversionsManifestWithMetricsImpl(
        folder_path=folder_path,
        svg_out_dir=svg_out_dir,
        reports_out_dir=reports_out_dir,
        collect_quality_metrics_fn=collectSuccessfulConversionQualityMetrics,
        load_successful_conversions_fn=_loadSuccessfulConversions,
        read_manifest_metrics_fn=_readSuccessfulConversionManifestMetrics,
        is_candidate_better_fn=_isSuccessfulConversionCandidateBetter,
        store_snapshot_fn=_storeSuccessfulConversionSnapshot,
        merge_metrics_fn=_mergeSuccessfulConversionMetrics,
        restore_snapshot_fn=((lambda *_args: False) if (settings() or {}).get('isolate')
                             else _restoreSuccessfulConversionSnapshot),
        format_manifest_line_fn=_formatSuccessfulConversionManifestLine,
        latest_failed_entry_fn=_latestFailedConversionManifestEntry,
        sorted_rows_fn=_sortedSuccessfulConversionMetricsRows,
        manifest_path=manifest_path,
        successful_variants=successful_variants,
    )

def _sortedSuccessfulConversionMetricsRows(
    metrics: list[dict[str, object]],
) -> list[dict[str, object]]:
    return successful_conversions_helpers.sortedSuccessfulConversionMetricsRowsImpl(metrics)

def _writeSuccessfulConversionCsvTable(csv_path: str | os.PathLike[str], metrics: list[dict[str, object]]) -> str:
    return successful_conversions_helpers.writeSuccessfulConversionCsvTableImpl(
        csv_path=csv_path,
        metrics=metrics,
        sorted_rows_fn=_sortedSuccessfulConversionMetricsRows,
    )

def writeSuccessfulConversionQualityReport(
    folder_path: str,
    svg_out_dir: str,
    reports_out_dir: str,
    successful_variants: list[str] | tuple[str, ...] | None = None,
    output_name: str = 'successful_conversion_quality',
) -> tuple[str, str, list[dict[str, object]]]:
    """Backward-compatible wrapper that now also refreshes the manifest."""
    return successful_conversion_report_helpers.writeSuccessfulConversionQualityReportImpl(
        folder_path=folder_path,
        svg_out_dir=svg_out_dir,
        reports_out_dir=reports_out_dir,
        update_manifest_fn=updateSuccessfulConversionsManifestWithMetrics,
        sort_rows_fn=_sortedSuccessfulConversionMetricsRows,
        write_csv_fn=_writeSuccessfulConversionCsvTable,
        successful_variants=successful_variants,
        output_name=output_name,
    )

def parseArgs(argv: list[str] | None = None) -> argparse.Namespace:
    return cli_helpers.parseArgsImpl(
        argv=argv,
        ac08_regression_set_name=AC08_REGRESSION_SET_NAME,
        ac08_regression_variants=AC08_REGRESSION_VARIANTS,
        svg_render_subprocess_timeout_sec=SVG_RENDER_SUBPROCESS_TIMEOUT_SEC,
    )

def _optionalLogCapture(log_path: str):
    with cli_helpers.optionalLogCaptureImpl(log_path):
        yield

def _autoDetectCsvPath(folder_path: str) -> str | None:
    return cli_helpers.autoDetectCsvPathImpl(folder_path)

def _resolveCliCsvAndOutput(args: argparse.Namespace) -> tuple[str, str | None]:
    return cli_helpers.resolveCliCsvAndOutputImpl(
        args,
        auto_detect_csv_path_fn=_autoDetectCsvPath,
        resolve_xml_path_fn=_resolveDescriptionXmlPath,
    )

def _formatUserDiagnostic(exc: BaseException) -> str:
    return cli_helpers.formatUserDiagnosticImpl(
        exc,
        description_mapping_error_type=DescriptionMappingError,
    )

def _promptInteractiveRange(args: argparse.Namespace) -> tuple[str, str]:
    return cli_helpers.promptInteractiveRangeImpl(
        args,
        shared_partial_range_token_fn=_sharedPartialRangeToken,
        extract_ref_parts_fn=_extractRefParts,
    )

def convertImage(input_path: str, output_path: str, *, max_iter: int = 120, plateau_limit: int = 14, seed: int = 42) -> Path:
    """Backward-compatible single-image entrypoint.

    - For raster targets (e.g. ``.png``), write an annotated image plus JSON coordinates.
    - For SVG targets or missing image deps, preserve the historical embedded-raster fallback.
    """
    del max_iter, plateau_limit, seed
    return legacy_api_helpers.convertImageImpl(
        input_path=input_path,
        output_path=output_path,
        render_embedded_raster_svg_fn=_renderEmbeddedRasterSvg,
        detect_relevant_regions_fn=detectRelevantRegions,
        annotate_image_regions_fn=annotateImageRegions,
        cv2_module=cv2,
        np_module=np,
    )

def convertImageWithRuntimeBindings(
    input_path: str,
    output_path: str,
    *,
    render_embedded_raster_svg_fn,
    detect_relevant_regions_fn,
    annotate_image_regions_fn,
    cv2_module,
    np_module,
    max_iter: int = 120,
    plateau_limit: int = 14,
    seed: int = 42,
) -> Path:
    """Compatibility helper to keep legacy runtime monkeypatch hooks in the caller module."""
    del max_iter, plateau_limit, seed
    return legacy_api_helpers.convertImageImpl(
        input_path=input_path,
        output_path=output_path,
        render_embedded_raster_svg_fn=render_embedded_raster_svg_fn,
        detect_relevant_regions_fn=detect_relevant_regions_fn,
        annotate_image_regions_fn=annotate_image_regions_fn,
        cv2_module=cv2_module,
        np_module=np_module,
    )

def convertImageVariants(*args, **kwargs):
    """Compatibility shim kept for tooling imports."""
    return legacy_api_helpers.convertImageVariantsImpl(*args, convert_range_fn=convertRange, **kwargs)
