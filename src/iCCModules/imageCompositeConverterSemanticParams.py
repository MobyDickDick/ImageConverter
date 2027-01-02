"""Semantic badge-parameter dispatch helpers."""

from __future__ import annotations



def makeBadgeParamsImpl(
    w: int,
    h: int,
    base_name: str,
    img,
    *,
    get_base_name_fn,
    build_ar0100_badge_params_fn,
    build_ac0223_badge_params_fn,
    make_ac08_badge_params_fn,
):
    """Build badge parameters for supported semantic families.

    The dispatcher keeps centered-glyph and circle-badge handling centralized so the
    monolith can delegate with a thin compatibility wrapper.
    """

    from .imageCompositeConverterSearchPortfolio import settings
    if (settings() or {}).get('two_input_only'):
        return None  # Catalog names are metadata, never geometry defaults.
    name = str(get_base_name_fn(base_name)).upper()

    def _annotate(params):
        if params is None:
            return None
        annotated = dict(params)
        annotated.setdefault("base_name", name)
        annotated.setdefault("variant_name", str(base_name))
        return annotated

    ar0100_params = build_ar0100_badge_params_fn(w, h, name)
    if ar0100_params is not None:
        return _annotate(ar0100_params)

    ac0223_params = build_ac0223_badge_params_fn(w, h, name, img)
    if ac0223_params is not None:
        return _annotate(ac0223_params)

    ac08_params = make_ac08_badge_params_fn(w, h, name, img)
    if ac08_params is not None:
        return _annotate(ac08_params)

    return None
