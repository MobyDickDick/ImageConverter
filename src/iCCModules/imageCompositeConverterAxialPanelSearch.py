"""Declared rectangle/axial-paint domain for the shared registration engine."""
from __future__ import annotations

import numpy as np

from src.iCCModules.imageCompositeConverterAdaptiveSearch import raster_identity
from src.iCCModules.imageCompositeConverterSearchPortfolio import proposal_rng


class AxialPanelAdapter:
    """Keep one rectangle, its declared axis and two/four ordered color stops."""

    def __init__(self, width, height, contract, count):
        if count not in (2, 4):
            raise ValueError('Axial paint requires two or four stops')
        self.width, self.height, self.contract, self.count = width, height, contract, count
        self.names = ('left', 'top', 'right', 'bottom',
                      *(f'knot_{i}' for i in range(1, count-1)),
                      *(f'stop_{i}_{channel}' for i in range(count) for channel in 'bgr'))
        self.steps = np.r_[[.5]*4, [.025]*(count-2), [2.]*3*count]

    def pack(self, bounds, knots, colors):
        return np.r_[bounds, knots[1:-1], np.asarray(colors).ravel()]/self.steps

    def unpack(self, coordinates):
        p = np.asarray(coordinates, dtype=float)*self.steps
        return p[:4], np.r_[0., p[4:self.count+2], 1.], p[self.count+2:].reshape(self.count, 3)

    def valid(self, coordinates):
        p = np.asarray(coordinates, dtype=float)
        if p.shape != self.steps.shape or not np.isfinite(p).all():
            return False
        (left, top, right, bottom), knots, colors = self.unpack(p)
        if not (0 <= left < right <= self.width and 0 <= top < bottom <= self.height
                and right-left >= 4 and bottom-top >= 4):
            return False
        orientation = self.contract['orientation']
        if orientation == 'waagerechtes' and right-left < 3*(bottom-top):
            return False
        if orientation == 'senkrechtes' and bottom-top < 3*(right-left):
            return False
        return bool(np.all(np.diff(knots) >= .025-1e-12)
                    and np.all(colors >= 0) and np.all(colors <= 255))

    def starts(self, coordinates, image):
        rng = proposal_rng('axial_panel_coupled_starts',
                           [raster_identity(image), self.contract, self.count])
        if rng is None:
            return ()
        starts = []
        for _ in range(4):
            bounds, knots, colors = self.unpack(coordinates)
            # Translate both sides together; never create a second object or axis.
            dx, dy = rng.uniform(-.75, .75), rng.uniform(-.75, .75)
            bounds += [dx, dy, dx, dy]
            if self.count == 4:
                knots[1:-1] += [rng.uniform(-.05, .05), rng.uniform(-.05, .05)]
            candidate = self.pack(bounds, knots, colors)
            if self.valid(candidate):
                starts.append(candidate)
        return starts

    def report(self):
        return dict(name='axial_panel_shared_v1', parameter_names=self.names,
                    parameter_steps=self.steps.tolist(), stops=self.count,
                    axis=self.contract['axis'], paint=self.contract['paint'],
                    model_checks=('one_unoutlined_rectangle', 'declared_orientation',
                                  'ordered_bounded_stops', 'declared_palette',
                                  'declared_highlight_shadow_recovery', 'full_pixel_gates'))
