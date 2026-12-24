from __future__ import annotations

import os
import re


def prepareIterationInputsImpl(
    *,
    img_path: str,
    csv_path: str,
    perception_cls,
    reflection_cls,
    detect_gradient_stripe_strategy_fn,
    build_pending_semantic_audit_row_fn,
    should_create_semantic_audit_for_base_name_fn,
    get_base_name_from_file_fn,
    build_semantic_audit_record_kwargs_fn,
    semantic_audit_record_fn,
    np_module,
    print_fn=print,
):
    folder_path = os.path.dirname(img_path)
    filename = os.path.basename(img_path)
    perception = perception_cls(img_path, csv_path)
    if perception.img is None:
        return None

    height, width = perception.img.shape[:2]
    reflection = reflection_cls(perception.raw_desc)
    try:
        description, params = reflection.parse_description(perception.base_name, filename)
    except ValueError as exc:
        unresolved = re.search(
            r'unzugeordnete wurzelform|bis zur fachlichen zuordnung',
            str(perception.raw_desc.get(perception.base_name, '')),
            re.IGNORECASE,
        )
        if unresolved is None:
            raise
        description = perception.raw_desc.get(perception.base_name, '').strip()
        if not description:
            stem = os.path.splitext(filename)[0]
            description = perception.raw_desc.get(stem, '').strip()
        if not description:
            raise
        params = {
            'mode': 'auto',
            'elements': [],
            'language_assertions': {},
            'unresolved_description': True,
            'description_resolution_error': str(exc),
        }
    from src.iCCModules.imageCompositeConverterAdaptiveSearch import current_search
    session = current_search()
    if session is not None:
        session.bind_reference(perception.img)
        session.description_assertions = params.get('language_assertions', {})
    stripe_strategy = detect_gradient_stripe_strategy_fn(
        perception.img,
        np_module=np_module,
    )
    semantic_audit_row = build_pending_semantic_audit_row_fn(
        base_name=perception.base_name,
        filename=filename,
        params=params,
        should_create_semantic_audit_for_base_name_fn=should_create_semantic_audit_for_base_name_fn,
        get_base_name_from_file_fn=get_base_name_from_file_fn,
        build_semantic_audit_record_kwargs_fn=build_semantic_audit_record_kwargs_fn,
        semantic_audit_record_fn=semantic_audit_record_fn,
    )

    if not description.strip() and params["mode"] != "semantic_badge":
        print_fn("  -> Überspringe Bild, da keine begleitende textliche Beschreibung vorliegt.")
        return None

    return {
        "folder_path": folder_path,
        "filename": filename,
        "perception": perception,
        "width": width,
        "height": height,
        "description": description,
        "params": params,
        "stripe_strategy": stripe_strategy,
        "semantic_audit_row": semantic_audit_row,
    }
