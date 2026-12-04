"""Parameter domain and coupled starts for the declared upright bell model."""
from __future__ import annotations

import numpy as np

from src.iCCModules.imageCompositeConverterAdaptiveSearch import raster_identity
from src.iCCModules.imageCompositeConverterSearchPortfolio import proposal_rng


class BellParameterAdapter:
    """Pixel geometry and BGR paint share registration without sharing units."""

    names = (
        'center_x', 'top', 'shoulder_y', 'dome_radius', 'waist_y', 'waist_radius',
        'rim_y', 'rim_radius_x', 'rim_radius_y', 'body_stroke',
        'clapper_x', 'clapper_y', 'clapper_radius_x', 'clapper_radius_y',
        *('shade_'+str(stop)+'_'+channel for stop in range(3) for channel in 'bgr'),
        *('contour_'+channel for channel in 'bgr'),
        *('wave_'+channel for channel in 'bgr'), 'wave_stroke',
        *('clapper_'+channel for channel in 'bgr'), 'clapper_stroke',
        *('arc_'+str(arc)+'_'+axis for arc in range(4)
          for axis in ('start_x', 'start_y', 'control_x', 'control_y', 'end_x', 'end_y')),
    )

    def __init__(self, width, height, *, neutral):
        self.width, self.height, self.neutral = width, height, neutral
        geometry = max(1., width/30)
        self.steps = np.full(58, geometry)
        self.steps[14:29] = self.steps[30:33] = 8.

    def encode(self, parameters):
        return np.asarray(parameters, dtype=float)/self.steps

    def decode(self, parameters):
        return np.asarray(parameters, dtype=float)*self.steps

    def valid(self, coordinates):
        p = self.decode(coordinates)
        w, h = self.width, self.height
        if p.shape != (58,) or not np.isfinite(p).all():
            return False
        colors = p[np.r_[14:29, 30:33]]
        if np.any(colors < 0) or np.any(colors > 255):
            return False
        if self.neutral and not np.allclose(p[14:23], 255., rtol=0, atol=1e-10):
            return False
        if not self.neutral and np.mean(p[14:17]) < np.mean(p[20:23])+5:
            return False
        # Preserve the original body/rim/clapper couplings and stroke limits.
        if not (0 <= p[1] < p[2] < p[4] < p[6] < h
                and p[3] > 1 and p[5] > 1 and p[7] > p[3]
                and 0 < p[8] < h*.2 and .15 < p[9] < w*.12
                and p[0]-p[7] >= -.5 and p[0]+p[7] <= w+.5
                and p[6]+p[8] <= h+.5
                and p[0]-p[7] < p[10] < p[0]
                and p[6]-p[8]*1.6 < p[11] < p[6]+p[8]
                and .4 < p[12] < p[7]*.4 and .4 < p[13] < p[8]*1.4
                and .15 < p[29] < w*.12 and 0 <= p[33] < w*.08):
            return False
        arcs = p[34:].reshape(4, 3, 2)
        # A quadratic's control point may overshoot its visible endpoints:
        # this is a sound bow, not a monotone polyline. Bound that overshoot
        # separately instead of deleting a valid curved construction.
        endpoints = arcs[:, [0, 2], 0]
        if (np.any(endpoints < -.5) or np.any(endpoints > w+.5)
                or np.any(arcs[:, 1, 0] < -w*.25) or np.any(arcs[:, 1, 0] > w*1.25)
                or np.any(arcs[:, :, 1] < -.5) or np.any(arcs[:, :, 1] > h+.5)):
            return False
        return bool(np.all(np.diff(arcs[:, :, 1], axis=1) > 0))

    def starts(self, parameters, image):
        rng = proposal_rng('alarm_bell_coupled_starts', [raster_identity(image), self.neutral])
        if rng is None:
            return ()
        starts = []
        for _ in range(4):
            p = np.asarray(parameters, dtype=float).copy()
            dx, dy = (rng.uniform(-1.5, 1.5)*self.steps[0],
                      rng.uniform(-.5, .5)*self.steps[1])
            p[[0, 10]] += dx
            p[[1, 2, 4, 6, 11]] += dy
            arcs = p[34:].reshape(4, 3, 2)
            arcs[:, :, 0] += dx
            arcs[:, :, 1] += dy
            q = self.encode(p)
            if self.valid(q):
                starts.append(q)
        return starts

    def report(self):
        return dict(name='alarm_bell_shared_v1', parameter_names=self.names,
                    parameter_steps=self.steps.tolist(), neutral_shades_fixed=self.neutral,
                    coupled_starts='translate_body_clapper_and_four_arcs',
                    model_checks=('body_rim_clapper_domain', 'four_ordered_arcs',
                                  'unexplained_foreground', 'five_part_ablations'))
