"""Extracted composite-iteration conversion helpers for imageCompositeConverter."""

from __future__ import annotations

from collections.abc import Callable


def runCompositeIterationImpl(
    *,
    max_iterations: int,
    width: int,
    height: int,
    params: dict[str, object],
    folder_path: str,
    target_img,
    np_module,
    generate_composite_svg_fn: Callable[[int, int, dict[str, object], str, float], str],
    render_svg_to_numpy_fn: Callable[[str, int, int], object | None],
    calculate_error_fn: Callable[[object, object], float],
    create_diff_image_fn: Callable[[object, object], object],
    write_attempt_artifacts_fn: Callable[..., None],
    write_validation_log_fn: Callable[[list[str]], None],
    record_render_failure_fn: Callable[..., None],
    print_fn: Callable[[str], None],
) -> tuple[int, float]:
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import current_search
    from src.iCCModules.imageCompositeConverterNativeRegistration import native_renderer, register_native
    from src.iCCModules.imageCompositeConverterDescriptionLanguage import (
        description_assertions, validate_svg_assertions, DescriptionRejected,
    )
    session = current_search()
    render_svg_to_numpy_fn = native_renderer(render_svg_to_numpy_fn, target_img)
    description = params.get('effective_description') or ' '.join(
        str(fragment.get('text', '')) for fragment in params.get('description_fragments', [])
        if isinstance(fragment, dict))
    assertions = description_assertions(description) if session is not None else None
    best_error = float("inf")
    best_svg = ""
    best_diff = None
    best_iter = 0
    best_raster, best_epsilon = None, .05

    epsilon_factors = np_module.linspace(0.05, 0.0005, max_iterations)
    plateau_tolerance = 1e-6
    min_plateau_iterations = min(max_iterations, 12)
    plateau_patience = min(max_iterations, max(8, max_iterations // 6))
    plateau_streak = 0
    previous_error: float | None = None
    stop_reason = "max_iterations"
    actual_iterations = 0

    # The old early-stop rule only recognized virtually identical adjacent
    # errors. Real rasterization noise usually keeps those values moving by a
    # tiny amount, so expensive searches consumed the complete budget even
    # after the useful optimum had stabilized. Track *meaningful* best-score
    # progress as a second, conservative online convergence signal.
    min_stagnation_iterations = min(max_iterations, max(16, int(max_iterations * 0.60)))
    stagnation_patience = min(max_iterations, max(8, max_iterations // 5))
    iterations_since_meaningful_improvement = 0

    for i, eps in enumerate(epsilon_factors):
        if session is not None and session.reason():
            stop_reason = session.reason()
            break
        actual_iterations = i + 1
        svg_content = generate_composite_svg_fn(width, height, params, folder_path, float(eps))
        if session is not None:
            try:
                validate_svg_assertions(svg_content, assertions)
            except DescriptionRejected:
                continue

        svg_rendered = render_svg_to_numpy_fn(svg_content, width, height)
        if svg_rendered is None:
            record_render_failure_fn(
                "composite_iteration_render_failed",
                svg_content=svg_content,
                params_snapshot=params,
            )
            if session is not None and best_svg:
                stop_reason = session.reason() or 'render_failed'
                break
            return 0, float("inf")

        error = calculate_error_fn(target_img, svg_rendered)

        if previous_error is not None and abs(error - previous_error) <= plateau_tolerance:
            plateau_streak += 1
        else:
            plateau_streak = 0

        previous_best_error = best_error
        improved = error < best_error
        meaningful_improvement = False
        if improved:
            improvement = previous_best_error - error
            meaningful_tolerance = max(plateau_tolerance, abs(previous_best_error) * 1e-5)
            meaningful_improvement = previous_best_error == float("inf") or improvement > meaningful_tolerance

        if meaningful_improvement:
            iterations_since_meaningful_improvement = 0
        else:
            iterations_since_meaningful_improvement += 1

        if improved or i == 0 or (i + 1) == max_iterations:
            print_fn(f"  [Iter {i+1}/{max_iterations}] Epsilon={eps:.4f} -> Diff-Fehler: {error:.2f}")

        if improved:
            best_error, best_svg, best_iter = error, svg_content, i + 1
            best_raster, best_epsilon = svg_rendered, float(eps)
            best_diff = create_diff_image_fn(target_img, svg_rendered)

        previous_error = error

        if (i + 1) >= min_plateau_iterations and plateau_streak >= plateau_patience:
            print_fn(
                "  -> Früher Abbruch: Diff-Fehler blieb "
                f"{plateau_streak + 1} Iterationen innerhalb ±{plateau_tolerance:.0e}"
            )
            stop_reason = "plateau"
            break

        if (
            (i + 1) >= min_stagnation_iterations
            and iterations_since_meaningful_improvement >= stagnation_patience
        ):
            print_fn(
                "  -> Früher Abbruch: Keine relevante Verbesserung seit "
                f"{iterations_since_meaningful_improvement} Iterationen"
            )
            stop_reason = "stagnation"
            break

    if session is not None and best_svg and stop_reason != 'render_failed':
        def measure_epsilon(values):
            content = generate_composite_svg_fn(width, height, params, folder_path, float(values[0]))
            try:
                validate_svg_assertions(content, assertions)
            except DescriptionRejected:
                return None
            raster = render_svg_to_numpy_fn(content, width, height)
            return None if raster is None else (float(calculate_error_fn(target_img, raster)), content, raster)

        coordinates, measured, adapter = register_native([best_epsilon], (best_error, best_svg, best_raster),
            measure_epsilon, image=target_img, source='composite_contour', names=('contour_epsilon',),
            steps=[.005], valid=lambda v: .0005 <= v[0] <= .05, proposals=max_iterations)
        best_error, best_svg, best_raster = measured
        best_epsilon = coordinates[0]
        best_diff = create_diff_image_fn(target_img, best_raster)
        params['composite_search_adapter'] = adapter
        from src.iCCModules.imageCompositeConverterSearchPortfolio import validated_result
        validated_result(dict(svg=best_svg, rendered=best_raster, error=best_error,
                              source='composite', parameters={'epsilon': best_epsilon}), target_img)

    print_fn(f"-> Bester Match in Iteration {best_iter} (Fehler auf {best_error:.2f} reduziert)")
    if stop_reason in {"plateau", "stagnation"}:
        if best_iter <= 1:
            print_fn("-> Konvergenzdiagnose: Plateau ohne messbare Verbesserung (Parameterraum ggf. erweitern)")
        else:
            print_fn("-> Konvergenzdiagnose: Plateau nach Verbesserung erreicht (lokales Optimum wahrscheinlich)")
    else:
        print_fn("-> Konvergenzdiagnose: Iterationsbudget ausgeschöpft (Optimum unklar, ggf. Suchraum erweitern)")

    if best_svg:
        write_attempt_artifacts_fn(best_svg, diff_img=best_diff)

    write_validation_log_fn(
        [
            "status=composite_ok",
            f"convergence={stop_reason}",
            f"actual_iterations={int(actual_iterations)}",
            f"requested_iterations={int(max_iterations)}",
            f"best_iter={int(best_iter)}",
            f"best_error={float(best_error):.6f}",
        ]
    )
    return best_iter, best_error
