"""Measure installed SVG fonts with the existing librsvg/Cairo libraries."""
from __future__ import annotations

import ctypes
import ctypes.util
from functools import lru_cache
import os
from pathlib import Path
import shutil
import sys


class _Viewport(ctypes.Structure):
    _fields_ = [(name, ctypes.c_double) for name in ('x', 'y', 'width', 'height')]


@lru_cache(maxsize=1)
def _libraries():
    """Keep DLL search handles alive; missing optional libraries allow fallback."""
    directories = []
    try:
        if os.name == 'nt':
            executable = shutil.which('rsvg-convert')
            folder = Path(executable).parent if executable else Path('C:/msys64/ucrt64/bin')
            if not (folder/'librsvg-2-2.dll').is_file():
                return None
            directories.append(os.add_dll_directory(str(folder)))
            names = [str(folder/name) for name in
                     ('librsvg-2-2.dll', 'libcairo-2.dll', 'libgobject-2.0-0.dll')]
        else:
            names = [ctypes.util.find_library(name) for name in ('rsvg-2', 'cairo', 'gobject-2.0')]
            if not all(names):
                return None
        rsvg, cairo, objects = (ctypes.CDLL(name) for name in names)
        pointer, integer = ctypes.c_void_p, ctypes.c_int
        def bind(library, name, arguments, result):
            function = getattr(library, name)
            function.argtypes, function.restype = arguments, result
            return function
        functions = dict(
            new=bind(rsvg, 'rsvg_handle_new_from_data', [ctypes.c_char_p, ctypes.c_size_t, pointer], pointer),
            render=bind(rsvg, 'rsvg_handle_render_document',
                        [pointer, pointer, ctypes.POINTER(_Viewport), pointer], integer),
            surface=bind(cairo, 'cairo_image_surface_create', [integer, integer, integer], pointer),
            surface_status=bind(cairo, 'cairo_surface_status', [pointer], integer),
            context=bind(cairo, 'cairo_create', [pointer], pointer),
            status=bind(cairo, 'cairo_status', [pointer], integer),
            source=bind(cairo, 'cairo_set_source_rgb',
                        [pointer, ctypes.c_double, ctypes.c_double, ctypes.c_double], None),
            paint=bind(cairo, 'cairo_paint', [pointer], None),
            flush=bind(cairo, 'cairo_surface_flush', [pointer], None),
            data=bind(cairo, 'cairo_image_surface_get_data', [pointer], pointer),
            stride=bind(cairo, 'cairo_image_surface_get_stride', [pointer], integer),
            destroy=bind(cairo, 'cairo_destroy', [pointer], None),
            free=bind(cairo, 'cairo_surface_destroy', [pointer], None),
            unref=bind(objects, 'g_object_unref', [pointer], None),
        )
        return functions, (rsvg, cairo, objects, directories)
    except (OSError, AttributeError):
        for directory in directories:
            directory.close()
        return None


@lru_cache(maxsize=512)
def system_text_bounds(label, family, weight, anchor='middle'):
    """Measure vector ink using the same font substitution as SVG rendering."""
    from xml.sax.saxutils import escape, quoteattr
    libraries = _libraries()
    if libraries is None:
        return None
    functions, (rsvg, *_) = libraries
    geometry = rsvg.rsvg_handle_get_geometry_for_layer
    geometry.argtypes = [ctypes.c_void_p, ctypes.c_char_p,
                         ctypes.POINTER(_Viewport), ctypes.POINTER(_Viewport),
                         ctypes.POINTER(_Viewport), ctypes.c_void_p]
    geometry.restype = ctypes.c_int
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024">'
           f'<text id="ink" x="512" y="512" font-size="256" '
           f'font-family={quoteattr(family)} font-weight="{int(weight)}" '
           f'text-anchor={quoteattr(anchor)}>{escape(label)}</text></svg>').encode('utf-8')
    handle = functions['new'](svg, len(svg), None)
    if not handle:
        raise ValueError('Invalid SVG for text measurement')
    try:
        ink, logical, viewport = _Viewport(), _Viewport(), _Viewport(0, 0, 1024, 1024)
        if not geometry(handle, b'#ink', ctypes.byref(viewport), ctypes.byref(ink),
                        ctypes.byref(logical), None):
            raise ValueError('SVG text measurement failed')
        return ((ink.x-512)/256, (ink.y-512)/256,
                (ink.x+ink.width-512)/256, (ink.y+ink.height-512)/256)
    finally:
        functions['unref'](handle)


def render_system_fonts(svg, width, height):
    """Return white-composited BGR pixels, or None when librsvg is unavailable.

    SVG text remains native in saved bytes. MuPDF's Base-14 substitutions are
    unsuitable for measuring installed Windows fonts during native fitting.
    """
    return _render_surface(svg, width, height, transparent=False)


def render_svg_rgba(svg, width, height):
    """Render straight-alpha RGBA with the same installed librsvg/Cairo pair."""
    return _render_surface(svg, width, height, transparent=True)


def _render_surface(svg, width, height, *, transparent):
    import numpy as np
    libraries = _libraries()
    if libraries is None:
        return None
    if not isinstance(width, int) or not isinstance(height, int) or min(width, height) <= 0:
        raise ValueError('Invalid SVG render dimensions')
    functions, _ = libraries
    data = svg.encode('utf-8')
    handle = surface = context = None
    try:
        handle = functions['new'](data, len(data), None)
        if not handle:
            raise ValueError('Invalid SVG for system-font rendering')
        surface = functions['surface'](0, width, height)  # CAIRO_FORMAT_ARGB32
        if not surface or functions['surface_status'](surface):
            raise ValueError('SVG render surface unavailable')
        context = functions['context'](surface)
        if not context or functions['status'](context):
            raise ValueError('SVG render context unavailable')
        if not transparent:
            functions['source'](context, 1., 1., 1.)
            functions['paint'](context)
        viewport = _Viewport(0, 0, width, height)
        if not functions['render'](handle, context, ctypes.byref(viewport), None):
            raise ValueError('SVG system-font rendering failed')
        functions['flush'](surface)
        stride = functions['stride'](surface)
        pixels = functions['data'](surface)
        if not pixels or stride < width*4 or functions['surface_status'](surface):
            raise ValueError('SVG render pixels unavailable')
        raw = np.frombuffer(ctypes.string_at(pixels, stride*height), np.uint8)
        raw = raw.reshape(height, stride)[:, :width*4].reshape(height, width, 4)
        # Cairo stores native-endian, premultiplied ARGB, unlike PNG RGBA.
        channels = [0, 1, 2] if sys.byteorder == 'little' else [3, 2, 1]
        alpha = raw[:, :, 3:4] if sys.byteorder == 'little' else raw[:, :, :1]
        if transparent:
            # PNG/Pillow use straight RGB; Cairo stores premultiplied channels.
            premultiplied = raw[:, :, channels[::-1]].astype(np.uint32)
            divisor = np.maximum(alpha.astype(np.uint32), 1)
            rgb = np.minimum(255, (premultiplied*255+divisor//2)//divisor).astype(np.uint8)
            return np.concatenate((rgb, alpha), axis=2)
        return (raw[:, :, channels].astype(np.uint16)+255-alpha).clip(0, 255).astype(np.uint8)
    finally:
        if context:
            functions['destroy'](context)
        if surface:
            functions['free'](surface)
        if handle:
            functions['unref'](handle)
